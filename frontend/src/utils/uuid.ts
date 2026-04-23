/**
 * 生成 UUID v4
 * 兼容非 HTTPS 环境（crypto.randomUUID 不可用时使用 polyfill）
 */
export function generateUUID(): string {
  // 优先使用原生 API（HTTPS 环境下可用）
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }

  // Polyfill: 符合 RFC 4122 v4 标准的 UUID
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}
