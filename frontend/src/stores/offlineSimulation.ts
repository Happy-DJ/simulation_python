import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'
import { ElMessage } from 'element-plus'
import type {
  OfflineSimulationItem,
  OfflineSimulationListResponse,
  TrajectoryFrame
} from '@/types'

export const useOfflineSimulationStore = defineStore('offlineSimulation', () => {
  const items = ref<OfflineSimulationItem[]>([])
  const loading = ref(false)
  const total = ref(0)
  const page = ref(1)
  const size = ref(20)
  const currentTrajectory = ref<TrajectoryFrame[]>([])
  const currentSimulation = ref<OfflineSimulationItem | null>(null)

  const hasMore = computed(() => items.value.length < total.value)

  async function fetchList(searchQuery?: string, pageNum?: number) {
    const targetPage = pageNum ?? page.value
    const params: Record<string, unknown> = { page: targetPage, size: size.value }
    if (searchQuery) {
      params.search = searchQuery
    }

    loading.value = true
    try {
      const res = await api.get(
        '/api/offline-simulations',
        { params }
      ) as unknown as OfflineSimulationListResponse
      items.value = res.items
      total.value = res.total
      page.value = res.page
      return res
    } catch (err) {
      ElMessage.error('Failed to fetch offline simulations')
      throw err
    } finally {
      loading.value = false
    }
  }

  async function create(formData: FormData) {
    try {
      const res = await api.post(
        '/api/offline-simulations',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' }
        }
      ) as unknown as OfflineSimulationItem
      items.value.unshift(res)
      total.value += 1
      ElMessage.success('Offline simulation created successfully')
      return res
    } catch (err) {
      ElMessage.error('Failed to create offline simulation')
      throw err
    }
  }

  async function deleteSimulation(id: string) {
    try {
      await api.delete(`/api/offline-simulations/${id}`)
      const index = items.value.findIndex((item) => item.id === id)
      if (index !== -1) {
        items.value.splice(index, 1)
        total.value -= 1
      }
      if (currentSimulation.value?.id === id) {
        currentSimulation.value = null
        currentTrajectory.value = []
      }
      ElMessage.success('Offline simulation deleted successfully')
    } catch (err) {
      ElMessage.error('Failed to delete offline simulation')
      throw err
    }
  }

  async function loadTrajectory(id: string) {
    loading.value = true
    try {
      const res = await api.get(
        `/api/offline-simulations/${id}/trajectory`
      ) as unknown as TrajectoryFrame[]
      currentTrajectory.value = res
      const simulation = items.value.find((item) => item.id === id)
      if (simulation) {
        currentSimulation.value = simulation
      }
      return res
    } catch (err) {
      ElMessage.error('Failed to load trajectory')
      throw err
    } finally {
      loading.value = false
    }
  }

  function resetList() {
    items.value = []
    total.value = 0
    page.value = 1
    currentTrajectory.value = []
    currentSimulation.value = null
  }

  return {
    items,
    loading,
    total,
    page,
    size,
    hasMore,
    currentTrajectory,
    currentSimulation,
    fetchList,
    create,
    deleteSimulation,
    loadTrajectory,
    resetList
  }
})
