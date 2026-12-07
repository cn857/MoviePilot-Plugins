# Emos 签到助手 — V3 前端源码

Vue 3 + Vite + Module Federation 联邦远程模块，供 MoviePilot V3 宿主加载。

## 暴露模块

| 远程路径 | 源文件 | 说明 |
|---------|--------|------|
| `./Page` | `src/Page.vue` | 插件详情弹窗入口（支持状态 / 历史切换与跳转配置） |
| `./Config` | `src/Config.vue` | 插件配置表单（支持响应式同步与提交前校验） |
| `./AppPage` | `src/AppPage.vue` | 侧栏全页主 UI（状态 / 历史，由 `navKey` 切换） |

## 开发与构建

```bash
cd plugins.v3/emossignin/frontend
pnpm install
pnpm build
```

构建产物输出到 `plugins.v3/emossignin/dist/assets/`（含 `remoteEntry.js`），不打包 `vue` 运行时、Vuetify 或 MDI 全局样式。
