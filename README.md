# Emos签到助手

自动签到 [Emos](https://emos.best) 站点，追踪萝卜收益，查看签到历史。

## 功能特性

- 🔄 **自动签到** — 支持 Cron 定时签到，默认每天 8:00 执行
- 🥕 **萝卜追踪** — 自动统计累计签到次数和萝卜收益
- 📊 **签到历史** — 可视化查看签到记录，支持桌面端表格和移动端卡片
- 🔔 **通知推送** — 签到结果通过系统通知渠道推送（站内信 / 微信 / Telegram 等）
- 🛡️ **三重幂等保护** — 本地日期 + API sign 字段 + 线程锁，防止重复签到
- 🎨 **Vue 前端** — 侧栏全页入口，签到状态 + 签到历史双页面
- 📝 **一言附言** — 支持从 [uapis.cn](https://uapis.cn) 获取一言作为签到附言

## 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| 启用插件 | 开关 | 关 |
| 接口地址 | Emos API 地址 | `https://emos.best` |
| 密钥 | Bearer Token，格式 `xx_xxx`，从 Emos 主站获取 | 空 |
| 签到时间 | 5 位 Cron 表达式 | `0 8 * * *` |
| 签到附言 | 可选，随机签到可获得更多萝卜 | 空 |
| 签到通知 | 签到结果推送通知 | 开 |
| 立即执行一次 | 保存后立即跑一次签到 | 关 |
| 左侧导航入口 | 在侧栏显示插件入口 | 开 |
| 启用一言附言 | 签到附言使用一言(随机句子)API | 关 |
| 一言 API 地址 | 一言(随机句子)API 接口地址 | https://uapis.cn |

## 获取密钥

1. 访问 [Emos](https://emos.best) 并登录
2. 在个人设置中找到「密钥」，格式为 `xx_xxx`
3. 复制填入插件的「密钥」配置项即可

## 注意事项

- ⚠️ **禁止将签到时间设为 0:00（凌晨）**，否则可能导致账号被限制
- ⚠️ **禁止频繁轮询 API**，插件已内置幂等保护，每天只签到一次
- 如遇 CF 403，可尝试将接口地址改为备用地址 `https://api.emos.best`

## API 文档

Emos API 参考文档见 [docs/emos_api.md](./docs/emos_api.md)。


## 前端开发

Vue 联邦前端源码位于 [`plugins.v2/emossignin/frontend`](./plugins.v2/emossignin/frontend)。

```bash
cd plugins.v2/emossignin/frontend
pnpm install   # 或 npm install
pnpm build     # 产物输出到 ../dist/assets（含 remoteEntry.js）
```

MoviePilot 通过 `get_render_mode()` 加载 `dist/assets`，构建后无需改后端路径。

## 版本历史

### v1.15

- **修复** 一言附言实际可用性：不再只请求 `mode=daily`（常返回超长英文，截断到 10 字后像乱码/未生效）
- **优化** 多端点回退（`mode=random&lang=zh`、`/api/v1/saying` 等），优先短中文；兼容 `item.content` / `content` / `text` 多种响应
- **优化** 日志输出最终提交的 `content`，便于排查是否成功带上附言

### v1.14

- **新增** 前端源码仓库化：`plugins.v2/emossignin/frontend`（Vue 3 + Vite + Module Federation）
- **新增** Cron 热更新：保存配置或调用 `/set_cron` 后立即重注册定时任务，无需关闭再开启插件
- **调整** 定时任务改由插件内 `BackgroundScheduler` 管理（`get_service` 不再重复注册，避免双触发）
- **优化** 状态页增加「刷新」按钮；签到结果兼容 `action`/`message` 语义

### v1.13

- **重构** 统一 `SignResult` 动作语义（`signed` / `already_signed` / `skipped` / `failed`）
- **修复** `GET /status` 缓存过期自动回源，状态页不再空白（兼容仅调用 `/status` 的前端）
- **修复** 未签到时 `sign` 存 `null` 而非空对象，避免前端误判
- **修复** 422 区分「重复签到」与「参数校验失败」，附言错误不再误标已签到
- **优化** 历史按日去重、业务日固定东八区、Cron 校验、签到延迟移出锁外
- **清理** 无用 `BackgroundScheduler` 代码


### v1.8

- **修复** 插件卡片「配置」按钮不显示：将 `VCronField` 替换为标准 `VTextField`（`VCronField` 非 MoviePilot 内置组件，会导致表单解析失败，隐藏齿轮按钮）
- **修复** 移除无效的 `get_page()` 中的「前往配置」死按钮（Vue 模式下不可点击）
- **修复** 移除 `get_form()` 中三个 Cron 快捷设置按钮（在 Vue 配置模式下行为不可控）

### v1.7

- **修复** 修正「前往配置」按钮的 JSON 结构，使按钮正常渲染显示（VBtn prop 格式矫正）

### v1.6

- **新增** 详情页添加「前往配置」按钮引导用户修改配置

### v1.4

- **修复** 一言 API 地址默认值错误（`v1.uapis.cn` → `uapis.cn`）
- **修复** 一言 API 响应解析（`code`/`data.content` → `item.content`）
- **修复** 前端配置弹窗缺少 `show_sidebar`/`random_saying`/`random_saying_url` 字段
- **优化** 重构插件结构，适配 Vue 联邦插件最佳实践

### v1.3

- 新增一言(随机句子)附言功能
- 签到时可从 [uapis.cn](https://uapis.cn) 获取每日一言作为附言
- 支持开关控制，API 地址可自定义
- 失败时自动回退到静态附言

### v1.2

- 修改 earn_point 萝卜解析字段
- 新增左侧导航入口开关

### v1.0

- 首次发布
- 支持自动签到、萝卜追踪、签到历史、通知推送
