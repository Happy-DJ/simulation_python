import { defineStore } from "pinia"
import api from "@/api"

interface SimulationItem {
  id: string
  scenarioId: string
  status: string
  progress: number
  duration: number
  resultPath?: string
  errorMessage?: string
  startedAt?: string
  completedAt?: string
  createdAt?: string
}

export const useSimulationStore = defineStore("simulation", {
  state: () => ({
    simulations: [] as SimulationItem[],
    loading: false,
    currentFrame: null as any,
  }),
  actions: {
    async fetchSimulations() {
      this.loading = true
      try {
        const res = await api.get("/api/simulations")
        this.simulations = res || []
      } finally {
        this.loading = false
      }
    },
    async createSimulation(payload: { scenarioId: string; duration: number }) {
      const res = await api.post("/api/simulations", payload)
      this.simulations.unshift(res)
      return res
    },
    async getStatus(id: string) {
      return await api.get(`/api/simulations/${id}/status`)
    },
    async getFrame(id: string, time: number, speed = 1) {
      const res = await api.get(`/api/simulations/${id}/frame`, {
        params: { time, speed },
      })
      this.currentFrame = res.frame
      return res
    },
    async getHourly(id: string, hour: number) {
      return await api.get(`/api/simulations/${id}/results/hourly/${hour}`)
    },
    async getEntityTimeline(id: string, entityId: string) {
      return await api.get(`/api/simulations/${id}/results/entity/${entityId}`)
    },
    async getStatistics(id: string) {
      return await api.get(`/api/simulations/${id}/statistics`)
    },
    async listEntities(id: string) {
      return await api.get(`/api/simulations/${id}/entities`)
    },
  },
})
