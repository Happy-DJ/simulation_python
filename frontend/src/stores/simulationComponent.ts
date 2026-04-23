import { defineStore } from "pinia"
import api from "@/api"
import type { ComponentCategory, ComponentItem, ComponentVersion, ComponentDefinition } from "@/types"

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

export const useSimulationComponentStore = defineStore("simulationComponent", {
  state: () => ({
    categories: [] as ComponentCategory[],
    components: [] as ComponentItem[],
    versions: [] as ComponentVersion[],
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

    componentsByScope(): (scope: "init" | "sim") => ComponentItem[] {
      return (scope: "init" | "sim") => {
        return this.enabledComponents.filter(c => c.scope === scope || c.scope === "common")
      }
    },
  },

  actions: {
    async fetchCategories() {
      const res: ComponentCategory[] = await api.get("/api/simulation-components/categories")
      this.categories = (res || []).map(item => ({
        ...item,
        type: "scenario",
      }))
    },

    async fetchComponents(params?: { categoryId?: string; scope?: string; status?: string }) {
      const queryParams = new URLSearchParams()
      if (params?.categoryId) queryParams.append("category_id", params.categoryId)
      if (params?.scope) queryParams.append("scope", params.scope)
      if (params?.status) queryParams.append("status_filter", params.status)

      const queryString = queryParams.toString()
      const res: ComponentItem[] = await api.get(`/api/simulation-components${queryString ? `?${queryString}` : ""}`)
      this.components = (res || []).map(item => ({
        ...item,
        type: "scenario",
        definition: normalizeDefinition(item.definition)
      }))
    },

    async fetchVersions(componentId: string) {
      const res: ComponentVersion[] = await api.get(`/api/components/${componentId}/versions`)
      this.versions = (res || []).map((item) => ({
        ...item,
        definition: normalizeDefinition(item.definition)
      }))
      return this.versions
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
      backgroundColor?: string
      titleColor?: string
      titlePosition?: string
      categoryId?: string
      scope?: string
      status?: string
      definition?: ComponentDefinition
      changeSummary?: string
    }) {
      const res: ComponentItem = await api.put(`/api/simulation-components/${id}`, payload)
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          type: "scenario",
          definition: normalizeDefinition(res.definition)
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
      backgroundColor?: string
      titleColor?: string
      titlePosition?: string
      categoryId?: string
      scope?: string
      definition?: ComponentDefinition
    }) {
      const res: ComponentItem = await api.post("/api/simulation-components", {
        ...payload,
        type: "scenario",
      })
      this.components.unshift({
        ...res,
        type: "scenario",
        definition: normalizeDefinition(res.definition)
      })
      return res
    },

    async deleteComponent(id: string) {
      await api.delete(`/api/simulation-components/${id}`)
      this.components = this.components.filter(c => c.id !== id)
    },

    async toggleComponentStatus(id: string, status: "enabled" | "disabled") {
      const res: ComponentItem = await api.put(`/api/simulation-components/${id}/status`, { status })
      const idx = this.components.findIndex(c => c.id === id)
      if (idx > -1) {
        this.components[idx] = {
          ...res,
          type: "scenario",
          definition: normalizeDefinition(res.definition)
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
