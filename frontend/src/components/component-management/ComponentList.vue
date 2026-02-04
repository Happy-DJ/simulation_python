<template>
  <div class="component-list">
    <div class="list-toolbar">
      <el-input
        v-model="searchQuery"
        placeholder="搜索组件名称/代码..."
        prefix-icon="Search"
        class="search-input"
        clearable
      />
      <el-select v-model="statusFilter" placeholder="状态过滤" clearable class="status-filter-select">
        <el-option label="启用" value="enabled" />
        <el-option label="禁用" value="disabled" />
      </el-select>
      <div class="spacer"></div>
      
      <el-radio-group v-model="viewMode" size="small" class="view-toggle">
        <el-radio-button label="card">
          <el-icon><Grid /></el-icon>
        </el-radio-button>
        <el-radio-button label="list">
          <el-icon><Menu /></el-icon>
        </el-radio-button>
      </el-radio-group>
      
      <el-button type="primary" :icon="Plus" @click="$emit('create')" class="ml-4">
        新建组件
      </el-button>
    </div>

    <!-- Card View -->
    <div v-if="viewMode === 'card'" class="card-view-container">
      <!-- Skeleton loading for card view -->
      <div v-if="store.loading" class="component-grid">
        <div v-for="i in 6" :key="i" class="component-card skeleton-card">
          <el-skeleton animated :throttle="200">
            <template #template>
              <div class="card-icon-section">
                <el-skeleton-item variant="rect" class="skeleton-icon-large" />
              </div>
              <div class="card-info-section">
                <div class="info-row main-row">
                  <el-skeleton-item variant="text" class="skeleton-title" />
                  <el-skeleton-item variant="rect" class="skeleton-switch" />
                </div>
                <div class="info-row secondary-row">
                  <el-skeleton-item variant="text" class="skeleton-code" />
                  <div class="skeleton-tags">
                    <el-skeleton-item variant="rect" class="skeleton-tag" />
                    <el-skeleton-item variant="rect" class="skeleton-tag" />
                  </div>
                </div>
              </div>
              <div class="card-footer skeleton-footer">
                <el-skeleton-item variant="text" class="skeleton-btn" />
                <el-skeleton-item variant="text" class="skeleton-btn" />
                <el-skeleton-item variant="text" class="skeleton-btn" />
              </div>
            </template>
          </el-skeleton>
        </div>
      </div>
      <template v-else>
        <div v-if="filteredList.length === 0" class="empty-state">
          暂无数据
        </div>
        <div class="component-grid">
        <div v-for="comp in filteredList" :key="comp.id" class="component-card">
          <!-- Icon centered and enlarged -->
          <div class="card-icon-section">
            <div class="icon-wrapper-large" :style="{ backgroundColor: comp.backgroundColor || 'var(--card-bg)' }">
              <el-icon :style="{ color: comp.iconColor || 'var(--text-color)' }" size="48">
                <component :is="getIcon(comp.icon)" />
              </el-icon>
            </div>
          </div>
          
          <!-- Info section below icon -->
          <div class="card-info-section">
            <div class="info-row main-row">
              <div class="comp-title">{{ comp.name }}</div>
              <el-switch
                v-model="comp.status"
                active-value="enabled"
                inactive-value="disabled"
                size="small"
                @change="(val: string) => handleStatusChange(comp, val)"
                :loading="loadingIds.includes(comp.id)"
              />
            </div>
            <div class="info-row secondary-row">
              <div class="comp-code">{{ comp.code }}</div>
              <div class="comp-meta">
                <el-tag size="small" type="warning" effect="dark" class="version-tag">V{{ comp.version }}</el-tag>
                <el-tag size="small" type="success" effect="plain" class="category-tag">{{ store.getCategoryName(comp.categoryId) }}</el-tag>
                <el-tag size="small" v-if="comp.scope" type="info" effect="plain" class="scope-tag">{{ getScopeLabel(comp.scope) }}</el-tag>
              </div>
            </div>
          </div>
          
          <!-- Actions footer -->
          <div class="card-footer">
            <el-button link size="small" type="primary" @click="$emit('edit', comp)">编辑</el-button>
            <el-button link size="small" type="warning" @click="$emit('history', comp)">历史</el-button>
            <el-button link size="small" type="danger" @click="handleDelete(comp)">删除</el-button>
          </div>
        </div>
      </div>
      </template>
    </div>

    <!-- List View -->
    <!-- Skeleton loading for table view -->
    <div v-if="viewMode !== 'card' && store.loading" class="table-skeleton">
      <el-skeleton animated :throttle="200">
        <template #template>
          <div class="skeleton-table-header">
            <el-skeleton-item variant="text" class="skeleton-th" />
            <el-skeleton-item variant="text" class="skeleton-th-wide" />
            <el-skeleton-item variant="text" class="skeleton-th" />
            <el-skeleton-item variant="text" class="skeleton-th" />
            <el-skeleton-item variant="text" class="skeleton-th" />
            <el-skeleton-item variant="text" class="skeleton-th" />
            <el-skeleton-item variant="text" class="skeleton-th" />
          </div>
          <div v-for="i in 5" :key="i" class="skeleton-table-row">
            <el-skeleton-item variant="rect" class="skeleton-cell-icon" />
            <el-skeleton-item variant="text" class="skeleton-cell-name" />
            <el-skeleton-item variant="rect" class="skeleton-cell-tag" />
            <el-skeleton-item variant="rect" class="skeleton-cell-tag" />
            <el-skeleton-item variant="text" class="skeleton-cell-code" />
            <el-skeleton-item variant="rect" class="skeleton-cell-version" />
            <el-skeleton-item variant="rect" class="skeleton-cell-switch" />
            <div class="skeleton-cell-actions">
              <el-skeleton-item variant="text" class="skeleton-action" />
              <el-skeleton-item variant="text" class="skeleton-action" />
              <el-skeleton-item variant="text" class="skeleton-action" />
            </div>
          </div>
        </template>
      </el-skeleton>
    </div>
    <el-table
      v-else-if="viewMode !== 'card'"
      :data="filteredList"
      class="cyber-table"
      row-key="id"
      stripe
    >
      <el-table-column prop="icon" label="图标" width="80" align="center">
        <template #default="{ row }">
          <div class="icon-wrapper-sm" :style="{ backgroundColor: row.backgroundColor || 'transparent' }">
             <el-icon :style="{ color: row.iconColor || 'var(--text-color)' }" size="18">
               <component :is="getIcon(row.icon)" />
             </el-icon>
          </div>
        </template>
      </el-table-column>
      
      <el-table-column prop="name" label="名称" min-width="150" sortable>
        <template #default="{ row }">
          <span class="name-text">{{ row.name }}</span>
        </template>
      </el-table-column>

      <el-table-column prop="categoryId" label="分类" width="140" sortable>
        <template #default="{ row }">
          <el-tag type="success" effect="plain" size="small">{{ store.getCategoryName(row.categoryId) }}</el-tag>
        </template>
      </el-table-column>

      <el-table-column prop="scope" label="作用域" width="120" sortable>
        <template #default="{ row }">
          <el-tag v-if="row.scope" type="info" effect="plain" size="small">{{ getScopeLabel(row.scope) }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      
      <el-table-column prop="code" label="代码" width="180" sortable font-family="monospace" />
      
      <el-table-column prop="version" label="版本" width="100" align="center">
        <template #default="{ row }">
          <el-tag type="warning" effect="dark" class="version-tag">V{{ row.version }}</el-tag>
        </template>
      </el-table-column>
      
      <el-table-column prop="status" label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-switch
            v-model="row.status"
            active-value="enabled"
            inactive-value="disabled"
            inline-prompt
            active-text="启"
            inactive-text="禁"
            @change="(val: string) => handleStatusChange(row, val)"
            :loading="loadingIds.includes(row.id)"
          />
        </template>
      </el-table-column>
      
      <el-table-column label="操作" width="200" align="right" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="$emit('edit', row)">编辑</el-button>
          <el-button link type="warning" @click="$emit('history', row)">历史</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useComponentStore } from '@/stores/component'
import { Plus, Grid, Menu } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as LucideIcons from 'lucide-vue-next'
import type { ComponentItem, VueIconComponent } from '@/types'
import { getScopeLabel } from '@/utils/componentLabels'

defineProps({})
defineEmits<{
  (e: 'create'): void
  (e: 'edit', row: ComponentItem): void
  (e: 'history', row: ComponentItem): void
}>()
const store = useComponentStore()

const searchQuery = ref('')
const statusFilter = ref('')
const viewMode = ref('card') // Default to card view
const loadingIds = ref<string[]>([])
const deletingId = ref<string | null>(null)

const lucideIconMap: Record<string, VueIconComponent> = {
  Box: LucideIcons.Box,
  Circle: LucideIcons.Circle,
  Triangle: LucideIcons.Triangle,
  Square: LucideIcons.Square,
  Hexagon: LucideIcons.Hexagon,
  Layers: LucideIcons.Layers,
  Layout: LucideIcons.Layout,
  Grid: LucideIcons.Grid,
  Image: LucideIcons.Image,
  FileText: LucideIcons.FileText,
  Folder: LucideIcons.Folder,
  Settings: LucideIcons.Settings,
  User: LucideIcons.User,
  Globe: LucideIcons.Globe,
  Server: LucideIcons.Server,
  Database: LucideIcons.Database,
  Activity: LucideIcons.Activity,
  Zap: LucideIcons.Zap,
  Cpu: LucideIcons.Cpu,
  Cloud: LucideIcons.Cloud,
  MapPin: LucideIcons.MapPin,
  Route: LucideIcons.Route,
  GitBranch: LucideIcons.GitBranch,
  RefreshCw: LucideIcons.RefreshCw,
  Trash2: LucideIcons.Trash2,
  Plane: LucideIcons.Plane
}

const getIcon = (name: string): VueIconComponent => {
  return lucideIconMap[name] || LucideIcons.Box
}

const filteredList = computed(() => {
  let list = store.filteredComponents
  
  if (statusFilter.value) {
    list = list.filter(c => c.status === statusFilter.value)
  }
  
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    list = list.filter(c => 
      c.name.toLowerCase().includes(q) || 
      c.code.toLowerCase().includes(q)
    )
  }
  
  return list
})

const handleStatusChange = async (row: ComponentItem, newVal: string) => {
  loadingIds.value.push(row.id)
  try {
    await store.toggleComponentStatus(row.id, newVal as "enabled" | "disabled")
    ElMessage.success(`组件已${newVal === 'enabled' ? '启用' : '禁用'}`)
  } catch (e) {
    row.status = newVal === 'enabled' ? 'disabled' : 'enabled' // Revert
    ElMessage.error('状态更新失败')
  } finally {
    loadingIds.value = loadingIds.value.filter(id => id !== row.id)
  }
}

const handleDelete = async (row: ComponentItem) => {
  try {
    await ElMessageBox.confirm(`确认删除组件 "${row.name}"? 此操作不可恢复。`, '危险操作', {
      type: 'warning',
      confirmButtonText: '确认删除',
      confirmButtonClass: 'el-button--danger',
      cancelButtonText: '取消',
      beforeClose: async (action, instance, done) => {
        if (action === 'confirm') {
          instance.confirmButtonLoading = true
          deletingId.value = row.id
          try {
            await store.deleteComponent(row.id)
            ElMessage.success('删除成功')
            done()
          } catch (e) {
            ElMessage.error('删除失败')
          } finally {
            instance.confirmButtonLoading = false
            deletingId.value = null
          }
        } else {
          done()
        }
      }
    })
  } catch (e) {
    // Cancelled
  }
}
</script>

<style scoped lang="scss">
.component-list {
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

    .status-filter-select {
      width: 120px;
    }
  }

  // Card View Styles
  .card-view-container {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
  }

  .component-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 20px;
  }

  // Skeleton styles for card view
  .skeleton-card {
    .card-icon-section {
      display: flex;
      justify-content: center;
      padding: 16px 0 20px;
      
      .skeleton-icon-large {
        width: 80px;
        height: 80px;
        border-radius: 16px;
      }
    }
    
    .card-info-section {
      .skeleton-title {
        width: 60%;
        height: 18px;
      }
      
      .skeleton-switch {
        width: 40px;
        height: 20px;
        border-radius: 10px;
      }
      
      .skeleton-code {
        width: 80px;
        height: 14px;
      }
      
      .skeleton-tags {
        display: flex;
        gap: 6px;
        
        .skeleton-tag {
          width: 50px;
          height: 20px;
          border-radius: 3px;
        }
      }
    }
    
    .skeleton-footer {
      display: flex;
      justify-content: flex-end;
      gap: 12px;
      
      .skeleton-btn {
        width: 32px;
        height: 14px;
      }
    }
  }

  // Skeleton styles for table view
  .table-skeleton {
    flex: 1;
    padding: 0 8px;
    
    .skeleton-table-header {
      display: flex;
      align-items: center;
      gap: 16px;
      padding: 12px 16px;
      background: var(--card-bg);
      border-radius: 4px 4px 0 0;
      border-bottom: 1px solid var(--el-border-color-lighter);
      
      .skeleton-th {
        width: 80px;
        height: 14px;
      }
      
      .skeleton-th-wide {
        width: 120px;
        height: 14px;
      }
    }
    
    .skeleton-table-row {
      display: flex;
      align-items: center;
      gap: 16px;
      padding: 14px 16px;
      border-bottom: 1px solid var(--border-color);
      
      &:nth-child(odd) {
        background: var(--el-fill-color-lighter);
      }
      
      .skeleton-cell-icon {
        width: 36px;
        height: 36px;
        border-radius: 8px;
        flex-shrink: 0;
      }
      
      .skeleton-cell-name {
        width: 120px;
        height: 16px;
      }
      
      .skeleton-cell-tag {
        width: 60px;
        height: 22px;
        border-radius: 3px;
      }
      
      .skeleton-cell-code {
        width: 100px;
        height: 14px;
      }
      
      .skeleton-cell-version {
        width: 45px;
        height: 22px;
        border-radius: 3px;
      }
      
      .skeleton-cell-switch {
        width: 50px;
        height: 22px;
        border-radius: 11px;
      }
      
      .skeleton-cell-actions {
        display: flex;
        gap: 12px;
        margin-left: auto;
        
        .skeleton-action {
          width: 32px;
          height: 14px;
        }
      }
    }
  }

  .component-card {
    background: var(--el-bg-color-overlay);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 12px;
    padding: 20px;
    transition: all 0.3s ease;
    display: flex;
    flex-direction: column;
    position: relative;
    box-shadow: 0 4px 12px var(--shadow-color);

    &:hover {
      transform: translateY(-4px);
      box-shadow: 0 8px 24px var(--shadow-color), var(--cyber-glow);
      border-color: var(--primary-color);
    }

    .card-icon-section {
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 16px 0 20px;
      
      .icon-wrapper-large {
        width: 80px;
        height: 80px;
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 16px var(--shadow-color);
        transition: all 0.3s ease;
      }
    }
    
    &:hover .icon-wrapper-large {
      transform: scale(1.05);
      box-shadow: 0 6px 20px var(--shadow-color), var(--cyber-glow);
    }

    .card-info-section {
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-bottom: 12px;
      
      .info-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
      
      .main-row {
        .comp-title {
          font-size: 16px;
          font-weight: 600;
          color: var(--text-color);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          flex: 1;
          margin-right: 12px;
        }
      }
      
      .secondary-row {
        .comp-code {
          font-size: 12px;
          color: var(--text-color-secondary);
          font-family: monospace;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        
        .comp-meta {
          display: flex;
          gap: 6px;
          align-items: center;
          flex-shrink: 0;
        }
      }
    }

    .card-footer {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      border-top: 1px solid var(--el-border-color-lighter);
      padding-top: 12px;
      margin-top: auto;
    }
  }

  .category-tag,
  .scope-tag {
    font-size: 11px;
    padding: 0 6px;
    height: 20px;
    line-height: 20px;
    border-radius: 3px;
  }

  .category-tag {
    border-color: var(--success-border);
  }

  .empty-state {
    display: flex;
    justify-content: center;
    align-items: center;
    height: 200px;
    color: var(--text-color-secondary);
  }

  // Table Styles
  .cyber-table {
    flex: 1;
    background: transparent;
    
    // Override Element Plus table variables for dark theme compatibility
    --el-table-header-bg-color: var(--card-bg);
    --el-table-tr-bg-color: transparent;
    --el-table-border-color: var(--el-border-color-lighter);
    --el-table-row-hover-bg-color: var(--hover-bg);
    
    // Header styling
    :deep(.el-table__header-wrapper) {
      th {
        background: var(--card-bg) !important;
        color: var(--text-color) !important;
        font-weight: 600;
        border-bottom: 1px solid var(--el-border-color-lighter) !important;
      }
    }
    
    // Row styling - fix zebra stripe for dark theme
    :deep(.el-table__body-wrapper) {
      .el-table__row {
        background: transparent;
        
        td {
          background: transparent !important;
          color: var(--text-color) !important;
          border-bottom: 1px solid var(--border-color);
        }
        
        // Zebra stripe - use subtle dark variation instead of white
        &.el-table__row--striped td {
          background: var(--el-fill-color-lighter) !important;
        }
        
        // Hover - use cyan glow instead of white
        &:hover td {
          background: var(--hover-bg) !important;
        }
        
        // Striped row hover
        &.el-table__row--striped:hover td {
          background: var(--active-bg) !important;
        }
      }
    }
    
    // Force text color throughout
    color: var(--text-color);
    :deep(th), :deep(td) {
      color: var(--text-color) !important;
    }
    
    .icon-wrapper-sm {
      width: 36px;
      height: 36px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin: 0 auto;
      box-shadow: 0 2px 6px var(--shadow-color);
    }
    
    .name-text {
      font-weight: 600;
      color: var(--text-color);
    }
    
    .version-tag {
      font-weight: bold;
    }
  }
}
</style>
