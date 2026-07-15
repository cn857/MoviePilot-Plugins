import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import { resolve } from 'path'

// 对齐旧 dist：文件全部在 dist/assets/，remoteEntry 用 ./xxx.js 相对引用
export default defineConfig({
  plugins: [
    vue(),
    federation({
      name: 'EmosSignIn',
      filename: 'remoteEntry.js',
      exposes: {
        './Page': './src/Page.vue',
        './Config': './src/Config.vue',
        './AppPage': './src/AppPage.vue',
      },
      shared: ['vue'],
    }),
  ],
  base: './',
  build: {
    target: 'esnext',
    minify: false,
    cssCodeSplit: false,
    modulePreload: false,
    outDir: resolve(__dirname, '../dist/assets'),
    emptyOutDir: true,
    assetsDir: '',
    rollupOptions: {
      output: {
        minifyInternalExports: false,
        format: 'esm',
        entryFileNames: '[name].js',
        chunkFileNames: '[name]-[hash].js',
        assetFileNames: '[name]-[hash][extname]',
      },
    },
  },
  server: {
    port: 5001,
    cors: true,
    origin: 'http://localhost:5001',
  },
})
