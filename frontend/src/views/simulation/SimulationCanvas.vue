<template>
  <div
    ref="wrapRef"
    class="konva-wrap"
    :class="{ 'pan-active': isPanning, 'pan-ready': isSpacePressed && !isPanning, 'picking-mode': isPickingMode }"
    @wheel="handleWheel"
    @mousedown="handleMouseDown"
    @mousemove="handleMouseMove"
    @mouseup="handleMouseUp"
    @mouseleave="handleMouseLeave"
    @click="handleCanvasClick"
  >
    <v-stage :config="computedStageCfg">
      <v-layer>
        <!-- Background image -->
        <v-image v-if="bgImage" :config="bgImageConfig" />
        <template v-for="e in filteredEntities" :key="e.id">
          <!-- Online mode: circle -->
          <template v-if="mode === 'online'">
            <v-circle :config="entityCircleConfig(e)" />
            <v-text :config="entityTextConfig(e)" />
          </template>
          <!-- Offline mode: airplane icon with rotation -->
          <template v-else-if="mode === 'offline'">
            <v-image
              v-if="airplaneIcon"
              :config="entityAirplaneConfig(e)"
            />
            <!-- POI label at airplane tail -->
            <v-group :config="entityLabelGroupConfig(e)">
              <v-rect :config="entityLabelBottomBgConfig(e)" />
              <v-rect :config="entityLabelTopBgConfig(e)" />
              <v-text :config="entityLabelBottomTextConfig(e)" />
              <v-text :config="entityLabelTopTextConfig(e)" />
            </v-group>
          </template>
        </template>
      </v-layer>
    </v-stage>

    <!-- Picked Point Markers -->
    <div
      v-for="(marker, index) in pickedMarkers"
      :key="marker.id"
      class="marker-pin"
      :style="getMarkerStyle(marker)"
      @click.stop="copyMarkerCoord(marker)"
    >
      <el-icon class="pin-icon"><LocationFilled /></el-icon>
      <div class="marker-delete" @click.stop="removeMarker(index)">
        <el-icon><Close /></el-icon>
      </div>
    </div>

    <!-- Mouse Follow Coordinate (when picking) -->
    <div
      v-if="isPickingMode && mouseCoord"
      class="mouse-coord-follow"
      :style="{ left: mouseCoord.screenX + 'px', top: mouseCoord.screenY + 'px' }"
    >
      X: {{ mouseCoord.canvasX.toFixed(0) }}, Y: {{ mouseCoord.canvasY.toFixed(0) }}
    </div>

    <!-- Zoom Controls (Bottom Right) -->
    <div class="zoom-controls" @click.stop>
      <span class="zoom-value">{{ Math.round(scale * 100) }}%</span>
      <el-button text size="small" @click="zoomIn" title="放大">
        <el-icon><ZoomIn /></el-icon>
      </el-button>
      <el-button text size="small" @click="zoomOut" title="缩小">
        <el-icon><ZoomOut /></el-icon>
      </el-button>
      <el-button text size="small" @click="resetZoom" title="重置">
        <el-icon><FullScreen /></el-icon>
      </el-button>
      <el-divider direction="vertical" />
      <el-button
        text
        size="small"
        :class="{ 'is-active': isPickingMode }"
        @click="togglePickMode"
        title="取点工具"
      >
        <el-icon><Aim /></el-icon>
      </el-button>
      <el-button
        v-if="pickedMarkers.length > 0"
        text
        size="small"
        @click="copyAllMarkers"
        title="复制全部坐标"
      >
        <el-icon><CopyDocument /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { ZoomIn, ZoomOut, FullScreen, Aim, LocationFilled, Close, CopyDocument } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const getCssVar = (name: string) => {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

interface Props {
  canvasWidth: number
  canvasHeight: number
  bgImage: HTMLImageElement | null
  filteredEntities: Array<{
    id: string
    position?: { x: number; y: number }
    rotation?: number
    [key: string]: unknown
  }>
  mode?: 'online' | 'offline'
}

interface EntitySelectEmit {
  (e: 'entity-select', entityId: string): void
}

const emit = defineEmits<EntitySelectEmit>()

const props = withDefaults(defineProps<Props>(), {
  mode: 'online',
  canvasWidth: 1200,
  canvasHeight: 800
})

const wrapRef = ref<HTMLDivElement | null>(null)
const wrapSize = ref({ width: 800, height: 600 })
const scale = ref(1)
const stagePos = ref({ x: 0, y: 0 })
const airplaneIcon = ref<HTMLImageElement | null>(null)

// 平滑动画状态
const smoothPositions = ref<Map<string, { x: number; y: number; rotation: number }>>(new Map())
let animationId: number | null = null
const SMOOTH_SPEED_2D = 3  // 平滑速度系数（k=3时约1秒到达95%，匹配每秒更新间隔）
const SNAP_THRESHOLD_2D = 0.1
let lastFrameTime2D = 0

// Pick point tool state
const isPickingMode = ref(false)
const mouseCoord = ref<{ screenX: number; screenY: number; canvasX: number; canvasY: number } | null>(null)

interface PickedMarker {
  id: string
  x: number
  y: number
}
const pickedMarkers = ref<PickedMarker[]>([])
let markerIdCounter = 0

// Pan state
const isSpacePressed = ref(false)
const isPanning = ref(false)
const lastPointerPos = ref({ x: 0, y: 0 })

// Calculate actual canvas dimensions (prefer background image original size)
const actualCanvasSize = computed(() => ({
  width: props.bgImage?.naturalWidth || props.canvasWidth,
  height: props.bgImage?.naturalHeight || props.canvasHeight
}))

// Calculate fit scale based on container and actual canvas size
const fitScale = computed(() => {
  const { width: wrapW, height: wrapH } = wrapSize.value
  const { width: cw, height: ch } = actualCanvasSize.value
  if (!wrapW || !wrapH || !cw || !ch) return 1
  const scaleX = wrapW / cw
  const scaleY = wrapH / ch
  return Math.min(scaleX, scaleY, 1)
})

// Initialize scale to fit
watch(fitScale, (newFit) => {
  scale.value = newFit
}, { immediate: true })

// Reset view when background image changes
watch(() => props.bgImage, () => {
  scale.value = fitScale.value
  stagePos.value = { x: 0, y: 0 }
})

// Computed stage config with scaling and position
const computedStageCfg = computed(() => ({
  width: wrapSize.value.width,
  height: wrapSize.value.height,
  scaleX: scale.value,
  scaleY: scale.value,
  x: stagePos.value.x,
  y: stagePos.value.y
}))

// Background image config - use original image dimensions to maintain 1:1 ratio with trajectory
const bgImageConfig = computed(() => ({
  image: props.bgImage,
  x: 0,
  y: 0,
  width: props.bgImage?.naturalWidth || props.canvasWidth,
  height: props.bgImage?.naturalHeight || props.canvasHeight,
  opacity: 0.8
}))

// Zoom controls - same factor as ImageSourceCanvas (1.2)
const ZOOM_FACTOR = 1.2
const MIN_SCALE = 0.1
const MAX_SCALE = 10

function zoomIn() {
  scale.value = Math.min(scale.value * ZOOM_FACTOR, MAX_SCALE)
}

function zoomOut() {
  scale.value = Math.max(scale.value / ZOOM_FACTOR, MIN_SCALE)
}

function resetZoom() {
  scale.value = fitScale.value
  stagePos.value = { x: 0, y: 0 }
}

// Pan handlers (space + drag)
function handleMouseDown(e: MouseEvent) {
  if (isSpacePressed.value) {
    isPanning.value = true
    lastPointerPos.value = { x: e.clientX, y: e.clientY }
  }
}

function handleMouseMove(e: MouseEvent) {
  // Update mouse coordinate for picking mode
  if (isPickingMode.value && wrapRef.value) {
    const rect = wrapRef.value.getBoundingClientRect()
    const screenX = e.clientX - rect.left
    const screenY = e.clientY - rect.top
    const canvasX = (screenX - stagePos.value.x) / scale.value
    const canvasY = (screenY - stagePos.value.y) / scale.value
    mouseCoord.value = { screenX: screenX + 15, screenY: screenY - 30, canvasX, canvasY }
  }

  if (!isPanning.value) return
  const dx = e.clientX - lastPointerPos.value.x
  const dy = e.clientY - lastPointerPos.value.y
  stagePos.value = {
    x: stagePos.value.x + dx,
    y: stagePos.value.y + dy
  }
  lastPointerPos.value = { x: e.clientX, y: e.clientY }
}

function handleMouseUp() {
  isPanning.value = false
}

function handleMouseLeave() {
  isPanning.value = false
  mouseCoord.value = null
}

function handleKeyDown(e: KeyboardEvent) {
  if (e.code === 'Space' && !e.repeat) {
    e.preventDefault()
    isSpacePressed.value = true
  }
  if (e.code === 'Escape' && isPickingMode.value) {
    isPickingMode.value = false
    mouseCoord.value = null
  }
}

function handleKeyUp(e: KeyboardEvent) {
  if (e.code === 'Space') {
    isSpacePressed.value = false
    isPanning.value = false
  }
}

function handleWheel(e: WheelEvent) {
  if (!e.ctrlKey) return
  e.preventDefault()

  // Get mouse position relative to the wrapper
  const rect = wrapRef.value?.getBoundingClientRect()
  if (!rect) return

  const mouseX = e.clientX - rect.left
  const mouseY = e.clientY - rect.top

  // Calculate pointer position in canvas coordinates
  const pointerX = (mouseX - stagePos.value.x) / scale.value
  const pointerY = (mouseY - stagePos.value.y) / scale.value

  // Calculate new scale
  const oldScale = scale.value
  let newScale: number
  if (e.deltaY < 0) {
    newScale = Math.min(oldScale * ZOOM_FACTOR, MAX_SCALE)
  } else {
    newScale = Math.max(oldScale / ZOOM_FACTOR, MIN_SCALE)
  }

  // Update scale
  scale.value = newScale

  // Adjust position to keep mouse pointer at the same canvas position
  stagePos.value = {
    x: mouseX - pointerX * newScale,
    y: mouseY - pointerY * newScale
  }
}

// Pick point tool functions
function togglePickMode() {
  isPickingMode.value = !isPickingMode.value
  if (!isPickingMode.value) {
    mouseCoord.value = null
  }
}

function updateSmoothAnimation() {
  const now = performance.now()
  const deltaTime = lastFrameTime2D ? Math.min((now - lastFrameTime2D) / 1000, 0.05) : 0.016
  lastFrameTime2D = now

  const factor = 1 - Math.exp(-SMOOTH_SPEED_2D * deltaTime)
  const entities = props.filteredEntities
  let needsUpdate = false

  for (const entity of entities) {
    const targetX = entity.position?.x || 0
    const targetY = entity.position?.y || 0
    const targetRot = entity.rotation || 0

    let current = smoothPositions.value.get(entity.id)
    if (!current) {
      smoothPositions.value.set(entity.id, { x: targetX, y: targetY, rotation: targetRot })
      continue
    }

    const dx = targetX - current.x
    const dy = targetY - current.y
    const dist = Math.sqrt(dx * dx + dy * dy)

    let dRot = targetRot - current.rotation
    while (dRot > 180) dRot -= 360
    while (dRot < -180) dRot += 360

    if (dist < SNAP_THRESHOLD_2D && Math.abs(dRot) < 0.1) {
      // 距离很近，直接吸附
      if (current.x !== targetX || current.y !== targetY || current.rotation !== targetRot) {
        current.x = targetX
        current.y = targetY
        current.rotation = targetRot
        needsUpdate = true
      }
    } else {
      current.x += dx * factor
      current.y += dy * factor
      current.rotation += dRot * factor
      needsUpdate = true
    }
  }

  // 清理不存在的实体
  const currentIds = new Set(entities.map(e => e.id))
  for (const id of smoothPositions.value.keys()) {
    if (!currentIds.has(id)) smoothPositions.value.delete(id)
  }

  if (needsUpdate) {
    smoothPositions.value = new Map(smoothPositions.value)
  }

  animationId = requestAnimationFrame(updateSmoothAnimation)
}

function handleCanvasClick(e: MouseEvent) {
  if (!wrapRef.value) return

  const rect = wrapRef.value.getBoundingClientRect()
  const mouseX = e.clientX - rect.left
  const mouseY = e.clientY - rect.top

  // 转换为画布坐标（考虑缩放和平移）
  const canvasX = (mouseX - stagePos.value.x) / scale.value
  const canvasY = (mouseY - stagePos.value.y) / scale.value

  if (isPickingMode.value) {
    const marker: PickedMarker = {
      id: `marker_${++markerIdCounter}`,
      x: canvasX,
      y: canvasY
    }
    pickedMarkers.value.push(marker)
    copyCoordToClipboard(canvasX, canvasY)
    return
  }

  const hitEntity = props.filteredEntities.find((entity) => {
    const smooth = smoothPositions.value.get(entity.id)
    const entityX = smooth?.x ?? (entity.position?.x || 0)
    const entityY = smooth?.y ?? (entity.position?.y || 0)
    const dx = canvasX - entityX
    const dy = canvasY - entityY
    const hitRadius = props.mode === 'offline' ? 90 : 12
    return dx * dx + dy * dy <= hitRadius * hitRadius
  })

  if (hitEntity?.id) {
    emit('entity-select', hitEntity.id)
  }
}


function getMarkerStyle(marker: PickedMarker) {
  const screenX = marker.x * scale.value + stagePos.value.x
  const screenY = marker.y * scale.value + stagePos.value.y
  return {
    left: `${screenX}px`,
    top: `${screenY}px`
  }
}

function removeMarker(index: number) {
  pickedMarkers.value.splice(index, 1)
}

function copyMarkerCoord(marker: PickedMarker) {
  copyCoordToClipboard(marker.x, marker.y)
}

async function copyCoordToClipboard(x: number, y: number) {
  const text = `X: ${x.toFixed(0)}, Y: ${y.toFixed(0)}`
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(`已复制: ${text}`)
  } catch {
    ElMessage.error('复制失败')
  }
}

async function copyAllMarkers() {
  const text = pickedMarkers.value
    .map((m, i) => `${i + 1}. X: ${m.x.toFixed(0)}, Y: ${m.y.toFixed(0)}`)
    .join('\n')
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(`已复制 ${pickedMarkers.value.length} 个坐标`)
  } catch {
    ElMessage.error('复制失败')
  }
}

// Resize observer
let resizeObserver: ResizeObserver | null = null

function updateWrapSize() {
  if (wrapRef.value) {
    wrapSize.value = {
      width: wrapRef.value.clientWidth,
      height: wrapRef.value.clientHeight
    }
  }
}

onMounted(() => {
  updateWrapSize()
  resizeObserver = new ResizeObserver(updateWrapSize)
  if (wrapRef.value) {
    resizeObserver.observe(wrapRef.value)
  }
  // Keyboard listeners for space pan
  window.addEventListener('keydown', handleKeyDown)
  window.addEventListener('keyup', handleKeyUp)
  // Load airplane icon
  const img = new Image()
  img.src = '/icon/airport/airport.png'
  img.onload = () => {
    airplaneIcon.value = img
  }
  animationId = requestAnimationFrame(updateSmoothAnimation)
})

onBeforeUnmount(() => {
  if (animationId !== null) cancelAnimationFrame(animationId)
  resizeObserver?.disconnect()
  window.removeEventListener('keydown', handleKeyDown)
  window.removeEventListener('keyup', handleKeyUp)
})

// Entity configs
const entityCircleConfig = (e: Props['filteredEntities'][number]) => {
  const smooth = smoothPositions.value.get(e.id)
  return {
    x: smooth?.x ?? (e.position?.x || 0),
    y: smooth?.y ?? (e.position?.y || 0),
    radius: 8,
    fill: getCssVar("--primary-color"),
    stroke: getCssVar("--border-color"),
    strokeWidth: 1,
    shadowColor: getCssVar("--primary-color"),
    shadowBlur: 5
  }
}

const entityTextConfig = (e: Props['filteredEntities'][number]) => {
  const smooth = smoothPositions.value.get(e.id)
  return {
    x: (smooth?.x ?? (e.position?.x || 0)) + 10,
    y: (smooth?.y ?? (e.position?.y || 0)) - 6,
    text: e.id,
    fontSize: 12,
    fill: getCssVar("--text-color"),
    shadowColor: "black",
    shadowBlur: 2
  }
}

const entityAirplaneConfig = (e: Props['filteredEntities'][number]) => {
  const smooth = smoothPositions.value.get(e.id)
  return {
    image: airplaneIcon.value,
    x: smooth?.x ?? (e.position?.x || 0),
    y: smooth?.y ?? (e.position?.y || 0),
    width: 160,
    height: 160,
    offsetX: 80,
    offsetY: 80,
    rotation: smooth?.rotation ?? (e.rotation || 0)
  }
}

// POI label configs for offline mode
const LABEL_TAIL_DISTANCE = 75
const LABEL_PADDING_X = 10
const LABEL_PADDING_Y = 6
const LABEL_TOP_RATIO = 0.52
const LABEL_TOP_GAP = 0
const LABEL_BOTTOM_FONT_SIZE = 16
const LABEL_TOP_FONT_SIZE = 11

const getEntityProperties = (e: Props['filteredEntities'][number]) => {
  return ((e.properties as Record<string, unknown>) || {})
}

const getEntityFlightNo = (e: Props['filteredEntities'][number]) => {
  const propsData = getEntityProperties(e)
  const afn = String(propsData.afn || '').trim()
  const flightNo = String(propsData.flightNo || propsData.flno || '').trim()
  return afn || flightNo || e.id || ''
}

const getEntityAirline = (e: Props['filteredEntities'][number]) => {
  const propsData = getEntityProperties(e)
  return String(propsData.alcp || propsData.trcd || '').trim() || '--'
}

const getFlioMeta = (e: Props['filteredEntities'][number]) => {
  const propsData = getEntityProperties(e)
  const flio = String(propsData.flio || '').trim().toUpperCase()
  if (flio === 'A') {
    return {
      text: '进港',
      bg: 'rgba(47, 127, 255, 0.6)',
      border: '#2f7fff'
    }
  }
  if (flio === 'D') {
    return {
      text: '出港',
      bg: 'rgba(255, 204, 64, 0.6)',
      border: '#ffcc40'
    }
  }
  return {
    text: '未知',
    bg: 'rgba(16, 16, 16, 0.6)',
    border: '#101010'
  }
}

const getLabelBottomWidth = (e: Props['filteredEntities'][number]) => {
  const text = getEntityFlightNo(e)
  const textWidth = Math.max(text.length, 2) * LABEL_BOTTOM_FONT_SIZE * 0.62
  return textWidth + LABEL_PADDING_X * 2
}

// Calculate tail position based on airplane rotation
const getTailPosition = (e: Props['filteredEntities'][number]) => {
  const smooth = smoothPositions.value.get(e.id)
  const rotation = smooth?.rotation ?? (e.rotation || 0)
  const posX = smooth?.x ?? (e.position?.x || 0)
  const posY = smooth?.y ?? (e.position?.y || 0)
  const radians = (rotation * Math.PI) / 180
  const tailX = posX - Math.sin(radians) * LABEL_TAIL_DISTANCE
  const tailY = posY + Math.cos(radians) * LABEL_TAIL_DISTANCE
  return { x: tailX, y: tailY }
}

const entityLabelGroupConfig = (e: Props['filteredEntities'][number]) => {
  const tail = getTailPosition(e)
  return {
    x: tail.x,
    y: tail.y
  }
}

const entityLabelBottomBgConfig = (e: Props['filteredEntities'][number]) => {
  const width = getLabelBottomWidth(e)
  const height = LABEL_BOTTOM_FONT_SIZE + LABEL_PADDING_Y * 2
  const flioMeta = getFlioMeta(e)
  return {
    x: -width / 2,
    y: -height / 2,
    width,
    height,
    fill: flioMeta.bg,
    cornerRadius: [0, 8, 8, 8],
    stroke: flioMeta.border,
    strokeWidth: 1,
    shadowBlur: 0,
    shadowOpacity: 0
  }
}

const entityLabelTopBgConfig = (e: Props['filteredEntities'][number]) => {
  const bottomWidth = getLabelBottomWidth(e)
  const topText = `${getEntityAirline(e)} · ${getFlioMeta(e).text}`
  const targetWidth = Math.max(
    topText.length * LABEL_TOP_FONT_SIZE * 0.58 + LABEL_PADDING_X * 2,
    bottomWidth * LABEL_TOP_RATIO
  )
  const width = Math.min(targetWidth, bottomWidth - 8)
  const height = LABEL_TOP_FONT_SIZE + LABEL_PADDING_Y * 2
  const bottomHeight = LABEL_BOTTOM_FONT_SIZE + LABEL_PADDING_Y * 2
  const flioMeta = getFlioMeta(e)

  return {
    x: -bottomWidth / 2,
    y: -(bottomHeight / 2) - LABEL_TOP_GAP - height,
    width,
    height,
    fill: flioMeta.bg,
    cornerRadius: [8, 8, 0, 0],
    stroke: flioMeta.border,
    strokeWidth: 1
  }
}

const entityLabelBottomTextConfig = (e: Props['filteredEntities'][number]) => {
  const text = getEntityFlightNo(e)
  const width = getLabelBottomWidth(e)
  const height = LABEL_BOTTOM_FONT_SIZE + LABEL_PADDING_Y * 2

  return {
    x: -width / 2 + LABEL_PADDING_X,
    y: -height / 2 + LABEL_PADDING_Y,
    text,
    width: width - LABEL_PADDING_X * 2,
    align: 'center',
    fontSize: LABEL_BOTTOM_FONT_SIZE,
    fill: '#ffffff',
    fontStyle: 'bold'
  }
}

const entityLabelTopTextConfig = (e: Props['filteredEntities'][number]) => {
  const bottomWidth = getLabelBottomWidth(e)
  const topText = `${getEntityAirline(e)} · ${getFlioMeta(e).text}`
  const targetWidth = Math.max(
    topText.length * LABEL_TOP_FONT_SIZE * 0.58 + LABEL_PADDING_X * 2,
    bottomWidth * LABEL_TOP_RATIO
  )
  const width = Math.min(targetWidth, bottomWidth - 8)
  const height = LABEL_TOP_FONT_SIZE + LABEL_PADDING_Y * 2
  const bottomHeight = LABEL_BOTTOM_FONT_SIZE + LABEL_PADDING_Y * 2

  return {
    x: -bottomWidth / 2 + LABEL_PADDING_X,
    y: -(bottomHeight / 2) - LABEL_TOP_GAP - height + LABEL_PADDING_Y,
    text: topText,
    width: width - LABEL_PADDING_X * 2,
    align: 'center',
    fontSize: LABEL_TOP_FONT_SIZE,
    fill: '#ffffff',
    fontStyle: 'bold'
  }
}
</script>

<style scoped lang="scss">
.konva-wrap {
  flex: 1;
  position: relative;
  background: var(--canvas-bg);
  border: 1px solid var(--border-color);
  border-radius: 4px;
  overflow: hidden;

  &.pan-ready {
    cursor: grab;
  }

  &.pan-active {
    cursor: grabbing;
  }

  &.picking-mode {
    cursor: crosshair;
  }
}

.zoom-controls {
  position: absolute;
  bottom: 64px;
  right: 24px;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  padding: 4px 8px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  box-shadow: 0 4px 12px var(--shadow-color);
  display: flex;
  align-items: center;
  gap: 4px;
  z-index: 10;

  .zoom-value {
    font-size: 12px;
    color: var(--text-color-secondary);
    width: 48px;
    text-align: center;
    margin-right: 4px;
    font-family: monospace;
  }

  :deep(.el-button) {
    color: var(--text-color-secondary);
    &:hover {
      color: var(--text-color);
    }
    &.is-active {
      color: var(--el-color-primary);
    }
  }

  :deep(.el-divider--vertical) {
    margin: 0 4px;
    height: 16px;
  }
}

.marker-pin {
  position: absolute;
  transform: translate(-50%, -100%);
  cursor: pointer;
  z-index: 20;
  transition: transform 0.1s ease;

  &:hover {
    transform: translate(-50%, -100%) scale(1.1);
  }

  .pin-icon {
    font-size: 28px;
    color: var(--el-color-danger);
    filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.3));
  }

  .marker-delete {
    position: absolute;
    top: -4px;
    right: -10px;
    width: 16px;
    height: 16px;
    background: var(--el-color-danger);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    opacity: 0;
    transition: opacity 0.2s ease;

    .el-icon {
      font-size: 10px;
      color: #fff;
    }
  }

  &:hover .marker-delete {
    opacity: 1;
  }
}

.mouse-coord-follow {
  position: absolute;
  pointer-events: none;
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-family: monospace;
  white-space: nowrap;
  z-index: 100;
}
</style>
