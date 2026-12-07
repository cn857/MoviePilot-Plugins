import { createApp } from 'vue'
import AppPage from './AppPage.vue'

// 本地开发预览：挂载 AppPage
createApp(AppPage, {
  api: {
    get: async () => ({ success: true, message: '', data: {} }),
    post: async () => ({ success: true, message: '', data: {} }),
  },
  pluginId: 'EmosSignIn',
  sourcePluginId: 'EmosSignIn',
  navKey: 'main',
}).mount('#app')
