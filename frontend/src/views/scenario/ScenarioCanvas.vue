<template>
  <div class="canvas-area">
    <div 
      class="logicflow-container" 
      ref="containerRef" 
      @dragover.prevent 
      @drop="$emit('nodeDrop', $event)"
    ></div>
    
    <component :is="teleportComponent" v-if="flowId" :flow-id="flowId" />

    <div class="canvas-info">
      <span>X: {{ Math.round(cursorPosition.x) }}</span>
      <span>Y: {{ Math.round(cursorPosition.y) }}</span>
    </div>

    <div class="flow-mode-toggle">
      <el-button-group>
        <el-button 
          :type="flowMode === 'init' ? 'primary' : 'default'" 
          size="small" 
          @click="$emit('switchFlow', 'init')"
        >
          <el-icon class="mr-1"><Setting /></el-icon>
          初始化流程
        </el-button>
        <el-button 
          :type="flowMode === 'sim' ? 'primary' : 'default'" 
          size="small" 
          @click="$emit('switchFlow', 'sim')"
        >
          <el-icon class="mr-1"><VideoPlay /></el-icon>
          仿真流程
        </el-button>
      </el-button-group>
    </div>

    <div class="zoom-controls">
      <span class="zoom-value">{{ Math.round(canvasScale * 100) }}%</span>
      <el-button text size="small" @click="$emit('zoom', 1.2)">
        <el-icon><ZoomIn /></el-icon>
      </el-button>
      <el-button text size="small" @click="$emit('zoom', 1 / 1.2)">
        <el-icon><ZoomOut /></el-icon>
      </el-button>
      <el-button text size="small" @click="$emit('resetZoom')">
        <el-icon><Refresh /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Setting, VideoPlay, ZoomIn, ZoomOut, Refresh } from '@element-plus/icons-vue'

defineProps<{
  flowMode: 'init' | 'sim'
  canvasScale: number
  cursorPosition: { x: number; y: number }
  flowId: string
  teleportComponent: any
}>()

const emit = defineEmits<{
  (e: 'switchFlow', mode: 'init' | 'sim'): void
  (e: 'zoom', factor: number): void
  (e: 'resetZoom'): void
  (e: 'nodeDrop', evt: DragEvent): void
}>()

const containerRef = ref<HTMLDivElement | null>(null)

defineExpose({
  container: containerRef
})
</script>

<style scoped lang="scss">
.canvas-area {
  flex: 1;
  position: relative;
  height: 100%;
  min-height: 0;
  background: var(--canvas-bg);
  overflow: hidden;
}

.logicflow-container {
  width: 100%;
  height: 100%;
  background-color: var(--canvas-bg);
}

.logicflow-container :deep(.lf-background) {
  background-color: var(--lf-canvas-bg);
}

.logicflow-container :deep(.lf-grid) {
  background-image: radial-gradient(circle, var(--lf-grid-color, rgba(77, 163, 255, 0.25)) 1px, transparent 1px);
  background-size: 20px 20px;
}

.canvas-info {
  position: absolute;
  bottom: 16px;
  left: 16px;
  display: flex;
  gap: 16px;
  padding: 6px 12px;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  font-size: 11px;
  font-family: monospace;
  color: var(--text-color-secondary);
}

.flow-mode-toggle {
  position: absolute;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 90;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 4px;
}

.flow-mode-toggle .el-button-group {
  display: flex;
}

.flow-mode-toggle .el-button {
  display: flex;
  align-items: center;
  gap: 4px;
}

.flow-mode-toggle .mr-1 {
  margin-right: 4px;
}

.zoom-controls {
  position: absolute;
  bottom: 16px;
  right: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  z-index: 90;
}

.zoom-value {
  font-size: 12px;
  color: var(--text-color-secondary);
  font-family: monospace;
  min-width: 40px;
  text-align: center;
  margin-right: 8px;
}
</style>
