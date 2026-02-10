import api from './index'
import type { ModelCategory, Model3DItem } from '@/types'

// ============ Model Category API ============

export const modelCategoryApi = {
  list: () => api.get<unknown, ModelCategory[]>('/api/models/categories'),

  create: (data: {
    name: string
    code: string
    icon?: string
    iconColor?: string
    parentId?: string | null
    sortOrder?: number
  }) => api.post<unknown, ModelCategory>('/api/models/categories', data),

  update: (id: string, data: Partial<{
    name: string
    code: string
    icon: string
    iconColor: string
    parentId: string | null
    sortOrder: number
  }>) => api.put<unknown, ModelCategory>(`/api/models/categories/${id}`, data),

  reorder: (items: Array<{ id: string; parentId?: string | null; sortOrder?: number }>) =>
    api.put<unknown, ModelCategory[]>('/api/models/categories/reorder', { items }),

  delete: (id: string) => api.delete(`/api/models/categories/${id}`),
}

// ============ Model API ============

export const modelApi = {
  list: (params?: { category_id?: string; status_filter?: string }) =>
    api.get<unknown, Model3DItem[]>('/api/models', { params }),

  get: (id: string) => api.get<unknown, Model3DItem>(`/api/models/${id}`),

  upload: (formData: FormData) =>
    api.post<unknown, Model3DItem>('/api/models/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    }),

  uploadThumbnail: (id: string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<unknown, Model3DItem>(`/api/models/${id}/thumbnail`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  replaceFile: (id: string, formData: FormData) => {
    return api.post<unknown, Model3DItem>(`/api/models/${id}/file`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },

  update: (id: string, data: Partial<{
    name: string
    code: string
    description: string
    categoryId: string | null
    status: string
    version: number
    tags: string[]
  }>) => api.put<unknown, Model3DItem>(`/api/models/${id}`, data),

  delete: (id: string) => api.delete(`/api/models/${id}`),
}
