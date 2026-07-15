import { importShared } from './__federation_fn_import-DGkOxj3c.js';
import _sfc_main from './__federation_expose_AppPage-DaGnuGFg.js';

const {createApp} = await importShared('vue');

// 本地开发预览：挂载 AppPage
createApp(_sfc_main, {
  api: {
    get: async () => ({ success: true, data: {} }),
    post: async () => ({ success: true, data: {} }),
  },
  pluginId: 'EmosSignIn',
  navKey: 'main',
}).mount('#app');
