import { defineStore } from "pinia"
import api from "@/api"
import { getComponentSSE, disconnectComponentSSE } from "@/utils/sse"
import type {
  ComponentCategory,
  ComponentItem,
  ComponentVersion,
  ComponentDefinition,
  SSECategoryCountUpdate
} from "@/types"
import { CATEGORY_LABEL_MAP } from "@/utils/componentLabels"

interface CategoryTreeNode extends ComponentCategory {
  children: CategoryTreeNode[]
}

const normalizeDefinition = (definition?: ComponentDefinition): ComponentDefinition => {
  const normalized: ComponentDefinition = {
    properties: Array.isArray(definition?.properties) ? definition!.properties : [],
    lifecycle: Array.isArray(definition?.lifecycle) ? definition!.lifecycle : [],
    methods: Array.isArray(definition?.methods) ? definition!.methods : [],
    inputs: Array.isArray(definition?.inputs) ? definition!.inputs : []
  }

  const lifecycleOutputs = (normalized.lifecycle || [])
    .filter((item) => item.enabled !== false)
    .map((item) => ({ name: item.key, label: item.label }))

  normalized.outputs = Array.isArray(definition?.outputs) && definition!.outputs!.length
    ? definition!.outputs
    : lifecycleOutputs

  return normalized
}

export const useComponentStore = defineStore("component", {
  state: () => ({
    categories: [] as ComponentCategory[],
    components: [] as ComponentItem[],
    versions: [] as ComponentVersion[],
    loading: false,
    currentType: "scenario" as "image_source" | "scenario",
    selectedCategoryId: null as string | null,
    sseConnected: false,
  }),

  getters: {
    categoryTree(): CategoryTreeNode[] {
      const filteredCategories = this.categories.filter(c => c.type === this.currentType)
      const filteredComponents = this.components.filter(c => c.type === this.currentType)
      return buildTree(filteredCategories, filteredComponents)
    },

    filteredComponents(): ComponentItem[] {
      let result = this.components.filter(c => c.type === this.currentType)
      if (this.selectedCategoryId) {
        result = result.filter(c => c.categoryId === this.selectedCategoryId)
      }
      return result
    },

    enabledComponents(): ComponentItem[] {
      return this.components.filter(c => c.status === "enabled")
    },

    componentsByScope(): (scope: "init" | "sim") => ComponentItem[] {
      return (scope: "init" | "sim") => {
        return this.enabledComponents.filter(c =>
          c.type === "scenario" && (c.scope === scope || c.scope === "common")
        )
      }
    },

    getCategoryName(): (categoryId?: string | null) => string {
      return (categoryId?: string | null) => {
        if (!categoryId) return '-'
        const category = this.categories.find(c => c.id === categoryId)
        if (!category) return '-'
        return CATEGORY_LABEL_MAP[category.code] || category.name
      }
    }
  },

  actions: {
    async fetchCategories(type?: string) {
      this.loading = true
      try {
        const params = type ? `?type=${type}` : ""
        const res: ComponentCategory[] = await api.get(`/api/components/categories${params}`)
        this.categories = res || []
      } finally {
        this.loading = false
      }
    },

    async createCategory(payload: Partial<ComponentCategory>) {
      const prefix = this.currentType === 'image_source'
        ? '/api/resource-components'
        : '/api/simulation-components'
      const res: ComponentCategory = await api.post(`${prefix}/categories`, {
        ...payload,
        type: this.currentType
      })
      this.categories.push(res)
      return res
    },

    async updateCategory(id: string, payload: Partial<ComponentCategory>) {
      const prefix = this.currentType === 'image_source'
        ? '/api/resource-components'
        : '/api/simulation-components'
      const res: ComponentCategory = await api.put(`${prefix}/categories/${id}`, payload)
      const idx = this.categories.findIndex(c => c.id === id)
      if (idx > -1) this.categories[idx] = res
      return res
    },

    async deleteCategory(id: string) {
      const prefix = this.currentType === 'image_source'
        ? '/api/resource-components'
        : '/api/simulation-components'
      await api.delete(`${prefix}/categories/${id}`)
      this.categories = this.categories.filter(c => c.id !== id)
    },

    async reorderCategories(items: Array<{ id: string; parentId: string | null; sortOrder: number }>) {
      const prefix = this.currentType === 'image_source'
        ? '/api/resource-components'
        : '/api/simulation-components'
      const res = await api.put(`${prefix}/categories/reorder`, { items })
      await this.fetchCategories()
      return res
    },

    async fetchComponents(params?: { type?: string; categoryId?: string; scope?: string; status?: string }) {
      this.loading = true
      try {
        const queryParams = new URLSearchParams()
        if (params?.type) queryParams.append("type", params.type)
        if (params?.categoryId) queryParams.append("category_id", params.categoryId)
        if (params?.scope) queryParams.append("scope", params.scope)
        if (params?.status) queryParams.append("status_filter", params.status)

        const queryString = queryParams.toString()
        const res: ComponentItem[] = await api.get(`/api/components${queryString ? `?${queryString}` : ""}`)
        this.components = (res || []).map((item) => ({
          ...item,
          definition: normalizeDefinition(item.definition)
        }))
      } finally {
        this.loading = false
      }
    },

    async createComponent(payload: {
      name: string
      code: string
      description?: string
      icon?: string
      iconColor?: string
      backgroundColor?: string
      titleColor?: string
      titlePosition?: string
      categoryId?: string
      scope?: string
      definition?: ComponentDefinition
    }) {
      const res: ComponentItem = await api.post("/api/components", {
        ...payload,
        type: this.currentType,
        definition: normalizeDefinition(payload.definition)
      })
      this.components.unshift({
        ...res,
        definition: normalizeDefinition(res.definition)
      })
      return res
    },

    async updateComponent(id: string, payload: {
      name?: string
      code?: string
      description?: string
      icon?: string
      iconColor?: string
      backgroundColor?: string
      titleColor?: string
      titlePosition?: string
      categoryId?: string
      scope?: string
      status?: string
      definition?: ComponentDefinition
      changeSummary?: string
    }) {
      const normalizedPayload = {
        ...payload,
        definition: payload.definition ? normalizeDefinition(payload.definition) : undefined
      }
      const res: ComponentItem = await api.put(`/api/components/${id}`, normalizedPayload)
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          definition: normalizeDefinition(res.definition)
        }
      }
      return res
    },

    async deleteComponent(id: string) {
      await api.delete(`/api/components/${id}`)
      this.components = this.components.filter(c => c.id !== id)
    },

    async toggleComponentStatus(id: string, status: "enabled" | "disabled") {
      const res: ComponentItem = await api.put(`/api/components/${id}/status`, { status })
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) this.components[idx] = res
      return res
    },

    async fetchVersions(componentId: string) {
      const res: ComponentVersion[] = await api.get(`/api/components/${componentId}/versions`)
      this.versions = (res || []).map((item) => ({
        ...item,
        definition: normalizeDefinition(item.definition)
      }))
      return res
    },

    async switchVersion(componentId: string, version: number, changeSummary?: string) {
      const res: ComponentItem = await api.put(`/api/components/${componentId}/versions/${version}`, {
        changeSummary: changeSummary || `切换到版本 V${version}`
      })
      const idx = this.components.findIndex(c => c.id === componentId)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          definition: normalizeDefinition(res.definition)
        }
      }
      return res
    },

    setCurrentType(type: "image_source" | "scenario") {
      this.currentType = type
      this.selectedCategoryId = null
    },

    setSelectedCategory(categoryId: string | null) {
      this.selectedCategoryId = categoryId
    },

    // SSE connection management
    connectSSE() {
      if (this.sseConnected) return

      const sse = getComponentSSE()

      sse.on<SSECategoryCountUpdate>('category_count_update', (message) => {
        const { categoryId, componentCount } = message.data
        const category = this.categories.find(c => c.id === categoryId)
        if (category) {
          category.componentCount = componentCount
        }
      })

      // Handle component changes
      sse.on<void>('component_create', () => {
        this.fetchComponents({ type: this.currentType })
      })

      sse.on<void>('component_update', () => {
        this.fetchComponents({ type: this.currentType })
      })

      sse.on<void>('component_delete', () => {
        this.fetchComponents({ type: this.currentType })
      })

      sse.on<void>('category_create', () => {
        this.fetchCategories(this.currentType)
      })

      sse.on<void>('category_update', () => {
        this.fetchCategories(this.currentType)
      })

      sse.on<void>('category_delete', () => {
        this.fetchCategories(this.currentType)
      })

      sse.connect()
      this.sseConnected = true
    },

    disconnectSSE() {
      if (!this.sseConnected) return
      disconnectComponentSSE()
      this.sseConnected = false
    }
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

  // 计算累计组件数量（父级 = 自身组件数 + 所有子分类组件数）
  const calculateTotalCount = (node: CategoryTreeNode): number => {
    const selfCount = components.filter(c => c.categoryId === node.id).length
    const childrenCount = node.children.reduce((sum, child) => sum + calculateTotalCount(child), 0)
    node.componentCount = selfCount + childrenCount
    return node.componentCount
  }

  roots.forEach(root => calculateTotalCount(root))

  return roots
}
