import { ref, reactive, onMounted, onUnmounted } from 'vue'
import type { Stage } from 'konva/lib/Stage'

export function useKonvaStage() {
  const stageCfg = reactive({ 
    width: 1, 
    height: 1, 
    scaleX: 1, 
    scaleY: 1, 
    x: 0, 
    y: 0, 
    draggable: false 
  })
  
  const stageRef = ref<any>(null) // Using any for vue-konva ref
  const konvaWrap = ref<HTMLElement | null>(null)
  const bgImage = ref<HTMLImageElement | null>(null)
  
  const isPanReady = ref(false)
  const isPanning = ref(false)
  const lastPanPosition = ref<{ x: number; y: number } | null>(null)

  const loadBg = async (url: string) => {
    return new Promise<void>((resolve, reject) => {
      const img = new Image()
      img.crossOrigin = 'anonymous'
      img.onload = () => {
        bgImage.value = img
        resolve()
      }
      img.onerror = reject
      img.src = url
    })
  }

  const updateStageSize = () => {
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

  const clamp = (v: number, min: number, max: number) => Math.min(Math.max(v, min), max)

  const zoom = (factor: number) => {
    stageCfg.scaleX = clamp(stageCfg.scaleX * factor, 0.5, 5)
    stageCfg.scaleY = stageCfg.scaleX
  }

  const resetZoom = () => {
    stageCfg.scaleX = 1
    stageCfg.scaleY = 1
    stageCfg.x = 0
    stageCfg.y = 0
  }

  const onWheel = (e: WheelEvent) => {
    if (!e.ctrlKey) return
    
    e.preventDefault()
    e.stopPropagation()
    
    const stage = stageRef.value?.getStage() as Stage
    if (!stage) return
    
    const pointer = stage.getPointerPosition()
    if (!pointer) return
    
    const scaleBy = 1.1
    const oldScale = stageCfg.scaleX
    const newScale = e.deltaY < 0 
      ? clamp(oldScale * scaleBy, 0.1, 5) 
      : clamp(oldScale / scaleBy, 0.1, 5)
    
    const mousePointTo = {
      x: (pointer.x - stageCfg.x) / oldScale,
      y: (pointer.y - stageCfg.y) / oldScale
    }
    
    stageCfg.scaleX = newScale
    stageCfg.scaleY = newScale
    stageCfg.x = pointer.x - mousePointTo.x * newScale
    stageCfg.y = pointer.y - mousePointTo.y * newScale
  }

  const getStagePointerWorld = (stage: Stage) => {
    const pos = stage.getPointerPosition()
    if (!pos) return null
    const stagePos = stage.position()
    return {
      x: (pos.x - stagePos.x) / stageCfg.scaleX,
      y: (pos.y - stagePos.y) / stageCfg.scaleY
    }
  }

  const updatePanPosition = (stage: Stage) => {
    const pos = stage.getPointerPosition()
    if (!pos || !lastPanPosition.value) return
    
    const dx = pos.x - lastPanPosition.value.x
    const dy = pos.y - lastPanPosition.value.y
    const nextX = stageCfg.x + dx
    const nextY = stageCfg.y + dy
    
    stage.position({ x: nextX, y: nextY })
    stage.batchDraw()
    
    stageCfg.x = nextX
    stageCfg.y = nextY
    lastPanPosition.value = { x: pos.x, y: pos.y }
  }

  const transformerBoundBoxFunc = (oldBox: any, newBox: any) => {
    const MIN = 20
    const MAX = 4000
    if (newBox.width < MIN || newBox.height < MIN || newBox.width > MAX || newBox.height > MAX) {
      return oldBox
    }
    newBox.width = Math.round(newBox.width / 10) * 10
    newBox.height = Math.round(newBox.height / 10) * 10
    return newBox
  }
  
  const onKeydown = (evt: KeyboardEvent) => {
    if (evt.key === ' ' && !isPanReady.value) {
      evt.preventDefault()
      isPanReady.value = true
    }
  }

  const onKeyup = (evt: KeyboardEvent) => {
    if (evt.key === ' ') {
      isPanReady.value = false
      isPanning.value = false
    }
  }

  onMounted(() => {
    window.addEventListener('resize', updateStageSize)
    window.addEventListener('keydown', onKeydown)
    window.addEventListener('keyup', onKeyup)
  })

  onUnmounted(() => {
    window.removeEventListener('resize', updateStageSize)
    window.removeEventListener('keydown', onKeydown)
    window.removeEventListener('keyup', onKeyup)
  })

  return {
    stageCfg,
    stageRef,
    konvaWrap,
    bgImage,
    isPanning,
    isPanReady,
    lastPanPosition,
    loadBg,
    updateStageSize,
    zoom,
    resetZoom,
    onWheel,
    getStagePointerWorld,
    updatePanPosition,
    transformerBoundBoxFunc
  }
}
