<template>
  <div class="model-list">
    <div class="list-header">
      <div class="header-left">
        <el-input
          v-model="searchText"
          placeholder="搜索模型..."
          :prefix-icon="Search"
          clearable
          class="search-input"
        />
      </div>
      <div class="header-right">
        <el-radio-group v-model="viewMode" size="small">
          <el-radio-button value="card">
            <el-icon><Grid /></el-icon>
          </el-radio-button>
          <el-radio-button value="list">
            <el-icon><List /></el-icon>
          </el-radio-button>
        </el-radio-group>
        <el-button type="primary" @click="$emit('upload')">
          <el-icon><Upload /></el-icon>
          <span>上传模型</span>
        </el-button>
      </div>
    </div>

    <div class="list-body">
      <!-- Loading -->
      <div v-if="store.loading" class="loading-state">
        <el-skeleton :rows="4" animated />
      </div>

      <!-- Empty -->
      <el-empty v-else-if="displayModels.length === 0" description="暂无模型" />

      <!-- Card View -->
      <div v-else-if="viewMode === 'card'" class="card-grid">
        <div
          v-for="model in displayModels"
          :key="model.id"
          class="model-card"
          @click="$emit('preview', model)"
        >
          <div class="card-thumbnail">
            <img
              v-if="model.thumbnailPath"
              :src="model.thumbnailPath"
              :alt="model.name"
            />
            <div v-else class="no-thumbnail">
              <el-icon :size="40"><Box /></el-icon>
            </div>
            <div class="card-format">{{ model.fileFormat.toUpperCase() }}</div>
          </div>
          <div class="card-info">
            <div class="card-name" :title="model.name">{{ model.name }}</div>
            <div class="card-meta">
              <span>{{ formatFileSize(model.fileSize) }}</span>
            </div>
          </div>
          <div class="card-actions" @click.stop>
            <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, model)">
              <el-icon class="more-btn"><MoreFilled /></el-icon>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="preview">预览</el-dropdown-item>
                  <el-dropdown-item command="edit">编辑</el-dropdown-item>
                  <el-dropdown-item command="delete" divided>
                    <span style="color: var(--el-color-danger)">删除</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>
      </div>

      <!-- List View -->
      <el-table v-else :data="displayModels" class="model-table" @row-click="(row: Model3DItem) => $emit('preview', row)">
        <el-table-column label="缩略图" width="80">
          <template #default="{ row }">
            <div class="table-thumb">
              <img v-if="row.thumbnailPath" :src="row.thumbnailPath" />
              <el-icon v-else :size="24"><Box /></el-icon>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="code" label="编码" width="120" />
        <el-table-column label="格式" width="80">
          <template #default="{ row }">
            <el-tag size="small" type="info">{{ row.fileFormat.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="100">
          <template #default="{ row }">{{ formatFileSize(row.fileSize) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'enabled' ? 'success' : 'info'" size="small">
              {{ row.status === 'enabled' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click.stop="$emit('preview', row)">预览</el-button>
            <el-button link type="danger" @click.stop="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Search, Grid, List, Upload, Box, MoreFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useModelStore } from '@/stores/model'
import type { Model3DItem } from '@/types'

const store = useModelStore()
const searchText = ref('')
const viewMode = ref<'card' | 'list'>('card')

defineEmits<{
  (e: 'upload'): void
  (e: 'preview', model: Model3DItem): void
}>()

const displayModels = computed(() => {
  const list = store.selectedCategoryId
    ? store.models.filter(m => m.categoryId === store.selectedCategoryId)
    : store.models
  if (!searchText.value) return list
  const q = searchText.value.toLowerCase()
  return list.filter(m =>
    m.name.toLowerCase().includes(q) || m.code.toLowerCase().includes(q)
  )
})

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function handleCommand(cmd: string, model: Model3DItem) {
  if (cmd === 'preview') {
    // handled by emit
  } else if (cmd === 'delete') {
    handleDelete(model)
  }
}

async function handleDelete(model: Model3DItem) {
  try {
    await ElMessageBox.confirm(`确定删除模型「${model.name}」？`, '提示', { type: 'warning' })
    await store.deleteModel(model.id)
    store.fetchCategories()
    ElMessage.success('删除成功')
  } catch { /* cancelled */ }
}
</script>

<style scoped lang="scss">
.model-list {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);

  .header-left {
    .search-input {
      width: 260px;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }
}

.list-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}

.loading-state {
  padding: 20px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.model-card {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.2s;
  background: var(--card-bg, var(--bg-color));
  position: relative;

  &:hover {
    border-color: var(--primary-color);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);

    .card-actions {
      opacity: 1;
    }
  }

  .card-thumbnail {
    height: 160px;
    background: var(--fill-color, #1a1a2e);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    overflow: hidden;

    img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .no-thumbnail {
      color: var(--text-color-secondary);
      opacity: 0.5;
    }

    .card-format {
      position: absolute;
      top: 8px;
      right: 8px;
      background: rgba(0, 0, 0, 0.6);
      color: #fff;
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 4px;
    }
  }

  .card-info {
    padding: 10px 12px;

    .card-name {
      font-size: 14px;
      font-weight: 500;
      color: var(--text-color);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .card-meta {
      font-size: 12px;
      color: var(--text-color-secondary);
      margin-top: 4px;
    }
  }

  .card-actions {
    position: absolute;
    top: 8px;
    left: 8px;
    opacity: 0;
    transition: opacity 0.2s;

    .more-btn {
      background: rgba(0, 0, 0, 0.6);
      color: #fff;
      padding: 4px;
      border-radius: 4px;
      cursor: pointer;
    }
  }
}

.table-thumb {
  width: 48px;
  height: 48px;
  border-radius: 4px;
  overflow: hidden;
  background: var(--fill-color, #1a1a2e);
  display: flex;
  align-items: center;
  justify-content: center;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}
</style>
