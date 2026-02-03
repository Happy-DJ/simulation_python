<template>
  <div class="sidebar-panel">
    <!-- Simulation List with Tabs -->
    <div class="panel-header">
      <span>仿真列表</span>
      <div class="header-controls">
        <template v-if="activeTab === 'online'">
          <el-button-group size="small" class="button-group-margin-right">
            <el-button 
              :class="{ 'is-active': viewMode === 'list' }" 
              @click="$emit('update:viewMode', 'list')" 
              icon
            >
              <el-icon><Menu /></el-icon>
            </el-button>
            <el-button 
              :class="{ 'is-active': viewMode === 'card' }" 
              @click="$emit('update:viewMode', 'card')" 
              icon
            >
              <el-icon><Grid /></el-icon>
            </el-button>
          </el-button-group>
          <el-button type="primary" size="small" @click="$emit('refresh')">刷新</el-button>
        </template>
        <template v-else>
          <el-button type="primary" size="small" :icon="Upload" @click="showUploadDialog = true">
            上传
          </el-button>
        </template>
      </div>
    </div>
    
    <div class="panel-content simulation-tabs-content">
      <el-tabs v-model="activeTab" class="simulation-tabs">
        <!-- Online Simulation Tab -->
        <el-tab-pane label="在线仿真" name="online">
          <el-input 
            :model-value="search" 
            @update:model-value="$emit('update:search', $event)" 
            placeholder="搜索仿真" 
            size="small" 
            clearable 
          />
          <el-divider />
          <el-scrollbar height="200px">
            <el-empty v-if="filteredSimulations.length === 0" :image-size="80">
              <template #image>
                <el-icon :size="48" class="empty-icon"><VideoPlay /></el-icon>
              </template>
              <template #description>
                <span class="empty-text">暂无仿真任务</span>
              </template>
              <el-button type="primary" size="small" @click="$emit('goToScenario')">
                <el-icon><Back /></el-icon>
                返回场景编辑
              </el-button>
            </el-empty>

            <el-menu
              v-if="viewMode === 'list'"
              :default-active="selectedSimulationId || ''"
              @select="(id: string) => $emit('selectSimulation', id)"
              class="cyber-list-menu"
            >
              <el-menu-item v-for="s in filteredSimulations" :key="s.id" :index="s.id">
                <div class="menu-item-content">
                  <div class="menu-title">{{ getScenarioName(s.scenarioId) }}</div>
                  <div class="menu-meta">{{ s.status }} · {{ s.progress }}%</div>
                </div>
              </el-menu-item>
            </el-menu>

            <div v-else class="view-mode-card">
              <div
                v-for="s in filteredSimulations"
                :key="s.id"
                class="list-card-item"
                :class="{ active: selectedSimulationId === s.id }"
                @click="$emit('selectSimulation', s.id)"
              >
                <div class="card-row">
                  <div class="card-title" :title="getScenarioName(s.scenarioId)">
                    {{ getScenarioName(s.scenarioId) }}
                  </div>
                </div>
                <div class="card-row card-actions">
                  <span class="card-meta">{{ s.status }} · {{ s.progress }}%</span>
                </div>
              </div>
            </div>
          </el-scrollbar>
        </el-tab-pane>

        <!-- Offline Simulation Tab -->
        <el-tab-pane label="离线仿真" name="offline">
          <OfflineSimulationList @select="handleOfflineSelect" />
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- Upload Dialog -->
    <OfflineSimulationUpload
      v-model="showUploadDialog"
      @success="handleUploadSuccess"
    />

    <!-- Entity List -->
    <div class="panel-header entity-header">
      <span>实体列表</span>
      <div class="header-controls">
        <el-button-group size="small">
          <el-button 
            :class="{ 'is-active': entityViewMode === 'list' }" 
            @click="$emit('update:entityViewMode', 'list')" 
            icon
          >
            <el-icon><Menu /></el-icon>
          </el-button>
          <el-button 
            :class="{ 'is-active': entityViewMode === 'card' }" 
            @click="$emit('update:entityViewMode', 'card')" 
            icon
          >
            <el-icon><Grid /></el-icon>
          </el-button>
        </el-button-group>
      </div>
    </div>
    
    <div class="panel-content">
      <el-input 
        :model-value="entitySearch" 
        @update:model-value="$emit('update:entitySearch', $event)"
        placeholder="搜索实体" 
        size="small" 
        clearable 
      />
      <el-divider />
      <el-scrollbar height="calc(100vh - 520px)">
        <el-empty v-if="filteredEntities.length === 0" :image-size="80">
          <template #image>
            <el-icon :size="48" class="empty-icon"><Box /></el-icon>
          </template>
          <template #description>
            <span class="empty-text">暂无实体数据</span>
            <span class="empty-hint">运行仿真后将显示实体列表</span>
          </template>
        </el-empty>

        <el-menu
          v-if="entityViewMode === 'list'"
          :default-active="selectedEntityId || ''"
          @select="(id: string) => $emit('selectEntity', id)"
          class="cyber-list-menu"
        >
          <el-menu-item v-for="e in filteredEntities" :key="e.id" :index="e.id">
            <div class="menu-item-content">
              <div class="menu-title">{{ e.id }}</div>
              <div class="menu-meta">{{ e.state }}</div>
            </div>
          </el-menu-item>
        </el-menu>

        <div v-else class="view-mode-card">
          <div
            v-for="e in filteredEntities"
            :key="e.id"
            class="list-card-item"
            :class="{ active: selectedEntityId === e.id }"
            @click="$emit('selectEntity', e.id)"
          >
            <div class="card-row">
              <div class="card-title" :title="e.id">{{ e.id }}</div>
            </div>
            <div class="card-row card-actions">
              <span class="card-meta">{{ e.state }}</span>
            </div>
          </div>
        </div>
      </el-scrollbar>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Menu, Grid, VideoPlay, Back, Box, Upload } from "@element-plus/icons-vue"
import OfflineSimulationList from './OfflineSimulationList.vue'
import OfflineSimulationUpload from './OfflineSimulationUpload.vue'
import type { SimulationItem, SimulationFrameEntity, OfflineSimulationItem } from '@/types'

defineProps<{
  filteredSimulations: SimulationItem[]
  selectedSimulationId: string | null
  viewMode: 'list' | 'card'
  search: string
  filteredEntities: SimulationFrameEntity[]
  selectedEntityId: string | null
  entityViewMode: 'list' | 'card'
  entitySearch: string
  getScenarioName: (id: string) => string
}>()

const emit = defineEmits<{
  (e: 'selectSimulation', id: string): void
  (e: 'selectEntity', id: string): void
  (e: 'selectOffline', item: OfflineSimulationItem): void
  (e: 'update:viewMode', mode: 'list' | 'card'): void
  (e: 'update:entityViewMode', mode: 'list' | 'card'): void
  (e: 'update:search', val: string): void
  (e: 'update:entitySearch', val: string): void
  (e: 'refresh'): void
  (e: 'goToScenario'): void
}>()

// Tab state
const activeTab = ref<'online' | 'offline'>('online')
const showUploadDialog = ref(false)

function handleOfflineSelect(item: OfflineSimulationItem) {
  emit('selectOffline', item)
}

function handleUploadSuccess() {
  // List will auto-refresh via store
}
</script>

<style scoped lang="scss">
.sidebar-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-header {
  padding: 12px 16px;
  background: var(--panel-header-bg);
  border-bottom: 1px solid var(--border-color);
  font-weight: 600;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-content {
  padding: 12px;
  background: var(--panel-bg);
  flex: 1;
  overflow: hidden;
}

.header-controls {
  display: flex;
  align-items: center;
}

.button-group-margin-right {
  margin-right: 8px;
}

.entity-header {
  margin-top: 8px;
}

.simulation-tabs-content {
  .simulation-tabs {
    height: 100%;
    
    :deep(.el-tabs__header) {
      margin-bottom: 12px;
    }
    
    :deep(.el-tabs__content) {
      height: calc(100% - 50px);
      overflow: hidden;
    }
    
    :deep(.el-tab-pane) {
      height: 100%;
    }
  }
}

.empty-icon {
  color: var(--primary-color);
  opacity: 0.6;
}

.empty-text {
  display: block;
  color: var(--text-color-secondary);
  font-size: 13px;
}

.empty-hint {
  display: block;
  color: var(--text-color-secondary);
  font-size: 11px;
  opacity: 0.7;
  margin-top: 4px;
}

:deep(.el-empty__description) {
  margin-top: 8px;
}

:deep(.el-empty__bottom) {
  margin-top: 12px;
}
</style>
