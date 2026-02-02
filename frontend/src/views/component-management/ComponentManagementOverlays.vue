<template>
  <div>
    <el-drawer
      :model-value="editorVisible"
      :size="800"
      :with-header="false"
      destroy-on-close
      class="cyber-drawer"
      @update:model-value="(val: boolean) => !val && $emit('closeEditor')"
    >
      <ComponentEditor 
        v-if="editorVisible"
        :initial-data="editingComponent"
        @cancel="$emit('closeEditor')"
        @saved="$emit('saved')"
      />
    </el-drawer>

    <VersionHistory
      :model-value="historyVisible"
      :component-id="historyComponentId"
      :current-version="historyComponentVersion"
      @update:model-value="(val: boolean) => !val && $emit('closeHistory')"
      @switched="$emit('versionSwitched')"
    />
  </div>
</template>

<script setup lang="ts">
import ComponentEditor from '@/components/component-management/ComponentEditor.vue'
import VersionHistory from '@/components/component-management/VersionHistory.vue'
import type { ComponentItem } from '@/types'

defineProps<{
  editorVisible: boolean
  editingComponent: ComponentItem | null
  historyVisible: boolean
  historyComponentId: string
  historyComponentVersion: number
}>()

defineEmits<{
  (e: 'closeEditor'): void
  (e: 'saved'): void
  (e: 'closeHistory'): void
  (e: 'versionSwitched'): void
}>()
</script>

<style scoped lang="scss">
/* No specific styles needed here, reusing global or component styles */
</style>
