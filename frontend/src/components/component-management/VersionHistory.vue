<template>
  <el-dialog
    v-model="visible"
    title="版本历史"
    width="600px"
    class="cyber-dialog"
  >
    <div class="version-list" v-loading="loading">
      <el-timeline>
        <el-timeline-item
          v-for="ver in store.versions"
          :key="ver.id"
          :timestamp="formatDate(ver.createdAt)"
          placement="top"
          :type="ver.version === currentVersion ? 'primary' : ''"
          :hollow="ver.version === currentVersion"
        >
          <el-card class="version-card" :class="{ current: ver.version === currentVersion }">
            <div class="card-header">
              <span class="ver-tag">V{{ ver.version }}</span>
              <span class="summary">{{ ver.changeSummary || '无变更描述' }}</span>
            </div>
            <div class="actions" v-if="ver.version !== currentVersion">
              <el-popconfirm
                title="确定回退到此版本？当前未保存的修改将丢失。"
                @confirm="handleSwitch(ver.version)"
              >
                <template #reference>
                  <el-button link type="primary" size="small">回退/切换至此版本</el-button>
                </template>
              </el-popconfirm>
            </div>
            <div class="current-badge" v-else>
              当前版本
            </div>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useComponentStore } from '@/stores/component'
import { ElMessage } from 'element-plus'

const props = defineProps<{
  modelValue: boolean
  componentId: string
  currentVersion: number
}>()

const emit = defineEmits(['update:modelValue', 'switched'])
const store = useComponentStore()
const loading = ref(false)

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

watch(() => props.modelValue, async (val) => {
  if (val && props.componentId) {
    loading.value = true
    try {
      await store.fetchVersions(props.componentId)
    } finally {
      loading.value = false
    }
  }
})

const formatDate = (str?: string) => {
  if (!str) return ''
  return new Date(str).toLocaleString()
}

const handleSwitch = async (version: number) => {
  try {
    await store.switchVersion(props.componentId, version, `Reverted to V${version}`)
    ElMessage.success(`已切换至版本 V${version}`)
    emit('switched')
    visible.value = false
  } catch (e) {
    ElMessage.error('切换失败')
  }
}
</script>

<style scoped lang="scss">
.version-list {
  max-height: 500px;
  overflow-y: auto;
  padding: 10px;
  
  .version-card {
    border: 1px solid var(--el-border-color-light);
    box-shadow: none;
    
    &.current {
      border-color: var(--primary-color);
      background: rgba(var(--primary-color-rgb), 0.05);
    }
    
    .card-header {
      display: flex;
      align-items: center;
      margin-bottom: 8px;
      
      .ver-tag {
        font-weight: bold;
        font-size: 16px;
        margin-right: 12px;
        color: var(--primary-color);
      }
      
      .summary {
        color: var(--text-color-regular);
      }
    }
    
    .actions {
      display: flex;
      justify-content: flex-end;
    }
    
    .current-badge {
      font-size: 12px;
      color: var(--primary-color);
      text-align: right;
    }
  }
}
</style>
