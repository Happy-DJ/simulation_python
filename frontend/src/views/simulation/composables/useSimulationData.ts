import { ref, computed, reactive } from "vue"
import { useSimulationStore } from "@/stores/simulation"
import { useScenarioStore } from "@/stores/scenario"
import { useImageSourceStore } from "@/stores/imageSource"
import type { SimulationStatistics, SimulationEntityTimeline } from "@/types"

export function useSimulationData() {
  const simulationStore = useSimulationStore()
  const scenarioStore = useScenarioStore()
  const imageSourceStore = useImageSourceStore()

  const viewMode = ref<"list" | "card">("list")
  const entityViewMode = ref<"list" | "card">("list")
  const search = ref("")
  const entitySearch = ref("")
  
  const selectedSimulationId = ref<string | null>(null)
  const selectedEntityId = ref<string | null>(null)
  
  const entityTimeline = ref<SimulationEntityTimeline[]>([])
  const statistics = ref<SimulationStatistics>({ totalArrivals: 0, totalDepartures: 0, avgTaxiTime: 0, maxEntities: 0, hourlyStats: [] })
  
  const stageCfg = reactive({ width: 1200, height: 800, scaleX: 1, scaleY: 1 })
  const bgImage = ref<HTMLImageElement | null>(null)

  const filteredSimulations = computed(() => {
    if (!search.value) return simulationStore.simulations
    return simulationStore.simulations.filter((s) => s.scenarioId.includes(search.value))
  })

  const selectedSimulation = computed(() =>
    simulationStore.simulations.find((s) => s.id === selectedSimulationId.value) || null
  )

  const scenarioMap = computed(() => {
    const map = new Map<string, string>()
    scenarioStore.scenarios.forEach((s) => map.set(s.id, s.name))
    return map
  })

  const currentFrame = computed(() => simulationStore.currentFrame)
  const frameEntities = computed(() => currentFrame.value?.entities || [])

  const filteredEntities = computed(() => {
    const list = frameEntities.value
    if (!entitySearch.value) return list
    return list.filter((e) => e.id.includes(entitySearch.value))
  })

  const bgConfig = computed(() => ({
    image: bgImage.value as HTMLImageElement | null,
    width: stageCfg.width,
    height: stageCfg.height,
    opacity: 0.8
  }))

  const getScenarioName = (scenarioId: string) => scenarioMap.value.get(scenarioId) || scenarioId

  const formatTime = (t: number) => {
    const hours = Math.floor(t / 3600)
    const minutes = Math.floor((t % 3600) / 60)
    const seconds = t % 60
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`
  }

  const loadImage = async (url: string) => {
    return new Promise<void>((resolve, reject) => {
      const img = new Image()
      img.crossOrigin = "anonymous"
      img.onload = () => {
        bgImage.value = img
        resolve()
      }
      img.onerror = reject
      img.src = url
    })
  }

  const refreshSimulations = async () => {
    await Promise.all([
      simulationStore.fetchSimulations(),
      scenarioStore.fetchScenarios(),
      imageSourceStore.fetchImageSources()
    ])
  }

  const fetchStatistics = async () => {
    if (!selectedSimulationId.value) return
    statistics.value = await simulationStore.getStatistics(selectedSimulationId.value)
  }

  const fetchEntities = async () => {
    if (!selectedSimulationId.value) return
    await simulationStore.listEntities(selectedSimulationId.value)
  }

  const loadBackground = async () => {
    const sim = selectedSimulation.value
    if (!sim) return
    const scenario = scenarioStore.scenarios.find((s) => s.id === sim.scenarioId)
    const imageSourceId = scenario?.imageSourceId
    const imageSource = imageSourceStore.imageSources.find((i) => i.id === imageSourceId)

    if (imageSource?.config) {
      stageCfg.width = imageSource.config.width || 1200
      stageCfg.height = imageSource.config.height || 800
    }

    if (imageSource?.backgroundImage) {
      await loadImage(imageSource.backgroundImage)
    } else {
      bgImage.value = null
    }
  }

  const selectEntity = async (id: string) => {
    selectedEntityId.value = id
    if (!selectedSimulationId.value) return
    const res = await simulationStore.getEntityTimeline(selectedSimulationId.value, id)
    entityTimeline.value = Array.isArray(res) ? res : []
  }

  return {
    viewMode,
    entityViewMode,
    search,
    entitySearch,
    selectedSimulationId,
    selectedEntityId,
    entityTimeline,
    statistics,
    stageCfg,
    bgImage,
    
    filteredSimulations,
    selectedSimulation,
    currentFrame,
    filteredEntities,
    bgConfig,
    
    getScenarioName,
    formatTime,
    refreshSimulations,
    fetchStatistics,
    fetchEntities,
    loadBackground,
    selectEntity
  }
}
