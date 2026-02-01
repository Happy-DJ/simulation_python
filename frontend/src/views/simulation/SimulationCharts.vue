<template>
  <div class="property-panel">
    <div class="panel-header">
      <span>统计与详情</span>
    </div>
    <div class="panel-content">
      <div class="stats-grid">
        <div class="stat-item">
          <div class="stat-label">进港</div>
          <div class="stat-value">{{ statistics.totalArrivals ?? 0 }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">离港</div>
          <div class="stat-value">{{ statistics.totalDepartures ?? 0 }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">平均滑行</div>
          <div class="stat-value">{{ statistics.avgTaxiTime ?? 0 }}</div>
        </div>
        <div class="stat-item">
          <div class="stat-label">峰值实体</div>
          <div class="stat-value">{{ statistics.maxEntities ?? 0 }}</div>
        </div>
      </div>

      <v-chart class="chart" :option="chartOption" autoresize />

      <el-divider />
      <div class="timeline-section">
        <div class="section-title">实体时间线</div>
        <el-empty v-if="entityTimeline.length === 0" :image-size="60">
          <template #image>
            <el-icon :size="36" class="empty-icon"><Clock /></el-icon>
          </template>
          <template #description>
            <span class="empty-text">暂无时间线</span>
            <span class="empty-hint">选择实体后显示事件记录</span>
          </template>
        </el-empty>
        <el-scrollbar v-else height="220px">
          <div v-for="(t, idx) in entityTimeline" :key="idx" class="timeline-item">
            <div class="timeline-time">{{ formatTime(t.time) }}</div>
            <div class="timeline-content">
              <div class="timeline-event">{{ t.event }}</div>
              <div class="timeline-state">{{ t.state }}</div>
            </div>
          </div>
        </el-scrollbar>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import VChart from "vue-echarts"
import { Clock } from "@element-plus/icons-vue"

defineProps<{
  statistics: any
  chartOption: any
  entityTimeline: any[]
  formatTime: (t: number) => string
}>()
</script>

<style scoped lang="scss">
.property-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-header {
  padding: 12px 16px;
  background: var(--panel-header-bg);
  border-bottom: 1px solid var(--border-color);
  font-weight: 600;
}

.panel-content {
  padding: 12px;
  background: var(--panel-bg);
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.stat-item {
  padding: 12px;
  border: 1px solid var(--border-color);
  border-left: 2px solid var(--primary-color);
  border-radius: 0;
  background: var(--card-bg);
  transition: all 0.3s;
  clip-path: polygon(0 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%);
  
  &:hover {
    box-shadow: var(--cyber-glow);
    background: var(--hover-bg);
    transform: translateY(-2px);
    border-color: var(--primary-color);
  }
}

.stat-label {
  font-size: 12px;
  color: var(--text-color-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-value {
  font-size: 20px;
  color: var(--primary-color);
  font-weight: 700;
  text-shadow: 0 0 5px rgba(0, 255, 255, 0.3);
  font-family: 'Rajdhani', sans-serif;
  margin-top: 4px;
}

.chart {
  height: 220px;
  width: 100%;
  flex-shrink: 0;
}

.timeline-section {
  margin-top: 8px;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.section-title {
  font-size: 13px;
  color: var(--primary-color);
  margin-bottom: 8px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.timeline-item {
  display: flex;
  gap: 10px;
  padding: 8px 4px;
  border-bottom: 1px solid var(--border-color);
  transition: background 0.2s;
  
  &:hover {
    background: var(--hover-bg);
  }
}

.timeline-time {
  font-size: 12px;
  color: var(--primary-color);
  min-width: 70px;
  font-family: monospace;
}

.timeline-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.timeline-event {
  font-size: 12px;
  color: var(--text-color);
}

.timeline-state {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.empty-icon {
  color: var(--primary-color);
  opacity: 0.6;
}

.empty-text {
  display: block;
  color: var(--text-color-secondary);
  font-size: 12px;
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
</style>
