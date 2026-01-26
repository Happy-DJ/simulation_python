<template>
  <div class="component-management-view">
    <div class="view-header">
      <el-tabs v-model="currentTab" @tab-change="handleTabChange" class="type-tabs">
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

    <!-- Editor Drawer -->
    <el-drawer
      v-model="editorVisible"
      :size="800"
      :with-header="false"
      destroy-on-close
      class="cyber-drawer"
    >
      <ComponentEditor 
        v-if="editorVisible"
        :initial-data="editingComponent"
        @cancel="editorVisible = false"
        @saved="handleSaved"
      />
    </el-drawer>

    <!-- Version History -->
    <VersionHistory
      v-model="historyVisible"
      :component-id="historyComponentId"
      :current-version="historyComponentVersion"
      @switched="handleVersionSwitched"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useComponentStore } from '@/stores/component'
import { Picture, Connection } from '@element-plus/icons-vue'
import CategoryTree from '@/components/component-management/CategoryTree.vue'
import ComponentList from '@/components/component-management/ComponentList.vue'
import ComponentEditor from '@/components/component-management/ComponentEditor.vue'
import VersionHistory from '@/components/component-management/VersionHistory.vue'
import type { ComponentItem } from '@/types'

const store = useComponentStore()

const currentTab = ref('scenario') // default

const editorVisible = ref(false)
const editingComponent = ref<ComponentItem | null>(null)

const historyVisible = ref(false)
const historyComponentId = ref('')
const historyComponentVersion = ref(0)

onMounted(async () => {
  store.setCurrentType(currentTab.value as any)
  await Promise.all([
    store.fetchCategories(currentTab.value),
    store.fetchComponents({ type: currentTab.value })
  ])
  store.connectSSE()
})

onUnmounted(() => {
  store.disconnectSSE()
})

const handleTabChange = async (name: string | number) => {
  store.setCurrentType(name as any)
  store.loading = true
  try {
    await Promise.all([
      store.fetchCategories(name as string),
      store.fetchComponents({ type: name as string })
    ])
  } finally {
    store.loading = false
  }
}

const handleCreate = () => {
  editingComponent.value = null
  editorVisible.value = true
}

const handleEdit = (row: ComponentItem) => {
  editingComponent.value = row
  editorVisible.value = true
}

const handleSaved = () => {
  editorVisible.value = false
  store.fetchComponents({ type: currentTab.value }) // Refresh list
}

const handleHistory = (row: ComponentItem) => {
  historyComponentId.value = row.id
  historyComponentVersion.value = row.version
  historyVisible.value = true
}

const handleVersionSwitched = () => {
  // Maybe refresh component list to show updated version number
  store.fetchComponents({ type: currentTab.value })
}
</script>

<style scoped lang="scss">
.component-management-view {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg-color);
  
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
}
</style>
