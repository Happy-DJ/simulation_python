<template>
  <div class="floating-resource-panel" :class="{ collapsed: !visible }">
    <div class="panel-content" v-show="visible">
      <div class="panel-title">资源库</div>

      <div class="library-content">
        <el-tree
          ref="treeRef"
          :data="treeData"
          :props="treeProps"
          :default-expanded-keys="expandedKeys"
          :expand-on-click-node="false"
          node-key="id"
          highlight-current
          class="resource-tree"
          @node-expand="handleNodeExpand"
          @node-collapse="handleNodeCollapse"
        >
          <template #default="{ node, data }">
            <div
              class="tree-node-content"
              :class="{ 'is-leaf': data.isLeaf, 'is-category': !data.isLeaf }"
              :draggable="data.isLeaf"
              @dragstart="handleDragStart($event, data)"
              @dragend="handleDragEnd"
            >
              <div class="node-icon-wrapper" :style="getNodeIconStyle(data)">
                <el-icon class="node-icon">
                  <component :is="getNodeIcon(data)" />
                </el-icon>
              </div>
              <span class="node-label">{{ node.label }}</span>
            </div>
          </template>
        </el-tree>
      </div>
    </div>
  </div>

  <div class="panel-toggle-btn" :class="{ 'panel-open': visible }" @click="$emit('toggle')">
    <el-icon><component :is="visible ? 'ArrowLeft' : 'ArrowRight'" /></el-icon>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch, type Component } from 'vue'
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { Folder, FolderOpen } from 'lucide-vue-next'

// Resource item interface
interface ResourceItem {
  id: string
  name: string
  icon: Component
  iconColor?: string
  backgroundColor?: string
}

// Tree node data interface
interface TreeNodeData {
  id: string
  label: string
  isLeaf: boolean
  iconColor?: string
  backgroundColor?: string
  icon?: Component
  children?: TreeNodeData[]
  resource?: ResourceItem
}

// Category definition
interface CategoryDef {
  key: string
  label: string
  iconColor: string
}

const props = defineProps<{
  visible: boolean
  activeCollapseNames: string[]
  runwayResources: ResourceItem[]
  terminalResources: ResourceItem[]
}>()

const emit = defineEmits<{
  (e: 'toggle'): void
  (e: 'update:activeCollapseNames', val: string[]): void
  (e: 'drag-start', event: DragEvent, resource: ResourceItem): void
  (e: 'drag-end'): void
}>()

const treeRef = ref()

// Track expanded nodes internally
const expandedKeys = ref<string[]>([...props.activeCollapseNames])

// Tree props configuration
const treeProps = {
  children: 'children',
  label: 'label'
}

// Category definitions with colors
const categories: CategoryDef[] = [
  { key: 'facilities', label: '飞行区设施', iconColor: 'var(--success-color)' },
  { key: 'terminal', label: '航站楼设施', iconColor: 'var(--warning-color)' }
]

// Build tree data from resources
const treeData = computed<TreeNodeData[]>(() => {
  const resourceMap: Record<string, ResourceItem[]> = {
    facilities: props.runwayResources,
    terminal: props.terminalResources
  }

  return categories
    .map((category) => {
      const resources = resourceMap[category.key] || []

      return {
        id: category.key,
        label: category.label,
        isLeaf: false,
        iconColor: category.iconColor,
        children: resources.map((res) => ({
          id: res.id,
          label: res.name,
          isLeaf: true,
          iconColor: res.iconColor || 'var(--text-color-secondary)',
          backgroundColor: res.backgroundColor || 'transparent',
          icon: res.icon,
          resource: res
        }))
      }
    })
    .filter((cat) => cat.children && cat.children.length > 0)
})

// Get icon for tree node
const getNodeIcon = (data: TreeNodeData): Component => {
  if (data.isLeaf && data.icon) {
    return data.icon
  }
  // Category node - check if expanded
  const isExpanded = expandedKeys.value.includes(data.id)
  return isExpanded ? FolderOpen : Folder
}

// Get icon style for tree node
const getNodeIconStyle = (data: TreeNodeData): Record<string, string> => {
  if (data.isLeaf) {
    return {
      '--node-icon-color': data.iconColor || 'var(--text-color-secondary)',
      '--node-bg-color': data.backgroundColor || 'transparent'
    }
  }
  // Category folder icon
  return {
    '--node-icon-color': data.iconColor || 'var(--warning-color)',
    '--node-bg-color': 'transparent'
  }
}

// Handle drag start for leaf nodes
const handleDragStart = (evt: DragEvent, data: TreeNodeData) => {
  if (data.isLeaf && data.resource) {
    emit('drag-start', evt, data.resource)
  }
}

// Handle drag end
const handleDragEnd = () => {
  emit('drag-end')
}

// Handle node expand
const handleNodeExpand = (data: TreeNodeData) => {
  if (!expandedKeys.value.includes(data.id)) {
    expandedKeys.value.push(data.id)
  }
  emit('update:activeCollapseNames', [...expandedKeys.value])
}

// Handle node collapse
const handleNodeCollapse = (data: TreeNodeData) => {
  const index = expandedKeys.value.indexOf(data.id)
  if (index > -1) {
    expandedKeys.value.splice(index, 1)
  }
  emit('update:activeCollapseNames', [...expandedKeys.value])
}

// Sync expanded keys with parent
watch(
  () => props.activeCollapseNames,
  (newVal) => {
    expandedKeys.value = [...newVal]
  },
  { deep: true }
)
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

.library-content {
  flex: 1;
  min-height: 0;
  overflow-y: overlay;
  overflow-x: hidden;
  scrollbar-gutter: stable;
  padding: 4px 0;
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

/* Tree Styles */
.resource-tree {
  background: transparent;
  --el-tree-node-hover-bg-color: transparent;
  --el-tree-node-content-height: 36px;
}

.resource-tree :deep(.el-tree-node__content) {
  height: auto;
  padding: 0;
  background: transparent;

  &:hover {
    background: transparent;
  }
}

.resource-tree :deep(.el-tree-node__expand-icon) {
  color: var(--text-color-secondary);
  font-size: 12px;
  padding: 6px;
  margin-left: 4px;
  transition: transform 0.2s ease;

  &.expanded {
    transform: rotate(90deg);
  }

  &.is-leaf {
    color: transparent;
  }
}

.resource-tree :deep(.el-tree-node.is-current > .el-tree-node__content) {
  background: transparent;
}

/* Tree Node Content */
.tree-node-content {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px 6px 4px;
  border-radius: 6px;
  flex: 1;
  min-width: 0;
  transition: all 0.2s ease;
  margin: 2px 8px 2px 0;
}

.tree-node-content.is-category {
  font-weight: 500;
  color: var(--text-color);

  &:hover {
    background: var(--hover-bg);
  }
}

.tree-node-content.is-leaf {
  cursor: grab;
  margin-left: 4px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);

  &:hover {
    border-color: var(--primary-color);
    background: var(--hover-bg);
    box-shadow: var(--cyber-glow);
    transform: translateX(2px);
  }

  &:active {
    cursor: grabbing;
    transform: scale(0.98);
  }
}

/* Selected leaf node */
.resource-tree :deep(.el-tree-node.is-current) {
  .tree-node-content.is-leaf {
    background: var(--primary-bg);
    border-color: var(--primary-color);
    box-shadow: 0 0 0 1px var(--primary-glow);
  }
}

/* Node Icon Wrapper */
.node-icon-wrapper {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 4px;
  flex-shrink: 0;
  background: var(--node-bg-color, transparent);
}

.tree-node-content.is-leaf .node-icon-wrapper {
  background: var(--node-bg-color, var(--card-bg));
}

.node-icon {
  font-size: 16px;
  color: var(--node-icon-color, var(--text-color-secondary));
  transition: color 0.2s ease;
}

.tree-node-content.is-category .node-icon {
  font-size: 14px;
}

/* Node Label */
.node-label {
  font-size: 12px;
  color: var(--text-color);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}

.tree-node-content.is-leaf .node-label {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.tree-node-content.is-leaf:hover .node-label {
  color: var(--text-color);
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
}

.panel-toggle-btn:hover {
  color: var(--primary-color);
  background: var(--hover-bg);
}
</style>
