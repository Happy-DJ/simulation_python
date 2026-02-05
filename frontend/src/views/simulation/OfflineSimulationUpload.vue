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
        <el-upload
          ref="trajectoryUploadRef"
          :auto-upload="false"
          :limit="1"
          accept=".json"
          drag
          :on-change="handleTrajectoryChange"
          :on-remove="handleTrajectoryRemove"
          :file-list="trajectoryFileList"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            拖拽JSON文件到此处，或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="upload-tip">仅支持 .json 格式的轨迹数据文件</div>
          </template>
        </el-upload>
      </el-form-item>

      <el-form-item label="背景图">
        <el-upload
          ref="backgroundUploadRef"
          :auto-upload="false"
          :limit="1"
          accept="image/*"
          drag
          :on-change="handleBackgroundChange"
          :on-remove="handleBackgroundRemove"
          :file-list="backgroundFileList"
        >
          <el-icon class="el-icon--upload"><Picture /></el-icon>
          <div class="el-upload__text">
            拖拽图片到此处，或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="upload-tip">可选，支持 JPG/PNG 格式</div>
          </template>
        </el-upload>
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
import { Picture, UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile, UploadUserFile } from 'element-plus'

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
const trajectoryFileList = ref<UploadUserFile[]>([])
const backgroundFileList = ref<UploadUserFile[]>([])
const uploading = ref(false)

// Reset form when dialog opens
watch(visible, (val) => {
  if (val) {
    form.value = { name: '', description: '', canvasWidth: 1200, canvasHeight: 800 }
    trajectoryFile.value = null
    backgroundFile.value = null
    trajectoryFileList.value = []
    backgroundFileList.value = []
  }
})

function handleTrajectoryChange(file: UploadFile) {
  if (file.raw) {
    trajectoryFile.value = file.raw
    trajectoryFileList.value = [file]
  }
}

function handleTrajectoryRemove() {
  trajectoryFile.value = null
  trajectoryFileList.value = []
}

function handleBackgroundChange(file: UploadFile) {
  if (file.raw) {
    backgroundFile.value = file.raw
    backgroundFileList.value = [file]
  }
}

function handleBackgroundRemove() {
  backgroundFile.value = null
  backgroundFileList.value = []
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
  form.value = { name: '', description: '', canvasWidth: 1200, canvasHeight: 800 }
  trajectoryFile.value = null
  backgroundFile.value = null
  trajectoryFileList.value = []
  backgroundFileList.value = []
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
</style>
