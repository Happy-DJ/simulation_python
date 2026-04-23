<template>
  <div class="component-editor">
    <div class="editor-header">
      <h2>{{ isEdit ? '编辑组件' : '新建组件' }}</h2>
      <div class="actions">
        <el-button @click="$emit('cancel')">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">保存</el-button>
      </div>
    </div>

    <div class="editor-content">
      <el-tabs v-model="activeTab" class="main-tabs">
        <el-tab-pane label="基本信息" name="basic">
          <el-form :model="form" label-width="100px" class="basic-form">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="名称" required>
                  <el-input v-model="form.name" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="代码" required>
                  <el-input v-model="form.code" placeholder="唯一标识" :disabled="isEdit" />
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item label="描述">
              <el-input v-model="form.description" type="textarea" :rows="2" />
            </el-form-item>

            <el-divider content-position="left">外观设置</el-divider>

            <el-row :gutter="20">
              <el-col :span="8">
                <el-form-item label="图标">
                  <el-popover placement="bottom" :width="300" trigger="click" :teleported="false" @show="scrollToSelectedIcon">
                    <template #reference>
                      <el-button class="icon-btn">
                        <el-icon v-if="form.icon" class="mr-2">
                          <component :is="getIcon(form.icon)" />
                        </el-icon>
                        {{ form.icon || '选择图标' }}
                      </el-button>
                    </template>
                    <div ref="iconGridRef" class="icon-grid">
                      <div 
                        v-for="icon in presetIcons" 
                        :key="icon" 
                        class="icon-item"
                        :class="{ active: form.icon === icon }"
                        :data-icon="icon"
                        @click="form.icon = icon"
                      >
                        <component :is="getIcon(icon)" />
                      </div>
                    </div>
                  </el-popover>
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="图标颜色">
                  <el-color-picker v-model="form.iconColor" show-alpha />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="背景颜色">
                  <el-color-picker v-model="form.backgroundColor" show-alpha />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row :gutter="20">
              <el-col :span="8">
                <el-form-item label="标题颜色">
                  <el-color-picker v-model="form.titleColor" show-alpha />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="标题位置">
                  <el-select v-model="form.titlePosition">
                    <el-option label="顶部" value="top" />
                    <el-option label="居中" value="center" />
                    <el-option label="底部" value="bottom" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-divider content-position="left">分类与作用域</el-divider>

            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="所属分类">
                  <el-tree-select
                    v-model="form.categoryId"
                    :data="selectableCategoryTree"
                    :props="{ value: 'id', label: 'name', children: 'children', disabled: 'disabled' }"
                    value-key="id"
                    check-strictly
                    :render-after-expand="false"
                    placeholder="选择分类"
                    class="category-tree-select"
                  >
                    <template #default="{ data }">
                      <div class="tree-select-node">
                        <el-icon v-if="data.icon" :style="{ color: data.iconColor || 'inherit' }" class="tree-select-icon">
                          <component :is="getIcon(data.icon)" />
                        </el-icon>
                        <span class="tree-select-label">{{ data.name }}</span>
                        <span v-if="data.componentCount !== undefined" class="tree-select-count">({{ data.componentCount }})</span>
                      </div>
                    </template>
                  </el-tree-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="作用域" v-if="store.currentType === 'scenario'">
                  <el-select v-model="form.scope">
                    <el-option label="初始化阶段" value="init" />
                    <el-option label="推演阶段" value="sim" />
                    <el-option label="通用" value="common" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            
            <el-form-item label="变更摘要" v-if="isEdit">
              <el-input
                v-model="changeSummary"
                type="textarea"
                :rows="3"
                placeholder="描述本次修改的内容（将生成新版本）"
              />
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="属性定义" name="properties">
          <draggable
            v-model="form.definition.properties"
            item-key="__key"
            handle=".drag-handle"
            class="def-card-list"
          >
            <template #item="{ element: row, index }">
              <div class="def-card">
                <div class="def-card-header">
                  <div class="def-card-actions">
                    <el-button text class="drag-handle" :icon="Rank" />
                    <el-button link type="danger" :icon="Delete" @click="removeProperty(index)" />
                  </div>
                </div>
                <div v-if="row.formType === 'divider'" class="def-card-body">
                  <el-divider :content-position="row.contentPosition || 'center'" :border-style="row.borderStyle || 'solid'">{{ row.label || '' }}</el-divider>
                  <el-row :gutter="12">
                    <el-col :span="8">
                      <el-form-item label="内容" label-width="80px">
                        <el-input v-model="row.label" placeholder="分割线文字" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="位置" label-width="80px">
                        <el-select v-model="row.contentPosition">
                          <el-option label="左" value="left" />
                          <el-option label="居中" value="center" />
                          <el-option label="右" value="right" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="线型" label-width="80px">
                        <el-select v-model="row.borderStyle">
                          <el-option label="实线" value="solid" />
                          <el-option label="虚线" value="dashed" />
                          <el-option label="点线" value="dotted" />
                          <el-option label="双线" value="double" />
                          <el-option label="无" value="none" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
                <div v-else class="def-card-body">
                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="标识(Name)" label-width="110px">
                        <el-input v-model="row.name" placeholder="propName" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="显示名(Label)" label-width="110px">
                        <el-input v-model="row.label" placeholder="显示名称" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="表单类型" label-width="110px">
                        <el-select v-model="row.formType" size="small" @change="handleFormTypeChange(row)">
                          <el-option
                            v-for="option in formTypeOptions"
                            :key="option.value"
                            :label="option.label"
                            :value="option.value"
                          />
                        </el-select>
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="默认值" label-width="110px">
                        <el-input v-model="row.default" placeholder="默认值" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="必填" label-width="110px">
                        <el-switch v-model="row.required" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="禁用" label-width="110px">
                        <el-switch v-model="row.disabled" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="描述" label-width="110px">
                        <el-input v-model="row.description" placeholder="属性说明" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="FormProps(JSON)" label-width="110px">
                        <el-input
                          v-model="row.formPropsText"
                          type="textarea"
                          :rows="2"
                          placeholder='{"clearable": true}'
                          @change="updateFormProps(row)"
                        />
                        <div v-if="row.formPropsError" class="error-text">{{ row.formPropsError }}</div>
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12" v-if="row.formType === 'upload'">
                    <el-col :span="12">
                      <el-form-item label="上传后缀" label-width="110px">
                        <el-input v-model="row.uploadAcceptText" placeholder=".png,.jpg" @change="updateUploadAccept(row)" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="多文件" label-width="110px">
                        <el-switch v-model="row.uploadConfig.multiple" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12" v-if="row.formType === 'upload'">
                    <el-col :span="12">
                      <el-form-item label="数量限制" label-width="110px">
                        <el-input-number v-model="row.uploadConfig.limit" :min="1" controls-position="right" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12" v-if="['select','radio','checkbox'].includes(row.formType || '')">
                    <el-col :span="12">
                      <el-form-item label="keyField" label-width="110px">
                        <el-input v-model="row.optionConfig.keyField" placeholder="key" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="valueField" label-width="110px">
                        <el-input v-model="row.optionConfig.valueField" placeholder="value" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12" v-if="['select','radio','checkbox'].includes(row.formType || '')">
                    <el-col :span="12">
                      <el-form-item label="labelField" label-width="110px">
                        <el-input v-model="row.optionConfig.labelField" placeholder="label" />
                      </el-form-item>
                    </el-col>
                  </el-row>

                  <el-row :gutter="12" v-if="['select','radio','checkbox'].includes(row.formType || '')">
                    <el-col :span="24">
                      <el-form-item label="选项(JSON)" label-width="110px">
                        <el-input
                          v-model="row.optionsText"
                          type="textarea"
                          :rows="3"
                          placeholder='[{"key":"k1","value":"v1","label":"标签1"}]'
                          @change="updateOptions(row)"
                        />
                        <div class="inline-actions">
                          <el-button size="small" @click="formatOptions(row)">格式化</el-button>
                        </div>
                        <div v-if="row.optionsError" class="error-text">{{ row.optionsError }}</div>
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
              </div>
            </template>
          </draggable>
          <div class="def-toolbar property-add-toolbar">
            <el-button size="small" type="primary" :icon="Plus" class="property-add-btn" @click="addProperty">添加属性</el-button>
            <el-button size="small" :icon="Plus" class="property-add-btn" @click="addDivider">添加分割线</el-button>
          </div>
        </el-tab-pane>

        <el-tab-pane v-if="store.currentType === 'scenario'" label="生命周期" name="lifecycle">
          <div class="def-toolbar lifecycle-toolbar">
            <el-select
              v-model="lifecycleToAdd"
              placeholder="选择生命周期项"
              :disabled="availableLifecycleOptions.length === 0"
              class="lifecycle-add-select"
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
            :hook-list="lifecycleDefinitionOptions"
            :definitions="form.definition.lifecycle"
            :allow-remove="true"
            :show-code-actions="true"
            :action-icon-only="true"
            @update:definitions="updateLifecycleDefinitions"
            @open-code-editor="openLifecycleCodeEditor"
          />
        </el-tab-pane>

        <el-tab-pane v-if="store.currentType === 'scenario'" label="方法定义" name="methods">
          <draggable
            v-model="form.definition.methods"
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
                          @change="updateParams(row)"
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
        </el-tab-pane>
      </el-tabs>

      <ScenarioCodeEditor
        v-model:visible="lifecycleEditor.visible"
        v-model:code="lifecycleEditor.code"
        v-model:language="lifecycleEditor.language"
        :hook="{ type: 'update', index: lifecycleEditor.index }"
        target="hook"
        :hook-list="[{ key: 'update', label: '生命周期代码' }]"
        @save="saveLifecycleCodeEditor"
      />

      <ScenarioCodeEditor
        v-model:visible="methodEditor.visible"
        v-model:code="methodEditor.code"
        v-model:language="methodEditor.language"
        :hook="{ type: 'update', index: methodEditor.index }"
        target="hook"
        :hook-list="[{ key: 'update', label: '方法代码' }]"
        @save="saveMethodCodeEditor"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, nextTick, defineAsyncComponent } from 'vue'
import { useComponentStore } from '@/stores/component'
import { useResourceComponentStore } from '@/stores/resourceComponent'
import { useSimulationComponentStore } from '@/stores/simulationComponent'
import { Plus, Delete, Rank } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import * as LucideIcons from 'lucide-vue-next'
import type {
  ComponentItem,
  ComponentDefinition,
  ComponentMethodDef,
  ComponentPropertyDef,
  ComponentLifecycleDef,
  ComponentFormType,
  ComponentInputDef,
  ComponentOutputDef,
  VueIconComponent,
  ComponentCategory
} from '@/types'
import draggable from 'vuedraggable'
const ScenarioCodeEditor = defineAsyncComponent(
  () => import('@/views/scenario/ScenarioCodeEditor.vue')
)
import LifecycleHooksPanel from '@/components/scenario/LifecycleHooksPanel.vue'
import { LIFECYCLE_CATALOG, type LifecycleKey as CatalogLifecycleKey } from '@/utils/lifecycleCatalog'
import { generateUUID } from '@/utils/uuid'

const props = defineProps<{ initialData?: ComponentItem | null }>()
const emit = defineEmits(['cancel', 'saved'])
const store = useComponentStore()
const resourceStore = useResourceComponentStore()
const simulationStore = useSimulationComponentStore()

// 根据组件类型获取对应的 store
const getTypedStore = (type: 'image_source' | 'scenario') => {
  return type === 'image_source' ? resourceStore : simulationStore
}

const activeTab = ref('basic')
const iconGridRef = ref<HTMLElement | null>(null)
const saving = ref(false)
const changeSummary = ref('')
const isEdit = computed(() => !!props.initialData)
const methodEditor = reactive<{
  visible: boolean
  index: number
  code: string
  language: NonNullable<ComponentMethodDef['language']>
}>({
  visible: false,
  index: -1,
  code: '',
  language: 'java'
})
const lifecycleEditor = reactive<{
  visible: boolean
  index: number
  code: string
  language: NonNullable<ComponentMethodDef['language']>
}>({
  visible: false,
  index: -1,
  code: '',
  language: 'java'
})

type MethodEditorDef = ComponentMethodDef & { paramsStr?: string; __key?: string }
type PropertyEditorDef = ComponentPropertyDef & {
  optionsText?: string
  optionsError?: string
  formPropsText?: string
  formPropsError?: string
  uploadAcceptText?: string
  __key?: string
}
type LifecycleEditorDef = ComponentLifecycleDef & { __key?: string }
type LifecycleKey = CatalogLifecycleKey

interface ComponentDefinitionEditor {
  properties: PropertyEditorDef[]
  lifecycle: LifecycleEditorDef[]
  methods: MethodEditorDef[]
  inputs?: ComponentInputDef[]
  outputs?: ComponentOutputDef[]
}

const formTypeOptions: Array<{ value: ComponentFormType; label: string }> = [
  { value: 'input', label: '输入框' },
  { value: 'textarea', label: '多行文本' },
  { value: 'input-number', label: '数字输入' },
  { value: 'switch', label: '开关' },
  { value: 'select', label: '下拉选择' },
  { value: 'radio', label: '单选组' },
  { value: 'checkbox', label: '多选组' },
  { value: 'upload', label: '上传' },
  { value: 'json-editor', label: 'JSON编辑器' },
  { value: 'component-ref', label: '组件引用' },
  { value: 'image-source-ref', label: '图源引用' },
  { value: 'conditions', label: '条件配置' },
  { value: 'divider', label: '分割线' }
]

const legacyToFormType: Record<string, ComponentFormType> = {
  string: 'input',
  number: 'input-number',
  boolean: 'switch',
  select: 'select',
  radio: 'radio',
  checkbox: 'checkbox',
  file: 'upload',
  json: 'json-editor',
  component_ref: 'component-ref',
  image_source_ref: 'image-source-ref',
  conditions: 'conditions',
  divider: 'divider'
}

const formTypeToLegacy: Record<ComponentFormType, string> = {
  input: 'string',
  textarea: 'string',
  'input-number': 'number',
  switch: 'boolean',
  select: 'select',
  radio: 'radio',
  checkbox: 'checkbox',
  upload: 'file',
  'json-editor': 'json',
  'component-ref': 'component_ref',
  'image-source-ref': 'image_source_ref',
  conditions: 'conditions',
  divider: 'divider'
}

const lifecycleCatalogList = LIFECYCLE_CATALOG
const lifecycleCatalogMap = new Map(lifecycleCatalogList.map(item => [item.key, item]))

const normalizeLifecycle = (
  lifecycle?: ComponentLifecycleDef[],
  outputs?: ComponentOutputDef[]
): LifecycleEditorDef[] => {
  const sourceKeys: LifecycleKey[] = []
  const lifecycleCodeMap = new Map<LifecycleKey, string>()

  if (Array.isArray(lifecycle) && lifecycle.length > 0) {
    lifecycle.forEach(item => {
      if (!item?.key) return
      if (!lifecycleCatalogMap.has(item.key as LifecycleKey)) return
      if (item.enabled === false) return
      const key = item.key as LifecycleKey
      if (!sourceKeys.includes(key)) sourceKeys.push(key)
      lifecycleCodeMap.set(key, item.code || '')
    })
  } else if (Array.isArray(outputs) && outputs.length > 0) {
    outputs.forEach(item => {
      if (!item?.name) return
      if (!lifecycleCatalogMap.has(item.name as LifecycleKey)) return
      const key = item.name as LifecycleKey
      if (!sourceKeys.includes(key)) sourceKeys.push(key)
    })
  }

  return sourceKeys.map((key) => {
    const meta = lifecycleCatalogMap.get(key)
    return {
      key,
      label: meta?.name || key,
      enabled: true,
      description: meta?.desc || '',
      code: lifecycleCodeMap.get(key) || '',
      __key: generateUUID()
    }
  })
}


const normalizePropertyEditor = (property: ComponentPropertyDef): PropertyEditorDef => {
  const formType = property.formType || (property.type ? legacyToFormType[property.type] : 'input') || 'input'
  const uploadAccept = property.uploadConfig?.accept || (property.accept ? property.accept.split(',').map(i => i.trim()).filter(Boolean) : [])

  return {
    ...property,
    type: property.type || formTypeToLegacy[formType],
    formType,
    required: property.required ?? false,
    disabled: property.disabled ?? false,
    options: Array.isArray(property.options) ? property.options : [],
    optionsText: JSON.stringify(Array.isArray(property.options) ? property.options : [], null, 2),
    optionsError: '',
    formProps: property.formProps || {},
    formPropsText: JSON.stringify(property.formProps || {}, null, 2),
    formPropsError: '',
    uploadConfig: {
      accept: uploadAccept,
      multiple: property.uploadConfig?.multiple ?? false,
      limit: property.uploadConfig?.limit ?? 1
    },
    uploadAcceptText: uploadAccept.join(','),
    layout: {
      groupKey: property.layout?.groupKey || '',
      groupTitle: property.layout?.groupTitle || '',
      span: property.layout?.span ?? 24,
      row: property.layout?.row ?? 0,
      inline: property.layout?.inline ?? false
    },
    optionConfig: {
      keyField: property.optionConfig?.keyField || 'key',
      valueField: property.optionConfig?.valueField || 'value',
      labelField: property.optionConfig?.labelField || 'label'
    },
    __key: generateUUID()
  }
}

const form = reactive({
  id: '',
  name: '',
  code: '',
  description: '',
  icon: 'Box',
  iconColor: '#ffffff',
  backgroundColor: '',
  titleColor: '#ffffff',
  titlePosition: 'bottom' as 'top' | 'center' | 'bottom',
  categoryId: null as string | null,
  scope: 'common' as string,
  type: 'scenario' as 'image_source' | 'scenario',
  definition: {
    properties: [],
    lifecycle: [],
    methods: [],
    inputs: [],
    outputs: []
  } as ComponentDefinitionEditor
})

const selectableCategoryTree = computed(() => {
  const markDisabled = (nodes: ComponentCategory[]): (ComponentCategory & { disabled?: boolean })[] => {
    return nodes.map(node => ({
      ...node,
      disabled: !!(node.children && node.children.length > 0),
      children: node.children ? markDisabled(node.children) : []
    }))
  }
  return markDisabled(store.categoryTree)
})

const presetIcons = [
  'Box', 'Circle', 'Triangle', 'Square', 'Hexagon',
  'Layers', 'Layout', 'Grid', 'Image', 'FileText', 'Folder',
  'Settings', 'User', 'Globe', 'Server', 'Database', 'Activity', 'Zap', 'Cpu',
  'Cloud', 'MapPin', 'Route', 'GitBranch', 'RefreshCw', 'Trash2', 'Plane'
]

const lucideIconMap: Record<string, VueIconComponent> = {
  Box: LucideIcons.Box,
  Circle: LucideIcons.Circle,
  Triangle: LucideIcons.Triangle,
  Square: LucideIcons.Square,
  Hexagon: LucideIcons.Hexagon,
  Layers: LucideIcons.Layers,
  Layout: LucideIcons.Layout,
  Grid: LucideIcons.Grid,
  Image: LucideIcons.Image,
  FileText: LucideIcons.FileText,
  Folder: LucideIcons.Folder,
  Settings: LucideIcons.Settings,
  User: LucideIcons.User,
  Globe: LucideIcons.Globe,
  Server: LucideIcons.Server,
  Database: LucideIcons.Database,
  Activity: LucideIcons.Activity,
  Zap: LucideIcons.Zap,
  Cpu: LucideIcons.Cpu,
  Cloud: LucideIcons.Cloud,
  MapPin: LucideIcons.MapPin,
  Route: LucideIcons.Route,
  GitBranch: LucideIcons.GitBranch,
  RefreshCw: LucideIcons.RefreshCw,
  Trash2: LucideIcons.Trash2,
  Plane: LucideIcons.Plane
}

const getIcon = (name: string): VueIconComponent => lucideIconMap[name] || LucideIcons.Box

const scrollToSelectedIcon = () => {
  nextTick(() => {
    if (!iconGridRef.value || !form.icon) return
    const activeItem = iconGridRef.value.querySelector(`[data-icon="${form.icon}"]`)
    if (activeItem) activeItem.scrollIntoView({ block: 'center', behavior: 'smooth' })
  })
}

const ensureEditorKeys = () => {
  const apply = <T extends { __key?: string }>(items: T[]) => {
    items.forEach(item => {
      if (!item.__key) item.__key = generateUUID()
    })
  }
  apply(form.definition.properties)
  apply(form.definition.lifecycle)
  apply(form.definition.methods)
}

watch(() => props.initialData, (val) => {
  if (val) {
    Object.assign(form, JSON.parse(JSON.stringify(val)))

    form.definition.properties = (val.definition?.properties || []).map(normalizePropertyEditor)
    form.definition.lifecycle = normalizeLifecycle(val.definition?.lifecycle, val.definition?.outputs)
    form.definition.methods = (val.definition?.methods || []).map((m) => ({
      ...m,
      paramsStr: JSON.stringify(m.params || []),
      __key: generateUUID()
    }))

    form.definition.inputs = Array.isArray(val.definition?.inputs)
      ? val.definition!.inputs!.filter(item => item.name).map(item => ({ name: item.name, label: item.label || item.name }))
      : []

    form.definition.outputs = Array.isArray(val.definition?.outputs)
      ? val.definition!.outputs!.filter(item => item.name).map(item => ({ name: item.name, label: item.label || item.name }))
      : []

    ensureEditorKeys()
  } else {
    form.name = ''
    form.code = ''
    form.description = ''
    form.icon = 'Box'
    form.type = store.currentType || 'scenario'
    form.definition = {
      properties: [],
      lifecycle: [],
      methods: [],
      inputs: [],
      outputs: []
    }
    if (store.selectedCategoryId) form.categoryId = store.selectedCategoryId
    ensureEditorKeys()
  }
}, { immediate: true })

const addProperty = () => {
  form.definition.properties.push(normalizePropertyEditor({
    name: '',
    label: '',
    formType: 'input',
    required: false,
    disabled: false,
    options: []
  }))
}

const removeProperty = (idx: number) => form.definition.properties.splice(idx, 1)

const addDivider = () => {
  form.definition.properties.push(normalizePropertyEditor({
    name: `divider_${Date.now()}`,
    label: '',
    formType: 'divider',
    contentPosition: 'center',
    borderStyle: 'solid'
  }))
}

const handleFormTypeChange = (row: PropertyEditorDef) => {
  row.type = formTypeToLegacy[row.formType || 'input']
  if (row.formType === 'upload') {
    row.uploadConfig = row.uploadConfig || { accept: [], multiple: false, limit: 1 }
    row.uploadAcceptText = (row.uploadConfig.accept || []).join(',')
  }
  if (['select', 'radio', 'checkbox'].includes(row.formType || '')) {
    row.optionConfig = row.optionConfig || { keyField: 'key', valueField: 'value', labelField: 'label' }
    row.options = Array.isArray(row.options) ? row.options : []
    row.optionsText = JSON.stringify(row.options, null, 2)
  }
}

const updateFormProps = (row: PropertyEditorDef) => {
  try {
    row.formProps = JSON.parse(row.formPropsText || '{}') as Record<string, unknown>
    row.formPropsError = ''
  } catch {
    row.formPropsError = 'FormProps JSON 格式错误'
  }
}

const updateUploadAccept = (row: PropertyEditorDef) => {
  const items = (row.uploadAcceptText || '').split(',').map(v => v.trim()).filter(Boolean)
  row.uploadConfig = row.uploadConfig || {}
  row.uploadConfig.accept = items
  row.accept = items.join(',')
}

const updateOptions = (row: PropertyEditorDef) => {
  try {
    const parsed = JSON.parse(row.optionsText || '[]')
    if (!Array.isArray(parsed)) {
      row.optionsError = '选项必须是数组'
      return
    }
    row.options = parsed.map((item, index) => {
      if (typeof item !== 'object' || item === null) {
        return { key: String(index), value: String(item), label: String(item), disabled: false }
      }
      const rec = item as Record<string, unknown>
      const raw = rec.value ?? rec.key ?? index
      const value = typeof raw === 'string' || typeof raw === 'number' || typeof raw === 'boolean' ? raw : String(raw)
      return {
        key: String(rec.key ?? index),
        value,
        label: String(rec.label ?? value),
        disabled: Boolean(rec.disabled)
      }
    })
    row.optionsError = ''
  } catch {
    row.optionsError = '选项 JSON 格式错误'
  }
}

const formatOptions = (row: PropertyEditorDef) => {
  updateOptions(row)
  if (!row.optionsError) row.optionsText = JSON.stringify(row.options || [], null, 2)
}

const lifecycleToAdd = ref<LifecycleKey | ''>('')

const availableLifecycleOptions = computed(() => {
  const used = new Set(form.definition.lifecycle.map(item => item.key))
  return lifecycleCatalogList.filter(item => !used.has(item.key))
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

const lifecycleDefinitionOptions = computed(() =>
  lifecycleCatalogList.map(item => ({
    key: item.key,
    name: item.name,
    label: item.name,
    desc: item.desc
  }))
)

const updateLifecycleDefinitions = (definitions: Array<{ key: string; code?: string }>) => {
  const existedKeyMap = new Map(form.definition.lifecycle.map(item => [item.key, item.__key]))
  const existedCodeMap = new Map(form.definition.lifecycle.map(item => [item.key, item.code || '']))
  const nextCodes = new Map<LifecycleKey, string>()
  const nextKeys: LifecycleKey[] = []

  definitions.forEach((item) => {
    const key = item.key as LifecycleKey
    if (!lifecycleCatalogMap.has(key)) return
    if (nextKeys.includes(key)) return
    nextKeys.push(key)
    nextCodes.set(key, item.code ?? existedCodeMap.get(key) ?? '')
  })

  form.definition.lifecycle = nextKeys.map((key) => {
    const meta = lifecycleCatalogMap.get(key)
    return {
      __key: existedKeyMap.get(key) || generateUUID(),
      key,
      label: meta?.name || key,
      enabled: true,
      description: meta?.desc || '',
      code: nextCodes.get(key) || ''
    }
  })

  if (lifecycleToAdd.value && !availableLifecycleOptions.value.some(item => item.key === lifecycleToAdd.value)) {
    lifecycleToAdd.value = ''
  }
}

const addLifecycle = () => {
  const selectedKey = lifecycleToAdd.value || availableLifecycleOptions.value[0]?.key
  if (!selectedKey) return
  const meta = lifecycleCatalogMap.get(selectedKey)
  if (!meta) return
  if (form.definition.lifecycle.some(item => item.key === selectedKey)) return

  form.definition.lifecycle.push({
    __key: generateUUID(),
    key: selectedKey,
    label: meta.name,
    enabled: true,
    description: meta.desc,
    code: ''
  })
  lifecycleToAdd.value = ''
}

const openLifecycleCodeEditor = (key: string, index: number) => {
  const targetIndex = Number.isInteger(index) && index >= 0
    ? index
    : form.definition.lifecycle.findIndex(item => item.key === key)
  const target = form.definition.lifecycle[targetIndex]
  if (!target) return
  lifecycleEditor.index = targetIndex
  lifecycleEditor.code = target.code || ''
  lifecycleEditor.language = 'java'
  lifecycleEditor.visible = true
}

const saveLifecycleCodeEditor = () => {
  const target = form.definition.lifecycle[lifecycleEditor.index]
  if (!target) {
    lifecycleEditor.visible = false
    return
  }
  target.code = lifecycleEditor.code
  lifecycleEditor.visible = false
}

const addMethod = () => {
  form.definition.methods.push({ __key: generateUUID(), name: '', label: '', params: [], paramsStr: '[]' })
}
const removeMethod = (idx: number) => form.definition.methods.splice(idx, 1)

const updateParams = (row: MethodEditorDef) => {
  try { row.params = JSON.parse(row.paramsStr || '[]') } catch { /* ignore */ }
}

const openMethodCodeEditor = (index: number) => {
  const target = form.definition.methods[index]
  if (!target) return
  methodEditor.index = index
  methodEditor.code = target.code || ''
  methodEditor.language = target.language || 'java'
  methodEditor.visible = true
}

const saveMethodCodeEditor = () => {
  const target = form.definition.methods[methodEditor.index]
  if (!target) {
    methodEditor.visible = false
    return
  }
  target.code = methodEditor.code
  target.language = methodEditor.language
  methodEditor.visible = false
}

const handleSave = async () => {
  if (!form.name || !form.code) {
    ElMessage.warning('请填写名称和代码')
    return
  }

  saving.value = true
  try {
    const lifecycle = form.definition.lifecycle.map(item => ({
      key: item.key,
      label: item.label,
      enabled: item.enabled ?? false,
      description: item.description,
      code: item.code
    }))

    const outputs: ComponentOutputDef[] = lifecycle
      .filter(item => item.enabled)
      .map(item => ({ name: item.key, label: item.label }))

    const inputs: ComponentInputDef[] = (form.definition.inputs || [])
      .filter(item => item.name)
      .map(item => ({ name: item.name, label: item.label || item.name }))

    const definition: ComponentDefinition = {
      properties: form.definition.properties.map((p) => ({
        name: p.name,
        label: p.label,
        type: formTypeToLegacy[p.formType || 'input'],
        formType: p.formType,
        required: p.required,
        disabled: p.disabled,
        default: p.default,
        formProps: p.formProps,
        uploadConfig: p.uploadConfig,
        layout: p.layout,
        options: p.options,
        optionConfig: p.optionConfig,
        description: p.description,
        accept: p.accept,
        contentPosition: p.contentPosition,
        borderStyle: p.borderStyle
      })),
      lifecycle,
      methods: form.definition.methods.map((m) => ({
        name: m.name,
        label: m.label,
        params: m.params,
        returnType: m.returnType,
        returns: m.returnType || m.returns,
        language: m.language,
        code: m.code
      })),
      inputs,
      outputs
    }

    if (isEdit.value) {
      // 根据组件类型选择正确的 store
      const typedStore = getTypedStore(form.type)
      if (form.type === 'image_source') {
        await typedStore.updateComponent(form.id, {
          name: form.name,
          description: form.description,
          icon: form.icon,
          iconColor: form.iconColor,
          categoryId: form.categoryId || undefined,
          status: undefined,
          definition
        })
      } else {
        await store.updateComponent(form.id, {
          name: form.name,
          description: form.description,
          icon: form.icon,
          iconColor: form.iconColor,
          backgroundColor: form.backgroundColor,
          titleColor: form.titleColor,
          titlePosition: form.titlePosition,
          categoryId: form.categoryId || undefined,
          scope: form.scope,
          definition,
          changeSummary: changeSummary.value
        })
      }
      ElMessage.success('更新成功')
    } else {
      // 新建组件使用统一 API
      await store.createComponent({
        name: form.name,
        code: form.code,
        description: form.description,
        icon: form.icon,
        iconColor: form.iconColor,
        backgroundColor: form.backgroundColor,
        titleColor: form.titleColor,
        titlePosition: form.titlePosition,
        categoryId: form.categoryId || undefined,
        scope: form.scope,
        definition
      })
      ElMessage.success('创建成功')
    }

    emit('saved')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped lang="scss">
.component-editor {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--el-bg-color);
  
  .editor-header {
    padding: 16px 24px;
    border-bottom: 1px solid var(--el-border-color-light);
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    h2 {
      margin: 0;
      font-size: 18px;
    }
  }
  
  .editor-content {
    flex: 1;
    overflow-y: auto;
    padding: 24px;
    background: var(--el-bg-color); // Ensure solid background
    color: var(--text-color); // Ensure text color
  }
  
  .basic-form {
    max-width: 640px;
  }
  
  .icon-btn {
    display: flex;
    align-items: center;
    width: 100%;
    justify-content: flex-start;
  }
  
  .icon-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
    max-height: 200px;
    overflow-y: auto;
    padding: 8px;
    
    .icon-item {
      padding: 8px;
      display: flex;
      justify-content: center;
      align-items: center;
      border: 1px solid transparent;
      border-radius: 4px;
      cursor: pointer;
      font-size: 20px;
      
      &:hover {
        background: var(--el-fill-color-light);
      }
      
      &.active {
        background: var(--el-color-primary-light-9);
        border-color: var(--el-color-primary);
        color: var(--el-color-primary);
      }
    }
  }
  
  .def-toolbar {
    margin-bottom: 12px;
  }

  .method-add-toolbar {
    margin-top: 14px;
  }

  .property-add-toolbar {
    margin-top: 12px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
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
    background: var(--el-bg-color-overlay);
    border: 1px solid var(--el-border-color-light);
    border-radius: 8px;
    padding: 12px;
    box-shadow: var(--outline-soft);
    transition: all 0.2s ease;

    &:hover {
      border-color: var(--primary-color);
      box-shadow: var(--cyber-glow);
      background: var(--hover-bg);
    }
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

  .category-tree-select {
    width: 100%;
  }

  .tree-select-node {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .tree-select-icon {
    display: inline-flex;
  }

  .tree-select-label {
    font-size: 13px;
  }

  .tree-select-count {
    font-size: 12px;
    color: var(--text-color-secondary);
  }
}
</style>

<!-- 全局样式：用于 teleported 到 body 的 popover 内容 -->
<style lang="scss">
.component-editor {
  .el-popover {
    .icon-grid {
      display: grid !important;
      grid-template-columns: repeat(5, 1fr) !important;
      gap: 8px;
      max-height: 200px;
      overflow-x: hidden;
      overflow-y: auto;
      padding: 8px;

      .icon-item {
        padding: 8px;
        display: flex !important;
        justify-content: center;
        align-items: center;
        border: 1px solid transparent;
        border-radius: 4px;
        cursor: pointer;
        font-size: 20px;
        flex-shrink: 0;

        &:hover {
          background: var(--el-fill-color-light);
        }

        &.active {
          background: var(--el-color-primary-light-9);
          border-color: var(--el-color-primary);
          color: var(--el-color-primary);
        }
      }
    }
  }
}
</style>
