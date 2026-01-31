<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="画布设置"
    width="520px"
    class="settings-dialog"
    destroy-on-close
  >
    <el-form label-position="top" class="settings-form">
      <el-divider content-position="left">节点显示</el-divider>
      
      <el-form-item label="节点样式">
        <el-radio-group v-model="localSettings.nodeDisplayMode" class="mode-radio-group">
          <el-radio-button value="card">
            <div class="mode-option">
              <el-icon :size="20"><Postcard /></el-icon>
              <span>卡片模式</span>
            </div>
          </el-radio-button>
          <el-radio-button value="icon">
            <div class="mode-option">
              <el-icon :size="20"><Picture /></el-icon>
              <span>图标模式</span>
            </div>
          </el-radio-button>
        </el-radio-group>
        <div class="mode-description">
          {{ localSettings.nodeDisplayMode === 'card' ? '显示完整卡片，包含标题、类型标签和连接状态' : '紧凑图标显示，仅显示图标和名称' }}
        </div>
      </el-form-item>

      <el-divider content-position="left">网格配置</el-divider>

      <el-form-item label="显示网格">
        <el-switch v-model="localSettings.logicFlow.grid.visible" />
      </el-form-item>

      <el-form-item label="网格大小">
        <el-slider
          v-model="localSettings.logicFlow.grid.size"
          :min="10"
          :max="50"
          :step="5"
          show-stops
          :disabled="!localSettings.logicFlow.grid.visible"
        />
      </el-form-item>

      <el-form-item label="网格类型">
        <el-radio-group v-model="localSettings.logicFlow.grid.type" :disabled="!localSettings.logicFlow.grid.visible">
          <el-radio value="dot">点状</el-radio>
          <el-radio value="mesh">网格</el-radio>
        </el-radio-group>
      </el-form-item>

      <el-divider content-position="left">连线配置</el-divider>

      <el-form-item label="连线宽度">
        <el-slider
          v-model="localSettings.logicFlow.edge.strokeWidth"
          :min="1"
          :max="5"
          :step="1"
          show-stops
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleReset">恢复默认</el-button>
        <el-button @click="$emit('update:visible', false)">取消</el-button>
        <el-button type="primary" @click="handleSave">应用</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { reactive, watch } from 'vue'
import { Postcard, Picture } from '@element-plus/icons-vue'
import type { ScenarioSettings } from './composables/useScenarioSettings'

const props = defineProps<{
  visible: boolean
  settings: ScenarioSettings
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'save', settings: ScenarioSettings): void
  (e: 'reset'): void
}>()

const localSettings = reactive<ScenarioSettings>(JSON.parse(JSON.stringify(props.settings)))

watch(
  () => props.visible,
  (newVal) => {
    if (newVal) {
      Object.assign(localSettings, JSON.parse(JSON.stringify(props.settings)))
    }
  }
)

const handleSave = () => {
  emit('save', JSON.parse(JSON.stringify(localSettings)))
  emit('update:visible', false)
}

const handleReset = () => {
  emit('reset')
  emit('update:visible', false)
}
</script>

<style scoped lang="scss">
.settings-dialog :deep(.el-dialog__body) {
  padding: 16px 24px;
}

.settings-form {
  .el-divider {
    margin: 16px 0 12px;
    
    :deep(.el-divider__text) {
      font-size: 13px;
      font-weight: 600;
      color: var(--text-color-secondary);
    }
  }

  .el-form-item {
    margin-bottom: 16px;
    
    :deep(.el-form-item__label) {
      font-size: 13px;
      color: var(--text-color);
      padding-bottom: 6px;
    }
  }
}

.mode-radio-group {
  width: 100%;
  display: flex;
  
  :deep(.el-radio-button) {
    flex: 1;
    
    .el-radio-button__inner {
      width: 100%;
      padding: 12px 16px;
    }
  }
}

.mode-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  
  span {
    font-size: 13px;
  }
}

.mode-description {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-color-secondary);
  line-height: 1.5;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
