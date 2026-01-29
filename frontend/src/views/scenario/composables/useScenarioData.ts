import { ref, computed } from 'vue'
import { useScenarioStore } from '@/stores/scenario'
import { ElMessage } from 'element-plus'
import type { ScenarioItem } from '@/types'

export const useScenarioData = () => {
  const scenarioStore = useScenarioStore()
  
  const currentScenarioId = ref('')
  const currentScenario = ref<ScenarioItem | null>(null)
  const currentScenarioImageSource = ref<string | undefined>(undefined)
  const scenarioManagerVisible = ref(false)
  const createDialog = ref(false)
  const form = ref({ name: '', description: '' })
  const scenarioSearch = ref('')

  const sortedScenarios = computed(() => {
    return [...scenarioStore.scenarios].sort((a, b) => {
      const timeA = a.updatedAt ? new Date(a.updatedAt).getTime() : 0
      const timeB = b.updatedAt ? new Date(b.updatedAt).getTime() : 0
      return timeB - timeA
    })
  })

  const filteredScenarios = computed(() => {
    if (!scenarioSearch.value) return scenarioStore.scenarios
    return scenarioStore.scenarios.filter((s) => s.name.includes(scenarioSearch.value))
  })

  const formatTime = (time?: string) => {
    if (!time) return ''
    const date = new Date(time)
    return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
  }

  const createScenario = async () => {
    if (!form.value.name) return ElMessage.warning('请输入场景名称')
    const res = await scenarioStore.createScenario({ name: form.value.name, description: form.value.description })
    createDialog.value = false
    ElMessage.success('创建成功')
    return res
  }

  const removeScenario = async (id: string) => {
    await scenarioStore.deleteScenario(id)
    if (currentScenario.value?.id === id) {
      currentScenario.value = null
    }
  }

  const onImageSourceChange = () => {
    if (currentScenario.value) {
      currentScenario.value.imageSourceId = currentScenarioImageSource.value
    }
  }

  const openCreate = () => {
    form.value.name = ''
    form.value.description = ''
    createDialog.value = true
  }

  return {
    scenarioStore,
    currentScenarioId,
    currentScenario,
    currentScenarioImageSource,
    scenarioManagerVisible,
    createDialog,
    form,
    scenarioSearch,
    sortedScenarios,
    filteredScenarios,
    formatTime,
    createScenario,
    removeScenario,
    onImageSourceChange,
    openCreate
  }
}
