<template>
  <div class="category-tree-container">
    <div class="tree-header">
      <span class="title">分类</span>
      <el-button type="primary" size="small" :icon="Plus" @click="handleAddRoot" class="new-btn">
        新建分类
      </el-button>
    </div>

    <!-- Skeleton loading state -->
    <div v-if="store.loading" class="tree-skeleton">
      <el-skeleton animated :throttle="200">
        <template #template>
          <div class="skeleton-tree-item">
            <el-skeleton-item variant="circle" class="skeleton-icon" />
            <el-skeleton-item variant="text" class="skeleton-text" />
          </div>
          <div class="skeleton-tree-item indent-1">
            <el-skeleton-item variant="circle" class="skeleton-icon" />
            <el-skeleton-item variant="text" class="skeleton-text" />
          </div>
          <div class="skeleton-tree-item indent-1">
            <el-skeleton-item variant="circle" class="skeleton-icon" />
            <el-skeleton-item variant="text" class="skeleton-text-short" />
          </div>
          <div class="skeleton-tree-item indent-2">
            <el-skeleton-item variant="circle" class="skeleton-icon" />
            <el-skeleton-item variant="text" class="skeleton-text" />
          </div>
          <div class="skeleton-tree-item">
            <el-skeleton-item variant="circle" class="skeleton-icon" />
            <el-skeleton-item variant="text" class="skeleton-text-short" />
          </div>
        </template>
      </el-skeleton>
    </div>

    <el-tree
      v-else
      ref="treeRef"
      :data="store.categoryTree"
      node-key="id"
      :current-node-key="store.selectedCategoryId"
      highlight-current
      default-expand-all
      draggable
      :allow-drop="allowDrop"
      :allow-drag="allowDrag"
      @node-drop="handleDrop"
      @node-click="handleNodeClick"
      :expand-on-click-node="false"
      class="cyber-tree"
    >
      <template #default="{ node, data }">
        <div class="custom-tree-node" :title="data.code">
          <div class="node-content">
            <el-icon v-if="data.icon" :style="{ color: data.iconColor || 'inherit' }" class="node-icon">
              <component :is="getIcon(data.icon)" />
            </el-icon>
            <span class="node-label">{{ data.name }}</span>
            <el-tag v-if="data.componentCount !== undefined && data.componentCount > 0" size="small" type="info" class="count-tag">
              {{ data.componentCount }}
            </el-tag>
          </div>
          <div class="node-actions">
            <el-button link size="small" @click.stop="handleAddChild(data)" v-if="node.level < 3" class="action-btn add-btn">
              <el-icon><Plus /></el-icon>
            </el-button>
            <el-button link size="small" @click.stop="handleEdit(data)" class="action-btn edit-btn">
              <el-icon><Edit /></el-icon>
            </el-button>
            <el-button link size="small" type="danger" @click.stop="handleDelete(data)" class="action-btn delete-btn">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </div>
      </template>
    </el-tree>

    <!-- Dialog for Add/Edit -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingCategory ? '编辑分类' : '新建分类'"
      width="400px"
      append-to-body
      class="cyber-dialog"
    >
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="代码" required>
          <el-input v-model="form.code" placeholder="唯一标识代码" />
        </el-form-item>
        <el-form-item label="上级分类">
          <el-tree-select
            v-model="parentIdForNew"
            :data="availableParentCategories"
            :props="{ value: 'id', label: 'name', children: 'children', disabled: 'disabled' }"
            value-key="id"
            check-strictly
            :render-after-expand="false"
            placeholder="根分类"
            clearable
            :disabled="false"
            class="parent-tree-select"
          >
            <template #default="{ data }">
              <div class="tree-select-node">
                <el-icon v-if="data.icon" :style="{ color: data.iconColor || 'inherit' }" class="tree-select-icon">
                  <component :is="getIcon(data.icon)" />
                </el-icon>
                <span class="tree-select-label">{{ data.name }}</span>
                <span v-if="data.children && data.children.length > 0" class="tree-select-count">({{ data.children.length }})</span>
              </div>
            </template>
        </el-tree-select>
        </el-form-item>
        <el-form-item label="图标">
          <el-popover placement="bottom" :width="320" trigger="click" :teleported="false" @show="scrollToSelectedIcon">
            <template #reference>
              <el-button class="icon-btn">
                <el-icon v-if="form.icon" class="mr-2">
                  <component :is="getIcon(form.icon)" />
                </el-icon>
                {{ form.icon || '选择图标' }}
              </el-button>
            </template>
            <div class="icon-picker-content">
              <el-input v-model="iconSearch" placeholder="搜索图标..." size="small" clearable class="mb-2" />
              <div ref="iconGridRef" class="icon-grid">
                <div
                  v-for="icon in filteredIcons"
                  :key="icon"
                  class="icon-item"
                  :class="{ active: form.icon === icon }"
                  :data-icon="icon"
                  @click="form.icon = icon"
                  :title="icon"
                >
                  <component :is="getIcon(icon)" />
                </div>
              </div>
            </div>
          </el-popover>
        </el-form-item>
        <el-form-item label="颜色">
          <el-color-picker v-model="form.iconColor" show-alpha />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false" :disabled="submitting">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, nextTick } from 'vue'
import { useComponentStore } from '@/stores/component'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as LucideIcons from 'lucide-vue-next'
import type { ComponentCategory, VueIconComponent } from '@/types'

const store = useComponentStore()
const treeRef = ref()
const iconGridRef = ref<HTMLElement | null>(null)
const dialogVisible = ref(false)
const editingCategory = ref<ComponentCategory | null>(null)
const submitting = ref(false)
const parentIdForNew = ref<string | null>(null)
const iconSearch = ref('')

const form = reactive({
  name: '',
  code: '',
  icon: 'Folder',
  iconColor: 'var(--primary-color)'
})

// Dynamic Icon Resolver
const presetIcons = [
  'Folder', 'Box', 'Database', 'Cpu', 'Layers', 'Grid',
  'Image', 'FileText', 'Settings', 'Cloud', 'MapPin', 'Route',
  'GitBranch', 'RefreshCw', 'Trash2', 'Plane', 'Zap', 'Activity',
  'Server', 'Monitor', 'Smartphone', 'Tablet', 'Watch', 'Headphones',
  'Speaker', 'Camera', 'Video', 'Mic', 'Printer', 'Radio',
  'Wifi', 'Bluetooth', 'Cast', 'Battery', 'BatteryCharging', 'Power',
  'Sun', 'Moon', 'CloudRain', 'CloudSnow', 'CloudLightning', 'Umbrella',
  'Wind', 'Droplet', 'Thermometer', 'Anchor', 'Compass', 'Navigation',
  'Map', 'Globe', 'Home', 'Building', 'Briefcase', 'Coffee',
  'User', 'Users', 'UserPlus', 'UserMinus', 'UserCheck', 'UserX',
  'Lock', 'Unlock', 'Key', 'Shield', 'ShieldOff', 'Eye',
  'EyeOff', 'Bell', 'BellOff', 'Flag', 'Tag', 'Bookmark',
  'Star', 'Heart', 'ThumbsUp', 'ThumbsDown', 'Smile', 'Frown',
  'Meh', 'MessageCircle', 'MessageSquare', 'Mail', 'Send', 'Inbox'
]

const filteredIcons = computed(() => {
  if (!iconSearch.value) return presetIcons
  const q = iconSearch.value.toLowerCase()
  return presetIcons.filter(i => i.toLowerCase().includes(q))
})

// 获取分类的层级（根分类为1）
const getCategoryLevel = (categoryId: string | null): number => {
  if (!categoryId) return 0
  let level = 1
  let currentId: string | null = categoryId
  while (currentId) {
    const category = store.categories.find(c => c.id === currentId)
    if (!category || !category.parentId) break
    currentId = category.parentId
    level++
  }
  return level
}

// 获取分类子树的最大深度
const getCategoryMaxDepth = (categoryId: string): number => {
  const category = store.categoryTree.find(c => c.id === categoryId) || 
    findCategoryInTree(store.categoryTree, categoryId)
  if (!category) return 1
  return getTreeDepth(category)
}

// 在树中查找分类
const findCategoryInTree = (tree: ComponentCategory[], id: string): ComponentCategory | null => {
  for (const node of tree) {
    if (node.id === id) return node
    if (node.children && node.children.length > 0) {
      const found = findCategoryInTree(node.children, id)
      if (found) return found
    }
  }
  return null
}

// 计算树的深度
const getTreeDepth = (node: ComponentCategory): number => {
  if (!node.children || node.children.length === 0) return 1
  return 1 + Math.max(...node.children.map(c => getTreeDepth(c)))
}

// 检查是否是后代分类（防止循环）
const isDescendant = (ancestorId: string, descendantId: string): boolean => {
  const ancestor = findCategoryInTree(store.categoryTree, ancestorId)
  if (!ancestor) return false
  
  const checkDescendant = (node: ComponentCategory): boolean => {
    if (node.id === descendantId) return true
    if (node.children) {
      return node.children.some(child => checkDescendant(child))
    }
    return false
  }
  
  return checkDescendant(ancestor)
}

// 验证是否可以移动分类到目标父分类
const canMoveToParent = (sourceId: string, targetId: string | null): { valid: boolean; error: string } => {
  // 移动到根分类始终允许（只需检查深度）
  if (!targetId) {
    const sourceDepth = getCategoryMaxDepth(sourceId)
    if (sourceDepth > 3) {
      return { valid: false, error: '移动后将超出三级分类限制' }
    }
    return { valid: true, error: '' }
  }
  
  // 不能移动到自己
  if (sourceId === targetId) {
    return { valid: false, error: '不能将分类移动到自身' }
  }
  
  // 不能移动到自己的后代
  if (isDescendant(sourceId, targetId)) {
    return { valid: false, error: '不能将分类移动到其子分类下' }
  }
  
  // 检查目标分类是否有组件
  const hasComponents = store.components.some(c => c.categoryId === targetId)
  if (hasComponents) {
    return { valid: false, error: '目标分类下已有组件，无法移动' }
  }
  
  // 检查深度限制
  const targetLevel = getCategoryLevel(targetId)
  const sourceDepth = getCategoryMaxDepth(sourceId)
  if (targetLevel + sourceDepth > 3) {
    return { valid: false, error: '移动后将超出三级分类限制' }
  }
  
  return { valid: true, error: '' }
}

// 验证分类是否可作为新建分类的父分类
const canBeParentForNew = (targetId: string): { valid: boolean; error: string } => {
  // 检查目标分类是否有组件
  const hasComponents = store.components.some(c => c.categoryId === targetId)
  if (hasComponents) {
    return { valid: false, error: '该分类下已有组件，无法添加子分类' }
  }
  
  // 检查深度限制（新建的分类深度为1，所以目标层级不能超过2）
  const targetLevel = getCategoryLevel(targetId)
  if (targetLevel >= 3) {
    return { valid: false, error: '已达到三级分类限制，无法继续添加子分类' }
  }
  
  return { valid: true, error: '' }
}

// 过滤可选的父分类
const availableParentCategories = computed(() => {
  // 递归过滤树，标记不可选的节点
  const filterTreeForNew = (nodes: ComponentCategory[], currentLevel: number): ComponentCategory[] => {
    return nodes.map(node => {
      const { valid } = canBeParentForNew(node.id)
      const filteredChildren = node.children ? filterTreeForNew(node.children, currentLevel + 1) : []
      
      return {
        ...node,
        disabled: !valid,
        children: filteredChildren
      }
    })
  }
  
  const filterTreeForEdit = (nodes: ComponentCategory[], sourceId: string): ComponentCategory[] => {
    return nodes.map(node => {
      const { valid } = canMoveToParent(sourceId, node.id)
      const filteredChildren = node.children ? filterTreeForEdit(node.children, sourceId) : []
      
      return {
        ...node,
        disabled: !valid,
        children: filteredChildren
      }
    })
  }
  
  if (!editingCategory.value) {
    // 新建时，过滤不可选的分类
    return filterTreeForNew(store.categoryTree, 1)
  }
  
  // 编辑时，过滤不可移动的分类
  return filterTreeForEdit(store.categoryTree, editingCategory.value.id)
})

const lucideIconMap: Record<string, VueIconComponent> = {
  Folder: LucideIcons.Folder,
  Box: LucideIcons.Box,
  Database: LucideIcons.Database,
  Cpu: LucideIcons.Cpu,
  Layers: LucideIcons.Layers,
  Grid: LucideIcons.Grid,
  Image: LucideIcons.Image,
  FileText: LucideIcons.FileText,
  Settings: LucideIcons.Settings,
  Cloud: LucideIcons.Cloud,
  MapPin: LucideIcons.MapPin,
  Route: LucideIcons.Route,
  GitBranch: LucideIcons.GitBranch,
  RefreshCw: LucideIcons.RefreshCw,
  Trash2: LucideIcons.Trash2,
  Plane: LucideIcons.Plane,
  Activity: LucideIcons.Activity,
  Zap: LucideIcons.Zap,
  Server: LucideIcons.Server,
  Monitor: LucideIcons.Monitor,
  Smartphone: LucideIcons.Smartphone,
  Tablet: LucideIcons.Tablet,
  Watch: LucideIcons.Watch,
  Headphones: LucideIcons.Headphones,
  Speaker: LucideIcons.Speaker,
  Camera: LucideIcons.Camera,
  Video: LucideIcons.Video,
  Mic: LucideIcons.Mic,
  Printer: LucideIcons.Printer,
  Radio: LucideIcons.Radio,
  Wifi: LucideIcons.Wifi,
  Bluetooth: LucideIcons.Bluetooth,
  Cast: LucideIcons.Cast,
  Battery: LucideIcons.Battery,
  BatteryCharging: LucideIcons.BatteryCharging,
  Power: LucideIcons.Power,
  Sun: LucideIcons.Sun,
  Moon: LucideIcons.Moon,
  CloudRain: LucideIcons.CloudRain,
  CloudSnow: LucideIcons.CloudSnow,
  CloudLightning: LucideIcons.CloudLightning,
  Umbrella: LucideIcons.Umbrella,
  Wind: LucideIcons.Wind,
  Droplet: LucideIcons.Droplet,
  Thermometer: LucideIcons.Thermometer,
  Anchor: LucideIcons.Anchor,
  Compass: LucideIcons.Compass,
  Navigation: LucideIcons.Navigation,
  Map: LucideIcons.Map,
  Globe: LucideIcons.Globe,
  Home: LucideIcons.Home,
  Building: LucideIcons.Building,
  Briefcase: LucideIcons.Briefcase,
  Coffee: LucideIcons.Coffee,
  User: LucideIcons.User,
  Users: LucideIcons.Users,
  UserPlus: LucideIcons.UserPlus,
  UserMinus: LucideIcons.UserMinus,
  UserCheck: LucideIcons.UserCheck,
  UserX: LucideIcons.UserX,
  Lock: LucideIcons.Lock,
  Unlock: LucideIcons.Unlock,
  Key: LucideIcons.Key,
  Shield: LucideIcons.Shield,
  ShieldOff: LucideIcons.ShieldOff,
  Eye: LucideIcons.Eye,
  EyeOff: LucideIcons.EyeOff,
  Bell: LucideIcons.Bell,
  BellOff: LucideIcons.BellOff,
  Flag: LucideIcons.Flag,
  Tag: LucideIcons.Tag,
  Bookmark: LucideIcons.Bookmark,
  Star: LucideIcons.Star,
  Heart: LucideIcons.Heart,
  ThumbsUp: LucideIcons.ThumbsUp,
  ThumbsDown: LucideIcons.ThumbsDown,
  Smile: LucideIcons.Smile,
  Frown: LucideIcons.Frown,
  Meh: LucideIcons.Meh,
  MessageCircle: LucideIcons.MessageCircle,
  MessageSquare: LucideIcons.MessageSquare,
  Mail: LucideIcons.Mail,
  Send: LucideIcons.Send,
  Inbox: LucideIcons.Inbox
}

const getIcon = (name: string): VueIconComponent => {
  return lucideIconMap[name] || LucideIcons.Box
}

// 滚动到选中的图标
const scrollToSelectedIcon = () => {
  nextTick(() => {
    if (!iconGridRef.value || !form.icon) return
    const activeItem = iconGridRef.value.querySelector(`[data-icon="${form.icon}"]`)
    if (activeItem) {
      activeItem.scrollIntoView({ block: 'center', behavior: 'smooth' })
    }
  })
}

const handleNodeClick = (data: ComponentCategory) => {
  // Toggle selection: if clicking the same category, deselect it
  if (store.selectedCategoryId === data.id) {
    store.setSelectedCategory(null)
  } else {
    store.setSelectedCategory(data.id)
  }
}

const handleAddRoot = () => {
  editingCategory.value = null
  parentIdForNew.value = null
  resetForm()
  dialogVisible.value = true
}

const handleAddChild = (data: ComponentCategory) => {
  // 使用统一的验证逻辑
  const { valid, error } = canBeParentForNew(data.id)
  if (!valid) {
    ElMessage.warning(error)
    return
  }
  
  editingCategory.value = null
  parentIdForNew.value = data.id
  resetForm()
  dialogVisible.value = true
}

const handleEdit = (data: ComponentCategory) => {
  editingCategory.value = data
  parentIdForNew.value = data.parentId
  form.name = data.name
  form.code = data.code
  form.icon = data.icon
  form.iconColor = data.iconColor
  dialogVisible.value = true
}

const resetForm = () => {
  form.name = ''
  form.code = ''
  form.icon = 'Folder'
  form.iconColor = 'var(--primary-color)'
}

const handleSubmit = async () => {
  if (!form.name || !form.code) {
    ElMessage.warning('请填写名称和代码')
    return
  }

  submitting.value = true
  try {
    if (editingCategory.value) {
      // 检查是否修改了上级分类
      const parentChanged = parentIdForNew.value !== editingCategory.value.parentId
      
      if (parentChanged) {
        // 验证移动是否合法
        const { valid, error } = canMoveToParent(editingCategory.value.id, parentIdForNew.value)
        if (!valid) {
          ElMessage.warning(error)
          return
        }
      }
      
      await store.updateCategory(editingCategory.value.id, {
        ...form,
        parentId: parentIdForNew.value
      })
      ElMessage.success('更新成功')
    } else {
      // 新建时验证父分类是否合法
      if (parentIdForNew.value) {
        const { valid, error } = canBeParentForNew(parentIdForNew.value)
        if (!valid) {
          ElMessage.warning(error)
          return
        }
      }
      
      await store.createCategory({
        ...form,
        parentId: parentIdForNew.value,
        sortOrder: 0 // Backend or store should handle auto-increment usually, or we pass 0 and let it be
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    store.fetchCategories(store.currentType) // Refresh
  } catch (e) {
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

const handleDelete = async (data: ComponentCategory) => {
  // Check children
  if (data.children && data.children.length > 0) {
    ElMessage.warning('请先删除子分类')
    return
  }
  // Check components
  const hasComponents = store.components.some(c => c.categoryId === data.id)
  if (hasComponents) {
    ElMessage.warning('请先删除或移动该分类下的组件')
    return
  }

  try {
    await ElMessageBox.confirm('确认删除该分类?', '警告', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await store.deleteCategory(data.id)
    ElMessage.success('删除成功')
  } catch (e) {
    // Cancelled or error
  }
}

// Drag & Drop
const allowDrag = () => true

type TreeNodeData = { id: string; parentId?: string | null; children?: TreeNodeData[]; isBuiltin?: boolean }
type TreeNode = { level: number; data: TreeNodeData; parent?: TreeNode | null }

const allowDrop = (draggingNode: TreeNode, dropNode: TreeNode, type: string) => {
  // type: 'prev', 'inner', 'next'
  
  // 1. Max depth 3 check
  // If 'inner', dropNode becomes parent. dropNode.level + draggingNode (subtree depth) <= 3
  // If 'prev'/'next', dropNode.parent becomes parent. dropNode.level + draggingNode (subtree depth) <= 3? No, draggingNode stays same level relative to parent.
  
  // Easier: calculate target level
  let targetLevel = dropNode.level
  if (type === 'inner') {
    targetLevel = dropNode.level + 1
  }
  
  // We need to know the depth of the dragging subtree
  // A simple approximation: if it's a leaf, depth=1. If it has children...
  // Since we enforce max depth 3 on creation, we assume structure is valid.
  // We just need to check if moving it to targetLevel exceeds 3.
  // This is complex to calculate perfectly without traversing draggingNode.
  // But let's assume draggingNode is the root of the dragged subtree.
  // We need to find max depth of draggingNode.
  const getDepth = (node: TreeNodeData): number => {
    if (!node.children || node.children.length === 0) return 1
    return 1 + Math.max(...node.children.map((c) => getDepth(c)))
  }
  const subtreeDepth = getDepth(draggingNode.data) // data has children structure
  
  if (targetLevel + subtreeDepth - 1 > 3) {
    return false
  }
  
  // 2. "No child if category has components" check
  // If dropping 'inner', dropNode (the new parent) must NOT have components.
  if (type === 'inner') {
    const hasComponents = store.components.some(c => c.categoryId === dropNode.data.id)
    if (hasComponents) {
      return false
    }
  }

  return true
}

const handleDrop = async (_draggingNode: TreeNode, dropNode: TreeNode, dropType: string) => {
  // Reconstruct the affected part of the tree or just send the new order?
  // The store action `reorderCategories` expects `items: Array<{ id, parentId, sortOrder }>`
  // Element Plus updates the data model automatically? 
  // No, we usually need to update manually or read the new state from the tree data.
  // The `store.categoryTree` is a getter, so it recomputes. 
  // But `el-tree` modifies the prop passed to it? 
  // `store.categoryTree` returns a NEW array every time. `el-tree` might not like that if we modify it in place.
  // Actually `el-tree` modifies the data object passed to it.
  // We should gather the new state from the tree structure and send to backend.
  
  // Wait, `store.categoryTree` is computed from `store.categories` (flat list).
  // `el-tree` modifies the structure of the data passed to it (the tree nodes).
  // We need to traverse the `store.categoryTree` (which is now modified by el-tree UI?) 
  // OR `el-tree` modifies the specific object references.
  
  // Let's traverse the `dropNode.parent`'s children to get new order.
  // Actually, easiest is to traverse the whole tree from `treeRef` or just the data.
  // Since `store.categoryTree` is computed, modifying the objects inside it *might* not reflect back to `store.categories` directly if `buildTree` makes copies.
  // Looking at `component.ts`:
  // `map.set(cat.id, { ...cat, children: [] })` -> It creates SHALLOW COPIES.
  // So modifying children array in the tree view does NOT update the `parentId` property in `store.categories`.
  
  // So we need to:
  // 1. Identify what changed.
  // 2. Construct the update payload.
  
  // When dropped:
  // draggingNode.data.parentId should be updated.
  // dropNode.parent.children order is updated.
  
  // Let's assume we just want to save the new state.
  // We can traverse the `data` (which `el-tree` updated) to build the list.
  // But `data` prop is `store.categoryTree`. We need to check if `el-tree` modified that array in-place.
  // If `buildTree` returns new objects, `el-tree` modifies those new objects.
  
  // Let's rely on `dropNode` and `dropType` to figure out the new parent and siblings.
  let newParentId: string | null = null
  let siblings: TreeNodeData[] = []
  
  if (dropType === 'inner') {
    newParentId = dropNode.data.id
    siblings = dropNode.data.children || [] // The draggingNode is already inserted by el-tree here?
    // Actually Element Plus modifies the data before emitting node-drop usually.
  } else {
    newParentId = dropNode.data.parentId ?? null
    // To find siblings, we need the parent node's children.
    // If root, we use the root list.
    if (!dropNode.parent || dropNode.parent.level === 0) {
      // It's root
      siblings = (treeRef.value?.data || []) as TreeNodeData[]
    } else {
      siblings = dropNode.parent.data.children || []
    }
  }
  
  // Map siblings to { id, parentId, sortOrder }
  const updates = siblings.map((node, index: number) => ({
    id: node.id,
    parentId: newParentId ?? null,
    sortOrder: index
  }))
  
  await store.reorderCategories(updates)
}
</script>

<style scoped lang="scss">
.category-tree-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color-overlay);
  border-right: 1px solid var(--el-border-color-light);
  
  .tree-header {
    padding: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--el-border-color-light);
    
    .title {
      font-weight: bold;
      color: var(--primary-color);
      text-transform: uppercase;
      letter-spacing: 1px;
    }
  }
  
  // Skeleton loading styles
  .tree-skeleton {
    flex: 1;
    padding: 12px 8px;
    overflow: hidden;
    
    .skeleton-tree-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 8px;
      margin-bottom: 4px;
      
      &.indent-1 {
        padding-left: 28px;
      }
      
      &.indent-2 {
        padding-left: 48px;
      }
      
      .skeleton-icon {
        width: 20px;
        height: 20px;
        flex-shrink: 0;
      }
      
      .skeleton-text {
        width: 120px;
        height: 16px;
      }
      
      .skeleton-text-short {
        width: 80px;
        height: 16px;
      }
    }
  }
  
  .cyber-tree {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
    background: transparent;
    color: var(--text-color);
    
    :deep(.el-tree-node__content) {
      height: 40px;
      border-radius: 4px;
      margin-bottom: 2px;
      color: var(--text-color);
      
      &:hover {
        background: var(--hover-bg);
      }
    }
    
    :deep(.el-tree-node.is-current > .el-tree-node__content) {
      background: var(--el-color-primary-light-9);
      color: var(--primary-color);
      border-left: 2px solid var(--primary-color);
    }

    :deep(.el-tree-node__expand-icon) {
      color: var(--text-color-secondary);
      &.is-leaf {
        color: transparent;
      }
    }
  }
  
  .custom-tree-node {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-right: 8px;
    width: 100%;
    
    .node-content {
      display: flex;
      align-items: center;
      gap: 8px;
      flex: 1;
      min-width: 0;
      
      .node-icon {
        flex-shrink: 0;
      }
      
      .node-label {
        font-size: 14px;
        font-weight: 500;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      
      .count-tag {
        flex-shrink: 0;
        margin-left: 4px;
        background: var(--primary-bg);
        border-color: var(--primary-color);
        color: var(--primary-color);
        font-size: 11px;
        padding: 0 6px;
        height: 18px;
        line-height: 18px;
      }
    }
    
    .node-actions {
      display: none;
      gap: 2px;
      
      .action-btn {
        padding: 4px 6px;
        border-radius: 4px;
        transition: all 0.2s;
        
        &.add-btn {
          color: var(--el-color-success);
          &:hover {
            background: var(--success-bg);
            color: var(--el-color-success-light-3);
          }
        }
        
        &.edit-btn {
          color: var(--el-color-primary);
          &:hover {
            background: var(--primary-bg);
            color: var(--el-color-primary-light-3);
          }
        }
        
        &.delete-btn {
          color: var(--el-color-danger);
          &:hover {
            background: var(--error-bg);
            color: var(--el-color-danger-light-3);
          }
        }
      }
    }
    
    &:hover .node-actions {
      display: flex;
    }
  }

  .icon-btn {
    display: flex;
    align-items: center;
    width: 100%;
    justify-content: flex-start;
  }

  .icon-picker-content {
    display: flex;
    flex-direction: column;
    width: 100%;
  }
  
  .mb-2 {
    margin-bottom: 8px;
  }

  .icon-grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
    max-height: 240px;
    overflow-y: auto;
    padding: 8px;

    .icon-item {
      width: 40px;
      height: 40px;
      display: flex;
      justify-content: center;
      align-items: center;
      border: 1px solid transparent;
      border-radius: 6px;
      cursor: pointer;
      font-size: 20px;
      color: var(--text-color);
      transition: all 0.2s ease;

      &:hover {
        background: var(--el-fill-color-light);
        transform: scale(1.1);
      }

      &.active {
        background: var(--primary-bg);
        border-color: var(--primary-color);
        color: var(--primary-color);
        box-shadow: var(--cyber-glow);
        transform: scale(1.1);
      }
    }
  }
  
  // Tree select custom node styles
  .parent-tree-select {
    width: 100%;
  }
  
  .tree-select-node {
    display: flex;
    align-items: center;
    gap: 6px;
    
    .tree-select-icon {
      flex-shrink: 0;
      font-size: 14px;
    }
    
    .tree-select-label {
      flex: 1;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    
    .tree-select-count {
      flex-shrink: 0;
      font-size: 12px;
      color: var(--text-color-secondary);
    }
  }
}
</style>

<!-- 全局样式：用于 teleported 到 body 的 popover 内容 -->
<style lang="scss">
.el-popover {
  .icon-picker-content {
    display: flex;
    flex-direction: column;
    width: 100%;
  }

  .icon-grid {
    display: grid !important;
    grid-template-columns: repeat(6, 1fr) !important;
    gap: 8px;
    max-height: 240px;
    overflow-x: hidden;
    overflow-y: auto;
    padding: 8px;

    .icon-item {
      width: 40px;
      height: 40px;
      display: flex !important;
      justify-content: center;
      align-items: center;
      border: 1px solid transparent;
      border-radius: 6px;
      cursor: pointer;
      font-size: 20px;
      color: var(--text-color);
      transition: all 0.2s ease;
      flex-shrink: 0;

      &:hover {
        background: var(--el-fill-color-light);
        transform: scale(1.1);
      }

      &.active {
        background: var(--primary-bg);
        border-color: var(--primary-color);
        color: var(--primary-color);
        box-shadow: var(--cyber-glow);
        transform: scale(1.1);
      }
    }
  }
}
</style>
