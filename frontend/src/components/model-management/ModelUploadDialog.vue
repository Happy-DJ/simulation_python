<template>
  <el-dialog
    :model-value="visible"
    title="上传三维模型"
    width="520px"
    @update:model-value="$emit('update:visible', $event)"
    @closed="resetForm"
    append-to-body
  >
    <el-form :model="form" label-width="80px">
      <el-form-item label="模型文件" required>
        <!-- 未上传：显示拖拽上传组件 -->
        <el-upload
          v-if="!selectedFile"
          ref="uploadRef"
          drag
          :auto-upload="false"
          :limit="1"
          accept=".glb,.gltf"
          :on-change="handleFileChange"
          :show-file-list="false"
        >
          <el-icon :size="40"><Upload /></el-icon>
          <div class="el-upload__text">拖拽文件到此处，或<em>点击上传</em></div>
          <template #tip>
            <div class="el-upload__tip">支持 GLB/GLTF 格式，最大 100MB</div>
          </template>
        </el-upload>

        <!-- 已上传：显示预览图或失败提示 -->
        <div v-else class="file-preview-card">
          <div v-if="thumbnailUrl" class="preview-image-wrapper">
            <img :src="thumbnailUrl" class="thumbnail-preview" />
          </div>
          <div v-else-if="thumbnailFailed" class="preview-failed">
            <el-icon :size="32" color="var(--el-color-warning)"><WarningFilled /></el-icon>
            <span class="preview-failed-text">预览图生成失败</span>
          </div>
          <div v-else class="preview-loading">
            <el-icon :size="24" class="is-loading"><Loading /></el-icon>
            <span>生成预览中...</span>
          </div>
          <div class="file-info">
            <span class="file-name" :title="selectedFile.name">{{ selectedFile.name }}</span>
            <span class="file-size">{{ formatFileSize(selectedFile.size) }}</span>
          </div>
          <el-button
            class="remove-btn"
            type="danger"
            :icon="Delete"
            circle
            size="small"
            @click="handleFileRemove"
          />
        </div>
      </el-form-item>
      <el-form-item label="名称" required>
        <el-input v-model="form.name" placeholder="请输入模型名称" />
      </el-form-item>
      <el-form-item label="编码" required>
        <el-input v-model="form.code" placeholder="请输入唯一编码" />
      </el-form-item>
      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="模型描述" />
      </el-form-item>
      <el-form-item label="分类">
        <el-tree-select
          v-model="form.categoryId"
          :data="selectableCategories"
          :props="{ label: 'name', value: 'id', children: 'children', disabled: 'disabled' }"
          placeholder="选择分类"
          clearable
          check-strictly
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="$emit('update:visible', false)">取消</el-button>
      <el-button type="primary" @click="handleSubmit" :loading="submitting">
        {{ submitting ? '上传中...' : '确认上传' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Upload, Delete, WarningFilled, Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'
import { useModelStore } from '@/stores/model'
import { generateThumbnail } from '@/views/model-management/composables/useModelThumbnail'
import type { ModelCategory } from '@/types'

defineProps<{ visible: boolean }>()
const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'uploaded'): void
}>()

const store = useModelStore()
const uploadRef = ref()
const submitting = ref(false)
const thumbnailUrl = ref('')
const thumbnailFailed = ref(false)
const selectedFile = ref<File | null>(null)
const thumbnailBlob = ref<Blob | null>(null)

const form = ref({
  name: '',
  code: '',
  description: '',
  categoryId: null as string | null,
})

// 有子分类的节点禁止选中，只允许选择叶子分类
const selectableCategories = computed(() => {
  const markDisabled = (nodes: ModelCategory[]): ModelCategory[] => {
    return nodes.map(node => ({
      ...node,
      disabled: !!(node.children && node.children.length > 0),
      children: node.children ? markDisabled(node.children) : [],
    }))
  }
  return markDisabled(store.categoryTree)
})

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function handleFileChange(file: UploadFile) {
  if (!file.raw) return
  selectedFile.value = file.raw
  thumbnailFailed.value = false
  thumbnailUrl.value = ''

  // Auto-fill name from filename
  if (!form.value.name) {
    form.value.name = file.name.replace(/\.(glb|gltf)$/i, '')
  }
  if (!form.value.code) {
    form.value.code = file.name.replace(/\.(glb|gltf)$/i, '').replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase()
  }

  // Generate thumbnail
  const url = URL.createObjectURL(file.raw)
  generateThumbnail(url)
    .then((blob) => {
      thumbnailBlob.value = blob
      thumbnailUrl.value = URL.createObjectURL(blob)
    })
    .catch(() => {
      thumbnailBlob.value = null
      thumbnailUrl.value = ''
      thumbnailFailed.value = true
    })
    .finally(() => URL.revokeObjectURL(url))
}

function handleFileRemove() {
  selectedFile.value = null
  thumbnailBlob.value = null
  thumbnailUrl.value = ''
  thumbnailFailed.value = false
}

async function handleSubmit() {
  if (!selectedFile.value) {
    ElMessage.warning('请选择模型文件')
    return
  }
  if (!form.value.name || !form.value.code) {
    ElMessage.warning('请填写名称和编码')
    return
  }

  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('file', selectedFile.value)
    fd.append('name', form.value.name)
    fd.append('code', form.value.code)
    if (form.value.description) fd.append('description', form.value.description)
    if (form.value.categoryId) fd.append('categoryId', form.value.categoryId)

    const model = await store.uploadModel(fd)

    // Upload thumbnail
    if (thumbnailBlob.value) {
      const thumbFile = new File([thumbnailBlob.value], `${model.id}.png`, { type: 'image/png' })
      await store.uploadThumbnail(model.id, thumbFile)
    }

    ElMessage.success('上传成功')
    emit('uploaded')
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '上传失败'
    ElMessage.error(msg)
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  form.value = { name: '', code: '', description: '', categoryId: null }
  selectedFile.value = null
  thumbnailBlob.value = null
  thumbnailUrl.value = ''
  thumbnailFailed.value = false
  uploadRef.value?.clearFiles()
}
</script>

<style scoped lang="scss">
.file-preview-card {
  width: 100%;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  padding: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  position: relative;
  background: var(--el-fill-color-lighter);
}

.preview-image-wrapper {
  flex-shrink: 0;
}

.thumbnail-preview {
  width: 120px;
  height: 90px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
}

.preview-failed {
  width: 120px;
  height: 90px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  border-radius: 6px;
  border: 1px dashed var(--el-color-warning);
  background: var(--el-color-warning-light-9);
  flex-shrink: 0;
}

.preview-failed-text {
  font-size: 11px;
  color: var(--el-color-warning);
}

.preview-loading {
  width: 120px;
  height: 90px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.file-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.file-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.remove-btn {
  position: absolute;
  top: -8px;
  right: -8px;
}
</style>
