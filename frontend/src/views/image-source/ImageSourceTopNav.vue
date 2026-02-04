<template>
  <div class="top-nav-bar">
    <div class="nav-left">
      <span class="app-title">图源配置</span>
      <!-- Image Source Selector Dropdown -->
      <div class="source-selector">
        <el-select
          :model-value="currentSourceId"
          filterable
          placeholder="选择图源..."
          class="source-dropdown"
          @change="$emit('select-source', $event)"
        >
          <el-option
            v-for="source in sortedSources"
            :key="source.id"
            :label="source.name"
            :value="source.id"
          >
            <div class="source-option">
              <span class="source-option-name">{{ source.name }}</span>
              <div class="source-option-actions">
                <span class="source-option-time">{{ formatTime(source.updatedAt) }}</span>
                <el-button
                  v-if="source.id !== currentSourceId"
                  class="delete-btn"
                  type="danger"
                  :icon="Delete"
                  circle
                  size="small"
                  @click="handleDelete(source, $event)"
                />
              </div>
            </div>
          </el-option>
        </el-select>
        <el-button type="primary" class="add-source-btn" @click="$emit('open-create')">
          <el-icon><Plus /></el-icon>
        </el-button>
      </div>
    </div>
    <div class="nav-center">
      <div class="step-progress">
        <div class="step active">
          <div class="step-dot">
            <el-icon><Check /></el-icon>
          </div>
          <span class="step-label">图源配置</span>
        </div>
        <div class="step-line"></div>
        <div class="step">
          <div class="step-dot">2</div>
          <span class="step-label">场景编辑</span>
        </div>
        <div class="step-line"></div>
        <div class="step">
          <div class="step-dot">3</div>
          <span class="step-label">推演运行</span>
        </div>
      </div>
    </div>
    <div class="nav-right">
      <el-button @click="$emit('save-source')">
        <el-icon><Document /></el-icon> 保存
      </el-button>
      <el-button type="primary" @click="$emit('go-next')">
        下一步 <el-icon class="ml-1"><ArrowRight /></el-icon>
      </el-button>
      <el-divider direction="vertical" />
      <el-button text class="settings-btn" @click="$emit('open-settings')">
        <el-icon :size="18"><Setting /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Plus, Check, ArrowRight, Delete, Document, Setting } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useImageSourceStore } from '@/stores/imageSource'

defineProps<{
  currentSourceId: string
  sortedSources: Array<{ id: string; name: string; updatedAt?: string }>
  formatTime: (time?: string) => string
}>()

const emit = defineEmits<{
  'select-source': [id: string]
  'open-create': []
  'save-source': []
  'go-next': []
  'open-settings': []
}>()

const imageStore = useImageSourceStore()

const handleDelete = async (source: { id: string; name: string }, event: Event) => {
  event.stopPropagation()
  
  try {
    await ElMessageBox.confirm(
      `确定删除图源 "${source.name}"?`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    await imageStore.deleteImageSource(source.id)
    ElMessage.success('删除成功')
    
    // Auto-select next source or clear selection if deleted current source
    if (imageStore.imageSources.length > 0) {
      const nextSource = imageStore.imageSources[0]
      emit('select-source', nextSource.id)
    } else {
      emit('select-source', '')
    }
  } catch (error) {
    // User cancelled deletion
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}
</script>

<style scoped lang="scss">
/* Top Navigation Bar */
.top-nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.app-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-color);
}

/* Source Selector Dropdown */
.source-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-dropdown {
  width: 280px;
}

.source-dropdown :deep(.el-input__wrapper) {
  background: var(--card-bg);
  border-color: var(--border-color);
}

.source-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.source-option-name {
  font-size: 13px;
  color: var(--text-color);
  flex: 1;
}

.source-option-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.source-option-time {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
  padding: 4px;
  margin-left: auto;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--el-color-danger) !important;
  
  &:hover {
    opacity: 1;
    background: transparent !important;
  }
}

.source-option:hover .delete-btn {
  opacity: 0.7;
}

.add-source-btn {
  padding: 8px;
}

.nav-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.step-progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--border-color);
  color: var(--text-color-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.step.active .step-dot {
  background: var(--primary-color);
  color: #fff;
}

.step-label {
  font-size: 13px;
  color: var(--text-color-secondary);
}

.step.active .step-label {
  color: var(--primary-color);
  font-weight: 500;
}

.step-line {
  width: 40px;
  height: 2px;
  background: var(--border-color);
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.settings-btn {
  padding: 8px;
  color: var(--text-color-secondary);
  
  &:hover {
    color: var(--primary-color);
  }
}

.ml-1 {
  margin-left: 4px;
}
</style>
