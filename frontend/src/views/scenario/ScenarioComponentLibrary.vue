<template>
  <div class="floating-resource-panel" :class="{ collapsed: !visible }">
    <div class="panel-content" v-show="visible">
      <div class="panel-title">组件库</div>
      <div class="panel-search">
        <el-input
          :model-value="componentSearch"
          @update:model-value="$emit('update:componentSearch', $event)"
          placeholder="搜索组件..."
          size="small"
          clearable
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>

      <div class="library-content">
        <el-collapse
          :model-value="activeCollapseNames"
          @update:model-value="$emit('update:activeCollapseNames', $event)"
          class="component-collapse"
        >
          <el-collapse-item
            v-for="category in componentCategories"
            :key="category.key"
            :title="category.label"
            :name="category.key"
          >
            <div class="category-items">
              <div
                v-for="comp in getCategoryComponents(category.key)"
                :key="comp.id"
                class="component-card"
                :style="{ backgroundColor: comp.backgroundColor || undefined }"
                draggable="true"
                @dragstart="$emit('dragStart', $event, comp)"
                @dragend="$emit('dragEnd')"
              >
                <el-icon class="component-icon" :style="{ color: comp.iconColor || undefined }">
                  <component :is="getIcon(comp.id)" />
                </el-icon>
                <span class="component-name">{{ comp.name }}</span>
              </div>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </div>
  </div>

  <div class="panel-toggle-btn" :class="{ 'panel-open': visible }" @click="$emit('toggle')">
    <el-icon><component :is="visible ? 'ArrowLeft' : 'ArrowRight'" /></el-icon>
  </div>
</template>

<script setup lang="ts">
import { Search, ArrowLeft, ArrowRight, Collection } from '@element-plus/icons-vue'
import { getIconForType, iconMap } from './composables/icons'

const props = defineProps<{
  components: any[]
  componentSearch: string
  activeCollapseNames: string[]
  componentCategories: any[]
  visible: boolean
}>()

const emit = defineEmits<{
  (e: 'update:componentSearch', val: string): void
  (e: 'update:activeCollapseNames', val: string[]): void
  (e: 'dragStart', evt: DragEvent, comp: any): void
  (e: 'dragEnd'): void
  (e: 'toggle'): void
}>()

const getIcon = (type: string) => {
  return getIconForType(type, props.components)
}

const getCategoryComponents = (categoryKey: string) => {
  const list = props.components.filter((c) => c.category === categoryKey)
  if (!props.componentSearch) return list
  const query = props.componentSearch.toLowerCase()
  return list.filter((c) =>
    c.name.toLowerCase().includes(query) ||
    c.id.toLowerCase().includes(query)
  )
}
</script>

<style scoped lang="scss">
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
  max-height: calc(100% - 32px);
}

.floating-resource-panel.collapsed {
  left: -260px;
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

.panel-search {
  padding: 8px 12px;
  flex-shrink: 0;
  border-bottom: 1px solid var(--border-color);
}

.library-content {
  flex: 1;
  min-height: 0;
  overflow-y: overlay;
  overflow-x: hidden;
  scrollbar-gutter: stable;
}

@supports not (overflow-y: overlay) {
  .library-content {
    overflow-y: auto;
  }
}

.library-content::-webkit-scrollbar {
  width: 6px;
}

.library-content::-webkit-scrollbar-track {
  background: transparent;
}

.library-content::-webkit-scrollbar-thumb {
  background: transparent;
  border-radius: 3px;
  transition: background 0.3s ease;
}

.library-content:hover::-webkit-scrollbar-thumb,
.library-content:focus-within::-webkit-scrollbar-thumb,
.library-content:active::-webkit-scrollbar-thumb {
  background: var(--text-color-secondary);
  opacity: 0.4;
}

.library-content::-webkit-scrollbar-thumb:hover {
  background: var(--text-color-secondary);
  opacity: 0.6;
}

.component-collapse {
  border: none;
  --el-collapse-header-bg-color: transparent;
  --el-collapse-content-bg-color: transparent;
}

.component-collapse :deep(.el-collapse-item__header) {
  background: transparent;
  border-bottom: 1px solid var(--border-color);
  color: var(--text-color-secondary);
  font-size: 12px;
  font-weight: 500;
  padding: 0 16px;
  height: 36px;
  line-height: 36px;
}

.component-collapse :deep(.el-collapse-item__header:hover) {
  color: var(--primary-color);
}

.component-collapse :deep(.el-collapse-item__header.is-active) {
  color: var(--primary-color);
}

.component-collapse :deep(.el-collapse-item__wrap) {
  background: transparent;
  border-bottom: none;
}

.component-collapse :deep(.el-collapse-item__content) {
  padding: 8px 12px 12px 12px;
  background: transparent;
}

.category-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 6px;
}

.component-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 10px 6px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  cursor: grab;
  transition: all 0.2s ease;
  min-height: 60px;
}

.component-card:hover {
  border-color: var(--primary-color);
  background: var(--hover-bg);
  box-shadow: var(--cyber-glow);
  transform: translateY(-1px);
}

.component-card:active {
  cursor: grabbing;
  transform: scale(0.98);
}

.component-icon {
  font-size: 22px;
  color: var(--text-color-secondary);
  margin-bottom: 4px;
  transition: color 0.2s;
}

.component-card:hover .component-icon {
  color: var(--primary-color);
}

.component-name {
  font-size: 10px;
  color: var(--text-color-secondary);
  text-align: center;
  line-height: 1.3;
  word-break: break-word;
}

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
}

.panel-toggle-btn:hover {
  color: var(--primary-color);
  background: var(--hover-bg);
}
</style>
