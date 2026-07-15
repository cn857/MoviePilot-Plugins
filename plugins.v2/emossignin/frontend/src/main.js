import { createApp } from 'vue'
import AppPage from './AppPage.vue'

// 本地开发预览：挂载 AppPage
createApp(AppPage, {
  api: {
    get: async () => ({ success: true, data: {} }),
    post: async () => ({ success: true, data: {} }),
  },
  pluginId: 'EmosSignIn',
  navKey: 'main',
}).mount('#app')
