import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { modelCategoryApi, modelApi } from '@/api/model'
import type { ModelCategory, Model3DItem } from '@/types'

export const useModelStore = defineStore('model', () => {
  // State
  const categories = ref<ModelCategory[]>([])
  const models = ref<Model3DItem[]>([])
  const selectedCategoryId = ref<string | null>(null)
  const loading = ref(false)
  const categoryLoading = ref(false)

  // Getters
  const categoryTree = computed(() => buildTree(categories.value))

  const filteredModels = computed(() => {
    if (!selectedCategoryId.value) return models.value
    return models.value.filter(m => m.categoryId === selectedCategoryId.value)
  })

  // Actions
  async function fetchCategories() {
    categoryLoading.value = true
    try {
      categories.value = await modelCategoryApi.list()
    } finally {
      categoryLoading.value = false
    }
  }

  async function fetchModels(categoryId?: string | null) {
    loading.value = true
    try {
      const params = categoryId ? { category_id: categoryId } : undefined
      models.value = await modelApi.list(params)
    } finally {
      loading.value = false
    }
  }

  async function createCategory(data: Parameters<typeof modelCategoryApi.create>[0]) {
    const category = await modelCategoryApi.create(data)
    categories.value.push(category)
    return category
  }

  async function updateCategory(id: string, data: Parameters<typeof modelCategoryApi.update>[1]) {
    const updated = await modelCategoryApi.update(id, data)
    const idx = categories.value.findIndex(c => c.id === id)
    if (idx !== -1) categories.value[idx] = updated
    return updated
  }

  async function deleteCategory(id: string) {
    await modelCategoryApi.delete(id)
    categories.value = categories.value.filter(c => c.id !== id)
  }

  async function reorderCategories(items: Parameters<typeof modelCategoryApi.reorder>[0]) {
    await modelCategoryApi.reorder(items)
    await fetchCategories()
  }

  async function uploadModel(formData: FormData) {
    const model = await modelApi.upload(formData)
    models.value.unshift(model)
    return model
  }

  async function uploadThumbnail(modelId: string, file: File) {
    const updated = await modelApi.uploadThumbnail(modelId, file)
    const idx = models.value.findIndex(m => m.id === modelId)
    if (idx !== -1) models.value[idx] = updated
    return updated
  }

  async function replaceModelFile(modelId: string, formData: FormData) {
    const updated = await modelApi.replaceFile(modelId, formData)
    const idx = models.value.findIndex(m => m.id === modelId)
    if (idx !== -1) models.value[idx] = updated
    return updated
  }

  async function updateModel(id: string, data: Parameters<typeof modelApi.update>[1]) {
    const updated = await modelApi.update(id, data)
    const idx = models.value.findIndex(m => m.id === id)
    if (idx !== -1) models.value[idx] = updated
    return updated
  }

  async function deleteModel(id: string) {
    await modelApi.delete(id)
    models.value = models.value.filter(m => m.id !== id)
  }

  function selectCategory(id: string | null) {
    selectedCategoryId.value = id
  }

  return {
    categories,
    models,
    selectedCategoryId,
    loading,
    categoryLoading,
    categoryTree,
    filteredModels,
    fetchCategories,
    fetchModels,
    createCategory,
    updateCategory,
    deleteCategory,
    reorderCategories,
    uploadModel,
    uploadThumbnail,
    replaceModelFile,
    updateModel,
    deleteModel,
    selectCategory,
  }
})

function buildTree(categories: ModelCategory[]): ModelCategory[] {
  const map = new Map<string, ModelCategory>()
  const roots: ModelCategory[] = []

  for (const cat of categories) {
    map.set(cat.id, { ...cat, children: [] })
  }

  for (const cat of map.values()) {
    if (cat.parentId && map.has(cat.parentId)) {
      map.get(cat.parentId)!.children!.push(cat)
    } else {
      roots.push(cat)
    }
  }

  roots.sort((a, b) => a.sortOrder - b.sortOrder)
  for (const cat of map.values()) {
    cat.children?.sort((a, b) => a.sortOrder - b.sortOrder)
  }

  return roots
}
