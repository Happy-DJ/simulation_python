<template>
  <div class="image-source-page">
    <!-- Top Navigation Bar -->
    <ImageSourceTopNav
      :current-source-id="currentSourceId"
      :sorted-sources="sortedSources"
      :format-time="formatTime"
      @select-source="handleSelectSource"
      @open-create="openCreate"
      @save-source="handleSave"
      @go-next="router.push('/scenario')"
    />

    <!-- Main Content Area -->
    <div class="main-content">
      <!-- Center Canvas Area -->
      <div class="canvas-area">
        <!-- Floating Resource Panel (Left) -->
        <ImageSourceResourcePanel
          v-model:visible="resourcePanelVisible"
          v-model:active-collapse-names="activeCollapseNames"
          :runway-resources="runwayResources"
          :terminal-resources="terminalResources"
          @drag-start="onPanelDragStart"
          @drag-end="onPanelDragEnd"
        />

        <ImageSourceCanvas
          ref="canvasComponentRef"
          :stage-cfg="stageCfg"
          :bg-image="bgImage"
          :bg-config="bgConfig"
          :resources="viewResources"
          :paths="viewPaths"
          :selected-res="selectedRes"
          :selected-path-id="selectedPathId"
          :selected-point-index="selectedPointIndex"
          :draw-mode="drawMode"
          :preview-resource="previewResource"
          :preview-line-config="previewLineConfig"
          :is-pan-ready="isPanReady"
          :is-panning="isPanning"
          :path-line-cfg="pathLineCfg"
          :point-cfg="pointCfg"
          :handle-line-cfg="handleLineCfg"
          :handle-dot-cfg="handleDotCfg"
          :rect-cfg="rectCfg"
          :text-cfg="textCfg"
          :droplet-cfg="dropletCfg"
          :icon-cfg="iconCfg"
          :icon-text-cfg="iconTextCfg"
          @stage-pointer-down="onStagePointerDown"
          @stage-pointer-move="onStagePointerMove"
          @stage-pointer-up="onStagePointerUp"
          @stage-dblclick="onStageDoubleClick"
          @path-line-click="handlePathLineClick"
          @point-drag-end="onPointDragEnd"
          @point-hover="onPointHover"
          @select-point="selectPoint"
          @select-resource="handleSelectResource"
          @resource-drag-end="onResDragEnd"
          @resource-transform-end="onTransformEnd"
          @handle-drag="onHandleDrag"
          @drop="onDrop"
          @drag-over="onDragOver"
          @drag-leave="onDragLeave"
          @set-draw-mode="drawMode = $event"
          @start-path="startPathDrawing"
          @finish-path="handleFinishPath"
          @zoom="zoom"
          @reset-zoom="resetZoom"
          @trigger-upload="triggerUpload"
        />
      </div>
    </div>

    <!-- Property Drawer (Right) -->
    <ImageSourcePropertyDrawer
      v-model:visible="showPropertyDrawer"
      v-model:property-tab="propertyTab"
      :selected-res="selectedRes"
      :selected-path="selectedPath"
      :selected-point="selectedPoint"
      :selected-point-index="selectedPointIndex"
      :existing-tags="existingTags"
      :is-endpoint="isEndpoint"
      :stage-cfg="stageCfg"
      :extra-props="extraProps"
      @delete-res="deleteRes"
      @delete-path="deleteSelectedPath"
      @remove-point="removeSelectedPoint"
      @continue-path="continuePathDrawing(clearResourceSelection)"
      @trigger-runway-bg-upload="triggerRunwayBgUpload"
      @clear-runway-bg="clearRunwayBgImage"
      @toggle-point-type="(val) => togglePointType(selectedPath!, selectedPointIndex!, val)"
    />

    <!-- Hidden File Inputs -->
    <input ref="fileInput" type="file" accept="image/*" style="display: none" @change="onFile" />
    <input ref="runwayBgInput" type="file" accept="image/*" style="display: none" @change="onRunwayBgFile" />

    <!-- Create Dialog -->
    <ImageSourceDialogs v-model:create-dialog="createDialog" :form="form" @create-source="handleCreateSource" />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Flag, Plane, DoorOpen, RectangleHorizontal } from 'lucide-vue-next'
import * as LucideIcons from 'lucide-vue-next'

// Subcomponents
import ImageSourceTopNav from './image-source/ImageSourceTopNav.vue'
import ImageSourceResourcePanel from './image-source/ImageSourceResourcePanel.vue'
import ImageSourceCanvas from './image-source/ImageSourceCanvas.vue'
import ImageSourcePropertyDrawer from './image-source/ImageSourcePropertyDrawer.vue'
import ImageSourceDialogs from './image-source/ImageSourceDialogs.vue'

// Composables
import { useImageSourceData } from './image-source/composables/useImageSourceData'
import { useImageSourceCanvas } from './image-source/composables/useImageSourceCanvas'
import { useImageSourceResources } from './image-source/composables/useImageSourceResources'
import { useImageSourcePaths } from './image-source/composables/useImageSourcePaths'
import { useImageSourceInputs } from './image-source/composables/useImageSourceInputs'

import type { ResourceItem } from '@/types'
import api from '@/api'

const router = useRouter()

// Refs for template
const canvasComponentRef = ref<{
  konvaWrap?: HTMLElement | null
  stageRef?: any
  transformerRef?: any
  getResNode?: (id: string) => any
} | null>(null)
// Extract internal refs from canvas component after mount, but we need to pass refs TO composables
// Actually, useImageSourceCanvas expects refs to be passed in.
// But the elements are inside the child component.
// We can use `canvasComponentRef` to access them if the child exposes them.
// ImageSourceCanvas exposes: { konvaWrap, stageRef, transformerRef, getResNode }
// So we need to create computed refs or proxy refs.

const konvaWrap = computed(() => canvasComponentRef.value?.konvaWrap)
const stageRef = computed(() => canvasComponentRef.value?.stageRef)

// ================== Composables ==================

// 1. Data Logic
const {
  currentSource,
  currentSourceId,
  resources: dataResources,
  paths: dataPaths,
  sortedSources,
  formatTime,
  initData,
  createSource,
  selectSource: dataSelectSource,
  saveSource: dataSaveSource
} = useImageSourceData()

// 2. Resources Logic
const {
  resources: viewResources,
  selectedRes,
  selectRes,
  deleteRes,
  onDragEnd: onResDragEnd,
  onTransformEnd,
  rectCfg,
  textCfg,
  dropletCfg,
  iconCfg,
  iconTextCfg,
  getRunwayBgImage
} = useImageSourceResources()

// 3. Canvas Logic
const drawMode = ref<'select' | 'path'>('select')
const isPanReady = ref(false)
const isPanning = ref(false)
const lastPanPosition = ref<{ x: number; y: number } | null>(null)

const { stageCfg, bgImage, bgConfig, updateStageSize, zoom, resetZoom, onWheel, updateCursorState } = useImageSourceCanvas({
  konvaWrap,
  stageRef,
  drawMode,
  isPanReady,
  isPanning
})

// 4. Paths Logic
const lastPointer = ref<{ x: number; y: number } | null>(null)

const {
  paths: viewPaths,
  selectedPathId,
  selectedPointIndex,
  hoveringPointIndex,
  selectedPath,
  selectedPoint,
  flattenPathPoints,
  pathLineCfg,
  previewLineConfig,
  pointCfg,
  handleLineCfg,
  handleDotCfg,
  onPathLineClick,
  selectPath,
  selectPoint,
  onPointHover,
  onPointDragEnd,
  togglePointType,
  onHandleDrag,
  removeSelectedPoint,
  deleteSelectedPath,
  continuePathDrawing,
  createPath,
  startPathDrawing,
  finishPath: finishPathLogic
} = useImageSourcePaths(drawMode, lastPointer)

// 5. Inputs Logic
const fileInput = ref<HTMLInputElement | null>(null)
const runwayBgInput = ref<HTMLInputElement | null>(null)

const { loadBg, triggerUpload, onFile, triggerRunwayBgUpload, onRunwayBgFile, clearRunwayBgImage } = useImageSourceInputs({
  fileInput,
  runwayBgInput,
  bgImage,
  selectedRes,
  currentSource,
  loadRunwayBgImage: (url) => {
    // Force reactivity update if needed, but getRunwayBgImage handles cache
    // We just return null as it loads async
    const img = getRunwayBgImage(url)
    return img || null
  }
})

// ================== State & Constants ==================

const resourcePanelVisible = ref(true)
const activeCollapseNames = ref(['facilities', 'terminal'])
const propertyTab = ref<'basic' | 'advanced'>('basic')
const createDialog = ref(false)
const form = reactive({ name: '', description: '' })
const dragType = ref<string | null>(null)
const dragPosition = ref<{ x: number; y: number } | null>(null)

// Hardcoded fallback resources
const hardcodedRunwayResources = [
  { id: 'runway', name: '跑道', icon: RectangleHorizontal },
  { id: 'runway_head', name: '跑道头', icon: Flag }
]

const hardcodedTerminalResources = [
  { id: 'stand', name: '机位', icon: Plane },
  { id: 'gate', name: '登机口', icon: DoorOpen }
]

// Dynamic resources from API
const dynamicResources = ref<ResourceItem[]>([])

// Helper function to map icon string to Vue component
const getIcon = (iconName: string) => {
  return (LucideIcons as any)[iconName] || LucideIcons.Box
}

// Merged resources (hardcoded + dynamic)
const runwayResources = computed(() => {
  // Filter dynamic resources that match runway types
  const dynamic = dynamicResources.value
    .filter(r => {
      const type = (r.type || r.id).toLowerCase()
      return type.includes('runway') || type === 'runway_head'
    })
    .map(r => ({
      id: r.id,
      name: r.name,
      icon: getIcon(r.icon as string)
    }))
  return [...hardcodedRunwayResources, ...dynamic]
})

const terminalResources = computed(() => {
  // Filter dynamic resources that match terminal types
  const dynamic = dynamicResources.value
    .filter(r => {
      const type = (r.type || r.id).toLowerCase()
      return type === 'stand' || type === 'gate' || type.includes('terminal')
    })
    .map(r => ({
      id: r.id,
      name: r.name,
      icon: getIcon(r.icon as string)
    }))
  return [...hardcodedTerminalResources, ...dynamic]
})

// Fetch dynamic image_source components from API
const fetchImageSourceComponents = async () => {
  try {
    const res = await api.get('/api/components?type=image_source')
    if (res && Array.isArray(res)) {
      dynamicResources.value = res.map((comp: any) => ({
        id: comp.code,
        name: comp.name,
        icon: comp.icon
      }))
    }
  } catch (error) {
    console.error('Failed to fetch image_source components:', error)
    // Fallback to hardcoded resources on error
  }
}

// ================== Computed ==================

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

const existingTags = computed(() => {
  const tagSet = new Set<string>()
  viewPaths.value.forEach((path) => {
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

const isEndpoint = computed(() => {
  if (!selectedPath.value || selectedPointIndex.value === null) return false
  return selectedPointIndex.value === 0 || selectedPointIndex.value === selectedPath.value.points.length - 1
})

const previewResource = computed(() => {
  if (!dragType.value || !dragPosition.value) return null
  return {
    id: 'preview',
    type: dragType.value,
    name: dragType.value,
    position: dragPosition.value,
    properties: { iconColor: '#52C41A', iconScale: 1 }
  } as ResourceItem
})

// ================== Helper Functions ==================

const clearPathSelection = () => {
  selectedPathId.value = null
  selectedPointIndex.value = null
}

const clearResourceSelection = () => {
  selectedRes.value = null
}

const extraProps = (type: string) => {
  const props: Record<string, Array<{ name: string; label: string; type: string }>> = {
    runway: [
      { name: 'width', label: '宽度', type: 'number' },
      { name: 'height', label: '长度', type: 'number' }
    ],
    runway_head: [{ name: 'direction', label: '方向', type: 'string' }],
    stand: [{ name: 'terminal', label: '航站楼', type: 'string' }],
    gate: [{ name: 'terminal', label: '航站楼', type: 'string' }]
  }
  return props[type] || []
}

const getStagePointerWorld = (stage?: { getPointerPosition?: () => { x: number; y: number } | null; position?: () => { x: number; y: number } }) => {
  const pos = stage?.getPointerPosition?.()
  if (!pos) return null
  const stagePos = stage?.position?.() || { x: stageCfg.x, y: stageCfg.y }
  return {
    x: (pos.x - stagePos.x) / stageCfg.scaleX,
    y: (pos.y - stagePos.y) / stageCfg.scaleY
  }
}

// ================== Event Handlers ==================

const handleSelectSource = async (id: string) => {
  const res = await dataSelectSource(id)
  if (res) {
    // Sync data to view
    viewResources.value = JSON.parse(JSON.stringify(dataResources.value))
    viewPaths.value = JSON.parse(JSON.stringify(dataPaths.value))

    // Update stage
    stageCfg.scaleX = res.scale
    stageCfg.scaleY = res.scale
    stageCfg.x = res.offsetX
    stageCfg.y = res.offsetY
    updateStageSize()

    // Load BG
    if (res.backgroundImage) {
      await loadBg(res.backgroundImage)
    } else {
      bgImage.value = null
    }
  }
}

const handleSave = async () => {
  // Sync view to data
  dataResources.value = viewResources.value
  dataPaths.value = viewPaths.value

  const state = {
    scaleX: stageCfg.scaleX,
    x: stageCfg.x,
    y: stageCfg.y
  }
  await dataSaveSource(state)
}

const openCreate = () => {
  form.name = ''
  form.description = ''
  createDialog.value = true
}

const handleCreateSource = async () => {
  const res = await createSource(form.name, form.description)
  if (res) {
    createDialog.value = false
    viewResources.value = []
    viewPaths.value = []
    bgImage.value = null
    // Reset stage
    stageCfg.scaleX = 1
    stageCfg.scaleY = 1
    stageCfg.x = 0
    stageCfg.y = 0
    updateStageSize()
  }
}

const handleSelectResource = (res: ResourceItem) => {
  selectRes(res, clearPathSelection)
}

const handlePathLineClick = (evt: any, path: any) => {
  onPathLineClick(evt, path, getStagePointerWorld, clearResourceSelection)
}

// Drag & Drop
const onPanelDragStart = (e: DragEvent, r: { id: string; name: string }) => {
  dragType.value = r.id
  e.dataTransfer?.setData('text/plain', r.id)
  // Hide default drag image
  const img = new Image()
  img.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
  e.dataTransfer?.setDragImage(img, 0, 0)
}

const onPanelDragEnd = () => {
  dragType.value = null
  dragPosition.value = null
}

const onDrop = (e: DragEvent) => {
  if (!dragType.value || drawMode.value === 'path') {
    dragPosition.value = null
    return
  }

  const stage = stageRef.value?.getStage()
  if (!stage) {
    dragPosition.value = null
    return
  }

  stage.setPointersPositions(e)
  const rect = stage.container().getBoundingClientRect()
  if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) {
    dragPosition.value = null
    return
  }

  const transform = stage.getAbsoluteTransform().copy().invert()
  const pos = stage.getPointerPosition()

  if (pos) {
    const localPos = transform.point(pos)
    const id = `${dragType.value}_${Date.now()}`
    const item: ResourceItem = {
      id,
      type: dragType.value,
      name: dragType.value,
      position: { x: localPos.x, y: localPos.y },
      properties: { iconColor: '#52C41A', iconScale: 1 }
    }
    viewResources.value.push(item)
  }

  dragPosition.value = null
  dragType.value = null
}

const onDragOver = (e: DragEvent) => {
  if (!dragType.value) return
  const stage = stageRef.value?.getStage()
  if (!stage) return

  stage.setPointersPositions(e)
  const rect = stage.container().getBoundingClientRect()
  if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) {
    dragPosition.value = null
    return
  }

  const transform = stage.getAbsoluteTransform().copy().invert()
  const pos = stage.getPointerPosition()

  if (pos) {
    const localPos = transform.point(pos)
    dragPosition.value = { x: localPos.x, y: localPos.y }
  }
}

const onDragLeave = () => {
  dragPosition.value = null
}

// Stage Events
const onStagePointerDown = (evt: any) => {
  const stage = evt.target.getStage()
  if (isPanReady.value) {
    selectedRes.value = null
    selectedPathId.value = null
    selectedPointIndex.value = null
    isPanning.value = true
    const pointer = stage.getPointerPosition()
    lastPanPosition.value = pointer ? { x: pointer.x, y: pointer.y } : null
    updateCursorState()
    return
  }

  const targetName = evt.target?.className || evt.target?.getClassName?.() || ''
  const isBlank = evt.target === stage || targetName === 'Layer'
  if (isBlank && drawMode.value === 'select') {
    selectedRes.value = null
    selectedPathId.value = null
    selectedPointIndex.value = null
  }

  if (evt?.evt?.detail > 1) return

  const point = getStagePointerWorld(stage)
  if (point) {
    lastPointer.value = point
  }

  if (drawMode.value !== 'path') return
  if (!selectedPath.value) {
    createPath()
  }
  if (!point || !selectedPath.value) return

  const prev = selectedPath.value.points[selectedPath.value.points.length - 1] || null
  const next = { x: point.x, y: point.y }

  if (prev) {
    const dx = next.x - prev.x
    const dy = next.y - prev.y
    const ratio = 0.25
    prev.controlPoint2 = { x: prev.x + dx * ratio, y: prev.y + dy * ratio }
    // @ts-ignore
    next.controlPoint1 = { x: next.x - dx * ratio, y: next.y - dy * ratio }
  }
  selectedPath.value.points.push(next)
  selectedPointIndex.value = selectedPath.value.points.length - 1
}

const onStagePointerMove = (evt: any) => {
  const stage = evt.target.getStage()
  if (isPanReady.value && isPanning.value) {
    const pos = stage?.getPointerPosition?.()
    if (!pos || !lastPanPosition.value) return
    const dx = pos.x - lastPanPosition.value.x
    const dy = pos.y - lastPanPosition.value.y
    const nextX = stageCfg.x + dx
    const nextY = stageCfg.y + dy
    stage.position({ x: nextX, y: nextY })
    stage.batchDraw()
    stageCfg.x = nextX
    stageCfg.y = nextY
    lastPanPosition.value = { x: pos.x, y: pos.y }
    return
  }

  if (isPanReady.value) return

  const point = getStagePointerWorld(stage)
  if (point) {
    lastPointer.value = point
  }

  if (drawMode.value !== 'path' || !selectedPath.value) return
  if (!point || selectedPath.value.points.length === 0) return

  const last = selectedPath.value.points[selectedPath.value.points.length - 1]
  if (!last.controlPoint2) {
    last.controlPoint2 = { x: point.x, y: point.y }
  } else {
    last.controlPoint2.x = point.x
    last.controlPoint2.y = point.y
  }
}

const onStagePointerUp = () => {
  if (isPanning.value) {
    isPanning.value = false
    updateCursorState()
  }
}

const handleFinishPath = () => {
  finishPathLogic()
  ElMessage.success('路径绘制完成')
}

const onStageDoubleClick = () => {
  if (drawMode.value !== 'path') return
  if (!selectedPath.value || selectedPath.value.points.length < 2) return
  handleFinishPath()
}

// Keyboard shortcuts
const handleKeydown = (e: KeyboardEvent) => {
  if (e.code === 'Space') {
    if (!isPanReady.value) {
      isPanReady.value = true
      updateCursorState()
    }
  } else if (e.code === 'Delete' || e.code === 'Backspace') {
    if (selectedRes.value) deleteRes()
    if (selectedPath.value) {
      if (selectedPointIndex.value !== null) removeSelectedPoint()
      else deleteSelectedPath()
    }
  }
}

const handleKeyup = (e: KeyboardEvent) => {
  if (e.code === 'Space') {
    isPanReady.value = false
    isPanning.value = false
    updateCursorState()
  }
}

// Lifecycle
onMounted(async () => {
  // Fetch dynamic resources first
  await fetchImageSourceComponents()
  
  initData()
  window.addEventListener('resize', updateStageSize)
  window.addEventListener('keydown', handleKeydown)
  window.addEventListener('keyup', handleKeyup)
  // Konva wheel event needed to be attached to container
  // But ImageSourceCanvas handles it? No, ImageSourceCanvas renders v-stage.
  // Wheel event must be handled by container or stage.
  // In `ImageSourceCanvas.vue`, wrapper has no wheel handler?
  // `useImageSourceCanvas.ts` has `onWheel`.
  // We need to attach it.
  if (konvaWrap.value) {
    konvaWrap.value.addEventListener('wheel', onWheel)
  }

  // Also watch for konvaWrap changes if it's null initially
  const stopWatch = watch(konvaWrap, (el) => {
    if (el) {
      el.addEventListener('wheel', onWheel)
      updateStageSize()
      stopWatch()
    }
  })
})

onUnmounted(() => {
  window.removeEventListener('resize', updateStageSize)
  window.removeEventListener('keydown', handleKeydown)
  window.removeEventListener('keyup', handleKeyup)
  if (konvaWrap.value) {
    konvaWrap.value.removeEventListener('wheel', onWheel)
  }
})
</script>

<style scoped lang="scss">
.image-source-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--app-bg-color);
}

.main-content {
  flex: 1;
  display: flex;
  overflow: hidden;
  position: relative;
}

.canvas-area {
  flex: 1;
  display: flex;
  position: relative;
  overflow: hidden;
}
</style>
