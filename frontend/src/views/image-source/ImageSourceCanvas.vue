<template>
  <div 
    class="canvas-container"
    ref="konvaWrap"
    @dragover.prevent="$emit('drag-over', $event)"
    @dragleave="$emit('drag-leave')"
    @drop.prevent="$emit('drop', $event)"
    @wheel="$emit('wheel', $event)"
  >
    <v-stage
      ref="stageRef"
      :config="stageCfg"
      @mousedown="$emit('stage-mouse-down', $event)"
      @mousemove="$emit('stage-mouse-move', $event)"
      @mouseup="$emit('stage-mouse-up', $event)"
      @dblclick="$emit('stage-double-click', $event)"
    >
      <v-layer>
        <!-- Background Image -->
        <v-image
          v-if="bgImage"
          :config="{
            image: bgImage,
            width: bgImage.width,
            height: bgImage.height,
            listening: false
          }"
        />
        
        <!-- Resources -->
        <v-group>
          <!-- Resource Background Fill (if any) -->
          <v-rect
             v-for="res in resources"
             :key="res.id + '_bg'"
             :config="{
               x: res.position.x,
               y: res.position.y,
               width: res.properties.width || 24,
               height: res.properties.height || 24,
               rotation: res.properties.rotation || 0,
               fillPatternImage: getBgPattern(res),
               fillPatternScaleX: res.properties.fillMode === 'stretch' ? ((res.properties.width || 24) / (getBgPattern(res)?.width || 1)) : 1,
               fillPatternScaleY: res.properties.fillMode === 'stretch' ? ((res.properties.height || 24) / (getBgPattern(res)?.height || 1)) : 1,
               listening: false,
               visible: !!res.properties.backgroundImage
             }"
          />

          <v-image
            v-for="res in resources"
            :key="res.id"
            :config="{
              id: res.id,
              image: getIconImage(res.type, res.properties.iconColor),
              x: res.position.x,
              y: res.position.y,
              width: res.properties.width || 24,
              height: res.properties.height || 24,
              rotation: res.properties.rotation || 0,
              scaleX: res.properties.scaleX || 1,
              scaleY: res.properties.scaleY || 1,
              draggable: drawMode === 'select',
              name: 'resource-node',
              opacity: selectedRes?.id === res.id ? 1 : 0.9,
              shadowColor: selectedRes?.id === res.id ? '#1890ff' : 'black',
              shadowBlur: selectedRes?.id === res.id ? 10 : 0,
              fill: res.properties.fillMode === 'stretch' && res.properties.backgroundImage ? 'transparent' : undefined
            }"
            @dragend="(e: any) => $emit('drag-end', e, res)"
            @click.stop="$emit('select-res', res)"
            @tap.stop="$emit('select-res', res)"
            @transformend="(e: any) => $emit('transform-end', e, res)"
            :ref="(el) => setResourceRef(el, res)"
          />
        </v-group>

        <!-- Drag Preview -->
        <v-image
          v-if="previewResource"
          :config="{
            image: getIconImage(previewResource.type, previewResource.properties.iconColor),
            x: previewResource.position.x,
            y: previewResource.position.y,
            width: 24,
            height: 24,
            opacity: 0.6
          }"
        />

        <!-- Paths -->
        <v-group>
          <v-group v-for="path in paths" :key="path.id">
            <!-- The Line -->
            <v-line
              :config="{
                points: flattenPoints(path.points),
                stroke: path.id === selectedPathId ? '#1890ff' : '#52c41a',
                strokeWidth: path.width || 2,
                tension: 0.5,
                bezier: false, // Changed to false for simple line unless we implement bezier points structure
                hitStrokeWidth: 20,
                opacity: path.properties.visible === false ? 0 : 1
              }"
              @click.stop="$emit('path-click', $event, path)"
              @tap.stop="$emit('path-click', $event, path)"
              @mouseenter="(e: any) => {
                const container = e.target.getStage().container();
                container.style.cursor = 'pointer';
              }"
              @mouseleave="(e: any) => {
                const container = e.target.getStage().container();
                container.style.cursor = 'default';
              }"
            />
            
            <!-- Points (only if selected) -->
            <v-group v-if="path.id === selectedPathId">
              <template v-for="(point, idx) in path.points" :key="idx">
                <!-- Control Lines -->
                <v-line
                  v-if="point.controlPoint1"
                  :config="{
                    points: [point.x, point.y, point.controlPoint1.x, point.controlPoint1.y],
                    stroke: '#8c8c8c',
                    strokeWidth: 1,
                    dash: [4, 4]
                  }"
                />
                <v-line
                  v-if="point.controlPoint2"
                  :config="{
                    points: [point.x, point.y, point.controlPoint2.x, point.controlPoint2.y],
                    stroke: '#8c8c8c',
                    strokeWidth: 1,
                    dash: [4, 4]
                  }"
                />
                
                <!-- The Point -->
                <v-circle
                  :config="{
                    x: point.x,
                    y: point.y,
                    radius: selectedPointIndex === idx ? 6 : 4,
                    fill: selectedPointIndex === idx ? '#1890ff' : '#fff',
                    stroke: '#1890ff',
                    strokeWidth: 2,
                    draggable: true,
                    shadowColor: 'black',
                    shadowBlur: hoveringPointIndex === idx ? 4 : 0,
                    shadowOpacity: 0.3
                  }"
                  @mouseover="$emit('point-hover', idx)"
                  @mouseout="$emit('point-hover', null)"
                  @dragend="$emit('point-drag-end', $event, path, idx)"
                  @mousedown.stop="$emit('point-mouse-down', idx)"
                  @click.stop="$emit('point-click', idx)"
                />

                <!-- Control Handles -->
                <v-circle
                  v-if="point.controlPoint1"
                  :config="{
                    x: point.controlPoint1.x,
                    y: point.controlPoint1.y,
                    radius: 3,
                    fill: '#fff',
                    stroke: '#faad14',
                    strokeWidth: 2,
                    draggable: true
                  }"
                  @dragmove="$emit('handle-drag', $event, point, 'controlPoint1')"
                />
                <v-circle
                  v-if="point.controlPoint2"
                  :config="{
                    x: point.controlPoint2.x,
                    y: point.controlPoint2.y,
                    radius: 3,
                    fill: '#fff',
                    stroke: '#faad14',
                    strokeWidth: 2,
                    draggable: true
                  }"
                  @dragmove="$emit('handle-drag', $event, point, 'controlPoint2')"
                />
              </template>
            </v-group>
          </v-group>
          
          <!-- Preview Line -->
          <v-line
             v-if="previewLineConfig"
             :config="previewLineConfig"
          />
        </v-group>

        <v-transformer
          ref="transformerRef"
          :config="{
            boundBoxFunc: transformerBoundBoxFunc,
            anchorSize: 8,
            rotateEnabled: true,
            enabledAnchors: ['top-left', 'top-right', 'bottom-left', 'bottom-right']
          }"
        />
      </v-layer>
    </v-stage>
    
    <!-- Info Overlay -->
    <div class="canvas-info">
      <span>缩放: {{ Math.round(stageCfg.scaleX * 100) }}%</span>
      <span v-if="isPanning" class="mode-tag">平移模式 (按住 Space)</span>
      <span v-if="drawMode === 'path'" class="mode-tag active">绘制模式</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useResourceDnd } from './composables/useResourceDnd'
import type { ResourceItem, PathItem, PathPoint } from '@/types'
import type { KonvaEventObject } from 'konva/lib/Node'

const { getIconImage } = useResourceDnd(ref(null))

const props = defineProps<{
  stageCfg: { width: number; height: number; scaleX: number; scaleY: number; x: number; y: number }
  bgImage: HTMLImageElement | null
  resources: ResourceItem[]
  paths: PathItem[]
  selectedPathId: string | null
  selectedPointIndex: number | null
  selectedPoint: PathPoint | null
  selectedRes: ResourceItem | null
  drawMode: 'select' | 'path'
  previewLineConfig: any
  previewResource: ResourceItem | null
  isPanning: boolean
  isPanReady: boolean
  hoveringPointIndex: number | null
  setResourceRef: (el: any, res: ResourceItem) => void
  transformerBoundBoxFunc: (oldBox: any, newBox: any) => any
}>()

defineEmits<{
  (e: 'drag-over', evt: DragEvent): void
  (e: 'drag-leave'): void
  (e: 'drop', evt: DragEvent): void
  (e: 'wheel', evt: WheelEvent): void
  (e: 'stage-mouse-down', evt: KonvaEventObject<MouseEvent>): void
  (e: 'stage-mouse-move', evt: KonvaEventObject<MouseEvent>): void
  (e: 'stage-mouse-up', evt: KonvaEventObject<MouseEvent>): void
  (e: 'stage-double-click', evt: KonvaEventObject<MouseEvent>): void
  (e: 'path-click', evt: KonvaEventObject<MouseEvent>, path: PathItem): void
  (e: 'point-mouse-down', idx: number): void
  (e: 'point-drag-end', evt: KonvaEventObject<MouseEvent>, path: PathItem, idx: number): void
  (e: 'point-hover', idx: number | null): void
  (e: 'point-click', idx: number): void
  (e: 'handle-drag', evt: KonvaEventObject<MouseEvent>, point: PathPoint, type: string): void
  (e: 'select-res', res: ResourceItem): void
  (e: 'drag-end', evt: KonvaEventObject<MouseEvent>, res: ResourceItem): void
  (e: 'transform-end', evt: KonvaEventObject<MouseEvent>, res: ResourceItem): void
}>()

const stageRef = ref(null)
const transformerRef = ref(null)
const konvaWrap = ref<HTMLElement | null>(null)

defineExpose({
  stageRef,
  transformerRef,
  konvaWrap
})

const flattenPoints = (points: PathPoint[]) => {
  const arr: number[] = []
  points.forEach((p) => {
    arr.push(p.x, p.y)
  })
  return arr
}

const loadedBgPatterns = new Map<string, HTMLImageElement>()

const getBgPattern = (res: ResourceItem) => {
  if (!res.properties.backgroundImage) return null
  const src = res.properties.backgroundImage
  if (loadedBgPatterns.has(src)) return loadedBgPatterns.get(src)
  
  const img = new Image()
  img.src = src
  img.onload = () => {
    loadedBgPatterns.set(src, img)
  }
  return null
}
</script>

<style scoped lang="scss">
.canvas-container {
  flex: 1;
  position: relative;
  height: 100%;
  background: var(--canvas-bg);
  overflow: hidden;
}

.canvas-info {
  position: absolute;
  top: 16px;
  right: 16px;
  background: rgba(0, 0, 0, 0.6);
  padding: 8px 12px;
  border-radius: 4px;
  color: white;
  font-size: 12px;
  display: flex;
  gap: 12px;
  align-items: center;
  pointer-events: none;

  .mode-tag {
    padding: 2px 6px;
    background: rgba(255, 255, 255, 0.2);
    border-radius: 4px;
    
    &.active {
      background: var(--primary-color);
    }
  }
}
</style>
