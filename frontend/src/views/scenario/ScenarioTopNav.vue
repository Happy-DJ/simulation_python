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
              <span class="scenario-option-time">{{ formatTime(s.updatedAt) }}</span>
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
import { ArrowLeft, Plus, Check, Document, VideoPlay, Setting } from '@element-plus/icons-vue'

defineProps<{
  currentScenarioId: string
  sortedScenarios: any[]
  formatTime: (time?: string) => string
}>()

defineEmits<{
  (e: 'selectScenario', id: string): void
  (e: 'openCreate'): void
  (e: 'saveScenario'): void
  (e: 'goPrev'): void
  (e: 'goNext'): void
  (e: 'openSettings'): void
}>()
</script>

<style scoped lang="scss">
.top-nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 16px;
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
  width: 220px;
}

.add-scenario-btn {
  padding: 8px;
  height: 32px;
}

.scenario-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.scenario-option-name {
  font-weight: 500;
  color: var(--text-color);
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.scenario-option-time {
  font-size: 11px;
  color: var(--text-color-secondary);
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
  transition: all 0.3s ease;
}

.step-dot {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--border-color);
  color: var(--text-color-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  transition: all 0.3s ease;
  border: 2px solid transparent;
}

.step.active .step-dot {
  background: var(--primary-color);
  color: #fff;
  box-shadow: 0 0 12px rgba(23, 112, 229, 0.5), 0 0 24px rgba(23, 112, 229, 0.3);
  border-color: rgba(77, 163, 255, 0.5);
  animation: pulse-glow 2s ease-in-out infinite;
}

.step.completed .step-dot {
  background: var(--success-color, #36B35E);
  color: #fff;
  box-shadow: 0 0 8px rgba(54, 179, 94, 0.4);
  border-color: rgba(54, 179, 94, 0.3);
}

.step-label {
  font-size: 13px;
  color: var(--text-color-secondary);
  transition: all 0.3s ease;
}

.step.active .step-label {
  color: var(--primary-color);
  font-weight: 600;
  text-shadow: 0 0 8px rgba(23, 112, 229, 0.3);
}

.step.completed .step-label {
  color: var(--success-color, #36B35E);
  font-weight: 500;
}

.step-line {
  width: 48px;
  height: 2px;
  background: var(--border-color);
  position: relative;
  overflow: hidden;
  border-radius: 1px;
}

.step-line::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  height: 100%;
  width: 0;
  background: linear-gradient(90deg, var(--success-color, #36B35E), var(--primary-color));
  transition: width 0.5s ease;
}

.step-line.completed::after {
  width: 100%;
}

@keyframes pulse-glow {
  0%, 100% {
    box-shadow: 0 0 12px rgba(23, 112, 229, 0.5), 0 0 24px rgba(23, 112, 229, 0.3);
  }
  50% {
    box-shadow: 0 0 16px rgba(23, 112, 229, 0.7), 0 0 32px rgba(23, 112, 229, 0.4);
  }
}

.settings-btn {
  padding: 8px;
  color: var(--text-color-secondary);
  
  &:hover {
    color: var(--primary-color);
  }
}
</style>
