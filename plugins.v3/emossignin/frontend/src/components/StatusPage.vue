<template>
  <div class="pa-4">
    <h2 v-if="!hideTitle" class="text-h5 mb-4">Emos 签到助手</h2>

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
    <VAlert
      v-if="success"
      type="success"
      variant="tonal"
      class="mb-3"
      closable
      density="compact"
      @click:close="success = ''"
    >
      {{ success }}
    </VAlert>

    <!-- 签到状态 -->
    <VCard class="mb-4" border>
      <VCardItem>
        <VCardTitle>签到状态</VCardTitle>
        <VCardSubtitle>
          <VChip :color="statusColor" size="small" variant="flat" class="mt-1">
            {{ statusText }}
          </VChip>
        </VCardSubtitle>
      </VCardItem>
      <VCardText>
        <div class="text-body-2 text-medium-emphasis mb-3">
          {{ lastSigninDisplay }}
        </div>
        <VBtn
          color="primary"
          variant="tonal"
          :disabled="!canSign"
          :loading="signing"
          prepend-icon="mdi-calendar-check"
          @click="emit('sign-in')"
        >
          {{ signing ? '签到中...' : '立即签到' }}
        </VBtn>
        <VBtn
          class="ml-2"
          variant="text"
          :loading="loading"
          prepend-icon="mdi-refresh"
          @click="emit('refresh')"
        >
          刷新
        </VBtn>
        <span
          v-if="!tokenConfigured"
          class="text-caption text-medium-emphasis ml-3"
        >
          请先在插件设置中配置密钥
        </span>
        <span
          v-else-if="signedToday"
          class="text-caption text-medium-emphasis ml-3"
        >
          今日已签到，明天再来吧
        </span>
      </VCardText>
    </VCard>

    <!-- 萝卜统计 -->
    <VCard class="mb-4" border>
      <VCardItem>
        <VCardTitle>萝卜统计</VCardTitle>
      </VCardItem>
      <VCardText>
        <VRow>
          <VCol cols="6" sm="4">
            <div class="text-h5 font-weight-bold text-primary">
              {{ formatCarrots(stats.total_carrots) }}
            </div>
            <div class="text-body-2 text-medium-emphasis">累计萝卜</div>
          </VCol>
          <VCol cols="6" sm="4">
            <div class="text-h5 font-weight-bold text-secondary">
              {{ stats.total_signins || 0 }}
            </div>
            <div class="text-body-2 text-medium-emphasis">签到次数</div>
          </VCol>
          <VCol cols="12" sm="4">
            <div class="text-h5 font-weight-bold text-success">
              {{ continuousDaysDisplay }} 天
            </div>
            <div class="text-body-2 text-medium-emphasis">连续签到</div>
          </VCol>
        </VRow>
      </VCardText>
    </VCard>

    <!-- 用户信息 -->
    <VCard v-if="userInfo" class="mb-4" border>
      <VCardItem>
        <VCardTitle>用户信息</VCardTitle>
      </VCardItem>
      <VCardText>
        <VRow>
          <VCol v-if="userInfo.pseudonym" cols="6" sm="4">
            <div class="text-subtitle-2 text-medium-emphasis">笔名</div>
            <div class="text-body-1">{{ userInfo.pseudonym }}</div>
          </VCol>
          <VCol v-if="userInfo.size_upload != null" cols="6" sm="4">
            <div class="text-subtitle-2 text-medium-emphasis">上传量</div>
            <div class="text-body-1">{{ formatBytes(userInfo.size_upload) }}</div>
          </VCol>
          <VCol v-if="userInfo.invite_remaining != null" cols="6" sm="4">
            <div class="text-subtitle-2 text-medium-emphasis">可邀请人数</div>
            <div class="text-body-1">{{ userInfo.invite_remaining }}</div>
          </VCol>
        </VRow>
      </VCardText>
    </VCard>

    <!-- 当前配置 -->
    <VCard border>
      <VCardItem>
        <VCardTitle>当前配置</VCardTitle>
      </VCardItem>
      <VCardText>
        <VRow>
          <VCol cols="12" sm="6">
            <div class="text-subtitle-2 text-medium-emphasis">接口地址</div>
            <div class="text-body-2">{{ config.base_url || '未配置' }}</div>
          </VCol>
          <VCol cols="6" sm="3">
            <div class="text-subtitle-2 text-medium-emphasis">定时任务</div>
            <div class="text-body-2">{{ config.cron || '未配置' }}</div>
          </VCol>
          <VCol cols="6" sm="3">
            <div class="text-subtitle-2 text-medium-emphasis">通知</div>
            <VChip
              :color="config.notify ? 'success' : 'grey'"
              size="x-small"
              variant="flat"
            >
              {{ config.notify ? '已开启' : '未开启' }}
            </VChip>
          </VCol>
          <VCol cols="12" sm="6">
            <div class="text-subtitle-2 text-medium-emphasis">签到附言</div>
            <div class="text-body-2">
              {{ signContentDisplay }}
            </div>
          </VCol>
        </VRow>
      </VCardText>
    </VCard>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { formatBytes, formatCarrots, formatDate, formatDateTime } from '../utils/format'

const props = defineProps({
  statusData: {
    type: Object,
    default: () => ({
      enabled: false,
      token_configured: false,
      signed_today: false,
      sign_status: null,
      stats: {},
      config: {},
      user_info: null,
    }),
  },
  loading: { type: Boolean, default: false },
  signing: { type: Boolean, default: false },
  error: { type: String, default: '' },
  success: { type: String, default: '' },
  hideTitle: { type: Boolean, default: false },
})

const emit = defineEmits(['refresh', 'sign-in'])

const stats = computed(() => props.statusData.stats || {})
const config = computed(() => props.statusData.config || {})
const userInfo = computed(() => props.statusData.user_info || null)
const signedToday = computed(() => props.statusData.signed_today)
const tokenConfigured = computed(() => props.statusData.token_configured)
const signStatus = computed(() => props.statusData.sign_status)

const statusText = computed(() => {
  if (!tokenConfigured.value) return '未配置密钥'
  if (signedToday.value) return '今日已签到'
  return '今日未签到'
})

const statusColor = computed(() => {
  if (!tokenConfigured.value) return 'grey'
  if (signedToday.value) return 'success'
  return 'warning'
})

const canSign = computed(() => {
  return (
    tokenConfigured.value &&
    !signedToday.value &&
    !props.signing &&
    !props.loading
  )
})

const continuousDaysDisplay = computed(() => {
  const days = stats.value.continuous_days ?? signStatus.value?.continuous_days ?? 0
  return Number.isFinite(Number(days)) ? Number(days) : 0
})

const signContentDisplay = computed(() => {
  if (config.value.random_saying) {
    return config.value.sign_content
      ? `一言随机附言（回退: ${config.value.sign_content}）`
      : '一言随机附言'
  }
  return config.value.sign_content || '（未设置，留空则默认签到）'
})

const lastSigninDisplay = computed(() => {
  if (!props.statusData.signed_today) {
    const lastDate = stats.value.last_signin_date
    return lastDate ? `上次签到: ${formatDate(lastDate)}` : '暂无签到记录'
  }
  const signInfo = signStatus.value
  if (signInfo && typeof signInfo === 'object') {
    const parts = []
    const ts = signInfo.sign_at || signInfo.created_at || signInfo.date
    if (ts) {
      parts.push(`签到时间: ${formatDateTime(ts)}`)
    } else {
      parts.push('今日已签到')
    }
    if (signInfo.earn_point != null) {
      parts.push(`今日 +${formatCarrots(signInfo.earn_point)} 🥕`)
    }
    if (signInfo.sign_index != null) {
      parts.push(`第 ${signInfo.sign_index} 名`)
    }
    return parts.join(' · ')
  }
  return '今日已签到'
})
</script>
