import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import _sfc_main$1 from './__federation_expose_AppPage-CrHZemmz.js';

const {createElementVNode:_createElementVNode,createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,openBlock:_openBlock,createElementBlock:_createElementBlock} = await importShared('vue');


const _hoisted_1 = { class: "d-flex flex-wrap align-center justify-space-between ga-2 pa-3 border-b" };
const _hoisted_2 = { class: "d-flex align-center ga-2" };

const {ref} = await importShared('vue');


const _sfc_main = {
  __name: 'Page',
  props: {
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
  emits: ['close', 'switch'],
  setup(__props, { emit: __emit }) {



const emit = __emit;
const activeTab = ref('main');

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");

  return (_openBlock(), _createElementBlock("div", null, [
    _createElementVNode("div", _hoisted_1, [
      _cache[7] || (_cache[7] = _createElementVNode("h3", { class: "text-h6" }, "Emos 签到助手", -1)),
      _createElementVNode("div", _hoisted_2, [
        _createVNode(_component_VBtn, {
          size: "small",
          variant: activeTab.value === 'main' ? 'tonal' : 'text',
          color: activeTab.value === 'main' ? 'primary' : undefined,
          "prepend-icon": "mdi-calendar-check",
          onClick: _cache[0] || (_cache[0] = $event => (activeTab.value = 'main'))
        }, {
          default: _withCtx(() => [...(_cache[4] || (_cache[4] = [
            _createTextVNode(" 签到状态 ", -1)
          ]))]),
          _: 1
        }, 8, ["variant", "color"]),
        _createVNode(_component_VBtn, {
          size: "small",
          variant: activeTab.value === 'history' ? 'tonal' : 'text',
          color: activeTab.value === 'history' ? 'primary' : undefined,
          "prepend-icon": "mdi-history",
          onClick: _cache[1] || (_cache[1] = $event => (activeTab.value = 'history'))
        }, {
          default: _withCtx(() => [...(_cache[5] || (_cache[5] = [
            _createTextVNode(" 签到历史 ", -1)
          ]))]),
          _: 1
        }, 8, ["variant", "color"]),
        _createVNode(_component_VBtn, {
          size: "small",
          variant: "outlined",
          "prepend-icon": "mdi-cog",
          onClick: _cache[2] || (_cache[2] = $event => (emit('switch')))
        }, {
          default: _withCtx(() => [...(_cache[6] || (_cache[6] = [
            _createTextVNode(" 配置 ", -1)
          ]))]),
          _: 1
        }),
        _createVNode(_component_VBtn, {
          icon: "mdi-close",
          size: "small",
          variant: "text",
          "aria-label": "关闭",
          title: "关闭",
          onClick: _cache[3] || (_cache[3] = $event => (emit('close')))
        })
      ])
    ]),
    _createVNode(_sfc_main$1, {
      api: __props.api,
      "plugin-id": __props.pluginId,
      "source-plugin-id": __props.sourcePluginId,
      "nav-key": activeTab.value,
      "hide-title": true
    }, null, 8, ["api", "plugin-id", "source-plugin-id", "nav-key"])
  ]))
}
}

};

export { _sfc_main as default };
