import type { Ref } from 'vue'
import type { ResourceItem, ImageSourceItem } from '@/types'
import { useImageSourceStore } from '@/stores/imageSource'

interface UseImageSourceInputsParams {
  fileInput: Ref<HTMLInputElement | null>
  runwayBgInput: Ref<HTMLInputElement | null>
  bgImage: Ref<HTMLImageElement | null>
  selectedRes: Ref<ResourceItem | null>
  currentSource: Ref<ImageSourceItem | null>
  loadRunwayBgImage: (url: string) => HTMLImageElement | null
}

export function useImageSourceInputs(params: UseImageSourceInputsParams) {
  const { fileInput, runwayBgInput, bgImage, selectedRes, currentSource, loadRunwayBgImage } = params
  const store = useImageSourceStore()

  const loadBg = async (url: string): Promise<void> => {
    if (!url) {
      bgImage.value = null
      return
    }
    return new Promise<void>((resolve, reject) => {
      const img = new Image()
      img.crossOrigin = 'anonymous'
      img.onload = () => {
        bgImage.value = img
        resolve()
      }
      img.onerror = (err) => {
        console.error('Failed to load background image:', url, err)
        bgImage.value = null
        reject(err)
      }
      img.src = url
    })
  }

  const triggerUpload = () => {
    fileInput.value?.click()
  }

  const onFile = async (e: Event) => {
    const target = e.target as HTMLInputElement
    const file = target.files?.[0]
    if (!file) return
    const formData = new FormData()
    formData.append('file', file)
    const res = await store.uploadImage(formData) as { path?: string; url?: string }
    // Backend returns { path: "/uploads/images/..." }, use path field
    const imagePath = res.path || res.url || ''
    if (currentSource.value && imagePath) {
      currentSource.value.backgroundImage = imagePath
    }
    if (imagePath) {
      try {
        await loadBg(imagePath)
      } catch (err) {
        console.error('Failed to load background image:', err)
      }
    }
    target.value = ''
  }

  const triggerRunwayBgUpload = () => {
    runwayBgInput.value?.click()
  }

  const onRunwayBgFile = async (e: Event) => {
    const target = e.target as HTMLInputElement
    const file = target.files?.[0]
    if (!file || !selectedRes.value) return
    const formData = new FormData()
    formData.append('file', file)
    const res = await store.uploadImage(formData) as { path?: string; url?: string }
    const imagePath = res.path || res.url || ''
    if (!imagePath) return
    selectedRes.value.properties.backgroundImage = imagePath
    if (!selectedRes.value.properties.fillMode) {
      selectedRes.value.properties.fillMode = 'stretch'
    }
    loadRunwayBgImage(imagePath)
    target.value = ''
  }

  const clearRunwayBgImage = () => {
    if (selectedRes.value) {
      selectedRes.value.properties.backgroundImage = undefined
      selectedRes.value.properties.fillMode = undefined
    }
  }

  return {
    loadBg,
    triggerUpload,
    onFile,
    triggerRunwayBgUpload,
    onRunwayBgFile,
    clearRunwayBgImage
  }
}
