import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { validateCronClient } from './format-DsXT9EMq.js';

const {createElementVNode:_createElementVNode,resolveComponent:_resolveComponent,createVNode:_createVNode,createTextVNode:_createTextVNode,withCtx:_withCtx,toDisplayString:_toDisplayString,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementBlock:_createElementBlock} = await importShared('vue');


const _hoisted_1 = { class: "pa-4" };
const _hoisted_2 = { class: "d-flex align-center justify-space-between mb-4" };
const _hoisted_3 = { class: "mb-4" };
const _hoisted_4 = { class: "mb-4" };
const _hoisted_5 = { class: "mb-4" };
const _hoisted_6 = { class: "mb-4" };
const _hoisted_7 = { class: "mb-4" };
const _hoisted_8 = { class: "mb-4" };
const _hoisted_9 = { class: "mb-4" };
const _hoisted_10 = { class: "mb-4" };
const _hoisted_11 = { class: "mb-4" };
const _hoisted_12 = { class: "mb-6" };
const _hoisted_13 = { class: "d-flex ga-3" };

const {reactive,ref,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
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
},
  emits: ['save', 'close', 'switch'],
  setup(__props, { emit: __emit }) {

const props = __props;

const emit = __emit;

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
});

function applyConfig(cfg) {
  const source = cfg || {};
  form.enabled = source.enabled ?? false;
  form.base_url = source.base_url ?? 'https://emos.best';
  form.token = source.token ?? '';
  form.cron = source.cron ?? '0 8 * * *';
  form.sign_content = source.sign_content ?? '';
  form.notify = source.notify ?? true;
  form.onlyonce = source.onlyonce ?? false;
  form.show_sidebar = source.show_sidebar ?? true;
  form.random_saying = source.random_saying ?? false;
  form.random_saying_url = source.random_saying_url ?? 'https://v1.hitokoto.cn';
}

watch(
  () => props.initialConfig,
  (cfg) => applyConfig(cfg),
  { deep: true, immediate: true },
);

const saving = ref(false);
const validationError = ref('');

function isValidHttpUrl(value) {
  try {
    const u = new URL(value);
    return u.protocol === 'http:' || u.protocol === 'https:'
  } catch {
    return false
  }
}

function handleSave() {
  validationError.value = '';
  const baseUrl = String(form.base_url || '').trim().replace(/\/+$/, '') || 'https://emos.best';
  if (!isValidHttpUrl(baseUrl)) {
    validationError.value = '接口地址必须以 http:// 或 https:// 开头';
    return
  }

  const cron = String(form.cron || '').trim() || '0 8 * * *';
  const cronErr = validateCronClient(cron);
  if (cronErr) {
    validationError.value = cronErr;
    return
  }

  const sayingUrl =
    String(form.random_saying_url || '').trim().replace(/\/+$/, '') || 'https://v1.hitokoto.cn';
  if (form.random_saying && !isValidHttpUrl(sayingUrl)) {
    validationError.value = '一言 API 地址必须以 http:// 或 https:// 开头';
    return
  }

  saving.value = true;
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
    };
    emit('save', payload);
  } finally {
    saving.value = false;
  }
}

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VSwitch = _resolveComponent("VSwitch");
  const _component_VTextField = _resolveComponent("VTextField");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VCard = _resolveComponent("VCard");

  return (_openBlock(), _createElementBlock("div", _hoisted_1, [
    _createElementVNode("div", _hoisted_2, [
      _cache[13] || (_cache[13] = _createElementVNode("h2", { class: "text-h5" }, "Emos 签到助手 - 配置", -1)),
      _createVNode(_component_VBtn, {
        icon: "mdi-close",
        size: "small",
        variant: "text",
        "aria-label": "关闭",
        title: "关闭",
        onClick: _cache[0] || (_cache[0] = $event => (emit('close')))
      })
    ]),
    _createVNode(_component_VAlert, {
      type: "info",
      variant: "tonal",
      class: "mb-4",
      density: "compact"
    }, {
      default: _withCtx(() => [...(_cache[14] || (_cache[14] = [
        _createTextVNode(" 配置 Emos 站点的自动签到。「密钥」从 Emos 主站获取，格式为 xx_xxx。 ", -1)
      ]))]),
      _: 1
    }),
    (validationError.value)
      ? (_openBlock(), _createBlock(_component_VAlert, {
          key: 0,
          type: "error",
          variant: "tonal",
          class: "mb-4",
          density: "compact",
          closable: "",
          "onClick:close": _cache[1] || (_cache[1] = $event => (validationError.value = ''))
        }, {
          default: _withCtx(() => [
            _createTextVNode(_toDisplayString(validationError.value), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode("", true),
    _createVNode(_component_VCard, { border: "" }, {
      default: _withCtx(() => [
        _createVNode(_component_VCardText, null, {
          default: _withCtx(() => [
            _createElementVNode("div", _hoisted_3, [
              _createVNode(_component_VSwitch, {
                modelValue: form.enabled,
                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((form.enabled) = $event)),
                label: "启用插件",
                color: "primary",
                "hide-details": ""
              }, null, 8, ["modelValue"])
            ]),
            _createElementVNode("div", _hoisted_4, [
              _createVNode(_component_VTextField, {
                modelValue: form.base_url,
                "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((form.base_url) = $event)),
                label: "接口地址",
                placeholder: "https://emos.best",
                "hide-details": ""
              }, null, 8, ["modelValue"])
            ]),
            _createElementVNode("div", _hoisted_5, [
              _createVNode(_component_VTextField, {
                modelValue: form.token,
                "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((form.token) = $event)),
                label: "密钥 (Bearer Token)",
                placeholder: "格式: xx_xxx",
                type: "password",
                "hide-details": ""
              }, null, 8, ["modelValue"])
            ]),
            _createElementVNode("div", _hoisted_6, [
              _cache[15] || (_cache[15] = _createElementVNode("div", { class: "text-subtitle-2 mb-1" }, "签到时间", -1)),
              _createVNode(_component_VTextField, {
                modelValue: form.cron,
                "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((form.cron) = $event)),
                label: "Cron 表达式",
                placeholder: "0 8 * * *",
                "hide-details": ""
              }, null, 8, ["modelValue"]),
              _cache[16] || (_cache[16] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-1" }, " 请勿将签到时间设置为 0:00（凌晨），且禁止使用 * 或 / 高频轮询，否则可能导致账号被限制。 ", -1))
            ]),
            _createElementVNode("div", _hoisted_7, [
              _createVNode(_component_VTextField, {
                modelValue: form.sign_content,
                "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((form.sign_content) = $event)),
                label: "签到附言（可选）",
                placeholder: "说点什么进行随机签到以获得更多萝卜",
                "hide-details": "",
                counter: "10",
                maxlength: "10"
              }, null, 8, ["modelValue"])
            ]),
            _createElementVNode("div", _hoisted_8, [
              _createVNode(_component_VSwitch, {
                modelValue: form.notify,
                "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((form.notify) = $event)),
                label: "签到通知",
                color: "primary",
                "hide-details": ""
              }, null, 8, ["modelValue"]),
              _cache[17] || (_cache[17] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-1" }, " 签到成功或失败时通过系统通知渠道推送消息 ", -1))
            ]),
            _createElementVNode("div", _hoisted_9, [
              _createVNode(_component_VSwitch, {
                modelValue: form.onlyonce,
                "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((form.onlyonce) = $event)),
                label: "立即执行一次",
                color: "primary",
                "hide-details": ""
              }, null, 8, ["modelValue"]),
              _cache[18] || (_cache[18] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-1" }, " 保存后将立即执行一次签到（用于测试配置是否正常） ", -1))
            ]),
            _createElementVNode("div", _hoisted_10, [
              _createVNode(_component_VSwitch, {
                modelValue: form.show_sidebar,
                "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((form.show_sidebar) = $event)),
                label: "启用左侧导航",
                color: "primary",
                "hide-details": ""
              }, null, 8, ["modelValue"]),
              _cache[19] || (_cache[19] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-1" }, " 在侧栏显示插件入口 ", -1))
            ]),
            _createElementVNode("div", _hoisted_11, [
              _createVNode(_component_VTextField, {
                modelValue: form.random_saying_url,
                "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((form.random_saying_url) = $event)),
                label: "一言 API 地址",
                placeholder: "https://v1.hitokoto.cn",
                "hide-details": "",
                disabled: !form.random_saying
              }, null, 8, ["modelValue", "disabled"])
            ]),
            _createElementVNode("div", _hoisted_12, [
              _createVNode(_component_VSwitch, {
                modelValue: form.random_saying,
                "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((form.random_saying) = $event)),
                label: "启用一言附言",
                color: "primary",
                "hide-details": ""
              }, null, 8, ["modelValue"]),
              _cache[20] || (_cache[20] = _createElementVNode("div", { class: "text-caption text-medium-emphasis mt-1" }, " 开启后直接通过 max_length=10 参数拉取 10 字以内的完整短句作为签到附言（默认使用 Hitokoto） ", -1))
            ]),
            _createElementVNode("div", _hoisted_13, [
              _createVNode(_component_VBtn, {
                color: "primary",
                loading: saving.value,
                onClick: handleSave
              }, {
                default: _withCtx(() => [...(_cache[21] || (_cache[21] = [
                  _createTextVNode(" 保存配置 ", -1)
                ]))]),
                _: 1
              }, 8, ["loading"]),
              _createVNode(_component_VBtn, {
                variant: "outlined",
                onClick: _cache[12] || (_cache[12] = $event => (emit('close')))
              }, {
                default: _withCtx(() => [...(_cache[22] || (_cache[22] = [
                  _createTextVNode("取消", -1)
                ]))]),
                _: 1
              })
            ])
          ]),
          _: 1
        })
      ]),
      _: 1
    })
  ]))
}
}

};

export { _sfc_main as default };
