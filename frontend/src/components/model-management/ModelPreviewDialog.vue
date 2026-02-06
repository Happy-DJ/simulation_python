<template>
  <el-dialog
    :model-value="visible"
    :title="model.name"
    width="80%"
    fullscreen
    @update:model-value="$emit('update:visible', $event)"
    @opened="handleOpened"
    @closed="handleClosed"
    append-to-body
    class="model-preview-dialog"
  >
    <div class="preview-layout">
      <div class="preview-sidebar">
        <h3>模型信息</h3>
        <div class="info-item">
          <span class="label">名称</span>
          <span class="value">{{ model.name }}</span>
        </div>
        <div class="info-item">
          <span class="label">编码</span>
          <span class="value">{{ model.code }}</span>
        </div>
        <div class="info-item">
          <span class="label">格式</span>
          <el-tag size="small" type="info">{{ model.fileFormat.toUpperCase() }}</el-tag>
        </div>
        <div class="info-item">
          <span class="label">大小</span>
          <span class="value">{{ formatFileSize(model.fileSize) }}</span>
        </div>
        <div v-if="model.description" class="info-item">
          <span class="label">描述</span>
          <span class="value">{{ model.description }}</span>
        </div>
      </div>
      <div class="preview-main">
        <div ref="containerRef" class="canvas-container">
          <div v-if="preview.loading.value" class="loading-overlay">
            <el-icon class="is-loading" :size="32"><Loading /></el-icon>
            <span>加载模型中...</span>
          </div>
          <div v-if="preview.error.value" class="error-overlay">
            <el-icon :size="32"><WarningFilled /></el-icon>
            <span>{{ preview.error.value }}</span>
          </div>
        </div>
        <div class="toolbar">
          <el-button-group>
            <el-button @click="preview.resetView()">
              <el-icon><Aim /></el-icon>
              重置视角
            </el-button>
          </el-button-group>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { Loading, WarningFilled, Aim } from '@element-plus/icons-vue'
import { useModelPreview } from '@/views/model-management/composables/useModelPreview'
import type { Model3DItem } from '@/types'

const props = defineProps<{
  visible: boolean
  model: Model3DItem
}>()

defineEmits<{
  (e: 'update:visible', val: boolean): void
}>()

const containerRef = ref<HTMLElement>()
const preview = useModelPreview()

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function handleOpened() {
  await nextTick()
  if (containerRef.value) {
    preview.init(containerRef.value)
    preview.loadModel(props.model.filePath)
  }
}

function handleClosed() {
  preview.dispose()
}
</script>

<style scoped lang="scss">
.preview-layout {
  display: flex;
  height: calc(100vh - 110px);
}

.preview-sidebar {
  width: 260px;
  flex-shrink: 0;
  padding: 20px;
  border-right: 1px solid var(--border-color);
  overflow-y: auto;

  h3 {
    font-size: 16px;
    font-weight: 600;
    margin-bottom: 16px;
    color: var(--text-color);
  }

  .info-item {
    margin-bottom: 12px;

    .label {
      display: block;
      font-size: 12px;
      color: var(--text-color-secondary);
      margin-bottom: 4px;
    }

    .value {
      font-size: 14px;
      color: var(--text-color);
      word-break: break-all;
    }
  }
}

.preview-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
}

.canvas-container {
  flex: 1;
  position: relative;
  background: #1a1a2e;

  .loading-overlay,
  .error-overlay {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    color: rgba(255, 255, 255, 0.7);
    z-index: 10;
    background: rgba(26, 26, 46, 0.8);
  }
}

.toolbar {
  padding: 8px 16px;
  border-top: 1px solid var(--border-color);
  background: var(--bg-color);
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>

<style lang="scss">
.model-preview-dialog {
  .el-dialog__body {
    padding: 0;
  }
}
</style>
