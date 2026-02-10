import { ref } from 'vue'
import type { Model3DItem } from '@/types'
import { useModelStore } from '@/stores/model'

export function useModelManagement() {
  const store = useModelStore()

  const uploadVisible = ref(false)
  const dialogMode = ref<'create' | 'edit'>('create')
  const editingModel = ref<Model3DItem | null>(null)
  const previewVisible = ref(false)
  const previewModel = ref<Model3DItem | null>(null)

  // Initialize data
  store.fetchCategories()
  store.fetchModels()

  function handleUpload() {
    dialogMode.value = 'create'
    editingModel.value = null
    uploadVisible.value = true
  }

  function handleEdit(model: Model3DItem) {
    dialogMode.value = 'edit'
    editingModel.value = model
    uploadVisible.value = true
  }

  function handleUploaded() {
    uploadVisible.value = false
    dialogMode.value = 'create'
    editingModel.value = null
    store.fetchModels(store.selectedCategoryId)
    store.fetchCategories()
  }

  function handlePreview(model: Model3DItem) {
    previewModel.value = model
    previewVisible.value = true
  }

  return {
    uploadVisible,
    dialogMode,
    editingModel,
    previewVisible,
    previewModel,
    handleUpload,
    handleEdit,
    handleUploaded,
    handlePreview,
  }
}
