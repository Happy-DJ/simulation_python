<template>
  <div class="image-source-page">
    <!-- Top Navigation Bar -->
    <div class="top-nav-bar">
      <div class="nav-left">
        <span class="app-title">图源配置</span>
        <!-- Image Source Selector Dropdown -->
        <div class="source-selector">
          <el-select v-model="currentSourceId" filterable placeholder="选择图源..." class="source-dropdown" @change="onSourceSelect">
            <el-option v-for="source in sortedSources" :key="source.id" :label="source.name" :value="source.id">
              <div class="source-option">
                <span class="source-option-name">{{ source.name }}</span>
                <span class="source-option-time">{{ formatTime(source.updatedAt) }}</span>
              </div>
            </el-option>
          </el-select>
          <el-button type="primary" class="add-source-btn" @click="openCreate">
            <el-icon><Plus /></el-icon>
          </el-button>
        </div>
      </div>
      <div class="nav-center">
        <div class="step-progress">
          <div class="step active">
            <div class="step-dot">
              <el-icon><Check /></el-icon>
            </div>
            <span class="step-label">图源配置</span>
          </div>
          <div class="step-line"></div>
          <div class="step">
            <div class="step-dot">2</div>
            <span class="step-label">场景编辑</span>
          </div>
          <div class="step-line"></div>
          <div class="step">
            <div class="step-dot">3</div>
            <span class="step-label">推演运行</span>
          </div>
        </div>
      </div>
      <div class="nav-right">
        <el-button @click="saveSource">存为草稿</el-button>
        <el-button type="primary" @click="$router.push('/scenario')">
          下一步 <el-icon class="ml-1"><ArrowRight /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- Main Content Area -->
    <div class="main-content">
      <!-- Center Canvas Area -->
      <div class="canvas-area">
        <!-- Floating Resource Panel (Left) -->
        <div class="floating-resource-panel" :class="{ collapsed: !resourcePanelVisible }">
          <div class="panel-content" v-show="resourcePanelVisible">
            <div class="panel-title">资源库</div>
            <el-collapse v-model="activeCollapseNames" class="resource-collapse">
              <!-- 飞行区设施 -->
              <el-collapse-item title="飞行区设施" name="facilities">
                <div class="category-items">
                  <div v-for="r in runwayResources" :key="r.id" class="resource-card" draggable="true" @dragstart="onDragStart($event, r)" @dragend="onPanelDragEnd">
                    <el-icon class="resource-icon"><component :is="r.icon" /></el-icon>
                    <span class="resource-name">{{ r.name }}</span>
                  </div>
                </div>
              </el-collapse-item>
              <!-- 航站楼设施 -->
              <el-collapse-item title="航站楼设施" name="terminal">
                <div class="category-items">
                  <div v-for="r in terminalResources" :key="r.id" class="resource-card" draggable="true" @dragstart="onDragStart($event, r)" @dragend="onPanelDragEnd">
                    <el-icon class="resource-icon"><component :is="r.icon" /></el-icon>
                    <span class="resource-name">{{ r.name }}</span>
                  </div>
                </div>
              </el-collapse-item>
            </el-collapse>
            <!-- Import Button Removed -->
          </div>
        </div>
        <!-- Panel Toggle Button (always visible at edge) -->
        <div class="panel-toggle-btn" :class="{ 'panel-open': resourcePanelVisible }" @click="resourcePanelVisible = !resourcePanelVisible">
          <el-icon><component :is="resourcePanelVisible ? 'ArrowLeft' : 'ArrowRight'" /></el-icon>
        </div>

        <div
          class="canvas-container"
          :class="{
            'mode-path': drawMode === 'path',
            'pan-ready': isPanReady && !isPanning,
            'pan-active': isPanning
          }"
          ref="konvaWrap"
          @dragover.prevent="onDragOver"
          @dragleave="onDragLeave"
          @drop="onDrop"
        >
          <v-stage :config="stageCfg" ref="stageRef" @mousedown="onStagePointerDown" @mousemove="onStagePointerMove" @mouseup="onStagePointerUp" @dblclick="onStageDoubleClick">
            <v-layer>
              <v-image v-if="bgImage" :config="bgConfig" />
              <template v-for="path in paths" :key="path.id">
                <v-line v-if="path.properties?.visible !== false" :config="pathLineCfg(path)" @click="onPathLineClick($event, path)" />
                <template v-if="selectedPathId === path.id">
                  <v-circle
                    v-for="(pt, idx) in path.points"
                    :key="idx"
                    :config="pointCfg(pt, idx)"
                    @mousedown="selectPoint(idx)"
                    @dragend="onPointDragEnd($event, path, idx)"
                    @mouseenter="onPointHover(idx)"
                    @mouseleave="onPointHover(null)"
                    @click="selectPoint(idx)"
                  />
                  <template v-if="selectedPoint && selectedPointIndex !== null">
                    <template v-if="selectedPoint.controlPoint1">
                      <v-line :config="handleLineCfg(selectedPoint, selectedPoint.controlPoint1)" />
                      <v-circle :config="handleDotCfg(selectedPoint.controlPoint1)" @dragmove="onHandleDrag($event, selectedPoint, 'controlPoint1')" />
                    </template>
                    <template v-if="selectedPoint.controlPoint2">
                      <v-line :config="handleLineCfg(selectedPoint, selectedPoint.controlPoint2)" />
                      <v-circle :config="handleDotCfg(selectedPoint.controlPoint2)" @dragmove="onHandleDrag($event, selectedPoint, 'controlPoint2')" />
                    </template>
                  </template>
                </template>
              </template>
              <template v-if="previewResource">
                <template v-if="previewResource.type === 'runway'">
                  <v-rect :config="rectCfg(previewResource)" />
                  <v-text :config="textCfg(previewResource)" />
                </template>
                <v-group v-else :config="{ x: previewResource.position.x, y: previewResource.position.y }">
                  <v-path :config="dropletCfg(previewResource)" />
                  <v-image :config="iconCfg(previewResource)" />
                </v-group>
              </template>
              <template v-for="res in resources" :key="res.id">
                <template v-if="res.type === 'runway'">
                  <v-rect
                    :config="rectCfg(res)"
                    :ref="(el) => setResRef(el, res)"
                    @click="selectRes(res)"
                    @dragend="onDragEnd($event, res)"
                    @transformend="onTransformEnd($event, res)"
                  />
                  <v-text :config="textCfg(res)" />
                </template>
                <v-group v-else :config="{ x: res.position.x, y: res.position.y, draggable: true }" @click="selectRes(res)" @dragend="onDragEnd($event, res)">
                  <v-path :config="dropletCfg(res)" />
                  <v-image :config="iconCfg(res)" />
                  <v-text :config="iconTextCfg(res)" />
                </v-group>
              </template>
              <v-transformer
                ref="transformerRef"
                :config="{
                  keepRatio: false,
                  rotateEnabled: false,
                  boundBoxFunc: transformerBoundBoxFunc,
                  enabledAnchors: ['top-left', 'top-center', 'top-right', 'middle-left', 'middle-right', 'bottom-left', 'bottom-center', 'bottom-right'],
                  borderStroke: '#1890FF',
                  anchorStroke: '#1890FF',
                  anchorFill: '#fff'
                }"
              />
              <!-- Preview line during path drawing -->
              <v-line v-if="previewLineConfig" :config="previewLineConfig" />
            </v-layer>
          </v-stage>
        </div>

        <!-- Floating Bottom Toolbar -->
        <div class="floating-toolbar">
          <el-button-group>
            <el-tooltip content="选择工具" placement="top">
              <el-button :type="drawMode === 'select' ? 'primary' : 'default'" @click="setDrawMode('select')">
                <el-icon><Pointer /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="绘制路径" placement="top">
              <el-button :type="drawMode === 'path' ? 'primary' : 'default'" @click="startPathDrawing">
                <el-icon><Share /></el-icon>
              </el-button>
            </el-tooltip>
          </el-button-group>
          <el-divider direction="vertical" />
          <el-tooltip content="上传背景图" placement="top">
            <el-button @click="triggerUpload">
              <el-icon><PictureFilled /></el-icon>
            </el-button>
          </el-tooltip>
          <template v-if="drawMode === 'path'">
            <el-divider direction="vertical" />
            <el-button type="success" @click="finishPath">完成路径</el-button>
          </template>
        </div>

        <!-- Zoom Controls (Bottom Right) -->
        <div class="zoom-controls">
          <span class="zoom-value">{{ Math.round(stageCfg.scaleX * 100) }}%</span>
          <el-button text size="small" @click="zoom(1.2)"
            ><el-icon><ZoomIn /></el-icon
          ></el-button>
          <el-button text size="small" @click="zoom(1 / 1.2)"
            ><el-icon><ZoomOut /></el-icon
          ></el-button>
          <el-button text size="small" @click="resetZoom"
            ><el-icon><FullScreen /></el-icon
          ></el-button>
        </div>
      </div>
    </div>

    <!-- Property Drawer (Right) -->
    <div class="drawer-wrapper">
      <el-drawer
        v-model="showPropertyDrawer"
        title="属性配置"
        direction="rtl"
        size="320px"
        :modal="false"
        :lock-scroll="false"
        :append-to-body="false"
        :with-header="true"
        class="property-drawer"
      >
        <el-tabs v-model="propertyTab" class="property-tabs">
          <el-tab-pane name="basic" label="基础属性">
            <!-- Point Properties -->
            <div class="property-content" v-if="selectedPoint && selectedPath">
              <el-form label-position="top" size="small">
                <el-form-item label="所属路径">
                  <el-input :value="selectedPath.name" disabled />
                </el-form-item>
                <el-form-item label="点索引">
                  <el-input :value="selectedPointIndex" disabled />
                </el-form-item>
                <div class="form-row">
                  <el-form-item label="X 坐标">
                    <el-input-number v-model="selectedPoint.x" :controls="false" />
                  </el-form-item>
                  <el-form-item label="Y 坐标">
                    <el-input-number v-model="selectedPoint.y" :controls="false" />
                  </el-form-item>
                </div>
                <el-form-item label="插值类型">
                  <el-radio-group v-model="pointTypeComputed" size="small">
                    <el-radio-button value="corner">折线</el-radio-button>
                    <el-radio-button value="smooth">平滑</el-radio-button>
                  </el-radio-group>
                </el-form-item>
                <el-form-item v-if="isEndpoint" label="端点标签">
                  <el-select v-model="selectedPoint.tags" multiple filterable allow-create default-first-option :reserve-keyword="false" placeholder="添加标签">
                    <el-option v-for="tag in existingTags" :key="tag" :label="tag" :value="tag" />
                  </el-select>
                </el-form-item>
                <el-form-item label="路径宽度">
                  <el-slider v-model="selectedPath.width" :min="1" :max="30" show-input :show-input-controls="false" />
                </el-form-item>
                <div class="hint-box">
                  <div class="hint-item"><kbd>Alt</kbd> + 点击路径 <span>插入新点</span></div>
                  <div class="hint-item"><kbd>Delete</kbd> <span>删除当前点</span></div>
                </div>
                <el-button type="danger" @click="removeSelectedPoint" class="full-width-btn">删除当前点</el-button>
              </el-form>
            </div>
            <!-- Path Properties -->
            <div class="property-content" v-else-if="selectedPath">
              <el-form label-position="top" size="small">
                <el-form-item label="路径名称">
                  <el-input v-model="selectedPath.name" />
                </el-form-item>
                <el-form-item label="路径宽度">
                  <el-slider v-model="selectedPath.width" :min="1" :max="30" show-input :show-input-controls="false" />
                </el-form-item>
                <el-form-item label="点数量">
                  <el-input :value="selectedPath.points.length" disabled />
                </el-form-item>
                <div class="hint-box">
                  <div class="hint-item"><kbd>Alt</kbd> + 点击路径 <span>插入新点</span></div>
                </div>
                <el-button type="primary" @click="continuePathDrawing" class="full-width-btn continue-draw-btn">
                  <el-icon class="mr-1"><EditPen /></el-icon>
                  继续绘制
                </el-button>
                <el-button type="danger" @click="deleteSelectedPath" class="full-width-btn">删除路径</el-button>
              </el-form>
            </div>
            <!-- Resource Properties -->
            <div class="property-content" v-else-if="selectedRes">
              <el-form label-position="top" size="small">
                <el-form-item label="资源 ID">
                  <el-input v-model="selectedRes.id" disabled />
                </el-form-item>
                <el-form-item label="名称">
                  <el-input v-model="selectedRes.name" />
                </el-form-item>
                <el-form-item label="类型">
                  <el-input :value="selectedRes.type" disabled />
                </el-form-item>
                <div class="form-row">
                  <el-form-item label="X 坐标">
                    <el-input-number v-model="selectedRes.position.x" :controls="false" />
                  </el-form-item>
                  <el-form-item label="Y 坐标">
                    <el-input-number v-model="selectedRes.position.y" :controls="false" />
                  </el-form-item>
                </div>
                <el-divider>标题样式</el-divider>
                <div class="form-row">
                  <el-form-item label="标题颜色">
                    <el-color-picker v-model="selectedRes.properties.titleColor" show-alpha />
                  </el-form-item>
                  <el-form-item label="标题位置">
                    <el-select v-model="selectedRes.properties.titlePosition" placeholder="选择位置">
                      <el-option label="顶部" value="top" />
                      <el-option label="底部" value="bottom" />
                      <el-option label="居中" value="center" />
                    </el-select>
                  </el-form-item>
                </div>
                <template v-if="selectedRes.type !== 'runway'">
                  <el-divider>图标样式</el-divider>
                  <div class="form-row">
                    <el-form-item label="图标颜色">
                      <el-color-picker v-model="selectedRes.properties.iconColor" show-alpha />
                    </el-form-item>
                    <el-form-item label="图标大小">
                      <el-input-number v-model="selectedRes.properties.iconScale" :min="0.5" :max="3" :step="0.1" :precision="1" />
                    </el-form-item>
                  </div>
                </template>
                <template v-if="selectedRes.type === 'runway'">
                  <el-divider>跑道背景</el-divider>
                  <el-form-item label="背景颜色">
                    <el-color-picker v-model="selectedRes.properties.backgroundColor" show-alpha />
                  </el-form-item>
                  <el-form-item label="背景图片">
                    <div class="bg-image-upload">
                      <el-button size="small" @click="triggerRunwayBgUpload">
                        {{ selectedRes.properties.backgroundImage ? '更换图片' : '上传图片' }}
                      </el-button>
                      <el-button v-if="selectedRes.properties.backgroundImage" size="small" type="danger" text @click="clearRunwayBgImage"> 清除 </el-button>
                    </div>
                    <div v-if="selectedRes.properties.backgroundImage" class="bg-preview">
                      <img :src="selectedRes.properties.backgroundImage" alt="背景预览" />
                    </div>
                  </el-form-item>
                  <el-form-item v-if="selectedRes.properties.backgroundImage" label="填充模式">
                    <el-radio-group v-model="selectedRes.properties.fillMode" size="small">
                      <el-radio-button value="stretch">拉伸</el-radio-button>
                      <el-radio-button value="tile">平铺</el-radio-button>
                    </el-radio-group>
                  </el-form-item>
                </template>
                <el-divider>扩展属性</el-divider>
                <template v-for="p in extraProps(selectedRes.type)" :key="p.name">
                  <el-form-item :label="p.label">
                    <el-input-number v-if="p.type === 'number'" v-model="selectedRes.properties[p.name]" :controls="false" />
                    <el-input v-else v-model="selectedRes.properties[p.name]" />
                  </el-form-item>
                </template>
                <el-button type="danger" @click="deleteRes" class="full-width-btn">删除资源</el-button>
              </el-form>
            </div>
          </el-tab-pane>
          <el-tab-pane name="advanced" label="高级设置">
            <div class="property-content">
              <el-form label-position="top" size="small">
                <el-form-item label="画布宽度">
                  <el-input-number v-model="stageCfg.width" :min="800" :max="4000" :step="100" />
                </el-form-item>
                <el-form-item label="画布高度">
                  <el-input-number v-model="stageCfg.height" :min="600" :max="3000" :step="100" />
                </el-form-item>
              </el-form>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-drawer>
    </div>

    <!-- Hidden File Input -->
    <input ref="fileInput" type="file" accept="image/*" style="display: none" @change="onFile" />
    <input ref="runwayBgInput" type="file" accept="image/*" style="display: none" @change="onRunwayBgFile" />

    <!-- Create Dialog -->
    <el-dialog v-model="createDialog" title="新建图源" width="420px" class="create-dialog">
      <el-form :model="form" label-position="top">
        <el-form-item label="图源名称" required>
          <el-input v-model="form.name" placeholder="请输入图源名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选描述信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialog = false">取消</el-button>
        <el-button type="primary" @click="createSource">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, watch, nextTick, render, h } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Picture,
  Upload,
  ZoomIn,
  ZoomOut,
  Refresh,
  Check,
  House,
  Flag as ElFlag,
  Location,
  Menu,
  Grid,
  ArrowLeft,
  ArrowRight,
  Plus,
  Search,
  Delete,
  FolderOpened,
  Pointer,
  EditPen,
  PictureFilled,
  FullScreen,
  View,
  Hide,
  Share
} from '@element-plus/icons-vue'
import { Flag, Plane, DoorOpen, RectangleHorizontal } from 'lucide-vue-next'
import { useImageSourceStore } from '@/stores/imageSource'
import type { ImageSourceItem, ResourceItem, PathItem, PathPoint } from '@/types'

const store = useImageSourceStore()
const keyword = ref('')
const currentSource = ref<ImageSourceItem | null>(null)
const currentSourceId = ref<string>('')
const resources = ref<ResourceItem[]>([])
const selectedRes = ref<ResourceItem | null>(null)
const bgImage = ref<HTMLImageElement | null>(null)
const stageCfg = reactive({ width: 1, height: 1, scaleX: 1, scaleY: 1, x: 0, y: 0, draggable: false })
const konvaWrap = ref<HTMLElement | null>(null)
const stageRef = ref()
const fileInput = ref<HTMLInputElement | null>(null)
const createDialog = ref(false)
const form = reactive({ name: '', description: '' })
const dragType = ref<string | null>(null)
const dragPosition = ref<{ x: number; y: number } | null>(null)
const viewMode = ref<'list' | 'card'>('list')
const sidebarTab = ref<'resources' | 'paths'>('resources')
const propertyTab = ref<'basic' | 'advanced'>('basic')
const paths = ref<PathItem[]>([])
const selectedPathId = ref<string | null>(null)
const selectedPointIndex = ref<number | null>(null)
const drawMode = ref<'select' | 'path'>('select')
const hoveringPointIndex = ref<number | null>(null)
const lastPointer = ref<{ x: number; y: number } | null>(null)
const runwayBgInput = ref<HTMLInputElement | null>(null)
const isPanReady = ref(false)
const isPanning = ref(false)
const lastPanPosition = ref<{ x: number; y: number } | null>(null)

// Runway background image cache
const runwayBgImageCache = new Map<string, HTMLImageElement>()

// New state for floating resource panel
const resourcePanelVisible = ref(true)
const activeCollapseNames = ref(['facilities', 'terminal'])

// Computed for sorted sources by updatedAt
const sortedSources = computed(() => {
  return [...store.imageSources].sort((a, b) => {
    const timeA = a.updatedAt ? new Date(a.updatedAt).getTime() : 0
    const timeB = b.updatedAt ? new Date(b.updatedAt).getTime() : 0
    return timeB - timeA
  })
})

// Format time for display
const formatTime = (time?: string) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

// Handle source selection from dropdown
const onSourceSelect = (id: string) => {
  if (id) {
    selectSource(id)
  }
}

// Collapsible categories state (kept for backward compatibility)
const expandedCategories = reactive({
  runway: true,
  terminal: true
})

const toggleCategory = (category: 'runway' | 'terminal') => {
  expandedCategories[category] = !expandedCategories[category]
}

// Split resource types into categories
const runwayResources = [
  { id: 'runway', name: '跑道', icon: RectangleHorizontal },
  { id: 'runway_head', name: '跑道头', icon: Flag }
]

const terminalResources = [
  { id: 'stand', name: '机位', icon: Plane },
  { id: 'gate', name: '登机口', icon: DoorOpen }
]

const resourceTypes = [...runwayResources, ...terminalResources]

const filteredSources = computed(() => {
  if (!keyword.value) return store.imageSources
  return store.imageSources.filter((s) => s.name.includes(keyword.value))
})

const bgConfig = computed(() => {
  if (!bgImage.value) {
    return {
      image: undefined,
      width: stageCfg.width,
      height: stageCfg.height,
      opacity: 0.8,
      listening: false // 禁止点击，让点击事件穿透到 stage
    }
  }
  const img = bgImage.value
  // 背景图原始尺寸，左上角在 0,0 点
  return {
    image: img as any,
    width: img.width,
    height: img.height,
    x: 0,
    y: 0,
    opacity: 0.8,
    listening: false // 禁止点击，让点击事件穿透到 stage
  }
})

const rectCfg = (r: ResourceItem) => {
  const bgColor = r.properties?.backgroundColor || '#1E293B'
  const bgImage = r.properties?.backgroundImage ? getRunwayBgImage(r.properties.backgroundImage) : undefined
  const fillMode = r.properties?.fillMode || 'stretch'

  const config: Record<string, any> = {
    x: r.position.x,
    y: r.position.y,
    width: r.properties.width || 200,
    height: r.properties.height || 30,
    fill: bgImage ? undefined : bgColor,
    stroke: selectedRes.value?.id === r.id ? '#1890FF' : '#475569',
    strokeWidth: selectedRes.value?.id === r.id ? 2 : 1,
    shadowEnabled: selectedRes.value?.id === r.id,
    shadowColor: '#1890FF',
    shadowBlur: 10,
    draggable: true,
    perfectDrawEnabled: false,
    opacity: r.id === 'preview' ? 0.6 : 1
  }

  // Apply background image if available
  if (bgImage) {
    config.fillPatternImage = bgImage
    if (fillMode === 'tile') {
      config.fillPatternRepeat = 'repeat'
      config.fillPatternScale = { x: 1, y: 1 }
    } else {
      // Stretch mode - scale image to fit
      config.fillPatternRepeat = 'no-repeat'
      const scaleX = (r.properties.width || 200) / bgImage.width
      const scaleY = (r.properties.height || 30) / bgImage.height
      config.fillPatternScale = { x: scaleX, y: scaleY }
    }
  }

  return config
}

const circleCfg = (r: ResourceItem) => ({
  x: r.position.x,
  y: r.position.y,
  radius: 15,
  fill: '#52C41A',
  stroke: selectedRes.value?.id === r.id ? '#1890FF' : '#475569',
  strokeWidth: selectedRes.value?.id === r.id ? 2 : 1,
  shadowEnabled: selectedRes.value?.id === r.id,
  shadowColor: '#1890FF',
  shadowBlur: 10,
  draggable: true,
  perfectDrawEnabled: false
})

const textCfg = (r: ResourceItem) => {
  const titleColor = r.properties?.titleColor || '#ccc'
  const titlePosition = r.properties?.titlePosition || 'bottom'
  const width = r.properties?.width || 200
  const height = r.properties?.height || 30

  let x = r.position.x
  let y = r.position.y

  // Calculate position based on titlePosition
  if (titlePosition === 'top') {
    y = r.position.y - 18
  } else if (titlePosition === 'center') {
    y = r.position.y + height / 2 - 6
  } else {
    // bottom (default)
    y = r.position.y + height + 4
  }

  return {
    x: x,
    y: y,
    text: r.name || r.id,
    fontSize: 12,
    fill: titleColor,
    opacity: r.id === 'preview' ? 0.6 : 1,
    width: width,
    align: 'center',
    listening: false // 禁止点击，避免遮挡元素拖拽
  }
}

const selectedPath = computed(() => paths.value.find((p) => p.id === selectedPathId.value) || null)

const selectedPoint = computed(() => {
  if (!selectedPath.value || selectedPointIndex.value === null) return null
  return selectedPath.value.points[selectedPointIndex.value] || null
})

const pointTypeComputed = computed({
  get: () => (selectedPoint.value?.controlPoint1 || selectedPoint.value?.controlPoint2 ? 'smooth' : 'corner'),
  set: (val) => {
    if (!selectedPath.value || selectedPointIndex.value === null) return
    togglePointType(selectedPath.value, selectedPointIndex.value, val === 'smooth')
  }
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

const isEndpoint = computed(() => {
  if (!selectedPath.value || selectedPointIndex.value === null) return false
  return selectedPointIndex.value === 0 || selectedPointIndex.value === selectedPath.value.points.length - 1
})

// Computed for property drawer visibility (must be after selectedPath and selectedPoint)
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

watch(
  () => selectedPoint.value,
  (point) => {
    if (!point) return
    if (!Array.isArray(point.tags)) {
      point.tags = point.tag ? [point.tag] : []
    }
  },
  { flush: 'post' } // Defer to avoid blocking render
)

const flattenPathPoints = (points: PathPoint[]) => {
  const flat: number[] = []
  if (points.length === 0) return flat
  flat.push(points[0].x, points[0].y)
  for (let i = 1; i < points.length; i += 1) {
    const prev = points[i - 1]
    const curr = points[i]
    const cp1 = prev.controlPoint2 || { x: prev.x, y: prev.y }
    const cp2 = curr.controlPoint1 || { x: curr.x, y: curr.y }
    flat.push(cp1.x, cp1.y, cp2.x, cp2.y, curr.x, curr.y)
  }
  return flat
}

const pathLineCfg = (path: PathItem) => {
  const isSelected = selectedPathId.value === path.id
  return {
    points: flattenPathPoints(path.points),
    stroke: isSelected ? '#1890FF' : 'rgba(24, 144, 255, 0.5)',
    strokeWidth: path.width || 2,
    dash: isSelected ? [] : [8, 6],
    bezier: true,
    lineCap: 'round',
    lineJoin: 'round',
    hitStrokeWidth: 16,
    shadowEnabled: isSelected,
    shadowColor: '#1890FF',
    shadowBlur: isSelected ? 10 : 0,
    shadowOpacity: 0.4,
    perfectDrawEnabled: false,
    listening: true
  }
}

// Preview line configuration for path drawing mode
const previewLineConfig = computed(() => {
  // Only show preview when in path drawing mode and we have at least one point
  if (drawMode.value !== 'path' || !selectedPath.value || selectedPath.value.points.length === 0 || !lastPointer.value) {
    return null
  }

  const lastPoint = selectedPath.value.points[selectedPath.value.points.length - 1]
  const mousePos = lastPointer.value

  return {
    points: [lastPoint.x, lastPoint.y, mousePos.x, mousePos.y],
    stroke: 'rgba(24, 144, 255, 0.4)',
    strokeWidth: selectedPath.value.width || 2,
    dash: [6, 4],
    lineCap: 'round',
    lineJoin: 'round',
    perfectDrawEnabled: false,
    listening: false
  }
})

const pointCfg = (point: PathPoint, index: number) => {
  const isSelected = selectedPointIndex.value === index
  const isHover = hoveringPointIndex.value === index
  return {
    x: point.x,
    y: point.y,
    radius: isSelected ? 7 : 5,
    fill: '#0F172A',
    stroke: isSelected ? '#F97316' : '#1890FF',
    strokeWidth: 2,
    shadowEnabled: isHover || isSelected,
    shadowColor: isSelected ? '#F97316' : '#1890FF',
    shadowBlur: isHover || isSelected ? 10 : 0,
    draggable: true,
    perfectDrawEnabled: false
  }
}

const handleLineCfg = (anchor: { x: number; y: number }, cp: { x: number; y: number }) => ({
  points: [anchor.x, anchor.y, cp.x, cp.y],
  stroke: '#F97316',
  strokeWidth: 1,
  dash: [4, 4],
  listening: false
})

const handleDotCfg = (cp: { x: number; y: number }) => ({
  x: cp.x,
  y: cp.y,
  radius: 4,
  fill: '#ffffff',
  stroke: '#F97316',
  strokeWidth: 1,
  draggable: true,
  hitStrokeWidth: 10
})

const setDrawMode = (mode: 'select' | 'path') => {
  drawMode.value = mode
  selectedPointIndex.value = null
  if (mode === 'path') {
    selectedRes.value = null
  }
}

const startPathDrawing = () => {
  // Create a new path and enter path drawing mode
  createPath()
}

const createPath = () => {
  const id = `path_${Date.now()}`
  const path: PathItem = {
    id,
    name: `路径${paths.value.length + 1}`,
    points: [],
    width: 2,
    properties: { visible: true }
  }
  paths.value.push(path)
  selectedPathId.value = id
  selectedPointIndex.value = null
  drawMode.value = 'path'
}

const selectPath = (path: PathItem) => {
  selectedRes.value = null
  selectedPathId.value = path.id
  selectedPointIndex.value = null
}

// Handle click on path line - Alt+click inserts a point at click position
const onPathLineClick = (evt: any, path: PathItem) => {
  const nativeEvt = evt.evt
  if (nativeEvt && nativeEvt.altKey) {
    // Alt+click: insert point at click position
    const stage = evt.target.getStage()
    const worldPos = getStagePointerWorld(stage)
    if (!worldPos) return
    
    // Select the path first
    selectedRes.value = null
    selectedPathId.value = path.id
    
    // Find the best position to insert the point (closest segment)
    const insertIndex = findClosestSegmentIndex(path, worldPos)
    
    // Insert the new point
    const newPoint: PathPoint = { x: worldPos.x, y: worldPos.y }
    path.points.splice(insertIndex, 0, newPoint)
    selectedPointIndex.value = insertIndex
  } else {
    // Normal click: just select the path
    selectPath(path)
  }
}

// Find the closest segment index to insert a new point
const findClosestSegmentIndex = (path: PathItem, pos: { x: number; y: number }): number => {
  if (path.points.length < 2) return path.points.length
  
  let minDist = Infinity
  let bestIndex = 1
  
  for (let i = 0; i < path.points.length - 1; i++) {
    const p1 = path.points[i]
    const p2 = path.points[i + 1]
    const dist = pointToSegmentDistance(pos, p1, p2)
    if (dist < minDist) {
      minDist = dist
      bestIndex = i + 1
    }
  }
  
  return bestIndex
}

// Calculate distance from point to line segment
const pointToSegmentDistance = (
  p: { x: number; y: number },
  a: { x: number; y: number },
  b: { x: number; y: number }
): number => {
  const dx = b.x - a.x
  const dy = b.y - a.y
  const lengthSq = dx * dx + dy * dy
  
  if (lengthSq === 0) {
    // Segment is a point
    return Math.sqrt((p.x - a.x) ** 2 + (p.y - a.y) ** 2)
  }
  
  // Project point onto line, clamped to segment
  let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / lengthSq
  t = Math.max(0, Math.min(1, t))
  
  const projX = a.x + t * dx
  const projY = a.y + t * dy
  
  return Math.sqrt((p.x - projX) ** 2 + (p.y - projY) ** 2)
}

// Continue drawing from the end of the current path
const continuePathDrawing = () => {
  if (!selectedPath.value) return
  // Switch to path draw mode without creating a new path
  drawMode.value = 'path'
  selectedRes.value = null
  // Select the last point to continue from there
  if (selectedPath.value.points.length > 0) {
    selectedPointIndex.value = selectedPath.value.points.length - 1
  }
}

const deleteSelectedPath = () => {
  if (!selectedPath.value) return
  paths.value = paths.value.filter((p) => p.id !== selectedPath.value?.id)
  selectedPathId.value = null
  selectedPointIndex.value = null
}

const deletePath = (path: PathItem) => {
  if (selectedPathId.value === path.id) {
    selectedPathId.value = null
    selectedPointIndex.value = null
  }
  paths.value = paths.value.filter((p) => p.id !== path.id)
}

const togglePathVisibility = (path: PathItem) => {
  if (!path.properties) path.properties = {}
  path.properties.visible = path.properties.visible === false ? true : false
}

const selectPoint = (index: number) => {
  selectedPointIndex.value = index
}

const onPointHover = (index: number | null) => {
  hoveringPointIndex.value = index
}

const onPointDragEnd = (evt: any, path: PathItem, index: number) => {
  const { x, y } = evt.target.position()
  const point = path.points[index]
  const dx = x - point.x
  const dy = y - point.y
  point.x = x
  point.y = y
  if (point.controlPoint1) {
    point.controlPoint1.x += dx
    point.controlPoint1.y += dy
  }
  if (point.controlPoint2) {
    point.controlPoint2.x += dx
    point.controlPoint2.y += dy
  }
}

const togglePointType = (path: PathItem, index: number, forceSmooth?: boolean) => {
  const point = path.points[index]
  const isSmooth = !!(point.controlPoint1 || point.controlPoint2)
  const shouldBeSmooth = forceSmooth !== undefined ? forceSmooth : !isSmooth
  if (shouldBeSmooth) {
    point.controlPoint1 = { x: point.x - 20, y: point.y }
    point.controlPoint2 = { x: point.x + 20, y: point.y }
  } else {
    delete point.controlPoint1
    delete point.controlPoint2
  }
}

const onHandleDrag = (evt: any, point: PathPoint, type: 'controlPoint1' | 'controlPoint2') => {
  const { x, y } = evt.target.position()
  if (point[type]) {
    point[type]!.x = x
    point[type]!.y = y
  }
}

const removeSelectedPoint = () => {
  if (!selectedPath.value || selectedPointIndex.value === null) return
  selectedPath.value.points.splice(selectedPointIndex.value, 1)
  selectedPointIndex.value = null
}

const insertPointAtCursor = () => {
  if (!selectedPath.value || lastPointer.value === null) return
  const point = lastPointer.value
  const targetIndex = selectedPointIndex.value !== null ? selectedPointIndex.value + 1 : selectedPath.value.points.length
  selectedPath.value.points.splice(targetIndex, 0, { x: point.x, y: point.y })
  selectedPointIndex.value = targetIndex
}

const finishPath = () => {
  drawMode.value = 'select'
  selectedPointIndex.value = null
  if (selectedPath.value) {
    selectedPath.value.points.forEach((point) => {
      if (point.controlPoint2) {
        if (!point.controlPoint1) {
          point.controlPoint1 = { x: point.x, y: point.y }
        }
      }
    })
  }
}

const updateStageSize = () => {
  if (!konvaWrap.value) return
  const rect = konvaWrap.value.getBoundingClientRect()
  const prevWidth = stageCfg.width
  const prevHeight = stageCfg.height
  stageCfg.width = Math.max(1, Math.floor(rect.width))
  stageCfg.height = Math.max(1, Math.floor(rect.height))
  if (prevWidth && prevHeight) {
    stageCfg.x += (stageCfg.width - prevWidth) / 2
    stageCfg.y += (stageCfg.height - prevHeight) / 2
  }
}

const getStagePointerWorld = (stage: any) => {
  const pos = stage?.getPointerPosition?.()
  if (!pos) return null
  const stagePos = stage?.position?.() || { x: stageCfg.x, y: stageCfg.y }
  return {
    x: (pos.x - stagePos.x) / stageCfg.scaleX,
    y: (pos.y - stagePos.y) / stageCfg.scaleY
  }
}

const updatePanPosition = (stage: any) => {
  const pos = stage?.getPointerPosition?.()
  if (!pos || !lastPanPosition.value || !stage) return
  const dx = pos.x - lastPanPosition.value.x
  const dy = pos.y - lastPanPosition.value.y
  const nextX = stageCfg.x + dx
  const nextY = stageCfg.y + dy
  stage.position({ x: nextX, y: nextY })
  stage.batchDraw()
  stageCfg.x = nextX
  stageCfg.y = nextY
  lastPanPosition.value = { x: pos.x, y: pos.y }
}

const transformerBoundBoxFunc = (oldBox: any, newBox: any) => {
  const MIN = 20
  const MAX = 4000
  if (newBox.width < MIN || newBox.height < MIN || newBox.width > MAX || newBox.height > MAX) {
    return oldBox
  }
  newBox.width = Math.round(newBox.width / 10) * 10
  newBox.height = Math.round(newBox.height / 10) * 10
  return newBox
}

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
  // 判断是否点击空白区域：点击 stage 或 layer 都算空白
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
  const next = { x: point.x, y: point.y } as PathPoint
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

const onStageDoubleClick = () => {
  if (drawMode.value !== 'path') return
  if (!selectedPath.value || selectedPath.value.points.length < 2) return
  finishPath()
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
  const last = selectedPath.value.points[selectedPath.value.points.length - 1]
  if (!last.controlPoint2) {
    last.controlPoint2 = { x: point.x, y: point.y }
  } else {
    last.controlPoint2.x = point.x
    last.controlPoint2.y = point.y
  }
}

const extraProps = (type: string) => {
  const props: Record<string, any[]> = {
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

const openCreate = () => {
  form.name = ''
  form.description = ''
  createDialog.value = true
}

const createSource = async () => {
  if (!form.name) return ElMessage.warning('请输入名称')
  const res = await store.createImageSource({ name: form.name, description: form.description })
  currentSource.value = res
  resources.value = res.config?.resources || []
  paths.value = res.config?.paths || []
  createDialog.value = false
  ElMessage.success('创建成功')
}

const selectSource = async (id: string) => {
  const s = store.imageSources.find((i) => i.id === id)
  if (!s) return
  currentSource.value = JSON.parse(JSON.stringify(s))
  currentSourceId.value = id
  resources.value = currentSource.value.config?.resources || []
  paths.value = currentSource.value.config?.paths || []
  selectedRes.value = null
  selectedPathId.value = null
  selectedPointIndex.value = null
  stageCfg.scaleX = currentSource.value.config?.scale || 1
  stageCfg.scaleY = currentSource.value.config?.scale || 1
  updateStageSize()
  stageCfg.x = currentSource.value.config?.offsetX ?? 0
  stageCfg.y = currentSource.value.config?.offsetY ?? 0
  if (currentSource.value.backgroundImage) {
    await loadBg(currentSource.value.backgroundImage)
  } else {
    bgImage.value = null
  }
}

const removeSource = async (id: string) => {
  await store.deleteImageSource(id)
  if (currentSource.value?.id === id) {
    currentSource.value = null
    resources.value = []
    selectedRes.value = null
    bgImage.value = null
  }
}

const onDragStart = (e: DragEvent, r: { id: string; name: string }) => {
  dragType.value = r.id
  e.dataTransfer?.setData('text/plain', r.id)
  // Hide default drag image to prevent double ghost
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
    resources.value.push(item)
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

const transformerRef = ref()
const resRefs: Record<string, any> = {}

const setResRef = (el: any, res: ResourceItem) => {
  if (el) {
    resRefs[res.id] = el.getNode()
  }
}

const DROPLET_PATH = 'M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z'

const iconUrlCache = new Map<string, HTMLImageElement>()

const getIconImage = (type: string, color: string = '#ffffff') => {
  const key = `${type}_${color}`
  if (iconUrlCache.has(key)) return iconUrlCache.get(key)

  let iconComp = null
  if (type === 'runway_head') iconComp = Flag
  else if (type === 'stand') iconComp = Plane
  else if (type === 'gate') iconComp = DoorOpen

  if (!iconComp) return undefined

  // Create SVG string
  const div = document.createElement('div')
  // Render icon with specific color
  const vnode = h(iconComp, { size: 24, color: color, strokeWidth: 2 })
  render(vnode, div)
  const svgHtml = div.innerHTML
  const url = 'data:image/svg+xml;base64,' + btoa(svgHtml)

  const img = new Image()
  img.src = url
  iconUrlCache.set(key, img)
  return img
}

const dropletCfg = (res: ResourceItem) => {
  const isSelected = selectedRes.value?.id === res.id
  const scaleVal = (res.properties?.iconScale ?? 1) * 2
  // Make droplet white so the colored icon pops
  const fillColor = '#FFFFFF'
  return {
    data: DROPLET_PATH,
    scale: { x: scaleVal, y: scaleVal },
    fill: fillColor,
    stroke: isSelected ? '#1890FF' : '#475569',
    strokeWidth: isSelected ? 1 : 0.5,
    offsetX: 12,
    offsetY: 22,
    shadowEnabled: isSelected,
    shadowColor: '#1890FF',
    shadowBlur: 10,
    opacity: res.id === 'preview' ? 0.6 : 1
  }
}

const iconCfg = (res: ResourceItem) => {
  const color = res.properties?.iconColor ?? '#52C41A'
  const img = getIconImage(res.type, color)
  const scaleVal = res.properties?.iconScale ?? 1
  return {
    image: img,
    width: 20 * scaleVal,
    height: 20 * scaleVal,
    offsetX: 10 * scaleVal,
    offsetY: 10 * scaleVal,
    x: 0,
    y: -26 * scaleVal,
    opacity: res.id === 'preview' ? 0.6 : 1
  }
}

const iconTextCfg = (res: ResourceItem) => {
  const titleColor = res.properties?.titleColor || '#ccc'
  const titlePosition = res.properties?.titlePosition || 'bottom'
  const scaleVal = res.properties?.iconScale ?? 1

  // For icon-based resources, position is relative to the group center
  // The droplet icon extends from about -44 (top) to 0 (bottom tip)
  let y = 10 // default bottom position

  if (titlePosition === 'top') {
    y = -50 * scaleVal
  } else if (titlePosition === 'center') {
    y = -22 * scaleVal
  } else {
    // bottom (default)
    y = 10
  }

  return {
    x: -30,
    y: y,
    text: res.name || res.id,
    fontSize: 12,
    fill: titleColor,
    align: 'center',
    width: 60,
    opacity: res.id === 'preview' ? 0.6 : 1,
    listening: false // 禁止点击，避免遮挡元素拖拽
  }
}

const updateTransformer = () => {
  nextTick(() => {
    const tr = transformerRef.value?.getNode()
    if (!tr) return

    if (selectedRes.value && selectedRes.value.type === 'runway') {
      const node = resRefs[selectedRes.value.id]
      if (node) {
        tr.nodes([node])
        tr.getLayer().batchDraw()
        return
      }
    }
    tr.nodes([])
    tr.getLayer().batchDraw()
  })
}

watch(() => selectedRes.value, updateTransformer)

watch(() => drawMode.value, updateCursorState)

const onTransformEnd = (e: any, res: ResourceItem) => {
  const node = e.target
  const scaleX = node.scaleX()
  const scaleY = node.scaleY()

  node.scaleX(1)
  node.scaleY(1)

  res.properties.width = Math.round(node.width() * scaleX)
  res.properties.height = Math.round(node.height() * scaleY)
  res.position.x = node.x()
  res.position.y = node.y()
}

const selectRes = (res: ResourceItem) => {
  selectedRes.value = res
  selectedPathId.value = null
  selectedPointIndex.value = null
}

const onDragEnd = (evt: any, res: ResourceItem) => {
  const { x, y } = evt.target.position()
  res.position.x = x
  res.position.y = y
}

const deleteRes = () => {
  if (!selectedRes.value) return
  resources.value = resources.value.filter((r) => r.id !== selectedRes.value?.id)
  selectedRes.value = null
}

const zoom = (factor: number) => {
  stageCfg.scaleX = clamp(stageCfg.scaleX * factor, 0.5, 2)
  stageCfg.scaleY = stageCfg.scaleX
  updateCursorState()
}

const resetZoom = () => {
  stageCfg.scaleX = 1
  stageCfg.scaleY = 1
  stageCfg.x = 0
  stageCfg.y = 0
  updateCursorState()
}

// Ctrl+滚轮缩放画布
const onWheel = (e: WheelEvent) => {
  // 只处理 Ctrl+滚轮
  if (!e.ctrlKey) return
  
  // 阻止浏览器默认缩放行为
  e.preventDefault()
  e.stopPropagation()
  
  const stage = stageRef.value?.getStage()
  if (!stage) return
  
  // 获取鼠标在 stage 中的位置
  const pointer = stage.getPointerPosition()
  if (!pointer) return
  
  // 计算缩放因子
  const scaleBy = 1.1
  const oldScale = stageCfg.scaleX
  const newScale = e.deltaY < 0 
    ? clamp(oldScale * scaleBy, 0.1, 5) 
    : clamp(oldScale / scaleBy, 0.1, 5)
  
  // 以鼠标位置为中心缩放
  const mousePointTo = {
    x: (pointer.x - stageCfg.x) / oldScale,
    y: (pointer.y - stageCfg.y) / oldScale
  }
  
  stageCfg.scaleX = newScale
  stageCfg.scaleY = newScale
  stageCfg.x = pointer.x - mousePointTo.x * newScale
  stageCfg.y = pointer.y - mousePointTo.y * newScale
  
  updateCursorState()
}

const clamp = (v: number, min: number, max: number) => Math.min(Math.max(v, min), max)

const triggerUpload = () => {
  fileInput.value?.click()
}

const onFile = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return
  const formData = new FormData()
  formData.append('file', file)
  const res = await store.uploadImage(formData)
  if (currentSource.value) currentSource.value.backgroundImage = res.path || res.url || res
  await loadBg(currentSource.value?.backgroundImage || '')
  target.value = ''
}

const loadBg = async (url: string) => {
  return new Promise<void>((resolve, reject) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      bgImage.value = img
      resolve()
    }
    img.onerror = reject
    img.src = url
  })
}

const onStagePointerUp = () => {
  if (!isPanReady.value) return
  isPanning.value = false
  lastPanPosition.value = null
  updateCursorState()
}

function updateCursorState() {
  if (!konvaWrap.value) return
  if (isPanning.value) {
    konvaWrap.value.style.cursor = 'grabbing'
    return
  }
  if (isPanReady.value) {
    konvaWrap.value.style.cursor = 'grab'
    return
  }
  konvaWrap.value.style.cursor = drawMode.value === 'path' ? 'crosshair' : 'default'
}

// Runway background image functions
const triggerRunwayBgUpload = () => {
  runwayBgInput.value?.click()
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
  // Preload and cache the image
  loadRunwayBgImage(imagePath)
  target.value = ''
}

const clearRunwayBgImage = () => {
  if (selectedRes.value) {
    selectedRes.value.properties.backgroundImage = undefined
    selectedRes.value.properties.fillMode = undefined
  }
}

const loadRunwayBgImage = (url: string): HTMLImageElement | null => {
  if (!url) return null
  if (runwayBgImageCache.has(url)) {
    return runwayBgImageCache.get(url) || null
  }
  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => {
    runwayBgImageCache.set(url, img)
    // Force re-render by triggering reactivity
    resources.value = [...resources.value]
  }
  img.src = url
  return null
}

const getRunwayBgImage = (url: string): HTMLImageElement | undefined => {
  if (!url) return undefined
  if (runwayBgImageCache.has(url)) {
    return runwayBgImageCache.get(url)
  }
  loadRunwayBgImage(url)
  return undefined
}

const saveSource = async () => {
  if (!currentSource.value) return ElMessage.warning('请选择图源')
  const payload = {
    name: currentSource.value.name,
    description: currentSource.value.description,
    backgroundImage: currentSource.value.backgroundImage,
    config: {
      scale: stageCfg.scaleX,
      offsetX: stageCfg.x,
      offsetY: stageCfg.y,
      resources: resources.value,
      paths: paths.value
    }
  }
  await store.updateImageSource(currentSource.value.id, payload)
  ElMessage.success('已保存')
  await store.fetchImageSources()
  const refreshed = store.imageSources.find((i) => i.id === currentSource.value?.id)
  if (refreshed) currentSource.value = JSON.parse(JSON.stringify(refreshed))
}

const initData = async () => {
  await store.fetchImageSources()
  if (store.imageSources.length > 0) {
    const firstId = sortedSources.value[0]?.id || store.imageSources[0].id
    currentSourceId.value = firstId
    await selectSource(firstId)
  }
}

const onKeydown = (evt: KeyboardEvent) => {
  if (evt.key === ' ' && !isPanReady.value) {
    evt.preventDefault()
    isPanReady.value = true
    updateCursorState()
    return
  }
  if (!selectedPath.value) return
  if (evt.key === 'Delete') {
    if (selectedPointIndex.value !== null) {
      selectedPath.value.points.splice(selectedPointIndex.value, 1)
      selectedPointIndex.value = null
    } else if (selectedPathId.value) {
      deleteSelectedPath()
    }
  }
  if (evt.key === 'Insert') {
    if (selectedPath.value) {
      insertPointAtCursor()
    }
  }
}

const onKeyup = (evt: KeyboardEvent) => {
  if (evt.key === ' ') {
    isPanReady.value = false
    isPanning.value = false
    updateCursorState()
  }
}

onMounted(() => {
  initData()
  updateStageSize()
  updateCursorState()
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('keyup', onKeyup)
  window.addEventListener('resize', updateStageSize)
  // 在画布容器上监听滚轮事件，使用 passive: false 以允许 preventDefault
  konvaWrap.value?.addEventListener('wheel', onWheel, { passive: false })
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('keyup', onKeyup)
  window.removeEventListener('resize', updateStageSize)
  konvaWrap.value?.removeEventListener('wheel', onWheel)
})
</script>

<style scoped>
/* Page Layout */
.image-source-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--app-bg-color);
  color: var(--text-color);
}

/* Top Navigation Bar */
.top-nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.back-btn {
  font-size: 18px;
  color: var(--text-color-secondary);
}

.app-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-color);
}

/* Source Selector Dropdown */
.source-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-dropdown {
  width: 280px;
}

.source-dropdown :deep(.el-input__wrapper) {
  background: var(--card-bg);
  border-color: var(--border-color);
}

.source-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.source-option-name {
  font-size: 13px;
  color: var(--text-color);
}

.source-option-time {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.add-source-btn {
  padding: 8px;
}

.source-tag {
  background: var(--primary-bg);
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.nav-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.step-progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--border-color);
  color: var(--text-color-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.step.active .step-dot {
  background: var(--primary-color);
  color: #fff;
}

.step-label {
  font-size: 13px;
  color: var(--text-color-secondary);
}

.step.active .step-label {
  color: var(--primary-color);
  font-weight: 500;
}

.step-line {
  width: 40px;
  height: 2px;
  background: var(--border-color);
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* Main Content */
.main-content {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  position: relative;
}

/* Left Sidebar */
.left-sidebar {
  width: 260px;
  background: var(--panel-bg-color);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.sidebar-section {
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

.sidebar-section.flex-1 {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-bottom: none;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.section-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-color);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.search-input {
  margin-bottom: 12px;
}

.source-list {
  margin-top: 8px;
}

.source-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 4px;
}

.source-item:hover {
  background: var(--hover-bg);
}

.source-item.active {
  background: var(--active-bg);
  border-left: 2px solid var(--primary-color);
}

.source-icon {
  color: var(--primary-color);
}

.source-name {
  flex: 1;
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
}

.source-item:hover .delete-btn {
  opacity: 1;
}

/* Resource Tabs */
.resource-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.resource-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

/* Category Groups */
.category-group {
  margin-bottom: 8px;
}

.category-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 4px;
  cursor: pointer;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-color-secondary);
  transition: color 0.2s;
}

.category-header:hover {
  color: var(--primary-color);
}

.expand-icon {
  transition: transform 0.2s;
  font-size: 12px;
}

.expand-icon.expanded {
  transform: rotate(90deg);
}

.category-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  padding: 4px 0;
}

.resource-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 12px 8px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 4px;
  cursor: grab;
  transition: all 0.2s;
}

.resource-card:hover {
  border-color: var(--primary-color);
  background: var(--hover-bg);
  box-shadow: var(--cyber-glow);
}

.resource-icon {
  font-size: 24px;
  color: var(--text-color-secondary);
  margin-bottom: 6px;
}

.resource-card:hover .resource-icon {
  color: var(--primary-color);
}

.resource-name {
  font-size: 11px;
  color: var(--text-color-secondary);
}

/* Path Section */
.path-section {
  padding: 8px 0;
}

.path-header {
  margin-bottom: 12px;
}

.path-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 4px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.path-card:hover {
  border-color: var(--primary-color);
}

.path-card.active {
  border-color: var(--primary-color);
  background: var(--active-bg);
}

.path-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.path-name {
  font-size: 13px;
  font-weight: 500;
}

.path-meta {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.path-actions {
  display: flex;
  gap: 4px;
}

/* Import Button */
.import-btn {
  margin: 16px;
  width: calc(100% - 32px);
}

/* Canvas Area */
.canvas-area {
  flex: 1;
  position: relative;
  height: 100%;
  min-height: 0; /* Allow flex shrinking for proper absolute child bounds */
  background: var(--canvas-bg);
  overflow: hidden;
}

/* Floating Resource Panel */
.floating-resource-panel {
  position: absolute;
  top: 16px;
  left: 16px;
  bottom: 16px;
  z-index: 100;
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
  height: auto;
  max-height: calc(100% - 32px); /* parent height - margins */
}

.floating-resource-panel.collapsed {
  left: -260px;
}

/* Panel Toggle Button */
.panel-toggle-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  left: 0;
  z-index: 101;
  width: 20px;
  height: 60px;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-left: none;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-color-secondary);
  transition: all 0.3s ease;
}

.panel-toggle-btn.panel-open {
  left: 256px;
  border-radius: 0 8px 8px 0;
  border-left: none;
}

.panel-toggle-btn:hover {
  color: var(--primary-color);
  background: rgba(24, 144, 255, 0.1);
}

.panel-content {
  width: 240px;
  max-height: 100%;
  min-height: 0;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

.panel-title {
  padding: 12px 16px;
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-color);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

/* Resource Collapse */
.resource-collapse {
  flex: 1;
  overflow-y: overlay;
  overflow-x: hidden;
  border: none;
  min-height: 0; /* Allow flex shrinking */
  scrollbar-gutter: stable;
  --el-collapse-header-bg-color: transparent;
  --el-collapse-content-bg-color: transparent;
}

@supports not (overflow-y: overlay) {
  .resource-collapse {
    overflow-y: auto;
  }
}

/* Scrollbar styling - only visible on hover/scroll */
.resource-collapse::-webkit-scrollbar {
  width: 6px;
}

.resource-collapse::-webkit-scrollbar-track {
  background: transparent;
}

.resource-collapse::-webkit-scrollbar-thumb {
  background: transparent;
  border-radius: 3px;
  transition: background 0.3s ease;
}

.resource-collapse:hover::-webkit-scrollbar-thumb,
.resource-collapse:focus-within::-webkit-scrollbar-thumb,
.resource-collapse:active::-webkit-scrollbar-thumb {
  background: rgba(100, 116, 139, 0.4);
}

.resource-collapse::-webkit-scrollbar-thumb:hover {
  background: rgba(100, 116, 139, 0.5);
}

.resource-collapse :deep(.el-collapse-item__header) {
  background: transparent;
  border-bottom: 1px solid var(--border-color);
  color: var(--text-color);
  font-size: 12px;
  font-weight: 500;
  padding: 0 16px;
  height: 40px;
}

.resource-collapse :deep(.el-collapse-item__wrap) {
  background: transparent;
  border-bottom: 1px solid var(--border-color);
}

.resource-collapse :deep(.el-collapse-item__content) {
  padding: 12px 16px;
  background: transparent;
}

.path-list {
  margin-top: 12px;
}

.floating-resource-panel .import-btn {
  margin: 12px 16px;
  width: calc(100% - 32px);
}

.canvas-container {
  width: 100%;
  height: 100%;
  background-image: var(--canvas-grid-16);
  background-size: 16px 16px;
}

/* Spacebar pan mode styling */
.canvas-container.mode-path {
  cursor: crosshair;
}

.canvas-container.pan-ready {
  cursor: grab;
  box-shadow: inset 0 0 0 2px rgba(24, 144, 255, 0.25);
}

.canvas-container.pan-active {
  cursor: grabbing;
  box-shadow:
    inset 0 0 0 2px rgba(24, 144, 255, 0.4),
    inset 0 0 40px rgba(24, 144, 255, 0.08);
}

.canvas-container.pan-ready :deep(canvas),
.canvas-container.pan-active :deep(canvas) {
  cursor: inherit !important;
}

/* Floating Toolbar */
.floating-toolbar {
  position: absolute;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.4);
}

/* Zoom Controls */
.zoom-controls {
  position: absolute;
  bottom: 20px;
  right: 20px;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  background: rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
}

.zoom-value {
  font-size: 12px;
  font-family: monospace;
  color: var(--text-color-secondary);
  min-width: 40px;
  text-align: center;
}

/* Right Panel - kept for backward compatibility */
.right-panel {
  width: 320px;
  background: var(--panel-bg-color);
  border-left: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.panel-header {
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
  font-size: 14px;
  font-weight: 600;
  color: var(--primary-color);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* Property Drawer */
.property-drawer :deep(.el-drawer) {
  background: #0F172A; /* 100% 不透明背景 */
}

.property-drawer :deep(.el-drawer__header) {
  margin-bottom: 0;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
  color: var(--primary-color);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.property-drawer :deep(.el-drawer__body) {
  padding: 0;
}

.property-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.property-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 16px;
}

.property-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

.property-content {
  padding: 16px;
}

.property-content.empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.hint-box {
  margin: 16px 0;
  padding: 12px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-left: 2px solid var(--primary-color);
  border-radius: 4px;
}

.hint-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-bottom: 6px;
}

.hint-item:last-child {
  margin-bottom: 0;
}

.hint-item kbd {
  background: var(--app-bg-color);
  border: 1px solid var(--border-color);
  border-radius: 3px;
  padding: 2px 6px;
  font-family: monospace;
  font-size: 10px;
}

.hint-item span {
  margin-left: auto;
  color: var(--text-color);
}

.full-width-btn {
  width: 100%;
  margin-top: 16px;
}

.continue-draw-btn {
  margin-top: 8px;
}

.continue-draw-btn + .full-width-btn {
  margin-top: 8px;
  margin-left: 0; /* Override Element Plus .el-button + .el-button default 12px margin */
}

.mr-1 {
  margin-right: 4px;
}

/* Background Image Upload */
.bg-image-upload {
  display: flex;
  gap: 8px;
  align-items: center;
}

.bg-preview {
  margin-top: 8px;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  overflow: hidden;
  max-height: 80px;
}

.bg-preview img {
  width: 100%;
  height: auto;
  max-height: 80px;
  object-fit: cover;
  display: block;
}

/* Dialog */
.create-dialog :deep(.el-dialog) {
  background: var(--panel-bg-color);
}

/* Utility */
.ml-1 {
  margin-left: 4px;
}

/* Drawer wrapper to prevent overlay blocking */
.drawer-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 2000;
}
.drawer-wrapper :deep(.el-overlay) {
  position: absolute;
  background-color: transparent !important;
  pointer-events: none !important;
}
.drawer-wrapper :deep(.el-drawer) {
  pointer-events: auto;
}
</style>
