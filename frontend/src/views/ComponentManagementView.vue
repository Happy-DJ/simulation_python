<template>
  <div class="component-management-view">
    <ComponentManagementHeader
      :current-tab="currentTab"
      @tab-change="handleTabChange"
    />

    <ComponentManagementBody
      :current-tab="currentTab"
      @create="handleCreate"
      @edit="handleEdit"
      @history="handleHistory"
    />

    <ComponentManagementOverlays
      :editor-visible="editorVisible"
      :editing-component="editingComponent"
      :history-visible="historyVisible"
      :history-component-id="historyComponentId"
      :history-component-version="historyComponentVersion"
      @close-editor="handleCloseEditor"
      @saved="handleSaved"
      @close-history="handleCloseHistory"
      @version-switched="handleVersionSwitched"
    />
  </div>
</template>

<script setup lang="ts">
import { useComponentManagement } from './component-management/composables/useComponentManagement'
import ComponentManagementHeader from './component-management/ComponentManagementHeader.vue'
import ComponentManagementBody from './component-management/ComponentManagementBody.vue'
import ComponentManagementOverlays from './component-management/ComponentManagementOverlays.vue'

const {
  currentTab,
  editorVisible,
  editingComponent,
  historyVisible,
  historyComponentId,
  historyComponentVersion,
  handleTabChange,
  handleCreate,
  handleEdit,
  handleSaved,
  handleHistory,
  handleVersionSwitched,
  handleCloseEditor,
  handleCloseHistory
} = useComponentManagement()
</script>

<style scoped lang="scss">
.component-management-view {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg-color);
}
</style>
