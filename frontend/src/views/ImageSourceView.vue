<template>
  <div class="image-source-page">
    <!-- Top Navigation -->
    <ImageSourceTopNav
      :current-source-id="currentSourceId"
      :sorted-sources="sortedSources"
      :format-time="formatTime"
      @select-source="selectSource"
      @open-create="createDialog = true"
      @save-source="handleSaveSource"
    />

    <!-- Main Content -->
    <div class="main-content">
      <div class="canvas-area">
        <!-- Resource Panel -->
        <ImageSourceResourcePanel
          :runway-resources="runwayResources"
          :terminal-resources="terminalResources"
          v-model:active-collapse-names="activeCollapseNames"
          v-model:resource-panel-visible="resourcePanelVisible"
          @drag-start="onDragStart"
          @drag-end="onPanelDragEnd"
        />

        <!-- Canvas -->
        <ImageSourceCanvas
          ref="canvasRef"
          :stage-cfg="stageCfg"
          :bg-image="bgImage"
          :resources="resources"
          :paths="paths"
          :selected-path-id="selectedPathId"
          :selected-point-index="selectedPointIndex"
          :selected-point="selectedPoint"
          :selected-res="selectedRes"
          :draw-mode="drawMode"
          :preview-line-config="previewLineConfig"
          :preview-resource="previewResource"
          :is-panning="isPanning"
          :is-pan-ready="isPanReady"
          :hovering-point-index="hoveringPointIndex"
          :set-resource-ref="setResRef"
          :transformer-bound-box-func="transformerBoundBoxFunc"
          @drag-over="onDragOver"
          @drag-leave="onDragLeave"
          @drop="onDrop"
          @wheel="onWheel"
          @stage-mouse-down="onStagePointerDown"
          @stage-mouse-move="onStagePointerMove"
          @stage-mouse-up="onStagePointerUp"
          @stage-double-click="onStageDoubleClick"
          @path-click="onPathLineClick"
          @point-mouse-down="selectPoint"
          @point-drag-end="onPointDragEnd"
          @point-hover="(idx) => hoveringPointIndex = idx"
          @point-click="selectPoint"
          @handle-drag="onHandleDrag"
          @select-res="handleSelectRes"
          @drag-end="onDragEnd"
          @transform-end="onTransformEnd"
        />

        <!-- Toolbar -->
        <ImageSourceToolbar
          :draw-mode="drawMode"
          :stage-scale="stageCfg.scaleX"
          @set-draw-mode="setDrawMode"
          @start-path-drawing="startPathDrawing"
          @finish-path="finishPath"
          @zoom="zoom"
          @reset-zoom="resetZoom"
          @trigger-upload="triggerUpload"
        />
      </div>
    </div>

    <!-- Property Drawer -->
    <ImageSourcePropertyDrawer
      v-model:visible="showPropertyDrawer"
      :selected-res="selectedRes"
      :selected-path="selectedPath"
      :selected-point="selectedPoint"
      :selected-point-index="selectedPointIndex"
      :stage-cfg="stageCfg"
      :existing-tags="existingTags"
      :point-type="pointTypeComputed"
      :is-endpoint="isEndpoint"
      @update:point-type="(val) => pointTypeComputed = val"
      @remove-selected-point="removeSelectedPoint"
      @delete-selected-path="deleteSelectedPath"
      @continue-path-drawing="continuePathDrawing"
      @delete-res="deleteRes"
      @trigger-runway-bg-upload="triggerRunwayBgUpload"
      @clear-runway-bg-image="clearRunwayBgImage"
    />

    <!-- Dialogs -->
    <ImageSourceDialogs
      v-model:create-dialog="createDialog"
      :form="createForm"
      @create-source="handleCreateSource"
    />

    <!-- File Inputs -->
    <ImageSourceFileInputs
      ref="fileInputsRef"
      @file-selected="onFile"
      @runway-bg-selected="onRunwayBgFile"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue'
import { useImageSourceData } from './image-source/composables/useImageSourceData'
import { useKonvaStage } from './image-source/composables/useKonvaStage'
import { useResourceDnd } from './image-source/composables/useResourceDnd'
import { usePathEditor } from './image-source/composables/usePathEditor'
import type { ResourceItem } from '@/types'

// Components
import ImageSourceTopNav from './image-source/ImageSourceTopNav.vue'
import ImageSourceResourcePanel from './image-source/ImageSourceResourcePanel.vue'
import ImageSourceCanvas from './image-source/ImageSourceCanvas.vue'
import ImageSourceToolbar from './image-source/ImageSourceToolbar.vue'
import ImageSourcePropertyDrawer from './image-source/ImageSourcePropertyDrawer.vue'
import ImageSourceDialogs from './image-source/ImageSourceDialogs.vue'
import ImageSourceFileInputs from './image-source/ImageSourceFileInputs.vue'

// Refs for child components
const canvasRef = ref()
const fileInputsRef = ref()

// 1. Data & State
const { 
  currentSource, 
  currentSourceId, 
  sortedSources, 
  formatTime, 
  initData, 
  createSource, 
  saveSource,
  store
} = useImageSourceData()

// 2. Konva Stage
const {
  stageCfg,
  stageRef,
  konvaWrap,
  bgImage,
  isPanning,
  isPanReady,
  lastPanPosition,
  loadBg,
  updateStageSize,
  zoom,
  resetZoom,
  onWheel,
  getStagePointerWorld,
  updatePanPosition,
  transformerBoundBoxFunc
} = useKonvaStage()

// 3. Resource D&D
const {
  resources,
  selectedRes,
  runwayResources,
  terminalResources,
  previewResource,
  onDragStart,
  onPanelDragEnd,
  onDragOver,
  onDrop,
  onDragLeave,
  setResRef,
  selectRes,
  deleteRes,
  onTransformEnd,
  onDragEnd,
  transformerRef
} = useResourceDnd(stageRef)

// 4. Path Editor
const {
  paths,
  selectedPath,
  selectedPathId,
  selectedPoint,
  selectedPointIndex,
  drawMode,
  hoveringPointIndex,
  lastPointer,
  previewLineConfig,
  startPathDrawing,
  finishPath,
  onPathLineClick,
  selectPoint,
  deleteSelectedPath,
  onPointDragEnd,
  onHandleDrag,
  togglePointType,
  removeSelectedPoint,
  setDrawMode,
  createPath,
  insertPointAtCursor,
  continuePathDrawing
} = usePathEditor(stageCfg)

// UI State
const resourcePanelVisible = ref(true)
const activeCollapseNames = ref(['facilities', 'terminal'])
const createDialog = ref(false)
const createForm = reactive({ name: '', description: '' })

// Computed for property drawer visibility
const showPropertyDrawer = computed({
  get: () => !!(selectedRes.value || selectedPath.value || selectedPoint.value),
  set: (val) => {
    if (!val) {
      selectedRes.value = null
      selectedPathId.value = null
      selectedPointIndex.value = null
    }
  }
})

// Point type computed for UI
const pointTypeComputed = computed({
  get: () => {
    if (!selectedPoint.value) return 'corner'
    return (selectedPoint.value.controlPoint1 || selectedPoint.value.controlPoint2) ? 'smooth' : 'corner'
  },
  set: (val) => {
    if (!selectedPath.value || selectedPointIndex.value === null) return
    togglePointType(selectedPath.value, selectedPointIndex.value, val === 'smooth')
  }
})

const isEndpoint = computed(() => {
  if (!selectedPath.value || selectedPointIndex.value === null) return false
  return selectedPointIndex.value === 0 || selectedPointIndex.value === selectedPath.value.points.length - 1
})

const existingTags = computed(() => {
  const tagSet = new Set<string>()
  paths.value.forEach((path) => {
    path.points.forEach((point) => {
      if (Array.isArray(point.tags)) {
        point.tags.forEach((tag) => {
          if (tag) tagSet.add(tag)
        })
      }
      if (point.tag) {
        tagSet.add(point.tag)
      }
    })
  })
  return Array.from(tagSet)
})

// === Event Handlers ===

const onStagePointerDown = (evt: any) => {
  // Panning logic
  if (isPanReady.value) {
    selectedRes.value = null
    selectedPathId.value = null
    selectedPointIndex.value = null
    isPanning.value = true
    const stage = evt.target.getStage()
    const pointer = stage.getPointerPosition()
    lastPanPosition.value = pointer ? { x: pointer.x, y: pointer.y } : null
    return
  }

  // Blank click logic
  const stage = evt.target.getStage()
  const targetName = evt.target?.className || evt.target?.getClassName?.() || ''
  const isBlank = evt.target === stage || targetName === 'Layer'
  
  if (isBlank && drawMode.value === 'select') {
    selectedRes.value = null
    selectedPathId.value = null
    selectedPointIndex.value = null
  }

  // Path drawing logic
  if (evt?.evt?.detail > 1) return // Ignore double click
  
  const point = getStagePointerWorld(stage)
  if (point) {
    lastPointer.value = point
  }

  if (drawMode.value !== 'path') return

  if (!selectedPath.value) {
    createPath()
  }

  if (!point || !selectedPath.value) return
  
  // Add point logic duplicated from original because it uses specific logic
  const prev = selectedPath.value.points[selectedPath.value.points.length - 1] || null
  const next = { x: point.x, y: point.y } as any
  
  if (prev) {
    const dx = next.x - prev.x
    const dy = next.y - prev.y
    const ratio = 0.25
    prev.controlPoint2 = { x: prev.x + dx * ratio, y: prev.y + dy * ratio }
    next.controlPoint1 = { x: next.x - dx * ratio, y: next.y - dy * ratio }
  }
  
  selectedPath.value.points.push(next)
  selectedPointIndex.value = selectedPath.value.points.length - 1
}

const onStagePointerMove = (evt: any) => {
  const stage = evt.target.getStage()
  if (isPanReady.value && isPanning.value) {
    updatePanPosition(stage)
    return
  }
  if (isPanReady.value) return

  const point = getStagePointerWorld(stage)
  if (point) {
    lastPointer.value = point
  }

  if (drawMode.value !== 'path' || !selectedPath.value) return
  if (!point || selectedPath.value.points.length === 0) return

  // Update control points for preview
  const last = selectedPath.value.points[selectedPath.value.points.length - 1]
  if (!last.controlPoint2) {
    last.controlPoint2 = { x: point.x, y: point.y }
  } else {
    last.controlPoint2.x = point.x
    last.controlPoint2.y = point.y
  }
}

const onStagePointerUp = () => {
  if (!isPanReady.value) return
  isPanning.value = false
  lastPanPosition.value = null
}

const onStageDoubleClick = () => {
  if (drawMode.value !== 'path') return
  if (!selectedPath.value || selectedPath.value.points.length < 2) return
  finishPath()
}

// Logic for selection coordination
const handleSelectRes = (res: ResourceItem) => {
  selectRes(res)
  selectedPathId.value = null
  selectedPointIndex.value = null
}

watch(selectedPathId, (val) => {
  if (val) selectedRes.value = null
})

// File Uploads
const triggerUpload = () => fileInputsRef.value?.triggerUpload()
const triggerRunwayBgUpload = () => fileInputsRef.value?.triggerRunwayBgUpload()

const onFile = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  const formData = new FormData()
  formData.append('file', file)
  const res = await store.uploadImage(formData)
  if (currentSource.value) {
    currentSource.value.backgroundImage = res.path || res.url || res
    await loadBg(currentSource.value.backgroundImage || '')
  }
  target.value = ''
}

const onRunwayBgFile = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file || !selectedRes.value) return
  const formData = new FormData()
  formData.append('file', file)
  const res = await store.uploadImage(formData)
  const imagePath = res.path || res.url || res
  selectedRes.value.properties.backgroundImage = imagePath
  if (!selectedRes.value.properties.fillMode) {
    selectedRes.value.properties.fillMode = 'stretch'
  }
  // No need to manually load, ImageSourceCanvas handles cache
  target.value = ''
}

const clearRunwayBgImage = () => {
  if (selectedRes.value) {
    selectedRes.value.properties.backgroundImage = undefined
    selectedRes.value.properties.fillMode = undefined
  }
}

// Actions
const selectSource = async (id: string) => {
  const s = store.imageSources.find((i) => i.id === id)
  if (!s) return
  currentSourceId.value = id
  currentSource.value = JSON.parse(JSON.stringify(s))
  
  // Load data
  resources.value = currentSource.value?.config?.resources || []
  paths.value = currentSource.value?.config?.paths || []
  
  // Reset selection
  selectedRes.value = null
  selectedPathId.value = null
  selectedPointIndex.value = null
  
  // Config stage
  stageCfg.scaleX = currentSource.value?.config?.scale || 1
  stageCfg.scaleY = currentSource.value?.config?.scale || 1
  stageCfg.x = currentSource.value?.config?.offsetX ?? 0
  stageCfg.y = currentSource.value?.config?.offsetY ?? 0
  
  // Update UI
  updateStageSize()
  
  // Load BG
  if (currentSource.value?.backgroundImage) {
    await loadBg(currentSource.value.backgroundImage)
  } else {
    bgImage.value = null
  }
}

const handleSaveSource = async () => {
  await saveSource(resources.value, paths.value, stageCfg)
}

const handleCreateSource = async () => {
  const res = await createSource(createForm)
  if (res) {
    createDialog.value = false
    currentSource.value = res
    currentSourceId.value = res.id
    resources.value = []
    paths.value = []
    // Also select it
    await selectSource(res.id)
  }
}

// Initialization
onMounted(async () => {
  // Bind refs from child
  if (canvasRef.value) {
    stageRef.value = canvasRef.value.stageRef
    konvaWrap.value = canvasRef.value.konvaWrap
    transformerRef.value = canvasRef.value.transformerRef
  }
  
  await initData()
  
  // If we have an ID but no currentSource (e.g. refresh), load it
  if (currentSourceId.value) {
    await selectSource(currentSourceId.value)
  }
})
</script>

<style scoped lang="scss">
.image-source-page {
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
</style>
