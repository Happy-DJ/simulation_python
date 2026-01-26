import { defineStore } from "pinia"
import api from "@/api"

interface ScenarioConfig {
  imageSourceId?: string
  components: any[]
  initFlow?: any[]
  simFlow?: any[]
  baseData?: Record<string, any>
  simulationDuration: number
  stepSize: number
}

interface ScenarioItem {
  id: string
  name: string
  description?: string
  imageSourceId?: string
  config: ScenarioConfig
  createdAt?: string
  updatedAt?: string
}

export const useScenarioStore = defineStore("scenario", {
  state: () => ({
    scenarios: [] as ScenarioItem[],
    loading: false,
    components: [] as any[],
  }),
  actions: {
    async fetchScenarios() {
      this.loading = true
      try {
        const res = await api.get("/api/scenarios")
        this.scenarios = res || []
      } finally {
        this.loading = false
      }
    },
    async createScenario(payload: { name: string; description?: string }) {
      const res = await api.post("/api/scenarios", payload)
      this.scenarios.unshift(res)
      return res
    },
    async updateScenario(id: string, payload: any) {
      const res = await api.put(`/api/scenarios/${id}`, payload)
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
      const res = await api.get(`/api/scenarios/components/available${params}`)
      this.components = res || []
    },
  },
})
