<template>
  <el-dialog
    v-model="visible"
    title="上传离线仿真"
    width="600px"
    :close-on-click-modal="false"
    append-to-body
    modal
    @close="handleClose"
  >
    <el-form :model="form" label-width="100px">
      <el-form-item label="名称" prop="name">
        <el-input
          v-model="form.name"
          :placeholder="defaultName"
          clearable
        />
      </el-form-item>

      <el-form-item label="描述">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="3"
          placeholder="可选，输入仿真描述..."
        />
      </el-form-item>

      <el-form-item label="画布尺寸">
        <div class="canvas-size-inputs">
          <el-input-number
            v-model="form.canvasWidth"
            :min="100"
            :max="10000"
            :step="100"
            controls-position="right"
          />
          <span class="size-separator">×</span>
          <el-input-number
            v-model="form.canvasHeight"
            :min="100"
            :max="10000"
            :step="100"
            controls-position="right"
          />
          <span class="size-unit">像素</span>
        </div>
      </el-form-item>

      <el-form-item label="轨迹文件" prop="trajectory" required>
        <!-- 未上传：显示拖拽上传组件 -->
        <el-upload
          v-if="!trajectoryFile"
          :auto-upload="false"
          :limit="1"
          accept=".json"
          drag
          :on-change="handleTrajectoryChange"
          :show-file-list="false"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            拖拽JSON文件到此处，或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="upload-tip">仅支持 .json 格式的轨迹数据文件</div>
          </template>
        </el-upload>

        <!-- 已上传：显示轨迹文件卡片 -->
        <div v-else class="file-preview-card trajectory-card">
          <div class="trajectory-icon">
            <el-icon :size="36" color="var(--el-color-primary)"><Location /></el-icon>
          </div>
          <div class="file-info">
            <span class="file-name" :title="trajectoryFile.name">{{ trajectoryFile.name }}</span>
            <span class="file-size">{{ formatFileSize(trajectoryFile.size) }}</span>
          </div>
          <el-button
            class="remove-btn"
            type="danger"
            :icon="Delete"
            circle
            size="small"
            @click="handleTrajectoryRemove"
          />
        </div>
      </el-form-item>

      <el-form-item label="背景图">
        <!-- 未上传：显示拖拽上传组件 -->
        <el-upload
          v-if="!backgroundFile"
          :auto-upload="false"
          :limit="1"
          accept="image/*"
          drag
          :on-change="handleBackgroundChange"
          :show-file-list="false"
        >
          <el-icon class="el-icon--upload"><Picture /></el-icon>
          <div class="el-upload__text">
            拖拽图片到此处，或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="upload-tip">可选，支持 JPG/PNG 格式</div>
          </template>
        </el-upload>

        <!-- 已上传：显示图片预览 -->
        <div v-else class="file-preview-card background-card">
          <img :src="backgroundPreviewUrl" class="background-preview" />
          <div class="file-info">
            <span class="file-name" :title="backgroundFile.name">{{ backgroundFile.name }}</span>
            <span class="file-size">{{ formatFileSize(backgroundFile.size) }}</span>
          </div>
          <el-button
            class="remove-btn"
            type="danger"
            :icon="Delete"
            circle
            size="small"
            @click="handleBackgroundRemove"
          />
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="uploading" @click="handleUpload">
        上传
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useOfflineSimulationStore } from '@/stores/offlineSimulation'
import { ElMessage } from 'element-plus'
import { Picture, UploadFilled, Delete, Location } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

const props = defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  success: []
}>()

const store = useOfflineSimulationStore()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// Generate default name with timestamp format
const defaultName = computed(() => {
  const now = new Date()
  return now.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  }).replace(/\//g, '-')
})

const form = ref({
  name: '',
  description: '',
  canvasWidth: 1200,
  canvasHeight: 800
})

const trajectoryFile = ref<File | null>(null)
const backgroundFile = ref<File | null>(null)
const backgroundPreviewUrl = ref('')
const uploading = ref(false)

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// Reset form when dialog opens
watch(visible, (val) => {
  if (val) {
    resetState()
  }
})

function resetState() {
  form.value = { name: '', description: '', canvasWidth: 1200, canvasHeight: 800 }
  trajectoryFile.value = null
  backgroundFile.value = null
  revokeBackgroundUrl()
}

function revokeBackgroundUrl() {
  if (backgroundPreviewUrl.value) {
    URL.revokeObjectURL(backgroundPreviewUrl.value)
    backgroundPreviewUrl.value = ''
  }
}

function handleTrajectoryChange(file: UploadFile) {
  if (file.raw) {
    trajectoryFile.value = file.raw
  }
}

function handleTrajectoryRemove() {
  trajectoryFile.value = null
}

function handleBackgroundChange(file: UploadFile) {
  if (file.raw) {
    backgroundFile.value = file.raw
    revokeBackgroundUrl()
    const url = URL.createObjectURL(file.raw)
    backgroundPreviewUrl.value = url
    // 读取图片尺寸自动填充画布大小
    const img = new Image()
    img.onload = () => {
      form.value.canvasWidth = img.naturalWidth
      form.value.canvasHeight = img.naturalHeight
    }
    img.src = url
  }
}

function handleBackgroundRemove() {
  backgroundFile.value = null
  revokeBackgroundUrl()
}

async function handleUpload() {
  if (!trajectoryFile.value) {
    ElMessage.warning('请选择轨迹文件')
    return
  }

  const formData = new FormData()
  // Use input name or default timestamp name
  formData.append('name', form.value.name || defaultName.value)
  if (form.value.description) {
    formData.append('description', form.value.description)
  }
  formData.append('canvas_width', String(form.value.canvasWidth))
  formData.append('canvas_height', String(form.value.canvasHeight))
  formData.append('trajectory', trajectoryFile.value)
  if (backgroundFile.value) {
    formData.append('background', backgroundFile.value)
  }

  uploading.value = true
  try {
    await store.create(formData)
    emit('success')
    visible.value = false
  } catch {
    // Error already handled in store
  } finally {
    uploading.value = false
  }
}

function handleClose() {
  resetState()
}
</script>

<style scoped lang="scss">
:deep(.el-upload) {
  width: 100%;
}

:deep(.el-upload-dragger) {
  width: 100%;
  min-width: 460px;
}

.upload-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

.canvas-size-inputs {
  display: flex;
  align-items: center;
  gap: 8px;
}

.size-separator {
  color: var(--el-text-color-secondary);
  font-weight: 500;
}

.size-unit {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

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

.trajectory-icon {
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: var(--el-color-primary-light-9);
  flex-shrink: 0;
}

.background-preview {
  width: 120px;
  height: 80px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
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
