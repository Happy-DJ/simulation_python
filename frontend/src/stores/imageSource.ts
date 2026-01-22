import { defineStore } from "pinia"
import api from "@/api"

interface ImageSourceConfig {
  width?: number
  height?: number
  scale?: number
  resources: any[]
  paths: any[]
}

interface ImageSourceItem {
  id: string
  name: string
  description?: string
  backgroundImage?: string
  config: ImageSourceConfig
  createdAt?: string
  updatedAt?: string
}

export const useImageSourceStore = defineStore("imageSource", {
  state: () => ({
    imageSources: [] as ImageSourceItem[],
    loading: false,
  }),
  actions: {
    async fetchImageSources() {
      this.loading = true
      try {
        const res = await api.get("/api/image-sources")
        this.imageSources = res || []
      } finally {
        this.loading = false
      }
    },
    async createImageSource(payload: { name: string; description?: string }) {
      const res = await api.post("/api/image-sources", payload)
      this.imageSources.unshift(res)
      return res
    },
    async updateImageSource(id: string, payload: any) {
      const res = await api.put(`/api/image-sources/${id}`, payload)
      const idx = this.imageSources.findIndex((i) => i.id === id)
      if (idx > -1) this.imageSources[idx] = res
      return res
    },
    async deleteImageSource(id: string) {
      await api.delete(`/api/image-sources/${id}`)
      this.imageSources = this.imageSources.filter((i) => i.id !== id)
    },
    async uploadImage(formData: FormData) {
      const res = await api.post("/api/upload/image", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      return res
    },
    async uploadExcel(formData: FormData) {
      const res = await api.post("/api/upload/excel", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      return res
    },
  },
})
