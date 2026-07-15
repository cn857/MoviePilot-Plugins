/**
 * 从 MoviePilot API 包装器中提取实际响应数据。
 * 兼容 {success, data} 包装形态和原始响应两种格式。
 */
export function unwrapResponse(response) {
  if (
    response &&
    Object.prototype.hasOwnProperty.call(response, 'data') &&
    response.success !== undefined
  ) {
    return response.data
  }
  return response?.data ?? response
}

/**
 * 将 ISO 日期字符串格式化为中文显示。
 * 例如 "2026-06-14" → "6月14日"
 */
export function formatDate(dateStr) {
  if (!dateStr) return ''
  try {
    const d = new Date(dateStr)
    if (isNaN(d.getTime())) return dateStr
    return `${d.getMonth() + 1}月${d.getDate()}日`
  } catch {
    return dateStr
  }
}

/**
 * 格式化萝卜数字，添加千分位分隔符。
 */
export function formatCarrots(value) {
  const num = Number(value || 0)
  return Number.isFinite(num) ? num.toLocaleString() : '0'
}

/**
 * 将字节数格式化为可读的存储大小字符串。
 */
export function formatBytes(bytes) {
  if (!bytes || Number(bytes) === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let i = 0
  let val = Number(bytes)
  while (val >= 1024 && i < units.length - 1) {
    val /= 1024
    i++
  }
  return `${val.toFixed(2)} ${units[i]}`
}

/**
 * 格式化时间戳为可读的日期时间字符串。
 */
export function formatDateTime(ts) {
  if (!ts) return ''
  try {
    const d = new Date(ts)
    if (isNaN(d.getTime())) return ts
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  } catch {
    return ts
  }
}
