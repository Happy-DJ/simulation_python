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
        <el-form-item label="图标">
          <el-input v-model="form.icon" placeholder="图标名称" />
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
import { ref, shallowRef } from 'vue'
import { Plus, Folder, MoreFilled, FolderOpened, Box, Files } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useModelStore } from '@/stores/model'
import type { ModelCategory } from '@/types'

const store = useModelStore()
const treeRef = ref()
const dialogVisible = ref(false)
const editingCategory = ref<ModelCategory | null>(null)
const parentId = ref<string | null>(null)
const saving = ref(false)

const form = ref({
  name: '',
  code: '',
  icon: 'Folder',
  iconColor: '#409EFF',
})

const iconMap: Record<string, unknown> = {
  Folder, FolderOpened, Box, Files, Plus,
}

function getIcon(name: string) {
  return iconMap[name] || Folder
}

function handleNodeClick(data: ModelCategory) {
  store.selectCategory(data.id)
  store.fetchModels(data.id)
}

function handleAdd() {
  editingCategory.value = null
  parentId.value = null
  form.value = { name: '', code: '', icon: 'Folder', iconColor: '#409EFF' }
  dialogVisible.value = true
}

function handleCommand(cmd: string, data: ModelCategory) {
  if (cmd === 'edit') {
    editingCategory.value = data
    parentId.value = data.parentId
    form.value = {
      name: data.name,
      code: data.code,
      icon: data.icon,
      iconColor: data.iconColor,
    }
    dialogVisible.value = true
  } else if (cmd === 'addChild') {
    editingCategory.value = null
    parentId.value = data.id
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
      await store.updateCategory(editingCategory.value.id, form.value)
      ElMessage.success('更新成功')
    } else {
      await store.createCategory({
        ...form.value,
        parentId: parentId.value,
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '操作失败'
    ElMessage.error(msg)
  } finally {
    saving.value = false
  }
}

async function handleDelete(data: ModelCategory) {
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
  background: var(--bg-color);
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
</style>
