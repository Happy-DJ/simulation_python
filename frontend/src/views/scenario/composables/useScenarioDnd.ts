import { ref, shallowRef } from 'vue'
import { Collection } from '@element-plus/icons-vue'
import { createDefaultHooks, normalizeComponentRefs } from './utils'

export const useScenarioDnd = (
  lfInstance: { value: any },
  lfContainer: { value: HTMLElement | null },
  components: { value: any[] }
) => {
  const dragGhost = ref<HTMLDivElement | null>(null)
  const ghostIcon = shallowRef(Collection)
  const ghostText = ref('Component')

  const getIconForType = (type: string, iconMap: Record<string, any>) => {
    const compIcon = components.value.find((comp) => comp.id === type)?.icon
    if (compIcon && compIcon in iconMap) {
      return iconMap[compIcon as keyof typeof iconMap]
    }
    return iconMap[type] || Collection
  }

  const onDragStart = (e: DragEvent, comp: any, iconMap: Record<string, any>) => {
    const data = JSON.stringify({ type: comp.id, name: comp.name })
    e.dataTransfer?.setData('text/plain', data)

    ghostText.value = comp.name
    ghostIcon.value = getIconForType(comp.id, iconMap)
    if (dragGhost.value) {
      e.dataTransfer?.setDragImage(dragGhost.value, 20, 20)
    }
  }

  const generateUniqueCode = (type: string): string => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    let randomPart = ''
    for (let i = 0; i < 4; i++) {
      randomPart += chars.charAt(Math.floor(Math.random() * chars.length))
    }
    return `${type}_${randomPart}`
  }

  const isCodeUnique = (code: string): boolean => {
    if (!lfInstance.value) return true
    const data = lfInstance.value.getGraphData()
    return !(data.nodes || []).some((n: any) => n.properties?.code === code)
  }

  const getComponentName = (type: string): string => {
    const comp = components.value.find((c) => c.id === type)
    return comp?.name || type
  }

  const onDropNode = (payload: any) => {
    const id = `${payload.type}_${Date.now()}`
    let code = generateUniqueCode(payload.type)
    while (!isCodeUnique(code)) {
      code = generateUniqueCode(payload.type)
    }
    const properties: Record<string, any> = {
      name: getComponentName(payload.type),
      code,
      type: payload.type,
      hooks: createDefaultHooks()
    }

    const compDef = components.value.find((c) => c.id === payload.type)
    if (compDef) {
      if (compDef.iconColor) properties.iconColor = compDef.iconColor
      if (compDef.backgroundColor) properties.backgroundColor = compDef.backgroundColor
      if (compDef.titleColor) properties.titleColor = compDef.titleColor
      if (compDef.titlePosition) properties.titlePosition = compDef.titlePosition
    }

    if (payload.type === 'condition_judgment') {
      properties.conditions = [
        {
          field: '',
          operator: '==',
          value: '',
          label: '条件 1',
          output: 'onCondition_1'
        }
      ]
      properties.matchMode = 'first'
    }
    if (payload.type === 'aircraft_generator') {
      properties.dataSource = {
        ref: '',
        method: 'getData',
        params: [],
        paramsText: '[]'
      }
      properties.dataProcess = ''
    }
    
    normalizeComponentRefs(properties, payload.type, components.value)

    lfInstance.value?.addNode({
      id,
      type: payload.type,
      x: Number.isFinite(payload.x) ? payload.x : 200,
      y: Number.isFinite(payload.y) ? payload.y : 200,
      properties
    })
  }

  const onDropNodeFromSidebar = (e: DragEvent) => {
    e.preventDefault()
    const data = e.dataTransfer?.getData('text/plain')
    if (!data) return
    const rect = lfContainer.value?.getBoundingClientRect()
    const payload = JSON.parse(data)

    onDropNode({
      ...payload,
      x: rect ? e.clientX - rect.left : 200,
      y: rect ? e.clientY - rect.top : 200
    })
  }

  const onDragEnd = () => {
    // Cleanup if needed
  }

  return {
    dragGhost,
    ghostIcon,
    ghostText,
    onDragStart,
    onDropNodeFromSidebar,
    onDragEnd
  }
}
