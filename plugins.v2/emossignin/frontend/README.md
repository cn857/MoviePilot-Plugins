# Emos 签到助手 — 前端源码

Vue 3 + Vite + Module Federation 联邦远程模块，供 MoviePilot 插件加载。

## 暴露模块

| 远程路径 | 源文件 | 说明 |
|---------|--------|------|
| `./Page` | `src/Page.vue` | 侧栏/独立页入口（含标题栏） |
| `./Config` | `src/Config.vue` | 插件配置表单 |
| `./AppPage` | `src/AppPage.vue` | 主 UI（状态 / 历史，由 `navKey` 切换） |

## 开发

```bash
cd plugins.v2/emossignin/frontend
pnpm install   # 或 npm install
pnpm dev
```

## 构建

构建产物输出到 `plugins.v2/emossignin/dist/`（含 `assets/remoteEntry.js`）。

```bash
cd plugins.v2/emossignin/frontend
pnpm install
pnpm build
```

MoviePilot `get_render_mode()` 指向 `dist/assets`，无需改后端路径。

## 技术栈

- Vue 3
- Vite 5
- `@originjs/vite-plugin-federation`（remote name: `EmosSignIn`）
- 共享依赖：`vue`（由宿主注入）
- UI：Vuetify 组件（`VCard`/`VBtn` 等由 MoviePilot 宿主提供，不打包）
