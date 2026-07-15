<template>
  <StatusPage
    v-if="currentPage === 'main'"
    :status-data="statusData"
    :loading="loading"
    :signing="signing"
    :error="error"
    :success="success"
    :hide-title="hideTitle"
    @refresh="loadStatus"
    @sign-in="triggerSignIn"
  />
  <HistoryPage
    v-else
    :api="api"
    :plugin-id="pluginId"
    :hide-title="hideTitle"
  />
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import StatusPage from './components/StatusPage.vue'
import HistoryPage from './components/HistoryPage.vue'
import { unwrapResponse } from './utils/format'

const props = defineProps({
  api: {
    type: Object,
    default: () => ({}),
  },
  pluginId: {
    type: String,
    default: 'EmosSignIn',
  },
  navKey: {
    type: String,
    default: 'main',
  },
  hideTitle: {
    type: Boolean,
    default: false,
  },
})

const loading = ref(false)
const signing = ref(false)
const error = ref('')
const success = ref('')

const statusData = ref({
  enabled: false,
  token_configured: false,
  signed_today: false,
  sign_status: null,
  stats: {
    total_signins: 0,
    total_carrots: 0,
    last_signin_date: null,
  },
  config: {
    base_url: '',
    cron: '',
    sign_content: '',
    notify: false,
  },
  user_info: null,
})

const pluginBase = computed(() => `plugin/${props.pluginId || 'EmosSignIn'}`)
const currentPage = computed(() => (props.navKey === 'history' ? 'history' : 'main'))

async function loadStatus() {
  loading.value = true
  error.value = ''
  try {
    const response = await props.api.get(`${pluginBase.value}/status`)
    statusData.value = unwrapResponse(response) || statusData.value
  } catch (err) {
    error.value = err?.message || '加载状态失败'
  } finally {
    loading.value = false
  }
}

async function triggerSignIn() {
  signing.value = true
  error.value = ''
  success.value = ''
  try {
    const response = await props.api.post(`${pluginBase.value}/sign`)
    const payload = unwrapResponse(response) || statusData.value
    // sign API may return status payload nested or flat with action/message
    if (payload && typeof payload === 'object') {
      if (payload.stats || payload.signed_today !== undefined) {
        statusData.value = { ...statusData.value, ...payload }
      } else if (payload.data && typeof payload.data === 'object') {
        statusData.value = { ...statusData.value, ...payload.data }
      }
    }
    const action = payload?.action || payload?.last_sign?.action
    const msg = payload?.message || payload?.last_sign?.message || ''
    if (action === 'signed') {
      success.value = msg || '签到成功！'
    } else if (action === 'already_signed') {
      success.value = msg || '今日已签到'
    } else if (payload?.signed_today || statusData.value?.signed_today) {
      success.value = msg || '今日已签到'
    } else if (msg) {
      error.value = msg
    }
    // 签到后刷新一次完整状态
    await loadStatus()
  } catch (err) {
    error.value = err?.message || '签到请求失败'
  } finally {
    signing.value = false
  }
}

defineExpose({
  loadStatus,
  triggerSignIn,
  loading,
  signing,
})

onMounted(loadStatus)
</script>
