import { ref, reactive, computed, type Ref, type ComputedRef } from 'vue'

export interface StageCfg {
  width: number
  height: number
  scaleX: number
  scaleY: number
  x: number
  y: number
  draggable: boolean
}

export interface BgConfig {
  image: HTMLImageElement | undefined
  width: number
  height: number
  x?: number
  y?: number
  opacity: number
  listening: boolean
}

export interface UseImageSourceCanvasParams {
  konvaWrap: Ref<HTMLElement | null>
  stageRef: Ref<{ getStage: () => unknown } | undefined>
  drawMode: Ref<'select' | 'path'>
  isPanReady: Ref<boolean>
  isPanning: Ref<boolean>
}

export interface UseImageSourceCanvasReturn {
  stageCfg: StageCfg
  bgImage: Ref<HTMLImageElement | null>
  bgConfig: ComputedRef<BgConfig>
  updateStageSize: () => void
  zoom: (factor: number) => void
  resetZoom: () => void
  onWheel: (e: WheelEvent) => void
  updateCursorState: () => void
}

const clamp = (v: number, min: number, max: number): number => Math.min(Math.max(v, min), max)

export function useImageSourceCanvas(params: UseImageSourceCanvasParams): UseImageSourceCanvasReturn {
  const { konvaWrap, stageRef, drawMode, isPanReady, isPanning } = params

  const stageCfg = reactive<StageCfg>({
    width: 1,
    height: 1,
    scaleX: 1,
    scaleY: 1,
    x: 0,
    y: 0,
    draggable: false
  })

  const bgImage = ref<HTMLImageElement | null>(null)

  const bgConfig = computed<BgConfig>(() => {
    if (!bgImage.value) {
      return {
        image: undefined,
        width: stageCfg.width,
        height: stageCfg.height,
        opacity: 0.8,
        listening: false
      }
    }
    const img = bgImage.value
    return {
      image: img,
      width: img.width,
      height: img.height,
      x: 0,
      y: 0,
      opacity: 0.8,
      listening: false
    }
  })

  const updateStageSize = (): void => {
    if (!konvaWrap.value) return
    const rect = konvaWrap.value.getBoundingClientRect()
    const prevWidth = stageCfg.width
    const prevHeight = stageCfg.height
    stageCfg.width = Math.max(1, Math.floor(rect.width))
    stageCfg.height = Math.max(1, Math.floor(rect.height))
    if (prevWidth && prevHeight) {
      stageCfg.x += (stageCfg.width - prevWidth) / 2
      stageCfg.y += (stageCfg.height - prevHeight) / 2
    }
  }

  const updateCursorState = (): void => {
    if (!konvaWrap.value) return
    if (isPanning.value) {
      konvaWrap.value.style.cursor = 'grabbing'
      return
    }
    if (isPanReady.value) {
      konvaWrap.value.style.cursor = 'grab'
      return
    }
    konvaWrap.value.style.cursor = drawMode.value === 'path' ? 'crosshair' : 'default'
  }

  const zoom = (factor: number): void => {
    stageCfg.scaleX = clamp(stageCfg.scaleX * factor, 0.5, 2)
    stageCfg.scaleY = stageCfg.scaleX
    updateCursorState()
  }

  const resetZoom = (): void => {
    stageCfg.scaleX = 1
    stageCfg.scaleY = 1
    stageCfg.x = 0
    stageCfg.y = 0
    updateCursorState()
  }

  const onWheel = (e: WheelEvent): void => {
    if (!e.ctrlKey) return

    e.preventDefault()
    e.stopPropagation()

    const stage = stageRef.value?.getStage() as {
      getPointerPosition: () => { x: number; y: number } | null
    } | null
    if (!stage) return

    const pointer = stage.getPointerPosition()
    if (!pointer) return

    const scaleBy = 1.1
    const oldScale = stageCfg.scaleX
    const newScale =
      e.deltaY < 0 ? clamp(oldScale * scaleBy, 0.1, 5) : clamp(oldScale / scaleBy, 0.1, 5)

    const mousePointTo = {
      x: (pointer.x - stageCfg.x) / oldScale,
      y: (pointer.y - stageCfg.y) / oldScale
    }

    stageCfg.scaleX = newScale
    stageCfg.scaleY = newScale
    stageCfg.x = pointer.x - mousePointTo.x * newScale
    stageCfg.y = pointer.y - mousePointTo.y * newScale

    updateCursorState()
  }

  return {
    stageCfg,
    bgImage,
    bgConfig,
    updateStageSize,
    zoom,
    resetZoom,
    onWheel,
    updateCursorState
  }
}
