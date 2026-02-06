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
        <el-upload
          ref="uploadRef"
          drag
          :auto-upload="false"
          :limit="1"
          accept=".glb,.gltf"
          :on-change="handleFileChange"
          :on-remove="handleFileRemove"
        >
          <el-icon :size="40"><Upload /></el-icon>
          <div class="el-upload__text">拖拽文件到此处，或<em>点击上传</em></div>
          <template #tip>
            <div class="el-upload__tip">支持 GLB/GLTF 格式，最大 100MB</div>
          </template>
        </el-upload>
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
          :data="store.categoryTree"
          :props="{ label: 'name', value: 'id', children: 'children' }"
          placeholder="选择分类"
          clearable
          check-strictly
        />
      </el-form-item>
      <el-form-item v-if="thumbnailUrl" label="预览图">
        <img :src="thumbnailUrl" class="thumbnail-preview" />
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
import { ref } from 'vue'
import { Upload } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'
import { useModelStore } from '@/stores/model'
import { generateThumbnail } from '@/views/model-management/composables/useModelThumbnail'

defineProps<{ visible: boolean }>()
const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'uploaded'): void
}>()

const store = useModelStore()
const uploadRef = ref()
const submitting = ref(false)
const thumbnailUrl = ref('')
const selectedFile = ref<File | null>(null)
const thumbnailBlob = ref<Blob | null>(null)

const form = ref({
  name: '',
  code: '',
  description: '',
  categoryId: null as string | null,
})

function handleFileChange(file: UploadFile) {
  if (!file.raw) return
  selectedFile.value = file.raw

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
    })
    .finally(() => URL.revokeObjectURL(url))
}

function handleFileRemove() {
  selectedFile.value = null
  thumbnailBlob.value = null
  thumbnailUrl.value = ''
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
  uploadRef.value?.clearFiles()
}
</script>

<style scoped lang="scss">
.thumbnail-preview {
  width: 200px;
  height: 150px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid var(--border-color);
}
</style>
