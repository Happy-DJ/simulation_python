<template>
  <el-dialog
    v-model="visible"
    title="新建图源"
    width="420px"
    class="create-dialog"
  >
    <el-form :model="localForm" label-position="top">
      <el-form-item label="图源名称" required>
        <el-input v-model="localForm.name" placeholder="请输入图源名称" />
      </el-form-item>
      <el-form-item label="描述">
        <el-input
          v-model="localForm.description"
          type="textarea"
          :rows="3"
          placeholder="可选描述信息"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" @click="handleCreate">创建</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, reactive, watch } from 'vue'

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

const localForm = reactive({
  name: '',
  description: ''
})

const visible = computed({
  get: () => props.createDialog,
  set: (val) => emit('update:createDialog', val)
})

watch(() => props.form, (form) => {
  localForm.name = form.name
  localForm.description = form.description
}, { immediate: true })

const handleCreate = () => {
  emit('create-source')
}
</script>

<style scoped lang="scss">
.create-dialog :deep(.el-dialog) {
  background: var(--panel-bg-color);
}
</style>
