<template>
  <div class="pa-4">
    <div class="d-flex align-center justify-space-between mb-4">
      <h2 v-if="!hideTitle" class="text-h5">签到历史</h2>
      <VBtn
        size="small"
        variant="text"
        :loading="loading"
        prepend-icon="mdi-refresh"
        @click="loadHistory"
      >
        刷新
      </VBtn>
    </div>

    <VAlert
      v-if="error"
      type="error"
      variant="tonal"
      class="mb-3"
      closable
      @click:close="error = ''"
    >
      {{ error }}
    </VAlert>

    <VCard v-if="history.length > 0" class="mb-4" border color="surface">
      <VCardText>
        <span class="text-body-2 text-medium-emphasis">
          共 {{ total }} 条签到记录，累计获得
          <strong>{{ formatCarrots(totalCarrots) }}</strong>
          萝卜
        </span>
      </VCardText>
    </VCard>

    <VCard border>
      <VCardText v-if="loading" class="text-center pa-6">
        <VProgressCircular indeterminate color="primary" />
        <div class="text-body-2 text-medium-emphasis mt-2">加载中...</div>
      </VCardText>

      <VAlert
        v-else-if="history.length === 0"
        type="info"
        variant="tonal"
        class="ma-4"
      >
        暂无签到记录，快去签到吧！
      </VAlert>

      <div v-else>
        <!-- 移动端卡片列表 -->
        <div class="d-sm-none">
          <VCard
            v-for="(record, index) in history"
            :key="record.date || index"
            variant="flat"
            :class="[
              'border-b-sm px-4 py-3',
              { 'border-b': index < history.length - 1 },
            ]"
          >
            <div class="d-flex justify-space-between align-center mb-2">
              <strong>{{ formatDate(record.date) }}</strong>
              <VChip color="primary" size="small" variant="flat">
                +{{ formatCarrots(record.carrot_earned) }} 🥕
              </VChip>
            </div>
            <div class="text-caption text-medium-emphasis">
              {{ formatDateTime(record.timestamp) }}
              <span v-if="record.continuous_days != null">
                · 连续 {{ record.continuous_days }} 天
              </span>
            </div>
            <div v-if="record.content" class="text-body-2 mt-1">
              "{{ record.content }}"
            </div>
          </VCard>
        </div>

        <!-- 桌面端表格 -->
        <VDataTable
          class="d-none d-sm-block"
          :headers="columns"
          :items="history"
          :items-per-page="20"
          :items-per-page-options="[10, 20, 50]"
          hover
        >
          <template #item.date="{ item }">
            {{ formatDate(item.date) }}
          </template>
          <template #item.carrot_earned="{ item }">
            <span class="text-primary font-weight-medium">
              +{{ formatCarrots(item.carrot_earned) }}
            </span>
          </template>
          <template #item.content="{ item }">
            <span v-if="item.content">"{{ item.content }}"</span>
            <span v-else class="text-medium-emphasis">-</span>
          </template>
          <template #item.timestamp="{ item }">
            {{ formatDateTime(item.timestamp) }}
          </template>
        </VDataTable>
      </div>
    </VCard>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  formatCarrots,
  formatDate,
  formatDateTime,
  resolveApi,
  unwrapResponse,
} from '../utils/format'

const props = defineProps({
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
  hideTitle: {
    type: Boolean,
    default: false,
  },
})

const loading = ref(false)
const error = ref('')
const history = ref([])
const total = ref(0)

const clientApi = computed(() => resolveApi(props.api))
const pluginBase = computed(() => `plugin/${props.pluginId || 'EmosSignIn'}`)

const columns = [
  { key: 'date', title: '日期', width: '120px' },
  { key: 'carrot_earned', title: '获得萝卜', width: '100px', align: 'end' },
  { key: 'content', title: '签到附言' },
  { key: 'timestamp', title: '签到时间', width: '180px' },
]

const totalCarrots = computed(() =>
  history.value.reduce((sum, r) => sum + Number(r.carrot_earned || 0), 0),
)

async function loadHistory() {
  loading.value = true
  error.value = ''
  try {
    const response = await clientApi.value.get(`${pluginBase.value}/history`, {
      feedback: 'silent',
    })
    if (response && response.success === false) {
      error.value = response.message || '加载历史失败'
      return
    }
    const data = unwrapResponse(response) || {}
    history.value = data.history || []
    total.value = data.total ?? history.value.length
  } catch (err) {
    error.value = err?.message || '加载历史失败'
  } finally {
    loading.value = false
  }
}

defineExpose({ loadHistory })
onMounted(loadHistory)
</script>
