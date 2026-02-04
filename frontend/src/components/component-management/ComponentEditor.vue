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
          <div class="def-toolbar">
            <el-button size="small" type="primary" :icon="Plus" @click="addProperty">添加属性</el-button>
          </div>
          <draggable
            v-model="form.definition.properties"
            item-key="__key"
            handle=".drag-handle"
            class="def-card-list"
          >
            <template #item="{ element: row, index }">
              <div class="def-card">
                <div class="def-card-header">
                  <div class="def-card-title">属性 {{ index + 1 }}</div>
                  <div class="def-card-actions">
                    <el-button text class="drag-handle" :icon="Rank" />
                    <el-button link type="danger" :icon="Delete" @click="removeProperty(index)" />
                  </div>
                </div>
                <div class="def-card-body">
                  <el-row :gutter="12">
                    <el-col :span="8">
                      <el-form-item label="标识(Name)">
                        <el-input v-model="row.name" placeholder="propName" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="显示名(Label)">
                        <el-input v-model="row.label" placeholder="显示名称" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="类型">
                        <el-select v-model="row.type" size="small">
                          <el-option label="文本" value="string" />
                          <el-option label="数字" value="number" />
                          <el-option label="布尔" value="boolean" />
                          <el-option label="下拉选" value="select" />
                          <el-option label="JSON" value="json" />
                          <el-option label="文件" value="file" />
                          <el-option label="组件引用" value="component_ref" />
                          <el-option label="图源引用" value="image_source_ref" />
                          <el-option label="条件" value="conditions" />
                        </el-select>
                      </el-form-item>
                    </el-col>
                  </el-row>
                  <el-row :gutter="12">
                    <el-col :span="6">
                      <el-form-item label="必填">
                        <el-checkbox v-model="row.required" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="9">
                      <el-form-item label="默认值">
                        <el-input v-model="row.default" placeholder="默认值" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="9">
                      <el-form-item label="选项">
                        <el-input v-model="row.optionsText" placeholder='JSON数组，如 [{"label":"A","value":"a"}]' @change="updateOptions(row)" />
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
              </div>
            </template>
          </draggable>
        </el-tab-pane>

        <el-tab-pane label="输入端口" name="inputs">
          <div class="def-toolbar">
            <el-button size="small" type="primary" :icon="Plus" @click="addInput">添加输入</el-button>
          </div>
          <draggable
            v-model="form.definition.inputs"
            item-key="__key"
            handle=".drag-handle"
            class="def-card-list"
          >
            <template #item="{ element: row, index }">
              <div class="def-card">
                <div class="def-card-header">
                  <div class="def-card-title">输入端口 {{ index + 1 }}</div>
                  <div class="def-card-actions">
                    <el-button text class="drag-handle" :icon="Rank" />
                    <el-button link type="danger" :icon="Delete" @click="removeInput(index)" />
                  </div>
                </div>
                <div class="def-card-body">
                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="标识(Name)">
                        <el-input v-model="row.name" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="显示名(Label)">
                        <el-input v-model="row.label" />
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
              </div>
            </template>
          </draggable>
        </el-tab-pane>

        <el-tab-pane label="输出端口" name="outputs">
          <div class="def-toolbar">
            <el-button size="small" type="primary" :icon="Plus" @click="addOutput">添加输出</el-button>
          </div>
          <draggable
            v-model="form.definition.outputs"
            item-key="__key"
            handle=".drag-handle"
            class="def-card-list"
          >
            <template #item="{ element: row, index }">
              <div class="def-card">
                <div class="def-card-header">
                  <div class="def-card-title">输出端口 {{ index + 1 }}</div>
                  <div class="def-card-actions">
                    <el-button text class="drag-handle" :icon="Rank" />
                    <el-button link type="danger" :icon="Delete" @click="removeOutput(index)" />
                  </div>
                </div>
                <div class="def-card-body">
                  <el-row :gutter="12">
                    <el-col :span="12">
                      <el-form-item label="标识(Name)">
                        <el-input v-model="row.name" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="12">
                      <el-form-item label="显示名(Label)">
                        <el-input v-model="row.label" />
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
              </div>
            </template>
          </draggable>
        </el-tab-pane>

        <el-tab-pane label="方法定义" name="methods">
          <div class="def-toolbar">
            <el-button size="small" type="primary" :icon="Plus" @click="addMethod">添加方法</el-button>
          </div>
          <draggable
            v-model="form.definition.methods"
            item-key="__key"
            handle=".drag-handle"
            class="def-card-list"
          >
            <template #item="{ element: row, index }">
              <div class="def-card">
                <div class="def-card-header">
                  <div class="def-card-title">方法 {{ index + 1 }}</div>
                  <div class="def-card-actions">
                    <el-button text class="drag-handle" :icon="Rank" />
                    <el-button link type="danger" :icon="Delete" @click="removeMethod(index)" />
                  </div>
                </div>
                <div class="def-card-body">
                  <el-row :gutter="12">
                    <el-col :span="8">
                      <el-form-item label="标识(Name)">
                        <el-input v-model="row.name" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="显示名(Label)">
                        <el-input v-model="row.label" />
                      </el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="参数(JSON)">
                        <el-input v-model="row.paramsStr" placeholder="e.g. ['id', 'val']" @change="updateParams(row)" />
                      </el-form-item>
                    </el-col>
                  </el-row>
                </div>
              </div>
            </template>
          </draggable>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, nextTick } from 'vue'
import { useComponentStore } from '@/stores/component'
import { Plus, Delete, Rank } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import * as LucideIcons from 'lucide-vue-next'
import type { ComponentItem, ComponentDefinition, ComponentMethodDef, ComponentPropertyDef, ComponentInputDef, ComponentOutputDef, VueIconComponent, ComponentCategory } from '@/types'
import draggable from 'vuedraggable'

const props = defineProps<{
  initialData?: ComponentItem | null
}>()

const emit = defineEmits(['cancel', 'saved'])
const store = useComponentStore()

const activeTab = ref('basic')
const iconGridRef = ref<HTMLElement | null>(null)
const saving = ref(false)
const changeSummary = ref('')

const isEdit = computed(() => !!props.initialData)

const selectableCategoryTree = computed(() => {
  const markDisabled = (nodes: ComponentCategory[]): (ComponentCategory & { disabled?: boolean })[] => {
    return nodes.map(node => {
      const hasChildren = node.children && node.children.length > 0
      return {
        ...node,
        disabled: hasChildren,
        children: node.children ? markDisabled(node.children) : []
      }
    })
  }
  return markDisabled(store.categoryTree)
})

type MethodEditorDef = ComponentMethodDef & { paramsStr?: string; __key?: string }
type PropertyEditorDef = ComponentPropertyDef & { optionsText?: string; __key?: string }
type InputEditorDef = ComponentInputDef & { __key?: string }
type OutputEditorDef = ComponentOutputDef & { __key?: string }

interface ComponentDefinitionEditor {
  properties: PropertyEditorDef[]
  inputs: InputEditorDef[]
  outputs: OutputEditorDef[]
  methods: MethodEditorDef[]
}

// Initialize form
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
  definition: {
    properties: [],
    inputs: [],
    outputs: [],
    methods: []
  } as ComponentDefinitionEditor
})

// Preset Icons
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

const getIcon = (name: string): VueIconComponent => {
  return lucideIconMap[name] || LucideIcons.Box
}

// 滚动到选中的图标
const scrollToSelectedIcon = () => {
  nextTick(() => {
    if (!iconGridRef.value || !form.icon) return
    const activeItem = iconGridRef.value.querySelector(`[data-icon="${form.icon}"]`)
    if (activeItem) {
      activeItem.scrollIntoView({ block: 'center', behavior: 'smooth' })
    }
  })
}

const ensureEditorKeys = () => {
  const applyKey = <T extends { __key?: string }>(items: T[]) => {
    items.forEach((item) => {
      if (!item.__key) item.__key = crypto.randomUUID()
    })
  }
  applyKey(form.definition.properties)
  applyKey(form.definition.inputs)
  applyKey(form.definition.outputs)
  applyKey(form.definition.methods)
}

// Load data
watch(() => props.initialData, (val) => {
  if (val) {
    Object.assign(form, JSON.parse(JSON.stringify(val))) // Deep clone
    // Process params for methods (array to string for edit)
    if (form.definition.methods) {
      form.definition.methods.forEach((m) => {
        m.paramsStr = JSON.stringify(m.params || [])
      })
      form.definition.properties.forEach((p) => {
        p.optionsText = JSON.stringify(p.options || [])
      })
    }
    ensureEditorKeys()
  } else {
    // Reset defaults
    form.name = ''
    form.code = ''
    form.description = ''
    form.icon = 'Box'
    form.definition = { properties: [], inputs: [], outputs: [], methods: [] } as ComponentDefinitionEditor
    if (store.selectedCategoryId) {
      form.categoryId = store.selectedCategoryId
    }
    ensureEditorKeys()
  }
}, { immediate: true })

// Definition Actions
const addProperty = () => {
  form.definition.properties.push({
    __key: crypto.randomUUID(),
    name: '',
    label: '',
    type: 'string',
    required: false,
    options: [],
    optionsText: '[]'
  })
}
const removeProperty = (idx: number) => form.definition.properties.splice(idx, 1)

const addInput = () => {
  form.definition.inputs.push({ __key: crypto.randomUUID(), name: '', label: '' })
}
const removeInput = (idx: number) => form.definition.inputs.splice(idx, 1)

const addOutput = () => {
  form.definition.outputs.push({ __key: crypto.randomUUID(), name: '', label: '' })
}
const removeOutput = (idx: number) => form.definition.outputs.splice(idx, 1)

const addMethod = () => {
  form.definition.methods.push({ __key: crypto.randomUUID(), name: '', label: '', params: [], paramsStr: '[]' })
}
const removeMethod = (idx: number) => form.definition.methods.splice(idx, 1)

const updateParams = (row: MethodEditorDef) => {
  try {
    row.params = JSON.parse(row.paramsStr || '[]')
  } catch (e) {
    // ignore or show error
  }
}

const updateOptions = (row: PropertyEditorDef) => {
  try {
    row.options = JSON.parse(row.optionsText || '[]')
  } catch (e) {
    // ignore or show error
  }
}

// Save
const handleSave = async () => {
  if (!form.name || !form.code) {
    ElMessage.warning('请填写名称和代码')
    return
  }
  
  saving.value = true
  try {
    // Clean up definition
    const definition: ComponentDefinition = {
      properties: form.definition.properties.map((p) => ({
        name: p.name,
        label: p.label,
        type: p.type,
        required: p.required,
        default: p.default,
        options: p.options,
        description: p.description,
        accept: p.accept
      })),
      inputs: form.definition.inputs,
      outputs: form.definition.outputs,
      methods: form.definition.methods.map((m) => ({
        name: m.name,
        label: m.label,
        params: m.params,
        returns: m.returns
      }))
    }
    
    if (isEdit.value) {
      await store.updateComponent(form.id, {
        name: form.name,
        description: form.description,
        icon: form.icon,
        iconColor: form.iconColor,
        backgroundColor: form.backgroundColor,
        titleColor: form.titleColor,
        titlePosition: form.titlePosition,
        categoryId: form.categoryId || undefined, // undefined to not update if null? Or allow clearing? Types say string | null.
        scope: form.scope,
        definition,
        changeSummary: changeSummary.value
      })
      ElMessage.success('更新成功')
    } else {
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
  } catch (e) {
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
    max-width: 800px;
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
