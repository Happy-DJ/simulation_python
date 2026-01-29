<template>
  <div class="top-nav-bar">
    <div class="nav-left">
      <div class="nav-title">图源配置</div>
      <div class="steps">
        <div class="step-item active">1. 图源绘制</div>
        <div class="step-arrow">→</div>
        <div class="step-item" @click="$emit('go-next')">2. 场景配置</div>
      </div>
    </div>
    <div class="nav-right">
      <el-select
        :model-value="currentSourceId"
        @update:model-value="$emit('select-source', $event)"
        placeholder="选择图源"
        class="source-select"
      >
        <el-option
          v-for="item in sortedSources"
          :key="item.id"
          :label="item.name"
          :value="item.id"
        >
          <span class="option-name">{{ item.name }}</span>
          <span class="option-time">
            {{ formatTime(item.updatedAt) }}
          </span>
        </el-option>
      </el-select>
      <el-button type="primary" @click="$emit('open-create')">新建图源</el-button>
      <el-button type="success" @click="$emit('save-source')">保存配置</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ImageSourceItem } from '@/types'

defineProps<{
  currentSourceId: string
  sortedSources: ImageSourceItem[]
  formatTime: (time?: string) => string
}>()

defineEmits<{
  (e: 'select-source', id: string): void
  (e: 'open-create'): void
  (e: 'save-source'): void
  (e: 'go-next'): void
}>()
</script>

<style scoped lang="scss">
.top-nav-bar {
  height: 60px;
  background: var(--bg-color-overlay);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 32px;
}

.nav-title {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-color);
}

.steps {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
  color: var(--text-color-secondary);

  .step-item {
    padding: 6px 16px;
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.05);
    cursor: pointer;
    transition: all 0.3s;

    &.active {
      background: var(--primary-color);
      color: white;
      font-weight: 500;
    }
  }

  .step-arrow {
    color: var(--text-color-secondary);
    opacity: 0.5;
  }
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.source-select {
  width: 200px;
}

.option-name {
  float: left;
}

.option-time {
  float: right;
  color: #8492a6;
  font-size: 13px;
}
</style>
