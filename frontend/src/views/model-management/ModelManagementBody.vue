<template>
  <div class="view-content">
    <div class="sidebar">
      <ModelCategoryTree />
    </div>
    <div class="main-area">
      <ModelList
        @upload="$emit('upload')"
        @preview="(m) => $emit('preview', m)"
        @edit="(m) => $emit('edit', m)"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import ModelCategoryTree from '@/components/model-management/ModelCategoryTree.vue'
import ModelList from '@/components/model-management/ModelList.vue'
import type { Model3DItem } from '@/types'

defineEmits<{
  (e: 'upload'): void
  (e: 'preview', model: Model3DItem): void
  (e: 'edit', model: Model3DItem): void
}>()
</script>

<style scoped lang="scss">
.view-content {
  flex: 1;
  display: flex;
  overflow: hidden;

  .sidebar {
    width: 300px;
    flex-shrink: 0;
    height: 100%;
  }

  .main-area {
    flex: 1;
    overflow: hidden;
    height: 100%;
  }
}
</style>
