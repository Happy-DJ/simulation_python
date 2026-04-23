<template>
  <div
    class="canvas-container"
    :class="{
      'mode-path': drawMode === 'path',
      'pan-ready': isPanReady && !isPanning,
      'pan-active': isPanning
    }"
    :style="{ backgroundPosition: bgPosition }"
    ref="konvaWrap"
    @dragover.prevent="$emit('drag-over', $event)"
    @dragleave="$emit('drag-leave')"
    @drop="$emit('drop', $event)"
  >
    <v-stage
      :config="stageCfg"
      ref="stageRef"
      @mousedown="$emit('stage-pointer-down', $event)"
      @mousemove="$emit('stage-pointer-move', $event)"
      @mouseup="$emit('stage-pointer-up', $event)"
      @dblclick="$emit('stage-dblclick')"
    >
      <v-layer>
        <v-image v-if="bgImage" :config="bgConfig" />
        <template v-for="path in paths" :key="path.id">
          <v-line
            v-if="path.properties?.visible !== false"
            :config="pathLineCfg(path)"
            @click="$emit('path-line-click', $event, path)"
          />
          <template v-if="selectedPathId === path.id">
            <v-circle
              v-for="(pt, idx) in path.points"
              :key="idx"
              :config="pointCfg(pt, idx)"
              @mousedown="$emit('select-point', idx)"
              @dragend="$emit('point-drag-end', $event, path, idx)"
              @mouseenter="$emit('point-hover', idx)"
              @mouseleave="$emit('point-hover', null)"
              @click="$emit('select-point', idx)"
            />
            <template v-if="selectedPointIndex !== null && path.points[selectedPointIndex]">
              <template v-if="path.points[selectedPointIndex].controlPoint1">
                <v-line
                  :config="handleLineCfg(path.points[selectedPointIndex], path.points[selectedPointIndex].controlPoint1!)"
                />
                <v-circle
                  :config="handleDotCfg(path.points[selectedPointIndex].controlPoint1!)"
                  @dragmove="$emit('handle-drag', $event, path.points[selectedPointIndex], 'controlPoint1')"
                />
              </template>
              <template v-if="path.points[selectedPointIndex].controlPoint2">
                <v-line
                  :config="handleLineCfg(path.points[selectedPointIndex], path.points[selectedPointIndex].controlPoint2!)"
                />
                <v-circle
                  :config="handleDotCfg(path.points[selectedPointIndex].controlPoint2!)"
                  @dragmove="$emit('handle-drag', $event, path.points[selectedPointIndex], 'controlPoint2')"
                />
              </template>
            </template>
          </template>
        </template>
        <template v-if="previewResource">
          <!-- 区域类型组件（runway, bindarea 等）显示为矩形 -->
          <template v-if="isAreaType(previewResource.type)">
            <v-rect :config="rectCfg(previewResource)" />
            <v-text :config="textCfg(previewResource)" />
          </template>
          <v-group v-else :config="{ x: previewResource.position.x, y: previewResource.position.y }">
            <v-path :config="dropletCfg(previewResource)" />
            <v-image :config="iconCfg(previewResource)" />
          </v-group>
        </template>
        <template v-for="res in resources" :key="res.id">
          <!-- 区域类型组件（runway, bindarea 等）显示为矩形 -->
          <template v-if="isAreaType(res.type)">
            <v-rect
              :config="rectCfg(res)"
              :ref="(el: unknown) => setResRef(el, res)"
              @click="$emit('select-resource', res)"
              @dragend="$emit('resource-drag-end', $event, res)"
              @transformend="$emit('resource-transform-end', $event, res)"
            />
            <v-text :config="textCfg(res)" />
          </template>
          <!-- 点位类型组件显示为水滴 -->
          <v-group
            v-else
            :config="{ x: res.position.x, y: res.position.y, draggable: true }"
            @click="$emit('select-resource', res)"
            @dragend="$emit('resource-drag-end', $event, res)"
          >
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
            enabledAnchors: [
              'top-left',
              'top-center',
              'top-right',
              'middle-left',
              'middle-right',
              'bottom-left',
              'bottom-center',
              'bottom-right'
            ],
            borderStroke: transformerColors.borderStroke,
            borderStrokeWidth: transformerColors.borderStrokeWidth,
            anchorStroke: transformerColors.anchorStroke,
            anchorFill: transformerColors.anchorFill,
            anchorSize: transformerColors.anchorSize,
            anchorCornerRadius: transformerColors.anchorCornerRadius
          }"
        />
        <!-- Preview line during path drawing -->
        <v-line v-if="previewLineConfig" :config="previewLineConfig" />
      </v-layer>
    </v-stage>

    <!-- Floating Bottom Toolbar -->
    <div class="floating-toolbar">
      <el-button-group>
        <el-tooltip content="选择工具" placement="top">
          <el-button :type="drawMode === 'select' ? 'primary' : 'default'" @click="$emit('set-draw-mode', 'select')">
            <el-icon><Pointer /></el-icon>
          </el-button>
        </el-tooltip>
        <el-tooltip content="绘制路径" placement="top">
          <el-button :type="drawMode === 'path' ? 'primary' : 'default'" @click="$emit('start-path')">
            <el-icon><Share /></el-icon>
          </el-button>
        </el-tooltip>
      </el-button-group>
      <el-divider direction="vertical" />
      <el-tooltip content="上传背景图" placement="top">
        <el-button @click="$emit('trigger-upload')">
          <el-icon><PictureFilled /></el-icon>
        </el-button>
      </el-tooltip>
      <template v-if="drawMode === 'path'">
        <el-divider direction="vertical" />
        <el-button type="success" @click="$emit('finish-path')">完成路径</el-button>
      </template>
    </div>

    <!-- Zoom Controls (Bottom Right) -->
    <div class="zoom-controls">
      <span class="zoom-value">{{ Math.round(stageCfg.scaleX * 100) }}%</span>
      <el-button text size="small" @click="$emit('zoom', 1.2)">
        <el-icon><ZoomIn /></el-icon>
      </el-button>
      <el-button text size="small" @click="$emit('zoom', 1 / 1.2)">
        <el-icon><ZoomOut /></el-icon>
      </el-button>
      <el-button text size="small" @click="$emit('reset-zoom')">
        <el-icon><FullScreen /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import type { PropType } from 'vue'
import {
  Pointer,
  Share,
  PictureFilled,
  ZoomIn,
  ZoomOut,
  FullScreen
} from '@element-plus/icons-vue'
import type { PathItem, PathPoint, ResourceItem, KonvaStageRef, KonvaStageEvent, KonvaPathLineClickEvent, KonvaNodeRef, KonvaPointDragEvent, KonvaDragEndEvent, KonvaTransformEvent } from '@/types'
import type { BgConfig, StageCfg } from './composables/useImageSourceCanvas'

type LineConfig = Record<string, unknown>

type TransformerBox = { x: number; y: number; width: number; height: number }

// Emits
defineEmits<{
  (e: 'stage-pointer-down', evt: KonvaStageEvent): void
  (e: 'stage-pointer-move', evt: KonvaStageEvent): void
  (e: 'stage-pointer-up', evt: KonvaStageEvent): void
  (e: 'stage-dblclick'): void
  (e: 'path-line-click', evt: KonvaPathLineClickEvent, path: PathItem): void
  (e: 'point-drag-end', evt: KonvaPointDragEvent, path: PathItem, index: number): void
  (e: 'point-hover', index: number | null): void
  (e: 'select-point', index: number): void
  (e: 'select-resource', res: ResourceItem): void
  (e: 'resource-drag-end', evt: KonvaDragEndEvent, res: ResourceItem): void
  (e: 'resource-transform-end', evt: KonvaTransformEvent, res: ResourceItem): void
  (e: 'handle-drag', evt: KonvaPointDragEvent, point: PathPoint, type: 'controlPoint1' | 'controlPoint2'): void
  (e: 'drop', evt: DragEvent): void
  (e: 'drag-over', evt: DragEvent): void
  (e: 'drag-leave'): void
  (e: 'set-draw-mode', mode: 'select' | 'path'): void
  (e: 'start-path'): void
  (e: 'finish-path'): void
  (e: 'zoom', scale: number): void
  (e: 'reset-zoom'): void
  (e: 'trigger-upload'): void
}>()

// Props
const props = defineProps({
  stageCfg: {
    type: Object as PropType<StageCfg>,
    required: true
  },
  bgImage: {
    type: Object as PropType<HTMLImageElement | null>,
    default: null
  },
  bgConfig: {
    type: Object as PropType<BgConfig>,
    required: true
  },
  resources: {
    type: Array as PropType<ResourceItem[]>,
    default: () => []
  },
  paths: {
    type: Array as PropType<PathItem[]>,
    default: () => []
  },
  selectedRes: {
    type: Object as PropType<ResourceItem | null>,
    default: null
  },
  selectedPathId: {
    type: String as PropType<string | null>,
    default: null
  },
  selectedPointIndex: {
    type: Number as PropType<number | null>,
    default: null
  },
  drawMode: {
    type: String as PropType<'select' | 'path'>,
    default: 'select'
  },
  previewResource: {
    type: Object as PropType<ResourceItem | null>,
    default: null
  },
  previewLineConfig: {
    type: Object as PropType<LineConfig | null>,
    default: null
  },
  isPanReady: {
    type: Boolean,
    default: false
  },
  isPanning: {
    type: Boolean,
    default: false
  },
  pathLineCfg: {
    type: Function,
    required: true
  },
  pointCfg: {
    type: Function,
    required: true
  },
  handleLineCfg: {
    type: Function,
    required: true
  },
  handleDotCfg: {
    type: Function,
    required: true
  },
  rectCfg: {
    type: Function,
    required: true
  },
  textCfg: {
    type: Function,
    required: true
  },
  dropletCfg: {
    type: Function,
    required: true
  },
  iconCfg: {
    type: Function,
    required: true
  },
  iconTextCfg: {
    type: Function,
    required: true
  },
  transformerBoundBoxFunc: {
    type: Function as PropType<(oldBox: TransformerBox, newBox: TransformerBox) => TransformerBox>,
    default: (_oldBox: TransformerBox, newBox: TransformerBox) => newBox
  }
})

// Refs
const konvaWrap = ref<HTMLElement | null>(null)
const stageRef = ref<KonvaStageRef | null>(null)
const transformerRef = ref<KonvaNodeRef | null>(null)
const resRefs = ref<Record<string, KonvaNodeRef>>({})

const isKonvaNodeRef = (value: unknown): value is KonvaNodeRef => {
  return typeof value === 'object' && value !== null && 'getNode' in value
}

const setResRef = (el: KonvaNodeRef | null | unknown, res: ResourceItem) => {
  if (isKonvaNodeRef(el)) {
    resRefs.value[res.id] = el
  }
}

const getResNode = (id: string) => {
  return resRefs.value[id]
}

const bgPosition = computed(() => {
  return `${props.stageCfg.x}px ${props.stageCfg.y}px`
})

// 主题检测与 transformer 颜色配置
const isDarkTheme = ref(false)

// 判断组件是否为区域类型（显示为矩形）
const isAreaType = (type: string): boolean => {
  // runway 和 bindarea 开头的类型都是区域类型
  return type === 'runway' || type.startsWith('bindarea')
}

const updateThemeState = () => {
  isDarkTheme.value = document.documentElement.classList.contains('dark-theme')
}

// Transformer 颜色配置 - 根据主题动态调整
const transformerColors = computed(() => {
  if (isDarkTheme.value) {
    // 深色主题：使用更亮的蓝色，增强对比度和科技感
    return {
      borderStroke: '#4da3ff',      // 亮蓝色边框
      borderStrokeWidth: 2,
      anchorStroke: '#4da3ff',      // 亮蓝色锚点边框
      anchorFill: '#0d1a2d',        // 深色背景填充
      anchorSize: 10,
      anchorCornerRadius: 2
    }
  } else {
    // 浅色主题：使用品牌主色
    return {
      borderStroke: '#1770E5',      // 卓航蓝边框
      borderStrokeWidth: 2,
      anchorStroke: '#1770E5',      // 卓航蓝锚点边框
      anchorFill: '#ffffff',        // 白色填充
      anchorSize: 10,
      anchorCornerRadius: 2
    }
  }
})

// 监听主题变化
let themeObserver: MutationObserver | null = null

onMounted(() => {
  updateThemeState()
  
  // 使用 MutationObserver 监听 class 变化
  themeObserver = new MutationObserver((mutations) => {
    mutations.forEach((mutation) => {
      if (mutation.attributeName === 'class') {
        updateThemeState()
      }
    })
  })
  
  themeObserver.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['class']
  })
})

onUnmounted(() => {
  if (themeObserver) {
    themeObserver.disconnect()
    themeObserver = null
  }
})

// Expose
defineExpose({
  konvaWrap,
  stageRef,
  transformerRef,
  getResNode
})
</script>

<style scoped lang="scss">
.canvas-container {
  flex: 1;
  position: relative;
  background: var(--canvas-bg);
  background-image: radial-gradient(circle, var(--border-color) 1px, transparent 1px);
  background-size: 20px 20px;
  overflow: hidden;
  cursor: grab;

  &.pan-active {
    cursor: grabbing;
  }

  &.mode-path {
    cursor: crosshair;
  }

  &.pan-ready:not(.pan-active) {
    cursor: grab;
  }
}

.floating-toolbar {
  position: absolute;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  padding: 8px 16px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  box-shadow: 0 4px 12px var(--shadow-color);
  display: flex;
  align-items: center;
  gap: 12px;
  z-index: 10;
}

.zoom-controls {
  position: absolute;
  bottom: 24px;
  right: 24px;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  padding: 4px 8px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  box-shadow: 0 4px 12px var(--shadow-color);
  display: flex;
  align-items: center;
  gap: 4px;
  z-index: 10;

  .zoom-value {
    font-size: 12px;
    color: var(--text-color-secondary);
    width: 48px;
    text-align: center;
    margin-right: 4px;
    font-family: monospace;
  }
  
  :deep(.el-button) {
    color: var(--text-color-secondary);
    &:hover {
      color: var(--text-color);
    }
  }
}
</style>
