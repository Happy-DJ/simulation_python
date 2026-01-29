<template>
  <div 
    class="floating-resource-panel"
    :class="{ collapsed: !resourcePanelVisible }"
  >
    <div class="panel-header">
      <span>组件库</span>
      <el-button 
        link 
        size="small"
        @click="$emit('update:resourcePanelVisible', !resourcePanelVisible)"
      >
        <component :is="resourcePanelVisible ? 'ChevronLeft' : 'ChevronRight'" />
      </el-button>
    </div>
    
    <div class="panel-content" v-show="resourcePanelVisible">
      <el-collapse :model-value="activeCollapseNames" @update:model-value="$emit('update:activeCollapseNames', $event)">
        <el-collapse-item title="基础设施" name="facilities">
          <div class="resource-grid">
            <div
              v-for="r in runwayResources"
              :key="r.id"
              class="resource-item"
              draggable="true"
              @dragstart="$emit('drag-start', $event, r)"
              @dragend="$emit('drag-end')"
            >
              <div class="res-icon">
                <component :is="r.icon" :size="24" />
              </div>
              <span class="res-name">{{ r.name }}</span>
            </div>
          </div>
        </el-collapse-item>
        
        <el-collapse-item title="航站楼" name="terminal">
          <div class="resource-grid">
            <div
              v-for="r in terminalResources"
              :key="r.id"
              class="resource-item"
              draggable="true"
              @dragstart="$emit('drag-start', $event, r)"
              @dragend="$emit('drag-end')"
            >
              <div class="res-icon">
                <component :is="r.icon" :size="24" />
              </div>
              <span class="res-name">{{ r.name }}</span>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>

    <!-- Toggle Button for Collapsed State -->
    <div 
      class="panel-toggle-btn"
      v-if="!resourcePanelVisible"
      @click="$emit('update:resourcePanelVisible', true)"
    >
      <component :is="'ChevronRight'" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'

defineProps<{
  runwayResources: any[]
  terminalResources: any[]
  activeCollapseNames: string[]
  resourcePanelVisible: boolean
}>()

defineEmits<{
  (e: 'update:activeCollapseNames', val: string[]): void
  (e: 'update:resourcePanelVisible', val: boolean): void
  (e: 'drag-start', evt: DragEvent, r: any): void
  (e: 'drag-end'): void
}>()
</script>

<style scoped lang="scss">
.floating-resource-panel {
  position: absolute;
  left: 24px;
  top: 24px;
  bottom: 24px;
  width: 260px;
  background: var(--bg-color-overlay);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  display: flex;
  flex-direction: column;
  z-index: 10;
  transition: width 0.3s, transform 0.3s;
  overflow: hidden;

  &.collapsed {
    width: 0;
    border: none;
    overflow: visible;
  }
}

.panel-header {
  height: 48px;
  padding: 0 16px;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  flex-shrink: 0;
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.resource-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  padding: 8px;
}

.resource-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: var(--bg-color);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  cursor: grab;
  transition: all 0.2s;

  &:hover {
    border-color: var(--primary-color);
    background: rgba(24, 144, 255, 0.05);
  }

  .res-icon {
    color: var(--primary-color);
  }

  .res-name {
    font-size: 12px;
    color: var(--text-color-secondary);
  }
}

.panel-toggle-btn {
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: var(--bg-color-overlay);
  border: 1px solid var(--border-color);
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 20;
  box-shadow: 2px 0 8px rgba(0,0,0,0.1);

  &:hover {
    color: var(--primary-color);
  }
}
</style>
