<template>
  <el-dialog 
    :model-value="scenarioManagerVisible"
    @update:model-value="$emit('update:scenarioManagerVisible', $event)"
    title="场景管理" 
    width="800px" 
    class="scenario-dialog"
  >
    <div class="scenario-mgr-layout">
      <div class="mgr-sidebar">
        <el-input 
          :model-value="scenarioSearch"
          @update:model-value="$emit('update:scenarioSearch', $event)"
          placeholder="搜索场景..." 
          size="small" 
          clearable
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-scrollbar class="mgr-list">
          <div 
            v-for="s in filteredScenarios" 
            :key="s.id" 
            class="mgr-item" 
            :class="{ active: currentScenario?.id === s.id }" 
            @click="$emit('selectScenario', s.id)"
          >
            <div class="mgr-name">{{ s.name }}</div>
            <el-button type="danger" text size="small" @click.stop="$emit('removeScenario', s.id)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </el-scrollbar>
        <el-button type="primary" class="new-scenario-btn" @click="$emit('openCreate')">
          <el-icon><Plus /></el-icon> 新建场景
        </el-button>
      </div>
      <div class="mgr-detail" v-if="currentScenario">
        <h3>{{ currentScenario.name }}</h3>
        <p class="mgr-desc">{{ currentScenario.description || '无描述' }}</p>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="场景 ID">{{ currentScenario.id }}</el-descriptions-item>
          <el-descriptions-item label="初始化组件">{{ currentScenario.config?.initFlow?.length || 0 }}</el-descriptions-item>
          <el-descriptions-item label="仿真组件">{{ currentScenario.config?.simFlow?.length || currentScenario.config?.components?.length || 0 }}</el-descriptions-item>
          <el-descriptions-item label="关联图源">{{ currentScenarioImageSource || '未关联' }}</el-descriptions-item>
        </el-descriptions>
        <div class="mgr-actions">
          <el-select 
            :model-value="currentScenarioImageSource"
            @update:model-value="$emit('update:currentScenarioImageSource', $event)"
            placeholder="选择图源" 
            @change="$emit('changeImageSource')"
          >
            <el-option v-for="img in imageSources" :key="img.id" :label="img.name" :value="img.id" />
          </el-select>
        </div>
      </div>
      <div class="mgr-detail empty" v-else>
        <el-empty description="选择一个场景查看详情" />
      </div>
    </div>
  </el-dialog>

  <el-dialog 
    :model-value="createDialog"
    @update:model-value="$emit('update:createDialog', $event)"
    title="新建场景" 
    width="420px"
  >
    <el-form :model="form" label-position="top">
      <el-form-item label="场景名称" required>
        <el-input v-model="form.name" placeholder="请输入场景名称" />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选描述信息" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="$emit('update:createDialog', false)">取消</el-button>
      <el-button type="primary" @click="$emit('createScenario')">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { Search, Delete, Plus } from '@element-plus/icons-vue'

defineProps<{
  scenarioManagerVisible: boolean
  createDialog: boolean
  scenarioSearch: string
  filteredScenarios: any[]
  currentScenario: any
  currentScenarioImageSource?: string
  imageSources: any[]
  form: { name: string; description: string }
}>()

defineEmits<{
  (e: 'update:scenarioManagerVisible', val: boolean): void
  (e: 'update:createDialog', val: boolean): void
  (e: 'update:scenarioSearch', val: string): void
  (e: 'update:currentScenarioImageSource', val: string): void
  (e: 'selectScenario', id: string): void
  (e: 'removeScenario', id: string): void
  (e: 'createScenario'): void
  (e: 'openCreate'): void
  (e: 'changeImageSource'): void
}>()
</script>

<style scoped lang="scss">
.scenario-dialog :deep(.el-dialog__body) {
  padding: 0;
}

.scenario-mgr-layout {
  display: flex;
  height: 400px;
  gap: 20px;
  padding: 16px;
}

:global(.scenario-dialog .el-descriptions) {
  --el-descriptions-item-bordered-label-background: var(--card-bg, rgba(30, 41, 59, 0.6));
}

:global(.scenario-dialog .el-descriptions__label) {
  background-color: var(--card-bg, rgba(30, 41, 59, 0.6));
  color: var(--text-color-secondary, #94a3b8);
  border-color: var(--border-color, #334155);
}

:global(.scenario-dialog .el-descriptions__content) {
  background-color: transparent;
  color: var(--text-color, #f1f5f9);
  border-color: var(--border-color, #334155);
}

:global(.scenario-dialog .el-descriptions__body) {
  background-color: transparent;
}

:global(.scenario-dialog .el-descriptions .el-descriptions__cell) {
  border-color: var(--border-color, #334155) !important;
}

.mgr-sidebar {
  width: 240px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-color);
  padding-right: 20px;
}

.mgr-list {
  flex: 1;
  margin-top: 12px;
}

.mgr-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: all 0.2s;
}

.mgr-item:hover {
  background: var(--hover-bg);
}

.mgr-item.active {
  background: var(--active-bg);
  color: var(--primary-color);
}

.mgr-name {
  font-size: 13px;
  font-weight: 500;
}

.mgr-detail {
  flex: 1;
  padding: 10px;
}

.mgr-detail.empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.mgr-desc {
  color: var(--text-color-secondary);
  font-size: 13px;
  margin-bottom: 16px;
}

.mgr-actions {
  margin-top: 16px;
}

.new-scenario-btn {
  width: 100%;
  margin-top: 12px;
}
</style>
