import { defineStore } from "pinia"
import api from "@/api"
import type { ScenarioItem, ComponentItem } from "@/types"

export const useScenarioStore = defineStore("scenario", {
  state: () => ({
    scenarios: [] as ScenarioItem[],
    loading: false,
    components: [] as ComponentItem[],
  }),
  actions: {
    async fetchScenarios() {
      this.loading = true
      try {
        const res = await api.get("/api/scenarios") as unknown as ScenarioItem[]
        this.scenarios = res || []
      } finally {
        this.loading = false
      }
    },
    async createScenario(payload: { name: string; description?: string }) {
      const res = await api.post("/api/scenarios", payload) as unknown as ScenarioItem
      this.scenarios.unshift(res)
      return res
    },
    async updateScenario(id: string, payload: Partial<ScenarioItem>) {
      const res = await api.put(`/api/scenarios/${id}`, payload) as unknown as ScenarioItem
      const idx = this.scenarios.findIndex((i) => i.id === id)
      if (idx > -1) this.scenarios[idx] = res
      return res
    },
    async deleteScenario(id: string) {
      await api.delete(`/api/scenarios/${id}`)
      this.scenarios = this.scenarios.filter((i) => i.id !== id)
    },
    async fetchComponents(scope?: "init" | "sim") {
      const params = scope ? `?scope=${scope}` : ""
      const res = await api.get(`/api/scenarios/components/available${params}`) as unknown as ComponentItem[]
      this.components = res || []
    },
  },
})
