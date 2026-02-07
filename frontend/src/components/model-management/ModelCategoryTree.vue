<template>
  <div class="category-tree">
    <div class="tree-header">
      <span class="title">模型分类</span>
      <el-button type="primary" link @click="handleAdd">
        <el-icon><Plus /></el-icon>
      </el-button>
    </div>

    <div class="tree-body">
      <div
        class="tree-item all-item"
        :class="{ active: !store.selectedCategoryId }"
        @click="store.selectCategory(null)"
      >
        <el-icon><Folder /></el-icon>
        <span>全部模型</span>
        <span class="count">{{ store.models.length }}</span>
      </div>

      <el-tree
        ref="treeRef"
        :data="store.categoryTree"
        node-key="id"
        :props="{ label: 'name', children: 'children' }"
        :expand-on-click-node="false"
        :highlight-current="true"
        :current-node-key="store.selectedCategoryId ?? ''"
        default-expand-all
        draggable
        @node-click="handleNodeClick"
        @node-drop="handleDrop"
      >
        <template #default="{ node, data }">
          <div class="tree-node">
            <div class="node-label">
              <el-icon :style="{ color: data.iconColor }">
                <component :is="getIcon(data.icon)" />
              </el-icon>
              <span>{{ data.name }}</span>
              <span class="count">{{ data.modelCount || 0 }}</span>
            </div>
            <div class="node-actions" @click.stop>
              <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, data)">
                <el-icon class="more-btn"><MoreFilled /></el-icon>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="edit">编辑</el-dropdown-item>
                    <el-dropdown-item command="addChild" :disabled="node.level >= 3">添加子分类</el-dropdown-item>
                    <el-dropdown-item command="delete" divided>
                      <span style="color: var(--el-color-danger)">删除</span>
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </div>
        </template>
      </el-tree>
    </div>

    <!-- Add/Edit Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingCategory ? '编辑分类' : '新建分类'"
      width="420px"
      append-to-body
    >
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="编码" required>
          <el-input v-model="form.code" placeholder="请输入分类编码" :disabled="!!editingCategory" />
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
        <el-form-item label="图标颜色">
          <el-color-picker v-model="form.iconColor" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import { Plus, MoreFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as LucideIcons from 'lucide-vue-next'
import { useModelStore } from '@/stores/model'
import type { ModelCategory } from '@/types'
import type { VueIconComponent } from '@/types'

const store = useModelStore()
const treeRef = ref()
const dialogVisible = ref(false)
const editingCategory = ref<ModelCategory | null>(null)
const parentIdForNew = ref<string | null>(null)
const saving = ref(false)
const iconSearch = ref('')
const iconGridRef = ref<HTMLElement | null>(null)

const form = ref({
  name: '',
  code: '',
  icon: 'Folder',
  iconColor: '#409EFF',
})

// ============ 分类层级与验证逻辑 ============

function getCategoryLevel(categoryId: string | null): number {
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

function findCategoryInTree(tree: ModelCategory[], id: string): ModelCategory | null {
  for (const node of tree) {
    if (node.id === id) return node
    if (node.children && node.children.length > 0) {
      const found = findCategoryInTree(node.children, id)
      if (found) return found
    }
  }
  return null
}

function getTreeDepth(node: ModelCategory): number {
  if (!node.children || node.children.length === 0) return 1
  return 1 + Math.max(...node.children.map(c => getTreeDepth(c)))
}

function getCategoryMaxDepth(categoryId: string): number {
  const category = findCategoryInTree(store.categoryTree, categoryId)
  if (!category) return 1
  return getTreeDepth(category)
}

function isDescendant(ancestorId: string, descendantId: string): boolean {
  const ancestor = findCategoryInTree(store.categoryTree, ancestorId)
  if (!ancestor) return false
  const check = (node: ModelCategory): boolean => {
    if (node.id === descendantId) return true
    return node.children ? node.children.some(child => check(child)) : false
  }
  return check(ancestor)
}

function canMoveToParent(sourceId: string, targetId: string | null): { valid: boolean; error: string } {
  if (!targetId) {
    const sourceDepth = getCategoryMaxDepth(sourceId)
    if (sourceDepth > 3) return { valid: false, error: '移动后将超出三级分类限制' }
    return { valid: true, error: '' }
  }
  if (sourceId === targetId) return { valid: false, error: '不能将分类移动到自身' }
  if (isDescendant(sourceId, targetId)) return { valid: false, error: '不能将分类移动到其子分类下' }
  const hasModels = store.models.some(m => m.categoryId === targetId)
  if (hasModels) return { valid: false, error: '目标分类下已有模型，无法移动' }
  const targetLevel = getCategoryLevel(targetId)
  const sourceDepth = getCategoryMaxDepth(sourceId)
  if (targetLevel + sourceDepth > 3) return { valid: false, error: '移动后将超出三级分类限制' }
  return { valid: true, error: '' }
}

function canBeParentForNew(targetId: string): { valid: boolean; error: string } {
  const hasModels = store.models.some(m => m.categoryId === targetId)
  if (hasModels) return { valid: false, error: '该分类下已有模型，无法添加子分类' }
  const targetLevel = getCategoryLevel(targetId)
  if (targetLevel >= 3) return { valid: false, error: '已达到三级分类限制，无法继续添加子分类' }
  return { valid: true, error: '' }
}

const availableParentCategories = computed(() => {
  const filterForNew = (nodes: ModelCategory[]): ModelCategory[] => {
    return nodes.map(node => {
      const { valid } = canBeParentForNew(node.id)
      return {
        ...node,
        disabled: !valid,
        children: node.children ? filterForNew(node.children) : []
      }
    })
  }
  const filterForEdit = (nodes: ModelCategory[], sourceId: string): ModelCategory[] => {
    return nodes.map(node => {
      const { valid } = canMoveToParent(sourceId, node.id)
      return {
        ...node,
        disabled: !valid,
        children: node.children ? filterForEdit(node.children, sourceId) : []
      }
    })
  }
  if (!editingCategory.value) return filterForNew(store.categoryTree)
  return filterForEdit(store.categoryTree, editingCategory.value.id)
})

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

function getIcon(name: string): VueIconComponent {
  return lucideIconMap[name] || LucideIcons.Box
}

function scrollToSelectedIcon() {
  nextTick(() => {
    if (!iconGridRef.value || !form.value.icon) return
    const activeItem = iconGridRef.value.querySelector(`[data-icon="${form.value.icon}"]`)
    if (activeItem) {
      activeItem.scrollIntoView({ block: 'center', behavior: 'smooth' })
    }
  })
}

function handleNodeClick(data: ModelCategory) {
  store.selectCategory(data.id)
  store.fetchModels(data.id)
}

function handleAdd() {
  editingCategory.value = null
  parentIdForNew.value = null
  form.value = { name: '', code: '', icon: 'Folder', iconColor: '#409EFF' }
  dialogVisible.value = true
}

function handleCommand(cmd: string, data: ModelCategory) {
  if (cmd === 'edit') {
    editingCategory.value = data
    parentIdForNew.value = data.parentId
    form.value = {
      name: data.name,
      code: data.code,
      icon: data.icon,
      iconColor: data.iconColor,
    }
    dialogVisible.value = true
  } else if (cmd === 'addChild') {
    const { valid, error } = canBeParentForNew(data.id)
    if (!valid) {
      ElMessage.warning(error)
      return
    }
    editingCategory.value = null
    parentIdForNew.value = data.id
    form.value = { name: '', code: '', icon: 'Folder', iconColor: '#409EFF' }
    dialogVisible.value = true
  } else if (cmd === 'delete') {
    handleDelete(data)
  }
}

async function handleSave() {
  if (!form.value.name || !form.value.code) {
    ElMessage.warning('请填写名称和编码')
    return
  }
  saving.value = true
  try {
    if (editingCategory.value) {
      const parentChanged = parentIdForNew.value !== editingCategory.value.parentId
      if (parentChanged) {
        const { valid, error } = canMoveToParent(editingCategory.value.id, parentIdForNew.value)
        if (!valid) {
          ElMessage.warning(error)
          saving.value = false
          return
        }
      }
      await store.updateCategory(editingCategory.value.id, {
        ...form.value,
        parentId: parentIdForNew.value,
      })
      ElMessage.success('更新成功')
    } else {
      if (parentIdForNew.value) {
        const { valid, error } = canBeParentForNew(parentIdForNew.value)
        if (!valid) {
          ElMessage.warning(error)
          saving.value = false
          return
        }
      }
      await store.createCategory({
        ...form.value,
        parentId: parentIdForNew.value,
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    store.fetchCategories()
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '操作失败'
    ElMessage.error(msg)
  } finally {
    saving.value = false
  }
}

async function handleDelete(data: ModelCategory) {
  if (data.children && data.children.length > 0) {
    ElMessage.warning('请先删除子分类')
    return
  }
  const hasModels = store.models.some(m => m.categoryId === data.id)
  if (hasModels) {
    ElMessage.warning('请先删除或移动该分类下的模型')
    return
  }
  try {
    await ElMessageBox.confirm(`确定删除分类「${data.name}」？`, '提示', { type: 'warning' })
    await store.deleteCategory(data.id)
    if (store.selectedCategoryId === data.id) {
      store.selectCategory(null)
      store.fetchModels()
    }
    ElMessage.success('删除成功')
  } catch { /* cancelled */ }
}

async function handleDrop() {
  // Collect new order from tree
  const items = store.categories.map((c, i) => ({
    id: c.id,
    parentId: c.parentId,
    sortOrder: i,
  }))
  await store.reorderCategories(items)
}
</script>

<style scoped lang="scss">
.category-tree {
  height: 100%;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-color);
  background: var(--panel-bg-color, transparent);
}

.tree-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);

  .title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-color);
  }
}

.tree-body {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.all-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 6px;
  cursor: pointer;
  color: var(--text-color);
  margin-bottom: 4px;
  transition: all 0.2s;

  &:hover {
    background: var(--hover-bg);
  }

  &.active {
    background: var(--primary-color-light);
    color: var(--primary-color);
  }

  .count {
    margin-left: auto;
    font-size: 12px;
    color: var(--text-color-secondary);
  }
}

.tree-node {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding-right: 4px;

  .node-label {
    display: flex;
    align-items: center;
    gap: 6px;
    flex: 1;
    overflow: hidden;

    span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .count {
      margin-left: auto;
      font-size: 12px;
      color: var(--text-color-secondary);
      flex-shrink: 0;
    }
  }

  .node-actions {
    opacity: 0;
    transition: opacity 0.2s;

    .more-btn {
      cursor: pointer;
      padding: 4px;
      border-radius: 4px;

      &:hover {
        background: var(--hover-bg);
      }
    }
  }

  &:hover .node-actions {
    opacity: 1;
  }
}

:deep(.el-tree-node__content) {
  height: 36px;
  border-radius: 6px;
  padding-right: 8px;
}

.icon-btn {
  display: flex;
  align-items: center;
  width: 100%;
  justify-content: flex-start;
}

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

.mr-2 {
  margin-right: 8px;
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
      background: var(--el-color-primary-light-9);
      border-color: var(--el-color-primary);
      color: var(--el-color-primary);
      transform: scale(1.1);
    }
  }
}
</style>
