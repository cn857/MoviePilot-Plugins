# Emos签到助手（MoviePilot V3）

自动签到 [Emos](https://emos.best) 站点，追踪萝卜收益，查看签到历史。支持自定义签到时间和附言。

## V3 版本特性

- **稳定 SDK 契约**：全面迁移至 `app.sdk.*` 公共出口，无旧路径兼容警告，支持虚拟分身多实例隔离。
- **宿主调度集成**：通过 `get_service()` 与 `app.sdk.scheduler.add_plugin_once_job()` 管理定时任务与立即执行任务，停用/重载无线程残留。
- **规范化 REST 响应**：所有 `get_api()` 路由声明具体 Pydantic `BaseModel` 与 `schemas.Response[T]` 模型，可在 `/docs` OpenAPI 中完整查看；`POST /set_cron` 同时支持 JSON Body 与 Query 参数。
- **跨自然日安全缓存**：按东八区（UTC+8）自然日与 6 小时 TTL 双重判断缓存有效性，跨日自动失效回源且绝不误判昨日签到为今日已签。
- **防封号 Cron 保护**：前后端同步拦截 `00:00` 凌晨签到以及 `*` / `/` 高频轮询 Cron 表达式。
- **Vue 3 联邦前端**：共享宿主 `vue` 实例、剔除 Vuetify/MDI 全局样式污染，支持状态页刷新回源、连续签到统计及详情弹窗内切换历史/配置。

## 前端构建

```bash
cd plugins.v3/emossignin/frontend
pnpm install
pnpm build
```

构建产物输出至 `plugins.v3/emossignin/dist/assets/`。
