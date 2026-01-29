import { ref } from 'vue'

export const buildConditionAnchorOffsets = (props: Record<string, any> | undefined, width: number, height: number) => {
  const anchors: { id: string; x: number; y: number; edgeAddable?: boolean }[] = []
  anchors.push({ id: 'onInput', x: -width / 2, y: 0, edgeAddable: false })
  const conditions = props?.conditions || []
  if (!conditions.length) return anchors
  const startPercent = 25
  const endPercent = 75
  const range = endPercent - startPercent
  const step = conditions.length > 1 ? range / (conditions.length - 1) : 0
  conditions.forEach((cond: any, idx: number) => {
    const rawName = cond?.output || `onCondition_${idx + 1}`
    const name = rawName.startsWith('on') ? rawName : `on${rawName}`
    const percent = startPercent + step * idx
    const y = -height / 2 + height * (percent / 100)
    anchors.push({ id: name, x: width / 2, y, edgeAddable: true })
  })
  return anchors
}

export const buildConditionAnchorsFromOffsets = (offsets: { id: string; x: number; y: number }[], centerX: number, centerY: number) => {
  return offsets.map((anchor) => ({
    ...anchor,
    x: centerX + anchor.x,
    y: centerY + anchor.y
  }))
}

export const getConditionOutputPorts = (nodeProps: Record<string, any> | undefined) => {
  const conditions = nodeProps?.conditions || []
  if (!conditions.length) return []
  const outputs = conditions.map((cond: any, idx: number) => {
    const rawName = cond?.output || `onCondition_${idx + 1}`
    const name = rawName.startsWith('on') ? rawName : `on${rawName}`
    const label = cond?.label || `条件 ${idx + 1}`
    return { name, label }
  })
  return outputs
}

export const useScenarioConditions = () => {
  // 跟踪条件节点的输出端口，用于检测变更并同步连线
  const lastConditionOutputs = ref<Map<string, Array<{ name: string; label: string }>>>(new Map())

  return {
    lastConditionOutputs,
    buildConditionAnchorOffsets,
    buildConditionAnchorsFromOffsets,
    getConditionOutputPorts
  }
}
