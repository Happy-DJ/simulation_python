import { defineStore } from "pinia"
import api from "@/api"
import type { SimulationItem, SimulationFrame, SimulationStatistics, SimulationEntityTimeline } from "@/types"

interface FrameResponse {
  frame: SimulationFrame
}

interface EntitiesResponse {
  entities: Array<{ id: string; type: string }>
}

export const useSimulationStore = defineStore("simulation", {
  state: () => ({
    simulations: [] as SimulationItem[],
    loading: false,
    currentFrame: null as SimulationFrame | null,
  }),
  actions: {
    async fetchSimulations() {
      this.loading = true
      try {
        const res = await api.get("/api/simulations") as unknown as SimulationItem[]
        this.simulations = res || []
      } finally {
        this.loading = false
      }
    },
    async createSimulation(payload: { scenarioId: string; duration: number }) {
      const res = await api.post("/api/simulations", payload) as unknown as SimulationItem
      this.simulations.unshift(res)
      return res
    },
    async getStatus(id: string) {
      return await api.get(`/api/simulations/${id}/status`) as unknown as SimulationItem
    },
    async getFrame(id: string, time: number, speed = 1) {
      const res = await api.get(`/api/simulations/${id}/frame`, {
        params: { time, speed },
      }) as unknown as FrameResponse
      this.currentFrame = res.frame
      return res
    },
    async getHourly(id: string, hour: number) {
      return await api.get(`/api/simulations/${id}/results/hourly/${hour}`)
    },
    async getEntityTimeline(id: string, entityId: string) {
      return await api.get(`/api/simulations/${id}/results/entity/${entityId}`) as unknown as SimulationEntityTimeline[]
    },
    async getStatistics(id: string) {
      return await api.get(`/api/simulations/${id}/statistics`) as unknown as SimulationStatistics
    },
    async listEntities(id: string) {
      return await api.get(`/api/simulations/${id}/entities`) as unknown as EntitiesResponse
    },
  },
})
