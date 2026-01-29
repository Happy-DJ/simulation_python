<template>
  <div class="floating-toolbar">
    <div class="toolbar-group">
      <el-tooltip content="选择模式 (V)" placement="top">
        <div 
          class="tool-btn" 
          :class="{ active: drawMode === 'select' }"
          @click="$emit('set-draw-mode', 'select')"
        >
          <component :is="'MousePointer2'" :size="20" />
        </div>
      </el-tooltip>
      
      <el-tooltip content="路径绘制 (P)" placement="top">
        <div 
          class="tool-btn" 
          :class="{ active: drawMode === 'path' }"
          @click="$emit('start-path-drawing')"
        >
          <component :is="'PenTool'" :size="20" />
        </div>
      </el-tooltip>

      <el-tooltip content="完成绘制 (Enter/Double Click)" placement="top" v-if="drawMode === 'path'">
        <div class="tool-btn finish-btn" @click="$emit('finish-path')">
          <component :is="'Check'" :size="20" />
        </div>
      </el-tooltip>
    </div>

    <div class="divider"></div>

    <div class="toolbar-group">
      <el-tooltip content="上传背景图" placement="top">
        <div class="tool-btn" @click="$emit('trigger-upload')">
          <component :is="'Image'" :size="20" />
        </div>
      </el-tooltip>
    </div>

    <div class="divider"></div>

    <div class="toolbar-group zoom-controls">
      <div class="tool-btn" @click="$emit('zoom', 0.8)">
        <component :is="'Minus'" :size="16" />
      </div>
      <span class="zoom-text">{{ Math.round(stageScale * 100) }}%</span>
      <div class="tool-btn" @click="$emit('zoom', 1.25)">
        <component :is="'Plus'" :size="16" />
      </div>
      <div class="tool-btn" @click="$emit('reset-zoom')">
        <component :is="'Maximize'" :size="16" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { MousePointer2, PenTool, Check, Image, Minus, Plus, Maximize } from 'lucide-vue-next'

defineProps<{
  drawMode: 'select' | 'path'
  stageScale: number
}>()

defineEmits<{
  (e: 'set-draw-mode', mode: 'select' | 'path'): void
  (e: 'start-path-drawing'): void
  (e: 'finish-path'): void
  (e: 'trigger-upload'): void
  (e: 'zoom', factor: number): void
  (e: 'reset-zoom'): void
}>()
</script>

<style scoped lang="scss">
.floating-toolbar {
  position: absolute;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--bg-color-overlay);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 8px;
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  z-index: 100;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 4px;
}

.divider {
  width: 1px;
  height: 24px;
  background: var(--border-color);
  margin: 0 4px;
}

.tool-btn {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-color);
  transition: all 0.2s;

  &:hover {
    background: var(--hover-bg-color);
    color: var(--primary-color);
  }

  &.active {
    background: var(--primary-color);
    color: white;
  }
  
  &.finish-btn {
    color: var(--success-color);
    background: rgba(82, 196, 26, 0.1);
    
    &:hover {
      background: var(--success-color);
      color: white;
    }
  }
}

.zoom-text {
  font-size: 12px;
  min-width: 48px;
  text-align: center;
  color: var(--text-color-secondary);
}
</style>
