import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import _sfc_main from './__federation_expose_AppPage-CrHZemmz.js';

const {createApp} = await importShared('vue');

// 本地开发预览：挂载 AppPage
createApp(_sfc_main, {
  api: {
    get: async () => ({ success: true, message: '', data: {} }),
    post: async () => ({ success: true, message: '', data: {} }),
  },
  pluginId: 'EmosSignIn',
  sourcePluginId: 'EmosSignIn',
  navKey: 'main',
}).mount('#app');
