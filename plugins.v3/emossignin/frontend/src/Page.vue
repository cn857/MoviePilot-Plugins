<template>
  <div>
    <div class="d-flex flex-wrap align-center justify-space-between ga-2 pa-3 border-b">
      <h3 class="text-h6">Emos 签到助手</h3>
      <div class="d-flex align-center ga-2">
        <VBtn
          size="small"
          :variant="activeTab === 'main' ? 'tonal' : 'text'"
          :color="activeTab === 'main' ? 'primary' : undefined"
          prepend-icon="mdi-calendar-check"
          @click="activeTab = 'main'"
        >
          签到状态
        </VBtn>
        <VBtn
          size="small"
          :variant="activeTab === 'history' ? 'tonal' : 'text'"
          :color="activeTab === 'history' ? 'primary' : undefined"
          prepend-icon="mdi-history"
          @click="activeTab = 'history'"
        >
          签到历史
        </VBtn>
        <VBtn
          size="small"
          variant="outlined"
          prepend-icon="mdi-cog"
          @click="emit('switch')"
        >
          配置
        </VBtn>
        <VBtn
          icon="mdi-close"
          size="small"
          variant="text"
          aria-label="关闭"
          title="关闭"
          @click="emit('close')"
        />
      </div>
    </div>
    <AppPage
      :api="api"
      :plugin-id="pluginId"
      :source-plugin-id="sourcePluginId"
      :nav-key="activeTab"
      :hide-title="true"
    />
  </div>
</template>

<script setup>
import { ref } from 'vue'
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
  sourcePluginId: {
    type: String,
    default: 'EmosSignIn',
  },
})

const emit = defineEmits(['close', 'switch'])
const activeTab = ref('main')
</script>
