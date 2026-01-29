import { defineStore } from "pinia"
import api from "@/api"
import type { ImageSourceItem } from "@/types"

export const useImageSourceStore = defineStore("imageSource", {
  state: () => ({
    imageSources: [] as ImageSourceItem[],
    loading: false,
  }),
  actions: {
    async fetchImageSources() {
      this.loading = true
      try {
        const res = await api.get("/api/image-sources") as unknown as ImageSourceItem[]
        this.imageSources = res || []
      } finally {
        this.loading = false
      }
    },
    async createImageSource(payload: { name: string; description?: string }) {
      const res = await api.post("/api/image-sources", payload) as unknown as ImageSourceItem
      this.imageSources.unshift(res)
      return res
    },
    async updateImageSource(id: string, payload: Partial<ImageSourceItem>) {
      const res = await api.put(`/api/image-sources/${id}`, payload) as unknown as ImageSourceItem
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
      }) as unknown as { url: string }
      return res
    },
    async uploadExcel(formData: FormData) {
      const res = await api.post("/api/upload/excel", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      }) as unknown as { url: string }
      return res
    },
  },
})
