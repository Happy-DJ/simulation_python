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
      @open-settings="settingsDialogVisible = true"
    />

    <!-- Main Content Area -->
    <div class="main-content">
      <!-- Center Canvas Area -->
      <div class="canvas-area">
        <!-- Floating Resource Panel (Left) -->
        <ImageSourceResourcePanel
          v-model:visible="resourcePanelVisible"
          v-model:active-collapse-names="activeCollapseNames"
          :tree-data="resourceTreeData"
          :loading="componentStore.loading"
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
      :selected-res="selectedRes"
      :selected-path="selectedPath"
      :selected-point="selectedPoint"
      :selected-point-index="selectedPointIndex"
      :existing-tags="existingTags"
      :is-endpoint="isEndpoint"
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

    <!-- Settings Dialog -->
    <ImageSourceSettingsDialog
      v-model:visible="settingsDialogVisible"
      :settings="canvasSettings"
      @save="handleSaveSettings"
      @reset="handleResetSettings"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Box, Flag, Plane, DoorOpen, RectangleHorizontal } from 'lucide-vue-next'

// Subcomponents
import ImageSourceTopNav from './image-source/ImageSourceTopNav.vue'
import ImageSourceResourcePanel from './image-source/ImageSourceResourcePanel.vue'
import ImageSourceCanvas from './image-source/ImageSourceCanvas.vue'
import ImageSourcePropertyDrawer from './image-source/ImageSourcePropertyDrawer.vue'
import ImageSourceDialogs from './image-source/ImageSourceDialogs.vue'
import ImageSourceSettingsDialog from './image-source/ImageSourceSettingsDialog.vue'
import type { CanvasSettings } from './image-source/ImageSourceSettingsDialog.vue'

// Composables
import { useImageSourceData } from './image-source/composables/useImageSourceData'
import { useImageSourceCanvas } from './image-source/composables/useImageSourceCanvas'
import { useImageSourceResources } from './image-source/composables/useImageSourceResources'
import { useImageSourcePaths } from './image-source/composables/useImageSourcePaths'
import { useImageSourceInputs } from './image-source/composables/useImageSourceInputs'

// Store
import { useComponentStore } from '@/stores/component'
import { useResourceComponentStore } from '@/stores/resourceComponent'
import { CATEGORY_LABEL_MAP } from '@/utils/componentLabels'

import type { PathItem, PathPoint, ResourceItem, VueIconComponent } from '@/types'

const router = useRouter()
const componentStore = useComponentStore()
const resourceStore = useResourceComponentStore()

// Refs for template
import type { KonvaStageRef, KonvaStageRuntime, KonvaStageEvent, KonvaPathLineClickEvent } from '@/types'

const canvasComponentRef = ref<{
  konvaWrap?: HTMLElement | null
  stageRef?: KonvaStageRef
  transformerRef?: unknown
  getResNode?: (id: string) => unknown
} | null>(null)
// Extract internal refs from canvas component after mount, but we need to pass refs TO composables
// Actually, useImageSourceCanvas expects refs to be passed in.
// But the elements are inside the child component.
// We can use `canvasComponentRef` to access them if the child exposes them.
// ImageSourceCanvas exposes: { konvaWrap, stageRef, transformerRef, getResNode }
// So we need to create computed refs or proxy refs.

const konvaWrap = computed(() => canvasComponentRef.value?.konvaWrap)
const stageRef = computed(() => canvasComponentRef.value?.stageRef)

// Stage readiness check - ensures stage is mounted and accessible
const isStageReady = computed(() => {
  const stage = stageRef.value?.getStage?.()
  return !!stage
})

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
  selectedPath,
  selectedPoint,
  pathLineCfg,
  previewLineConfig,
  pointCfg,
  handleLineCfg,
  handleDotCfg,
  onPathLineClick,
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
const createDialog = ref(false)
const settingsDialogVisible = ref(false)
const form = reactive({ name: '', description: '' })

// Canvas settings with defaults
const DEFAULT_CANVAS_WIDTH = 1920
const DEFAULT_CANVAS_HEIGHT = 1080
const canvasSettings = reactive<CanvasSettings>({
  width: DEFAULT_CANVAS_WIDTH,
  height: DEFAULT_CANVAS_HEIGHT
})
const dragType = ref<string | null>(null)
const dragPosition = ref<{ x: number; y: number } | null>(null)

// Lucide icon map for dynamic icon resolution
const lucideIconMap: Record<string, VueIconComponent> = {
  Box,
  Flag,
  Plane,
  DoorOpen,
  RectangleHorizontal
}

// Helper function to map icon string to Vue component
const getIcon = (iconName?: string): VueIconComponent => {
  if (!iconName) return Box
  return lucideIconMap[iconName] || Box
}

// 从组件库获取图源资源分类和组件
const imageSourceCategories = computed(() => {
  return resourceStore.categories.filter(c => c.type === 'image_source')
})

const imageSourceComponents = computed(() => {
  return resourceStore.components.filter(c => c.status === 'enabled')
})

// 构建资源树数据，按分类组织
interface ResourceTreeNode {
  id: string
  label: string
  isLeaf: boolean
  iconColor?: string
  backgroundColor?: string
  icon?: VueIconComponent
  categoryCode?: string  // 分类代码，用于区分绑定点/绑定区域
  children?: ResourceTreeNode[]
  resource?: { id: string; name: string; icon: VueIconComponent; iconColor?: string; backgroundColor?: string }
}

const resourceTreeData = computed<ResourceTreeNode[]>(() => {
  // 按分类组织组件
  const categoryMap = new Map<string, ResourceTreeNode>()
  
  // 先创建分类节点
  for (const category of imageSourceCategories.value) {
    const categoryLabel = CATEGORY_LABEL_MAP[category.code] || category.name
    categoryMap.set(category.id, {
      id: category.id,
      label: categoryLabel,
      isLeaf: false,
      iconColor: category.iconColor || 'var(--warning-color)',
      icon: getIcon(category.icon),  // 使用分类的图标
      categoryCode: category.code,   // 存储分类代码
      children: []
    })
  }
  
  // 将组件添加到对应分类
  for (const comp of imageSourceComponents.value) {
    const categoryNode = categoryMap.get(comp.categoryId || '')
    if (categoryNode && categoryNode.children) {
      categoryNode.children.push({
        id: comp.code,
        label: comp.name,
        isLeaf: true,
        iconColor: comp.iconColor,
        backgroundColor: comp.backgroundColor,
        icon: getIcon(comp.icon),
        resource: {
          id: comp.code,
          name: comp.name,
          icon: getIcon(comp.icon),
          iconColor: comp.iconColor,
          backgroundColor: comp.backgroundColor
        }
      })
    }
  }
  
  // 过滤掉没有子节点的分类，并按 sortOrder 排序
  return Array.from(categoryMap.values())
    .filter(cat => cat.children && cat.children.length > 0)
    .sort((a, b) => {
      const catA = imageSourceCategories.value.find(c => c.id === a.id)
      const catB = imageSourceCategories.value.find(c => c.id === b.id)
      return (catA?.sortOrder || 0) - (catB?.sortOrder || 0)
    })
})

// 获取图源组件数据
const fetchImageSourceComponentData = async () => {
  try {
    await Promise.all([
      // 加载旧的 componentStore 数据（用于组件管理页面）
      componentStore.fetchCategories('image_source'),
      componentStore.fetchComponents({ type: 'image_source', status: 'enabled' }),
      // 加载新的 resourceStore 数据（用于图源管理页面）
      resourceStore.fetchCategories(),
      resourceStore.fetchComponents()
    ])
  } catch (error) {
    console.error('Failed to fetch image_source components:', error)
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
  const comp = imageSourceComponents.value.find(c => c.code === dragType.value)
  return {
    id: 'preview',
    type: dragType.value,
    name: comp?.name || dragType.value,
    position: dragPosition.value,
    properties: { iconColor: comp?.iconColor || '#52C41A', iconScale: 1 }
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

const getStagePointerWorld = (stage: unknown) => {
  const s = stage as KonvaStageRuntime | undefined
  const pos = s?.getPointerPosition?.()
  if (!pos) return null
  const stagePos = s?.position?.() || { x: stageCfg.x, y: stageCfg.y }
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

watch(createDialog, (isOpen) => {
  if (isOpen) return
  form.name = ''
  form.description = ''
})

// Settings handlers
const handleSaveSettings = (settings: CanvasSettings) => {
  canvasSettings.width = settings.width
  canvasSettings.height = settings.height
  // Update stage size based on new canvas settings
  updateStageSize()
  ElMessage.success('画布设置已保存')
}

const handleResetSettings = () => {
  canvasSettings.width = DEFAULT_CANVAS_WIDTH
  canvasSettings.height = DEFAULT_CANVAS_HEIGHT
  updateStageSize()
  ElMessage.success('已恢复默认设置')
}

const handleSelectResource = (res: ResourceItem) => {
  selectRes(res, clearPathSelection)
}

const handlePathLineClick = (evt: KonvaPathLineClickEvent, path: PathItem) => {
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

  // Check stage readiness
  if (!isStageReady.value) {
    console.warn('[ImageSourceView] Drop failed: Stage not ready')
    dragPosition.value = null
    dragType.value = null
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
    const comp = imageSourceComponents.value.find(c => c.code === dragType.value)
    const defaultProps: Record<string, unknown> = {
      iconColor: comp?.iconColor || '#52C41A',
      iconScale: 1
    }
    if (comp?.definition?.properties) {
      for (const prop of comp.definition.properties) {
        if (prop.default !== undefined) {
          defaultProps[prop.name] = prop.default
        }
      }
    }
    const item: ResourceItem = {
      id,
      type: dragType.value,
      name: comp?.name || dragType.value,
      position: { x: localPos.x, y: localPos.y },
      properties: defaultProps
    }
    viewResources.value.push(item)
  }

  dragPosition.value = null
  dragType.value = null
}

const onDragOver = (e: DragEvent) => {
  if (!dragType.value) return
  
  // Check stage readiness
  if (!isStageReady.value) return
  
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
const onStagePointerDown = (evt: KonvaStageEvent) => {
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
  const isBlank = targetName === 'Stage' || targetName === 'Layer'
  if (isBlank && drawMode.value === 'select') {
    selectedRes.value = null
    selectedPathId.value = null
    selectedPointIndex.value = null
  }

  if ((evt.evt?.detail ?? 0) > 1) return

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
  const next: PathPoint = { x: point.x, y: point.y, tags: [] }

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

const onStagePointerMove = (evt: KonvaStageEvent) => {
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

// Transformer attachment for runway resize
watch(selectedRes, (newRes) => {
  // Wait for next tick to ensure canvas refs are available
  setTimeout(() => {
    const transformerRef = canvasComponentRef.value?.transformerRef as { getNode?: () => { nodes: (nodes: unknown[]) => void; getLayer?: () => { batchDraw: () => void } | null } } | null
    const transformer = transformerRef?.getNode?.()
    if (!transformer) return

    if (newRes && newRes.type === 'runway') {
      const nodeRef = canvasComponentRef.value?.getResNode?.(newRes.id) as { getNode?: () => unknown } | undefined
      const node = nodeRef?.getNode?.()
      if (node) {
        transformer.nodes([node])
      } else {
        transformer.nodes([])
      }
    } else {
      transformer.nodes([])
    }
    transformer.getLayer?.()?.batchDraw()
  }, 0)
}, { immediate: true })

// Lifecycle
onMounted(async () => {
  // Fetch dynamic resources from component store
  await fetchImageSourceComponentData()
  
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

  // Watch for konvaWrap changes if it's null initially
  // Use flush: 'post' to ensure DOM is updated before measuring
  const stopKonvaWatch = watch(konvaWrap, (el) => {
    if (el) {
      el.addEventListener('wheel', onWheel)
      stopKonvaWatch()
    }
  }, { flush: 'post' })

  // CRITICAL: Wait for vue-konva stage to be fully initialized
  // This fixes the drag-drop failure after page refresh
  // The stage needs time to mount internally after defineExpose
  let stopStageWatch: (() => void) | null = null
  stopStageWatch = watch(
    isStageReady,
    (ready) => {
      if (ready) {
        // Stage is now ready, update size and stop watching
        nextTick(() => {
          requestAnimationFrame(() => {
            updateStageSize()
          })
        })
        stopStageWatch?.()
      }
    },
    { immediate: true, flush: 'post' }
  )

  // Fallback: If stage doesn't become ready within 3 seconds, force update
  // This handles edge cases where reactivity might not trigger
  setTimeout(() => {
    if (!isStageReady.value) {
      console.warn('[ImageSourceView] Stage initialization timeout, forcing update')
      // Force reactivity by accessing the ref chain (void to suppress unused warning)
      void canvasComponentRef.value?.stageRef?.getStage?.()
      nextTick(() => {
        updateStageSize()
      })
    }
  }, 3000)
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
