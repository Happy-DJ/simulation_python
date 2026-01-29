import { ref, reactive, shallowRef } from 'vue'
import LogicFlow, { PolylineEdge, PolylineEdgeModel } from '@logicflow/core'
import { register, getTeleport, VueNodeModel } from '@logicflow/vue-node-registry'
import '@logicflow/core/es/index.css'
import CustomNode from '@/components/CustomNode.vue'
import { useScenarioStore } from '@/stores/scenario'
import { buildConditionAnchorOffsets, buildConditionAnchorsFromOffsets, getConditionOutputPorts, useScenarioConditions } from './useScenarioConditions'
import { normalizeHooks, normalizeComponentRefs, sanitizeGraphData } from './utils'

// LogicFlow custom types
interface LfClientPosition {
  x: number
  y: number
}

// Custom Node Model
class CustomNodeModel extends VueNodeModel {
  initNodeData(data: any) {
    super.initNodeData(data)
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    if (Number.isFinite(propWidth) && propWidth > 0) this.width = Math.max(220, propWidth)
    if (Number.isFinite(propHeight) && propHeight > 0) this.height = Math.max(100, propHeight)
    if (!this.width) this.width = 220
    if (!this.height) this.height = 100
    if ((this.type as string) === 'condition_judgment') {
      this.width = Math.max(220, this.width)
      this.height = Math.max(100, this.height)
    }
  }

  getDefaultAnchor() {
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    if ((this.type as string) !== 'condition_judgment') {
      return super.getDefaultAnchor()
    }
    const offsets = buildConditionAnchorOffsets(this.properties as Record<string, any>, this.width, this.height)
    return buildConditionAnchorsFromOffsets(offsets, this.x, this.y)
  }

  setAttributes() {
    super.setAttributes()
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    if (Number.isFinite(propWidth) && propWidth > 0) this.width = Math.max(220, propWidth)
    if (Number.isFinite(propHeight) && propHeight > 0) this.height = Math.max(100, propHeight)
    if ((this.type as string) === 'condition_judgment') {
      const fixedWidth = Number.isFinite(propWidth) && propWidth > 0 ? Math.max(220, propWidth) : Math.max(220, this.width)
      const fixedHeight = Number.isFinite(propHeight) && propHeight > 0 ? Math.max(100, propHeight) : Math.max(100, this.height)
      this.width = fixedWidth
      this.height = fixedHeight
      const offsets = buildConditionAnchorOffsets(this.properties as Record<string, any>, this.width, this.height)
      this.anchorsOffset = offsets
    }
  }
}

// Custom Edge Model
class GlowEdgeModel extends PolylineEdgeModel {
  initEdgeData(data: any) {
    super.initEdgeData(data)
    this.offset = 20
  }

  getEdgeStyle() {
    const style = super.getEdgeStyle()
    style.stroke = '#409eff'
    style.strokeWidth = 2
    return style
  }
}

class GlowEdgeView extends PolylineEdge {}

export const useLogicFlow = (
  options: {
    onNodeClick?: (data: any) => void
    onEdgeClick?: (data: any) => void
    onBlankClick?: () => void
    onEdgeAdd?: (data: any) => void
    onGraphRendered?: (data: any) => void
    onSelectionClear?: () => void
  } = {}
) => {
  const scenarioStore = useScenarioStore()
  const lfContainer = ref<HTMLDivElement | null>(null)
  const lfInstance = shallowRef<LogicFlow | null>(null)
  const flowId = ref<string | undefined>(undefined)
  const flowMode = ref<'init' | 'sim'>('sim')
  const canvasScale = ref(1)
  const cursorPosition = reactive({ x: 0, y: 0 })
  const TeleportContainer = getTeleport()
  
  const { lastConditionOutputs } = useScenarioConditions()

  const cachedFlowData = reactive<{
    initFlow: { nodes: any[]; edges: any[] } | null
    simFlow: { nodes: any[]; edges: any[] } | null
  }>({
    initFlow: null,
    simFlow: null
  })

  const registeredNodeTypes = new Set<string>()

  const registerComponentNodes = () => {
    if (!lfInstance.value) return
    scenarioStore.components.forEach((comp: any) => {
      if (!comp?.id || registeredNodeTypes.has(comp.id)) return
      register({
        type: comp.id,
        component: CustomNode,
        model: CustomNodeModel
      }, lfInstance.value!)
      registeredNodeTypes.add(comp.id)
    })
  }

  const zoom = (factor: number) => {
    if (!lfInstance.value) return
    canvasScale.value = Math.min(Math.max(canvasScale.value * factor, 0.2), 3)
    lfInstance.value.zoom(canvasScale.value)
  }

  const resetZoom = () => {
    if (!lfInstance.value) return
    canvasScale.value = 1
    lfInstance.value.zoom(1)
  }

  const initLogicFlow = () => {
    if (!lfContainer.value) return
    const lf = new LogicFlow({
      container: lfContainer.value,
      grid: {
        size: 20,
        visible: true,
        type: 'dot',
        config: {
          color: 'rgba(100, 116, 139, 0.5)',
          thickness: 2
        }
      },
      background: {
        backgroundColor: '#0f172a'
      },
      edgeType: 'glow-edge'
    })

    const theme: any = {
      fill: '#e2e8f0',
      fontSize: 12,
      fontWeight: 500,
      textWidth: 100, // Explicit width for TS
      background: {
        fill: '#0f172a',
        stroke: '#334155',
        radius: 4,
        height: 18
      }
    }

    lf.setTheme({
      anchorLine: {
        stroke: '#facc15',
        strokeWidth: 2,
        strokeDasharray: '6,4'
      },
      edgeText: theme
    })

    lf.register({
      type: 'glow-edge',
      view: GlowEdgeView,
      model: GlowEdgeModel
    })

    lf.on('graph:rendered', ({ graphModel }) => {
      flowId.value = graphModel.flowId
      options.onGraphRendered?.(graphModel)
    })

    lf.on('node:click', ({ data }) => {
      options.onNodeClick?.(data)
      // Initialize condition outputs cache for condition nodes
      if (data.type === 'condition_judgment') {
        const outputs = getConditionOutputPorts(data.properties || {})
        lastConditionOutputs.value.set(data.id, [...outputs])
      }
    })

    lf.on('edge:click', ({ data }) => {
      options.onEdgeClick?.(data)
    })

    lf.on('edge:add', ({ data }) => {
      options.onEdgeAdd?.(data)
    })

    lf.on('blank:click', () => {
      options.onBlankClick?.()
    })

    lf.on('blank:mousemove', ({ e }: any) => {
      const point = lf.getPointByClient(e.clientX, e.clientY) as any as LfClientPosition
      cursorPosition.x = point.x
      cursorPosition.y = point.y
    })

    lf.clearData()
    lfInstance.value = lf
    registerComponentNodes()
  }

  const convertComponentsToLfData = (components: any[]) => {
    const normalizePositionValue = (value: unknown, fallback: number) => {
      const num = typeof value === 'number' ? value : Number(value)
      return Number.isFinite(num) ? num : fallback
    }

    const nodes = (components || []).map((c: any) => {
      const props = c.properties || {}
      normalizeComponentRefs(props, c.type, scenarioStore.components)
      const hooks = normalizeHooks(props.hooks)
      props.hooks = hooks
      
      const position = c.position
      const x = Array.isArray(position)
        ? normalizePositionValue(position[0], 200)
        : normalizePositionValue(position?.x, 200)
      const y = Array.isArray(position)
        ? normalizePositionValue(position[1], 200)
        : normalizePositionValue(position?.y, 200)
      return {
        id: c.id,
        type: c.type,
        x,
        y,
        properties: props
      }
    })

    const edges = (components || []).flatMap((c: any) =>
      (c.connections || []).map((conn: any, i: number) => ({
        id: `${c.id}_edge_${i}`,
        type: 'glow-edge',
        sourceNodeId: c.id,
        targetNodeId: conn.target,
        text: conn.output,
        properties: { outputPort: conn.output, inputPort: conn.input || 'onInput' }
      }))
    )

    return sanitizeGraphData({ nodes, edges })
  }

  const loadScenarioToLf = (scenario: any) => {
    if (!lfInstance.value) return

    // Load initFlow data
    const initFlowComponents = scenario.config?.initFlow || []
    cachedFlowData.initFlow = convertComponentsToLfData(initFlowComponents)

    // Load simFlow data
    const simFlowComponents = scenario.config?.simFlow || scenario.config?.components || []
    cachedFlowData.simFlow = convertComponentsToLfData(simFlowComponents)

    // Render current mode
    const currentData = (flowMode.value === 'init' ? cachedFlowData.initFlow : cachedFlowData.simFlow) as any
    if (currentData) {
       lfInstance.value.render(sanitizeGraphData(currentData))
    } else {
       lfInstance.value.clearData()
    }
  }

  const switchFlowMode = (mode: 'init' | 'sim') => {
    if (mode === flowMode.value || !lfInstance.value) return

    // Save current flow
    const currentData = lfInstance.value.getGraphData() as any
    if (flowMode.value === 'init') {
      cachedFlowData.initFlow = {
        nodes: currentData.nodes || [],
        edges: currentData.edges || []
      }
    } else {
      cachedFlowData.simFlow = {
        nodes: currentData.nodes || [],
        edges: currentData.edges || []
      }
    }

    flowMode.value = mode
    scenarioStore.fetchComponents(mode)

    const targetData = (mode === 'init' ? cachedFlowData.initFlow : cachedFlowData.simFlow) as any
    if (targetData) {
      lfInstance.value.render(sanitizeGraphData(targetData))
    } else {
      lfInstance.value.clearData()
    }

    options.onSelectionClear?.()
  }

  return {
    lfContainer,
    lfInstance,
    flowId,
    flowMode,
    canvasScale,
    cursorPosition,
    cachedFlowData,
    TeleportContainer,
    initLogicFlow,
    registerComponentNodes,
    loadScenarioToLf,
    switchFlowMode,
    zoom,
    resetZoom,
    sanitizeGraphData // Export if needed elsewhere
  }
}
