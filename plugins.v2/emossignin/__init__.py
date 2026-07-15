import threading
import time
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, urljoin, urlparse, urlunparse, urlencode

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app import schemas
from app.core.config import settings
from app.log import logger
from app.plugins import _PluginBase
from app.schemas.types import NotificationType
from app.utils.http import RequestUtils


# Business day uses CST(UTC+8) to avoid date skew near midnight on UTC hosts
TZ_CST = timezone(timedelta(hours=8))

ACTION_SIGNED = "signed"
ACTION_ALREADY = "already_signed"
ACTION_SKIPPED = "skipped"
ACTION_FAILED = "failed"


@dataclass
class SignResult:
    """Unified sign-in result for API / cron / notify."""
    action: str
    message: str
    carrot_earned: int = 0
    continuous_days: Optional[int] = None
    sign_index: Optional[int] = None
    timestamp: Optional[str] = None
    content: str = ""
    http_status: Optional[Any] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action,
            "message": self.message,
            "carrot_earned": self.carrot_earned,
            "continuous_days": self.continuous_days,
            "sign_index": self.sign_index,
            "timestamp": self.timestamp,
            "content": self.content,
            "http_status": self.http_status,
            "details": self.details,
        }


class EmosSignIn(_PluginBase):
    """
    Emos sign-in helper plugin.

    - Cron auto sign-in via plugin-owned BackgroundScheduler (hot-reload on save / set_cron)
    - Manual sign / status refresh (Vue + API)
    - User cache (TTL + auto backfill on miss)
    - Carrot stats and sign history
    """

    plugin_name = "Emos签到助手"
    plugin_desc = "自动签到Emos站点，追踪萝卜收益，查看签到历史。"
    plugin_icon = "https://raw.githubusercontent.com/cn857/MoviePilot-Plugins/main/icons/emos.png"
    plugin_version = "1.15"
    plugin_author = "feng"
    author_url = "https://github.com/cn857"
    plugin_config_prefix = "emossignin_"
    plugin_order = 50
    auth_level = 1

    DATA_KEY_HISTORY = "sign_history"
    DATA_KEY_STATS = "sign_stats"
    DATA_KEY_USER_CACHE = "user_cache"

    DEFAULT_BASE_URL = "https://emos.best"
    SIGN_CONTENT_MAX_LENGTH = 10
    USER_CACHE_TTL = 6 * 3600
    SIGN_MAX_REDIRECTS = 5
    SIGN_MAX_RETRIES = 3
    HISTORY_MAX_DAYS = 365

    _lock = threading.Lock()
    _scheduler: Optional[BackgroundScheduler] = None
    _scheduler_job_id = "EmosSignIn"

    _enabled: bool = False
    _base_url: str = DEFAULT_BASE_URL
    _token: str = ""
    _cron: str = "0 8 * * *"
    _sign_content: str = ""
    _notify: bool = True
    _onlyonce: bool = False
    _show_sidebar: bool = True
    _random_saying: bool = False
    _random_saying_url: str = "https://uapis.cn"

    def init_plugin(self, config: dict = None):
        self.stop_service()

        config = config or {}
        self._enabled = bool(config.get("enabled"))
        self._base_url = str(config.get("base_url") or self.DEFAULT_BASE_URL).rstrip("/")
        self._token = str(config.get("token") or "").strip()
        self._cron = str(config.get("cron") or "0 8 * * *").strip()
        self._sign_content = str(config.get("sign_content") or "").strip()
        self._notify = bool(config.get("notify"))
        onlyonce = bool(config.get("onlyonce"))
        self._show_sidebar = bool(config.get("show_sidebar", True))
        self._random_saying = bool(config.get("random_saying", False))
        self._random_saying_url = str(
            config.get("random_saying_url") or "https://uapis.cn"
        ).rstrip("/")

        self._onlyonce = False
        if onlyonce:
            logger.info("Emos签到助手：立即运行一次")
            self._update_config()
            threading.Timer(3, self.sign_in).start()
        elif self._enabled and self._token:
            self._validate_token()

        # Cron 由插件内调度器热管理：保存配置 / set_cron 立即生效，无需整插件重载
        self._sync_scheduler()

    def get_state(self) -> bool:
        return self._enabled

    @staticmethod
    def get_render_mode() -> Tuple[str, str]:
        return "vue", "dist/assets"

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
            "random_saying_url": "https://uapis.cn",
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
                    "状态页缓存 6 小时，打开/刷新时若过期会自动回源。"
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
                "summary": "获取签到状态（缓存 miss 自动回源）",
            },
            {
                "path": "/sign",
                "endpoint": self.trigger_sign_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "手动执行签到",
            },
            {
                "path": "/refresh_status",
                "endpoint": self.refresh_status_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "强制刷新签到状态",
            },
            {
                "path": "/history",
                "endpoint": self.get_history_api,
                "methods": ["GET"],
                "auth": "bear",
                "summary": "获取签到历史",
            },
            {
                "path": "/set_cron",
                "endpoint": self.set_cron_api,
                "methods": ["POST"],
                "auth": "bear",
                "summary": "设置签到时间",
            },
        ]

    def get_service(self) -> List[Dict[str, Any]]:
        """
        定时任务由插件内 BackgroundScheduler 管理，支持配置/Cron 热更新。
        不再通过 MoviePilot get_service 注册，避免与本地调度双触发。
        """
        return []

    def stop_service(self):
        """停止插件内定时调度器。"""
        self._stop_scheduler()

    def _update_config(self):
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


    def _stop_scheduler(self) -> None:
        """Shut down plugin-owned BackgroundScheduler if running."""
        scheduler = getattr(self, "_scheduler", None)
        if not scheduler:
            return
        try:
            if scheduler.running:
                scheduler.shutdown(wait=False)
                logger.info("Emos签到助手：定时调度器已停止")
        except Exception as e:
            logger.warning(f"Emos签到助手：停止调度器异常 - {e}")
        finally:
            self._scheduler = None

    def _sync_scheduler(self) -> bool:
        """
        Apply current enabled/cron to plugin-owned scheduler immediately.
        Returns True when a cron job is actively scheduled.
        """
        self._stop_scheduler()

        if not self._enabled:
            return False
        if not self._cron or not self._is_valid_cron(self._cron):
            if self._cron:
                logger.error(
                    f"Emos签到助手：Cron 无效，未启动定时签到: {self._cron!r}"
                )
            return False

        try:
            try:
                scheduler = BackgroundScheduler(timezone=TZ_CST)
            except TypeError:
                scheduler = BackgroundScheduler()
            try:
                trigger = CronTrigger.from_crontab(self._cron, timezone=TZ_CST)
            except TypeError:
                trigger = CronTrigger.from_crontab(self._cron)
            scheduler.add_job(
                func=self.sign_in,
                trigger=trigger,
                id=self._scheduler_job_id,
                name="Emos签到助手定时签到",
                replace_existing=True,
                max_instances=1,
                coalesce=True,
                misfire_grace_time=300,
            )
            scheduler.start()
            self._scheduler = scheduler
            logger.info(f"Emos签到助手：定时签到已启动 Cron={self._cron}")
            return True
        except Exception as e:
            self._scheduler = None
            logger.error(f"Emos签到助手：启动定时调度失败 - {e}")
            return False

    @staticmethod
    def _is_valid_cron(cron: str) -> bool:
        try:
            CronTrigger.from_crontab(cron.strip())
            return True
        except Exception:
            return False

    def _validate_token(self):
        def _check():
            try:
                req = self._request()
                res = req.get_res(f"{self._base_url}/api/sign/check")
                if res is not None and res.status_code == 200:
                    logger.info("Emos签到助手：Token 验证成功")
                    return
                code = res.status_code if res is not None else "None"
                logger.warning(f"Emos签到助手：Token 验证失败，状态码: {code}")
                if self._notify:
                    self.post_message(
                        title="Emos签到助手",
                        mtype=NotificationType.SiteMessage,
                        text="Token 验证失败，请检查密钥配置。",
                    )
            except Exception:
                logger.warning("Emos签到助手：Token 验证异常，请检查网络和接口地址")

        threading.Thread(target=_check, daemon=True).start()

    def sign_in(self) -> Dict[str, Any]:
        """Run sign-in flow; return SignResult dict for API/cron."""
        return self._sign_in_impl().to_dict()

    def _sign_in_impl(self) -> SignResult:
        if not self._token:
            logger.warning("Emos签到助手：未配置 Token，无法签到")
            return SignResult(action=ACTION_SKIPPED, message="未配置 Token，无法签到")

        # Phase 1: idempotency checks under lock (no long sleep)
        with self._lock:
            stats = self.get_data(self.DATA_KEY_STATS) or {}
            today_str = self._today_str()

            if stats.get("last_signin_date") == today_str:
                logger.info("Emos签到助手：今日已签到（本地记录），跳过")
                return SignResult(
                    action=ACTION_ALREADY,
                    message="今日已签到（本地记录）",
                    continuous_days=stats.get("continuous_days"),
                )

            try:
                req = self._request()
                user_data, fetch_err = self._fetch_user_info(req, force=True, with_error=True)
                if user_data is None:
                    msg = fetch_err or "Token 验证失败或网络异常，签到未执行"
                    logger.error(f"Emos签到助手：{msg}")
                    self._notify_if_enabled(
                        msg if "Token" in msg else f"获取用户信息失败：{msg}"
                    )
                    return SignResult(action=ACTION_FAILED, message=msg)

                sign_info = user_data.get("sign")
                if sign_info is not None:
                    logger.info("Emos签到助手：今日已签到（API 返回 sign 非 null）")
                    self._mark_signed_today(stats, today_str, sign_info)
                    detail = self._extract_sign_detail(sign_info)
                    return SignResult(
                        action=ACTION_ALREADY,
                        message="今日已签到（服务端）",
                        continuous_days=detail.get("continuous_days")
                        or stats.get("continuous_days"),
                        carrot_earned=int(detail.get("earn_point") or 0),
                        sign_index=detail.get("sign_index"),
                        timestamp=detail.get("sign_at"),
                    )

                actual_content = self._resolve_sign_content()
                sign_url = f"{self._base_url}/api/user/sign"
                if actual_content:
                    sign_url += f"?content={quote(actual_content)}"
            except Exception as e:
                logger.error(f"Emos签到助手：签到异常 - {e}")
                self._notify_if_enabled(f"签到异常: {e}")
                return SignResult(action=ACTION_FAILED, message=str(e))

        # Phase 2: human-like delay outside lock
        delay = random.uniform(2, 5)
        logger.info(f"Emos签到助手：等待 {delay:.1f}s 后执行签到...")
        time.sleep(delay)

        # Phase 3: PUT under lock with re-check
        with self._lock:
            stats = self.get_data(self.DATA_KEY_STATS) or {}
            today_str = self._today_str()
            if stats.get("last_signin_date") == today_str:
                logger.info("Emos签到助手：延迟期间已完成签到，跳过 PUT")
                return SignResult(
                    action=ACTION_ALREADY,
                    message="今日已签到（延迟期间完成）",
                    continuous_days=stats.get("continuous_days"),
                )

            try:
                req = self._request()
                user_data = self._fetch_user_info(req, force=True)
                if user_data is not None and user_data.get("sign") is not None:
                    self._mark_signed_today(stats, today_str, user_data.get("sign"))
                    return SignResult(
                        action=ACTION_ALREADY,
                        message="今日已签到（服务端，延迟后复查）",
                    )

                sign_res = self._put_sign_with_retry(req, sign_url, actual_content)

                if sign_res is not None and sign_res.status_code == 401:
                    msg = "Token 已失效，请重新获取密钥"
                    logger.error(f"Emos签到助手：{msg}")
                    self._notify_if_enabled(msg)
                    return SignResult(action=ACTION_FAILED, message=msg, http_status=401)

                if sign_res is not None and self._is_already_signed_response(sign_res):
                    body = self._safe_body(sign_res)
                    logger.info(
                        f"Emos签到助手：判定为今日已签到（422/竞态），响应: {body}"
                    )
                    stats["last_signin_date"] = today_str
                    self.save_data(self.DATA_KEY_STATS, stats)
                    self._fetch_user_info(req, force=True)
                    return SignResult(
                        action=ACTION_ALREADY,
                        message="今日已签到（服务端竞态/重复）",
                        http_status=sign_res.status_code,
                        details={"response": body},
                    )

                if sign_res is None or sign_res.status_code != 200:
                    status_code = sign_res.status_code if sign_res is not None else "None"
                    body = self._safe_body(sign_res) if sign_res is not None else ""
                    logger.error(
                        f"Emos签到助手：签到请求失败，HTTP {status_code}"
                        + (f"，响应: {body}" if body else "")
                    )
                    notify = f"签到失败，HTTP 状态码: {status_code}"
                    if status_code == 401:
                        notify = "Token 已失效，请重新获取密钥"
                    elif status_code == 422:
                        notify = f"签到被拒绝（422）：{body or '参数校验失败'}"
                    self._notify_if_enabled(notify)
                    return SignResult(
                        action=ACTION_FAILED,
                        message=notify,
                        http_status=status_code,
                        details={"response": body},
                    )

                sign_data = sign_res.json()
                detail = self._extract_sign_detail(sign_data)
                carrot_earned = detail.get("earn_point")
                if carrot_earned is None:
                    carrot_earned = self._extract_carrot(sign_data)
                try:
                    carrot_earned = int(carrot_earned or 0)
                except (TypeError, ValueError):
                    carrot_earned = 0
                if carrot_earned == 0:
                    logger.warning(
                        "Emos签到助手：未能从签到响应中提取萝卜数量，"
                        f"原始响应: {str(sign_data)[:500]}"
                    )

                continuous_days = detail.get("continuous_days")
                sign_at = detail.get("sign_at")
                record_timestamp = sign_at or self._now_str()

                record = {
                    "date": today_str,
                    "carrot_earned": carrot_earned,
                    "content": actual_content,
                    "timestamp": record_timestamp,
                    "continuous_days": continuous_days,
                    "sign_index": detail.get("sign_index"),
                }
                self._upsert_history(record)

                stats["last_signin_date"] = today_str
                stats["total_signins"] = stats.get("total_signins", 0) + 1
                stats["total_carrots"] = stats.get("total_carrots", 0) + carrot_earned
                if continuous_days is not None:
                    stats["continuous_days"] = continuous_days
                self.save_data(self.DATA_KEY_STATS, stats)

                self._fetch_user_info(req, force=True)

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

                return SignResult(
                    action=ACTION_SIGNED,
                    message="签到成功",
                    carrot_earned=carrot_earned,
                    continuous_days=continuous_days,
                    sign_index=detail.get("sign_index"),
                    timestamp=record_timestamp,
                    content=actual_content,
                    http_status=200,
                )
            except Exception as e:
                logger.error(f"Emos签到助手：签到异常 - {e}")
                self._notify_if_enabled(f"签到异常: {e}")
                return SignResult(action=ACTION_FAILED, message=str(e))
    def _saying_request(self) -> RequestUtils:
        """HTTP client for 一言 API (uses system proxy when configured)."""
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
        """Parse 一言/uapis responses of several known shapes."""
        if payload is None:
            return ""
        if isinstance(payload, str):
            return payload.strip()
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
            text = str(raw).strip()
            if text:
                return text
        return ""

    @classmethod
    def _saying_score(cls, text: str) -> int:
        """
        Prefer short Chinese lines suitable for Emos content (<=10 chars).
        Higher is better.
        """
        if not text:
            return -10_000
        s = text.strip()
        cjk = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
        # Prefer more CJK, penalize extreme length
        score = cjk * 10 - max(0, len(s) - cls.SIGN_CONTENT_MAX_LENGTH) * 2
        if cjk == 0:
            score -= 50
        if 1 <= len(s) <= cls.SIGN_CONTENT_MAX_LENGTH:
            score += 30
        elif len(s) <= 20:
            score += 10
        return score

    def _saying_candidate_urls(self) -> List[str]:
        """
        Build 一言 endpoints to try.
        uapis.cn notes:
        - /api/v1/saying/random?mode=daily often returns long English quotes
          (then get truncated to 10 chars → 看起来像「没提交成功」)
        - Prefer mode=random&lang=zh / 简洁 /api/v1/saying 拿短中文
        - 若配置里已是完整 /api/ 路径，则原样使用
        """
        base = (self._random_saying_url or "https://uapis.cn").strip().rstrip("/")
        if not base:
            base = "https://uapis.cn"

        # User may paste a full endpoint URL
        if "/api/" in base:
            urls = [base]
            # If no query, try Chinese-friendly variants
            if "?" not in base:
                urls.extend(
                    [
                        f"{base}?mode=random&lang=zh",
                        f"{base}?lang=zh",
                        f"{base}?mode=daily",
                    ]
                )
            return urls

        return [
            f"{base}/api/v1/saying/random?mode=random&lang=zh",
            f"{base}/api/v1/saying?lang=zh",
            f"{base}/api/v1/saying",
            f"{base}/api/v1/saying/random?lang=zh",
            f"{base}/api/v1/saying/random?mode=random",
            f"{base}/api/v1/saying/random?mode=daily",
        ]

    def _fetch_random_saying(self) -> str:
        """Fetch a short saying; return empty string on total failure."""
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

                # JSON first, then plain text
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
                # Good enough short Chinese — stop early
                if (
                    score >= 30
                    and len(text) <= self.SIGN_CONTENT_MAX_LENGTH * 2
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
        """
        Resolve final sign content:
        1) random saying when enabled
        2) fallback static sign_content
        3) truncate to SIGN_CONTENT_MAX_LENGTH (Emos API limit = 10)
        """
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

    def _put_sign_with_retry(self, req: RequestUtils, sign_url: str, actual_content: str):
        """
        PUT sign-in and manually follow redirects while keeping PUT method.
        requests auto-follow may downgrade PUT to GET on 301/302 (405).
        """
        sign_res = None
        current_url = sign_url
        for attempt in range(1, self.SIGN_MAX_RETRIES + 1):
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
            if sign_res is not None:
                break
            if attempt < self.SIGN_MAX_RETRIES:
                wait = 3 * attempt
                logger.info(f"Emos签到助手：等待 {wait}s 后重试...")
                time.sleep(wait)
            else:
                logger.error("Emos签到助手：签到请求多次均失败，请检查网络或 Emos 服务状态")
        return sign_res

    def _mark_signed_today(self, stats: dict, today_str: str, sign_info: Any):
        stats["last_signin_date"] = today_str
        detail = self._extract_sign_detail(sign_info if isinstance(sign_info, dict) else {})
        if detail.get("continuous_days") is not None:
            stats["continuous_days"] = detail["continuous_days"]
        self.save_data(self.DATA_KEY_STATS, stats)

    def _upsert_history(self, record: dict):
        """Upsert history by date; keep only latest record per day."""
        history = self.get_data(self.DATA_KEY_HISTORY) or []
        date_key = record.get("date")
        history = [h for h in history if h.get("date") != date_key]
        history.insert(0, record)
        if len(history) > self.HISTORY_MAX_DAYS:
            history = history[: self.HISTORY_MAX_DAYS]
        self.save_data(self.DATA_KEY_HISTORY, history)

    def _notify_if_enabled(self, text: str):
        if self._notify:
            self.post_message(
                title="Emos签到助手",
                mtype=NotificationType.SiteMessage,
                text=text,
            )

    @staticmethod
    def _safe_body(res) -> str:
        try:
            return (res.text or "")[:500]
        except Exception:
            return ""

    @classmethod
    def _is_already_signed_response(cls, sign_res) -> bool:
        """
        Detect duplicate-sign 422 carefully.
        Do not treat content validation errors as already-signed.
        """
        if sign_res is None or sign_res.status_code != 422:
            return False
        body = cls._safe_body(sign_res)
        body_l = body.lower()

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
            return False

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
            return True

        # Empty or unknown 422 after we confirmed sign==null -> treat as race duplicate
        return True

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
        """
        Parse sign detail.
        Example: {"sign_index":1285,"sign_at":"...","earn_point":2,"continuous_days":80}
        """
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
    def _save_user_cache(self, user_info: dict, sign_detail: Any):
        """Persist cache; store sign=null explicitly (not empty dict)."""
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
        Return (user_info, sign_detail, cached_at, expired).
        allow_expired=True still returns data after TTL for fallback display.
        """
        cache = self.get_data(self.DATA_KEY_USER_CACHE) or {}
        if not cache or not cache.get("cached_at"):
            return None, None, None, False

        cached_at = cache.get("cached_at")
        try:
            cached_time = datetime.fromisoformat(cached_at)
            if cached_time.tzinfo is None:
                cached_time = cached_time.replace(tzinfo=TZ_CST)
        except (ValueError, TypeError):
            return None, None, None, False

        expired = (self._now() - cached_time).total_seconds() > self.USER_CACHE_TTL
        if expired and not allow_expired:
            return None, None, None, True

        return cache.get("user_info"), cache.get("sign_detail"), cached_at, expired

    def _fetch_user_info(
        self,
        req: RequestUtils,
        force: bool = False,
        with_error: bool = False,
    ):
        """
        Fetch /api/user. When force=False, prefer non-expired cache.
        with_error=True returns (user_info|None, error|None).
        """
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
            if res.status_code != 200:
                msg = f"/api/user HTTP {res.status_code}"
                logger.warning(f"Emos签到助手：{msg}")
                return (None, msg) if with_error else None

            user_info = res.json()
            sign_detail = user_info.get("sign")  # may be null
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
        last_sign: Optional[Dict[str, Any]] = None,
    ) -> dict:
        stats = self.get_data(self.DATA_KEY_STATS) or {}
        today_str = self._today_str()
        signed_today = stats.get("last_signin_date") == today_str

        # Non-null server sign also means signed today (cache sync)
        if not signed_today and isinstance(sign_detail, dict) and sign_detail:
            signed_today = True

        payload = {
            "enabled": self._enabled,
            "token_configured": bool(self._token),
            "signed_today": signed_today,
            "sign_status": sign_detail,  # null = not signed; dict = detail
            "stats": {
                "total_signins": stats.get("total_signins", 0),
                "total_carrots": stats.get("total_carrots", 0),
                "last_signin_date": stats.get("last_signin_date"),
                "continuous_days": stats.get("continuous_days", 0),
            },
            "config": {
                "base_url": self._base_url,
                "cron": self._cron,
                "sign_content": self._sign_content,
                "notify": self._notify,
            },
            "user_info": (
                {
                    "pseudonym": user_info.get("pseudonym"),
                    "size_upload": user_info.get("size_upload"),
                    "invite_remaining": user_info.get("invite_remaining"),
                }
                if isinstance(user_info, dict) and user_info
                else None
            ),
            "cache": {
                "cached_at": cached_at,
                "is_cached": is_cached,
                "ttl_seconds": self.USER_CACHE_TTL,
            },
        }
        if last_sign is not None:
            payload["last_sign"] = last_sign
        return payload

    def get_status_api(self) -> schemas.Response:
        """
        Status API: cache first; on miss/expiry auto backfill /api/user once.
        Fixes frontend that only calls GET /status (never /refresh_status).
        """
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
                elif user_info is not None and expired:
                    # Backfill failed: serve stale cache instead of empty page
                    is_cached = True
                    user_info, sign_detail, cached_at, _ = self._load_user_cache(
                        allow_expired=True
                    )

            data = self._build_status_payload(
                user_info=user_info,
                sign_detail=sign_detail,
                cached_at=cached_at,
                is_cached=is_cached,
            )
            return schemas.Response(success=True, data=data)
        except Exception as e:
            logger.error(f"Emos签到助手：获取状态失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def refresh_status_api(self) -> schemas.Response:
        try:
            if not self._token:
                return schemas.Response(success=False, message="未配置 Token")
            req = self._request()
            user_info, err = self._fetch_user_info(req, force=True, with_error=True)
            if user_info is None:
                return schemas.Response(
                    success=False,
                    message=err or "刷新失败，请检查网络或 Token",
                )
            sign_info = user_info.get("sign")
            if sign_info is not None:
                stats = self.get_data(self.DATA_KEY_STATS) or {}
                self._mark_signed_today(stats, self._today_str(), sign_info)
            return self.get_status_api()
        except Exception as e:
            logger.error(f"Emos签到助手：刷新状态失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def trigger_sign_api(self) -> schemas.Response:
        try:
            result = self.sign_in()
            status = self.get_status_api()
            status_data = status.data if getattr(status, "success", False) else {}
            if not isinstance(status_data, dict):
                status_data = {}

            action = result.get("action")
            message = result.get("message") or ""
            if action == ACTION_SIGNED:
                message = message or "签到成功"
            elif action == ACTION_ALREADY:
                message = message or "今日已签到"
            elif action == ACTION_SKIPPED:
                message = message or "已跳过"
            elif action == ACTION_FAILED:
                message = message or "签到失败"

            status_data = {
                **status_data,
                "last_sign": result,
                "action": action,
                "message": message,
            }
            # signed / already_signed are both "ok" for UI; failed/skipped are not
            success = action in (ACTION_SIGNED, ACTION_ALREADY)
            return schemas.Response(success=success, message=message, data=status_data)
        except Exception as e:
            logger.error(f"Emos签到助手：手动签到失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def get_history_api(self) -> schemas.Response:
        try:
            history = self.get_data(self.DATA_KEY_HISTORY) or []
            return schemas.Response(
                success=True,
                data={"history": history, "total": len(history)},
            )
        except Exception as e:
            logger.error(f"Emos签到助手：获取历史失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def set_cron_api(self, cron: str = "") -> schemas.Response:
        if not cron or not str(cron).strip():
            return schemas.Response(success=False, message="cron 参数不能为空")
        cron = str(cron).strip()
        if not self._is_valid_cron(cron):
            return schemas.Response(
                success=False,
                message=f"Cron 表达式无效: {cron}，请使用 5 位格式，如 0 8 * * *",
            )
        self._cron = cron
        self._update_config()
        applied = self._sync_scheduler()
        logger.info(f"Emos签到助手：签到时间已热更新为 {cron}（调度={applied}）")
        if applied:
            msg = f"签到时间已热更新为 {cron}，下次将按新时间自动签到。"
        elif not self._enabled:
            msg = f"签到时间已保存为 {cron}；插件未启用，启用后自动生效。"
        else:
            msg = f"签到时间已保存为 {cron}；当前未启动调度（请检查 Cron 是否有效）。"
        return schemas.Response(
            success=True,
            message=msg,
            data={"cron": cron, "scheduler_active": applied},
        )
