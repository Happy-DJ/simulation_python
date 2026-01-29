<template>
  <div class="view-header">
    <el-tabs
      :model-value="currentTab"
      @tab-change="$emit('tabChange', $event)"
      class="type-tabs"
    >
      <el-tab-pane label="图源资源组件" name="image_source">
        <template #label>
          <span class="custom-tab-label">
            <el-icon><Picture /></el-icon>
            <span>图源资源组件</span>
          </span>
        </template>
      </el-tab-pane>
      <el-tab-pane label="场景组件库" name="scenario">
        <template #label>
           <span class="custom-tab-label">
            <el-icon><Connection /></el-icon>
            <span>场景组件库</span>
          </span>
        </template>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { Picture, Connection } from '@element-plus/icons-vue'

defineProps<{
  currentTab: string
}>()

defineEmits<{
  (e: 'tabChange', name: string | number): void
}>()
</script>

<style scoped lang="scss">
.view-header {
  background: var(--header-bg);
  padding: 0 24px;
  border-bottom: 1px solid var(--border-color);
  
  .type-tabs {
    :deep(.el-tabs__header) {
      margin: 0;
    }
    :deep(.el-tabs__nav-wrap::after) {
      display: none;
    }
    :deep(.el-tabs__item) {
      height: 50px;
      font-size: 16px;
      color: var(--text-color-secondary);
      
      &.is-active {
        color: var(--primary-color);
        font-weight: bold;
      }
    }
  }
  
  .custom-tab-label {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}
</style>
