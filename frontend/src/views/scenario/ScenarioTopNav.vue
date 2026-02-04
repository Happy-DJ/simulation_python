<template>
  <div class="top-nav-bar">
    <div class="nav-left">
      <el-button text class="back-btn" @click="$emit('goPrev')">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>

      <div class="scenario-selector">
        <el-select
          :model-value="currentScenarioId"
          filterable
          placeholder="选择场景..."
          class="scenario-dropdown"
          @change="$emit('selectScenario', $event)"
        >
          <el-option
            v-for="s in sortedScenarios"
            :key="s.id"
            :label="s.name"
            :value="s.id"
          >
            <div class="scenario-option">
              <span class="scenario-option-name">{{ s.name }}</span>
              <div class="scenario-option-actions">
                <span class="scenario-option-time">{{ formatTime(s.updatedAt) }}</span>
                <el-button
                  v-if="s.id !== currentScenarioId"
                  class="delete-btn"
                  type="danger"
                  :icon="Delete"
                  circle
                  size="small"
                  @click="handleDelete(s, $event)"
                />
              </div>
            </div>
          </el-option>
        </el-select>
        <el-button type="primary" class="add-scenario-btn" @click="$emit('openCreate')">
          <el-icon><Plus /></el-icon>
        </el-button>
      </div>
    </div>

    <div class="nav-center">
      <div class="step-progress">
        <div class="step completed">
          <div class="step-dot">
            <el-icon><Check /></el-icon>
          </div>
          <span class="step-label">图源配置</span>
        </div>
        <div class="step-line completed"></div>
        <div class="step active">
          <div class="step-dot">2</div>
          <span class="step-label">场景编辑</span>
        </div>
        <div class="step-line"></div>
        <div class="step">
          <div class="step-dot">3</div>
          <span class="step-label">推演运行</span>
        </div>
      </div>
    </div>

    <div class="nav-right">
      <el-button @click="$emit('goPrev')">
        <el-icon><ArrowLeft /></el-icon> 上一步
      </el-button>
      <el-button @click="$emit('saveScenario')">
        <el-icon><Document /></el-icon> 保存
      </el-button>
      <el-button type="primary" @click="$emit('goNext')">
        <el-icon><VideoPlay /></el-icon> 下一步
      </el-button>
      <el-divider direction="vertical" />
      <el-button text class="settings-btn" @click="$emit('openSettings')">
        <el-icon :size="18"><Setting /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ArrowLeft, Plus, Check, Document, VideoPlay, Setting, Delete } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useScenarioStore } from '@/stores/scenario'

const scenarioStore = useScenarioStore()

defineProps<{
  currentScenarioId: string
  sortedScenarios: any[]
  formatTime: (time?: string) => string
}>()

const emit = defineEmits<{
  (e: 'selectScenario', id: string): void
  (e: 'openCreate'): void
  (e: 'saveScenario'): void
  (e: 'goPrev'): void
  (e: 'goNext'): void
  (e: 'openSettings'): void
}>()

const handleDelete = async (scenario: { id: string; name: string }, event: Event) => {
  event.stopPropagation()
  
  try {
    await ElMessageBox.confirm(
      `确定删除场景 "${scenario.name}"?`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    await scenarioStore.deleteScenario(scenario.id)
    ElMessage.success('删除成功')
    
    // Auto-select next scenario or clear selection if deleted current scenario
    if (scenarioStore.scenarios.length > 0) {
      const nextScenario = scenarioStore.scenarios[0]
      emit('selectScenario', nextScenario.id)
    } else {
      emit('selectScenario', '')
    }
  } catch (error) {
    // User cancelled deletion
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}
</script>

<style scoped lang="scss">
/* Top Navigation Bar - 与图源管理保持一致 */
.top-nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.back-btn {
  font-size: 18px;
  color: var(--text-color-secondary);
}

.nav-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.scenario-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.scenario-dropdown {
  width: 280px;
}

.scenario-dropdown :deep(.el-input__wrapper) {
  background: var(--card-bg);
  border-color: var(--border-color);
}

.add-scenario-btn {
  padding: 8px;
}

.scenario-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.scenario-option-name {
  font-size: 13px;
  color: var(--text-color);
  flex: 1;
}

.scenario-option-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.scenario-option-time {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
  padding: 4px;
  margin-left: auto;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--el-color-danger) !important;
  
  &:hover {
    opacity: 1;
    background: transparent !important;
  }
}

.scenario-option:hover .delete-btn {
  opacity: 0.7;
}

.step-progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--border-color);
  color: var(--text-color-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.step.active .step-dot {
  background: var(--primary-color);
  color: #fff;
}

.step.completed .step-dot {
  background: var(--success-color, #36B35E);
  color: #fff;
}

.step-label {
  font-size: 13px;
  color: var(--text-color-secondary);
}

.step.active .step-label {
  color: var(--primary-color);
  font-weight: 500;
}

.step.completed .step-label {
  color: var(--success-color, #36B35E);
  font-weight: 500;
}

.step-line {
  width: 40px;
  height: 2px;
  background: var(--border-color);
}

.step-line.completed {
  background: var(--success-color, #36B35E);
}

.settings-btn {
  padding: 8px;
  color: var(--text-color-secondary);
  
  &:hover {
    color: var(--primary-color);
  }
}
</style>
