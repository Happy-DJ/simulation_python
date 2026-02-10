<template>
  <div class="model-management-view">
    <div class="view-header">
      <div class="header-title">
        <el-icon :size="20"><Box /></el-icon>
        <span>模型管理</span>
      </div>
    </div>
    <ModelManagementBody
      @upload="handleUpload"
      @preview="handlePreview"
      @edit="handleEdit"
    />
    <ModelUploadDialog
      v-model:visible="uploadVisible"
      :mode="dialogMode"
      :model="editingModel"
      @uploaded="handleUploaded"
    />
    <ModelPreviewDialog
      v-if="previewModel"
      v-model:visible="previewVisible"
      :model="previewModel"
    />
  </div>
</template>

<script setup lang="ts">
import { Box } from '@element-plus/icons-vue'
import { useModelManagement } from './model-management/composables/useModelManagement'
import ModelManagementBody from './model-management/ModelManagementBody.vue'
import ModelUploadDialog from '@/components/model-management/ModelUploadDialog.vue'
import ModelPreviewDialog from '@/components/model-management/ModelPreviewDialog.vue'

const {
  uploadVisible,
  dialogMode,
  editingModel,
  previewVisible,
  previewModel,
  handleUpload,
  handleEdit,
  handleUploaded,
  handlePreview,
} = useModelManagement()
</script>

<style scoped lang="scss">
.model-management-view {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--app-bg-color, transparent);
}

.view-header {
  background: var(--header-bg);
  padding: 0 24px;
  border-bottom: 1px solid var(--border-color);
  height: 50px;
  display: flex;
  align-items: center;

  .header-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 16px;
    font-weight: 600;
    color: var(--text-color);
  }
}
</style>
