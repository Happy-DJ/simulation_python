import { ref, shallowRef, computed, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type LogicFlow from '@logicflow/core'
import { getConditionOutputPorts, useScenarioConditions } from './useScenarioConditions'
import { createDefaultHooks } from './utils'
import { LIFECYCLE_CATALOG } from '@/utils/lifecycleCatalog'

export const useScenarioEditor = (
  lfInstance: { value: LogicFlow | null },
  components: { value: any[] }
) => {
  const selectedNode = ref<any>(null)
  const selectedEdge = shallowRef<any>(null)
  const isDeleteConfirming = ref(false)
  const edgeOutputPort = ref('')
  const edgeInputPort = ref('')
  const isSyncingEdgePorts = ref(false)

  const cachedEdgeOutputOptions = ref<Array<{ name: string; label: string }>>([])
  const cachedEdgeInputOptions = ref<Array<{ name: string; label: string }>>([])
  const cachedAvailableNodes = ref<Array<{ id: string; name: string }>>([])

  const codeEditorVisible = ref(false)
  const editingHook = ref<{ type: string; index: number } | null>(null)
  const editingTarget = ref<'hook' | 'prop' | 'method'>('hook')
  const editingCode = ref('')
  const editorLanguage = ref(localStorage.getItem('sc_editor_lang') || 'java')

  const { lastConditionOutputs } = useScenarioConditions()

  const hookList = LIFECYCLE_CATALOG.map((item) => ({
    key: item.key,
    label: item.name,
    desc: item.desc
  }))

  const showPropertyDrawer = computed({
    get: () => !!(selectedNode.value || selectedEdge.value),
    set: (val) => {
      if (!val) closePropertyPanel()
    }
  })

  const availableDataNodes = computed(() => {
    if (!lfInstance.value) return []
    return (lfInstance.value.getGraphData() as any).nodes
      .filter((n: any) => n.id !== selectedNode.value?.id && (n.type.includes('data') || n.type.includes('source')))
      .map((n: any) => ({
        id: n.id,
        name: n.properties?.name || n.text?.value || n.type
      }))
  })

  const isEdgeFromCondition = computed(() => {
    if (!selectedEdge.value || !lfInstance.value) return false
    const sourceNode = lfInstance.value.getNodeModelById(selectedEdge.value.sourceNodeId)
    return (sourceNode?.type as string) === 'condition_judgment'
  })

  const conditionEdgeLabel = computed(() => {
    if (!isEdgeFromCondition.value || !selectedEdge.value || !lfInstance.value) return ''
    const sourceNode = lfInstance.value.getNodeModelById(selectedEdge.value.sourceNodeId)
    if (!sourceNode) return ''
    const outputs = getConditionOutputPorts(sourceNode.properties as Record<string, any>)
    const output = outputs.find((o: any) => o.name === edgeOutputPort.value)
    return output?.label || edgeOutputPort.value
  })

  const closePropertyPanel = () => {
    selectedNode.value = null
    selectedEdge.value = null
    edgeOutputPort.value = ''
    edgeInputPort.value = ''
    cachedEdgeOutputOptions.value = []
    cachedEdgeInputOptions.value = []
    cachedAvailableNodes.value = []
    if (lfInstance.value) {
      lfInstance.value.graphModel.clearSelectElements()
    }
  }

  const isCodeUnique = (code: string, excludeNodeId?: string): boolean => {
    if (!lfInstance.value) return true
    const data = lfInstance.value.getGraphData() as any
    return !(data.nodes || []).some((n: any) => n.properties?.code === code && n.id !== excludeNodeId)
  }

  const updateNodeData = () => {
    if (!lfInstance.value || !selectedNode.value) return

    const code = selectedNode.value.properties?.code
    if (code && !isCodeUnique(code, selectedNode.value.id)) {
      ElMessage.error('编码已存在，请使用其他编码')
      return
    }

    if (selectedNode.value.type === 'aircraft_generator') {
      const dataSource = selectedNode.value.properties?.dataSource?.ref
      if (!dataSource) {
        ElMessage.error('源数据为必填项')
        return
      }
    }

    if ((selectedNode.value.type as string) === 'condition_judgment') {
      const nodeId = selectedNode.value.id
      const newOutputs = getConditionOutputPorts(selectedNode.value.properties)
      const oldOutputs = lastConditionOutputs.value.get(nodeId) || []
      
      const graphData = lfInstance.value.getGraphData() as any
      const outgoingEdges = (graphData.edges || []).filter((e: any) => e.sourceNodeId === nodeId)
      
      outgoingEdges.forEach((edge: any) => {
        const edgeModel = lfInstance.value!.getEdgeModelById(edge.id)
        if (!edgeModel) return
        
        const currentOutputPort = edge.properties?.outputPort
        if (!currentOutputPort) return
        
        const oldOutput = oldOutputs.find((o: any) => o.name === currentOutputPort)
        if (!oldOutput) return
        
        const oldIndex = oldOutputs.findIndex((o: any) => o.name === currentOutputPort)
        const newOutput = newOutputs[oldIndex] || newOutputs.find((o: any) => o.name === currentOutputPort)
        
        if (newOutput && (newOutput.name !== currentOutputPort || newOutput.label !== oldOutput.label)) {
          edgeModel.updateText(newOutput.label)
          edgeModel.setProperties({
            ...edge.properties,
            outputPort: newOutput.name
          })
        }
      })
      
      lastConditionOutputs.value.set(nodeId, [...newOutputs])
    }

    lfInstance.value.setProperties(selectedNode.value.id, {
      ...selectedNode.value.properties
    })
    
    if ((selectedNode.value.type as string) === 'condition_judgment') {
      lfInstance.value.getNodeModelById(selectedNode.value.id)?.setProperties({ ...selectedNode.value.properties })
    }

    ElMessage.success('已应用更改')
  }

  const getLifecycleOutputs = () => {
    return hookList.map((hook) => ({ name: hook.key, label: hook.label }))
  }

  const getComponentOutputOptions = (componentType: string) => {
    const comp = components.value.find((c) => c.id === componentType)
    if (!comp) {
      return getLifecycleOutputs()
    }

    const lifecycleDefs = Array.isArray(comp.definition?.lifecycle) ? comp.definition.lifecycle : []
    const lifecycleMap = new Map(
      lifecycleDefs
        .filter((item: any) => item?.enabled === true && typeof item?.key === 'string')
        .map((item: any) => [item.key, item])
    )

    const lifecycleOutputs = hookList
      .filter((hook) => lifecycleMap.has(hook.key))
      .map((hook) => {
        const lifecycle = lifecycleMap.get(hook.key) as { label?: string } | undefined
        return {
          name: hook.key,
          label: lifecycle?.label || hook.label
        }
      })

    if (lifecycleOutputs.length > 0) {
      return lifecycleOutputs
    }

    const legacyOutputs = Array.isArray(comp.definition?.outputs)
      ? comp.definition.outputs
      : Array.isArray(comp.outputs)
        ? comp.outputs
        : []

    if (legacyOutputs.length > 0) {
      return legacyOutputs.map((item: any) => ({
        name: item?.name,
        label: item?.label || item?.name
      })).filter((item: any) => !!item.name)
    }

    return getLifecycleOutputs()
  }

  const getNodeOutputOptions = (nodeId: string) => {
    if (!lfInstance.value) return []
    const node = lfInstance.value.getNodeModelById(nodeId)
    if (!node) return []
    if ((node.type as string) === 'condition_judgment') {
      return getConditionOutputPorts(node.properties as Record<string, any>)
    }
    return getComponentOutputOptions(node.type as string)
  }

  const updateEdgeConfig = () => {
    if (!selectedEdge.value || !lfInstance.value) return
    if (isSyncingEdgePorts.value) return
    if (!edgeOutputPort.value) return
    const edgeModel = lfInstance.value.getEdgeModelById(selectedEdge.value.id)
    if (!edgeModel) return
    const outputPort = edgeOutputPort.value || 'output'
    let label = outputPort
    const sourceNode = lfInstance.value.getNodeModelById(selectedEdge.value.sourceNodeId)
    if ((sourceNode?.type as string) === 'condition_judgment') {
      const outputs = getConditionOutputPorts(sourceNode?.properties as Record<string, any>)
      label = outputs.find((item: any) => item.name === outputPort)?.label || outputPort
    } else {
      const outputs = getNodeOutputOptions(selectedEdge.value.sourceNodeId)
      label = outputs.find((item: any) => item.name === outputPort)?.label || outputPort
    }
    edgeModel.updateText(label)
    edgeModel.setProperties({
      ...edgeModel.properties,
      outputPort
    })
  }

  const deleteSelectedElement = () => {
    if (!lfInstance.value) return
    if (selectedNode.value) {
      lfInstance.value.deleteNode(selectedNode.value.id)
    } else if (selectedEdge.value) {
      lfInstance.value.deleteEdge(selectedEdge.value.id)
    }
    closePropertyPanel()
    ElMessage.success('已删除')
  }

  const confirmDeleteSelected = async () => {
    if (isDeleteConfirming.value) return
    isDeleteConfirming.value = true
    const targetType = selectedEdge.value ? '连线' : selectedNode.value ? '节点' : ''
    if (!targetType) {
      isDeleteConfirming.value = false
      return
    }
    try {
      await ElMessageBox.confirm(`确认删除当前${targetType}？`, '删除确认', {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消'
      })
      deleteSelectedElement()
    } catch {
      // cancel
    } finally {
      isDeleteConfirming.value = false
    }
  }

  const shouldIgnoreKeyEvent = (target: EventTarget | null) => {
    if (!(target instanceof HTMLElement)) return false
    if (target.isContentEditable) return true
    const tagName = target.tagName.toLowerCase()
    if (['input', 'textarea', 'select'].includes(tagName)) return true
    return !!target.closest('.cm-editor')
  }

  const onKeydown = (evt: KeyboardEvent) => {
    if (evt.key !== 'Delete') return
    if (shouldIgnoreKeyEvent(evt.target)) return
    if (!selectedNode.value && !selectedEdge.value) return
    evt.preventDefault()
    confirmDeleteSelected()
  }

  const openCodeEditor = (key: string, idx: number, target: 'hook' | 'prop' | 'method' = 'hook') => {
    if (!selectedNode.value) return
    editingHook.value = { type: key, index: idx }
    editingTarget.value = target
    if (target === 'hook') {
      editingCode.value = selectedNode.value.properties.hooks?.[key] || ''
    } else if (target === 'method') {
      const methods = Array.isArray(selectedNode.value.properties.methods)
        ? selectedNode.value.properties.methods
        : []
      const method = methods[idx] || methods.find((item: any) => item?.name === key)
      editingCode.value = method?.code || ''
      editorLanguage.value = method?.language || editorLanguage.value || 'java'
    } else {
      editingCode.value = selectedNode.value.properties[key] || ''
    }
    codeEditorVisible.value = true
  }

  const saveCodeEditor = () => {
    if (editingHook.value && selectedNode.value) {
      if (editingTarget.value === 'hook') {
        if (!selectedNode.value.properties.hooks) {
          selectedNode.value.properties.hooks = createDefaultHooks()
        }
        selectedNode.value.properties.hooks[editingHook.value.type] = editingCode.value
      } else if (editingTarget.value === 'method') {
        if (!Array.isArray(selectedNode.value.properties.methods)) {
          selectedNode.value.properties.methods = []
        }
        const methods = selectedNode.value.properties.methods
        const index = editingHook.value.index
        const target = methods[index] || methods.find((item: any) => item?.name === editingHook.value?.type)
        if (target) {
          target.code = editingCode.value
          target.language = editorLanguage.value
        }
      } else {
        selectedNode.value.properties[editingHook.value.type] = editingCode.value
        updateNodeData()
      }
    }
    codeEditorVisible.value = false
  }

  const onFileUploaded = (propName: string, res: any) => {
    const filePath = res?.filePath || res?.path
    if (selectedNode.value && filePath) {
      selectedNode.value.properties[propName] = filePath
      if (propName === 'jsonFile') {
        selectedNode.value.properties.filePath = filePath
        selectedNode.value.properties.dataType = 'json'
      }
      if (propName === 'csvFile') {
        selectedNode.value.properties.filePath = filePath
        selectedNode.value.properties.dataType = 'csv'
      }
      updateNodeData()
      ElMessage.success('上传成功')
    }
  }

  const getUploadUrl = (prop: any) => {
    if (prop?.accept === 'json' || prop?.name === 'jsonFile') {
      return '/api/upload/json'
    }
    if (prop?.accept === 'csv' || prop?.name === 'csvFile') {
      return '/api/upload/excel'
    }
    return '/api/upload/excel'
  }

  const addCondition = () => {
    if (!selectedNode.value) return
    if (!selectedNode.value.properties.conditions) {
      selectedNode.value.properties.conditions = []
    }
    const idx = selectedNode.value.properties.conditions.length + 1
    selectedNode.value.properties.conditions.push({
      field: '',
      operator: '==',
      value: '',
      label: `条件 ${idx}`,
      output: `onCondition_${idx}`
    })
    updateNodeData()
  }

  const removeCondition = (idx: number) => {
    if (!selectedNode.value?.properties?.conditions) return
    selectedNode.value.properties.conditions.splice(idx, 1)
    updateNodeData()
  }
  
  const addGlobalInput = () => {
     if (!selectedNode.value) return
     if (!selectedNode.value.properties.globalInputs) selectedNode.value.properties.globalInputs = []
     selectedNode.value.properties.globalInputs.push('')
  }

  const removeGlobalInput = (index: number) => {
     if (!selectedNode.value?.properties?.globalInputs) return
     selectedNode.value.properties.globalInputs.splice(index, 1)
  }

  const handleNodeClick = (data: any) => {
    selectedEdge.value = null
    selectedNode.value = { ...data }
    
    if (lfInstance.value) {
       cachedAvailableNodes.value = (lfInstance.value.getGraphData() as any).nodes
        .filter((n: any) => n.id !== data.id)
        .map((n: any) => ({
          id: n.id,
          name: n.properties?.name || n.text?.value || n.type
        }))
    }
  }

  const handleEdgeClick = async (data: any) => {
    selectedNode.value = null
    isSyncingEdgePorts.value = true
    selectedEdge.value = {
      id: data.id,
      sourceNodeId: data.sourceNodeId,
      targetNodeId: data.targetNodeId,
      outputPort: data.properties?.outputPort || data.text?.value || 'start',
      inputPort: data.properties?.inputPort || 'onInput'
    }
    await nextTick()
    
    const getOutputs = (nodeId: string) => {
      return getNodeOutputOptions(nodeId)
    }
    
    const getInputs = (nodeId: string) => {
        if (!lfInstance.value) return []
        const node = lfInstance.value.getNodeModelById(nodeId)
        if (!node) return []
        const comp = components.value.find((c) => c.id === node.type)
        return comp?.inputs || [{ name: 'onInput', label: '默认输入' }]
    }

    const outputs = getOutputs(data.sourceNodeId)
    const inputs = getInputs(data.targetNodeId)
    
    cachedEdgeOutputOptions.value = outputs
    cachedEdgeInputOptions.value = inputs
    
    const nextOutput = outputs.find((out: any) => out.name === selectedEdge.value.outputPort)?.name || outputs[0]?.name || 'start'
    const nextInput = inputs.find((inp: any) => inp.name === selectedEdge.value.inputPort)?.name || inputs[0]?.name || ''
    
    edgeOutputPort.value = nextOutput
    edgeInputPort.value = nextInput
    
    await nextTick()
    isSyncingEdgePorts.value = false
  }
  
  const handleEdgeAdd = async (data: any) => {
    if (!lfInstance.value) return
    const edgeModel = lfInstance.value.getEdgeModelById(data.id)
    if (!edgeModel) return
    const sourceNode = lfInstance.value.getNodeModelById(data.sourceNodeId)
    const outputPort = data.sourceAnchorId || edgeModel.sourceAnchorId || ((sourceNode?.type as string) === 'condition_judgment' ? 'output' : 'start')
    const inputPort = data.targetAnchorId || 'onInput'
    
    if ((sourceNode?.type as string) === 'condition_judgment') {
       const graphData = lfInstance.value.getGraphData() as any
       const existingEdge = (graphData.edges || []).find((e: any) => 
         e.id !== data.id && 
         e.sourceNodeId === data.sourceNodeId && 
         (e.properties?.outputPort || e.sourceAnchorId) === outputPort
       )
       if (existingEdge) {
         ElMessage.warning('该条件输出已有连线，每个条件只能连接一条边')
         lfInstance.value.deleteEdge(data.id)
         return
       }
    }
    
    let label = outputPort
    if ((sourceNode?.type as string) === 'condition_judgment') {
       const outputs = getConditionOutputPorts(sourceNode?.properties as Record<string, any>)
       label = outputs.find((item: any) => item.name === outputPort)?.label || outputPort
    } else {
       const outputs = getNodeOutputOptions(data.sourceNodeId)
       label = outputs.find((item: any) => item.name === outputPort)?.label || outputPort
    }
    
    edgeModel.updateText(label)
    edgeModel.setProperties({ outputPort, inputPort })
    
    if (selectedEdge.value?.id === data.id) {
       isSyncingEdgePorts.value = true
       edgeOutputPort.value = outputPort
       edgeInputPort.value = inputPort
       await nextTick()
       isSyncingEdgePorts.value = false
    }
  }

  return {
    selectedNode,
    selectedEdge,
    isDeleteConfirming,
    edgeOutputPort,
    edgeInputPort,
    isSyncingEdgePorts,
    cachedEdgeOutputOptions,
    cachedEdgeInputOptions,
    cachedAvailableNodes,
    codeEditorVisible,
    editingHook,
    editingTarget,
    editingCode,
    editorLanguage,
    showPropertyDrawer,
    availableDataNodes,
    isEdgeFromCondition,
    conditionEdgeLabel,
    hookList,
    closePropertyPanel,
    updateNodeData,
    updateEdgeConfig,
    deleteSelectedElement,
    confirmDeleteSelected,
    onKeydown,
    shouldIgnoreKeyEvent,
    openCodeEditor,
    saveCodeEditor,
    onFileUploaded,
    getUploadUrl,
    addCondition,
    removeCondition,
    addGlobalInput,
    removeGlobalInput,
    handleNodeClick,
    handleEdgeClick,
    handleEdgeAdd,
    isCodeUnique
  }
}
