<template>
  <div class="page-container">
    <div class="sidebar-panel">
      <div class="panel-header">
        <span>仿真列表</span>
        <div class="header-controls">
          <el-button-group size="small" style="margin-right: 8px">
            <el-button :class="{ 'is-active': viewMode === 'list' }" @click="viewMode = 'list'" icon>
              <el-icon><Menu /></el-icon>
            </el-button>
            <el-button :class="{ 'is-active': viewMode === 'card' }" @click="viewMode = 'card'" icon>
              <el-icon><Grid /></el-icon>
            </el-button>
          </el-button-group>
          <el-button type="primary" size="small" @click="refreshSimulations">刷新</el-button>
        </div>
      </div>
      <div class="panel-content">
        <el-input v-model="search" placeholder="搜索仿真" size="small" clearable />
        <el-divider />
        <el-scrollbar height="240px">
          <el-empty v-if="filteredSimulations.length === 0" description="暂无仿真" />

          <el-menu
            v-if="viewMode === 'list'"
            :default-active="selectedSimulationId || ''"
            @select="selectSimulation"
            class="cyber-list-menu"
          >
            <el-menu-item v-for="s in filteredSimulations" :key="s.id" :index="s.id">
              <div class="menu-item-content">
                <div class="menu-title">{{ getScenarioName(s.scenarioId) }}</div>
                <div class="menu-meta">{{ s.status }} · {{ s.progress }}%</div>
              </div>
            </el-menu-item>
          </el-menu>

          <div v-else class="view-mode-card">
            <div
              v-for="s in filteredSimulations"
              :key="s.id"
              class="list-card-item"
              :class="{ active: selectedSimulationId === s.id }"
              @click="selectSimulation(s.id)"
            >
              <div class="card-row">
                <div class="card-title" :title="getScenarioName(s.scenarioId)">{{ getScenarioName(s.scenarioId) }}</div>
              </div>
              <div class="card-row card-actions">
                <span class="card-meta">{{ s.status }} · {{ s.progress }}%</span>
              </div>
            </div>
          </div>
        </el-scrollbar>
      </div>

      <div class="panel-header" style="margin-top: 8px;">
        <span>实体列表</span>
        <div class="header-controls">
          <el-button-group size="small">
            <el-button :class="{ 'is-active': entityViewMode === 'list' }" @click="entityViewMode = 'list'" icon>
              <el-icon><Menu /></el-icon>
            </el-button>
            <el-button :class="{ 'is-active': entityViewMode === 'card' }" @click="entityViewMode = 'card'" icon>
              <el-icon><Grid /></el-icon>
            </el-button>
          </el-button-group>
        </div>
      </div>
      <div class="panel-content">
        <el-input v-model="entitySearch" placeholder="搜索实体" size="small" clearable />
        <el-divider />
        <el-scrollbar height="calc(100vh - 520px)">
          <el-empty v-if="filteredEntities.length === 0" description="暂无实体" />

          <el-menu
            v-if="entityViewMode === 'list'"
            :default-active="selectedEntityId || ''"
            @select="selectEntity"
            class="cyber-list-menu"
          >
            <el-menu-item v-for="e in filteredEntities" :key="e.id" :index="e.id">
              <div class="menu-item-content">
                <div class="menu-title">{{ e.id }}</div>
                <div class="menu-meta">{{ e.state }}</div>
              </div>
            </el-menu-item>
          </el-menu>

          <div v-else class="view-mode-card">
            <div
              v-for="e in filteredEntities"
              :key="e.id"
              class="list-card-item"
              :class="{ active: selectedEntityId === e.id }"
              @click="selectEntity(e.id)"
            >
              <div class="card-row">
                <div class="card-title" :title="e.id">{{ e.id }}</div>
              </div>
              <div class="card-row card-actions">
                <span class="card-meta">{{ e.state }}</span>
              </div>
            </div>
          </div>
        </el-scrollbar>
      </div>
    </div>

    <div class="main-canvas">
      <div class="canvas-toolbar">
        <el-button-group>
          <el-button size="small" @click="stepBackward"><el-icon><ArrowLeft /></el-icon></el-button>
          <el-button size="small" @click="togglePlay">
            <el-icon><component :is="isPlaying ? VideoPause : VideoPlay" /></el-icon>
          </el-button>
          <el-button size="small" @click="stepForward"><el-icon><ArrowRight /></el-icon></el-button>
        </el-button-group>
        <el-select v-model="speed" size="small" style="width: 120px; margin-left: 12px;">
          <el-option v-for="s in speedOptions" :key="s" :label="`${s}x`" :value="s" />
        </el-select>
        <div class="time-display">
          <span>{{ formatTime(currentTime) }}</span>
          <span class="divider">/</span>
          <span>{{ formatTime(duration) }}</span>
        </div>
      </div>

      <div class="timeline-bar">
        <el-slider
          v-model="currentTime"
          :min="0"
          :max="duration"
          :step="1"
          @change="onTimeChange"
        />
      </div>

      <div class="konva-wrap">
        <v-stage :config="stageCfg">
          <v-layer>
            <v-image v-if="bgImage" :config="bgConfig" />
            <template v-for="e in filteredEntities" :key="e.id">
              <v-circle :config="entityCircleConfig(e)" />
              <v-text :config="entityTextConfig(e)" />
            </template>
          </v-layer>
        </v-stage>
      </div>
    </div>

    <div class="property-panel">
      <div class="panel-header">
        <span>统计与详情</span>
      </div>
      <div class="panel-content">
        <div class="stats-grid">
          <div class="stat-item">
            <div class="stat-label">进港</div>
            <div class="stat-value">{{ statistics.totalArrivals ?? 0 }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">离港</div>
            <div class="stat-value">{{ statistics.totalDepartures ?? 0 }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">平均滑行</div>
            <div class="stat-value">{{ statistics.avgTaxiTime ?? 0 }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">峰值实体</div>
            <div class="stat-value">{{ statistics.maxEntities ?? 0 }}</div>
          </div>
        </div>

        <v-chart class="chart" :option="chartOption" autoresize />

        <el-divider />
        <div class="timeline-section">
          <div class="section-title">实体时间线</div>
          <el-empty v-if="entityTimeline.length === 0" description="暂无时间线" />
          <el-scrollbar v-else height="220px">
            <div v-for="(t, idx) in entityTimeline" :key="idx" class="timeline-item">
              <div class="timeline-time">{{ formatTime(t.time) }}</div>
              <div class="timeline-content">
                <div class="timeline-event">{{ t.event }}</div>
                <div class="timeline-state">{{ t.state }}</div>
              </div>
            </div>
          </el-scrollbar>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, provide, ref, watch, reactive } from "vue"
import { ElMessage } from "element-plus"
import {
  Menu,
  Grid,
  VideoPlay,
  VideoPause,
  ArrowLeft,
  ArrowRight
} from "@element-plus/icons-vue"
import VChart from "vue-echarts"
import * as echarts from "echarts"
import { useSimulationStore } from "@/stores/simulation"
import { useScenarioStore } from "@/stores/scenario"
import { useImageSourceStore } from "@/stores/imageSource"

provide("echarts", echarts)

const simulationStore = useSimulationStore()
const scenarioStore = useScenarioStore()
const imageSourceStore = useImageSourceStore()

const viewMode = ref<"list" | "card">("list")
const entityViewMode = ref<"list" | "card">("list")
const search = ref("")
const entitySearch = ref("")
const selectedSimulationId = ref<string | null>(null)
const selectedEntityId = ref<string | null>(null)
const currentTime = ref(0)
const speed = ref(1)
const isPlaying = ref(false)
const entityTimeline = ref<any[]>([])
const statistics = ref<any>({})
const timer = ref<number | null>(null)

const stageCfg = reactive({ width: 1200, height: 800, scaleX: 1, scaleY: 1 })
const bgImage = ref<HTMLImageElement | null>(null)

const speedOptions = [1, 5, 10, 20, 30]

const filteredSimulations = computed(() => {
  if (!search.value) return simulationStore.simulations
  return simulationStore.simulations.filter((s) => s.scenarioId.includes(search.value))
})

const duration = computed(() => selectedSimulation.value?.duration || 86400)

const selectedSimulation = computed(() =>
  simulationStore.simulations.find((s) => s.id === selectedSimulationId.value) || null
)

const scenarioMap = computed(() => {
  const map = new Map<string, string>()
  scenarioStore.scenarios.forEach((s) => map.set(s.id, s.name))
  return map
})

const getScenarioName = (scenarioId: string) => scenarioMap.value.get(scenarioId) || scenarioId

const currentFrame = computed(() => simulationStore.currentFrame)
const frameEntities = computed(() => currentFrame.value?.entities || [])

const filteredEntities = computed(() => {
  const list = frameEntities.value
  if (!entitySearch.value) return list
  return list.filter((e: any) => e.id.includes(entitySearch.value))
})

const bgConfig = computed(() => ({
  image: bgImage.value as any,
  width: stageCfg.width,
  height: stageCfg.height,
  opacity: 0.8
}))

const getCssVar = (name: string) => {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

const entityCircleConfig = (e: any) => ({
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  radius: 8,
  fill: getCssVar("--primary-color"),
  stroke: getCssVar("--border-color"),
  strokeWidth: 1,
  shadowColor: getCssVar("--primary-color"),
  shadowBlur: 5
})

const entityTextConfig = (e: any) => ({
  x: (e.position?.x || 0) + 10,
  y: (e.position?.y || 0) - 6,
  text: e.id,
  fontSize: 12,
  fill: getCssVar("--text-color"),
  shadowColor: "black",
  shadowBlur: 2
})

const chartOption = computed(() => {
  const hourly = statistics.value.hourlyStats || []
  const categories = hourly.map((h: any, idx: number) => h.hour ?? idx)
  const arrivals = hourly.map((h: any) => h.arrivals ?? 0)
  const departures = hourly.map((h: any) => h.departures ?? 0)
  const entityCount = hourly.map((h: any) => h.entityCount ?? 0)

  return {
    tooltip: { trigger: "axis", backgroundColor: 'rgba(0,0,0,0.8)', borderColor: '#333', textStyle: { color: '#fff' } },
    legend: { data: ["Arrivals", "Departures", "Entities"], textStyle: { color: '#aaa' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: "category", data: categories, axisLabel: { color: '#aaa' }, axisLine: { lineStyle: { color: '#333' } } },
    yAxis: { type: "value", splitLine: { lineStyle: { color: '#333', type: 'dashed' } }, axisLabel: { color: '#aaa' } },
    series: [
      { name: "Arrivals", type: "line", data: arrivals, smooth: true, itemStyle: { color: '#409eff' } },
      { name: "Departures", type: "line", data: departures, smooth: true, itemStyle: { color: '#e6a23c' } },
      { name: "Entities", type: "line", data: entityCount, smooth: true, itemStyle: { color: '#67c23a' } }
    ],
    backgroundColor: 'transparent'
  }
})

const refreshSimulations = async () => {
  await Promise.all([simulationStore.fetchSimulations(), scenarioStore.fetchScenarios(), imageSourceStore.fetchImageSources()])
}

const selectSimulation = async (id: string) => {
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

const fetchFrame = async (time: number) => {
  if (!selectedSimulationId.value) return
  await simulationStore.getFrame(selectedSimulationId.value, time, speed.value)
}

const fetchEntities = async () => {
  if (!selectedSimulationId.value) return
  await simulationStore.listEntities(selectedSimulationId.value)
}

const fetchStatistics = async () => {
  if (!selectedSimulationId.value) return
  statistics.value = await simulationStore.getStatistics(selectedSimulationId.value)
}

const selectEntity = async (id: string) => {
  selectedEntityId.value = id
  if (!selectedSimulationId.value) return
  const res = await simulationStore.getEntityTimeline(selectedSimulationId.value, id)
  entityTimeline.value = res?.timeline || res?.data || []
}

const loadBackground = async () => {
  const sim = selectedSimulation.value
  if (!sim) return
  const scenario = scenarioStore.scenarios.find((s) => s.id === sim.scenarioId)
  const imageSourceId = scenario?.imageSourceId
  const imageSource = imageSourceStore.imageSources.find((i) => i.id === imageSourceId)

  if (imageSource?.config) {
    stageCfg.width = imageSource.config.width || 1200
    stageCfg.height = imageSource.config.height || 800
  }

  if (imageSource?.backgroundImage) {
    await loadImage(imageSource.backgroundImage)
  } else {
    bgImage.value = null
  }
}

const loadImage = async (url: string) => {
  return new Promise<void>((resolve, reject) => {
    const img = new Image()
    img.crossOrigin = "anonymous"
    img.onload = () => {
      bgImage.value = img
      resolve()
    }
    img.onerror = reject
    img.src = url
  })
}

const togglePlay = () => {
  if (!selectedSimulationId.value) {
    ElMessage.warning("请选择仿真")
    return
  }
  if (isPlaying.value) {
    stopPlayback()
  } else {
    startPlayback()
  }
}

const startPlayback = () => {
  isPlaying.value = true
  stopPlayback()
  timer.value = window.setInterval(async () => {
    if (currentTime.value >= duration.value) {
      stopPlayback()
      return
    }
    currentTime.value = Math.min(currentTime.value + speed.value, duration.value)
    await fetchFrame(currentTime.value)
  }, 1000)
}

const stopPlayback = () => {
  isPlaying.value = false
  if (timer.value) {
    clearInterval(timer.value)
    timer.value = null
  }
}

const onTimeChange = async () => {
  stopPlayback()
  await fetchFrame(currentTime.value)
}

const stepForward = async () => {
  stopPlayback()
  currentTime.value = Math.min(currentTime.value + 1, duration.value)
  await fetchFrame(currentTime.value)
}

const stepBackward = async () => {
  stopPlayback()
  currentTime.value = Math.max(currentTime.value - 1, 0)
  await fetchFrame(currentTime.value)
}

const formatTime = (t: number) => {
  const hours = Math.floor(t / 3600)
  const minutes = Math.floor((t % 3600) / 60)
  const seconds = t % 60
  return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`
}

watch(speed, () => {
  if (isPlaying.value) startPlayback()
})

onMounted(async () => {
  await refreshSimulations()
})

onBeforeUnmount(() => {
  stopPlayback()
})
</script>

<style scoped>
.header-controls {
  display: flex;
  align-items: center;
}

.konva-wrap {
  flex: 1;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  background: var(--canvas-bg);
  backdrop-filter: blur(6px);
  overflow: hidden;
}

.canvas-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.timeline-bar {
  padding: 6px 0 12px 0;
}

.time-display {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-color-secondary);
  font-family: monospace;
}

.time-display .divider {
  opacity: 0.6;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.stat-item {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-left: 2px solid var(--primary-color);
  border-radius: 0;
  background: var(--card-bg);
  transition: all 0.3s;
  clip-path: polygon(0 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%);
}

.stat-item:hover {
  box-shadow: var(--cyber-glow);
  background: var(--hover-bg);
  transform: translateY(-2px);
  border-color: var(--primary-color);
}

.stat-label {
  font-size: 12px;
  color: var(--text-color-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-value {
  font-size: 20px;
  color: var(--primary-color);
  font-weight: 700;
  text-shadow: 0 0 5px rgba(0, 255, 255, 0.3);
  font-family: 'Rajdhani', sans-serif;
  margin-top: 4px;
}

.chart {
  height: 220px;
  width: 100%;
}

.timeline-section {
  margin-top: 8px;
}

.section-title {
  font-size: 13px;
  color: var(--primary-color);
  margin-bottom: 8px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.timeline-item {
  display: flex;
  gap: 10px;
  padding: 8px 4px;
  border-bottom: 1px solid var(--border-color);
  transition: background 0.2s;
}

.timeline-item:hover {
  background: var(--hover-bg);
}

.timeline-time {
  font-size: 12px;
  color: var(--primary-color);
  min-width: 70px;
  font-family: monospace;
}

.timeline-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.timeline-event {
  font-size: 12px;
  color: var(--text-color);
}

.timeline-state {
  font-size: 11px;
  color: var(--text-color-secondary);
}
</style>