import { defineStore } from "pinia"
import api from "@/api"
import type { ComponentCategory, ComponentItem, ComponentDefinition } from "@/types"

interface CategoryTreeNode extends ComponentCategory {
  children: CategoryTreeNode[]
}

export const useResourceComponentStore = defineStore("resourceComponent", {
  state: () => ({
    categories: [] as ComponentCategory[],
    components: [] as ComponentItem[],
    loading: false,
    selectedCategoryId: null as string | null,
  }),

  getters: {
    categoryTree(): CategoryTreeNode[] {
      return buildTree(this.categories, this.components)
    },

    filteredComponents(): ComponentItem[] {
      let result = this.components
      if (this.selectedCategoryId) {
        result = result.filter(c => c.categoryId === this.selectedCategoryId)
      }
      return result
    },

    enabledComponents(): ComponentItem[] {
      return this.components.filter(c => c.status === "enabled")
    },
  },

  actions: {
    async fetchCategories() {
      const res: ComponentCategory[] = await api.get("/api/resource-components/categories")
      this.categories = (res || []).map(item => ({
        ...item,
        type: "image_source",
      }))
    },

    async fetchComponents(params?: { categoryId?: string; status?: string }) {
      const queryParams = new URLSearchParams()
      if (params?.categoryId) queryParams.append("category_id", params.categoryId)
      if (params?.status) queryParams.append("status_filter", params.status)

      const queryString = queryParams.toString()
      const res: ComponentItem[] = await api.get(`/api/resource-components${queryString ? `?${queryString}` : ""}`)
      this.components = (res || []).map(item => ({
        ...item,
        type: "image_source",
      }))
    },

    setSelectedCategory(categoryId: string | null) {
      this.selectedCategoryId = categoryId
    },

    async updateComponent(id: string, payload: {
      name?: string
      code?: string
      description?: string
      icon?: string
      iconColor?: string
      categoryId?: string
      status?: string
      definition?: ComponentDefinition
    }) {
      const res: ComponentItem = await api.put(`/api/resource-components/${id}`, payload)
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          type: "image_source",
        }
      }
      return res
    },

    async createComponent(payload: {
      name: string
      code: string
      description?: string
      icon?: string
      iconColor?: string
      categoryId?: string
      definition?: Record<string, unknown>
    }) {
      const res: ComponentItem = await api.post("/api/resource-components", {
        ...payload,
        type: "image_source",
      })
      this.components.unshift({
        ...res,
        type: "image_source",
      })
      return res
    },

    async deleteComponent(id: string) {
      await api.delete(`/api/resource-components/${id}`)
      this.components = this.components.filter(c => c.id !== id)
    },

    async toggleComponentStatus(id: string, status: "enabled" | "disabled") {
      const res: ComponentItem = await api.put(`/api/resource-components/${id}/status`, { status })
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          type: "image_source",
        }
      }
      return res
    },
  }
})

function buildTree(categories: ComponentCategory[], components: ComponentItem[]): CategoryTreeNode[] {
  const map = new Map<string, CategoryTreeNode>()
  const roots: CategoryTreeNode[] = []

  categories.forEach(cat => {
    map.set(cat.id, { ...cat, children: [] })
  })

  categories.forEach(cat => {
    const node = map.get(cat.id)!
    if (cat.parentId && map.has(cat.parentId)) {
      map.get(cat.parentId)!.children.push(node)
    } else {
      roots.push(node)
    }
  })

  const sortNodes = (nodes: CategoryTreeNode[]) => {
    nodes.sort((a, b) => a.sortOrder - b.sortOrder)
    nodes.forEach(node => sortNodes(node.children))
  }
  sortNodes(roots)

  const calculateTotalCount = (node: CategoryTreeNode): number => {
    const selfCount = components.filter(c => c.categoryId === node.id).length
    const childrenCount = node.children.reduce((sum, child) => sum + calculateTotalCount(child), 0)
    node.componentCount = selfCount + childrenCount
    return node.componentCount
  }

  roots.forEach(root => calculateTotalCount(root))
  return roots
}
