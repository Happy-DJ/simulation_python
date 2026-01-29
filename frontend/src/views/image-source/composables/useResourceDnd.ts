import { ref, computed, nextTick, watch } from 'vue'
import { Flag, Plane, DoorOpen, RectangleHorizontal } from 'lucide-vue-next'
import { h, render } from 'vue'
import type { ResourceItem } from '@/types'
import type { Stage } from 'konva/lib/Stage'

export function useResourceDnd(stageRef: any) {
  const resources = ref<ResourceItem[]>([])
  const selectedRes = ref<ResourceItem | null>(null)
  
  const dragType = ref<string | null>(null)
  const dragPosition = ref<{ x: number; y: number } | null>(null)
  
  const transformerRef = ref<any>(null)
  const resRefs: Record<string, any> = {}

  const runwayResources = [
    { id: 'runway', name: '跑道', icon: RectangleHorizontal },
    { id: 'runway_head', name: '跑道头', icon: Flag }
  ]
  const terminalResources = [
    { id: 'stand', name: '机位', icon: Plane },
    { id: 'gate', name: '登机口', icon: DoorOpen }
  ]

  const iconUrlCache = new Map<string, HTMLImageElement>()
  const getIconImage = (type: string, color: string = '#ffffff') => {
    const key = `${type}_${color}`
    if (iconUrlCache.has(key)) return iconUrlCache.get(key)

    let iconComp = null
    if (type === 'runway_head') iconComp = Flag
    else if (type === 'stand') iconComp = Plane
    else if (type === 'gate') iconComp = DoorOpen

    if (!iconComp) return undefined

    const div = document.createElement('div')
    const vnode = h(iconComp, { size: 24, color: color, strokeWidth: 2 })
    render(vnode, div)
    const svgHtml = div.innerHTML
    const url = 'data:image/svg+xml;base64,' + btoa(svgHtml)

    const img = new Image()
    img.src = url
    iconUrlCache.set(key, img)
    return img
  }

  const onDragStart = (e: DragEvent, r: { id: string; name: string }) => {
    dragType.value = r.id
    e.dataTransfer?.setData('text/plain', r.id)
    const img = new Image()
    img.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
    e.dataTransfer?.setDragImage(img, 0, 0)
  }

  const onPanelDragEnd = () => {
    dragType.value = null
    dragPosition.value = null
  }

  const onDragOver = (e: DragEvent) => {
    if (!dragType.value) return
    const stage = stageRef.value?.getStage() as Stage
    if (!stage) return

    stage.setPointersPositions(e)
    const rect = stage.container().getBoundingClientRect()
    if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) {
      dragPosition.value = null
      return
    }

    const transform = stage.getAbsoluteTransform().copy().invert()
    const pos = stage.getPointerPosition()

    if (pos) {
      const localPos = transform.point(pos)
      dragPosition.value = { x: localPos.x, y: localPos.y }
    }
  }

  const onDrop = (e: DragEvent) => {
    if (!dragType.value) {
      dragPosition.value = null
      return
    }

    const stage = stageRef.value?.getStage() as Stage
    if (!stage) {
      dragPosition.value = null
      return
    }

    stage.setPointersPositions(e)
    const rect = stage.container().getBoundingClientRect()
    if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) {
      dragPosition.value = null
      return
    }

    const transform = stage.getAbsoluteTransform().copy().invert()
    const pos = stage.getPointerPosition()

    if (pos) {
      const localPos = transform.point(pos)
      const id = `${dragType.value}_${Date.now()}`
      const item: ResourceItem = {
        id,
        type: dragType.value,
        name: dragType.value,
        position: { x: localPos.x, y: localPos.y },
        properties: { iconColor: '#52C41A', iconScale: 1 }
      }
      resources.value.push(item)
    }

    dragPosition.value = null
    dragType.value = null
  }

  const onDragLeave = () => {
    dragPosition.value = null
  }

  const previewResource = computed(() => {
    if (!dragType.value || !dragPosition.value) return null
    return {
      id: 'preview',
      type: dragType.value,
      name: dragType.value,
      position: dragPosition.value,
      properties: { iconColor: '#52C41A', iconScale: 1 }
    } as ResourceItem
  })

  const setResRef = (el: any, res: ResourceItem) => {
    if (el) {
      resRefs[res.id] = el.getNode()
    }
  }

  const updateTransformer = () => {
    nextTick(() => {
      const tr = transformerRef.value?.getNode()
      if (!tr) return

      if (selectedRes.value && selectedRes.value.type === 'runway') {
        const node = resRefs[selectedRes.value.id]
        if (node) {
          tr.nodes([node])
          tr.getLayer()?.batchDraw()
          return
        }
      }
      tr.nodes([])
      tr.getLayer()?.batchDraw()
    })
  }

  const selectRes = (res: ResourceItem) => {
    selectedRes.value = res
  }

  const deleteRes = () => {
    if (!selectedRes.value) return
    resources.value = resources.value.filter((r) => r.id !== selectedRes.value?.id)
    selectedRes.value = null
  }

  const onTransformEnd = (e: any, res: ResourceItem) => {
    const node = e.target
    const scaleX = node.scaleX()
    const scaleY = node.scaleY()

    node.scaleX(1)
    node.scaleY(1)

    res.properties.width = Math.round(node.width() * scaleX)
    res.properties.height = Math.round(node.height() * scaleY)
    res.position.x = node.x()
    res.position.y = node.y()
  }

  const onDragEnd = (evt: any, res: ResourceItem) => {
    const { x, y } = evt.target.position()
    res.position.x = x
    res.position.y = y
  }

  watch(() => selectedRes.value, updateTransformer)

  return {
    resources,
    selectedRes,
    dragType,
    dragPosition,
    transformerRef,
    resRefs,
    runwayResources,
    terminalResources,
    previewResource,
    getIconImage,
    onDragStart,
    onPanelDragEnd,
    onDragOver,
    onDrop,
    onDragLeave,
    setResRef,
    selectRes,
    deleteRes,
    onTransformEnd,
    onDragEnd
  }
}
