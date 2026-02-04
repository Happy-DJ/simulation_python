export const CATEGORY_LABEL_MAP: Record<string, string> = {
  data: '数据组件',
  entity: '实体组件',
  algorithm: '算法组件',
  flow: '流程组件',
  bindpoint: '绑定点',
  bindarea: '绑定区域',
  bindpath: '绑定路径'
}

export const SCOPE_LABEL_MAP: Record<string, string> = {
  init: '初始化阶段',
  sim: '推演阶段',
  common: '通用'
}

export const getScopeLabel = (scope?: string | null) => {
  if (!scope) return '-'
  return SCOPE_LABEL_MAP[scope] || scope
}
