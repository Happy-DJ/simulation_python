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
      @select-entity="selectEntity"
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
      />

      <!-- 3D Canvas (offline only, lazy loaded) -->
      <Simulation3DCanvas
        v-else-if="canvasViewMode === '3d' && isOfflineMode"
        :entities="displayEntities"
        :background-image="offlineStore.currentSimulation?.backgroundImage"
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, provide, defineAsyncComponent } from "vue"
import { useRouter } from "vue-router"
import * as echarts from "echarts"

import SimulationSidebar from "./simulation/SimulationSidebar.vue"
import SimulationToolbar from "./simulation/SimulationToolbar.vue"
import SimulationCanvas from "./simulation/SimulationCanvas.vue"
import SimulationCharts from "./simulation/SimulationCharts.vue"

import { useSimulationData } from "./simulation/composables/useSimulationData"
import { useSimulationPlayer } from "./simulation/composables/useSimulationPlayer"
import { useSimulationCharts } from "./simulation/composables/useSimulationCharts"
import { useOfflineSimulationStore } from "@/stores/offlineSimulation"
import { useOfflineSimulationPlayer } from "./simulation/composables/useOfflineSimulationPlayer"
import type { OfflineSimulationItem } from "@/types"

// Lazy load 3D canvas (only when needed)
const Simulation3DCanvas = defineAsyncComponent(
  () => import("./simulation/Simulation3DCanvas.vue")
)

// Must preserve provide("echarts", echarts) as per plan
provide("echarts", echarts)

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

// ============ Event Handlers ============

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
</style>
