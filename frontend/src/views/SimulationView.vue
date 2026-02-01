<template>
  <div class="page-container">
    <SimulationSidebar
      :filtered-simulations="filteredSimulations"
      :selected-simulation-id="selectedSimulationId"
      v-model:view-mode="viewMode"
      v-model:search="search"
      :filtered-entities="filteredEntities"
      :selected-entity-id="selectedEntityId"
      v-model:entity-view-mode="entityViewMode"
      v-model:entity-search="entitySearch"
      :get-scenario-name="getScenarioName"
      @select-simulation="onSelectSimulation"
      @select-entity="selectEntity"
      @refresh="refreshSimulations"
      @go-to-scenario="goToScenario"
    />

    <div class="main-canvas">
      <SimulationToolbar
        :is-playing="isPlaying"
        v-model:speed="speed"
        :speed-options="speedOptions"
        v-model:current-time="currentTime"
        :duration="duration"
        :format-time="formatTime"
        @toggle-play="togglePlay"
        @step-forward="stepForward"
        @step-backward="stepBackward"
        @time-change="onTimeChange"
      />

      <SimulationCanvas
        :stage-cfg="stageCfg"
        :bg-image="bgImage"
        :bg-config="bgConfig"
        :filtered-entities="filteredEntities"
      />
    </div>

    <SimulationCharts
      :statistics="statistics"
      :chart-option="chartOption"
      :entity-timeline="entityTimeline"
      :format-time="formatTime"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, provide } from "vue"
import { useRouter } from "vue-router"
import * as echarts from "echarts"
import { ElMessage } from "element-plus"

import SimulationSidebar from "./simulation/SimulationSidebar.vue"
import SimulationToolbar from "./simulation/SimulationToolbar.vue"
import SimulationCanvas from "./simulation/SimulationCanvas.vue"
import SimulationCharts from "./simulation/SimulationCharts.vue"

import { useSimulationData } from "./simulation/composables/useSimulationData"
import { useSimulationPlayer } from "./simulation/composables/useSimulationPlayer"
import { useSimulationCharts } from "./simulation/composables/useSimulationCharts"

// Must preserve provide("echarts", echarts) as per plan
provide("echarts", echarts)

const router = useRouter()

const goToScenario = () => {
  router.push('/scenario')
}

// Data Composable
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
  bgConfig,
  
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

// Player Composable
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

// View Logic
const onSelectSimulation = async (id: string) => {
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

// Lifecycle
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
