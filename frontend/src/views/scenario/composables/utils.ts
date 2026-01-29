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

export const normalizeHooks = (hooks: Record<string, any> | undefined) => {
  const normalized = {
    ...createDefaultHooks(),
    ...(hooks || {})
  }
  Object.keys(normalized).forEach((k) => {
    const key = k as keyof typeof normalized
    if (Array.isArray(normalized[key])) {
      (normalized[key] as any) = (normalized[key] as any)[0] || ''
    }
  })
  if (!normalized.start && hooks?.beforeExec) {
    normalized.start = Array.isArray(hooks.beforeExec) ? hooks.beforeExec[0] || '' : hooks.beforeExec
  }
  return normalized
}

export const normalizeComponentRefs = (props: Record<string, any>, componentId: string, components: any[]) => {
  props.hooks = normalizeHooks(props.hooks)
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
    if (!props.conditions || !props.conditions.length) {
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
  comp.properties?.forEach((prop: any) => {
    if (prop.type === 'json') {
      const existingValue = props[prop.name]
      if (existingValue && typeof existingValue === 'object') {
        props[prop.name] = JSON.stringify(existingValue, null, 2)
      }
    }
    if (prop.type !== 'component_ref') return
    const existing = props[prop.name]
    if (typeof existing === 'string' && existing.trim()) {
      props[prop.name] = {
        ref: existing,
        method: prop.default?.method || '',
        params: prop.default?.params || [],
        paramsText: JSON.stringify(prop.default?.params || [])
      }
      return
    }
    if (existing && typeof existing === 'object' && 'ref' in existing) {
      if (!('paramsText' in existing)) {
        existing.paramsText = JSON.stringify(existing.params || [])
      }
      if (!('method' in existing) || existing.method === undefined) {
        existing.method = prop.default?.method || ''
      }
      if (!('params' in existing)) {
        existing.params = prop.default?.params || []
      }
    } else {
      props[prop.name] = {
        ref: '',
        method: prop.default?.method || '',
        params: prop.default?.params || [],
        paramsText: JSON.stringify(prop.default?.params || [])
      }
    }
  })
}

export const sanitizeGraphData = (data: { nodes?: any[]; edges?: any[] } | null) => {
  if (!data) return { nodes: [], edges: [] }
  const invalidNodes: Array<{ id: any; type: any; x: any; y: any }> = []
  const nodes = (data.nodes || []).filter((node: any) => {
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
  const nodeIds = new Set(nodes.map((node: any) => node.id))
  const edges = (data.edges || []).filter((edge: any) => nodeIds.has(edge.sourceNodeId) && nodeIds.has(edge.targetNodeId))
  return { nodes, edges }
}
