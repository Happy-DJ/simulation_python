<template>
  <div class="scenario-page">
    <ScenarioTopNav
      :current-scenario-id="currentScenarioId"
      :sorted-scenarios="sortedScenarios"
      :format-time="formatTime"
      @select-scenario="onSelectScenario"
      @open-create="openCreate"
      @save-scenario="saveScenario"
      @go-prev="$router.push('/image-source')"
      @go-next="$router.push('/simulation')"
      @open-settings="openSettingsDialog"
    />

    <div class="main-content">
      <div class="canvas-area">
        <ScenarioComponentLibrary
          :visible="resourcePanelVisible"
          :components="components"
          v-model:component-search="componentSearch"
          v-model:active-collapse-names="activeCollapseNames"
          :component-categories="componentCategories"
          @toggle="resourcePanelVisible = !resourcePanelVisible"
          @drag-start="onDragStartWithMap"
          @drag-end="onDragEnd"
        />

        <ScenarioCanvas
          ref="scenarioCanvasRef"
          :flow-mode="flowMode"
          :canvas-scale="canvasScale"
          :cursor-position="cursorPosition"
          :flow-id="flowId ?? ''"
          :teleport-component="TeleportContainer"
          @switch-flow="switchFlowMode"
          @zoom="zoom"
          @reset-zoom="resetZoom"
          @node-drop="onDropNodeFromSidebar"
        />
      </div>

      <ScenarioPropertyDrawer
        :visible="showPropertyDrawer"
        :node="selectedNode"
        :edge="selectedEdge"
        v-model:edge-output-port="edgeOutputPort"
        :edge-output-options="cachedEdgeOutputOptions"
        :edge-input-options="cachedEdgeInputOptions"
        :available-data-nodes="cachedAvailableNodes"
        :components="components"
        :is-syncing-edge-ports="isSyncingEdgePorts"
        :is-edge-from-condition="isEdgeFromCondition"
        :condition-edge-label="conditionEdgeLabel"
        :hook-list="hookList"
        @close="closePropertyPanel"
        @update-node="updateNodeData"
        @update-edge="updateEdgeConfig"
        @delete="confirmDeleteSelected"
        @open-code-editor="openCodeEditor"
        @add-condition="addCondition"
        @remove-condition="removeCondition"
        @file-uploaded="onFileUploaded"
      />
    </div>

    <ScenarioDialogs
      v-model:scenario-manager-visible="scenarioManagerVisible"
      v-model:create-dialog="createDialog"
      v-model:scenario-search="scenarioSearch"
      v-model:current-scenario-image-source="currentScenarioImageSource"
      :filtered-scenarios="filteredScenarios"
      :current-scenario="currentScenario"
      :image-sources="imageStore.imageSources"
      :form="form"
      @select-scenario="onSelectScenario"
      @remove-scenario="removeScenario"
      @create-scenario="createScenario"
      @open-create="openCreate"
      @change-image-source="onImageSourceChange"
    />

    <ScenarioCodeEditor
      v-model:visible="codeEditorVisible"
      v-model:code="editingCode"
      v-model:language="editorLanguage"
      :hook="editingHook"
      :target="editingTarget"
      :hook-list="hookList"
      @save="saveCodeEditor"
    />

    <ScenarioSettingsDialog
      v-model:visible="settingsDialogVisible"
      :settings="settings"
      @save="onSaveSettings"
      @reset="resetToDefaults"
    />

    <div ref="dragGhost" class="drag-ghost">
      <div class="ghost-icon">
        <el-icon><component :is="ghostIcon" /></el-icon>
      </div>
      <div class="ghost-text">{{ ghostText }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch, computed, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { useScenarioStore } from '@/stores/scenario'
import { useImageSourceStore } from '@/stores/imageSource'
import type { ComponentItem } from '@/types'
import { useScenarioData } from './scenario/composables/useScenarioData'
import { useLogicFlow } from './scenario/composables/useLogicFlow'
import { useScenarioEditor } from './scenario/composables/useScenarioEditor'
import { useScenarioDnd } from './scenario/composables/useScenarioDnd'
import { useScenarioSettings, type ScenarioSettings } from './scenario/composables/useScenarioSettings'
import { iconMap } from './scenario/composables/icons'

// Components
import ScenarioTopNav from './scenario/ScenarioTopNav.vue'
import ScenarioComponentLibrary from './scenario/ScenarioComponentLibrary.vue'
import ScenarioCanvas from './scenario/ScenarioCanvas.vue'
import ScenarioPropertyDrawer from './scenario/ScenarioPropertyDrawer.vue'
import ScenarioDialogs from './scenario/ScenarioDialogs.vue'
import ScenarioCodeEditor from './scenario/ScenarioCodeEditor.vue'
import ScenarioSettingsDialog from './scenario/ScenarioSettingsDialog.vue'

const scenarioStore = useScenarioStore()
const imageStore = useImageSourceStore()

const {
  settings,
  settingsDialogVisible,
  openSettingsDialog,
  resetToDefaults
} = useScenarioSettings()

// Composables
const {
  currentScenarioId,
  currentScenario,
  currentScenarioImageSource,
  scenarioManagerVisible,
  createDialog,
  form,
  scenarioSearch,
  sortedScenarios,
  filteredScenarios,
  formatTime,
  createScenario,
  removeScenario,
  onImageSourceChange,
  openCreate: openCreateDialog
} = useScenarioData()

const {
  lfContainer,
  lfInstance,
  flowId,
  flowMode,
  canvasScale,
  cursorPosition,
  TeleportContainer,
  initLogicFlow,
  registerComponentNodes,
  loadScenarioToLf,
  switchFlowMode,
  zoom,
  resetZoom,
  applySettings,
  cleanupThemeObserver
} = useLogicFlow({
  onNodeClick: (data) => editor.handleNodeClick(data),
  onEdgeClick: (data) => editor.handleEdgeClick(data),
  onEdgeAdd: (data) => editor.handleEdgeAdd(data),
  onBlankClick: () => editor.closePropertyPanel(),
  onSelectionClear: () => editor.closePropertyPanel()
})

// We need components ref for editor and dnd
const components = computed(() => scenarioStore.components)

const editor = useScenarioEditor(lfInstance, components)
const {
  selectedNode,
  selectedEdge,
  edgeOutputPort,
  cachedEdgeOutputOptions,
  cachedEdgeInputOptions,
  cachedAvailableNodes,
  codeEditorVisible,
  editingHook,
  editingTarget,
  editingCode,
  editorLanguage,
  showPropertyDrawer,
  isEdgeFromCondition,
  conditionEdgeLabel,
  hookList,
  closePropertyPanel,
  updateNodeData,
  updateEdgeConfig,
  confirmDeleteSelected,
  onKeydown,
  openCodeEditor,
  saveCodeEditor,
  onFileUploaded,
  addCondition,
  removeCondition,
  isSyncingEdgePorts
} = editor

const {
  ghostIcon,
  ghostText,
  onDragStart,
  onDropNodeFromSidebar,
  onDragEnd
} = useScenarioDnd(lfInstance, lfContainer, components)

// Component Categories Logic (View Specific)
const activeCollapseNames = ref<string[]>([])
const componentSearch = ref('')
const resourcePanelVisible = ref(true)

const categoryColorMap: Record<string, string> = {
  data: 'rgba(114, 46, 209, 0.2)',
  entity: 'rgba(82, 196, 26, 0.2)',
  algorithm: 'rgba(250, 140, 22, 0.2)',
  flow: 'rgba(24, 144, 255, 0.2)'
}

const categoryLabelMap: Record<string, string> = {
  data: '数据组件',
  entity: '实体组件',
  algorithm: '算法组件',
  flow: '流程组件'
}

const componentCategories = computed(() => {
  const categorySet = new Set(components.value.map((item) => item.categoryId || ''))
  const categories = Array.from(categorySet).filter(Boolean).map((key) => ({
    key,
    label: categoryLabelMap[key] || key,
    color: categoryColorMap[key] || 'rgba(24, 144, 255, 0.2)'
  }))
  return categories.sort((a, b) => a.label.localeCompare(b.label))
})

watch(componentCategories, (categories) => {
  if (activeCollapseNames.value.length === 0) {
    activeCollapseNames.value = categories.map((c) => c.key)
  }
}, { immediate: true })

// Refs
const scenarioCanvasRef = ref<{ container: HTMLDivElement | null } | null>(null)

// Wrappers
const onSelectScenario = (id: string) => {
  const s = scenarioStore.scenarios.find((i) => i.id === id)
  if (s) {
    currentScenario.value = JSON.parse(JSON.stringify(s))
    currentScenarioImageSource.value = s.imageSourceId
    // Reset flow mode to simFlow when switching scenarios
    // Use internal flowMode ref from useLogicFlow
    if (flowMode.value !== 'sim') {
        switchFlowMode('sim')
    }
    
    // Clear cached flow data logic is inside useLogicFlow switchFlowMode or loadScenarioToLf?
    // Actually loadScenarioToLf handles loading. We should call it.
    loadScenarioToLf(currentScenario.value)
    
    currentScenarioId.value = id
    scenarioManagerVisible.value = false
  }
}

const onDragStartWithMap = (evt: DragEvent, comp: ComponentItem) => {
  onDragStart(evt, comp, iconMap)
}

const openCreate = () => {
  openCreateDialog()
  // scenarioManagerVisible.value = false // Optional?
}

const saveScenario = async () => {
  if (!currentScenario.value || !lfInstance.value) return

  try {
    // 1. 获取 LogicFlow 图数据
    const graphData = lfInstance.value.getGraphData() as { nodes: Array<{ id: string; type: string; x: number; y: number; properties?: Record<string, unknown> }>; edges: Array<{ sourceNodeId: string; targetNodeId: string; text?: string; properties?: { outputPort?: string; inputPort?: string } }> }

    // 2. 将 edges 按 sourceNodeId 分组，转换为 connections
    const edgesBySource = new Map<string, Array<{ sourceNodeId: string; targetNodeId: string; text?: string; properties?: { outputPort?: string; inputPort?: string } }>>()
    for (const edge of graphData.edges || []) {
      const edgeData = edge as { sourceNodeId: string; targetNodeId: string; text?: string; properties?: { outputPort?: string; inputPort?: string } }
      const sourceId = edgeData.sourceNodeId
      if (!edgesBySource.has(sourceId)) {
        edgesBySource.set(sourceId, [])
      }
      edgesBySource.get(sourceId)!.push(edgeData)
    }

    // 3. 转换 nodes 为 ScenarioComponent 格式
    const scenarioComponents = (graphData.nodes || []).map((node) => {
      const nodeData = node as { id: string; type: string; x: number; y: number; properties?: Record<string, unknown> }
      // 获取该节点的所有出边，转换为 connections
      const nodeEdges = edgesBySource.get(nodeData.id) || []
      const connections = nodeEdges.map((edge) => ({
        output: edge.properties?.outputPort || edge.text || '',
        target: edge.targetNodeId,
        input: edge.properties?.inputPort || 'onInput'
      }))

      return {
        id: nodeData.id,
        type: nodeData.type,
        name: (nodeData.properties?.name as string | undefined) || nodeData.type,
        position: { x: nodeData.x, y: nodeData.y },
        properties: nodeData.properties || {},
        connections
      }
    })

    // 4. 构建更新 payload，根据当前 flowMode 决定更新哪个流程
    const flowKey = flowMode.value === 'init' ? 'initFlow' : 'simFlow'
    const payload = {
      config: {
        ...currentScenario.value.config,
        [flowKey]: scenarioComponents
      }
    }

    // 5. 调用 store 更新场景
    await scenarioStore.updateScenario(currentScenario.value.id, payload)

    // 6. 同步更新本地 currentScenario
    currentScenario.value.config[flowKey] = scenarioComponents

    ElMessage.success('场景保存成功')
  } catch (error) {
    console.error('保存场景失败:', error)
    ElMessage.error('场景保存失败')
  }
}

const SETTINGS_CHANGED_EVENT = 'scenario-settings-changed'
const STORAGE_KEY = 'scenario-settings'

const onSaveSettings = (newSettings: ScenarioSettings) => {
  Object.assign(settings, newSettings)
  
  localStorage.setItem(STORAGE_KEY, JSON.stringify(newSettings))
  
  applySettings(newSettings)
  
  nextTick(() => {
    window.dispatchEvent(new CustomEvent(SETTINGS_CHANGED_EVENT, { 
      detail: { nodeDisplayMode: newSettings.nodeDisplayMode } 
    }))
  })
}

// Lifecycle
const initData = async () => {
  await Promise.all([
    scenarioStore.fetchScenarios(),
    scenarioStore.fetchComponents(flowMode.value),
    imageStore.fetchImageSources()
  ])
  registerComponentNodes()
  if (scenarioStore.scenarios.length > 0) {
    onSelectScenario(scenarioStore.scenarios[0].id)
  }
}

onMounted(() => {
  if (scenarioCanvasRef.value) {
    lfContainer.value = scenarioCanvasRef.value.container
  }
  initLogicFlow()
  initData()
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  cleanupThemeObserver()
})
</script>

<style scoped lang="scss">
.scenario-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--app-bg-color);
  color: var(--text-color);
}

.main-content {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  position: relative;
}

.canvas-area {
  flex: 1;
  position: relative;
  height: 100%;
  min-height: 0;
  background: var(--canvas-bg);
  overflow: hidden;
}

.drag-ghost {
  position: absolute;
  top: -9999px;
  left: -9999px;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--primary-color);
  padding: 12px 16px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--text-color);
  z-index: 1000;
  box-shadow: 0 8px 24px var(--primary-glow);
}
</style>
