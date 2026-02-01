import { ref, reactive, shallowRef } from 'vue'
import LogicFlow, { PolylineEdge, PolylineEdgeModel } from '@logicflow/core'
import { register, getTeleport, VueNodeModel } from '@logicflow/vue-node-registry'
import '@logicflow/core/es/index.css'
import CustomNode from '@/components/CustomNode.vue'
import { useScenarioStore } from '@/stores/scenario'
import { buildConditionAnchorOffsets, buildConditionAnchorsFromOffsets, getConditionOutputPorts, useScenarioConditions } from './useScenarioConditions'
import { normalizeHooks, normalizeComponentRefs, sanitizeGraphData } from './utils'

interface LfClientPosition {
  x: number
  y: number
}

const STORAGE_KEY = 'scenario-settings'

// Custom event name for settings changes (same-tab communication)
export const SETTINGS_CHANGED_EVENT = 'scenario-settings-changed'

const getDisplayMode = (): 'card' | 'icon' => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      const parsed = JSON.parse(stored)
      return parsed.nodeDisplayMode || 'card'
    }
  } catch {
  }
  return 'card'
}

const getMinDimensions = () => {
  const mode = getDisplayMode()
  if (mode === 'icon') {
    return { minWidth: 80, minHeight: 80 }
  }
  return { minWidth: 220, minHeight: 100 }
}

class CustomNodeModel extends VueNodeModel {
  initNodeData(data: any) {
    super.initNodeData(data)
    // 禁用双击编辑节点文本
    this.text.editable = false
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    
    const { minWidth, minHeight } = getMinDimensions()
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    
    if (Number.isFinite(propWidth) && propWidth > 0) {
      this.width = propWidth
    } else {
      this.width = minWidth
    }
    
    if (Number.isFinite(propHeight) && propHeight > 0) {
      this.height = propHeight
    } else {
      this.height = minHeight
    }
    
    if ((this.type as string) === 'condition_judgment') {
      this.width = Math.max(minWidth, this.width)
      this.height = Math.max(minHeight, this.height)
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
    
    const { minWidth, minHeight } = getMinDimensions()
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    
    if (Number.isFinite(propWidth) && propWidth > 0) {
      this.width = propWidth
    } else {
      this.width = minWidth
    }
    
    if (Number.isFinite(propHeight) && propHeight > 0) {
      this.height = propHeight
    } else {
      this.height = minHeight
    }
    
    if ((this.type as string) === 'condition_judgment') {
      this.width = Math.max(minWidth, this.width)
      this.height = Math.max(minHeight, this.height)
      const offsets = buildConditionAnchorOffsets(this.properties as Record<string, any>, this.width, this.height)
      this.anchorsOffset = offsets
    }
  }
}

const getEdgeStrokeWidth = (): number => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      const parsed = JSON.parse(stored)
      return parsed.logicFlow?.edge?.strokeWidth || 2
    }
  } catch {
  }
  return 2
}

class GlowEdgeModel extends PolylineEdgeModel {
  initEdgeData(data: any) {
    super.initEdgeData(data)
    // Dynamic offset based on display mode: smaller for icon mode (80x80 nodes)
    const mode = getDisplayMode()
    this.offset = mode === 'icon' ? 6 : 20
  }

  getEdgeStyle() {
    const style = super.getEdgeStyle()
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim()
    style.stroke = primaryColor || '#1770E5'
    style.strokeWidth = getEdgeStrokeWidth()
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
  
  let themeObserver: MutationObserver | null = null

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
    
    // Get CSS variables from root
    const rootStyles = getComputedStyle(document.documentElement)
    const lfCanvasBg = rootStyles.getPropertyValue('--lf-canvas-bg').trim()
    const lfGridColor = rootStyles.getPropertyValue('--lf-grid-color').trim()
    const lfEdgeTextFill = rootStyles.getPropertyValue('--lf-edge-text-fill').trim()
    const lfEdgeTextBg = rootStyles.getPropertyValue('--lf-edge-text-bg').trim()
    const lfEdgeTextStroke = rootStyles.getPropertyValue('--lf-edge-text-stroke').trim()
    const lfAnchorLine = rootStyles.getPropertyValue('--lf-anchor-line').trim()
    
    const lf = new LogicFlow({
      container: lfContainer.value,
      grid: {
        size: 20,
        visible: true,
        type: 'dot',
        config: {
          color: lfGridColor || 'rgba(77, 163, 255, 0.25)',
          thickness: 2
        }
      },
      background: {
        backgroundColor: lfCanvasBg || '#111d32'
      },
      edgeType: 'glow-edge'
    })

    const theme: any = {
      fill: lfEdgeTextFill || '#e2e8f0',
      fontSize: 12,
      fontWeight: 500,
      textWidth: 100, // Explicit width for TS
      background: {
        fill: lfEdgeTextBg || '#111d32',
        stroke: lfEdgeTextStroke || '#3d5a80',
        radius: 4,
        height: 18
      }
    }

    lf.setTheme({
      anchorLine: {
        stroke: lfAnchorLine || '#facc15',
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

    // 手动设置网格样式，确保初始化时正确显示
    requestAnimationFrame(() => {
      const gridElement = lfContainer.value?.querySelector('.lf-grid') as HTMLElement
      if (gridElement) {
        const gridColor = lfGridColor || 'rgba(77, 163, 255, 0.25)'
        gridElement.style.backgroundImage = `radial-gradient(circle, ${gridColor} 1px, transparent 1px)`
        gridElement.style.backgroundSize = '20px 20px'
      }
    })

    setupThemeObserver()
  }

  const updateCanvasTheme = () => {
    if (!lfInstance.value || !lfContainer.value) return
    const lf = lfInstance.value

    requestAnimationFrame(() => {
      const rootStyles = getComputedStyle(document.documentElement)
      const lfCanvasBg = rootStyles.getPropertyValue('--lf-canvas-bg').trim() || '#111d32'
      const lfGridColor = rootStyles.getPropertyValue('--lf-grid-color').trim() || 'rgba(77, 163, 255, 0.25)'
      const lfEdgeTextFill = rootStyles.getPropertyValue('--lf-edge-text-fill').trim() || '#e2e8f0'
      const lfEdgeTextBg = rootStyles.getPropertyValue('--lf-edge-text-bg').trim() || '#111d32'
      const lfEdgeTextStroke = rootStyles.getPropertyValue('--lf-edge-text-stroke').trim() || '#3d5a80'
      const lfAnchorLine = rootStyles.getPropertyValue('--lf-anchor-line').trim() || '#facc15'
      const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'
      
      const gridOptions = lf.graphModel.gridOptions
      const gridSize = gridOptions?.size || 20
      const gridType = gridOptions?.type || 'dot'
      const gridVisible = gridOptions?.visible !== false
      
      lf.setTheme({
        background: { backgroundColor: lfCanvasBg },
        grid: { size: gridSize, visible: gridVisible },
        anchorLine: { stroke: lfAnchorLine, strokeWidth: 2, strokeDasharray: '6,4' },
        edgeText: {
          fill: lfEdgeTextFill,
          fontSize: 12,
          fontWeight: 500,
          textWidth: 100,
          background: { fill: lfEdgeTextBg, stroke: lfEdgeTextStroke, radius: 4, height: 18 }
        } as any,
        polyline: { stroke: primaryColor }
      })
      
      const bgElement = lfContainer.value?.querySelector('.lf-background') as HTMLElement
      if (bgElement) {
        bgElement.style.backgroundColor = lfCanvasBg
      }
      
      const gridElement = lfContainer.value?.querySelector('.lf-grid') as HTMLElement
      if (gridElement) {
        if (!gridVisible) {
          gridElement.style.backgroundImage = 'none'
        } else if (gridType === 'mesh') {
          gridElement.style.backgroundImage = `linear-gradient(${lfGridColor} 1px, transparent 1px), linear-gradient(90deg, ${lfGridColor} 1px, transparent 1px)`
          gridElement.style.backgroundSize = `${gridSize}px ${gridSize}px`
        } else {
          gridElement.style.backgroundImage = `radial-gradient(circle, ${lfGridColor} 1px, transparent 1px)`
          gridElement.style.backgroundSize = `${gridSize}px ${gridSize}px`
        }
      }
      
      if (lf.graphModel.gridOptions?.config) {
        lf.graphModel.gridOptions.config.color = lfGridColor
      }
      
      refreshCanvas()
    })
  }

  const setupThemeObserver = () => {
    if (themeObserver) {
      themeObserver.disconnect()
    }
    
    themeObserver = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        if (mutation.type === 'attributes' && mutation.attributeName === 'class') {
          updateCanvasTheme()
          break
        }
      }
    })
    
    themeObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['class']
    })
  }

  const cleanupThemeObserver = () => {
    if (themeObserver) {
      themeObserver.disconnect()
      themeObserver = null
    }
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

  const refreshCanvas = () => {
    if (!lfInstance.value) return
    const currentData = lfInstance.value.getGraphData() as any
    if (currentData) {
      lfInstance.value.render(sanitizeGraphData(currentData))
    }
  }

  const applySettings = (settings: {
    nodeDisplayMode?: 'card' | 'icon'
    logicFlow: {
      grid: { size: number; visible: boolean; type: 'dot' | 'mesh' }
      edge: { strokeWidth: number }
    }
  }) => {
    if (!lfInstance.value || !lfContainer.value) return
    const lf = lfInstance.value

    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim()
    const lfGridColor = rootStyles.getPropertyValue('--lf-grid-color').trim()

    lf.graphModel.gridSize = settings.logicFlow.grid.size

    const gridOptions = lf.graphModel.gridOptions || {}
    gridOptions.visible = settings.logicFlow.grid.visible
    gridOptions.type = settings.logicFlow.grid.type
    gridOptions.size = settings.logicFlow.grid.size
    if (!gridOptions.config) {
      gridOptions.config = {}
    }
    gridOptions.config.color = lfGridColor || 'rgba(100, 116, 139, 0.5)'
    lf.graphModel.gridOptions = gridOptions

    const gridElement = lfContainer.value.querySelector('.lf-grid') as HTMLElement
    if (gridElement) {
      const gridSize = settings.logicFlow.grid.size
      const gridColor = lfGridColor || 'rgba(100, 116, 139, 0.5)'
      
      if (!settings.logicFlow.grid.visible) {
        gridElement.style.backgroundImage = 'none'
      } else if (settings.logicFlow.grid.type === 'mesh') {
        gridElement.style.backgroundImage = `
          linear-gradient(${gridColor} 1px, transparent 1px),
          linear-gradient(90deg, ${gridColor} 1px, transparent 1px)
        `
        gridElement.style.backgroundSize = `${gridSize}px ${gridSize}px`
      } else {
        gridElement.style.backgroundImage = `radial-gradient(circle, ${gridColor} 1px, transparent 1px)`
        gridElement.style.backgroundSize = `${gridSize}px ${gridSize}px`
      }
    }

    lf.setTheme({
      polyline: {
        stroke: primaryColor || '#1770E5',
        strokeWidth: settings.logicFlow.edge.strokeWidth
      }
    })

    if (settings.nodeDisplayMode) {
      const { minWidth, minHeight } = settings.nodeDisplayMode === 'icon' 
        ? { minWidth: 80, minHeight: 80 } 
        : { minWidth: 220, minHeight: 100 }
      
      const newOffset = settings.nodeDisplayMode === 'icon' ? 6 : 20
      
      const graphData = lf.getGraphData() as any
      
      if (graphData.nodes) {
        graphData.nodes.forEach((node: any) => {
          if (!node.properties) node.properties = {}
          node.properties.width = minWidth
          node.properties.height = minHeight
        })
      }
      
      lf.render(sanitizeGraphData(graphData))
      
      const edges = lf.graphModel.edges
      edges.forEach((edgeModel: any) => {
        if (edgeModel.offset !== undefined) {
          edgeModel.offset = newOffset
        }
        
        const sourceNode = lf.graphModel.getNodeModelById(edgeModel.sourceNodeId)
        const targetNode = lf.graphModel.getNodeModelById(edgeModel.targetNodeId)
        
        if (sourceNode && targetNode) {
          const sourceAnchors = sourceNode.anchors || []
          const targetAnchors = targetNode.anchors || []
          
          const sourceAnchor = sourceAnchors.find((a: any) => a.id === edgeModel.sourceAnchorId) 
            || sourceAnchors.find((a: any) => a.type === 'right')
            || sourceAnchors[sourceAnchors.length - 1]
          const targetAnchor = targetAnchors.find((a: any) => a.id === edgeModel.targetAnchorId)
            || targetAnchors.find((a: any) => a.type === 'left')
            || targetAnchors[0]
          
          if (sourceAnchor && typeof edgeModel.updateStartPoint === 'function') {
            edgeModel.updateStartPoint({ x: sourceAnchor.x, y: sourceAnchor.y })
          }
          if (targetAnchor && typeof edgeModel.updateEndPoint === 'function') {
            edgeModel.updateEndPoint({ x: targetAnchor.x, y: targetAnchor.y })
          }
        }
      })
    } else {
      lf.resize()
    }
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
    refreshCanvas,
    applySettings,
    sanitizeGraphData,
    cleanupThemeObserver,
    updateCanvasTheme
  }
}
