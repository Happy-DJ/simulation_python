<template>
  <div class="drawer-wrapper">
    <el-drawer
      :model-value="visible"
      @update:model-value="!$event && $emit('close')"
      :title="node ? '节点属性' : '连线属性'"
      direction="rtl"
      size="640px"
      :modal="false"
      :lock-scroll="false"
      :append-to-body="false"
      :with-header="true"
      class="property-drawer"
      modal-class="drawer-no-mask"
    >
      <el-tabs v-model="activeTab" class="property-tabs">
        <el-tab-pane name="basic" label="基础参数">
          <div class="property-content" v-if="node">
            <el-form label-position="top" size="small">
              <el-form-item label="节点ID">
                <el-input :model-value="node.id" disabled />
              </el-form-item>
              <el-form-item label="编码">
                <template #label>
                  <span>编码</span>
                  <el-tooltip content="全局唯一标识，用于组件间引用" placement="top">
                    <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                  </el-tooltip>
                </template>
                <el-input v-model="node.properties.code" placeholder="组件编码" />
              </el-form-item>
              <el-form-item label="名称">
                <el-input v-model="node.properties.name" placeholder="组件名称" />
              </el-form-item>

              <el-divider>组件参数</el-divider>

              <template v-if="node.type === 'aircraft_generator'">
                <el-form-item label="源数据">
                  <el-select v-model="node.properties.dataSource.ref" placeholder="选择数据源">
                    <el-option v-for="n in availableDataNodes" :key="n.id" :label="n.name" :value="n.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="数据处理">
                  <div class="data-process-group">
                    <el-input v-model="node.properties.dataProcess" type="textarea" :rows="3" placeholder="数据处理逻辑..." />
                    <el-button @click="$emit('openCodeEditor', 'dataProcess', 0, 'prop')" class="code-editor-btn">
                      <el-icon><FullScreen /></el-icon>
                    </el-button>
                  </div>
                </el-form-item>
              </template>

              <template v-for="prop in getComponentProps(node.type).filter((p: any) => p.type !== 'component_ref')" :key="prop.name">
                <template v-if="!(node.type === 'aircraft_generator' && (prop.name === 'dataSource' || prop.name === 'dataProcess'))">
                  <template v-if="prop.name === 'globalInputs'">
                    <el-form-item :label="prop.label || '全局输入'">
                      <div v-for="(_input, idx) in node.properties[prop.name] || []" :key="idx" class="global-input-item">
                        <el-input v-model="node.properties[prop.name][idx]" placeholder="输入Key" />
                        <el-button type="danger" link @click="node.properties[prop.name].splice(idx, 1)"
                          ><el-icon><Delete /></el-icon
                        ></el-button>
                      </div>
                      <el-button size="small" class="add-input-btn" @click="(node.properties[prop.name] = node.properties[prop.name] || []).push('')">
                        <el-icon><Plus /></el-icon> 添加输入
                      </el-button>
                    </el-form-item>
                  </template>

                  <template v-else-if="prop.name === 'globalOutput'">
                    <el-form-item :label="prop.label || '全局输出'">
                      <el-input v-model="node.properties[prop.name]" placeholder="输出Key" />
                    </el-form-item>
                  </template>

                  <template v-else>
                    <el-form-item :label="prop.label">
                      <template #label>
                        <span>{{ prop.label }}</span>
                        <el-tooltip v-if="isDynamicParamField(prop)" content="支持 ${flightData.xxx}" placement="top">
                          <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                        </el-tooltip>
                      </template>
                      <template v-if="prop.type === 'string'">
                        <el-input v-model="node.properties[prop.name]" :placeholder="prop.default || ''" />
                      </template>
                      <el-input-number v-else-if="prop.type === 'number'" v-model="node.properties[prop.name]" :controls="false" />
                      <el-select v-else-if="prop.type === 'select'" v-model="node.properties[prop.name]">
                        <el-option v-for="opt in prop.options || []" :key="opt.value" :label="opt.label" :value="opt.value" />
                      </el-select>
                      <template v-else-if="prop.type === 'conditions'">
                        <div class="conditions-editor">
                          <div
                            v-for="(cond, idx) in node.properties[prop.name] || []"
                            :key="idx"
                            class="condition-item"
                            draggable="true"
                            @dragstart="$emit('conditionDragStart', $event, Number(idx))"
                            @dragover.prevent
                            @drop="$emit('conditionDrop', $event, Number(idx))"
                          >
                            <div class="condition-header">
                              <div class="condition-drag-handle">
                                <el-icon><Rank /></el-icon>
                              </div>
                              <span class="condition-index">条件 {{ Number(idx) + 1 }}</span>
                              <el-button type="danger" text size="small" @click="$emit('removeCondition', Number(idx))">
                                <el-icon><Delete /></el-icon>
                              </el-button>
                            </div>
                            <div class="condition-fields">
                              <el-form-item label="字段" size="small">
                                <template #label>
                                  <span>字段</span>
                                  <el-tooltip content="使用 ${flightData.xxx} 引用航班数据字段" placement="top">
                                    <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                                  </el-tooltip>
                                </template>
                                <el-input v-model="cond.field" placeholder="${flightData.status}" />
                              </el-form-item>
                              <el-form-item label="运算符" size="small">
                                <el-select v-model="cond.operator">
                                  <el-option value="==" label="等于 (==)" />
                                  <el-option value="!=" label="不等于 (!=)" />
                                  <el-option value=">" label="大于 (>)" />
                                  <el-option value=">=" label="大于等于 (>=)" />
                                  <el-option value="<" label="小于 (<)" />
                                  <el-option value="<=" label="小于等于 (<=)" />
                                  <el-option value="contains" label="包含" />
                                  <el-option value="startsWith" label="开头是" />
                                  <el-option value="endsWith" label="结尾是" />
                                  <el-option value="regex" label="正则匹配" />
                                </el-select>
                              </el-form-item>
                              <el-form-item label="值" size="small">
                                <el-input v-model="cond.value" placeholder="比较值" />
                              </el-form-item>
                              <el-form-item label="输出标签" size="small">
                                <el-input v-model="cond.label" placeholder="如: 到达" />
                              </el-form-item>
                              <el-form-item label="输出端口名" size="small">
                                <template #label>
                                  <span>输出端口名</span>
                                  <el-tooltip content="必须以 'on' 开头，如 onArrival" placement="top">
                                    <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                                  </el-tooltip>
                                </template>
                                <el-input v-model="cond.output" :placeholder="`onCondition_${Number(idx) + 1}`">
                                  <template #prefix><span class="output-prefix">on</span></template>
                                </el-input>
                                <div class="field-hint">端口名将自动补全 'on' 前缀</div>
                              </el-form-item>
                            </div>
                          </div>
                          <el-button size="small" class="add-condition-btn" @click="$emit('addCondition')">
                            <el-icon><Plus /></el-icon> 添加条件
                          </el-button>
                        </div>
                      </template>
                      <el-select v-else-if="prop.type === 'image_source_ref'" v-model="node.properties[prop.name]">
                        <el-option v-for="img in imageStore.imageSources" :key="img.id" :label="img.name" :value="img.id" />
                      </el-select>
                      <el-upload
                        v-else-if="prop.type === 'file'"
                        :action="getUploadUrl(prop)"
                        :show-file-list="false"
                        :on-success="(res: any) => $emit('fileUploaded', prop.name, res)"
                      >
                        <el-button size="small">{{ node.properties[prop.name] || '上传文件' }}</el-button>
                      </el-upload>
                      <template v-else-if="prop.type === 'json'">
                        <el-input v-model="node.properties[prop.name]" type="textarea" :rows="3" :placeholder="prop.default || '{}'" />
                        <div class="field-hint">JSON 格式，如: {"key": "value"}</div>
                      </template>
                    </el-form-item>
                  </template>
                </template>
              </template>

              <!-- 样式设置 -->
              <el-divider>样式设置</el-divider>
              <div class="style-settings-section">
                <el-form-item label="图标颜色">
                  <el-color-picker v-model="node.properties.iconColor" show-alpha :predefine="predefineColors" color-format="hex" />
                  <span class="color-value">{{ node.properties.iconColor || '默认' }}</span>
                </el-form-item>
                <el-form-item label="背景颜色">
                  <el-color-picker v-model="node.properties.backgroundColor" show-alpha :predefine="predefineColors" color-format="hex" />
                  <span class="color-value">{{ node.properties.backgroundColor || '默认' }}</span>
                </el-form-item>
                <el-form-item label="标题颜色">
                  <el-color-picker v-model="node.properties.titleColor" show-alpha :predefine="predefineColors" color-format="hex" />
                  <span class="color-value">{{ node.properties.titleColor || '默认' }}</span>
                </el-form-item>
                <el-form-item label="标题位置">
                  <el-select v-model="node.properties.titlePosition" placeholder="选择位置">
                    <el-option value="top" label="顶部" />
                    <el-option value="center" label="居中" />
                    <el-option value="bottom" label="底部" />
                  </el-select>
                </el-form-item>
                <el-button class="reset-style-btn" size="small" @click="resetNodeStyles">
                  <el-icon><RefreshLeft /></el-icon>
                  重置为默认
                </el-button>
              </div>
            </el-form>
          </div>
          <div class="property-content" v-else-if="edge">
            <el-form label-position="top" size="small">
              <el-form-item label="源节点"><el-input :model-value="edge.sourceNodeId" disabled /></el-form-item>
              <el-form-item label="目标节点"><el-input :model-value="edge.targetNodeId" disabled /></el-form-item>
              <el-form-item v-if="isEdgeFromCondition" label="执行条件">
                <el-input :value="`${conditionEdgeLabel} (${edgeOutputPort})`" disabled />
              </el-form-item>
              <el-form-item v-else label="执行输出">
                <el-select :model-value="edgeOutputPort" @update:model-value="$emit('update:edgeOutputPort', $event)" @change="$emit('updateEdge')" :disabled="isSyncingEdgePorts">
                  <el-option v-for="out in edgeOutputOptions" :key="out.name" :label="out.label" :value="out.name" />
                </el-select>
              </el-form-item>
            </el-form>
          </div>
        </el-tab-pane>

        <el-tab-pane name="advanced" label="生命周期" v-if="node">
          <div class="property-content">
            <el-form label-position="top" size="small">
              <div class="def-toolbar lifecycle-toolbar">
                <el-select
                  v-model="lifecycleToAdd"
                  class="lifecycle-add-select"
                  size="small"
                  placeholder="选择生命周期"
                >
                  <el-option
                    v-for="item in availableLifecycleOptions"
                    :key="item.key"
                    :label="`${item.name} - ${item.desc}`"
                    :value="item.key"
                  />
                </el-select>
                <el-button
                  type="primary"
                  class="lifecycle-add-btn"
                  :disabled="availableLifecycleOptions.length === 0"
                  @click="addLifecycle"
                >
                  添加生命周期
                </el-button>
              </div>

              <LifecycleHooksPanel
                mode="definitions"
                :hook-list="lifecycleHookList"
                :definitions="lifecycleDefinitions"
                :allow-remove="true"
                :show-code-actions="true"
                :action-icon-only="true"
                @update:definitions="handleLifecycleDefinitionsUpdate"
                @open-code-editor="handleOpenCodeEditor"
              />
            </el-form>
          </div>
        </el-tab-pane>

        <el-tab-pane name="methods" label="方法定义" v-if="node">
          <div class="property-content">
            <el-form label-position="top" size="small">
              <draggable
                v-model="nodeMethods"
                item-key="__key"
                handle=".drag-handle"
                class="def-card-list"
              >
                <template #item="{ element: row, index }">
                  <div class="def-card">
                    <div class="def-card-header">
                      <div class="def-card-actions">
                        <el-button text class="drag-handle" :icon="Rank" />
                        <el-button link type="danger" :icon="Delete" @click="removeMethod(index)" />
                      </div>
                    </div>

                    <div class="def-card-body">
                      <el-row :gutter="12">
                        <el-col :span="6">
                          <el-form-item label="标识(Name)">
                            <el-input v-model="row.name" />
                          </el-form-item>
                        </el-col>
                        <el-col :span="6">
                          <el-form-item label="显示名(Label)">
                            <el-input v-model="row.label" />
                          </el-form-item>
                        </el-col>
                        <el-col :span="6">
                          <el-form-item label="返回类型">
                            <el-select v-model="row.returnType" size="small">
                              <el-option label="void" value="void" />
                              <el-option label="string" value="string" />
                              <el-option label="number" value="number" />
                              <el-option label="boolean" value="boolean" />
                              <el-option label="object" value="object" />
                              <el-option label="array" value="array" />
                              <el-option label="any" value="any" />
                            </el-select>
                          </el-form-item>
                        </el-col>
                        <el-col :span="6">
                          <el-form-item label="语言">
                            <el-select v-model="row.language" size="small">
                              <el-option label="Java" value="java" />
                              <el-option label="Python" value="python" />
                              <el-option label="JavaScript" value="javascript" />
                            </el-select>
                          </el-form-item>
                        </el-col>
                      </el-row>

                      <el-row :gutter="12">
                        <el-col :span="24">
                          <el-form-item label="参数(JSON)">
                            <el-input
                              v-model="row.paramsStr"
                              type="textarea"
                              :rows="3"
                              placeholder='[{"name":"id","type":"string","required":true}]'
                              @change="updateMethodParams(row)"
                            />
                          </el-form-item>
                        </el-col>
                      </el-row>

                      <el-row :gutter="12">
                        <el-col :span="24">
                          <el-form-item label="代码">
                            <el-input v-model="row.code" type="textarea" :rows="4" placeholder="方法代码" />
                            <div class="inline-actions">
                              <el-button size="small" @click="openMethodCodeEditor(index)">全屏编辑</el-button>
                            </div>
                          </el-form-item>
                        </el-col>
                      </el-row>
                    </div>
                  </div>
                </template>
              </draggable>
              <div class="def-toolbar method-add-toolbar">
                <el-button size="small" type="primary" :icon="Plus" class="method-add-btn" @click="addMethod">添加方法</el-button>
              </div>
            </el-form>
          </div>
        </el-tab-pane>
      </el-tabs>

      <div class="drawer-footer">
        <el-button type="danger" plain @click="$emit('delete')" class="drawer-delete-btn">
          <el-icon class="mr-1"><Delete /></el-icon> 删除
        </el-button>
        <el-button @click="$emit('close')">关闭</el-button>
        <el-button type="primary" @click="$emit('updateNode')">应用更改</el-button>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { InfoFilled, Delete, Plus, Rank, FullScreen, RefreshLeft } from '@element-plus/icons-vue'
import { useImageSourceStore } from '@/stores/imageSource'
import LifecycleHooksPanel from '@/components/scenario/LifecycleHooksPanel.vue'
import { LIFECYCLE_CATALOG, type LifecycleKey } from '@/utils/lifecycleCatalog'
import draggable from 'vuedraggable'
import type { ComponentMethodDef } from '@/types'

const props = defineProps<{
  visible: boolean
  node: any
  edge: any
  edgeOutputPort: string
  edgeOutputOptions: any[]
  availableDataNodes: any[]
  components: any[]
  isSyncingEdgePorts: boolean
  isEdgeFromCondition: boolean
  conditionEdgeLabel: string
  hookList: any[]
}>()

const emit = defineEmits<{
  (e: 'update:edgeOutputPort', val: string): void
  (e: 'updateNode'): void
  (e: 'updateEdge'): void
  (e: 'delete'): void
  (e: 'close'): void
  (e: 'openCodeEditor', key: string, idx: number, target: 'hook' | 'prop' | 'method'): void
  (e: 'addCondition'): void
  (e: 'removeCondition', idx: number): void
  (e: 'conditionDragStart', evt: DragEvent, idx: number): void
  (e: 'conditionDrop', evt: DragEvent, idx: number): void
  (e: 'fileUploaded', key: string, res: any): void
}>()

const activeTab = ref('basic')
const imageStore = useImageSourceStore()

type LifecycleDef = {
  key: LifecycleKey
  label: string
  enabled: boolean
  description: string
  code: string
  __key: string
}

const toLifecycleDef = (item: {
  key: LifecycleKey
  label?: string
  enabled?: boolean
  description?: string
  code?: string
  __key?: string
}): LifecycleDef => {
  const meta = lifecycleCatalogMap.get(item.key)
  return {
    key: item.key,
    label: item.label || meta?.name || item.key,
    enabled: item.enabled ?? true,
    description: item.description ?? meta?.desc ?? '',
    code: item.code || '',
    __key: item.__key || crypto.randomUUID()
  }
}

type MethodEditorDef = ComponentMethodDef & { paramsStr?: string; __key?: string }

const lifecycleHookList = LIFECYCLE_CATALOG.map(item => ({
  key: item.key,
  name: item.name,
  label: item.name,
  desc: item.desc
}))

const lifecycleCatalogMap = new Map(lifecycleHookList.map(item => [item.key, item]))

const ensureNodeLifecycleDefinitions = (): LifecycleDef[] => {
  if (!props.node?.properties) return []

  if (!Array.isArray(props.node.properties.lifecycle)) {
    const hooks = props.node.properties.hooks || {}
    const derived = Object.entries(hooks)
      .filter(([, code]) => typeof code === 'string' && code.trim().length > 0)
      .map(([key, code]) => {
        if (!lifecycleCatalogMap.has(key as LifecycleKey)) return null
        return toLifecycleDef({
          key: key as LifecycleKey,
          code: code as string
        })
      })
      .filter((item): item is LifecycleDef => item !== null)
    props.node.properties.lifecycle = derived
  }

  const lifecycle = props.node.properties.lifecycle as Array<Partial<LifecycleDef> & { key: LifecycleKey }>
  const normalized = lifecycle
    .filter(item => lifecycleCatalogMap.has(item.key))
    .map(item => {
      const hookCode = props.node.properties.hooks?.[item.key]
      return toLifecycleDef({
        key: item.key,
        label: item.label,
        enabled: item.enabled,
        description: item.description,
        code: item.code ?? hookCode,
        __key: item.__key
      })
    })

  props.node.properties.lifecycle = normalized
  return normalized
}

const lifecycleDefinitions = computed<LifecycleDef[]>({
  get: () => ensureNodeLifecycleDefinitions(),
  set: (val) => {
    if (!props.node?.properties) return
    const next = val.map(item => toLifecycleDef(item))

    props.node.properties.lifecycle = next

    const hooks: Record<string, string> = { ...(props.node.properties.hooks || {}) }
    const activeKeys = new Set(next.map(item => item.key))

    Object.keys(hooks).forEach((key) => {
      if (!activeKeys.has(key as LifecycleKey)) delete hooks[key]
    })

    next.forEach((item) => {
      hooks[item.key] = item.code
    })

    props.node.properties.hooks = hooks
  }
})

const lifecycleToAdd = ref<LifecycleKey | ''>('')

const availableLifecycleOptions = computed(() => {
  const used = new Set(lifecycleDefinitions.value.map(item => item.key))
  return lifecycleHookList.filter(item => !used.has(item.key))
})

watch(availableLifecycleOptions, (options) => {
  if (!options.length) {
    lifecycleToAdd.value = ''
    return
  }
  if (!lifecycleToAdd.value || !options.some(item => item.key === lifecycleToAdd.value)) {
    lifecycleToAdd.value = options[0].key
  }
}, { immediate: true })

const handleLifecycleDefinitionsUpdate = (definitions: Array<{ key: string; code?: string }>) => {
  const existed = new Map(lifecycleDefinitions.value.map(item => [item.key, item]))

  const next: LifecycleDef[] = []
  definitions.forEach((item) => {
    if (!lifecycleCatalogMap.has(item.key as LifecycleKey)) return
    const key = item.key as LifecycleKey
    const prev = existed.get(key)
    next.push(toLifecycleDef({
      key,
      label: prev?.label,
      enabled: true,
      description: prev?.description,
      code: item.code ?? prev?.code,
      __key: prev?.__key
    }))
  })

  lifecycleDefinitions.value = next
}

const addLifecycle = () => {
  const selectedKey = lifecycleToAdd.value || availableLifecycleOptions.value[0]?.key
  if (!selectedKey) return
  if (lifecycleDefinitions.value.some(item => item.key === selectedKey)) return

  lifecycleDefinitions.value = [
    ...lifecycleDefinitions.value,
    toLifecycleDef({ key: selectedKey })
  ]
  lifecycleToAdd.value = ''
}

const ensureNodeMethods = (): MethodEditorDef[] => {
  if (!props.node?.properties) return []
  if (!Array.isArray(props.node.properties.methods)) {
    props.node.properties.methods = []
  }

  const methods = props.node.properties.methods as MethodEditorDef[]
  methods.forEach((item) => {
    if (!item.__key) item.__key = crypto.randomUUID()
    if (!Array.isArray(item.params)) item.params = []
    if (typeof item.paramsStr !== 'string') item.paramsStr = JSON.stringify(item.params || [])
    if (!item.returnType) item.returnType = 'void'
    if (!item.language) item.language = 'java'
  })
  return methods
}

const nodeMethods = computed<MethodEditorDef[]>({
  get: () => ensureNodeMethods(),
  set: (val) => {
    if (!props.node?.properties) return
    props.node.properties.methods = val
  }
})

const addMethod = () => {
  nodeMethods.value = [
    ...nodeMethods.value,
    {
      __key: crypto.randomUUID(),
      name: '',
      label: '',
      returnType: 'void',
      language: 'java',
      params: [],
      paramsStr: '[]',
      code: ''
    }
  ]
}

const removeMethod = (idx: number) => {
  const next = [...nodeMethods.value]
  next.splice(idx, 1)
  nodeMethods.value = next
}

const updateMethodParams = (row: MethodEditorDef) => {
  try {
    row.params = JSON.parse(row.paramsStr || '[]')
  } catch {
    // ignore invalid JSON until user fixes it
  }
}

const openMethodCodeEditor = (index: number) => {
  const method = nodeMethods.value[index]
  if (!method) return
  emit('openCodeEditor', method.name || `method_${index + 1}`, index, 'method')
}

watch(() => props.node?.id, () => {
  ensureNodeLifecycleDefinitions()
  ensureNodeMethods()
})

// 预定义颜色供快速选择
const predefineColors = [
  '#1890ff',
  '#52c41a',
  '#faad14',
  '#f5222d',
  '#722ed1',
  '#13c2c2',
  '#eb2f96',
  '#fa8c16',
  '#a0d911',
  '#2f54eb',
  '#ffffff',
  '#f0f0f0',
  '#d9d9d9',
  '#bfbfbf',
  '#8c8c8c',
  '#595959',
  '#434343',
  '#262626',
  '#1f1f1f',
  '#141414'
]

// 重置节点样式为默认值
const resetNodeStyles = () => {
  if (props.node?.properties) {
    props.node.properties.iconColor = ''
    props.node.properties.backgroundColor = ''
    props.node.properties.titleColor = ''
    props.node.properties.titlePosition = 'bottom'
  }
}

const getComponentProps = (type: string) => {
  const comp = props.components.find((c) => c.id === type)
  return comp?.properties || []
}

const isDynamicParamField = (prop: any) => {
  return (
    ['positionParam', 'targetParam', 'matchField', 'dataProcess'].includes(prop.name) ||
    prop.description?.includes('${flightData.') ||
    prop.description?.includes('${baseData.') ||
    prop.description?.includes('${input.')
  )
}

const handleOpenCodeEditor = (key: string, idx: number, target: 'hook' | 'prop' | 'method') => {
  emit('openCodeEditor', key, idx, target)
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
</script>

<style scoped lang="scss">
.drawer-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 2000;
}

:deep(.property-drawer) {
  background: var(--panel-bg-color) !important;
  border-left: 1px solid var(--border-color) !important;
}

:deep(.el-drawer__header) {
  margin-bottom: 0;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
}

:deep(.el-drawer__body) {
  padding: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.property-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

:deep(.el-tabs__header) {
  margin: 0;
  padding: 0 16px;
  background: var(--panel-bg-color);
}

:deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

.property-content {
  padding: 16px;
}

.drawer-footer {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-top: 1px solid var(--border-color);
  background: var(--panel-bg-color);
}

.drawer-footer .el-button {
  flex: 1;
}

.drawer-footer .drawer-delete-btn {
  flex: 0 0 auto;
  margin-right: auto;
}

  .def-toolbar {
    margin-bottom: 12px;
  }

  .method-add-toolbar {
    margin-top: 14px;
  }

  .method-add-btn {
    display: block;
    width: 100%;
  }

  .lifecycle-toolbar {
    display: flex;
    flex-direction: row;
    gap: 8px;
    align-items: center;
  }

  .lifecycle-add-select {
    flex: 1;
    min-width: 0;
  }

  .lifecycle-add-btn {
    flex-shrink: 0;
  }

  .def-card-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .def-card {
    background: var(--card-bg);
    border: 1px solid var(--border-color);
    border-radius: 8px;
    padding: 12px;
  }

  .def-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
  }

  .def-card-title {
    font-weight: 600;
    color: var(--text-color);
  }

  .def-card-actions {
    display: flex;
    gap: 6px;
    align-items: center;
  }

  .drag-handle {
    cursor: grab;
    color: var(--text-color-secondary);
  }

  .drag-handle:active {
    cursor: grabbing;
  }

  .inline-actions {
    display: flex;
    justify-content: flex-end;
    margin-top: 8px;
  }

.hooks-section {
  margin-top: 12px;
}

.hook-group {
  margin-bottom: 16px;
  background: var(--card-bg);
  padding: 12px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
}

.hook-label {
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-bottom: 10px;
  letter-spacing: 0.5px;
  font-weight: 600;
  display: flex;
  gap: 4px;
}

.hook-title {
  color: var(--text-color);
  font-weight: 600;
}

.hook-desc {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.hook-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.hook-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.conditions-editor {
  width: 100%;
}

.condition-item {
  background: var(--card-bg, rgba(30, 41, 59, 0.6));
  border: 1px solid var(--border-color, #334155);
  border-radius: 6px;
  margin-bottom: 12px;
  overflow: hidden;
  transition: border-color 0.2s;
}

.condition-item:hover {
  border-color: var(--primary-color, #1890ff);
}

.condition-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: rgba(24, 144, 255, 0.08);
  border-bottom: 1px solid var(--border-color, #334155);
}

.condition-drag-handle {
  cursor: grab;
  color: var(--text-color-secondary, #94a3b8);
  display: flex;
  align-items: center;
  transition: color 0.2s;
}

.condition-drag-handle:hover {
  color: var(--primary-color, #1890ff);
}

.condition-index {
  flex: 1;
  font-size: 12px;
  font-weight: 600;
  color: var(--primary-color, #1890ff);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.condition-fields {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.condition-fields .el-form-item {
  margin-bottom: 8px;
}

.condition-fields .el-form-item:last-child {
  margin-bottom: 0;
}

.condition-fields :deep(.el-form-item__label) {
  font-size: 11px;
  color: var(--text-color-secondary, #94a3b8);
  padding-bottom: 2px;
}

.add-condition-btn {
  width: 100%;
  border-style: dashed;
  color: var(--text-color-secondary, #94a3b8);
  transition: all 0.2s;
}

.add-condition-btn:hover {
  color: var(--primary-color, #1890ff);
  border-color: var(--primary-color, #1890ff);
  background: rgba(24, 144, 255, 0.08);
}

.output-prefix {
  font-size: 11px;
  color: var(--primary-color, #1890ff);
  font-weight: 500;
  opacity: 0.7;
}

.field-hint {
  font-size: 10px;
  color: var(--text-color-secondary, #94a3b8);
  margin-top: 4px;
  opacity: 0.8;
}

.ml-1 {
  margin-left: 4px;
}

.text-primary {
  color: var(--primary-color);
}

.cursor-help {
  cursor: help;
}

.drawer-wrapper :deep(.el-overlay) {
  position: absolute;
  background-color: transparent !important;
  pointer-events: none !important;
}

.drawer-wrapper :deep(.el-drawer) {
  pointer-events: auto;
}

:deep(.drawer-no-mask) {
  pointer-events: none !important;
  background: transparent !important;
}

.data-process-group {
  display: flex;
  gap: 8px;
  width: 100%;
}

.code-editor-btn {
  padding: 8px;
}

.global-input-item {
  display: flex;
  gap: 4px;
  margin-bottom: 4px;
}

.add-input-btn {
  width: 100%;
}

// 样式设置区域
.style-settings-section {
  background: var(--card-bg, rgba(30, 41, 59, 0.4));
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
  border: 1px solid var(--border-color, #334155);

  .el-form-item {
    margin-bottom: 16px;
    display: flex;
    align-items: center;

    :deep(.el-form-item__label) {
      flex: 0 0 80px;
      padding-right: 12px;
      font-size: 13px;
      color: var(--text-color-secondary, #94a3b8);
    }

    :deep(.el-form-item__content) {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 12px;
    }
  }

  .color-value {
    font-size: 12px;
    color: var(--text-color-secondary, #94a3b8);
    font-family: 'SF Mono', 'Monaco', 'Inconsolata', monospace;
    min-width: 70px;
  }

  :deep(.el-color-picker__trigger) {
    width: 36px;
    height: 36px;
    border-radius: 6px;
    border: 2px solid var(--border-color, #334155);
    transition: all 0.2s ease;

    &:hover {
      border-color: var(--primary-color, #1890ff);
      transform: scale(1.05);
    }
  }

  :deep(.el-color-picker__color) {
    border-radius: 4px;
  }

  :deep(.el-color-picker__color-inner) {
    border-radius: 3px;
  }

  :deep(.el-select) {
    width: 100%;
  }
}

.reset-style-btn {
  width: 100%;
  margin-top: 8px;
  border-style: dashed;
  color: var(--text-color-secondary, #94a3b8);
  background: transparent;
  transition: all 0.2s ease;

  &:hover {
    color: var(--warning-color, #faad14);
    border-color: var(--warning-color, #faad14);
    background: rgba(250, 173, 20, 0.08);
  }

  .el-icon {
    margin-right: 4px;
  }
}
</style>
