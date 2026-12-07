import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { formatDate, formatDateTime, formatCarrots, formatBytes, resolveApi, unwrapResponse } from './format-DsXT9EMq.js';

const {openBlock:_openBlock$2,createElementBlock:_createElementBlock$1,createCommentVNode:_createCommentVNode$2,toDisplayString:_toDisplayString$1,createTextVNode:_createTextVNode$1,resolveComponent:_resolveComponent$1,withCtx:_withCtx$1,createBlock:_createBlock$2,createVNode:_createVNode$1,createElementVNode:_createElementVNode$1,unref:_unref$1} = await importShared('vue');


const _hoisted_1$1 = { class: "pa-4" };
const _hoisted_2$1 = {
  key: 0,
  class: "text-h5 mb-4"
};
const _hoisted_3$1 = { class: "text-body-2 text-medium-emphasis mb-3" };
const _hoisted_4$1 = {
  key: 0,
  class: "text-caption text-medium-emphasis ml-3"
};
const _hoisted_5$1 = {
  key: 1,
  class: "text-caption text-medium-emphasis ml-3"
};
const _hoisted_6$1 = { class: "text-h5 font-weight-bold text-primary" };
const _hoisted_7$1 = { class: "text-h5 font-weight-bold text-secondary" };
const _hoisted_8$1 = { class: "text-h5 font-weight-bold text-success" };
const _hoisted_9$1 = { class: "text-body-1" };
const _hoisted_10$1 = { class: "text-body-1" };
const _hoisted_11$1 = { class: "text-body-1" };
const _hoisted_12$1 = { class: "text-body-2" };
const _hoisted_13$1 = { class: "text-body-2" };
const _hoisted_14 = { class: "text-body-2" };

const {computed: computed$2} = await importShared('vue');


const _sfc_main$2 = {
  __name: 'StatusPage',
  props: {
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
},
  emits: ['refresh', 'sign-in'],
  setup(__props, { emit: __emit }) {

const props = __props;

const emit = __emit;

const stats = computed$2(() => props.statusData.stats || {});
const config = computed$2(() => props.statusData.config || {});
const userInfo = computed$2(() => props.statusData.user_info || null);
const signedToday = computed$2(() => props.statusData.signed_today);
const tokenConfigured = computed$2(() => props.statusData.token_configured);
const signStatus = computed$2(() => props.statusData.sign_status);

const statusText = computed$2(() => {
  if (!tokenConfigured.value) return '未配置密钥'
  if (signedToday.value) return '今日已签到'
  return '今日未签到'
});

const statusColor = computed$2(() => {
  if (!tokenConfigured.value) return 'grey'
  if (signedToday.value) return 'success'
  return 'warning'
});

const canSign = computed$2(() => {
  return (
    tokenConfigured.value &&
    !signedToday.value &&
    !props.signing &&
    !props.loading
  )
});

const continuousDaysDisplay = computed$2(() => {
  const days = stats.value.continuous_days ?? signStatus.value?.continuous_days ?? 0;
  return Number.isFinite(Number(days)) ? Number(days) : 0
});

const signContentDisplay = computed$2(() => {
  if (config.value.random_saying) {
    return config.value.sign_content
      ? `一言随机附言（回退: ${config.value.sign_content}）`
      : '一言随机附言'
  }
  return config.value.sign_content || '（未设置，留空则默认签到）'
});

const lastSigninDisplay = computed$2(() => {
  if (!props.statusData.signed_today) {
    const lastDate = stats.value.last_signin_date;
    return lastDate ? `上次签到: ${formatDate(lastDate)}` : '暂无签到记录'
  }
  const signInfo = signStatus.value;
  if (signInfo && typeof signInfo === 'object') {
    const parts = [];
    const ts = signInfo.sign_at || signInfo.created_at || signInfo.date;
    if (ts) {
      parts.push(`签到时间: ${formatDateTime(ts)}`);
    } else {
      parts.push('今日已签到');
    }
    if (signInfo.earn_point != null) {
      parts.push(`今日 +${formatCarrots(signInfo.earn_point)} 🥕`);
    }
    if (signInfo.sign_index != null) {
      parts.push(`第 ${signInfo.sign_index} 名`);
    }
    return parts.join(' · ')
  }
  return '今日已签到'
});

return (_ctx, _cache) => {
  const _component_VAlert = _resolveComponent$1("VAlert");
  const _component_VCardTitle = _resolveComponent$1("VCardTitle");
  const _component_VChip = _resolveComponent$1("VChip");
  const _component_VCardSubtitle = _resolveComponent$1("VCardSubtitle");
  const _component_VCardItem = _resolveComponent$1("VCardItem");
  const _component_VBtn = _resolveComponent$1("VBtn");
  const _component_VCardText = _resolveComponent$1("VCardText");
  const _component_VCard = _resolveComponent$1("VCard");
  const _component_VCol = _resolveComponent$1("VCol");
  const _component_VRow = _resolveComponent$1("VRow");

  return (_openBlock$2(), _createElementBlock$1("div", _hoisted_1$1, [
    (!__props.hideTitle)
      ? (_openBlock$2(), _createElementBlock$1("h2", _hoisted_2$1, "Emos 签到助手"))
      : _createCommentVNode$2("", true),
    (__props.error)
      ? (_openBlock$2(), _createBlock$2(_component_VAlert, {
          key: 1,
          type: "error",
          variant: "tonal",
          class: "mb-3",
          closable: "",
          "onClick:close": _cache[0] || (_cache[0] = $event => (__props.error = ''))
        }, {
          default: _withCtx$1(() => [
            _createTextVNode$1(_toDisplayString$1(__props.error), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode$2("", true),
    (__props.success)
      ? (_openBlock$2(), _createBlock$2(_component_VAlert, {
          key: 2,
          type: "success",
          variant: "tonal",
          class: "mb-3",
          closable: "",
          density: "compact",
          "onClick:close": _cache[1] || (_cache[1] = $event => (__props.success = ''))
        }, {
          default: _withCtx$1(() => [
            _createTextVNode$1(_toDisplayString$1(__props.success), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode$2("", true),
    _createVNode$1(_component_VCard, {
      class: "mb-4",
      border: ""
    }, {
      default: _withCtx$1(() => [
        _createVNode$1(_component_VCardItem, null, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VCardTitle, null, {
              default: _withCtx$1(() => [...(_cache[4] || (_cache[4] = [
                _createTextVNode$1("签到状态", -1)
              ]))]),
              _: 1
            }),
            _createVNode$1(_component_VCardSubtitle, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VChip, {
                  color: statusColor.value,
                  size: "small",
                  variant: "flat",
                  class: "mt-1"
                }, {
                  default: _withCtx$1(() => [
                    _createTextVNode$1(_toDisplayString$1(statusText.value), 1)
                  ]),
                  _: 1
                }, 8, ["color"])
              ]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode$1(_component_VCardText, null, {
          default: _withCtx$1(() => [
            _createElementVNode$1("div", _hoisted_3$1, _toDisplayString$1(lastSigninDisplay.value), 1),
            _createVNode$1(_component_VBtn, {
              color: "primary",
              variant: "tonal",
              disabled: !canSign.value,
              loading: __props.signing,
              "prepend-icon": "mdi-calendar-check",
              onClick: _cache[2] || (_cache[2] = $event => (emit('sign-in')))
            }, {
              default: _withCtx$1(() => [
                _createTextVNode$1(_toDisplayString$1(__props.signing ? '签到中...' : '立即签到'), 1)
              ]),
              _: 1
            }, 8, ["disabled", "loading"]),
            _createVNode$1(_component_VBtn, {
              class: "ml-2",
              variant: "text",
              loading: __props.loading,
              "prepend-icon": "mdi-refresh",
              onClick: _cache[3] || (_cache[3] = $event => (emit('refresh')))
            }, {
              default: _withCtx$1(() => [...(_cache[5] || (_cache[5] = [
                _createTextVNode$1(" 刷新 ", -1)
              ]))]),
              _: 1
            }, 8, ["loading"]),
            (!tokenConfigured.value)
              ? (_openBlock$2(), _createElementBlock$1("span", _hoisted_4$1, " 请先在插件设置中配置密钥 "))
              : (signedToday.value)
                ? (_openBlock$2(), _createElementBlock$1("span", _hoisted_5$1, " 今日已签到，明天再来吧 "))
                : _createCommentVNode$2("", true)
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    _createVNode$1(_component_VCard, {
      class: "mb-4",
      border: ""
    }, {
      default: _withCtx$1(() => [
        _createVNode$1(_component_VCardItem, null, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VCardTitle, null, {
              default: _withCtx$1(() => [...(_cache[6] || (_cache[6] = [
                _createTextVNode$1("萝卜统计", -1)
              ]))]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode$1(_component_VCardText, null, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VRow, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VCol, {
                  cols: "6",
                  sm: "4"
                }, {
                  default: _withCtx$1(() => [
                    _createElementVNode$1("div", _hoisted_6$1, _toDisplayString$1(_unref$1(formatCarrots)(stats.value.total_carrots)), 1),
                    _cache[7] || (_cache[7] = _createElementVNode$1("div", { class: "text-body-2 text-medium-emphasis" }, "累计萝卜", -1))
                  ]),
                  _: 1
                }),
                _createVNode$1(_component_VCol, {
                  cols: "6",
                  sm: "4"
                }, {
                  default: _withCtx$1(() => [
                    _createElementVNode$1("div", _hoisted_7$1, _toDisplayString$1(stats.value.total_signins || 0), 1),
                    _cache[8] || (_cache[8] = _createElementVNode$1("div", { class: "text-body-2 text-medium-emphasis" }, "签到次数", -1))
                  ]),
                  _: 1
                }),
                _createVNode$1(_component_VCol, {
                  cols: "12",
                  sm: "4"
                }, {
                  default: _withCtx$1(() => [
                    _createElementVNode$1("div", _hoisted_8$1, _toDisplayString$1(continuousDaysDisplay.value) + " 天 ", 1),
                    _cache[9] || (_cache[9] = _createElementVNode$1("div", { class: "text-body-2 text-medium-emphasis" }, "连续签到", -1))
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        })
      ]),
      _: 1
    }),
    (userInfo.value)
      ? (_openBlock$2(), _createBlock$2(_component_VCard, {
          key: 3,
          class: "mb-4",
          border: ""
        }, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VCardItem, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VCardTitle, null, {
                  default: _withCtx$1(() => [...(_cache[10] || (_cache[10] = [
                    _createTextVNode$1("用户信息", -1)
                  ]))]),
                  _: 1
                })
              ]),
              _: 1
            }),
            _createVNode$1(_component_VCardText, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VRow, null, {
                  default: _withCtx$1(() => [
                    (userInfo.value.pseudonym)
                      ? (_openBlock$2(), _createBlock$2(_component_VCol, {
                          key: 0,
                          cols: "6",
                          sm: "4"
                        }, {
                          default: _withCtx$1(() => [
                            _cache[11] || (_cache[11] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "笔名", -1)),
                            _createElementVNode$1("div", _hoisted_9$1, _toDisplayString$1(userInfo.value.pseudonym), 1)
                          ]),
                          _: 1
                        }))
                      : _createCommentVNode$2("", true),
                    (userInfo.value.size_upload != null)
                      ? (_openBlock$2(), _createBlock$2(_component_VCol, {
                          key: 1,
                          cols: "6",
                          sm: "4"
                        }, {
                          default: _withCtx$1(() => [
                            _cache[12] || (_cache[12] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "上传量", -1)),
                            _createElementVNode$1("div", _hoisted_10$1, _toDisplayString$1(_unref$1(formatBytes)(userInfo.value.size_upload)), 1)
                          ]),
                          _: 1
                        }))
                      : _createCommentVNode$2("", true),
                    (userInfo.value.invite_remaining != null)
                      ? (_openBlock$2(), _createBlock$2(_component_VCol, {
                          key: 2,
                          cols: "6",
                          sm: "4"
                        }, {
                          default: _withCtx$1(() => [
                            _cache[13] || (_cache[13] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "可邀请人数", -1)),
                            _createElementVNode$1("div", _hoisted_11$1, _toDisplayString$1(userInfo.value.invite_remaining), 1)
                          ]),
                          _: 1
                        }))
                      : _createCommentVNode$2("", true)
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
          ]),
          _: 1
        }))
      : _createCommentVNode$2("", true),
    _createVNode$1(_component_VCard, { border: "" }, {
      default: _withCtx$1(() => [
        _createVNode$1(_component_VCardItem, null, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VCardTitle, null, {
              default: _withCtx$1(() => [...(_cache[14] || (_cache[14] = [
                _createTextVNode$1("当前配置", -1)
              ]))]),
              _: 1
            })
          ]),
          _: 1
        }),
        _createVNode$1(_component_VCardText, null, {
          default: _withCtx$1(() => [
            _createVNode$1(_component_VRow, null, {
              default: _withCtx$1(() => [
                _createVNode$1(_component_VCol, {
                  cols: "12",
                  sm: "6"
                }, {
                  default: _withCtx$1(() => [
                    _cache[15] || (_cache[15] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "接口地址", -1)),
                    _createElementVNode$1("div", _hoisted_12$1, _toDisplayString$1(config.value.base_url || '未配置'), 1)
                  ]),
                  _: 1
                }),
                _createVNode$1(_component_VCol, {
                  cols: "6",
                  sm: "3"
                }, {
                  default: _withCtx$1(() => [
                    _cache[16] || (_cache[16] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "定时任务", -1)),
                    _createElementVNode$1("div", _hoisted_13$1, _toDisplayString$1(config.value.cron || '未配置'), 1)
                  ]),
                  _: 1
                }),
                _createVNode$1(_component_VCol, {
                  cols: "6",
                  sm: "3"
                }, {
                  default: _withCtx$1(() => [
                    _cache[17] || (_cache[17] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "通知", -1)),
                    _createVNode$1(_component_VChip, {
                      color: config.value.notify ? 'success' : 'grey',
                      size: "x-small",
                      variant: "flat"
                    }, {
                      default: _withCtx$1(() => [
                        _createTextVNode$1(_toDisplayString$1(config.value.notify ? '已开启' : '未开启'), 1)
                      ]),
                      _: 1
                    }, 8, ["color"])
                  ]),
                  _: 1
                }),
                _createVNode$1(_component_VCol, {
                  cols: "12",
                  sm: "6"
                }, {
                  default: _withCtx$1(() => [
                    _cache[18] || (_cache[18] = _createElementVNode$1("div", { class: "text-subtitle-2 text-medium-emphasis" }, "签到附言", -1)),
                    _createElementVNode$1("div", _hoisted_14, _toDisplayString$1(signContentDisplay.value), 1)
                  ]),
                  _: 1
                })
              ]),
              _: 1
            })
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

const {openBlock:_openBlock$1,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode$1,createTextVNode:_createTextVNode,resolveComponent:_resolveComponent,withCtx:_withCtx,createVNode:_createVNode,createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,createBlock:_createBlock$1,unref:_unref,renderList:_renderList,Fragment:_Fragment,normalizeClass:_normalizeClass} = await importShared('vue');


const _hoisted_1 = { class: "pa-4" };
const _hoisted_2 = { class: "d-flex align-center justify-space-between mb-4" };
const _hoisted_3 = {
  key: 0,
  class: "text-h5"
};
const _hoisted_4 = { class: "text-body-2 text-medium-emphasis" };
const _hoisted_5 = { key: 2 };
const _hoisted_6 = { class: "d-sm-none" };
const _hoisted_7 = { class: "d-flex justify-space-between align-center mb-2" };
const _hoisted_8 = { class: "text-caption text-medium-emphasis" };
const _hoisted_9 = { key: 0 };
const _hoisted_10 = {
  key: 0,
  class: "text-body-2 mt-1"
};
const _hoisted_11 = { class: "text-primary font-weight-medium" };
const _hoisted_12 = { key: 0 };
const _hoisted_13 = {
  key: 1,
  class: "text-medium-emphasis"
};

const {computed: computed$1,onMounted: onMounted$1,ref: ref$1} = await importShared('vue');


const _sfc_main$1 = {
  __name: 'HistoryPage',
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
  hideTitle: {
    type: Boolean,
    default: false,
  },
},
  setup(__props, { expose: __expose }) {

const props = __props;

const loading = ref$1(false);
const error = ref$1('');
const history = ref$1([]);
const total = ref$1(0);

const clientApi = computed$1(() => resolveApi(props.api));
const pluginBase = computed$1(() => `plugin/${props.pluginId || 'EmosSignIn'}`);

const columns = [
  { key: 'date', title: '日期', width: '120px' },
  { key: 'carrot_earned', title: '获得萝卜', width: '100px', align: 'end' },
  { key: 'content', title: '签到附言' },
  { key: 'timestamp', title: '签到时间', width: '180px' },
];

const totalCarrots = computed$1(() =>
  history.value.reduce((sum, r) => sum + Number(r.carrot_earned || 0), 0),
);

async function loadHistory() {
  loading.value = true;
  error.value = '';
  try {
    const response = await clientApi.value.get(`${pluginBase.value}/history`, {
      feedback: 'silent',
    });
    if (response && response.success === false) {
      error.value = response.message || '加载历史失败';
      return
    }
    const data = unwrapResponse(response) || {};
    history.value = data.history || [];
    total.value = data.total ?? history.value.length;
  } catch (err) {
    error.value = err?.message || '加载历史失败';
  } finally {
    loading.value = false;
  }
}

__expose({ loadHistory });
onMounted$1(loadHistory);

return (_ctx, _cache) => {
  const _component_VBtn = _resolveComponent("VBtn");
  const _component_VAlert = _resolveComponent("VAlert");
  const _component_VCardText = _resolveComponent("VCardText");
  const _component_VCard = _resolveComponent("VCard");
  const _component_VProgressCircular = _resolveComponent("VProgressCircular");
  const _component_VChip = _resolveComponent("VChip");
  const _component_VDataTable = _resolveComponent("VDataTable");

  return (_openBlock$1(), _createElementBlock("div", _hoisted_1, [
    _createElementVNode("div", _hoisted_2, [
      (!__props.hideTitle)
        ? (_openBlock$1(), _createElementBlock("h2", _hoisted_3, "签到历史"))
        : _createCommentVNode$1("", true),
      _createVNode(_component_VBtn, {
        size: "small",
        variant: "text",
        loading: loading.value,
        "prepend-icon": "mdi-refresh",
        onClick: loadHistory
      }, {
        default: _withCtx(() => [...(_cache[1] || (_cache[1] = [
          _createTextVNode(" 刷新 ", -1)
        ]))]),
        _: 1
      }, 8, ["loading"])
    ]),
    (error.value)
      ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
          key: 0,
          type: "error",
          variant: "tonal",
          class: "mb-3",
          closable: "",
          "onClick:close": _cache[0] || (_cache[0] = $event => (error.value = ''))
        }, {
          default: _withCtx(() => [
            _createTextVNode(_toDisplayString(error.value), 1)
          ]),
          _: 1
        }))
      : _createCommentVNode$1("", true),
    (history.value.length > 0)
      ? (_openBlock$1(), _createBlock$1(_component_VCard, {
          key: 1,
          class: "mb-4",
          border: "",
          color: "surface"
        }, {
          default: _withCtx(() => [
            _createVNode(_component_VCardText, null, {
              default: _withCtx(() => [
                _createElementVNode("span", _hoisted_4, [
                  _createTextVNode(" 共 " + _toDisplayString(total.value) + " 条签到记录，累计获得 ", 1),
                  _createElementVNode("strong", null, _toDisplayString(_unref(formatCarrots)(totalCarrots.value)), 1),
                  _cache[2] || (_cache[2] = _createTextVNode(" 萝卜 ", -1))
                ])
              ]),
              _: 1
            })
          ]),
          _: 1
        }))
      : _createCommentVNode$1("", true),
    _createVNode(_component_VCard, { border: "" }, {
      default: _withCtx(() => [
        (loading.value)
          ? (_openBlock$1(), _createBlock$1(_component_VCardText, {
              key: 0,
              class: "text-center pa-6"
            }, {
              default: _withCtx(() => [
                _createVNode(_component_VProgressCircular, {
                  indeterminate: "",
                  color: "primary"
                }),
                _cache[3] || (_cache[3] = _createElementVNode("div", { class: "text-body-2 text-medium-emphasis mt-2" }, "加载中...", -1))
              ]),
              _: 1
            }))
          : (history.value.length === 0)
            ? (_openBlock$1(), _createBlock$1(_component_VAlert, {
                key: 1,
                type: "info",
                variant: "tonal",
                class: "ma-4"
              }, {
                default: _withCtx(() => [...(_cache[4] || (_cache[4] = [
                  _createTextVNode(" 暂无签到记录，快去签到吧！ ", -1)
                ]))]),
                _: 1
              }))
            : (_openBlock$1(), _createElementBlock("div", _hoisted_5, [
                _createElementVNode("div", _hoisted_6, [
                  (_openBlock$1(true), _createElementBlock(_Fragment, null, _renderList(history.value, (record, index) => {
                    return (_openBlock$1(), _createBlock$1(_component_VCard, {
                      key: record.date || index,
                      variant: "flat",
                      class: _normalizeClass([
              'border-b-sm px-4 py-3',
              { 'border-b': index < history.value.length - 1 },
            ])
                    }, {
                      default: _withCtx(() => [
                        _createElementVNode("div", _hoisted_7, [
                          _createElementVNode("strong", null, _toDisplayString(_unref(formatDate)(record.date)), 1),
                          _createVNode(_component_VChip, {
                            color: "primary",
                            size: "small",
                            variant: "flat"
                          }, {
                            default: _withCtx(() => [
                              _createTextVNode(" +" + _toDisplayString(_unref(formatCarrots)(record.carrot_earned)) + " 🥕 ", 1)
                            ]),
                            _: 2
                          }, 1024)
                        ]),
                        _createElementVNode("div", _hoisted_8, [
                          _createTextVNode(_toDisplayString(_unref(formatDateTime)(record.timestamp)) + " ", 1),
                          (record.continuous_days != null)
                            ? (_openBlock$1(), _createElementBlock("span", _hoisted_9, " · 连续 " + _toDisplayString(record.continuous_days) + " 天 ", 1))
                            : _createCommentVNode$1("", true)
                        ]),
                        (record.content)
                          ? (_openBlock$1(), _createElementBlock("div", _hoisted_10, " \"" + _toDisplayString(record.content) + "\" ", 1))
                          : _createCommentVNode$1("", true)
                      ]),
                      _: 2
                    }, 1032, ["class"]))
                  }), 128))
                ]),
                _createVNode(_component_VDataTable, {
                  class: "d-none d-sm-block",
                  headers: columns,
                  items: history.value,
                  "items-per-page": 20,
                  "items-per-page-options": [10, 20, 50],
                  hover: ""
                }, {
                  "item.date": _withCtx(({ item }) => [
                    _createTextVNode(_toDisplayString(_unref(formatDate)(item.date)), 1)
                  ]),
                  "item.carrot_earned": _withCtx(({ item }) => [
                    _createElementVNode("span", _hoisted_11, " +" + _toDisplayString(_unref(formatCarrots)(item.carrot_earned)), 1)
                  ]),
                  "item.content": _withCtx(({ item }) => [
                    (item.content)
                      ? (_openBlock$1(), _createElementBlock("span", _hoisted_12, "\"" + _toDisplayString(item.content) + "\"", 1))
                      : (_openBlock$1(), _createElementBlock("span", _hoisted_13, "-"))
                  ]),
                  "item.timestamp": _withCtx(({ item }) => [
                    _createTextVNode(_toDisplayString(_unref(formatDateTime)(item.timestamp)), 1)
                  ]),
                  _: 1
                }, 8, ["items"])
              ]))
      ]),
      _: 1
    })
  ]))
}
}

};

const {openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode} = await importShared('vue');


const {computed,onMounted,ref} = await importShared('vue');

const REFRESH_THROTTLE_MS = 5000;


const _sfc_main = {
  __name: 'AppPage',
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
  navKey: {
    type: String,
    default: 'main',
  },
  hideTitle: {
    type: Boolean,
    default: false,
  },
},
  setup(__props, { expose: __expose }) {

const props = __props;

const loading = ref(false);
const signing = ref(false);
const error = ref('');
const success = ref('');
const lastForceRefreshAt = ref(0);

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
});

const clientApi = computed(() => resolveApi(props.api));
const pluginBase = computed(() => `plugin/${props.pluginId || 'EmosSignIn'}`);
const currentPage = computed(() => (props.navKey === 'history' ? 'history' : 'main'));

async function loadStatus() {
  loading.value = true;
  error.value = '';
  try {
    const response = await clientApi.value.get(`${pluginBase.value}/status`, {
      feedback: 'silent',
    });
    if (response && response.success === false) {
      error.value = response.message || '加载状态失败';
      return
    }
    const payload = unwrapResponse(response);
    if (payload && typeof payload === 'object') {
      statusData.value = payload;
    }
  } catch (err) {
    error.value = err?.message || '加载状态失败';
  } finally {
    loading.value = false;
  }
}

async function refreshStatus() {
  if (!statusData.value?.token_configured) {
    await loadStatus();
    return
  }
  const now = Date.now();
  if (now - lastForceRefreshAt.value < REFRESH_THROTTLE_MS) {
    return
  }
  lastForceRefreshAt.value = now;
  loading.value = true;
  error.value = '';
  try {
    const response = await clientApi.value.post(
      `${pluginBase.value}/refresh_status`,
      {},
      { feedback: 'silent' },
    );
    if (response && response.success === false) {
      error.value = response.message || '刷新状态失败';
      return
    }
    const payload = unwrapResponse(response);
    if (payload && typeof payload === 'object') {
      statusData.value = payload;
    }
  } catch (err) {
    error.value = err?.message || '刷新状态失败';
  } finally {
    loading.value = false;
  }
}

async function triggerSignIn() {
  signing.value = true;
  error.value = '';
  success.value = '';
  try {
    const response = await clientApi.value.post(
      `${pluginBase.value}/sign`,
      {},
      { feedback: 'silent' },
    );
    const payload = unwrapResponse(response);
    if (payload && typeof payload === 'object') {
      if (payload.stats || payload.signed_today !== undefined) {
        statusData.value = { ...statusData.value, ...payload };
      } else if (payload.data && typeof payload.data === 'object') {
        statusData.value = { ...statusData.value, ...payload.data };
      }
    }

    const action = payload?.action || payload?.last_sign?.action;
    const msg =
      response?.message || payload?.message || payload?.last_sign?.message || '';

    if (response?.success === false || action === 'failed' || action === 'skipped') {
      error.value = msg || '签到失败';
    } else if (action === 'signed') {
      success.value = msg || '签到成功！';
    } else if (action === 'already_signed' || statusData.value?.signed_today) {
      success.value = msg || '今日已签到';
    } else if (msg) {
      error.value = msg;
    }
  } catch (err) {
    error.value = err?.message || '签到请求失败';
  } finally {
    signing.value = false;
  }
}

__expose({
  loadStatus,
  refreshStatus,
  triggerSignIn,
  loading,
  signing,
});

onMounted(loadStatus);

return (_ctx, _cache) => {
  return (currentPage.value === 'main')
    ? (_openBlock(), _createBlock(_sfc_main$2, {
        key: 0,
        "status-data": statusData.value,
        loading: loading.value,
        signing: signing.value,
        error: error.value,
        success: success.value,
        "hide-title": __props.hideTitle,
        onRefresh: refreshStatus,
        onSignIn: triggerSignIn
      }, null, 8, ["status-data", "loading", "signing", "error", "success", "hide-title"]))
    : (_openBlock(), _createBlock(_sfc_main$1, {
        key: 1,
        api: clientApi.value,
        "plugin-id": __props.pluginId,
        "source-plugin-id": __props.sourcePluginId,
        "hide-title": __props.hideTitle
      }, null, 8, ["api", "plugin-id", "source-plugin-id", "hide-title"]))
}
}

};

export { _sfc_main as default };
