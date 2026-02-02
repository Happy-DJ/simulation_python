<template>
  <div ref="rootRef" class="custom-node" :class="nodeClasses">
    <template v-if="isIconMode">
      <div 
        class="icon-mode-container" 
        :class="iconModeLayoutClass"
        :style="iconModeContainerStyle"
      >
        <!-- Title at top when titlePosition is 'top' -->
        <div 
          v-if="titlePosition === 'top'" 
          class="icon-label icon-label--top" 
          :style="iconLabelStyle"
        >
          {{ properties.name || typeLabel }}
        </div>
        
        <!-- Icon - always centered and prominent -->
        <div class="icon-wrapper" :style="iconWrapperStyle">
          <component :is="iconComponent" />
        </div>
        
        <!-- Title at center/bottom -->
        <div 
          v-if="titlePosition !== 'top'" 
          class="icon-label" 
          :class="{ 'icon-label--bottom': titlePosition === 'bottom' }"
          :style="iconLabelStyle"
        >
          {{ properties.name || typeLabel }}
        </div>
      </div>
      <div class="node-ports">
        <template v-if="type === 'condition_judgment'">
          <div 
            v-for="(output, idx) in outputPorts" 
            :key="output.name"
            class="port output-port multi-output"
            :style="{ top: getOutputPortPosition(idx) }"
            :title="output.label"
          >
            <span class="port-dot"></span>
          </div>
        </template>
        <template v-else>
          <div class="port input-port" title="输入">
            <span class="port-dot"></span>
          </div>
          <div class="port output-port" title="输出">
            <span class="port-dot"></span>
          </div>
        </template>
      </div>
    </template>
    
    <template v-else>
      <div class="node-header" :style="{ background: headerColor }">
        <div class="node-icon">
          <component :is="iconComponent" />
        </div>
        <div class="node-title">{{ properties.name || type }}</div>
        <div class="node-status" v-if="isConnected">
          <span class="status-tag">已连接</span>
        </div>
      </div>
      <div class="node-body">
        <div class="node-type-tag">{{ typeLabel }}</div>
      </div>
      <div class="node-ports">
        <template v-if="type === 'condition_judgment'">
          <div 
            v-for="(output, idx) in outputPorts" 
            :key="output.name"
            class="port output-port multi-output"
            :style="{ top: getOutputPortPosition(idx) }"
            :title="output.label"
          >
            <span class="condition-badge">{{ output.label }}</span>
            <span class="port-dot"></span>
          </div>
        </template>
        <template v-else>
          <div class="port input-port" title="输入">
            <span class="port-dot"></span>
          </div>
          <div class="port output-port" title="输出">
            <span class="port-dot"></span>
          </div>
        </template>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { Collection, Document, Ship, Location, Connection, Delete, DataLine, TrendCharts, Setting, Refresh, Monitor } from "@element-plus/icons-vue"
import { Split } from "lucide-vue-next"
import { useScenarioStore } from '@/stores/scenario'
import type { VueIconComponent } from '@/types'

const STORAGE_KEY = 'scenario-settings'
const SETTINGS_CHANGED_EVENT = 'scenario-settings-changed'

type LogicFlowNodeLike = {
  id?: string
  type?: string
  isSelected?: boolean
  x?: number
  y?: number
  model?: { x?: number; y?: number; setAttributes?: () => void }
  properties?: Record<string, unknown>
  setProperties?: (props: { width: number; height: number }) => void
  setAttributes?: () => void
}

const props = defineProps<{
  node: LogicFlowNodeLike
  graph: unknown
}>()

const scenarioStore = useScenarioStore()

const properties = computed(() => props.node?.properties || {})
const type = computed(() => props.node?.type || '')
const isSelected = computed(() => !!props.node?.isSelected)

// Look up component definition from store for color fallbacks
const componentDef = computed(() => {
  return scenarioStore.components.find((c) => c.id === type.value || c.code === type.value)
})

const displayMode = ref<'card' | 'icon'>('card')

const loadDisplayMode = () => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      const parsed = JSON.parse(stored)
      displayMode.value = parsed.nodeDisplayMode || 'card'
    }
  } catch {
    displayMode.value = 'card'
  }
}

const isIconMode = computed(() => displayMode.value === 'icon')

const nodeClasses = computed(() => ({
  'is-selected': isSelected.value,
  'card-mode': !isIconMode.value,
  'icon-mode': isIconMode.value
}))

const iconMap: Record<string, VueIconComponent> = {
  flight_data_source: Document,
  csv_data_source: DataLine,
  static_data: Document,
  api_call: Connection,
  api_data: Connection,
  data_process: Setting,
  initialization: Setting,
  flight_generator: Ship,
  aircraft_generator: Ship,
  entity_generator: Ship,
  entity_destroyer: Delete,
  entity_update: Setting,
  destroyer: Delete,
  runway_manager: Location,
  stand_manager: Location,
  gate_manager: Location,
  path_follower: Connection,
  pathfinder: Connection,
  path_planning: Connection,
  collision_detection: Monitor,
  state_update: Setting,
  resource_coordinate: Location,
  condition_judgment: Split,
  loop_execution: Refresh,
  custom_logic: Setting,
  statistics_collector: TrendCharts,
  result_writer: Document,
  default: Collection
}

const categoryColors: Record<string, string> = {
  flight_data_source: 'var(--node-color-data-source)',
  csv_data_source: 'var(--node-color-data-source)',
  static_data: 'var(--node-color-data)',
  api_data: 'var(--node-color-data)',
  data_process: 'var(--node-color-data)',
  flight_generator: 'var(--node-color-entity)',
  runway_manager: 'var(--node-color-entity)',
  stand_manager: 'var(--node-color-entity)',
  gate_manager: 'var(--node-color-entity)',
  path_follower: 'var(--node-color-entity)',
  custom_logic: 'var(--node-color-entity)',
  statistics_collector: 'var(--node-color-output)',
  result_writer: 'var(--node-color-output)',
  condition_judgment: 'var(--node-color-flow)',
  default: 'var(--node-color-default)'
}

const typeLabels: Record<string, string> = {
  flight_data_source: '数据源',
  csv_data_source: 'CSV数据',
  static_data: '静态数据',
  api_data: 'API数据',
  data_process: '数据处理',
  flight_generator: '航班生成',
  aircraft_generator: '航空器生成',
  entity_generator: '实体生成',
  resource_coordinate: '资源坐标',
  runway_manager: '跑道管理',
  stand_manager: '机位管理',
  gate_manager: '登机口',
  path_follower: '路径跟随',
  pathfinder: '寻路',
  path_planning: '路径规划',
  condition_judgment: '条件判断',
  loop_execution: '循环执行',
  entity_destroyer: '实体销毁',
  destroyer: '销毁',
  entity_update: '实体更新',
  state_update: '状态更新',
  collision_detection: '碰撞检测',
  custom_logic: '自定义逻辑',
  statistics_collector: '统计收集',
  result_writer: '结果输出',
  initialization: '初始化',
}

const iconComponent = computed(() => iconMap[type.value] || iconMap.default)
const headerColor = computed(() => categoryColors[type.value] || categoryColors.default)
const typeLabel = computed(() => typeLabels[type.value] || type.value)
const isConnected = computed(() => properties.value?.connected === true)

// Title position from component properties (default: 'center')
const titlePosition = computed(() => {
  const pos = properties.value?.titlePosition || componentDef.value?.titlePosition
  if (pos === 'top' || pos === 'bottom') return pos
  return 'center'
})

// Layout class based on title position
const iconModeLayoutClass = computed(() => ({
  'layout-top': titlePosition.value === 'top',
  'layout-center': titlePosition.value === 'center',
  'layout-bottom': titlePosition.value === 'bottom'
}))

const iconModeContainerStyle = computed(() => {
  const rawBgColor = properties.value?.backgroundColor || componentDef.value?.backgroundColor
  const rawIconColor = properties.value?.iconColor || componentDef.value?.iconColor || headerColor.value
  const bgColor = typeof rawBgColor === 'string' ? rawBgColor : undefined
  const iconColor = typeof rawIconColor === 'string' ? rawIconColor : undefined
  if (bgColor) {
    return {
      background: bgColor,
      '--node-glow-color': iconColor || 'var(--primary-color)'
    }
  }
  return {
    background: 'var(--panel-bg-color)',
    borderColor: iconColor,
    '--node-glow-color': iconColor || 'var(--primary-color)'
  }
})

const iconWrapperStyle = computed(() => {
  const rawColor = properties.value?.iconColor || componentDef.value?.iconColor || headerColor.value || 'var(--primary-color)'
  return {
    color: typeof rawColor === 'string' ? rawColor : 'var(--primary-color)'
  }
})

// Label style with titleColor
const iconLabelStyle = computed(() => {
  const rawColor = properties.value?.titleColor || componentDef.value?.titleColor || 'var(--text-color)'
  return {
    color: typeof rawColor === 'string' ? rawColor : 'var(--text-color)'
  }
})

const outputPorts = computed(() => {
  if (type.value !== 'condition_judgment') return []
  const conditions = properties.value?.conditions as Array<{ output?: string; label?: string }> | undefined
  if (!conditions || conditions.length === 0) return []
  const ports = conditions.map((cond, idx) => {
    const rawName = cond?.output || `onCondition_${idx + 1}`
    const name = rawName.startsWith('on') ? rawName : `on${rawName}`
    return {
      name,
      label: cond?.label || `条件 ${idx + 1}`
    }
  })
  return ports
})

const getOutputPortPosition = (idx: number) => {
  const totalPorts = outputPorts.value.length
  if (totalPorts <= 1) return '50%'
  const startPercent = 25
  const endPercent = 75
  const range = endPercent - startPercent
  const step = totalPorts > 1 ? range / (totalPorts - 1) : 0
  return `${startPercent + (step * idx)}%`
}

const rootRef = ref<HTMLElement | null>(null)
const lastWidth = ref(0)
const lastHeight = ref(0)
let resizeObserver: ResizeObserver | null = null

const getMinDimensions = () => {
  if (isIconMode.value) {
    return { minWidth: 80, minHeight: 80 }
  }
  return { minWidth: 220, minHeight: 100 }
}

const updateNodeSize = () => {
  const el = rootRef.value
  if (!el || !props.node) return
  if (!el.isConnected) return
  const nodeX = Number(props.node?.x ?? props.node?.model?.x)
  const nodeY = Number(props.node?.y ?? props.node?.model?.y)
  if (!Number.isFinite(nodeX) || !Number.isFinite(nodeY)) return
  const rect = el.getBoundingClientRect()
  const { minWidth, minHeight } = getMinDimensions()
  const width = Math.max(minWidth, Math.round(rect.width))
  const height = Math.max(minHeight, Math.round(Math.max(rect.height, el.scrollHeight)))
  if (!Number.isFinite(width) || !Number.isFinite(height)) return
  if (width <= 0 || height <= 0) return
  if (width === lastWidth.value && height === lastHeight.value) return
  lastWidth.value = width
  lastHeight.value = height

  if (typeof props.node.setProperties === 'function') {
    props.node.setProperties({ width, height })
  }
  if (typeof props.node?.setAttributes === 'function') {
    props.node.setAttributes()
  } else if (props.node?.model && typeof props.node.model?.setAttributes === 'function') {
    props.node.model.setAttributes()
  }
}

const handleStorageChange = (e: StorageEvent) => {
  if (e.key === STORAGE_KEY) {
    loadDisplayMode()
    nextTick(() => {
      lastWidth.value = 0
      lastHeight.value = 0
      updateNodeSize()
    })
  }
}

const handleSettingsChanged = (e: Event) => {
  const customEvent = e as CustomEvent<{ nodeDisplayMode: 'card' | 'icon' }>
  if (customEvent.detail?.nodeDisplayMode) {
    displayMode.value = customEvent.detail.nodeDisplayMode
  }
}

onMounted(() => {
  loadDisplayMode()
  window.addEventListener('storage', handleStorageChange)
  window.addEventListener(SETTINGS_CHANGED_EVENT, handleSettingsChanged)
  
  nextTick(() => {
    updateNodeSize()
    if (!rootRef.value) return
    resizeObserver = new ResizeObserver(() => {
      updateNodeSize()
    })
    resizeObserver.observe(rootRef.value)
  })
})

onUnmounted(() => {
  window.removeEventListener('storage', handleStorageChange)
  window.removeEventListener(SETTINGS_CHANGED_EVENT, handleSettingsChanged)
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<style scoped>
.custom-node {
  position: relative;
  box-sizing: border-box;
  transition: all 0.2s ease;
}

.custom-node.card-mode {
  width: 100%;
  min-height: 100px;
  min-width: 220px;
  height: 100%;
  padding: 12px;
  background: var(--panel-bg-color);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  box-shadow: 0 4px 16px var(--shadow-color);
  display: flex;
  flex-direction: column;
  overflow: visible;
}

.custom-node.icon-mode {
  width: 80px;
  height: 80px;
  min-width: 80px;
  min-height: 80px;
  padding: 0;
  background: transparent;
  border: none;
  box-shadow: none;
}

.custom-node.is-selected.card-mode {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 2px var(--primary-glow), 0 8px 24px var(--shadow-color);
}

.custom-node.card-mode:hover {
  border-color: var(--primary-color);
  background: var(--card-bg);
  box-shadow:
    0 0 0 1px var(--primary-color),
    0 0 12px color-mix(in srgb, var(--primary-color) 40%, transparent),
    0 4px 16px var(--shadow-color);
}

.icon-mode-container {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 14px;
  padding: 6px;
  gap: 2px;
  border: 2px solid var(--border-color);
  background: var(--panel-bg-color);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
  --node-glow-color: var(--primary-color);
}

/* Layout variations based on titlePosition */
.icon-mode-container.layout-top {
  justify-content: flex-start;
  padding-top: 6px;
}

.icon-mode-container.layout-center {
  justify-content: center;
}

.icon-mode-container.layout-bottom {
  justify-content: space-between;
  padding-bottom: 4px;
}

.custom-node.icon-mode:hover .icon-mode-container {
  border-color: var(--node-glow-color);
  box-shadow: 
    0 0 0 1px var(--node-glow-color),
    0 0 12px color-mix(in srgb, var(--node-glow-color) 50%, transparent),
    0 0 24px color-mix(in srgb, var(--node-glow-color) 25%, transparent);
}

.custom-node.icon-mode.is-selected .icon-mode-container {
  border-color: var(--node-glow-color);
  box-shadow: 
    0 0 0 2px var(--node-glow-color),
    0 0 16px color-mix(in srgb, var(--node-glow-color) 60%, transparent),
    0 0 32px color-mix(in srgb, var(--node-glow-color) 30%, transparent);
}

.icon-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: transparent;
  color: var(--primary-color);
  flex-shrink: 0;
}

.icon-wrapper :deep(svg) {
  width: 36px;
  height: 36px;
}

/* Label styles */
.icon-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-color);
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 100%;
  line-height: 1.2;
  padding: 0 2px;
}

.icon-label--top {
  margin-bottom: 2px;
}

.icon-label--bottom {
  margin-top: auto;
}

.node-header {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-color);
  border-radius: 4px 4px 0 0;
  margin: -12px -12px 0 -12px;
  width: calc(100% + 24px);
}

.node-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: var(--node-icon-bg);
  border: 1px solid var(--node-icon-border);
  color: var(--primary-color);
  margin-right: 10px;
  font-size: 14px;
}

.node-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-color);
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  letter-spacing: 0.3px;
}

.node-status {
  margin-left: 8px;
}

.status-tag {
  display: inline-block;
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 3px;
  background: var(--success-bg);
  color: var(--success-color);
  border: 1px solid var(--success-border);
  font-weight: 500;
}

.node-body {
  padding: 12px 0 0 0;
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
}

.node-type-tag {
  font-size: 11px;
  color: var(--text-color-secondary);
  background: var(--node-tag-bg);
  padding: 3px 8px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
  font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
  letter-spacing: 0.5px;
}

.condition-badge {
  font-size: 10px;
  color: var(--warning-color);
  background: var(--warning-bg);
  padding: 2px 6px;
  border-radius: 3px;
  border: 1px solid var(--warning-border);
  font-weight: 500;
}

.node-ports {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
}

.port {
  position: absolute;
  width: 12px;
  height: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: auto;
  cursor: crosshair;
}

.input-port {
  left: -6px;
  top: 50%;
  transform: translateY(-50%);
}

.output-port {
  right: -6px;
  top: 50%;
  transform: translateY(-50%);
}

.output-port.multi-output {
  transform: translateY(-50%);
  right: -6px;
}

.port-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--app-bg-color);
  border: 2px solid var(--primary-color);
  transition: all 0.2s;
}

.port:hover .port-dot {
  background: var(--primary-color);
  box-shadow: 0 0 8px var(--primary-color);
  transform: scale(1.2);
}

.output-port.multi-output .condition-badge {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 10px;
  color: var(--warning-color);
  background: var(--warning-bg);
  padding: 2px 6px;
  border-radius: 3px;
  border: 1px solid var(--warning-border);
  font-weight: 500;
  white-space: nowrap;
  pointer-events: none;
}

.custom-node.is-selected .port-dot {
  border-color: var(--primary-color);
  box-shadow: 0 0 6px var(--primary-glow);
}
</style>
