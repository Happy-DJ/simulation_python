import type { LogicFlowGraphData, LogicFlowNode, LogicFlowEdge, ComponentItem, ComponentPropertyDef } from '@/types'

export const createDefaultHooks = () => ({
  init: '',
  start: '',
  update: '',
  lateUpdate: '',
  pause: '',
  resume: '',
  stop: '',
  destroy: ''
})

export const normalizeHooks = (hooks: Record<string, unknown> | undefined) => {
  const normalized: Record<string, string> = {
    ...createDefaultHooks(),
    ...(hooks || {}) as Record<string, string>
  }
  Object.keys(normalized).forEach((key) => {
    const value = normalized[key]
    if (Array.isArray(value)) {
      normalized[key] = (value as string[])[0] || ''
    }
  })
  const hooksRecord = hooks as Record<string, unknown> | undefined
  if (!normalized.start && hooksRecord?.beforeExec) {
    normalized.start = Array.isArray(hooksRecord.beforeExec) 
      ? (hooksRecord.beforeExec as string[])[0] || '' 
      : hooksRecord.beforeExec as string
  }
  return normalized
}

export const normalizeComponentRefs = (props: Record<string, unknown>, componentId: string, components: ComponentItem[]) => {
  props.hooks = normalizeHooks(props.hooks as Record<string, unknown> | undefined)
  if (props.inputKey && !props.globalInputs) {
    props.globalInputs = [props.inputKey]
    delete props.inputKey
  }
  if (props.outputKey && !props.globalOutput) {
    props.globalOutput = props.outputKey
    delete props.outputKey
  }
  if (componentId === 'aircraft_generator') {
    if (!props.dataSource) {
      props.dataSource = {
        ref: '',
        method: 'getData',
        params: [],
        paramsText: '[]'
      }
    }
    if (props.dataProcess === undefined) {
      props.dataProcess = ''
    }
  }
  if (componentId === 'condition_judgment') {
    if (!props.conditions || !(props.conditions as unknown[]).length) {
      props.conditions = [
        {
          field: '',
          operator: '==',
          value: '',
          label: '条件 1',
          output: 'onCondition_1'
        }
      ]
    }
    if (!props.matchMode) props.matchMode = 'first'
  }
  const comp = components.find((c) => c.id === componentId)
  if (!comp) return
  comp.definition?.properties?.forEach((prop: ComponentPropertyDef) => {
    if (prop.type === 'json') {
      const existingValue = props[prop.name]
      if (existingValue && typeof existingValue === 'object') {
        props[prop.name] = JSON.stringify(existingValue, null, 2)
      }
    }
    if (prop.type !== 'component_ref') return
    const existing = props[prop.name]
    const defaultValue = prop.default as { method?: string; params?: unknown[] } | undefined
    if (typeof existing === 'string' && existing.trim()) {
      props[prop.name] = {
        ref: existing,
        method: defaultValue?.method || '',
        params: defaultValue?.params || [],
        paramsText: JSON.stringify(defaultValue?.params || [])
      }
      return
    }
    if (existing && typeof existing === 'object' && 'ref' in (existing as object)) {
      const existingRef = existing as { ref: string; method?: string; params?: unknown[]; paramsText?: string }
      if (!('paramsText' in existingRef)) {
        existingRef.paramsText = JSON.stringify(existingRef.params || [])
      }
      if (!('method' in existingRef) || existingRef.method === undefined) {
        existingRef.method = defaultValue?.method || ''
      }
      if (!('params' in existingRef)) {
        existingRef.params = defaultValue?.params || []
      }
    } else {
      props[prop.name] = {
        ref: '',
        method: defaultValue?.method || '',
        params: defaultValue?.params || [],
        paramsText: JSON.stringify(defaultValue?.params || [])
      }
    }
  })
}

export const sanitizeGraphData = (data: LogicFlowGraphData | null): LogicFlowGraphData => {
  if (!data) return { nodes: [], edges: [] }
  const invalidNodes: Array<{ id: string; type: string; x: unknown; y: unknown }> = []
  const nodes = (data.nodes || []).filter((node: LogicFlowNode) => {
    const x = Number(node?.x)
    const y = Number(node?.y)
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      invalidNodes.push({ id: node?.id, type: node?.type, x: node?.x, y: node?.y })
      return false
    }
    node.x = x
    node.y = y
    return true
  })
  if (invalidNodes.length) {
    console.warn('[LogicFlow] Dropped nodes with invalid positions', invalidNodes)
  }
  const nodeIds = new Set(nodes.map((node: LogicFlowNode) => node.id))
  const edges = (data.edges || []).filter((edge: LogicFlowEdge) => nodeIds.has(edge.sourceNodeId) && nodeIds.has(edge.targetNodeId))
  return { nodes, edges }
}
