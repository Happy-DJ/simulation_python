import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useImageSourceStore } from '@/stores/imageSource'
import type { ImageSourceItem, ResourceItem, PathItem } from '@/types'

interface ExtendedConfig {
  width?: number
  height?: number
  scale?: number
  offsetX?: number
  offsetY?: number
  resources?: ResourceItem[]
  paths?: PathItem[]
}

export function useImageSourceData() {
  const store = useImageSourceStore()

  const currentSource = ref<ImageSourceItem | null>(null)
  const currentSourceId = ref<string>('')
  const resources = ref<ResourceItem[]>([])
  const paths = ref<PathItem[]>([])

  const sortedSources = computed(() => {
    return [...store.imageSources].sort((a, b) => {
      const timeA = a.updatedAt ? new Date(a.updatedAt).getTime() : 0
      const timeB = b.updatedAt ? new Date(b.updatedAt).getTime() : 0
      return timeB - timeA
    })
  })

  const formatTime = (time?: string): string => {
    if (!time) return ''
    const date = new Date(time)
    return date.toLocaleDateString('zh-CN', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  const initData = async (): Promise<void> => {
    await store.fetchImageSources()
    if (store.imageSources.length > 0) {
      const firstId = sortedSources.value[0]?.id || store.imageSources[0].id
      currentSourceId.value = firstId
      await selectSource(firstId)
    }
  }

  const createSource = async (name: string, description?: string): Promise<ImageSourceItem | null> => {
    if (!name) {
      ElMessage.warning('请输入名称')
      return null
    }
    const res = await store.createImageSource({ name, description })
    currentSource.value = res
    resources.value = res.config?.resources || []
    paths.value = res.config?.paths || []
    ElMessage.success('创建成功')
    return res
  }

  const selectSource = async (id: string): Promise<{
    scale: number
    offsetX: number
    offsetY: number
    backgroundImage?: string
  } | null> => {
    const s = store.imageSources.find((i) => i.id === id)
    if (!s) return null

    currentSource.value = JSON.parse(JSON.stringify(s))
    currentSourceId.value = id
    resources.value = currentSource.value?.config?.resources || []
    paths.value = currentSource.value?.config?.paths || []

    const config = currentSource.value?.config as ExtendedConfig | undefined

    return {
      scale: config?.scale || 1,
      offsetX: config?.offsetX ?? 0,
      offsetY: config?.offsetY ?? 0,
      backgroundImage: currentSource.value?.backgroundImage
    }
  }

  const removeSource = async (id: string): Promise<void> => {
    await store.deleteImageSource(id)
    if (currentSource.value?.id === id) {
      currentSource.value = null
      currentSourceId.value = ''
      resources.value = []
      paths.value = []
    }
  }

  const saveSource = async (canvasState: {
    scaleX: number
    x: number
    y: number
  }): Promise<void> => {
    if (!currentSource.value) {
      ElMessage.warning('请选择图源')
      return
    }

    const payload: Partial<ImageSourceItem> = {
      name: currentSource.value.name,
      description: currentSource.value.description,
      backgroundImage: currentSource.value.backgroundImage,
      config: {
        width: currentSource.value.config?.width || 0,
        height: currentSource.value.config?.height || 0,
        scale: canvasState.scaleX,
        resources: resources.value,
        paths: paths.value
      }
    }

    const extendedConfig = payload.config as ExtendedConfig
    extendedConfig.offsetX = canvasState.x
    extendedConfig.offsetY = canvasState.y

    await store.updateImageSource(currentSource.value.id, payload)
    ElMessage.success('已保存')

    await store.fetchImageSources()
    const refreshed = store.imageSources.find((i) => i.id === currentSource.value?.id)
    if (refreshed) {
      currentSource.value = JSON.parse(JSON.stringify(refreshed))
    }
  }

  return {
    currentSource,
    currentSourceId,
    resources,
    paths,
    sortedSources,
    formatTime,
    initData,
    createSource,
    selectSource,
    removeSource,
    saveSource
  }
}
