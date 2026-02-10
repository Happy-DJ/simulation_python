<template>
  <div class="model-list">
    <div class="list-toolbar">
      <el-input
        v-model="searchText"
        placeholder="搜索模型名称/编码..."
        :prefix-icon="Search"
        clearable
        class="search-input"
      />
      <div class="spacer"></div>
      <el-radio-group v-model="viewMode" size="small" class="view-toggle">
        <el-radio-button value="card">
          <el-icon><Grid /></el-icon>
        </el-radio-button>
        <el-radio-button value="list">
          <el-icon><List /></el-icon>
        </el-radio-button>
      </el-radio-group>
      <el-button type="primary" :icon="Upload" @click="$emit('upload')" class="ml-4">
        上传模型
      </el-button>
    </div>

    <!-- Card View -->
    <div v-if="viewMode === 'card'" class="card-view-container">
      <!-- Loading -->
      <div v-if="store.loading" class="model-grid">
        <div v-for="i in 6" :key="i" class="model-card skeleton-card">
          <el-skeleton animated :throttle="200">
            <template #template>
              <div class="card-thumbnail">
                <el-skeleton-item variant="rect" style="width: 100%; height: 100%" />
              </div>
              <div class="card-info">
                <el-skeleton-item variant="text" style="width: 60%; height: 16px" />
                <el-skeleton-item variant="text" style="width: 40%; height: 12px; margin-top: 6px" />
              </div>
            </template>
          </el-skeleton>
        </div>
      </div>

      <template v-else>
        <!-- Empty -->
        <div v-if="displayModels.length === 0" class="empty-state">
          暂无模型
        </div>

        <div v-else class="model-grid">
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
                <span class="version-text">v{{ model.version }}</span>
                <el-tag v-if="model.status === 'enabled'" size="small" type="success" effect="plain">启用</el-tag>
                <el-tag v-else size="small" type="info" effect="plain">禁用</el-tag>
              </div>
            </div>
            <div class="card-footer" @click.stop>
              <el-button link size="small" type="primary" @click="$emit('preview', model)">预览</el-button>
              <el-button link size="small" type="warning" @click="$emit('edit', model)">编辑</el-button>
              <el-button link size="small" type="danger" @click="handleDelete(model)">删除</el-button>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- List View -->
    <div v-if="viewMode !== 'card' && store.loading" class="table-skeleton">
      <el-skeleton :rows="4" animated />
    </div>
    <el-table
      v-else-if="viewMode !== 'card'"
      :data="displayModels"
      class="cyber-table"
      row-key="id"
      stripe
      @row-click="(row: Model3DItem) => $emit('preview', row)"
    >
      <el-table-column label="缩略图" width="80" align="center">
        <template #default="{ row }">
          <div class="table-thumb">
            <img v-if="row.thumbnailPath" :src="row.thumbnailPath" />
            <el-icon v-else :size="24"><Box /></el-icon>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" min-width="150" sortable>
        <template #default="{ row }">
          <span class="name-text">{{ row.name }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column label="格式" width="80" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.fileFormat.toUpperCase() }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ formatFileSize(row.fileSize) }}</template>
      </el-table-column>
      <el-table-column label="版本" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="warning" effect="plain">v{{ row.version }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === 'enabled' ? 'success' : 'info'" size="small">
            {{ row.status === 'enabled' ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170" align="right" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click.stop="$emit('preview', row)">预览</el-button>
          <el-button link type="warning" @click.stop="$emit('edit', row)">编辑</el-button>
          <el-button link type="danger" @click.stop="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Search, Grid, List, Upload, Box } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useModelStore } from '@/stores/model'
import type { Model3DItem } from '@/types'

const store = useModelStore()
const searchText = ref('')
const viewMode = ref<'card' | 'list'>('card')

defineEmits<{
  (e: 'upload'): void
  (e: 'preview', model: Model3DItem): void
  (e: 'edit', model: Model3DItem): void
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
  padding: 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color);

  .list-toolbar {
    display: flex;
    gap: 16px;
    margin-bottom: 16px;
    align-items: center;

    .search-input {
      width: 240px;
    }

    .spacer {
      flex: 1;
    }

    .ml-4 {
      margin-left: 16px;
    }
  }

  // Card View
  .card-view-container {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
  }

  .model-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
    gap: 20px;
  }

  .model-card {
    background: var(--el-bg-color-overlay);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 12px;
    overflow: hidden;
    cursor: pointer;
    transition: all 0.3s ease;
    display: flex;
    flex-direction: column;
    position: relative;
    box-shadow: 0 4px 12px var(--shadow-color, rgba(0, 0, 0, 0.08));

    &:hover {
      transform: translateY(-4px);
      box-shadow: 0 8px 24px var(--shadow-color, rgba(0, 0, 0, 0.12)), var(--cyber-glow, none);
      border-color: var(--primary-color);
    }

    .card-thumbnail {
      height: 160px;
      background: var(--el-fill-color-lighter);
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
        color: var(--el-text-color-secondary);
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
      padding: 12px 16px 8px;

      .card-name {
        font-size: 15px;
        font-weight: 600;
        color: var(--text-color);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .card-meta {
        font-size: 12px;
        color: var(--text-color-secondary);
        margin-top: 6px;
        display: flex;
        align-items: center;
        gap: 8px;
      }
    }

    .card-footer {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      border-top: 1px solid var(--el-border-color-lighter);
      padding: 8px 16px;
      margin-top: auto;
    }
  }

  .empty-state {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 200px;
    color: var(--text-color-secondary);
  }

  // Table skeleton
  .table-skeleton {
    flex: 1;
    padding: 20px;
  }

  // Table Styles
  .cyber-table {
    flex: 1;
    background: transparent;

    --el-table-header-bg-color: var(--card-bg);
    --el-table-tr-bg-color: transparent;
    --el-table-border-color: var(--el-border-color-lighter);
    --el-table-row-hover-bg-color: var(--hover-bg);

    :deep(.el-table__header-wrapper) {
      th {
        background: var(--card-bg) !important;
        color: var(--text-color) !important;
        font-weight: 600;
        border-bottom: 1px solid var(--el-border-color-lighter) !important;
      }
    }

    :deep(.el-table__body-wrapper) {
      .el-table__row {
        background: transparent;

        td {
          background: transparent !important;
          color: var(--text-color) !important;
          border-bottom: 1px solid var(--border-color);
        }

        &.el-table__row--striped td {
          background: var(--el-fill-color-lighter) !important;
        }

        &:hover td {
          background: var(--hover-bg) !important;
        }

        &.el-table__row--striped:hover td {
          background: var(--active-bg) !important;
        }
      }
    }

    color: var(--text-color);
    :deep(th), :deep(td) {
      color: var(--text-color) !important;
    }

    .table-thumb {
      width: 48px;
      height: 48px;
      border-radius: 8px;
      overflow: hidden;
      background: var(--el-fill-color-lighter);
      display: flex;
      align-items: center;
      justify-content: center;
      margin: 0 auto;
      box-shadow: 0 2px 6px var(--shadow-color, rgba(0, 0, 0, 0.08));

      img {
        width: 100%;
        height: 100%;
        object-fit: cover;
      }
    }

    .name-text {
      font-weight: 600;
      color: var(--text-color);
    }
  }
}
</style>
