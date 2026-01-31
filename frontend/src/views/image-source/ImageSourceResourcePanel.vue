<template>
  <!-- Floating Resource Panel (Left) -->
  <div class="floating-resource-panel" :class="{ collapsed: !visible }">
    <div class="panel-content" v-show="visible">
      <div class="panel-title">资源库</div>
      <el-collapse
        :model-value="activeCollapseNames"
        @update:model-value="(val) => $emit('update:activeCollapseNames', val as string[])"
        class="resource-collapse"
      >
        <!-- 飞行区设施 -->
        <el-collapse-item title="飞行区设施" name="facilities">
          <div class="category-items">
            <div
              v-for="r in runwayResources"
              :key="r.id"
              class="resource-card"
              draggable="true"
              @dragstart="$emit('drag-start', $event, r)"
              @dragend="$emit('drag-end')"
            >
              <el-icon class="resource-icon"><component :is="r.icon" /></el-icon>
              <span class="resource-name">{{ r.name }}</span>
            </div>
          </div>
        </el-collapse-item>
        <!-- 航站楼设施 -->
        <el-collapse-item title="航站楼设施" name="terminal">
          <div class="category-items">
            <div
              v-for="r in terminalResources"
              :key="r.id"
              class="resource-card"
              draggable="true"
              @dragstart="$emit('drag-start', $event, r)"
              @dragend="$emit('drag-end')"
            >
              <el-icon class="resource-icon"><component :is="r.icon" /></el-icon>
              <span class="resource-name">{{ r.name }}</span>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
  </div>
  <!-- Panel Toggle Button (always visible at edge) -->
  <div
    class="panel-toggle-btn"
    :class="{ 'panel-open': visible }"
    @click="$emit('toggle')"
  >
    <el-icon><component :is="visible ? 'ArrowLeft' : 'ArrowRight'" /></el-icon>
  </div>
</template>

<script setup lang="ts">
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'

defineProps<{
  visible: boolean
  activeCollapseNames: string[]
  runwayResources: Array<{ id: string; name: string; icon: any }>
  terminalResources: Array<{ id: string; name: string; icon: any }>
}>()

defineEmits<{
  (e: 'toggle'): void
  (e: 'update:activeCollapseNames', val: string[]): void
  (e: 'drag-start', event: DragEvent, resource: { id: string; name: string }): void
  (e: 'drag-end'): void
}>()
</script>

<style scoped lang="scss">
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
  background: var(--glass-bg);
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
  background: var(--hover-bg);
}

.panel-content {
  width: 240px;
  max-height: 100%;
  min-height: 0;
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 4px 12px var(--shadow-color);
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
  background: var(--text-color-secondary);
  opacity: 0.4;
}

.resource-collapse::-webkit-scrollbar-thumb:hover {
  background: var(--text-color-secondary);
  opacity: 0.6;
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

.import-btn {
  margin: 12px 16px;
  width: calc(100% - 32px);
}
</style>
