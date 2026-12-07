import random
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlparse, urlunparse

from apscheduler.triggers.cron import CronTrigger
from fastapi import Body, Query
from pydantic import BaseModel, Field

from app import schemas
from app.schemas.types import NotificationType
from app.sdk import scheduler as scheduler_sdk
from app.sdk.config import settings
from app.sdk.logging import logger
from app.sdk.network import RequestUtils
from app.sdk.plugin import _PluginBase


# Business day uses CST(UTC+8) to avoid date skew near midnight on UTC hosts
TZ_CST = timezone(timedelta(hours=8))

ACTION_SIGNED = "signed"
ACTION_ALREADY = "already_signed"
ACTION_SKIPPED = "skipped"
ACTION_FAILED = "failed"


class SignStatsData(BaseModel):
    """累计签到与萝卜统计数据。"""

    total_signins: int = 0
    total_carrots: int = 0
    last_signin_date: Optional[str] = None
    continuous_days: int = 0


class SignConfigSummaryData(BaseModel):
    """前端展示的只读配置摘要。"""

    base_url: str
    cron: str
    sign_content: str = ""
    notify: bool = True
    random_saying: bool = False
    random_saying_url: str = "https://v1.hitokoto.cn"


class EmosUserInfoData(BaseModel):
    """Emos 用户基础信息摘要。"""

    pseudonym: Optional[str] = None
    size_upload: Optional[int] = None
    invite_remaining: Optional[int] = None


class CacheInfoData(BaseModel):
    """用户状态缓存元信息。"""

    cached_at: Optional[str] = None
    is_cached: bool = False
    ttl_seconds: int = 21600


class SignResultData(BaseModel):
    """单次签到执行结果。"""

    action: str
    message: str
    carrot_earned: int = 0
    continuous_days: Optional[int] = None
    sign_index: Optional[int] = None
    timestamp: Optional[str] = None
    content: str = ""
    http_status: Optional[Any] = None
    details: Dict[str, Any] = Field(default_factory=dict)


class PluginStatusData(BaseModel):
    """插件状态响应业务数据。"""

    enabled: bool
    token_configured: bool
    signed_today: bool
    sign_status: Optional[Dict[str, Any]] = None
    stats: SignStatsData
    config: SignConfigSummaryData
    user_info: Optional[EmosUserInfoData] = None
    cache: CacheInfoData
    last_sign: Optional[SignResultData] = None


class TriggerSignData(PluginStatusData):
    """手动签到接口返回的完整状态与动作结果。"""

    action: Optional[str] = None
    message: str = ""


class SignHistoryRecord(BaseModel):
    """单日签到历史记录。"""

    date: str
    carrot_earned: int = 0
    content: str = ""
    timestamp: Optional[str] = None
    continuous_days: Optional[int] = None
    sign_index: Optional[int] = None


class SignHistoryData(BaseModel):
    """签到历史列表响应数据。"""

    history: List[SignHistoryRecord] = Field(default_factory=list)
    total: int = 0


class SetCronRequest(BaseModel):
    """设置签到 Cron 请求体。"""

    cron: str = ""


class SetCronData(BaseModel):
    """设置签到 Cron 响应数据。"""

    cron: str
    scheduler_active: bool


class EmosSignIn(_PluginBase):
    """
    Emos 签到助手（MoviePilot V3）。

    - 通过宿主调度器（get_service + add_plugin_once_job）管理定时与一次性签到任务
    - 手动签到 / 状态刷新（Vue 联邦远程组件 + OpenAPI 规范化 REST 接口）
    - 跨自然日安全的用户状态缓存（TTL + 自动回源 + 断网兜底）
    - 萝卜收益统计与按日去重签到历史
    """

    plugin_name = "Emos签到助手"
    plugin_desc = "自动签到Emos站点，追踪萝卜收益，查看签到历史。支持自定义签到时间和附言。"
    plugin_icon = "https://raw.githubusercontent.com/cn857/MoviePilot-Plugins/main/icons/emos.png"
    plugin_version = "2.0.1"
    plugin_author = "feng"
    author_url = "https://github.com/cn857"
    plugin_config_prefix = "emossignin_"
    plugin_order = 50
    auth_level = 1

    DATA_KEY_HISTORY = "sign_history"
    DATA_KEY_STATS = "sign_stats"
    DATA_KEY_USER_CACHE = "user_cache"

    DEFAULT_BASE_URL = "https://emos.best"
    DEFAULT_SAYING_URL = "https://v1.hitokoto.cn"
    HITOKOTO_FALLBACK_URL = "https://international.v1.hitokoto.cn"
    SIGN_CONTENT_MAX_LENGTH = 10
    USER_CACHE_TTL = 6 * 3600
    SIGN_MAX_REDIRECTS = 5
    SIGN_MAX_RETRIES = 3
    HISTORY_MAX_DAYS = 365

    _enabled: bool = False
    _base_url: str = DEFAULT_BASE_URL
    _token: str = ""
    _cron: str = "0 8 * * *"
    _sign_content: str = ""
    _notify: bool = True
    _onlyonce: bool = False
    _show_sidebar: bool = True
    _random_saying: bool = False
    _random_saying_url: str = DEFAULT_SAYING_URL

    @property
    def _plugin_id(self) -> str:
        """返回当前运行实例 ID（兼容 V3 虚拟分身）。"""
        return self.__class__.__name__

    def _get_sign_lock(self) -> threading.Lock:
        """按插件实例惰性获取并发锁，避免虚拟分身共享类级锁。"""
        lock = self.__dict__.get("_instance_lock")
        if lock is None:
            lock = threading.Lock()
            self.__dict__["_instance_lock"] = lock
        return lock

    def _get_stop_event(self) -> threading.Event:
        """按插件实例惰性获取停止事件，用于取消后台异步任务。"""
        event = self.__dict__.get("_instance_stop_event")
        if event is None:
            event = threading.Event()
            self.__dict__["_instance_stop_event"] = event
        return event

    def _get_fallback_timers(self) -> Dict[str, threading.Timer]:
        """按实例保存测试/降级模式下的一次性 Timer，便于 stop_service 清理。"""
        timers = self.__dict__.get("_instance_fallback_timers")
        if timers is None:
            timers = {}
            self.__dict__["_instance_fallback_timers"] = timers
        return timers

    def init_plugin(self, config: Optional[dict] = None) -> None:
        """初始化或重载插件配置。"""
        self.stop_service()
        self._get_stop_event().clear()

        config = config or {}
        self._enabled = bool(config.get("enabled"))
        base_url = str(config.get("base_url") or "").strip().rstrip("/")
        self._base_url = base_url or self.DEFAULT_BASE_URL
        self._token = str(config.get("token") or "").strip()
        self._cron = str(config.get("cron") or "0 8 * * *").strip()
        self._sign_content = str(config.get("sign_content") or "").strip()
        self._notify = bool(config.get("notify", True))
        onlyonce = bool(config.get("onlyonce"))
        self._show_sidebar = bool(config.get("show_sidebar", True))
        self._random_saying = bool(config.get("random_saying", False))
        saying_url = str(config.get("random_saying_url") or "").strip().rstrip("/")
        self._random_saying_url = saying_url or self.DEFAULT_SAYING_URL

        if self._enabled:
            valid_cron, cron_err = self._validate_cron(self._cron)
            if not valid_cron:
                logger.error(
                    f"Emos签到助手：Cron 配置无效（{cron_err}），未启动定时签到: {self._cron!r}"
                )

        self._onlyonce = False
        if onlyonce:
            logger.info("Emos签到助手：立即运行一次")
            self._update_config()
            self._schedule_once_job(
                "sign_in_once",
                self.sign_in,
                f"{self.plugin_name}立即签到",
                delay_seconds=3,
            )
        elif self._enabled and self._token:
            self._validate_token()

    def get_state(self) -> bool:
        return self._enabled

    @staticmethod
    def get_render_mode() -> Tuple[str, str]:
        return "vue", "dist/assets"

    @staticmethod
    def get_command() -> List[Dict[str, Any]]:
        """当前插件不注册远程命令。"""
        return []

    def get_form(self) -> Tuple[List[dict], Dict[str, Any]]:
        return [], {
            "enabled": False,
            "base_url": self.DEFAULT_BASE_URL,
            "token": "",
            "cron": "0 8 * * *",
            "sign_content": "",
            "notify": True,
            "onlyonce": False,
            "show_sidebar": True,
            "random_saying": False,
            "random_saying_url": self.DEFAULT_SAYING_URL,
        }

    def get_page(self) -> List[dict]:
        stats = self.get_data(self.DATA_KEY_STATS) or {}
        today_str = self._today_str()
        signed_today = stats.get("last_signin_date") == today_str
        total_signins = stats.get("total_signins", 0)
        total_carrots = stats.get("total_carrots", 0)
        continuous_days = stats.get("continuous_days", 0)

        return [
            {
                "component": "VAlert",
                "props": {
                    "type": "success" if self._enabled else "warning",
                    "variant": "tonal",
                    "density": "compact",
                    "text": f"插件状态: {'已启用' if self._enabled else '已停用'}",
                },
            },
            {
                "component": "VAlert",
                "props": {
                    "type": "success" if self._token else "warning",
                    "variant": "tonal",
                    "density": "compact",
                    "text": f"密钥配置: {'已配置' if self._token else '未配置'}",
                    "class": "mt-3",
                },
            },
            {
                "component": "VAlert",
                "props": {
                    "type": "success" if signed_today else "info",
                    "variant": "tonal",
                    "density": "compact",
                    "text": f"今日签到: {'已完成' if signed_today else '待签到'}",
                    "class": "mt-3",
                },
            },
            {
                "component": "VRow",
                "props": {"class": "mt-4"},
                "content": [
                    self._stat_card("累计签到", f"{total_signins} 次"),
                    self._stat_card("累计萝卜", f"{total_carrots} 🥕"),
                    self._stat_card("连续签到", f"{continuous_days} 天"),
                ],
            },
            {
                "component": "VAlert",
                "props": {
                    "type": "info",
                    "variant": "tonal",
                    "density": "compact",
                    "text": (
                        f"签到时间: {self._cron} | 通知: {'开' if self._notify else '关'} "
                        f"| 接口: {self._base_url}"
                    ),
                    "class": "mt-3",
                },
            },
            {
                "component": "div",
                "props": {"class": "text-caption text-medium-emphasis mt-4 text-center"},
                "text": (
                    "点击插件卡片齿轮可修改配置；"
                    "状态页缓存 6 小时（跨日自动失效），打开/刷新时若过期会自动回源。"
                ),
            },
        ]

    @staticmethod
    def _stat_card(title: str, value: str) -> dict:
        return {
            "component": "VCol",
            "props": {"cols": 4},
            "content": [
                {
                    "component": "VCard",
                    "props": {"variant": "outlined"},
                    "content": [
                        {
                            "component": "VCardText",
                            "props": {},
                            "content": [
                                {
                                    "component": "div",
                                    "props": {"class": "text-caption text-medium-emphasis"},
                                    "text": title,
                                },
                                {
                                    "component": "div",
                                    "props": {"class": "text-h5 font-weight-bold"},
                                    "text": value,
                                },
                            ],
                        }
                    ],
                },
            ],
        }

    def get_sidebar_nav(self) -> List[Dict[str, Any]]:
        if not self.get_state() or not self._show_sidebar:
            return []
        return [
            {
                "nav_key": "main",
                "title": "Emos签到助手",
                "icon": "mdi-calendar-check",
                "section": "system",
                "permission": "manage",
                "order": 51,
            },
            {
                "nav_key": "history",
                "title": "签到历史",
                "icon": "mdi-history",
                "section": "system",
                "permission": "manage",
                "order": 52,
            },
        ]

    def get_api(self) -> List[Dict[str, Any]]:
        return [
            {
                "path": "/status",
                "endpoint": self.get_status_api,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "获取签到状态（缓存 miss 或跨日自动回源）",
                "response_model": schemas.Response[PluginStatusData],
            },
            {
                "path": "/sign",
                "endpoint": self.trigger_sign_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "手动执行签到",
                "response_model": schemas.Response[TriggerSignData],
            },
            {
                "path": "/refresh_status",
                "endpoint": self.refresh_status_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "强制刷新签到状态",
                "response_model": schemas.Response[PluginStatusData],
            },
            {
                "path": "/history",
                "endpoint": self.get_history_api,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "获取签到历史",
                "response_model": schemas.Response[SignHistoryData],
            },
            {
                "path": "/set_cron",
                "endpoint": self.set_cron_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "设置签到时间",
                "response_model": schemas.Response[SetCronData],
            },
        ]

    def get_service(self) -> List[Dict[str, Any]]:
        """注册周期定时签到服务，交由 MoviePilot 宿主调度器统一管理。"""
        if not self.get_state():
            return []
        valid_cron, _ = self._validate_cron(self._cron)
        if not valid_cron:
            return []
        return [
            {
                "id": f"{self._plugin_id}.sign_in",
                "name": f"{self.plugin_name}定时签到",
                "trigger": CronTrigger.from_crontab(self._cron, timezone=TZ_CST),
                "func": self.sign_in,
                "kwargs": {},
            }
        ]

    def stop_service(self) -> None:
        """停止一次性任务并释放插件内辅助定时器资源。"""
        self._get_stop_event().set()
        remove_once = getattr(scheduler_sdk, "remove_plugin_once_job", None)
        if callable(remove_once):
            for job_id in ("sign_in_once", "validate_token"):
                try:
                    remove_once(self._plugin_id, job_id)
                except Exception as e:
                    logger.debug(f"Emos签到助手：移除一次性任务 {job_id} 异常 - {e}")

        timers = self._get_fallback_timers()
        for timer in list(timers.values()):
            try:
                timer.cancel()
            except Exception:
                pass
        timers.clear()

    def _schedule_once_job(
        self,
        job_id: str,
        func: Any,
        name: str,
        delay_seconds: int = 3,
    ) -> None:
        """优先委托宿主调度器执行一次性任务；未运行调度器时降级为可取消 Timer。"""
        add_once = getattr(scheduler_sdk, "add_plugin_once_job", None)
        if callable(add_once):
            try:
                scheduled = add_once(
                    self._plugin_id,
                    job_id,
                    func,
                    name,
                    delay_seconds=delay_seconds,
                )
                if scheduled:
                    return
            except Exception as e:
                logger.debug(f"Emos签到助手：宿主一次性任务注册异常 ({job_id}) - {e}")

        timers = self._get_fallback_timers()
        old_timer = timers.pop(job_id, None)
        if old_timer is not None:
            try:
                old_timer.cancel()
            except Exception:
                pass

        stop_event = self._get_stop_event()

        def _runner() -> None:
            timers.pop(job_id, None)
            if stop_event.is_set():
                return
            func()

        timer = threading.Timer(max(0.1, float(delay_seconds)), _runner)
        timer.daemon = True
        timers[job_id] = timer
        timer.start()

    def _refresh_host_scheduler(self) -> bool:
        """通知宿主调度器重新同步当前插件的周期服务。"""
        update_fn = getattr(scheduler_sdk, "update_plugin_job", None)
        if callable(update_fn):
            try:
                update_fn(self._plugin_id)
                return bool(self.get_service())
            except Exception as e:
                logger.debug(f"Emos签到助手：SDK 刷新宿主调度器异常 - {e}")

        try:
            from app.scheduler import Scheduler

            Scheduler().update_plugin_job(self._plugin_id)
            return bool(self.get_service())
        except Exception as e:
            logger.debug(f"Emos签到助手：刷新宿主调度器异常 - {e}")
            return False

    def _update_config(self) -> None:
        self.update_config(
            {
                "enabled": self._enabled,
                "base_url": self._base_url,
                "token": self._token,
                "cron": self._cron,
                "sign_content": self._sign_content,
                "notify": self._notify,
                "onlyonce": self._onlyonce,
                "show_sidebar": self._show_sidebar,
                "random_saying": self._random_saying,
                "random_saying_url": self._random_saying_url,
            }
        )

    def _build_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Referer": f"{self._base_url}/",
        }

    def _request(self) -> RequestUtils:
        return RequestUtils(headers=self._build_headers(), proxies=settings.PROXY)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(TZ_CST)

    @classmethod
    def _today_str(cls) -> str:
        return cls._now().date().isoformat()

    @classmethod
    def _now_str(cls) -> str:
        return cls._now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _parse_cron_field_values(
        expr: str,
        min_val: int,
        max_val: int,
    ) -> Optional[Set[int]]:
        """解析不含通配符和步长的离散 Cron 字段（支持逗号和连字符范围）。"""
        values: Set[int] = set()
        for part in expr.split(","):
            part = part.strip()
            if not part:
                return None
            if "-" in part:
                bounds = part.split("-", 1)
                if len(bounds) != 2:
                    return None
                try:
                    start = int(bounds[0])
                    end = int(bounds[1])
                except ValueError:
                    return None
                if start > end or start < min_val or end > max_val:
                    return None
                values.update(range(start, end + 1))
            else:
                try:
                    val = int(part)
                except ValueError:
                    return None
                if val < min_val or val > max_val:
                    return None
                values.add(val)
        return values

    @classmethod
    def _validate_cron(cls, cron: str) -> Tuple[bool, str]:
        """
        校验 5 位 Cron 表达式：
        - 禁止分/时包含 * 或 /，防止高频轮询触发 Emos 封号
        - 禁止 00:00（凌晨零点）执行，遵守 Emos API 约束
        """
        text = (cron or "").strip()
        if not text:
            return False, "Cron 表达式不能为空"

        parts = text.split()
        if len(parts) != 5:
            return False, "请使用 5 位标准 Cron 格式，如 0 8 * * *"

        minute_expr, hour_expr = parts[0], parts[1]
        if any(ch in minute_expr for ch in ("*", "/")) or any(
            ch in hour_expr for ch in ("*", "/")
        ):
            return (
                False,
                "禁止在分钟或小时字段使用 * 或 /（高频轮询可能导致封号），请指定具体时刻，如 0 8 * * *",
            )

        minutes = cls._parse_cron_field_values(minute_expr, 0, 59)
        hours = cls._parse_cron_field_values(hour_expr, 0, 23)
        if minutes is None or hours is None:
            return False, f"Cron 时间字段无效: {text}"

        if 0 in minutes and 0 in hours:
            return False, "禁止将签到时间设置为 0:00（凌晨），请避开 0 点（例如 15 8 * * *）"

        try:
            CronTrigger.from_crontab(text, timezone=TZ_CST)
        except Exception:
            try:
                CronTrigger.from_crontab(text)
            except Exception as e:
                return False, f"Cron 表达式无效: {e}"

        return True, ""

    @classmethod
    def _is_valid_cron(cls, cron: str) -> bool:
        valid, _ = cls._validate_cron(cron)
        return valid

    def _validate_token(self) -> None:
        token_key = f"{self._base_url}|{self._token}"
        if self.__dict__.get("_validated_token_key") == token_key:
            return

        stop_event = self._get_stop_event()

        def _check() -> None:
            if stop_event.is_set():
                return
            try:
                req = self._request()
                res = req.get_res(f"{self._base_url}/api/sign/check")
                if stop_event.is_set():
                    return
                if res is not None and res.status_code == 200:
                    self.__dict__["_validated_token_key"] = token_key
                    logger.info("Emos签到助手：Token 验证成功")
                    return
                code = res.status_code if res is not None else "None"
                logger.warning(f"Emos签到助手：Token 验证失败，状态码: {code}")
                if self._notify and not stop_event.is_set():
                    self.post_message(
                        title="Emos签到助手",
                        mtype=NotificationType.SiteMessage,
                        text="Token 验证失败，请检查密钥配置。",
                    )
            except Exception:
                if not stop_event.is_set():
                    logger.warning("Emos签到助手：Token 验证异常，请检查网络和接口地址")

        self._schedule_once_job(
            "validate_token",
            _check,
            f"{self.plugin_name}Token校验",
            delay_seconds=1,
        )

    def sign_in(self) -> Dict[str, Any]:
        """执行签到流程并返回 SignResultData 字典（供调度器或内部调用）。"""
        return self._sign_in_impl().model_dump()

    def _sign_in_impl(self) -> SignResultData:
        if not self._token:
            logger.warning("Emos签到助手：未配置 Token，无法签到")
            return SignResultData(action=ACTION_SKIPPED, message="未配置 Token，无法签到")

        with self._get_sign_lock():
            stats = self.get_data(self.DATA_KEY_STATS) or {}
            today_str = self._today_str()

            if stats.get("last_signin_date") == today_str:
                logger.info("Emos签到助手：今日已签到（本地记录），跳过")
                return SignResultData(
                    action=ACTION_ALREADY,
                    message="今日已签到（本地记录）",
                    continuous_days=stats.get("continuous_days"),
                )

            try:
                req = self._request()
                user_data, fetch_err = self._fetch_user_info(
                    req, force=True, with_error=True
                )
                if user_data is None:
                    msg = fetch_err or "Token 验证失败或网络异常，签到未执行"
                    logger.error(f"Emos签到助手：{msg}")
                    self._notify_if_enabled(
                        msg
                        if ("Token" in msg or "Cloudflare" in msg)
                        else f"获取用户信息失败：{msg}"
                    )
                    return SignResultData(action=ACTION_FAILED, message=msg)

                sign_info = user_data.get("sign")
                if sign_info is not None:
                    logger.info("Emos签到助手：今日已签到（API 返回 sign 非 null）")
                    self._mark_signed_today(stats, today_str, sign_info)
                    detail = self._extract_sign_detail(sign_info)
                    return SignResultData(
                        action=ACTION_ALREADY,
                        message="今日已签到（服务端）",
                        continuous_days=detail.get("continuous_days")
                        or stats.get("continuous_days"),
                        carrot_earned=self._safe_int(detail.get("earn_point")),
                        sign_index=detail.get("sign_index"),
                        timestamp=detail.get("sign_at"),
                    )

                actual_content = self._resolve_sign_content()
                sign_url = f"{self._base_url}/api/user/sign"
                if actual_content:
                    sign_url += f"?content={quote(actual_content)}"

                # 模拟人类操作延迟（在锁内执行以阻止并发重复签到请求）
                delay = random.uniform(2, 5)
                logger.info(f"Emos签到助手：等待 {delay:.1f}s 后执行签到...")
                time.sleep(delay)

                if self._get_stop_event().is_set():
                    return SignResultData(action=ACTION_SKIPPED, message="插件已停止，取消签到")

                sign_res = self._put_sign_with_retry(req, sign_url, actual_content)

                if sign_res is not None and sign_res.status_code == 401:
                    msg = "Token 已失效，请重新获取密钥"
                    logger.error(f"Emos签到助手：{msg}")
                    self._notify_if_enabled(msg)
                    return SignResultData(
                        action=ACTION_FAILED, message=msg, http_status=401
                    )

                if sign_res is not None and sign_res.status_code == 422:
                    body = self._safe_body(sign_res)
                    kind = self._classify_422_response(body)
                    if kind == "already":
                        logger.info(
                            f"Emos签到助手：判定为今日已签到（422 重复签到），响应: {body}"
                        )
                        verify_user = self._fetch_user_info(req, force=True)
                        verify_sign = (
                            verify_user.get("sign")
                            if isinstance(verify_user, dict)
                            else None
                        )
                        self._mark_signed_today(stats, today_str, verify_sign)
                        return SignResultData(
                            action=ACTION_ALREADY,
                            message="今日已签到（服务端重复）",
                            http_status=422,
                            details={"response": body},
                        )
                    if kind == "unknown":
                        # 未知 422 响应不能盲判为成功，先回源 /api/user 权威核实
                        verify_user = self._fetch_user_info(req, force=True)
                        verify_sign = (
                            verify_user.get("sign")
                            if isinstance(verify_user, dict)
                            else None
                        )
                        if verify_sign is not None:
                            logger.info(
                                f"Emos签到助手：422 后回源核实今日已签到，响应: {body}"
                            )
                            self._mark_signed_today(stats, today_str, verify_sign)
                            return SignResultData(
                                action=ACTION_ALREADY,
                                message="今日已签到（服务端核实）",
                                http_status=422,
                                details={"response": body},
                            )

                if sign_res is None or sign_res.status_code != 200:
                    status_code = (
                        sign_res.status_code if sign_res is not None else "None"
                    )
                    body = self._safe_body(sign_res) if sign_res is not None else ""
                    logger.error(
                        f"Emos签到助手：签到请求失败，HTTP {status_code}"
                        + (f"，响应: {body}" if body else "")
                    )
                    notify = f"签到失败，HTTP 状态码: {status_code}"
                    if status_code == 401:
                        notify = "Token 已失效，请重新获取密钥"
                    elif status_code == 403:
                        notify = "请求被拒绝（403，可能触发 Cloudflare 防护），建议将接口地址改为 https://api.emos.best"
                    elif status_code == 422:
                        notify = f"签到被拒绝（422）：{body or '参数校验失败'}"
                    self._notify_if_enabled(notify)
                    return SignResultData(
                        action=ACTION_FAILED,
                        message=notify,
                        http_status=status_code,
                        details={"response": body},
                    )

                sign_data, parse_err = self._parse_json_dict(sign_res)
                if sign_data is None:
                    msg = parse_err or "签到响应解析失败"
                    logger.error(f"Emos签到助手：{msg}")
                    self._notify_if_enabled(msg)
                    return SignResultData(
                        action=ACTION_FAILED,
                        message=msg,
                        http_status=sign_res.status_code,
                        details={"response": self._safe_body(sign_res)},
                    )

                detail = self._extract_sign_detail(sign_data)

                # 回源刷新一次 /api/user，更新缓存并兜底补全 PUT 响应缺失的明细字段
                fresh_user = self._fetch_user_info(req, force=True)
                fresh_detail = (
                    self._extract_sign_detail(fresh_user.get("sign"))
                    if isinstance(fresh_user, dict) and fresh_user.get("sign")
                    else {}
                )

                carrot_raw = detail.get("earn_point")
                if carrot_raw is None:
                    carrot_raw = self._extract_carrot(sign_data)
                if not carrot_raw and fresh_detail.get("earn_point") is not None:
                    carrot_raw = fresh_detail.get("earn_point")
                carrot_earned = self._safe_int(carrot_raw)
                if carrot_earned == 0:
                    logger.warning(
                        "Emos签到助手：未能从签到响应中提取萝卜数量，"
                        f"原始响应: {str(sign_data)[:500]}"
                    )

                continuous_days = detail.get("continuous_days")
                if continuous_days is None:
                    continuous_days = fresh_detail.get("continuous_days")

                sign_index = detail.get("sign_index")
                if sign_index is None:
                    sign_index = fresh_detail.get("sign_index")

                sign_at = detail.get("sign_at") or fresh_detail.get("sign_at")
                record_timestamp = sign_at or self._now_str()

                record = {
                    "date": today_str,
                    "carrot_earned": carrot_earned,
                    "content": actual_content,
                    "timestamp": record_timestamp,
                    "continuous_days": continuous_days,
                    "sign_index": sign_index,
                }
                self._upsert_history(record)

                stats["last_signin_date"] = today_str
                stats["total_signins"] = stats.get("total_signins", 0) + 1
                stats["total_carrots"] = stats.get("total_carrots", 0) + carrot_earned
                if continuous_days is not None:
                    stats["continuous_days"] = continuous_days
                self.save_data(self.DATA_KEY_STATS, stats)

                logger.info(
                    f"Emos签到助手：签到成功，获得 {carrot_earned} 萝卜"
                    + (
                        f"，连续 {continuous_days} 天"
                        if continuous_days is not None
                        else ""
                    )
                )

                if self._notify:
                    lines = [
                        "签到成功！",
                        f"今日获得: {carrot_earned} 萝卜",
                        f"累计签到: {stats['total_signins']} 次",
                        f"累计萝卜: {stats['total_carrots']}",
                    ]
                    if continuous_days is not None:
                        lines.append(f"连续签到: {continuous_days} 天")
                    self.post_message(
                        title="Emos签到助手",
                        mtype=NotificationType.SiteMessage,
                        text="\n".join(lines),
                    )

                return SignResultData(
                    action=ACTION_SIGNED,
                    message="签到成功",
                    carrot_earned=carrot_earned,
                    continuous_days=continuous_days,
                    sign_index=sign_index,
                    timestamp=record_timestamp,
                    content=actual_content,
                    http_status=200,
                )
            except Exception as e:
                logger.error(f"Emos签到助手：签到异常 - {e}")
                self._notify_if_enabled(f"签到异常: {e}")
                return SignResultData(action=ACTION_FAILED, message=str(e))

    def _saying_request(self) -> RequestUtils:
        """构造一言 API 请求客户端（复用宿主代理配置）。"""
        return RequestUtils(
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
            },
            proxies=settings.PROXY,
        )

    @staticmethod
    def _extract_saying_text(payload: Any) -> str:
        """解析多种一言响应形态并折叠换行空白。"""
        if payload is None:
            return ""
        if isinstance(payload, str):
            return " ".join(payload.split())
        if not isinstance(payload, dict):
            return ""

        item = payload.get("item")
        if not isinstance(item, dict):
            item = {}
        data = payload.get("data")
        if not isinstance(data, dict):
            data = {}

        candidates = [
            item.get("content"),
            item.get("text"),
            item.get("hitokoto"),
            payload.get("content"),
            payload.get("text"),
            payload.get("hitokoto"),
            payload.get("saying"),
            data.get("content"),
            data.get("text"),
            data.get("hitokoto"),
        ]
        for raw in candidates:
            if raw is None:
                continue
            text = " ".join(str(raw).split())
            if text:
                return text
        return ""

    @classmethod
    def _saying_score(cls, text: str) -> int:
        """优先选择本身不超过 10 字符的完整中文短句，避免截断。"""
        if not text:
            return -10_000
        s = text.strip()
        cjk = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
        score = cjk * 10
        if cjk == 0:
            score -= 50
        if 1 <= len(s) <= cls.SIGN_CONTENT_MAX_LENGTH:
            score += 100
        else:
            score -= (len(s) - cls.SIGN_CONTENT_MAX_LENGTH) * 10
        return score

    @classmethod
    def _append_length_query(
        cls,
        url: str,
        *,
        include_min_length: bool = False,
    ) -> str:
        """在请求 URL 上强制附加 max_length<=SIGN_CONTENT_MAX_LENGTH 参数。"""
        parsed = urlparse(url)
        params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        max_len = cls.SIGN_CONTENT_MAX_LENGTH
        existing_max = params.get("max_length")
        try:
            if existing_max is None or int(existing_max) > max_len or int(existing_max) <= 0:
                params["max_length"] = str(max_len)
        except ValueError:
            params["max_length"] = str(max_len)
        if include_min_length and "min_length" not in params:
            params["min_length"] = "1"
        return urlunparse(parsed._replace(query=urlencode(params)))

    def _saying_candidate_urls(self) -> List[str]:
        """
        生成按优先级排序的一言候选端点列表，直接通过 API 参数限制在 10 字以内：
        - 默认及 Hitokoto 域名：直接传 min_length=1&max_length=10，服务端返回 10 字内完整句子
        - 历史 uapis.cn 配置：先尝试携带 max_length=10，若仍超长则自动回退到 Hitokoto 10 字内接口
        - 其他自定义接口：优先附加 max_length=10，不兼容时回退原始 URL
        """
        base = (self._random_saying_url or self.DEFAULT_SAYING_URL).strip().rstrip("/")
        if not base:
            base = self.DEFAULT_SAYING_URL

        parsed = urlparse(base)
        host = (parsed.netloc or "").lower()
        hitokoto_primary = self._append_length_query(
            f"{self.DEFAULT_SAYING_URL}/", include_min_length=True
        )
        hitokoto_mirror = self._append_length_query(
            f"{self.HITOKOTO_FALLBACK_URL}/", include_min_length=True
        )

        if "hitokoto.cn" in host:
            url_with_limit = self._append_length_query(
                base if parsed.path else f"{base}/",
                include_min_length=True,
            )
            urls = [url_with_limit]
            for fallback in (hitokoto_primary, hitokoto_mirror):
                if fallback not in urls:
                    urls.append(fallback)
            return urls

        if "uapis.cn" in host:
            uapis_endpoint = base if "/api/" in parsed.path else f"{base}/api/v1/saying"
            return [
                self._append_length_query(uapis_endpoint),
                hitokoto_primary,
                hitokoto_mirror,
            ]

        custom_with_limit = self._append_length_query(base)
        urls = [custom_with_limit]
        if base not in urls:
            urls.append(base)
        return urls

    def _fetch_random_saying(self) -> str:
        """抓取 10 字以内的短中文一言；全部端点失败时返回空字符串。"""
        urls = self._saying_candidate_urls()
        best_text = ""
        best_score = -10_000
        req = self._saying_request()

        for url in urls:
            try:
                logger.info(f"Emos签到助手：请求一言 {url}")
                res = req.get_res(url=url)
                if res is None:
                    logger.warning(f"Emos签到助手：一言无响应: {url}")
                    continue
                if res.status_code == 429:
                    logger.warning(f"Emos签到助手：一言限流 429，尝试下一接口: {url}")
                    time.sleep(0.4)
                    continue
                if res.status_code != 200:
                    body = self._safe_body(res)
                    logger.warning(
                        f"Emos签到助手：一言 HTTP {res.status_code}: {url}"
                        + (f" body={body[:120]}" if body else "")
                    )
                    continue

                payload: Any = None
                try:
                    payload = res.json()
                except Exception:
                    payload = (res.text or "").strip()

                text = self._extract_saying_text(payload)
                if not text:
                    logger.warning(f"Emos签到助手：一言响应无法解析: {url}")
                    continue

                score = self._saying_score(text)
                logger.info(
                    f"Emos签到助手：一言候选 score={score} len={len(text)}: {text[:40]!r}"
                )
                if score > best_score:
                    best_score = score
                    best_text = text
                # 仅当直接命中 <=10 字完整短句（优先中文）时提前结束
                if (
                    1 <= len(text) <= self.SIGN_CONTENT_MAX_LENGTH
                    and any("\u4e00" <= ch <= "\u9fff" for ch in text)
                ):
                    break
            except Exception as e:
                logger.warning(f"Emos签到助手：一言请求异常 {url} - {e}")
                continue

        if best_text:
            logger.info(f"Emos签到助手：一言选定: {best_text!r}")
        else:
            logger.warning("Emos签到助手：所有一言接口均失败")
        return best_text

    def _resolve_sign_content(self) -> str:
        """计算最终签到附言并截断至 Emos API 限制（10 字符）。"""
        static = (self._sign_content or "").strip()
        actual_content = static

        if self._random_saying:
            fetched = self._fetch_random_saying()
            if fetched:
                actual_content = fetched
            else:
                logger.warning(
                    "Emos签到助手：一言获取失败，"
                    + (
                        f"回退静态附言: {static!r}"
                        if static
                        else "且无静态附言，将以空 content 签到"
                    )
                )
                actual_content = static

        if actual_content and len(actual_content) > self.SIGN_CONTENT_MAX_LENGTH:
            truncated = actual_content[: self.SIGN_CONTENT_MAX_LENGTH]
            logger.info(
                f"Emos签到助手：签到附言超过 {self.SIGN_CONTENT_MAX_LENGTH} 字符限制，"
                f"截断: {actual_content!r} -> {truncated!r}"
            )
            actual_content = truncated

        if actual_content:
            logger.info(f"Emos签到助手：最终签到附言: {actual_content!r}")
        else:
            logger.info("Emos签到助手：最终签到附言为空（默认签到）")
        return actual_content or ""

    def _put_sign_with_retry(
        self, req: RequestUtils, sign_url: str, actual_content: str
    ):
        """
        执行 PUT 签到并在重定向时手动保持 PUT 方法；
        每次重试从初始 sign_url 重新发起，仅对网络异常及 502/503/504 退避重试。
        """
        sign_res = None
        for attempt in range(1, self.SIGN_MAX_RETRIES + 1):
            current_url = sign_url
            logger.info(f"Emos签到助手：签到请求 第{attempt}次 PUT {current_url}")
            try:
                sign_res = req.put_res(
                    current_url, raise_exception=True, allow_redirects=False
                )
                redirects = 0
                while (
                    sign_res is not None
                    and sign_res.status_code in (301, 302, 303, 307, 308)
                    and redirects < self.SIGN_MAX_REDIRECTS
                ):
                    location = sign_res.headers.get("Location", "")
                    if not location:
                        break
                    current_url = urljoin(current_url, location)
                    parsed = urlparse(current_url)
                    if not parsed.query and actual_content:
                        current_url = urlunparse(
                            parsed._replace(query=urlencode({"content": actual_content}))
                        )
                    logger.info(
                        f"Emos签到助手：签到请求重定向到 {current_url}（保持 PUT）"
                    )
                    sign_res = req.put_res(
                        current_url, raise_exception=True, allow_redirects=False
                    )
                    redirects += 1
            except Exception as e:
                logger.error(
                    f"Emos签到助手：第{attempt}次签到请求异常: {type(e).__name__}: {e}"
                )
                sign_res = None

            if sign_res is not None and sign_res.status_code == 401:
                logger.error("Emos签到助手：Token 已失效（401），停止重试")
                break
            if (
                sign_res is not None
                and sign_res.status_code in (502, 503, 504)
                and attempt < self.SIGN_MAX_RETRIES
            ):
                logger.warning(
                    f"Emos签到助手：第{attempt}次签到遭遇网关错误 HTTP {sign_res.status_code}，准备重试"
                )
                sign_res = None
            elif sign_res is not None:
                break

            if attempt < self.SIGN_MAX_RETRIES:
                wait = 3 * attempt
                logger.info(f"Emos签到助手：等待 {wait}s 后重试...")
                time.sleep(wait)
            else:
                logger.error("Emos签到助手：签到请求多次均失败，请检查网络或 Emos 服务状态")
        return sign_res

    def _mark_signed_today(self, stats: dict, today_str: str, sign_info: Any) -> None:
        """同步服务端已签到状态至本地统计与当日历史记录。"""
        already_recorded_date = stats.get("last_signin_date") == today_str
        stats["last_signin_date"] = today_str
        detail = self._extract_sign_detail(sign_info if isinstance(sign_info, dict) else {})
        if detail.get("continuous_days") is not None:
            stats["continuous_days"] = detail["continuous_days"]

        history = self.get_data(self.DATA_KEY_HISTORY) or []
        has_today_history = any(h.get("date") == today_str for h in history)
        if not already_recorded_date and not has_today_history:
            carrot_earned = self._safe_int(detail.get("earn_point"))
            record = {
                "date": today_str,
                "carrot_earned": carrot_earned,
                "content": "",
                "timestamp": detail.get("sign_at") or self._now_str(),
                "continuous_days": detail.get("continuous_days"),
                "sign_index": detail.get("sign_index"),
            }
            self._upsert_history(record)
            stats["total_signins"] = stats.get("total_signins", 0) + 1
            stats["total_carrots"] = stats.get("total_carrots", 0) + carrot_earned

        self.save_data(self.DATA_KEY_STATS, stats)

    def _upsert_history(self, record: dict) -> None:
        """按日期去重更新签到历史，保留最近 HISTORY_MAX_DAYS 天。"""
        history = self.get_data(self.DATA_KEY_HISTORY) or []
        date_key = record.get("date")
        history = [h for h in history if h.get("date") != date_key]
        history.insert(0, record)
        if len(history) > self.HISTORY_MAX_DAYS:
            history = history[: self.HISTORY_MAX_DAYS]
        self.save_data(self.DATA_KEY_HISTORY, history)

    def _notify_if_enabled(self, text: str) -> None:
        if self._notify:
            self.post_message(
                title="Emos签到助手",
                mtype=NotificationType.SiteMessage,
                text=text,
            )

    @staticmethod
    def _safe_int(value: Any, default: int = 0) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _safe_body(res) -> str:
        try:
            return (res.text or "")[:500]
        except Exception:
            return ""

    @classmethod
    def _parse_json_dict(cls, res) -> Tuple[Optional[dict], Optional[str]]:
        """安全解析 JSON 字典响应，识别 Cloudflare HTML 防护页等非 JSON 内容。"""
        try:
            content_type = ""
            headers = getattr(res, "headers", None)
            if headers:
                content_type = str(headers.get("Content-Type") or "").lower()
            data = res.json()
            if not isinstance(data, dict):
                return None, "接口返回了非对象 JSON 数据"
            return data, None
        except Exception:
            body = cls._safe_body(res).lstrip()
            if "text/html" in content_type or body.startswith("<"):
                return (
                    None,
                    "接口返回了 HTML 页面（可能触发 Cloudflare 防护），建议将接口地址改为 https://api.emos.best",
                )
            return None, "接口返回了非 JSON 响应"

    @staticmethod
    def _classify_422_response(body: str) -> str:
        """区分 422 响应属于参数校验失败、明确重复签到还是未知原因。"""
        body_l = (body or "").lower()

        validation_hints = (
            "content",
            "字符",
            "不能大于",
            "大于 10",
            "大于10",
            "too long",
            "max length",
            "validation",
            "invalid",
            "参数",
            "格式",
        )
        if any(h in body_l or h in body for h in validation_hints):
            return "validation"

        already_hints = (
            "已签到",
            "已经签到",
            "重复签到",
            "签过",
            "already",
            "signed",
            "duplicate",
            "today",
        )
        if any(h in body_l or h in body for h in already_hints):
            return "already"

        return "unknown"

    @classmethod
    def _is_already_signed_response(cls, sign_res) -> bool:
        """兼容判断明确属于重复签到的 422 响应。"""
        if sign_res is None or sign_res.status_code != 422:
            return False
        return cls._classify_422_response(cls._safe_body(sign_res)) == "already"

    @staticmethod
    def _unwrap_payload(response_data: Any) -> dict:
        if not isinstance(response_data, dict):
            return {}
        for key in ("data", "response", "result", "sign"):
            inner = response_data.get(key)
            if isinstance(inner, dict) and any(
                k in inner
                for k in (
                    "earn_point",
                    "continuous_days",
                    "sign_at",
                    "sign_index",
                    "carrot",
                )
            ):
                return inner
        return response_data

    @classmethod
    def _extract_sign_detail(cls, response_data: Any) -> dict:
        """提取签到明细（earn_point / continuous_days / sign_index / sign_at）。"""
        payload = cls._unwrap_payload(response_data)
        if not isinstance(payload, dict):
            return {}
        result: Dict[str, Any] = {}
        for key in ("earn_point", "continuous_days", "sign_index", "sign_at"):
            val = payload.get(key)
            if val is not None:
                result[key] = val
        if not result and isinstance(response_data, dict):
            for key in ("earn_point", "continuous_days", "sign_index", "sign_at"):
                val = response_data.get(key)
                if val is not None:
                    result[key] = val
        return result

    @classmethod
    def _extract_carrot(cls, response_data: dict) -> int:
        if not isinstance(response_data, dict):
            return 0
        carrot_keys = (
            "carrot",
            "carrots",
            "carrot_earned",
            "earned",
            "point",
            "points",
            "earn_point",
            "reward",
            "amount",
            "value",
            "gain",
            "bonus",
            "credit",
            "credits",
            "obtain",
        )

        def _from_dict(d: dict) -> Optional[int]:
            for key in carrot_keys:
                val = d.get(key)
                if val is not None:
                    try:
                        return int(val)
                    except (ValueError, TypeError):
                        pass
            return None

        found = _from_dict(response_data)
        if found is not None:
            return found

        for outer in ("data", "response", "sign", "reward", "result"):
            inner = response_data.get(outer)
            if isinstance(inner, dict):
                found = _from_dict(inner)
                if found is not None:
                    return found
                for sub in ("sign", "reward", "result"):
                    sub_obj = inner.get(sub)
                    if isinstance(sub_obj, dict):
                        found = _from_dict(sub_obj)
                        if found is not None:
                            return found
        return 0

    def _save_user_cache(self, user_info: dict, sign_detail: Any) -> None:
        """写入用户缓存；sign 为空时显式存 None，避免前端误判。"""
        if sign_detail is None:
            stored_sign = None
        elif isinstance(sign_detail, dict):
            stored_sign = sign_detail if sign_detail else None
        else:
            stored_sign = sign_detail

        cache = {
            "user_info": user_info or {},
            "sign_detail": stored_sign,
            "cached_at": self._now().isoformat(),
        }
        self.save_data(self.DATA_KEY_USER_CACHE, cache)

    def _load_user_cache(
        self, allow_expired: bool = False
    ) -> Tuple[Optional[dict], Any, Optional[str], bool]:
        """
        读取用户缓存，返回 (user_info, sign_detail, cached_at, expired)。
        跨东八区自然日即判定过期；allow_expired=True 允许返回基础用户信息但清空昨日 sign_detail。
        """
        cache = self.get_data(self.DATA_KEY_USER_CACHE) or {}
        if not cache or not cache.get("cached_at"):
            return None, None, None, False

        cached_at = cache.get("cached_at")
        try:
            cached_time = datetime.fromisoformat(cached_at)
            if cached_time.tzinfo is None:
                cached_time = cached_time.replace(tzinfo=TZ_CST)
            cached_cst = cached_time.astimezone(TZ_CST)
        except (ValueError, TypeError):
            return None, None, None, False

        now_cst = self._now()
        cross_day = cached_cst.date() != now_cst.date()
        ttl_expired = (now_cst - cached_cst).total_seconds() > self.USER_CACHE_TTL
        expired = cross_day or ttl_expired
        if expired and not allow_expired:
            return None, None, None, True

        sign_detail = None if cross_day else cache.get("sign_detail")
        return cache.get("user_info"), sign_detail, cached_at, expired

    @staticmethod
    def _extract_date_cst(ts: Any) -> Optional[str]:
        """从时间戳或日期字符串提取东八区 YYYY-MM-DD 日期。"""
        if not ts:
            return None
        text = str(ts).strip()
        if not text:
            return None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return text
        try:
            normalized = text.replace("Z", "+00:00").replace(" ", "T")
            dt = datetime.fromisoformat(normalized)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=TZ_CST)
            return dt.astimezone(TZ_CST).date().isoformat()
        except ValueError:
            match = re.match(r"^(\d{4}-\d{2}-\d{2})", text)
            return match.group(1) if match else None

    @classmethod
    def _is_sign_detail_for_today(
        cls,
        sign_detail: Any,
        today_str: str,
        cached_at: Optional[str] = None,
    ) -> bool:
        """校验 sign_detail 是否属于当前东八区业务日。"""
        if not isinstance(sign_detail, dict) or not sign_detail:
            return False
        ts = (
            sign_detail.get("sign_at")
            or sign_detail.get("created_at")
            or sign_detail.get("date")
        )
        if ts:
            return cls._extract_date_cst(ts) == today_str
        if cached_at:
            return cls._extract_date_cst(cached_at) == today_str
        return False

    def _fetch_user_info(
        self,
        req: RequestUtils,
        force: bool = False,
        with_error: bool = False,
    ):
        """请求 /api/user（force=False 时优先命中未过期缓存）。"""
        if not force:
            user_info, _, _, expired = self._load_user_cache()
            if user_info is not None and not expired:
                return (user_info, None) if with_error else user_info

        if not self._token:
            return (None, "未配置 Token") if with_error else None

        try:
            res = req.get_res(f"{self._base_url}/api/user")
            if res is None:
                return (None, "网络异常，/api/user 无响应") if with_error else None
            if res.status_code == 401:
                return (None, "Token 已失效（401）") if with_error else None
            if res.status_code == 403:
                msg = "请求被拒绝（403，可能触发 Cloudflare 防护），建议改用 https://api.emos.best"
                logger.warning(f"Emos签到助手：{msg}")
                return (None, msg) if with_error else None
            if res.status_code != 200:
                msg = f"/api/user HTTP {res.status_code}"
                logger.warning(f"Emos签到助手：{msg}")
                return (None, msg) if with_error else None

            user_info, parse_err = self._parse_json_dict(res)
            if user_info is None:
                msg = parse_err or "/api/user 响应解析失败"
                logger.warning(f"Emos签到助手：{msg}")
                return (None, msg) if with_error else None

            self.__dict__["_validated_token_key"] = f"{self._base_url}|{self._token}"
            sign_detail = user_info.get("sign")
            self._save_user_cache(user_info, sign_detail)
            return (user_info, None) if with_error else user_info
        except Exception as e:
            logger.warning(f"Emos签到助手：获取用户信息失败 - {e}")
            return (None, str(e)) if with_error else None

    def _build_status_payload(
        self,
        user_info: Optional[dict],
        sign_detail: Any,
        cached_at: Optional[str],
        is_cached: bool,
        last_sign: Optional[SignResultData] = None,
    ) -> PluginStatusData:
        stats = self.get_data(self.DATA_KEY_STATS) or {}
        today_str = self._today_str()
        signed_today = stats.get("last_signin_date") == today_str

        valid_today_sign = self._is_sign_detail_for_today(
            sign_detail, today_str, cached_at=cached_at
        )
        if not signed_today and valid_today_sign:
            signed_today = True

        user_info_model: Optional[EmosUserInfoData] = None
        if isinstance(user_info, dict) and user_info:
            user_info_model = EmosUserInfoData(
                pseudonym=user_info.get("pseudonym"),
                size_upload=user_info.get("size_upload"),
                invite_remaining=user_info.get("invite_remaining"),
            )

        return PluginStatusData(
            enabled=self._enabled,
            token_configured=bool(self._token),
            signed_today=signed_today,
            sign_status=sign_detail if valid_today_sign else None,
            stats=SignStatsData(
                total_signins=stats.get("total_signins", 0),
                total_carrots=stats.get("total_carrots", 0),
                last_signin_date=stats.get("last_signin_date"),
                continuous_days=stats.get("continuous_days", 0),
            ),
            config=SignConfigSummaryData(
                base_url=self._base_url,
                cron=self._cron,
                sign_content=self._sign_content,
                notify=self._notify,
                random_saying=self._random_saying,
                random_saying_url=self._random_saying_url,
            ),
            user_info=user_info_model,
            cache=CacheInfoData(
                cached_at=cached_at,
                is_cached=is_cached,
                ttl_seconds=self.USER_CACHE_TTL,
            ),
            last_sign=last_sign,
        )

    def get_status_api(self) -> schemas.Response[PluginStatusData]:
        """获取状态接口：命中有效缓存时直接返回，过期或跨日时自动回源并支持断网兜底。"""
        try:
            user_info, sign_detail, cached_at, expired = self._load_user_cache()
            is_cached = user_info is not None and not expired

            if (user_info is None or expired) and self._token:
                req = self._request()
                fresh = self._fetch_user_info(req, force=True)
                if fresh is not None:
                    user_info2, sign_detail2, cached_at, _ = self._load_user_cache()
                    if user_info2 is not None:
                        user_info, sign_detail = user_info2, sign_detail2
                    else:
                        user_info = fresh
                        sign_detail = fresh.get("sign")
                    is_cached = False
                elif expired:
                    stale_user, stale_sign, stale_at, _ = self._load_user_cache(
                        allow_expired=True
                    )
                    if stale_user is not None:
                        user_info, sign_detail, cached_at = (
                            stale_user,
                            stale_sign,
                            stale_at,
                        )
                        is_cached = True

            data = self._build_status_payload(
                user_info=user_info,
                sign_detail=sign_detail,
                cached_at=cached_at,
                is_cached=is_cached,
            )
            return schemas.Response(success=True, message="", data=data)
        except Exception as e:
            logger.error(f"Emos签到助手：获取状态失败 - {e}")
            return schemas.Response(success=False, message=str(e), data=None)

    def refresh_status_api(self) -> schemas.Response[PluginStatusData]:
        """强制回源刷新用户与签到状态。"""
        try:
            if not self._token:
                return schemas.Response(success=False, message="未配置 Token", data=None)
            req = self._request()
            user_info, err = self._fetch_user_info(req, force=True, with_error=True)
            if user_info is None:
                return schemas.Response(
                    success=False,
                    message=err or "刷新失败，请检查网络或 Token",
                    data=None,
                )
            sign_info = user_info.get("sign")
            today_str = self._today_str()
            if sign_info is not None and self._is_sign_detail_for_today(
                sign_info, today_str, cached_at=self._now().isoformat()
            ):
                stats = self.get_data(self.DATA_KEY_STATS) or {}
                self._mark_signed_today(stats, today_str, sign_info)
            return self.get_status_api()
        except Exception as e:
            logger.error(f"Emos签到助手：刷新状态失败 - {e}")
            return schemas.Response(success=False, message=str(e), data=None)

    def trigger_sign_api(self) -> schemas.Response[TriggerSignData]:
        """手动执行一次签到并返回最新完整状态。"""
        try:
            result = self._sign_in_impl()
            status = self.get_status_api()
            status_data = (
                status.data if getattr(status, "success", False) and status.data else None
            )

            action = result.action
            message = result.message or ""
            if action == ACTION_SIGNED:
                message = message or "签到成功"
            elif action == ACTION_ALREADY:
                message = message or "今日已签到"
            elif action == ACTION_SKIPPED:
                message = message or "已跳过"
            elif action == ACTION_FAILED:
                message = message or "签到失败"

            if status_data is None:
                status_data = self._build_status_payload(
                    user_info=None,
                    sign_detail=None,
                    cached_at=None,
                    is_cached=False,
                )

            payload = TriggerSignData(
                **status_data.model_dump(exclude={"last_sign"}),
                last_sign=result,
                action=action,
                message=message,
            )
            success = action in (ACTION_SIGNED, ACTION_ALREADY)
            return schemas.Response(success=success, message=message, data=payload)
        except Exception as e:
            logger.error(f"Emos签到助手：手动签到失败 - {e}")
            return schemas.Response(success=False, message=str(e), data=None)

    def get_history_api(self) -> schemas.Response[SignHistoryData]:
        """查询签到历史记录。"""
        try:
            raw_history = self.get_data(self.DATA_KEY_HISTORY) or []
            records: List[SignHistoryRecord] = []
            for item in raw_history:
                if not isinstance(item, dict) or not item.get("date"):
                    continue
                records.append(
                    SignHistoryRecord(
                        date=str(item.get("date")),
                        carrot_earned=self._safe_int(item.get("carrot_earned")),
                        content=str(item.get("content") or ""),
                        timestamp=item.get("timestamp"),
                        continuous_days=item.get("continuous_days"),
                        sign_index=item.get("sign_index"),
                    )
                )
            return schemas.Response(
                success=True,
                message="",
                data=SignHistoryData(history=records, total=len(records)),
            )
        except Exception as e:
            logger.error(f"Emos签到助手：获取历史失败 - {e}")
            return schemas.Response(success=False, message=str(e), data=None)

    def set_cron_api(
        self,
        payload: Optional[SetCronRequest] = Body(default=None),
        cron: str = Query(default=""),
    ) -> schemas.Response[SetCronData]:
        """更新签到 Cron 表达式并同步至宿主调度器（同时支持 JSON Body 与 Query 参数）。"""
        raw_cron = payload.cron if (payload is not None and payload.cron) else cron
        cron_text = str(raw_cron or "").strip()
        if not cron_text:
            return schemas.Response(
                success=False, message="cron 参数不能为空", data=None
            )

        valid, err_msg = self._validate_cron(cron_text)
        if not valid:
            return schemas.Response(success=False, message=err_msg, data=None)

        self._cron = cron_text
        self._update_config()
        applied = self._refresh_host_scheduler()
        logger.info(f"Emos签到助手：签到时间已更新为 {cron_text}（宿主调度={applied}）")
        if applied:
            msg = f"签到时间已更新为 {cron_text}，下次将按新时间自动签到。"
        elif not self._enabled:
            msg = f"签到时间已保存为 {cron_text}；插件未启用，启用后自动生效。"
        else:
            msg = f"签到时间已保存为 {cron_text}，宿主调度器将在下次同步时生效。"
        return schemas.Response(
            success=True,
            message=msg,
            data=SetCronData(cron=cron_text, scheduler_active=applied),
        )
