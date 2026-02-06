import { ref } from 'vue'
import type { Model3DItem } from '@/types'
import { useModelStore } from '@/stores/model'

export function useModelManagement() {
  const store = useModelStore()

  const uploadVisible = ref(false)
  const previewVisible = ref(false)
  const previewModel = ref<Model3DItem | null>(null)

  // Initialize data
  store.fetchCategories()
  store.fetchModels()

  function handleUpload() {
    uploadVisible.value = true
  }

  function handleUploaded() {
    uploadVisible.value = false
    store.fetchModels(store.selectedCategoryId)
    store.fetchCategories()
  }

  function handlePreview(model: Model3DItem) {
    previewModel.value = model
    previewVisible.value = true
  }

  return {
    uploadVisible,
    previewVisible,
    previewModel,
    handleUpload,
    handleUploaded,
    handlePreview,
  }
}
