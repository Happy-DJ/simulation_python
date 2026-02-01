import { ref, computed, type Ref } from 'vue'
import type { PathItem, PathPoint } from '@/types'

/**
 * Composable for path/point editing in ImageSourceView.
 * Handles Bezier curve paths, point selection, and path drawing mode.
 */
export function useImageSourcePaths(
  drawMode: Ref<'select' | 'path'>,
  lastPointer: Ref<{ x: number; y: number } | null>
) {
  // Path state
  const paths = ref<PathItem[]>([])
  const selectedPathId = ref<string | null>(null)
  const selectedPointIndex = ref<number | null>(null)
  const hoveringPointIndex = ref<number | null>(null)

  // Computed: currently selected path
  const selectedPath = computed(() =>
    paths.value.find((p) => p.id === selectedPathId.value) || null
  )

  // Computed: currently selected point
  const selectedPoint = computed(() => {
    if (!selectedPath.value || selectedPointIndex.value === null) return null
    return selectedPath.value.points[selectedPointIndex.value] || null
  })

  // ============ Bezier Curve Flattening ============

  /**
   * Flatten path points into Konva line points array.
   * Format: [x0, y0, cp1x, cp1y, cp2x, cp2y, x1, y1, ...]
   */
  const flattenPathPoints = (points: PathPoint[]): number[] => {
    const flat: number[] = []
    if (points.length === 0) return flat
    flat.push(points[0].x, points[0].y)
    for (let i = 1; i < points.length; i += 1) {
      const prev = points[i - 1]
      const curr = points[i]
      const cp1 = prev.controlPoint2 || { x: prev.x, y: prev.y }
      const cp2 = curr.controlPoint1 || { x: curr.x, y: curr.y }
      flat.push(cp1.x, cp1.y, cp2.x, cp2.y, curr.x, curr.y)
    }
    return flat
  }

  // ============ Konva Config Builders ============

  /**
   * Build Konva Line config for a path.
   */
  const pathLineCfg = (path: PathItem) => {
    const isSelected = selectedPathId.value === path.id
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'
    
    return {
      points: flattenPathPoints(path.points),
      stroke: isSelected ? primaryColor : `${primaryColor}80`,
      strokeWidth: path.width || 2,
      dash: isSelected ? [] : [8, 6],
      bezier: true,
      lineCap: 'round' as const,
      lineJoin: 'round' as const,
      hitStrokeWidth: 16,
      shadowEnabled: isSelected,
      shadowColor: primaryColor,
      shadowBlur: isSelected ? 10 : 0,
      shadowOpacity: 0.4,
      perfectDrawEnabled: false,
      listening: true
    }
  }

  /**
   * Build preview line config for path drawing mode.
   */
  const previewLineConfig = computed(() => {
    if (
      drawMode.value !== 'path' ||
      !selectedPath.value ||
      selectedPath.value.points.length === 0 ||
      !lastPointer.value
    ) {
      return null
    }

    const lastPoint = selectedPath.value.points[selectedPath.value.points.length - 1]
    const mousePos = lastPointer.value
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'

    return {
      points: [lastPoint.x, lastPoint.y, mousePos.x, mousePos.y],
      stroke: `${primaryColor}66`,
      strokeWidth: selectedPath.value.width || 2,
      dash: [6, 4],
      lineCap: 'round' as const,
      lineJoin: 'round' as const,
      perfectDrawEnabled: false,
      listening: false
    }
  })

  /**
   * Build Konva Circle config for a path point.
   */
  const pointCfg = (point: PathPoint, index: number) => {
    const isSelected = selectedPointIndex.value === index
    const isHover = hoveringPointIndex.value === index
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'
    const warningColor = rootStyles.getPropertyValue('--warning-color').trim() || '#F09217'
    const panelBg = rootStyles.getPropertyValue('--panel-bg-color').trim() || '#0F172A'
    
    return {
      x: point.x,
      y: point.y,
      radius: isSelected ? 7 : 5,
      fill: panelBg,
      stroke: isSelected ? warningColor : primaryColor,
      strokeWidth: 2,
      shadowEnabled: isHover || isSelected,
      shadowColor: isSelected ? warningColor : primaryColor,
      shadowBlur: isHover || isSelected ? 10 : 0,
      draggable: true,
      perfectDrawEnabled: false
    }
  }

  /**
   * Build Konva Line config for control point handle line.
   */
  const handleLineCfg = (anchor: { x: number; y: number }, cp: { x: number; y: number }) => {
    const rootStyles = getComputedStyle(document.documentElement)
    const warningColor = rootStyles.getPropertyValue('--warning-color').trim() || '#F09217'
    
    return {
      points: [anchor.x, anchor.y, cp.x, cp.y],
      stroke: warningColor,
      strokeWidth: 1,
      dash: [4, 4],
      perfectDrawEnabled: false,
      listening: false
    }
  }

  /**
   * Build Konva Circle config for control point handle dot.
   */
  const handleDotCfg = (cp: { x: number; y: number }) => {
    const rootStyles = getComputedStyle(document.documentElement)
    const warningColor = rootStyles.getPropertyValue('--warning-color').trim() || '#F09217'
    
    return {
      x: cp.x,
      y: cp.y,
      radius: 4,
      fill: '#ffffff',
      stroke: warningColor,
      strokeWidth: 1,
      draggable: true,
      hitStrokeWidth: 10,
      perfectDrawEnabled: false
    }
  }

  // ============ Path Editing (Alt+click insert) ============

  /**
   * Handle click on path line.
   * Alt+click inserts a point at click position.
   */
  const onPathLineClick = (
    evt: { evt?: MouseEvent; target: { getStage: () => unknown } },
    path: PathItem,
    getStagePointerWorld: (stage: unknown) => { x: number; y: number } | null,
    clearResourceSelection: () => void
  ) => {
    const nativeEvt = evt.evt
    if (nativeEvt && nativeEvt.altKey) {
      // Alt+click: insert point at click position
      const stage = evt.target.getStage()
      const worldPos = getStagePointerWorld(stage)
      if (!worldPos) return

      // Select the path first
      clearResourceSelection()
      selectedPathId.value = path.id

      // Find the best position to insert the point (closest segment)
      const insertIndex = findClosestSegmentIndex(path, worldPos)

      // Insert the new point
      const newPoint: PathPoint = { x: worldPos.x, y: worldPos.y }
      path.points.splice(insertIndex, 0, newPoint)
      selectedPointIndex.value = insertIndex
    } else {
      // Normal click: just select the path
      selectPath(path, clearResourceSelection)
    }
  }

  /**
   * Find the closest segment index to insert a new point.
   */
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

  /**
   * Calculate distance from point to line segment.
   */
  const pointToSegmentDistance = (
    p: { x: number; y: number },
    a: { x: number; y: number },
    b: { x: number; y: number }
  ): number => {
    const dx = b.x - a.x
    const dy = b.y - a.y
    const lengthSq = dx * dx + dy * dy

    if (lengthSq === 0) {
      // Segment is a point
      return Math.sqrt((p.x - a.x) ** 2 + (p.y - a.y) ** 2)
    }

    // Project point onto line, clamped to segment
    let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / lengthSq
    t = Math.max(0, Math.min(1, t))

    const projX = a.x + t * dx
    const projY = a.y + t * dy

    return Math.sqrt((p.x - projX) ** 2 + (p.y - projY) ** 2)
  }

  // ============ Point Editing ============

  /**
   * Select a path (clears resource selection).
   */
  const selectPath = (path: PathItem, clearResourceSelection: () => void) => {
    clearResourceSelection()
    selectedPathId.value = path.id
    selectedPointIndex.value = null
  }

  /**
   * Select a point by index.
   */
  const selectPoint = (index: number) => {
    selectedPointIndex.value = index
  }

  /**
   * Handle point hover state.
   */
  const onPointHover = (index: number | null) => {
    hoveringPointIndex.value = index
  }

  /**
   * Handle point drag end - update point position and control points.
   */
  const onPointDragEnd = (
    evt: { target: { position: () => { x: number; y: number } } },
    path: PathItem,
    index: number
  ) => {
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

  /**
   * Toggle point type between corner and smooth (Bezier).
   */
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

  /**
   * Handle control point handle drag.
   */
  const onHandleDrag = (
    evt: { target: { position: () => { x: number; y: number } } },
    point: PathPoint,
    type: 'controlPoint1' | 'controlPoint2'
  ) => {
    const { x, y } = evt.target.position()
    if (point[type]) {
      point[type]!.x = x
      point[type]!.y = y
    }
  }

  /**
   * Remove the currently selected point.
   */
  const removeSelectedPoint = () => {
    if (!selectedPath.value || selectedPointIndex.value === null) return
    selectedPath.value.points.splice(selectedPointIndex.value, 1)
    selectedPointIndex.value = null
  }

  /**
   * Delete the currently selected path.
   */
  const deleteSelectedPath = () => {
    if (!selectedPath.value) return
    paths.value = paths.value.filter((p) => p.id !== selectedPath.value?.id)
    selectedPathId.value = null
    selectedPointIndex.value = null
  }

  // ============ Path Lifecycle ============

  /**
   * Create a new path and enter path drawing mode.
   */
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

  /**
   * Start path drawing (creates a new path).
   */
  const startPathDrawing = () => {
    createPath()
  }

  /**
   * Continue drawing from the end of the current path.
   */
  const continuePathDrawing = (clearResourceSelection: () => void) => {
    if (!selectedPath.value) return
    // Switch to path draw mode without creating a new path
    drawMode.value = 'path'
    clearResourceSelection()
    // Select the last point to continue from there
    if (selectedPath.value.points.length > 0) {
      selectedPointIndex.value = selectedPath.value.points.length - 1
    }
  }

  /**
   * Finish path drawing and return to select mode.
   */
  const finishPath = () => {
    drawMode.value = 'select'
    selectedPointIndex.value = null
    if (selectedPath.value) {
      // Ensure control points are properly set
      selectedPath.value.points.forEach((point) => {
        if (point.controlPoint2) {
          if (!point.controlPoint1) {
            point.controlPoint1 = { x: point.x, y: point.y }
          }
        }
      })
    }
  }

  return {
    // State
    paths,
    selectedPathId,
    selectedPointIndex,
    hoveringPointIndex,
    // Computed
    selectedPath,
    selectedPoint,
    // Bezier flattening
    flattenPathPoints,
    // Config builders
    pathLineCfg,
    previewLineConfig,
    pointCfg,
    handleLineCfg,
    handleDotCfg,
    // Path editing (Alt+click insert)
    onPathLineClick,
    findClosestSegmentIndex,
    pointToSegmentDistance,
    // Point editing
    selectPath,
    selectPoint,
    onPointHover,
    onPointDragEnd,
    togglePointType,
    onHandleDrag,
    removeSelectedPoint,
    // Path lifecycle
    deleteSelectedPath,
    continuePathDrawing,
    createPath,
    startPathDrawing,
    finishPath
  }
}
