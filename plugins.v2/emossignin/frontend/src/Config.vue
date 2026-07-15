<template>
  <div class="pa-4">
    <h2 class="text-h5 mb-4">Emos 签到助手 - 配置</h2>
    <VAlert type="info" variant="tonal" class="mb-4" density="compact">
      配置 Emos 站点的自动签到。「密钥」从 Emos 主站获取，格式为 xx_xxx。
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
            请勿将签到时间设置为 0:00（凌晨），否则可能导致账号被限制。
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
            placeholder="https://uapis.cn"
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
            开启后优先拉取短中文一言并作为签到 content（Emos 限制最多 10 字，超长会截断）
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
import { reactive, ref } from 'vue'

const props = defineProps({
  initialConfig: {
    type: Object,
    default: () => ({}),
  },
  pluginId: {
    type: String,
    default: 'EmosSignIn',
  },
})

const emit = defineEmits(['save', 'close'])

const form = reactive({
  enabled: props.initialConfig.enabled ?? false,
  base_url: props.initialConfig.base_url ?? 'https://emos.best',
  token: props.initialConfig.token ?? '',
  cron: props.initialConfig.cron ?? '0 8 * * *',
  sign_content: props.initialConfig.sign_content ?? '',
  notify: props.initialConfig.notify ?? true,
  onlyonce: props.initialConfig.onlyonce ?? false,
  show_sidebar: props.initialConfig.show_sidebar ?? true,
  random_saying: props.initialConfig.random_saying ?? false,
  random_saying_url: props.initialConfig.random_saying_url ?? 'https://uapis.cn',
})

const saving = ref(false)

function handleSave() {
  saving.value = true
  const payload = {
    enabled: form.enabled,
    base_url: form.base_url,
    token: form.token,
    cron: form.cron,
    sign_content: form.sign_content,
    notify: form.notify,
    onlyonce: form.onlyonce,
    show_sidebar: form.show_sidebar,
    random_saying: form.random_saying,
    random_saying_url: form.random_saying_url,
  }
  emit('save', payload)
  saving.value = false
}
</script>
