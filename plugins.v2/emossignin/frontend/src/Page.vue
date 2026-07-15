<template>
  <div>
    <div class="d-flex align-center pa-3 border-b">
      <h3 class="text-h6 flex-grow-1">Emos 签到助手</h3>
    </div>
    <AppPage :api="api" :plugin-id="pluginId" nav-key="main" />
  </div>
</template>

<script setup>
import AppPage from './AppPage.vue'

defineProps({
  api: {
    type: Object,
    default: () => ({}),
  },
  pluginId: {
    type: String,
    default: 'EmosSignIn',
  },
})
</script>
