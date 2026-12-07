/**
 * 优先使用宿主注入的实例作用域 api，仅在缺失时回退到全局 MoviePilotAPI。
 */
function resolveApi(apiProp) {
  if (apiProp && typeof apiProp.get === 'function') {
    return apiProp
  }
  return globalThis?.window?.MoviePilotAPI || apiProp || {}
}

/**
 * 解包 MoviePilot 标准三段式响应（{ success, message, data }）。
 * 非标准 envelope 结构原样返回。
 */
function unwrapResponse(response) {
  if (
    response &&
    typeof response === 'object' &&
    typeof response.success === 'boolean' &&
    Object.prototype.hasOwnProperty.call(response, 'data')
  ) {
    return response.data
  }
  return response
}

/**
 * 格式化日期字符串，直接提取 YYYY-MM-DD 避免 UTC 解析造成的跨天偏移。
 */
function formatDate(dateStr) {
  if (!dateStr) return ''
  const text = String(dateStr).trim();
  const match = text.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:$|T|\s)/);
  if (match) {
    const year = Number(match[1]);
    const month = Number(match[2]);
    const day = Number(match[3]);
    const currentYear = new Date().getFullYear();
    return year !== currentYear
      ? `${year}年${month}月${day}日`
      : `${month}月${day}日`
  }
  try {
    const d = new Date(text);
    if (isNaN(d.getTime())) return text
    return `${d.getMonth() + 1}月${d.getDate()}日`
  } catch {
    return text
  }
}

/**
 * 格式化萝卜数字，添加千分位分隔符。
 */
function formatCarrots(value) {
  const num = Number(value || 0);
  return Number.isFinite(num) ? num.toLocaleString() : '0'
}

/**
 * 将字节数格式化为可读的存储大小字符串。
 */
function formatBytes(bytes) {
  if (!bytes || Number(bytes) === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  let val = Number(bytes);
  while (val >= 1024 && i < units.length - 1) {
    val /= 1024;
    i++;
  }
  return `${val.toFixed(2)} ${units[i]}`
}

/**
 * 格式化时间戳为可读的日期时间字符串（兼容 Safari / WebKit）。
 */
function formatDateTime(ts) {
  if (!ts) return ''
  const text = String(ts).trim();
  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(text)) {
    return text
  }
  try {
    const normalized = text.replace(' ', 'T');
    const d = new Date(normalized);
    if (isNaN(d.getTime())) return text
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  } catch {
    return text
  }
}

function parseCronFieldValues(expr, minVal, maxVal) {
  const values = new Set();
  for (const rawPart of expr.split(',')) {
    const part = rawPart.trim();
    if (!part) return null
    if (part.includes('-')) {
      const bounds = part.split('-');
      if (bounds.length !== 2) return null
      if (!/^\d+$/.test(bounds[0]) || !/^\d+$/.test(bounds[1])) return null
      const start = Number(bounds[0]);
      const end = Number(bounds[1]);
      if (start > end || start < minVal || end > maxVal) return null
      for (let v = start; v <= end; v++) values.add(v);
    } else {
      if (!/^\d+$/.test(part)) return null
      const val = Number(part);
      if (val < minVal || val > maxVal) return null
      values.add(val);
    }
  }
  return values
}

/**
 * 客户端 Cron 预校验：拦截非法格式、高频轮询以及 00:00 凌晨零点签到。
 * 返回空字符串表示校验通过，否则返回错误提示。
 */
function validateCronClient(cron) {
  const text = String(cron).trim();
  if (!text) return 'Cron 表达式不能为空'

  const parts = text.split(/\s+/);
  if (parts.length !== 5) {
    return '请使用 5 位标准 Cron 格式，如 0 8 * * *'
  }

  const [minuteExpr, hourExpr] = parts;
  if (
    minuteExpr.includes('*') ||
    minuteExpr.includes('/') ||
    hourExpr.includes('*') ||
    hourExpr.includes('/')
  ) {
    return '禁止在分钟或小时字段使用 * 或 /（高频轮询可能导致封号），请指定具体时刻，如 0 8 * * *'
  }

  const minutes = parseCronFieldValues(minuteExpr, 0, 59);
  const hours = parseCronFieldValues(hourExpr, 0, 23);
  if (!minutes || !hours) {
    return `Cron 时间字段无效: ${text}`
  }

  if (minutes.has(0) && hours.has(0)) {
    return '禁止将签到时间设置为 0:00（凌晨），请避开 0 点（例如 15 8 * * *）'
  }

  return ''
}

export { formatBytes, formatCarrots, formatDate, formatDateTime, resolveApi, unwrapResponse, validateCronClient };
