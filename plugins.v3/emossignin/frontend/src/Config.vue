<template>
  <div class="pa-4">
    <div class="d-flex align-center justify-space-between mb-4">
      <h2 class="text-h5">Emos 签到助手 - 配置</h2>
      <VBtn
        icon="mdi-close"
        size="small"
        variant="text"
        aria-label="关闭"
        title="关闭"
        @click="emit('close')"
      />
    </div>
    <VAlert type="info" variant="tonal" class="mb-4" density="compact">
      配置 Emos 站点的自动签到。「密钥」从 Emos 主站获取，格式为 xx_xxx。
    </VAlert>

    <VAlert
      v-if="validationError"
      type="error"
      variant="tonal"
      class="mb-4"
      density="compact"
      closable
      @click:close="validationError = ''"
    >
      {{ validationError }}
    </VAlert>

    <VCard border>
      <VCardText>
        <div class="mb-4">
          <VSwitch
            v-model="form.enabled"
            label="启用插件"
            color="primary"
            hide-details
          />
        </div>

        <div class="mb-4">
          <VTextField
            v-model="form.base_url"
            label="接口地址"
            placeholder="https://emos.best"
            hide-details
          />
        </div>

        <div class="mb-4">
          <VTextField
            v-model="form.token"
            label="密钥 (Bearer Token)"
            placeholder="格式: xx_xxx"
            type="password"
            hide-details
          />
        </div>

        <div class="mb-4">
          <div class="text-subtitle-2 mb-1">签到时间</div>
          <VTextField
            v-model="form.cron"
            label="Cron 表达式"
            placeholder="0 8 * * *"
            hide-details
          />
          <div class="text-caption text-medium-emphasis mt-1">
            请勿将签到时间设置为 0:00（凌晨），且禁止使用 * 或 / 高频轮询，否则可能导致账号被限制。
          </div>
        </div>

        <div class="mb-4">
          <VTextField
            v-model="form.sign_content"
            label="签到附言（可选）"
            placeholder="说点什么进行随机签到以获得更多萝卜"
            hide-details
            counter="10"
            maxlength="10"
          />
        </div>

        <div class="mb-4">
          <VSwitch
            v-model="form.notify"
            label="签到通知"
            color="primary"
            hide-details
          />
          <div class="text-caption text-medium-emphasis mt-1">
            签到成功或失败时通过系统通知渠道推送消息
          </div>
        </div>

        <div class="mb-4">
          <VSwitch
            v-model="form.onlyonce"
            label="立即执行一次"
            color="primary"
            hide-details
          />
          <div class="text-caption text-medium-emphasis mt-1">
            保存后将立即执行一次签到（用于测试配置是否正常）
          </div>
        </div>

        <div class="mb-4">
          <VSwitch
            v-model="form.show_sidebar"
            label="启用左侧导航"
            color="primary"
            hide-details
          />
          <div class="text-caption text-medium-emphasis mt-1">
            在侧栏显示插件入口
          </div>
        </div>

        <div class="mb-4">
          <VTextField
            v-model="form.random_saying_url"
            label="一言 API 地址"
            placeholder="https://v1.hitokoto.cn"
            hide-details
            :disabled="!form.random_saying"
          />
        </div>

        <div class="mb-6">
          <VSwitch
            v-model="form.random_saying"
            label="启用一言附言"
            color="primary"
            hide-details
          />
          <div class="text-caption text-medium-emphasis mt-1">
            开启后直接通过 max_length=10 参数拉取 10 字以内的完整短句作为签到附言（默认使用 Hitokoto）
          </div>
        </div>

        <div class="d-flex ga-3">
          <VBtn color="primary" :loading="saving" @click="handleSave">
            保存配置
          </VBtn>
          <VBtn variant="outlined" @click="emit('close')">取消</VBtn>
        </div>
      </VCardText>
    </VCard>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { validateCronClient } from './utils/format'

const props = defineProps({
  initialConfig: {
    type: Object,
    default: () => ({}),
  },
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

const emit = defineEmits(['save', 'close', 'switch'])

const form = reactive({
  enabled: false,
  base_url: 'https://emos.best',
  token: '',
  cron: '0 8 * * *',
  sign_content: '',
  notify: true,
  onlyonce: false,
  show_sidebar: true,
  random_saying: false,
  random_saying_url: 'https://v1.hitokoto.cn',
})

function applyConfig(cfg) {
  const source = cfg || {}
  form.enabled = source.enabled ?? false
  form.base_url = source.base_url ?? 'https://emos.best'
  form.token = source.token ?? ''
  form.cron = source.cron ?? '0 8 * * *'
  form.sign_content = source.sign_content ?? ''
  form.notify = source.notify ?? true
  form.onlyonce = source.onlyonce ?? false
  form.show_sidebar = source.show_sidebar ?? true
  form.random_saying = source.random_saying ?? false
  form.random_saying_url = source.random_saying_url ?? 'https://v1.hitokoto.cn'
}

watch(
  () => props.initialConfig,
  (cfg) => applyConfig(cfg),
  { deep: true, immediate: true },
)

const saving = ref(false)
const validationError = ref('')

function isValidHttpUrl(value) {
  try {
    const u = new URL(value)
    return u.protocol === 'http:' || u.protocol === 'https:'
  } catch {
    return false
  }
}

function handleSave() {
  validationError.value = ''
  const baseUrl = String(form.base_url || '').trim().replace(/\/+$/, '') || 'https://emos.best'
  if (!isValidHttpUrl(baseUrl)) {
    validationError.value = '接口地址必须以 http:// 或 https:// 开头'
    return
  }

  const cron = String(form.cron || '').trim() || '0 8 * * *'
  const cronErr = validateCronClient(cron)
  if (cronErr) {
    validationError.value = cronErr
    return
  }

  const sayingUrl =
    String(form.random_saying_url || '').trim().replace(/\/+$/, '') || 'https://v1.hitokoto.cn'
  if (form.random_saying && !isValidHttpUrl(sayingUrl)) {
    validationError.value = '一言 API 地址必须以 http:// 或 https:// 开头'
    return
  }

  saving.value = true
  try {
    const payload = {
      enabled: Boolean(form.enabled),
      base_url: baseUrl,
      token: String(form.token || '').trim(),
      cron,
      sign_content: String(form.sign_content || '').trim(),
      notify: Boolean(form.notify),
      onlyonce: Boolean(form.onlyonce),
      show_sidebar: Boolean(form.show_sidebar),
      random_saying: Boolean(form.random_saying),
      random_saying_url: sayingUrl,
    }
    emit('save', payload)
  } finally {
    saving.value = false
  }
}
</script>
