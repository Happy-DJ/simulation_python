<template>
  <div class="page-container">
    <SimulationSidebar
      :filtered-simulations="filteredSimulations"
      :selected-simulation-id="selectedSimulationId"
      v-model:view-mode="viewMode"
      v-model:search="search"
      :filtered-entities="displayEntities"
      :selected-entity-id="selectedEntityId"
      v-model:entity-view-mode="entityViewMode"
      v-model:entity-search="entitySearch"
      :get-scenario-name="getScenarioName"
      @select-simulation="onSelectSimulation"
      @select-entity="handleEntitySelectFromCanvas"
      @select-offline="handleSelectOffline"
      @refresh="refreshSimulations"
      @go-to-scenario="goToScenario"
    />

    <div class="main-canvas">
      <SimulationToolbar
        :is-playing="displayIsPlaying"
        v-model:speed="displaySpeed"
        :speed-options="displaySpeedOptions"
        v-model:current-time="displayCurrentTime"
        :duration="displayDuration"
        :format-time="displayFormatTime"
        :show-view-toggle="isOfflineMode"
        v-model:view-mode="canvasViewMode"
        @toggle-play="handleTogglePlay"
        @step-forward="handleStepForward"
        @step-backward="handleStepBackward"
        @time-change="handleTimeChange"
      />

      <!-- 2D Canvas (online or offline) -->
      <SimulationCanvas
        v-if="canvasViewMode === '2d'"
        :canvas-width="stageCfg.width"
        :canvas-height="stageCfg.height"
        :bg-image="displayBgImage"
        :filtered-entities="displayEntities"
        :mode="isOfflineMode ? 'offline' : 'online'"
        @entity-select="handleEntitySelectFromCanvas"
      />

      <!-- 3D Canvas (offline only, lazy loaded) -->
      <Simulation3DCanvas
        v-else-if="canvasViewMode === '3d' && isOfflineMode"
        :entities="displayEntities"
        :background-image="offlineStore.currentSimulation?.backgroundImage"
        @entity-select="handleEntitySelectFromCanvas"
      />
    </div>

    <!-- Charts (online mode only) -->
    <SimulationCharts
      v-if="!isOfflineMode"
      :statistics="statistics"
      :chart-option="chartOption"
      :entity-timeline="entityTimeline"
      :format-time="formatTime"
    />

    <el-drawer
      v-model="entityDetailVisible"
      direction="rtl"
      size="420px"
      title="航班详情"
      class="entity-detail-drawer"
    >
      <template v-if="detailEntity">
        <div class="detail-group">
          <div class="detail-group-title">航班识别</div>
          <div class="detail-row"><span>afn</span><strong>{{ formatText(detailValue('afn')) }}</strong></div>
          <div class="detail-row"><span>flno</span><strong>{{ formatText(detailValue('flno', 'flightNo')) }}</strong></div>
          <div class="detail-row"><span>cfno</span><strong>{{ formatText(detailValue('cfno', 'callsign')) }}</strong></div>
        </div>

        <div class="detail-group">
          <div class="detail-group-title">航司信息</div>
          <div class="detail-row"><span>alcp</span><strong>{{ formatText(detailValue('alcp')) }}</strong></div>
          <div class="detail-row"><span>trcd</span><strong>{{ formatText(detailValue('trcd')) }}</strong></div>
          <div class="detail-row"><span>flio</span><strong>{{ formatFlio(detailValue('flio')) }}</strong></div>
        </div>

        <div class="detail-group">
          <div class="detail-group-title">机体与动态</div>
          <div class="detail-row"><span>cftp</span><strong>{{ formatText(detailValue('cftp')) }}</strong></div>
          <div class="detail-row"><span>ftrt</span><strong>{{ formatNumber(detailValue('ftrt')) }}</strong></div>
          <div class="detail-row"><span>ftsp</span><strong>{{ formatText(detailValue('ftsp', 'speed')) }}</strong></div>
          <div class="detail-row"><span>vip</span><strong>{{ formatVip(detailValue('vip')) }}</strong></div>
        </div>

        <div class="detail-group">
          <div class="detail-group-title">空间位置</div>
          <div class="detail-row"><span>fttx</span><strong>{{ formatNumber(detailValue('fttx', 'x')) }}</strong></div>
          <div class="detail-row"><span>fttz</span><strong>{{ formatNumber(detailValue('fttz', 'y')) }}</strong></div>
          <div class="detail-row"><span>ftty</span><strong>{{ formatNumber(detailValue('ftty', 'height'), 0) }}</strong></div>
        </div>
      </template>
      <template v-else>
        <div class="detail-empty">未找到该实体详情</div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, defineAsyncComponent } from "vue"
import { useRouter } from "vue-router"

// ECharts 按需引入
import { use } from "echarts/core"
import { CanvasRenderer } from "echarts/renderers"
import { LineChart, BarChart } from "echarts/charts"
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
} from "echarts/components"

use([
  CanvasRenderer,
  LineChart,
  BarChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
])

import SimulationSidebar from "./simulation/SimulationSidebar.vue"
import SimulationToolbar from "./simulation/SimulationToolbar.vue"
import SimulationCanvas from "./simulation/SimulationCanvas.vue"

import { useSimulationData } from "./simulation/composables/useSimulationData"
import { useSimulationPlayer } from "./simulation/composables/useSimulationPlayer"
import { useSimulationCharts } from "./simulation/composables/useSimulationCharts"
import { useOfflineSimulationStore } from "@/stores/offlineSimulation"
import { useOfflineSimulationPlayer } from "./simulation/composables/useOfflineSimulationPlayer"
import type { OfflineSimulationItem } from "@/types"

// 重型组件异步加载
const Simulation3DCanvas = defineAsyncComponent(
  () => import("./simulation/Simulation3DCanvas.vue")
)
const SimulationCharts = defineAsyncComponent(
  () => import("./simulation/SimulationCharts.vue")
)

const router = useRouter()

const goToScenario = () => {
  router.push('/scenario')
}

// ============ Offline Simulation State ============
const offlineStore = useOfflineSimulationStore()
const offlinePlayer = useOfflineSimulationPlayer()
const isOfflineMode = ref(false)
const canvasViewMode = ref<'2d' | '3d'>('2d')

// ============ Online Simulation (Data Composable) ============
const {
  viewMode,
  entityViewMode,
  search,
  entitySearch,
  selectedSimulationId,
  selectedEntityId,
  entityTimeline,
  statistics,
  stageCfg,
  bgImage,
  
  filteredSimulations,
  selectedSimulation,
  filteredEntities,
  bgConfig: _bgConfig, // Reserved for future background config usage
  
  getScenarioName,
  formatTime,
  refreshSimulations,
  fetchStatistics,
  fetchEntities,
  loadBackground,
  selectEntity
} = useSimulationData()

// Derived state for player
const duration = computed(() => selectedSimulation.value?.duration || 86400)

// Player Composable (online)
const {
  currentTime,
  speed,
  isPlaying,
  speedOptions,
  togglePlay,
  stopPlayback,
  onTimeChange,
  stepForward,
  stepBackward,
  fetchFrame
} = useSimulationPlayer(selectedSimulationId, duration)

// Charts Composable
const { chartOption } = useSimulationCharts(statistics)

// ============ Unified Display State (online/offline) ============

// Entities: use offline player entities when in offline mode
const displayEntities = computed(() => {
  if (isOfflineMode.value) {
    return offlinePlayer.currentEntities.value
  }
  return filteredEntities.value
})

// Background image: use offline store when in offline mode
const displayBgImage = computed(() => {
  if (isOfflineMode.value) {
    // For offline mode, bgImage is handled by Simulation3DCanvas via backgroundImage prop
    // For 2D canvas, we still use the online bgImage (could be enhanced later)
    return bgImage.value
  }
  return bgImage.value
})

// Playback state: route to appropriate player
const displayIsPlaying = computed(() => {
  return isOfflineMode.value ? offlinePlayer.isPlaying.value : isPlaying.value
})

const displaySpeed = computed({
  get: () => isOfflineMode.value ? offlinePlayer.playbackSpeed.value : speed.value,
  set: (val) => {
    if (isOfflineMode.value) {
      offlinePlayer.setSpeed(val)
    } else {
      speed.value = val
    }
  }
})

const displaySpeedOptions = computed(() => {
  return isOfflineMode.value ? offlinePlayer.speedOptions : speedOptions
})

const displayCurrentTime = computed({
  get: () => isOfflineMode.value ? offlinePlayer.currentFrameIndex.value : currentTime.value,
  set: (val) => {
    if (isOfflineMode.value) {
      offlinePlayer.seekTo(val)
    } else {
      currentTime.value = val
    }
  }
})

const displayDuration = computed(() => {
  return isOfflineMode.value ? offlinePlayer.totalFrames.value - 1 : duration.value
})

const displayFormatTime = computed(() => {
  if (isOfflineMode.value) {
    return (t: number, isTotal = false) => {
      if (isTotal) {
        return offlinePlayer.lastSimTime.value || `Frame ${t}`
      }
      return offlinePlayer.currentSimTime.value || `Frame ${t}`
    }
  }
  return formatTime
})

// ============ Entity Detail Drawer ============
const entityDetailVisible = ref(false)

const detailEntity = computed<{
  id: string
  position?: { x: number; y: number }
  properties?: Record<string, unknown>
} | null>(() => {
  const id = selectedEntityId.value
  if (!id) return null
  return (displayEntities.value.find((entity) => entity.id === id) as {
    id: string
    position?: { x: number; y: number }
    properties?: Record<string, unknown>
  } | undefined) || null
})

const detailProperties = computed<Record<string, unknown>>(() => {
  return (detailEntity.value?.properties as Record<string, unknown>) || {}
})

function detailValue(primaryKey: string, fallbackKey?: string): unknown {
  if (primaryKey in detailProperties.value) {
    return detailProperties.value[primaryKey]
  }
  if (fallbackKey && fallbackKey in detailProperties.value) {
    return detailProperties.value[fallbackKey]
  }

  if (!detailEntity.value) return undefined
  if (primaryKey === 'fttx') return detailEntity.value.position?.x
  if (primaryKey === 'fttz') return detailEntity.value.position?.y
  if (fallbackKey === 'x') return detailEntity.value.position?.x
  if (fallbackKey === 'y') return detailEntity.value.position?.y

  return undefined
}

function formatText(value: unknown): string {
  const text = String(value ?? '').trim()
  return text ? text : '--'
}

function formatNumber(value: unknown, emptyFallback: string | number = '--'): string {
  if (value === null || value === undefined || value === '') {
    return String(emptyFallback)
  }
  const num = Number(value)
  if (Number.isNaN(num)) {
    return String(emptyFallback)
  }
  return Number.isInteger(num) ? String(num) : num.toFixed(2)
}

function formatFlio(value: unknown): string {
  const flio = String(value ?? '').trim().toUpperCase()
  if (flio === 'A') return '进港'
  if (flio === 'D') return '出港'
  return '--'
}

function formatVip(value: unknown): string {
  const vip = Number(value ?? 0)
  if (!Number.isFinite(vip) || vip <= 0) {
    return '无VIP'
  }
  return `VIP ${vip}`
}

async function handleEntitySelectFromCanvas(id: string) {
  await selectEntity(id)
  entityDetailVisible.value = true
}

// Handle offline simulation selection
async function handleSelectOffline(item: OfflineSimulationItem) {
  // Load trajectory data
  await offlineStore.loadTrajectory(item.id)
  offlinePlayer.loadTrajectory(offlineStore.currentTrajectory)
  
  // Apply canvas size from offline simulation
  stageCfg.width = item.canvasWidth || 1200
  stageCfg.height = item.canvasHeight || 800
  
  // Load background image if available
  if (item.backgroundImage) {
    const img = new Image()
    img.crossOrigin = "anonymous"
    img.onload = () => {
      bgImage.value = img
    }
    img.src = item.backgroundImage
  } else {
    bgImage.value = null
  }
  
  // Switch to offline mode
  isOfflineMode.value = true
  canvasViewMode.value = '2d'
  
  // Clear online selection
  selectedSimulationId.value = null
  selectedEntityId.value = null
}

// Handle online simulation selection
const onSelectSimulation = async (id: string) => {
  // Switch to online mode
  isOfflineMode.value = false
  canvasViewMode.value = '2d'
  
  selectedSimulationId.value = id
  selectedEntityId.value = null
  entityTimeline.value = []
  stopPlayback()
  currentTime.value = 0

  await fetchFrame(0)
  await fetchStatistics()
  await fetchEntities()
  await loadBackground()
}

// Unified playback controls
function handleTogglePlay() {
  if (isOfflineMode.value) {
    offlinePlayer.togglePlay()
  } else {
    togglePlay()
  }
}

function handleStepForward() {
  if (isOfflineMode.value) {
    offlinePlayer.stepForward()
  } else {
    stepForward()
  }
}

function handleStepBackward() {
  if (isOfflineMode.value) {
    offlinePlayer.stepBackward()
  } else {
    stepBackward()
  }
}

function handleTimeChange() {
  if (!isOfflineMode.value) {
    onTimeChange()
  }
  // Offline mode: seekTo already called via displayCurrentTime setter
}

// ============ Lifecycle ============
onMounted(async () => {
  await refreshSimulations()
})
</script>

<style scoped lang="scss">
.page-container {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background: var(--bg-color);
  color: var(--text-color);
}

.sidebar-panel {
  width: 300px;
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  background: var(--panel-bg);
}

.main-canvas {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  background: var(--canvas-bg);
  padding: 12px;
  gap: 12px;
}

.property-panel {
  width: 320px;
  border-left: 1px solid var(--border-color);
  background: var(--panel-bg);
  display: flex;
  flex-direction: column;
}

:deep(.entity-detail-drawer .el-drawer__body) {
  padding: 16px;
  background: var(--panel-bg);
}

.detail-group {
  border: 1px solid var(--border-color);
  border-radius: 10px;
  background: var(--glass-bg);
  padding: 12px;
  margin-bottom: 12px;
}

.detail-group-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--el-color-primary);
  margin-bottom: 8px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px dashed rgba(255, 255, 255, 0.08);

  &:last-child {
    border-bottom: none;
  }

  span {
    font-size: 12px;
    color: var(--text-color-secondary);
  }

  strong {
    font-size: 13px;
    color: var(--text-color);
    margin-left: 12px;
    text-align: right;
    word-break: break-all;
  }
}

.detail-empty {
  color: var(--text-color-secondary);
  text-align: center;
  padding: 24px 0;
}
</style>
