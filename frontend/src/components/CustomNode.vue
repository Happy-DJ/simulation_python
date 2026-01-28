<template>
  <div ref="rootRef" class="custom-node-card" :class="{ 'is-selected': isSelected }">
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
      <!-- Show condition count for condition_judgment -->
      <div v-if="type === 'condition_judgment' && conditionCount > 0" class="condition-badge">
        {{ conditionCount }} 条件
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
          <span class="port-label">{{ output.label }}</span>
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
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { Collection, Document, Ship, Location, Connection, Delete, DataLine, TrendCharts, Setting, Refresh, Monitor } from "@element-plus/icons-vue"
import { Split } from "lucide-vue-next"

const props = defineProps<{
  node: any
  graph: any
}>()

const properties = computed(() => props.node?.properties || {})
const type = computed(() => props.node?.type || '')
const isSelected = computed(() => !!props.node?.isSelected)

// Static icon map - defined outside computed for better performance
const iconMap: Record<string, any> = {
  // Data sources
  flight_data_source: Document,
  csv_data_source: DataLine,
  static_data: Document,
  api_call: Connection,
  api_data: Connection,
  data_process: Setting,
  initialization: Setting,
  // Entity components
  flight_generator: Ship,
  aircraft_generator: Ship,
  entity_generator: Ship,
  entity_destroyer: Delete,
  entity_update: Setting,
  destroyer: Delete,
  // Algorithm components
  runway_manager: Location,
  stand_manager: Location,
  gate_manager: Location,
  path_follower: Connection,
  pathfinder: Connection,
  path_planning: Connection,
  collision_detection: Monitor,
  state_update: Setting,
  resource_coordinate: Location,
  // Flow components
  condition_judgment: Split,
  loop_execution: Refresh,
  // Output components
  custom_logic: Setting,
  statistics_collector: TrendCharts,
  result_writer: Document,
  // Default fallback
  default: Collection
}

// Category colors for node headers
const categoryColors: Record<string, string> = {
  flight_data_source: 'rgba(82, 196, 26, 0.25)',
  csv_data_source: 'rgba(82, 196, 26, 0.25)',
  static_data: 'rgba(114, 46, 209, 0.25)',
  api_data: 'rgba(114, 46, 209, 0.25)',
  data_process: 'rgba(114, 46, 209, 0.25)',
  flight_generator: 'rgba(24, 144, 255, 0.25)',
  runway_manager: 'rgba(24, 144, 255, 0.25)',
  stand_manager: 'rgba(24, 144, 255, 0.25)',
  gate_manager: 'rgba(24, 144, 255, 0.25)',
  path_follower: 'rgba(24, 144, 255, 0.25)',
  custom_logic: 'rgba(24, 144, 255, 0.25)',
  statistics_collector: 'rgba(250, 140, 22, 0.25)',
  result_writer: 'rgba(250, 140, 22, 0.25)',
  condition_judgment: 'rgba(250, 173, 20, 0.25)',
  default: 'rgba(24, 144, 255, 0.15)'
}

// Type labels for display - 所有组件类型的中文标签
const typeLabels: Record<string, string> = {
  // 数据源
  flight_data_source: '数据源',
  csv_data_source: 'CSV数据',
  static_data: '静态数据',
  api_data: 'API数据',
  data_process: '数据处理',
  // 生成器
  flight_generator: '航班生成',
  aircraft_generator: '航空器生成',
  entity_generator: '实体生成',
  // 资源
  resource_coordinate: '资源坐标',
  runway_manager: '跑道管理',
  stand_manager: '机位管理',
  gate_manager: '登机口',
  // 移动/寻路
  path_follower: '路径跟随',
  pathfinder: '寻路',
  path_planning: '路径规划',
  // 逻辑
  condition_judgment: '条件判断',
  loop_execution: '循环执行',
  // 生命周期
  entity_destroyer: '实体销毁',
  destroyer: '销毁',
  entity_update: '实体更新',
  state_update: '状态更新',
  // 其他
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

// Condition judgment specific computed properties
const conditionCount = computed(() => {
  if (type.value !== 'condition_judgment') return 0
  return properties.value?.conditions?.length || 0
})

const outputPorts = computed(() => {
  if (type.value !== 'condition_judgment') return []
  const conditions = properties.value?.conditions || []
  if (!conditions.length) return []
  const ports = conditions.map((cond: any, idx: number) => {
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
  // Distribute ports evenly from 25% to 75% of height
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

const updateNodeSize = () => {
  const el = rootRef.value
  if (!el || !props.node) return
  if (!el.isConnected) return
  const nodeX = Number((props.node as any)?.x ?? (props.node as any)?.model?.x)
  const nodeY = Number((props.node as any)?.y ?? (props.node as any)?.model?.y)
  if (!Number.isFinite(nodeX) || !Number.isFinite(nodeY)) return
  const rect = el.getBoundingClientRect()
  const width = Math.max(220, Math.round(rect.width))
  const height = Math.max(100, Math.round(Math.max(rect.height, el.scrollHeight)))
  if (!Number.isFinite(width) || !Number.isFinite(height)) return
  if (width <= 0 || height <= 0) return
  if (width === lastWidth.value && height === lastHeight.value) return
  lastWidth.value = width
  lastHeight.value = height

  if (typeof props.node.setProperties === 'function') {
    props.node.setProperties({ width, height })
  }
  if (typeof (props.node as any).setAttributes === 'function') {
    ;(props.node as any).setAttributes()
  } else if ((props.node as any).model && typeof (props.node as any).model?.setAttributes === 'function') {
    ;(props.node as any).model.setAttributes()
  }
}

onMounted(() => {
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
  resizeObserver?.disconnect()
  resizeObserver = null
})
</script>

<style scoped>
.custom-node-card {
  position: relative;
  width: 100%;
  min-height: 100px;
  min-width: 220px;
  height: 100%;
  padding: 12px;
  background: var(--panel-bg-color, rgba(15, 23, 42, 0.92));
  border: 1px solid var(--border-color, #334155);
  border-radius: 6px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  overflow: visible;
  box-sizing: border-box;
  transition: all 0.2s ease;
}

/* Selected State */
.custom-node-card.is-selected {
  border-color: var(--primary-color, #1890FF);
  box-shadow: 0 0 0 2px rgba(24, 144, 255, 0.3), 0 8px 24px rgba(0, 0, 0, 0.4);
}

.custom-node-card:hover {
  border-color: var(--primary-color, #1890FF);
  background: rgba(30, 41, 59, 0.95);
}

/* Header with category color */
.node-header {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-color, #334155);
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
  background: rgba(24, 144, 255, 0.2);
  border: 1px solid rgba(24, 144, 255, 0.3);
  color: var(--primary-color, #1890FF);
  margin-right: 10px;
  font-size: 14px;
}

.node-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-color, #F1F5F9);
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
  background: rgba(82, 196, 26, 0.2);
  color: #52c41a;
  border: 1px solid rgba(82, 196, 26, 0.4);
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
  color: var(--text-color-secondary, #94A3B8);
  background: rgba(255, 255, 255, 0.05);
  padding: 3px 8px;
  border-radius: 4px;
  border: 1px solid var(--border-color, #334155);
  font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
  letter-spacing: 0.5px;
}

.condition-badge {
  font-size: 10px;
  color: #faad14;
  background: rgba(250, 173, 20, 0.15);
  padding: 2px 6px;
  border-radius: 3px;
  border: 1px solid rgba(250, 173, 20, 0.3);
  font-weight: 500;
}

/* Ports */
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
  background: var(--app-bg-color, #0F172A);
  border: 2px solid var(--primary-color, #1890FF);
  transition: all 0.2s;
}

.port:hover .port-dot {
  background: var(--primary-color, #1890FF);
  box-shadow: 0 0 8px var(--primary-color, #1890FF);
  transform: scale(1.2);
}

/* Port label for multi-output */
.port-label {
  position: absolute;
  right: 16px;
  font-size: 9px;
  color: var(--text-color-secondary, #94A3B8);
  white-space: nowrap;
  background: rgba(15, 23, 42, 0.9);
  padding: 1px 4px;
  border-radius: 2px;
  opacity: 0;
  transition: opacity 0.2s;
  pointer-events: none;
}

.port:hover .port-label {
  opacity: 1;
}

/* Connected state indicator */
.custom-node-card.is-selected .port-dot {
  border-color: var(--primary-color, #1890FF);
  box-shadow: 0 0 6px rgba(24, 144, 255, 0.5);
}
</style>
