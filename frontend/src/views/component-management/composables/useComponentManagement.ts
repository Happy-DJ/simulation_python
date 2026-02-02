import { ref, onMounted, onUnmounted } from 'vue'
import { useComponentStore } from '@/stores/component'
import type { ComponentItem } from '@/types'

type ComponentType = 'image_source' | 'scenario'

export function useComponentManagement() {
  const store = useComponentStore()

  // State
  const currentTab = ref('scenario')
  
  const editorVisible = ref(false)
  const editingComponent = ref<ComponentItem | null>(null)
  
  const historyVisible = ref(false)
  const historyComponentId = ref('')
  const historyComponentVersion = ref(0)

  // Actions
  const handleTabChange = async (name: string | number) => {
    store.setCurrentType(name as ComponentType)
    store.loading = true
    try {
      await Promise.all([
        store.fetchCategories(name as string),
        store.fetchComponents({ type: name as string })
      ])
    } finally {
      store.loading = false
    }
  }

  const connectSSE = () => {
    store.connectSSE()
  }

  const disconnectSSE = () => {
    store.disconnectSSE()
  }

  // Lifecycle
  onMounted(async () => {
    store.setCurrentType(currentTab.value as ComponentType)
    await Promise.all([
      store.fetchCategories(currentTab.value),
      store.fetchComponents({ type: currentTab.value })
    ])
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

  const handleSaved = () => {
    editorVisible.value = false
    store.fetchComponents({ type: currentTab.value })
  }

  const handleHistory = (row: ComponentItem) => {
    historyComponentId.value = row.id
    historyComponentVersion.value = row.version
    historyVisible.value = true
  }

  const handleVersionSwitched = () => {
    store.fetchComponents({ type: currentTab.value })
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
