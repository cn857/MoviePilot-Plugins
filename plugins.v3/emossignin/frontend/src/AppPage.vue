<template>
  <StatusPage
    v-if="currentPage === 'main'"
    :status-data="statusData"
    :loading="loading"
    :signing="signing"
    :error="error"
    :success="success"
    :hide-title="hideTitle"
    @refresh="refreshStatus"
    @sign-in="triggerSignIn"
  />
  <HistoryPage
    v-else
    :api="clientApi"
    :plugin-id="pluginId"
    :source-plugin-id="sourcePluginId"
    :hide-title="hideTitle"
  />
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import StatusPage from './components/StatusPage.vue'
import HistoryPage from './components/HistoryPage.vue'
import { resolveApi, unwrapResponse } from './utils/format'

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
const lastForceRefreshAt = ref(0)

const REFRESH_THROTTLE_MS = 5000

const statusData = ref({
  enabled: false,
  token_configured: false,
  signed_today: false,
  sign_status: null,
  stats: {
    total_signins: 0,
    total_carrots: 0,
    last_signin_date: null,
    continuous_days: 0,
  },
  config: {
    base_url: '',
    cron: '',
    sign_content: '',
    notify: false,
    random_saying: false,
    random_saying_url: 'https://v1.hitokoto.cn',
  },
  user_info: null,
})

const clientApi = computed(() => resolveApi(props.api))
const pluginBase = computed(() => `plugin/${props.pluginId || 'EmosSignIn'}`)
const currentPage = computed(() => (props.navKey === 'history' ? 'history' : 'main'))

async function loadStatus() {
  loading.value = true
  error.value = ''
  try {
    const response = await clientApi.value.get(`${pluginBase.value}/status`, {
      feedback: 'silent',
    })
    if (response && response.success === false) {
      error.value = response.message || '加载状态失败'
      return
    }
    const payload = unwrapResponse(response)
    if (payload && typeof payload === 'object') {
      statusData.value = payload
    }
  } catch (err) {
    error.value = err?.message || '加载状态失败'
  } finally {
    loading.value = false
  }
}

async function refreshStatus() {
  if (!statusData.value?.token_configured) {
    await loadStatus()
    return
  }
  const now = Date.now()
  if (now - lastForceRefreshAt.value < REFRESH_THROTTLE_MS) {
    return
  }
  lastForceRefreshAt.value = now
  loading.value = true
  error.value = ''
  try {
    const response = await clientApi.value.post(
      `${pluginBase.value}/refresh_status`,
      {},
      { feedback: 'silent' },
    )
    if (response && response.success === false) {
      error.value = response.message || '刷新状态失败'
      return
    }
    const payload = unwrapResponse(response)
    if (payload && typeof payload === 'object') {
      statusData.value = payload
    }
  } catch (err) {
    error.value = err?.message || '刷新状态失败'
  } finally {
    loading.value = false
  }
}

async function triggerSignIn() {
  signing.value = true
  error.value = ''
  success.value = ''
  try {
    const response = await clientApi.value.post(
      `${pluginBase.value}/sign`,
      {},
      { feedback: 'silent' },
    )
    const payload = unwrapResponse(response)
    if (payload && typeof payload === 'object') {
      if (payload.stats || payload.signed_today !== undefined) {
        statusData.value = { ...statusData.value, ...payload }
      } else if (payload.data && typeof payload.data === 'object') {
        statusData.value = { ...statusData.value, ...payload.data }
      }
    }

    const action = payload?.action || payload?.last_sign?.action
    const msg =
      response?.message || payload?.message || payload?.last_sign?.message || ''

    if (response?.success === false || action === 'failed' || action === 'skipped') {
      error.value = msg || '签到失败'
    } else if (action === 'signed') {
      success.value = msg || '签到成功！'
    } else if (action === 'already_signed' || statusData.value?.signed_today) {
      success.value = msg || '今日已签到'
    } else if (msg) {
      error.value = msg
    }
  } catch (err) {
    error.value = err?.message || '签到请求失败'
  } finally {
    signing.value = false
  }
}

defineExpose({
  loadStatus,
  refreshStatus,
  triggerSignIn,
  loading,
  signing,
})

onMounted(loadStatus)
</script>
