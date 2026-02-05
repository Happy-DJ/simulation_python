<template>
  <div
    ref="wrapRef"
    class="konva-wrap"
    :class="{ 'pan-active': isPanning, 'pan-ready': isSpacePressed && !isPanning }"
    @wheel="handleWheel"
    @mousedown="handleMouseDown"
    @mousemove="handleMouseMove"
    @mouseup="handleMouseUp"
    @mouseleave="handleMouseUp"
    @click="handleCanvasClick"
  >
    <v-stage ref="stageRef" :config="computedStageCfg">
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
              <v-rect :config="entityLabelBgConfig(e)" />
              <v-text :config="entityLabelTextConfig(e)" />
            </v-group>
          </template>
        </template>
      </v-layer>
    </v-stage>

    <!-- Pick Point Tool -->
    <div class="pick-tool">
      <el-button
        :type="isPickingMode ? 'primary' : 'default'"
        size="small"
        @click="togglePickMode"
        title="取点工具"
      >
        <el-icon><Aim /></el-icon>
      </el-button>
      <div v-if="pickedCoord" class="coord-display">
        X: {{ pickedCoord.x.toFixed(0) }}, Y: {{ pickedCoord.y.toFixed(0) }}
      </div>
    </div>

    <!-- Zoom Controls (Bottom Right) -->
    <div class="zoom-controls">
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
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { ZoomIn, ZoomOut, FullScreen, Aim } from '@element-plus/icons-vue'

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

const props = withDefaults(defineProps<Props>(), {
  mode: 'online',
  canvasWidth: 1200,
  canvasHeight: 800
})

const wrapRef = ref<HTMLDivElement | null>(null)
// eslint-disable-next-line @typescript-eslint/no-unused-vars
const stageRef = ref<unknown>(null)
const wrapSize = ref({ width: 800, height: 600 })
const scale = ref(1)
const stagePos = ref({ x: 0, y: 0 })
const airplaneIcon = ref<HTMLImageElement | null>(null)

// Pick point tool state
const isPickingMode = ref(false)
const pickedCoord = ref<{ x: number; y: number } | null>(null)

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

function handleKeyDown(e: KeyboardEvent) {
  if (e.code === 'Space' && !e.repeat) {
    e.preventDefault()
    isSpacePressed.value = true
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
    pickedCoord.value = null
  }
}

function handleCanvasClick(e: MouseEvent) {
  if (!isPickingMode.value || !wrapRef.value) return

  const rect = wrapRef.value.getBoundingClientRect()
  const mouseX = e.clientX - rect.left
  const mouseY = e.clientY - rect.top

  // 转换为画布坐标（考虑缩放和平移）
  const canvasX = (mouseX - stagePos.value.x) / scale.value
  const canvasY = (mouseY - stagePos.value.y) / scale.value

  pickedCoord.value = { x: canvasX, y: canvasY }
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
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  window.removeEventListener('keydown', handleKeyDown)
  window.removeEventListener('keyup', handleKeyUp)
})

// Entity configs
const entityCircleConfig = (e: Props['filteredEntities'][number]) => ({
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  radius: 8,
  fill: getCssVar("--primary-color"),
  stroke: getCssVar("--border-color"),
  strokeWidth: 1,
  shadowColor: getCssVar("--primary-color"),
  shadowBlur: 5
})

const entityTextConfig = (e: Props['filteredEntities'][number]) => ({
  x: (e.position?.x || 0) + 10,
  y: (e.position?.y || 0) - 6,
  text: e.id,
  fontSize: 12,
  fill: getCssVar("--text-color"),
  shadowColor: "black",
  shadowBlur: 2
})

const entityAirplaneConfig = (e: Props['filteredEntities'][number]) => ({
  image: airplaneIcon.value,
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  width: 80,
  height: 80,
  offsetX: 40,
  offsetY: 40,
  rotation: e.rotation || 0
})

// POI label configs for offline mode
const LABEL_TAIL_DISTANCE = 55 // Distance from airplane center to label
const LABEL_PADDING = 6
const LABEL_FONT_SIZE = 12

// Calculate tail position based on airplane rotation
const getTailPosition = (e: Props['filteredEntities'][number]) => {
  const rotation = e.rotation || 0
  const radians = (rotation * Math.PI) / 180
  // Tail is opposite to nose direction (assuming rotation 0 = pointing up)
  const tailX = (e.position?.x || 0) - Math.sin(radians) * LABEL_TAIL_DISTANCE
  const tailY = (e.position?.y || 0) + Math.cos(radians) * LABEL_TAIL_DISTANCE
  return { x: tailX, y: tailY }
}

const entityLabelGroupConfig = (e: Props['filteredEntities'][number]) => {
  const tail = getTailPosition(e)
  return {
    x: tail.x,
    y: tail.y
  }
}

const entityLabelBgConfig = (e: Props['filteredEntities'][number]) => {
  const text = e.id || ''
  const textWidth = text.length * LABEL_FONT_SIZE * 0.6 // Approximate text width
  const width = textWidth + LABEL_PADDING * 2
  const height = LABEL_FONT_SIZE + LABEL_PADDING * 2
  return {
    x: -width / 2,
    y: -height / 2,
    width,
    height,
    fill: 'rgba(0, 0, 0, 0.6)',
    cornerRadius: 4,
    stroke: '#409EFF',
    strokeWidth: 1,
    shadowColor: '#409EFF',
    shadowBlur: 8,
    shadowOpacity: 0.8
  }
}

const entityLabelTextConfig = (e: Props['filteredEntities'][number]) => {
  const text = e.id || ''
  const textWidth = text.length * LABEL_FONT_SIZE * 0.6
  return {
    x: -textWidth / 2,
    y: -LABEL_FONT_SIZE / 2,
    text,
    fontSize: LABEL_FONT_SIZE,
    fill: '#FFFFFF',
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
  }
}

.pick-tool {
  position: absolute;
  bottom: 120px;
  right: 24px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  z-index: 10;

  .coord-display {
    background: var(--glass-bg);
    backdrop-filter: blur(10px);
    padding: 4px 12px;
    border-radius: 4px;
    border: 1px solid var(--border-color);
    font-size: 12px;
    font-family: monospace;
    color: var(--text-color);
  }
}
</style>
