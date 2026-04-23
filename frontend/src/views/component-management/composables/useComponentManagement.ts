import { ref, onMounted, onUnmounted } from 'vue'
import { useComponentStore } from '@/stores/component'
import { useResourceComponentStore } from '@/stores/resourceComponent'
import { useSimulationComponentStore } from '@/stores/simulationComponent'
import type { ComponentItem } from '@/types'

type ComponentType = 'image_source' | 'scenario'

export function useComponentManagement() {
  const store = useComponentStore()
  const resourceStore = useResourceComponentStore()
  const simulationStore = useSimulationComponentStore()

  // State
  const currentTab = ref('scenario')

  const editorVisible = ref(false)
  const editingComponent = ref<ComponentItem | null>(null)

  const historyVisible = ref(false)
  const historyComponentId = ref('')
  const historyComponentVersion = ref(0)

  const syncLegacyStore = (type: ComponentType) => {
    if (type === 'image_source') {
      store.categories = resourceStore.categories
      store.components = resourceStore.components
    } else {
      store.categories = simulationStore.categories
      store.components = simulationStore.components
    }
  }

  const refreshByTab = async (type: ComponentType) => {
    store.loading = true
    try {
      if (type === 'image_source') {
        await Promise.all([
          resourceStore.fetchCategories(),
          resourceStore.fetchComponents(),
        ])
      } else {
        await Promise.all([
          simulationStore.fetchCategories(),
          simulationStore.fetchComponents(),
        ])
      }
      syncLegacyStore(type)
    } finally {
      store.loading = false
    }
  }

  // Actions
  const handleTabChange = async (name: string | number) => {
    const type = name as ComponentType
    currentTab.value = type
    store.setCurrentType(type)
    await refreshByTab(type)
  }

  const connectSSE = () => {
    store.connectSSE()
  }

  const disconnectSSE = () => {
    store.disconnectSSE()
  }

  // Lifecycle
  onMounted(async () => {
    const type = currentTab.value as ComponentType
    store.setCurrentType(type)
    await refreshByTab(type)
    connectSSE()
  })

  onUnmounted(() => {
    disconnectSSE()
  })

  // Event Handlers for UI interactions
  const handleCreate = () => {
    editingComponent.value = null
    editorVisible.value = true
  }

  const handleEdit = (row: ComponentItem) => {
    editingComponent.value = row
    editorVisible.value = true
  }

  const handleSaved = async () => {
    editorVisible.value = false
    await refreshByTab(currentTab.value as ComponentType)
  }

  const handleHistory = (row: ComponentItem) => {
    historyComponentId.value = row.id
    historyComponentVersion.value = row.version
    historyVisible.value = true
  }

  const handleVersionSwitched = async () => {
    await refreshByTab(currentTab.value as ComponentType)
  }

  const handleCloseEditor = () => {
    editorVisible.value = false
  }

  const handleCloseHistory = () => {
    historyVisible.value = false
  }

  return {
    // State
    currentTab,
    editorVisible,
    editingComponent,
    historyVisible,
    historyComponentId,
    historyComponentVersion,

    // Methods
    handleTabChange,
    handleCreate,
    handleEdit,
    handleSaved,
    handleHistory,
    handleVersionSwitched,
    handleCloseEditor,
    handleCloseHistory,
    connectSSE,
    disconnectSSE
  }
}
