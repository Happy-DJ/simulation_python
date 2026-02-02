<template>
  <div class="view-content">
    <div class="sidebar">
      <CategoryTree />
    </div>
    <div class="main-area">
      <ComponentList 
        @create="handleCreate"
        @edit="handleEdit"
        @history="handleHistory"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import CategoryTree from '@/components/component-management/CategoryTree.vue'
import ComponentList from '@/components/component-management/ComponentList.vue'
import type { ComponentItem } from '@/types'

defineProps<{
  currentTab: string
}>()

const emit = defineEmits<{
  (e: 'create'): void
  (e: 'edit', row: ComponentItem): void
  (e: 'history', row: ComponentItem): void
}>()

const handleCreate = (): void => emit('create')
const handleEdit = (row: ComponentItem): void => emit('edit', row)
const handleHistory = (row: ComponentItem): void => emit('history', row)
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
