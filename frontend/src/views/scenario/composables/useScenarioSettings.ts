import { ref, reactive, watch, computed } from 'vue'

export type NodeDisplayMode = 'card' | 'icon'
export type GridType = 'dot' | 'mesh'

export interface LogicFlowConfig {
  grid: {
    size: number
    visible: boolean
    type: GridType
  }
  edge: {
    strokeWidth: number
  }
}

export interface ScenarioSettings {
  nodeDisplayMode: NodeDisplayMode
  logicFlow: LogicFlowConfig
}

const DEFAULT_SETTINGS: ScenarioSettings = {
  nodeDisplayMode: 'card',
  logicFlow: {
    grid: {
      size: 20,
      visible: true,
      type: 'dot'
    },
    edge: {
      strokeWidth: 2
    }
  }
}

const STORAGE_KEY = 'scenario-settings'

const loadSettings = (): ScenarioSettings => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      const parsed = JSON.parse(stored)
      return {
        ...DEFAULT_SETTINGS,
        ...parsed,
        logicFlow: {
          ...DEFAULT_SETTINGS.logicFlow,
          ...parsed.logicFlow,
          grid: {
            ...DEFAULT_SETTINGS.logicFlow.grid,
            ...parsed.logicFlow?.grid
          },
          edge: {
            ...DEFAULT_SETTINGS.logicFlow.edge,
            ...parsed.logicFlow?.edge
          }
        }
      }
    }
  } catch (e) {
    console.warn('Failed to load scenario settings:', e)
  }
  return { ...DEFAULT_SETTINGS }
}

const saveSettings = (settings: ScenarioSettings) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings))
  } catch (e) {
    console.warn('Failed to save scenario settings:', e)
  }
}

const settings = reactive<ScenarioSettings>(loadSettings())
const settingsDialogVisible = ref(false)

watch(
  () => settings,
  (newSettings) => {
    saveSettings(newSettings)
  },
  { deep: true }
)

export const useScenarioSettings = () => {
  const isIconMode = computed(() => settings.nodeDisplayMode === 'icon')
  const isCardMode = computed(() => settings.nodeDisplayMode === 'card')

  const openSettingsDialog = () => {
    settingsDialogVisible.value = true
  }

  const closeSettingsDialog = () => {
    settingsDialogVisible.value = false
  }

  const toggleNodeDisplayMode = () => {
    settings.nodeDisplayMode = settings.nodeDisplayMode === 'card' ? 'icon' : 'card'
  }

  const setNodeDisplayMode = (mode: NodeDisplayMode) => {
    settings.nodeDisplayMode = mode
  }

  const updateLogicFlowConfig = (config: Partial<LogicFlowConfig>) => {
    if (config.grid) {
      Object.assign(settings.logicFlow.grid, config.grid)
    }
    if (config.edge) {
      Object.assign(settings.logicFlow.edge, config.edge)
    }
  }

  const resetToDefaults = () => {
    Object.assign(settings, JSON.parse(JSON.stringify(DEFAULT_SETTINGS)))
  }

  return {
    settings,
    settingsDialogVisible,
    isIconMode,
    isCardMode,
    openSettingsDialog,
    closeSettingsDialog,
    toggleNodeDisplayMode,
    setNodeDisplayMode,
    updateLogicFlowConfig,
    resetToDefaults
  }
}
