import threading
import time
import random
from datetime import date, datetime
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


class EmosSignIn(_PluginBase):
    """
    Emos 签到助手插件。

    对接 Emos API，支持：
    - 定时自动签到（通过 get_service cron 调度）
    - 手动签到（通过 Vue 前端或 API）
    - 萝卜收益追踪与统计
    - 签到历史记录
    - 系统通知推送
    """

    plugin_name = "Emos签到助手"
    plugin_desc = "自动签到Emos站点，追踪萝卜收益，查看签到历史。"
    plugin_icon = "https://raw.githubusercontent.com/cn857/MoviePilot-Plugins/main/icons/emos.png"
    plugin_version = "1.12"
    plugin_author = "feng"
    author_url = "https://github.com/cn857"
    plugin_config_prefix = "emossignin_"
    plugin_order = 50
    auth_level = 1

    # 数据存储键
    DATA_KEY_HISTORY = "sign_history"
    DATA_KEY_STATS = "sign_stats"
    DATA_KEY_USER_CACHE = "user_cache"  # 缓存 /api/user 结果，降低请求次数

    # 默认接口地址
    DEFAULT_BASE_URL = "https://emos.best"

    # Emos 签到附言最大长度（API 限制：content 不能大于 10 个字符）
    SIGN_CONTENT_MAX_LENGTH = 10

    # 用户缓存 TTL（秒），默认 6 小时；手动刷新按钮可强制刷新
    USER_CACHE_TTL = 6 * 3600

    # 运行时状态
    _scheduler: Optional[BackgroundScheduler] = None
    _lock = threading.Lock()

    # 配置属性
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
        """根据当前配置初始化插件。"""
        self.stop_service()

        config = config or {}
        self._enabled = bool(config.get("enabled"))
        self._base_url = str(config.get("base_url") or self.DEFAULT_BASE_URL).rstrip("/")
        self._token = str(config.get("token") or "").strip()
        self._cron = str(config.get("cron") or "0 8 * * *").strip()
        self._sign_content = str(config.get("sign_content") or "").strip()
        self._notify = bool(config.get("notify"))
        self._onlyonce = bool(config.get("onlyonce"))
        self._show_sidebar = bool(config.get("show_sidebar", True))
        self._random_saying = bool(config.get("random_saying", False))
        self._random_saying_url = str(config.get("random_saying_url") or "https://uapis.cn").rstrip("/")

        # 立即运行一次
        if self._onlyonce:
            logger.info("Emos签到助手：立即运行一次")
            self._onlyonce = False
            self._update_config()
            threading.Timer(3, self.sign_in).start()

        # 后台验证 Token
        if self._enabled and self._token and not self._onlyonce:
            self._validate_token()

    # ── 基类必需方法 ──────────────────────────────────────

    def get_state(self) -> bool:
        return self._enabled

    @staticmethod
    def get_render_mode() -> Tuple[str, str]:
        return "vue", "dist/assets"

    def get_form(self) -> Tuple[List[dict], Dict[str, Any]]:
        # Vue 渲染模式下仅返回默认模型，前端通过 ./Config 远程组件渲染配置表单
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
        """返回插件详情页 JSON，展示签到状态概览。"""
        stats = self.get_data(self.DATA_KEY_STATS) or {}
        today_str = date.today().isoformat()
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
                    {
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
                                                "text": "累计签到",
                                            },
                                            {
                                                "component": "div",
                                                "props": {"class": "text-h5 font-weight-bold"},
                                                "text": f"{total_signins} 次",
                                            },
                                        ],
                                    }
                                ],
                            },
                        ],
                    },
                    {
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
                                                "text": "累计萝卜",
                                            },
                                            {
                                                "component": "div",
                                                "props": {"class": "text-h5 font-weight-bold"},
                                                "text": f"{total_carrots} 🥕",
                                            },
                                        ],
                                    }
                                ],
                            },
                        ],
                    },
                    {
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
                                                "text": "连续签到",
                                            },
                                            {
                                                "component": "div",
                                                "props": {"class": "text-h5 font-weight-bold"},
                                                "text": f"{continuous_days} 天",
                                            },
                                        ],
                                    }
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "component": "VAlert",
                "props": {
                    "type": "info",
                    "variant": "tonal",
                    "density": "compact",
                    "text": f"签到时间: {self._cron} | 通知: {'开' if self._notify else '关'} | 接口: {self._base_url}",
                    "class": "mt-3",
                },
            },
            {
                "component": "div",
                "props": {"class": "text-caption text-medium-emphasis mt-4 text-center"},
                "text": "💡 点击插件卡片上的齿轮图标可修改配置；状态页使用缓存，可点击「刷新状态」强制更新。",
            },
        ]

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
                "summary": "获取签到状态",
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
                "summary": "手动刷新签到状态",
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
        if not self._enabled or not self._cron:
            return []
        return [
            {
                "id": "EmosSignIn",
                "name": "Emos签到助手定时服务",
                "trigger": CronTrigger.from_crontab(self._cron),
                "func": self.sign_in,
                "kwargs": {},
            }
        ]

    def stop_service(self):
        try:
            if self._scheduler:
                self._scheduler.remove_all_jobs()
                if self._scheduler.running:
                    self._scheduler.shutdown()
                self._scheduler = None
        except Exception:
            pass

    # ── 配置方法 ──────────────────────────────────────────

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

    # ── Token 验证 ────────────────────────────────────────

    def _validate_token(self):
        """在后台线程中校验 Token 是否有效。"""

        def _check():
            try:
                req = self._request()
                res = req.get_res(f"{self._base_url}/api/sign/check")
                if res is not None and res.status_code == 200:
                    logger.info("Emos签到助手：Token 验证成功")
                else:
                    logger.warning(
                        f"Emos签到助手：Token 验证失败，状态码: {res.status_code if res is not None else 'None'}"
                    )
                    if self._notify:
                        self.post_message(
                            title="Emos签到助手",
                            mtype=NotificationType.SiteMessage,
                            text="Token 验证失败，请检查密钥配置。",
                        )
            except Exception:
                logger.warning("Emos签到助手：Token 验证异常，请检查网络和接口地址")

        threading.Thread(target=_check, daemon=True).start()

    # ── 核心签到逻辑 ──────────────────────────────────────

    def sign_in(self):
        """执行签到流程（线程安全）。"""
        if not self._token:
            logger.warning("Emos签到助手：未配置 Token，无法签到")
            return

        with self._lock:
            # 第一重检查：本地是否已签到
            stats = self.get_data(self.DATA_KEY_STATS) or {}
            today_str = date.today().isoformat()
            if stats.get("last_signin_date") == today_str:
                logger.info("Emos签到助手：今日已签到（本地记录），跳过")
                return

            try:
                req = self._request()

                # 单请求同时完成 Token 验证 + 签到状态检查（结果写入缓存）
                user_data = self._fetch_user_info(req, force=True)
                if user_data is None:
                    logger.error("Emos签到助手：Token 验证失败或网络异常，签到未执行")
                    if self._notify:
                        self.post_message(
                            title="Emos签到助手",
                            mtype=NotificationType.SiteMessage,
                            text="Token 验证失败，签到未执行。请检查密钥配置。",
                        )
                    return

                sign_info = user_data.get("sign")

                # API 返回 sign 不为 null 说明今天已签到
                if sign_info is not None:
                    logger.info("Emos签到助手：今日已签到（API 返回 sign 非 null）")
                    stats["last_signin_date"] = today_str
                    # 同步连续签到天数到本地统计
                    detail = self._extract_sign_detail(sign_info)
                    if detail.get("continuous_days") is not None:
                        stats["continuous_days"] = detail["continuous_days"]
                    self.save_data(self.DATA_KEY_STATS, stats)
                    return

                # Step 2: 执行签到
                # Build sign URL with content
                actual_content = self._sign_content
                if self._random_saying:
                    try:
                        logger.info(f"Emos签到助手：正在从 {self._random_saying_url} 获取一言...")
                        saying_req = RequestUtils(
                            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                            proxies=settings.PROXY,
                        )
                        saying_res = saying_req.get_res(
                            url=f"{self._random_saying_url}/api/v1/saying/random?mode=daily",
                        )
                        if saying_res is not None and saying_res.status_code == 200:
                            saying_data = saying_res.json()
                            # uapis.cn: item.content (daily) or content (random)
                            item = saying_data.get("item", {})
                            fetched = item.get("content", "") or saying_data.get("content", "")
                            if fetched:
                                actual_content = fetched
                                logger.info(f"Emos签到助手：一言获取成功: {actual_content}")
                            else:
                                logger.warning("Emos签到助手：一言API返回但未提取到内容，使用静态附言")
                        else:
                            logger.warning(
                                f"Emos签到助手：一言API请求失败，"
                                f"状态码: {saying_res.status_code if saying_res is not None else 'None'}，使用静态附言"
                            )
                    except Exception as e:
                        logger.warning(f"Emos签到助手：获取一言失败，{e}，使用静态附言")

                # Emos API 限制 content 不能大于 10 个字符，统一截断
                if actual_content and len(actual_content) > self.SIGN_CONTENT_MAX_LENGTH:
                    logger.info(
                        f"Emos签到助手：签到附言超过 {self.SIGN_CONTENT_MAX_LENGTH} 字符限制，"
                        f"截断: {actual_content!r} -> {actual_content[:self.SIGN_CONTENT_MAX_LENGTH]!r}"
                    )
                    actual_content = actual_content[:self.SIGN_CONTENT_MAX_LENGTH]

                sign_url = f"{self._base_url}/api/user/sign"
                if actual_content:
                    sign_url += f"?content={quote(actual_content)}"

                # 随机延迟 2-5 秒，模拟人为操作间隔
                delay = random.uniform(2, 5)
                logger.info(f"Emos签到助手：等待 {delay:.1f}s 后执行签到...")
                time.sleep(delay)

                # 复用 GET 请求的 req 对象，最多重试 3 次，捕获真实异常
                # 注意：requests 在跟随 301/302 重定向时会把 PUT 转为 GET（见
                # Session.rebuild_method），导致服务端返回 405 "The GET method is
                # not supported"。因此关闭自动重定向，手动跟随以保持 PUT 方法不变。
                # 401 Token 失效不重试；422 重复签到视为成功。
                sign_res = None
                for attempt in range(1, 4):
                    logger.info(
                        f"Emos签到助手：签到请求 第{attempt}次 PUT {sign_url}"
                    )
                    try:
                        sign_res = req.put_res(
                            sign_url, raise_exception=True, allow_redirects=False
                        )
                        # 手动跟随重定向，始终使用 PUT 方法
                        redirects = 0
                        while (
                            sign_res is not None
                            and sign_res.status_code in (301, 302, 303, 307, 308)
                            and redirects < 5
                        ):
                            location = sign_res.headers.get("Location", "")
                            if not location:
                                break
                            sign_url = urljoin(sign_url, location)
                            # 重定向 Location 若未携带 query，则保留原签到附言参数
                            parsed = urlparse(sign_url)
                            if not parsed.query and actual_content:
                                sign_url = urlunparse(
                                    parsed._replace(
                                        query=urlencode({"content": actual_content})
                                    )
                                )
                            logger.info(
                                f"Emos签到助手：签到请求重定向到 {sign_url}（保持 PUT）"
                            )
                            sign_res = req.put_res(
                                sign_url,
                                raise_exception=True,
                                allow_redirects=False,
                            )
                            redirects += 1
                    except Exception as e:
                        logger.error(f"Emos签到助手：第{attempt}次签到请求异常: {type(e).__name__}: {e}")
                    # 401 Token 失效：立即停止重试
                    if sign_res is not None and sign_res.status_code == 401:
                        logger.error("Emos签到助手：Token 已失效（401），停止重试，请重新获取密钥")
                        break
                    if sign_res is not None:
                        break
                    if attempt < 3:
                        wait = 3 * attempt
                        logger.info(f"Emos签到助手：等待 {wait}s 后重试...")
                        time.sleep(wait)
                    else:
                        logger.error("Emos签到助手：签到请求 3 次均返回 None 或异常，请检查网络或 Emos 服务状态")

                # 422 重复签到：视为已成功，回写本地状态并刷新缓存
                if sign_res is not None and sign_res.status_code == 422:
                    resp_body = ""
                    try:
                        resp_body = sign_res.text[:500]
                    except Exception:
                        pass
                    logger.info(f"Emos签到助手：服务端返回 422（{resp_body}），判定为今日已签到")
                    stats["last_signin_date"] = today_str
                    self.save_data(self.DATA_KEY_STATS, stats)
                    # 刷新用户缓存以同步服务端 sign 字段
                    self._fetch_user_info(req, force=True)
                    return

                if sign_res is None or sign_res.status_code != 200:
                    status_code = sign_res.status_code if sign_res is not None else "None"
                    resp_body = ""
                    if sign_res is not None:
                        try:
                            resp_body = sign_res.text[:500]
                        except Exception:
                            pass
                    logger.error(
                        f"Emos签到助手：签到请求失败，HTTP {status_code}"
                        + (f"，响应: {resp_body}" if resp_body else "")
                    )
                    if self._notify:
                        notify_text = f"签到失败，HTTP 状态码: {status_code}"
                        if status_code == 401:
                            notify_text = "Token 已失效，请重新获取密钥"
                        self.post_message(
                            title="Emos签到助手",
                            mtype=NotificationType.SiteMessage,
                            text=notify_text,
                        )
                    return

                sign_data = sign_res.json()
                # 优先精确解析签到详情，回退到模糊的萝卜提取
                detail = self._extract_sign_detail(sign_data)
                carrot_earned = detail.get("earn_point")
                if carrot_earned is None:
                    carrot_earned = self._extract_carrot(sign_data)
                if carrot_earned == 0:
                    logger.warning(
                        f"Emos签到助手：未能从签到响应中提取萝卜数量，"
                        f"原始响应: {str(sign_data)[:500]}"
                    )
                continuous_days = detail.get("continuous_days")
                sign_at = detail.get("sign_at")

                # Step 4: 记录历史与统计（优先用服务端返回的 sign_at 时间）
                record_timestamp = sign_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                record = {
                    "date": today_str,
                    "carrot_earned": carrot_earned,
                    "content": actual_content,
                    "timestamp": record_timestamp,
                    "continuous_days": continuous_days,
                    "sign_index": detail.get("sign_index"),
                }
                history = self.get_data(self.DATA_KEY_HISTORY) or []
                history.insert(0, record)
                if len(history) > 365:
                    history = history[:365]
                self.save_data(self.DATA_KEY_HISTORY, history)

                stats["last_signin_date"] = today_str
                stats["total_signins"] = stats.get("total_signins", 0) + 1
                stats["total_carrots"] = stats.get("total_carrots", 0) + carrot_earned
                if continuous_days is not None:
                    stats["continuous_days"] = continuous_days
                self.save_data(self.DATA_KEY_STATS, stats)

                # 签到成功后刷新用户缓存，让状态页立即可用且不再请求 API
                self._fetch_user_info(req, force=True)

                logger.info(
                    f"Emos签到助手：签到成功，获得 {carrot_earned} 萝卜"
                    + (f"，连续 {continuous_days} 天" if continuous_days is not None else "")
                )

                if self._notify:
                    notify_lines = [
                        "签到成功！",
                        f"今日获得: {carrot_earned} 萝卜",
                        f"累计签到: {stats['total_signins']} 次",
                        f"累计萝卜: {stats['total_carrots']}",
                    ]
                    if continuous_days is not None:
                        notify_lines.append(f"连续签到: {continuous_days} 天")
                    self.post_message(
                        title="Emos签到助手",
                        mtype=NotificationType.SiteMessage,
                        text="\n".join(notify_lines),
                    )

            except Exception as e:
                logger.error(f"Emos签到助手：签到异常 - {e}")
                if self._notify:
                    self.post_message(
                        title="Emos签到助手",
                        mtype=NotificationType.SiteMessage,
                        text=f"签到异常: {str(e)}",
                    )

    @staticmethod
    def _extract_carrot(response_data: dict) -> int:
        """从签到响应中解析萝卜数量，覆盖多种可能的 JSON 结构。"""
        if not isinstance(response_data, dict):
            return 0

        # 所有尝试匹配的字段名
        carrot_keys = (
            "carrot", "carrots", "carrot_earned", "earned",
            "point", "points", "earn_point", "reward", "amount", "value",
            "gain", "bonus", "credit", "credits", "obtain",
        )

        # 直接在顶层查找
        for key in carrot_keys:
            val = response_data.get(key)
            if val is not None:
                try:
                    return int(val)
                except (ValueError, TypeError):
                    pass

        # 在 data / response / sign / reward / result 中查找
        for outer in ("data", "response", "sign", "reward", "result"):
            inner = response_data.get(outer)
            if isinstance(inner, dict):
                for key in carrot_keys:
                    val = inner.get(key)
                    if val is not None:
                        try:
                            return int(val)
                        except (ValueError, TypeError):
                            pass

        # 尝试 data.sign.carrot 等深层嵌套
        data = response_data.get("data")
        if isinstance(data, dict):
            for sub in ("sign", "reward", "result"):
                sub_obj = data.get(sub)
                if isinstance(sub_obj, dict):
                    for key in carrot_keys:
                        val = sub_obj.get(key)
                        if val is not None:
                            try:
                                return int(val)
                            except (ValueError, TypeError):
                                pass

        return 0

    @staticmethod
    def _extract_sign_detail(response_data: dict) -> dict:
        """精确解析签到响应，返回 earn_point / continuous_days / sign_at / sign_index。
        Emos 签到 PUT 响应或 /api/user 的 sign 字段结构示例：
            {"sign_index":1285,"sign_at":"2026-07-12 13:52:41",
             "earn_point":2,"continuous_days":80}
        """
        if not isinstance(response_data, dict):
            return {}
        result: Dict[str, Any] = {}
        for key in ("earn_point", "continuous_days", "sign_index", "sign_at"):
            val = response_data.get(key)
            if val is not None:
                result[key] = val
        return result

    # ── 用户缓存（降低 /api/user 请求次数） ────────────────

    def _save_user_cache(self, user_info: dict, sign_detail: Optional[dict] = None):
        """写入用户信息缓存（含时间戳）。签到成功后会调用。"""
        cache = {
            "user_info": user_info or {},
            "sign_detail": sign_detail or {},
            "cached_at": datetime.now().isoformat(),
        }
        self.save_data(self.DATA_KEY_USER_CACHE, cache)

    def _load_user_cache(self) -> Tuple[Optional[dict], Optional[dict], Optional[str]]:
        """读取未过期的用户缓存。返回 (user_info, sign_detail, cached_at)；
        缓存缺失或已过期均返回 (None, None, None)。"""
        cache = self.get_data(self.DATA_KEY_USER_CACHE) or {}
        if not cache:
            return None, None, None
        cached_at = cache.get("cached_at")
        if not cached_at:
            return None, None, None
        try:
            cached_time = datetime.fromisoformat(cached_at)
        except (ValueError, TypeError):
            return None, None, None
        if (datetime.now() - cached_time).total_seconds() > self.USER_CACHE_TTL:
            return None, None, None
        return cache.get("user_info"), cache.get("sign_detail"), cached_at

    def _fetch_user_info(self, req: RequestUtils, force: bool = False) -> Optional[dict]:
        """获取用户信息：优先读缓存，缓存未命中或 force=True 时请求 API。
        若请求成功会回写缓存。"""
        if not force:
            user_info, _, _ = self._load_user_cache()
            if user_info is not None:
                return user_info
        if not self._token:
            return None
        try:
            res = req.get_res(f"{self._base_url}/api/user")
            if res is not None and res.status_code == 200:
                user_info = res.json()
                sign_detail = user_info.get("sign")
                self._save_user_cache(user_info, sign_detail)
                return user_info
        except Exception as e:
            logger.warning(f"Emos签到助手：获取用户信息失败 - {e}")
        return None

    # ── API 端点处理器 ────────────────────────────────────

    def get_status_api(self) -> schemas.Response:
        """返回当前签到状态、统计和用户信息（优先读缓存，降低请求次数）。"""
        try:
            stats = self.get_data(self.DATA_KEY_STATS) or {}
            today_str = date.today().isoformat()
            signed_today = stats.get("last_signin_date") == today_str

            # 优先读缓存，避免每次打开状态页都请求 /api/user
            user_info, sign_detail, cached_at = self._load_user_cache()
            sign_status = sign_detail if user_info is not None else None

            return schemas.Response(
                success=True,
                data={
                    "enabled": self._enabled,
                    "token_configured": bool(self._token),
                    "signed_today": signed_today,
                    "sign_status": sign_status,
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
                        if user_info is not None
                        else None
                    ),
                    "cache": {
                        "cached_at": cached_at,
                        "is_cached": cached_at is not None,
                    },
                },
            )
        except Exception as e:
            logger.error(f"Emos签到助手：获取状态失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def refresh_status_api(self) -> schemas.Response:
        """手动刷新签到状态：强制请求 /api/user 并刷新缓存。"""
        try:
            if not self._token:
                return schemas.Response(success=False, message="未配置 Token")
            req = self._request()
            user_info = self._fetch_user_info(req, force=True)
            if user_info is None:
                return schemas.Response(success=False, message="刷新失败，请检查网络或 Token")
            return self.get_status_api()
        except Exception as e:
            logger.error(f"Emos签到助手：刷新状态失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def trigger_sign_api(self) -> schemas.Response:
        """手动触发签到。"""
        try:
            self.sign_in()
            return self.get_status_api()
        except Exception as e:
            logger.error(f"Emos签到助手：手动签到失败 - {e}")
            return schemas.Response(success=False, message=str(e))

    def get_history_api(self) -> schemas.Response:
        """返回签到历史列表。"""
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
        """设置签到时间 Cron 表达式。"""
        if not cron or not cron.strip():
            return schemas.Response(success=False, message="cron 参数不能为空")
        cron = cron.strip()
        self._cron = cron
        self._update_config()
        self.stop_service()
        logger.info(f"Emos签到助手：签到时间已更新为 {cron}")
        return schemas.Response(
            success=True,
            message=f"签到时间已更新为 {cron}，下次重新加载配置后生效。",
        )
