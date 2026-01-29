import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useImageSourceStore } from '@/stores/imageSource'
import type { ImageSourceItem, ResourceItem, PathItem } from '@/types'

export function useImageSourceData() {
  const store = useImageSourceStore()

  const currentSource = ref<ImageSourceItem | null>(null)
  const currentSourceId = ref<string>('')
  
  // Computed for sorted sources by updatedAt
  const sortedSources = computed(() => {
    return [...store.imageSources].sort((a, b) => {
      const timeA = a.updatedAt ? new Date(a.updatedAt).getTime() : 0
      const timeB = b.updatedAt ? new Date(b.updatedAt).getTime() : 0
      return timeB - timeA
    })
  })

  // Format time for display
  const formatTime = (time?: string) => {
    if (!time) return ''
    const date = new Date(time)
    return date.toLocaleDateString('zh-CN', { 
      month: 'short', 
      day: 'numeric', 
      hour: '2-digit', 
      minute: '2-digit' 
    })
  }

  const initData = async () => {
    await store.fetchImageSources()
    if (store.imageSources.length > 0 && !currentSourceId.value) {
      // If we don't have a selection, select the first one
      const firstId = sortedSources.value[0]?.id || store.imageSources[0].id
      currentSourceId.value = firstId
    }
  }

  const createSource = async (form: { name: string; description: string }) => {
    if (!form.name) {
      ElMessage.warning('请输入名称')
      return null
    }
    const res = await store.createImageSource({ 
      name: form.name, 
      description: form.description 
    })
    ElMessage.success('创建成功')
    return res
  }

  const saveSource = async (
    resources: ResourceItem[], 
    paths: PathItem[], 
    stageCfg: { scaleX: number; x: number; y: number }
  ) => {
    if (!currentSource.value) {
      ElMessage.warning('请选择图源')
      return
    }
    
    const payload = {
      name: currentSource.value.name,
      description: currentSource.value.description,
      backgroundImage: currentSource.value.backgroundImage,
      config: {
        scale: stageCfg.scaleX,
        offsetX: stageCfg.x,
        offsetY: stageCfg.y,
        resources: resources,
        paths: paths
      }
    }
    
    await store.updateImageSource(currentSource.value.id, payload)
    ElMessage.success('已保存')
    await store.fetchImageSources()
    
    // Refresh current source
    const refreshed = store.imageSources.find((i) => i.id === currentSource.value?.id)
    if (refreshed) {
      currentSource.value = JSON.parse(JSON.stringify(refreshed))
    }
  }

  const removeSource = async (id: string) => {
    await store.deleteImageSource(id)
  }

  return {
    currentSource,
    currentSourceId,
    sortedSources,
    formatTime,
    initData,
    createSource,
    saveSource,
    removeSource,
    store // expose store if needed
  }
}
