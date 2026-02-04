<template>
  <div class="canvas-toolbar">
    <!-- View Mode Toggle (only for offline simulation) -->
    <el-button-group v-if="showViewToggle" class="view-mode-toggle">
      <el-button
        size="small"
        :type="viewMode === '2d' ? 'primary' : 'default'"
        @click="handleViewModeChange('2d')"
      >
        2D
      </el-button>
      <el-button
        size="small"
        :type="viewMode === '3d' ? 'primary' : 'default'"
        @click="handleViewModeChange('3d')"
      >
        3D
      </el-button>
    </el-button-group>

    <el-button-group>
      <el-button size="small" @click="$emit('stepBackward')">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <el-button size="small" @click="$emit('togglePlay')">
        <el-icon><component :is="isPlaying ? VideoPause : VideoPlay" /></el-icon>
      </el-button>
      <el-button size="small" @click="$emit('stepForward')">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </el-button-group>
    
    <el-select
      :model-value="speed"
      @update:model-value="$emit('update:speed', $event)"
      size="small"
      class="speed-select"
    >
      <el-option v-for="s in speedOptions" :key="s" :label="`${s}x`" :value="s" />
    </el-select>
    
    <div class="time-display">
      <span>{{ formatTime(currentTime, false) }}</span>
      <span class="divider">/</span>
      <span>{{ formatTime(duration, true) }}</span>
    </div>

    <div class="timeline-bar-wrapper">
      <el-slider
        :model-value="currentTime"
        :min="0"
        :max="duration"
        :step="1"
        :format-tooltip="(val: number) => formatTime(val, false)"
        @input="$emit('update:currentTime', $event)"
        @change="$emit('timeChange')"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { VideoPlay, VideoPause, ArrowLeft, ArrowRight } from "@element-plus/icons-vue"

interface Props {
  isPlaying: boolean
  speed: number
  speedOptions: number[]
  currentTime: number
  duration: number
  formatTime: (t: number, isTotal?: boolean) => string
  showViewToggle?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showViewToggle: false
})

const emit = defineEmits<{
  (e: 'togglePlay'): void
  (e: 'stepForward'): void
  (e: 'stepBackward'): void
  (e: 'update:speed', val: number): void
  (e: 'update:currentTime', val: number): void
  (e: 'timeChange'): void
  (e: 'view-mode-change', mode: '2d' | '3d'): void
}>()

const viewMode = ref<'2d' | '3d'>('2d')

function handleViewModeChange(mode: '2d' | '3d') {
  viewMode.value = mode
  emit('view-mode-change', mode)
}
</script>

<style scoped lang="scss">
.canvas-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  background: var(--toolbar-bg);
  border-bottom: 1px solid var(--border-color);
  position: relative;
}

.view-mode-toggle {
  margin-right: auto;
}

.time-display {
  margin-left: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-color-secondary);
  font-family: monospace;
}

.divider {
  opacity: 0.6;
}

.timeline-bar-wrapper {
  flex: 1;
  margin-left: 20px;
  margin-right: 12px;

  :deep(.el-slider) {
    --el-slider-height: 4px;
    --el-slider-button-size: 12px;
  }
}

.speed-select {
  width: 120px;
  margin-left: 12px;
}
</style>
