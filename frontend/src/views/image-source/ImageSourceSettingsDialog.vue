<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="画布设置"
    width="420px"
    class="settings-dialog"
    destroy-on-close
  >
    <el-form label-position="top" class="settings-form">
      <el-divider content-position="left">画布尺寸</el-divider>
      
      <el-form-item label="画布宽度">
        <el-input-number
          v-model="localSettings.width"
          :min="800"
          :max="4000"
          :step="100"
          style="width: 100%"
        />
      </el-form-item>
      
      <el-form-item label="画布高度">
        <el-input-number
          v-model="localSettings.height"
          :min="600"
          :max="3000"
          :step="100"
          style="width: 100%"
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

export interface CanvasSettings {
  width: number
  height: number
}

const props = defineProps<{
  visible: boolean
  settings: CanvasSettings
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'save', settings: CanvasSettings): void
  (e: 'reset'): void
}>()

const localSettings = reactive<CanvasSettings>({
  width: props.settings.width,
  height: props.settings.height
})

watch(
  () => props.visible,
  (newVal) => {
    if (newVal) {
      localSettings.width = props.settings.width
      localSettings.height = props.settings.height
    }
  }
)

const handleSave = () => {
  emit('save', { ...localSettings })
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

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
