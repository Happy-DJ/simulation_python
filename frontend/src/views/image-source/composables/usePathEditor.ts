import { ref, computed } from 'vue'
import type { PathItem, PathPoint } from '@/types'
import type { Stage } from 'konva/lib/Stage'

export function usePathEditor(
  stageCfg: { scaleX: number; scaleY: number; x: number; y: number }
) {
  const paths = ref<PathItem[]>([])
  const selectedPathId = ref<string | null>(null)
  const selectedPointIndex = ref<number | null>(null)
  const drawMode = ref<'select' | 'path'>('select')
  const hoveringPointIndex = ref<number | null>(null)
  
  const lastPointer = ref<{ x: number; y: number } | null>(null)

  const selectedPath = computed(() => paths.value.find((p) => p.id === selectedPathId.value) || null)
  
  const selectedPoint = computed(() => {
    if (!selectedPath.value || selectedPointIndex.value === null) return null
    return selectedPath.value.points[selectedPointIndex.value] || null
  })

  const getStagePointerWorld = (stage: Stage) => {
    const pos = stage.getPointerPosition()
    if (!pos) return null
    const stagePos = stage.position()
    return {
      x: (pos.x - stagePos.x) / stageCfg.scaleX,
      y: (pos.y - stagePos.y) / stageCfg.scaleY
    }
  }

  const createPath = () => {
    const id = `path_${Date.now()}`
    const path: PathItem = {
      id,
      name: `路径${paths.value.length + 1}`,
      points: [],
      width: 2,
      properties: { visible: true }
    }
    paths.value.push(path)
    selectedPathId.value = id
    selectedPointIndex.value = null
    drawMode.value = 'path'
  }

  const startPathDrawing = () => {
    createPath()
  }

  const selectPath = (path: PathItem) => {
    selectedPathId.value = path.id
    selectedPointIndex.value = null
  }

  const finishPath = () => {
    drawMode.value = 'select'
    selectedPointIndex.value = null
    if (selectedPath.value) {
      selectedPath.value.points.forEach((point) => {
        if (point.controlPoint2) {
          if (!point.controlPoint1) {
            point.controlPoint1 = { x: point.x, y: point.y }
          }
        }
      })
    }
  }

  const pointToSegmentDistance = (
    p: { x: number; y: number },
    a: { x: number; y: number },
    b: { x: number; y: number }
  ): number => {
    const dx = b.x - a.x
    const dy = b.y - a.y
    const lengthSq = dx * dx + dy * dy
    
    if (lengthSq === 0) {
      return Math.sqrt((p.x - a.x) ** 2 + (p.y - a.y) ** 2)
    }
    
    let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / lengthSq
    t = Math.max(0, Math.min(1, t))
    
    const projX = a.x + t * dx
    const projY = a.y + t * dy
    
    return Math.sqrt((p.x - projX) ** 2 + (p.y - projY) ** 2)
  }

  const findClosestSegmentIndex = (path: PathItem, pos: { x: number; y: number }): number => {
    if (path.points.length < 2) return path.points.length
    
    let minDist = Infinity
    let bestIndex = 1
    
    for (let i = 0; i < path.points.length - 1; i++) {
      const p1 = path.points[i]
      const p2 = path.points[i + 1]
      const dist = pointToSegmentDistance(pos, p1, p2)
      if (dist < minDist) {
        minDist = dist
        bestIndex = i + 1
      }
    }
    
    return bestIndex
  }

  const onPathLineClick = (evt: any, path: PathItem) => {
    const nativeEvt = evt.evt
    if (nativeEvt && nativeEvt.altKey) {
      const stage = evt.target.getStage()
      const worldPos = getStagePointerWorld(stage)
      if (!worldPos) return
      
      selectedPathId.value = path.id
      
      const insertIndex = findClosestSegmentIndex(path, worldPos)
      const newPoint: PathPoint = { x: worldPos.x, y: worldPos.y }
      path.points.splice(insertIndex, 0, newPoint)
      selectedPointIndex.value = insertIndex
    } else {
      selectPath(path)
    }
  }

  const insertPointAtCursor = () => {
    if (!selectedPath.value || lastPointer.value === null) return
    const point = lastPointer.value
    const targetIndex = selectedPointIndex.value !== null ? selectedPointIndex.value + 1 : selectedPath.value.points.length
    selectedPath.value.points.splice(targetIndex, 0, { x: point.x, y: point.y })
    selectedPointIndex.value = targetIndex
  }

  const deleteSelectedPath = () => {
    if (!selectedPath.value) return
    paths.value = paths.value.filter((p) => p.id !== selectedPath.value?.id)
    selectedPathId.value = null
    selectedPointIndex.value = null
  }

  const selectPoint = (index: number) => {
    selectedPointIndex.value = index
  }

  const onPointDragEnd = (evt: any, path: PathItem, index: number) => {
    const { x, y } = evt.target.position()
    const point = path.points[index]
    const dx = x - point.x
    const dy = y - point.y
    point.x = x
    point.y = y
    if (point.controlPoint1) {
      point.controlPoint1.x += dx
      point.controlPoint1.y += dy
    }
    if (point.controlPoint2) {
      point.controlPoint2.x += dx
      point.controlPoint2.y += dy
    }
  }

  const onHandleDrag = (evt: any, point: PathPoint, type: 'controlPoint1' | 'controlPoint2') => {
    const { x, y } = evt.target.position()
    if (point[type]) {
      point[type]!.x = x
      point[type]!.y = y
    }
  }

  const togglePointType = (path: PathItem, index: number, forceSmooth?: boolean) => {
    const point = path.points[index]
    const isSmooth = !!(point.controlPoint1 || point.controlPoint2)
    const shouldBeSmooth = forceSmooth !== undefined ? forceSmooth : !isSmooth
    if (shouldBeSmooth) {
      point.controlPoint1 = { x: point.x - 20, y: point.y }
      point.controlPoint2 = { x: point.x + 20, y: point.y }
    } else {
      delete point.controlPoint1
      delete point.controlPoint2
    }
  }

  const removeSelectedPoint = () => {
    if (!selectedPath.value || selectedPointIndex.value === null) return
    selectedPath.value.points.splice(selectedPointIndex.value, 1)
    selectedPointIndex.value = null
  }

  const previewLineConfig = computed(() => {
    if (drawMode.value !== 'path' || !selectedPath.value || selectedPath.value.points.length === 0 || !lastPointer.value) {
      return null
    }

    const lastPoint = selectedPath.value.points[selectedPath.value.points.length - 1]
    const mousePos = lastPointer.value

    return {
      points: [lastPoint.x, lastPoint.y, mousePos.x, mousePos.y],
      stroke: 'rgba(24, 144, 255, 0.4)',
      strokeWidth: selectedPath.value.width || 2,
      dash: [6, 4],
      lineCap: 'round',
      lineJoin: 'round',
      perfectDrawEnabled: false,
      listening: false
    }
  })

  const setDrawMode = (mode: 'select' | 'path') => {
    drawMode.value = mode
    selectedPointIndex.value = null
  }

  const continuePathDrawing = () => {
    if (!selectedPath.value) return
    drawMode.value = 'path'
    if (selectedPath.value.points.length > 0) {
      selectedPointIndex.value = selectedPath.value.points.length - 1
    }
  }

  return {
    paths,
    selectedPath,
    selectedPathId,
    selectedPoint,
    selectedPointIndex,
    drawMode,
    hoveringPointIndex,
    lastPointer,
    previewLineConfig,
    startPathDrawing,
    finishPath,
    onPathLineClick,
    selectPoint,
    deleteSelectedPath,
    onPointDragEnd,
    onHandleDrag,
    togglePointType,
    removeSelectedPoint,
    setDrawMode,
    createPath,
    insertPointAtCursor,
    continuePathDrawing
  }
}
