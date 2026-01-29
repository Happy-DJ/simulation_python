<template>
  <el-dialog
    v-model="visible"
    title="新建图源"
    width="420px"
    class="create-dialog"
  >
    <el-form :model="form" label-position="top">
      <el-form-item label="图源名称" required>
        <el-input v-model="form.name" placeholder="请输入图源名称" />
      </el-form-item>
      <el-form-item label="描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="可选描述信息"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" @click="emit('create-source')">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  createDialog: boolean
  form: {
    name: string
    description: string
  }
}>()

const emit = defineEmits<{
  (e: 'update:createDialog', value: boolean): void
  (e: 'create-source'): void
}>()

const visible = computed({
  get: () => props.createDialog,
  set: (val) => emit('update:createDialog', val)
})
</script>

<style scoped lang="scss">
.create-dialog :deep(.el-dialog) {
  background: var(--panel-bg-color);
}
</style>
