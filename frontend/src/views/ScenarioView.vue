<template>
  <div class="scenario-page">
    <!-- Top Navigation Bar -->
    <div class="top-nav-bar">
      <div class="nav-left">
        <el-button text class="back-btn" @click="$router.push('/image-source')">
          <el-icon><ArrowLeft /></el-icon>
        </el-button>

        <!-- Scenario Selector -->
        <div class="scenario-selector">
          <el-select v-model="currentScenarioId" filterable placeholder="选择场景..." class="scenario-dropdown" @change="onSelectScenario($event)">
            <el-option v-for="s in sortedScenarios" :key="s.id" :label="s.name" :value="s.id">
              <div class="scenario-option">
                <span class="scenario-option-name">{{ s.name }}</span>
                <span class="scenario-option-time">{{ formatTime(s.updatedAt) }}</span>
              </div>
            </el-option>
          </el-select>
          <el-button type="primary" class="add-scenario-btn" @click="openCreate">
            <el-icon><Plus /></el-icon>
          </el-button>
        </div>
      </div>

      <div class="nav-center">
        <!-- Step Progress -->
        <div class="step-progress">
          <div class="step completed">
            <div class="step-dot">
              <el-icon><Check /></el-icon>
            </div>
            <span class="step-label">图源配置</span>
          </div>
          <div class="step-line"></div>
          <div class="step active">
            <div class="step-dot">2</div>
            <span class="step-label">场景编辑</span>
          </div>
          <div class="step-line"></div>
          <div class="step">
            <div class="step-dot">3</div>
            <span class="step-label">推演运行</span>
          </div>
        </div>
      </div>

      <div class="nav-right">
        <el-button @click="$router.push('/image-source')">
          <el-icon><ArrowLeft /></el-icon> 上一步
        </el-button>
        <el-button @click="saveScenario">
          <el-icon><Document /></el-icon> 保存
        </el-button>
        <el-button type="primary" @click="$router.push('/simulation')">
          <el-icon><VideoPlay /></el-icon> 下一步
        </el-button>
      </div>
    </div>

    <!-- Main Content -->
    <div class="main-content">
      <!-- Center Canvas Area -->
      <div class="canvas-area">
        <!-- Floating Component Library (Left) -->
        <div class="floating-resource-panel" :class="{ collapsed: !resourcePanelVisible }">
          <div class="panel-content" v-show="resourcePanelVisible">
            <div class="panel-title">组件库</div>
            <div class="panel-search">
              <el-input v-model="componentSearch" placeholder="搜索组件..." size="small" clearable>
                <template #prefix
                  ><el-icon><Search /></el-icon
                ></template>
              </el-input>
            </div>

            <div class="library-content">
              <el-collapse v-model="activeCollapseNames" class="component-collapse">
                <el-collapse-item v-for="category in componentCategories" :key="category.key" :title="category.label" :name="category.key">
                  <div class="category-items">
                    <div
                      v-for="comp in getCategoryComponents(category.key)"
                      :key="comp.id"
                      class="component-card"
                      draggable="true"
                      @dragstart="onDragStart($event, comp)"
                      @dragend="onDragEnd"
                    >
                      <el-icon class="component-icon"><component :is="getIconForType(comp.id)" /></el-icon>
                      <span class="component-name">{{ comp.name }}</span>
                    </div>
                  </div>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- Scenario Selector Footer Removed -->
          </div>
        </div>

        <!-- Panel Toggle Button -->
        <div class="panel-toggle-btn" :class="{ 'panel-open': resourcePanelVisible }" @click="resourcePanelVisible = !resourcePanelVisible">
          <el-icon><component :is="resourcePanelVisible ? 'ArrowLeft' : 'ArrowRight'" /></el-icon>
        </div>

        <!-- LogicFlow Canvas -->
        <div class="logicflow-container" ref="lfContainer" @dragover.prevent @drop="onDropNodeFromSidebar"></div>
        <TeleportContainer v-if="flowId" :flow-id="flowId" />

        <!-- Canvas Info Overlay -->
        <div class="canvas-info">
          <span>X: {{ Math.round(cursorPosition.x) }}</span>
          <span>Y: {{ Math.round(cursorPosition.y) }}</span>
        </div>

        <!-- Flow Mode Toggle (Bottom Center) -->
        <div class="flow-mode-toggle">
          <el-button-group>
            <el-button :type="flowMode === 'init' ? 'primary' : 'default'" size="small" @click="switchFlowMode('init')">
              <el-icon class="mr-1"><Setting /></el-icon>
              初始化流程
            </el-button>
            <el-button :type="flowMode === 'sim' ? 'primary' : 'default'" size="small" @click="switchFlowMode('sim')">
              <el-icon class="mr-1"><VideoPlay /></el-icon>
              仿真流程
            </el-button>
          </el-button-group>
        </div>

        <!-- Zoom Controls (Bottom Right) -->
        <div class="zoom-controls">
          <span class="zoom-value">{{ Math.round(canvasScale * 100) }}%</span>
          <el-button text size="small" @click="zoom(1.2)">
            <el-icon><ZoomIn /></el-icon>
          </el-button>
          <el-button text size="small" @click="zoom(1 / 1.2)">
            <el-icon><ZoomOut /></el-icon>
          </el-button>
          <el-button text size="small" @click="resetZoom">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- Property Drawer (Right) -->
      <div class="drawer-wrapper">
        <el-drawer
          v-model="showPropertyDrawer"
          :title="selectedNode ? '节点属性' : '连线属性'"
          direction="rtl"
          size="320px"
          :modal="false"
          :lock-scroll="false"
          :append-to-body="false"
          :with-header="true"
          class="property-drawer"
          modal-class="drawer-no-mask"
        >
          <el-tabs v-model="propertyTab" class="property-tabs">
            <el-tab-pane name="basic" label="基础参数">
              <div class="property-content" v-if="selectedNode">
                <el-form label-position="top" size="small">
                  <el-form-item label="节点ID">
                    <el-input v-model="selectedNode.id" disabled />
                  </el-form-item>
                  <el-form-item label="编码">
                    <template #label>
                      <span>编码</span>
                      <el-tooltip content="全局唯一标识，用于组件间引用" placement="top">
                        <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                      </el-tooltip>
                    </template>
                    <el-input v-model="selectedNode.properties.code" placeholder="组件编码" />
                  </el-form-item>
                  <el-form-item label="名称">
                    <el-input v-model="selectedNode.properties.name" placeholder="组件名称" />
                  </el-form-item>

                  <el-divider>组件参数</el-divider>
                  
                  <!-- Special handling for aircraft_generator -->
                   <template v-if="selectedNode.type === 'aircraft_generator'">
                      <el-form-item label="源数据">
                          <el-select v-model="selectedNode.properties.dataSource.ref" placeholder="选择数据源">
                              <el-option v-for="node in availableDataNodes" :key="node.id" :label="node.name" :value="node.id" />
                          </el-select>
                      </el-form-item>
                      <el-form-item label="数据处理">
                          <div style="display: flex; gap: 8px; width: 100%;">
                              <el-input v-model="selectedNode.properties.dataProcess" type="textarea" :rows="3" placeholder="数据处理逻辑..." />
                              <el-button @click="openCodeEditor('dataProcess', 0, 'prop')" style="padding: 8px;">
                                 <el-icon><FullScreen /></el-icon>
                              </el-button>
                          </div>
                      </el-form-item>
                   </template>

                  <template v-for="prop in getComponentProps(selectedNode.type).filter((p) => p.type !== 'component_ref')" :key="prop.name">
                    <!-- Skip if handled manually -->
                    <template v-if="!(selectedNode.type === 'aircraft_generator' && (prop.name === 'dataSource' || prop.name === 'dataProcess'))">
                      
                      <!-- Global Inputs -->
                     <template v-if="prop.name === 'globalInputs'">
                        <el-form-item :label="prop.label || '全局输入'">
                           <div v-for="(input, idx) in selectedNode.properties[prop.name] || []" :key="idx" style="display:flex; gap:4px; margin-bottom:4px;">
                              <el-input v-model="selectedNode.properties[prop.name][idx]" placeholder="输入Key" />
                              <el-button type="danger" link @click="selectedNode.properties[prop.name].splice(idx, 1)"><el-icon><Delete /></el-icon></el-button>
                           </div>
                           <el-button size="small" style="width:100%" @click="(selectedNode.properties[prop.name] = selectedNode.properties[prop.name] || []).push('')">
                              <el-icon><Plus /></el-icon> 添加输入
                           </el-button>
                        </el-form-item>
                     </template>
                      
                      <!-- Global Output -->
                     <template v-else-if="prop.name === 'globalOutput'">
                         <el-form-item :label="prop.label || '全局输出'">
                             <el-input v-model="selectedNode.properties[prop.name]" placeholder="输出Key" />
                         </el-form-item>
                     </template>
                      
                      <!-- Standard Rendering -->
                      <template v-else>
                        <el-form-item :label="prop.label">
                          <template #label>
                            <span>{{ prop.label }}</span>
                            <el-tooltip v-if="isDynamicParamField(prop)" content="支持 ${flightData.xxx}" placement="top">
                              <el-icon class="ml-1 text-primary cursor-help"><InfoFilled /></el-icon>
                            </el-tooltip>
                          </template>
                          <template v-if="prop.type === 'string'">
                            <el-input v-model="selectedNode.properties[prop.name]" :placeholder="prop.default || ''" />
                          </template>
                          <el-input-number v-else-if="prop.type === 'number'" v-model="selectedNode.properties[prop.name]" :controls="false" />
                          <el-select v-else-if="prop.type === 'select'" v-model="selectedNode.properties[prop.name]">
                            <el-option v-for="opt in prop.options || []" :key="opt.value" :label="opt.label" :value="opt.value" />
                          </el-select>
                          <!-- Conditions Editor for condition_judgment -->
                          <template v-else-if="prop.type === 'conditions'">
                            <div class="conditions-editor">
                              <div
                                v-for="(cond, idx) in selectedNode.properties[prop.name] || []"
                                :key="idx"
                                class="condition-item"
                                draggable="true"
                                @dragstart="onConditionDragStart($event, idx)"
                                @dragover.prevent
                                @drop="onConditionDrop($event, idx)"
                              >
                                <div class="condition-header">
                                  <div class="condition-drag-handle">
                                    <el-icon><Rank /></el-icon>
                                  </div>
                                  <span class="condition-index">条件 {{ idx + 1 }}</span>
                                  <el-button type="danger" text size="small" @click="removeCondition(idx)">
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
                                    <el-input v-model="cond.output" :placeholder="`onCondition_${idx + 1}`">
                                      <template #prefix><span class="output-prefix">on</span></template>
                                    </el-input>
                                    <div class="field-hint">端口名将自动补全 'on' 前缀</div>
                                  </el-form-item>
                                </div>
                              </div>
                              <el-button size="small" class="add-condition-btn" @click="addCondition">
                                <el-icon><Plus /></el-icon> 添加条件
                              </el-button>
                            </div>
                          </template>
                          <el-select v-else-if="prop.type === 'image_source_ref'" v-model="selectedNode.properties[prop.name]">
                            <el-option v-for="img in imageStore.imageSources" :key="img.id" :label="img.name" :value="img.id" />
                          </el-select>
                          <el-upload v-else-if="prop.type === 'file'" :action="getUploadUrl(prop)" :show-file-list="false" :on-success="(res: any) => onFileUploaded(prop.name, res)">
                            <el-button size="small">{{ selectedNode.properties[prop.name] || '上传文件' }}</el-button>
                          </el-upload>
                          <!-- JSON Editor for headers/params/body -->
                          <template v-else-if="prop.type === 'json'">
                            <el-input v-model="selectedNode.properties[prop.name]" type="textarea" :rows="3" :placeholder="prop.default || '{}'" />
                            <div class="field-hint">JSON 格式，如: {"key": "value"}</div>
                          </template>
                        </el-form-item>
                      </template>
                    </template>
                  </template>
                </el-form>
              </div>
              <div class="property-content" v-else-if="selectedEdge">
                <el-form label-position="top" size="small">
                  <el-form-item label="源节点"><el-input :value="selectedEdge.sourceNodeId" disabled /></el-form-item>
                  <el-form-item label="目标节点"><el-input :value="selectedEdge.targetNodeId" disabled /></el-form-item>
                  <!-- 判断组件的条件连线：标签为"执行条件"，展示条件标签和端口名 -->
                  <el-form-item v-if="isEdgeFromCondition" label="执行条件">
                    <el-input :value="`${conditionEdgeLabel} (${edgeOutputPort})`" disabled />
                  </el-form-item>
                  <!-- 普通连线：标签为"执行生命周期"，下拉选择 -->
                  <el-form-item v-else label="执行生命周期">
                    <el-select v-model="edgeOutputPort" @change="updateEdgeConfig" :key="`edge-output-${selectedEdge.id}`" :disabled="isSyncingEdgePorts">
                      <el-option v-for="out in cachedEdgeOutputOptions" :key="out.name" :label="out.label" :value="out.name" />
                    </el-select>
                  </el-form-item>
                </el-form>
              </div>
            </el-tab-pane>

            <el-tab-pane name="advanced" label="高级设置" v-if="selectedNode">
              <div class="property-content">
                <el-form label-position="top" size="small">


                  <el-divider>生命周期 Hooks</el-divider>
                  <div class="hooks-section">
                    <div v-for="hookItem in hookList" :key="hookItem.key" class="hook-group">
                      <div class="hook-label">
                        <span class="hook-title">{{ hookItem.label }}</span>
                        <span class="hook-desc">{{ hookItem.desc }}</span>
                      </div>
                      <div class="hook-item">
                        <el-input v-model="selectedNode.properties.hooks[hookItem.key]" type="textarea" :rows="3" placeholder="输入逻辑代码..." resize="vertical" />
                        <div class="hook-actions">
                          <el-button size="small" text @click="openCodeEditor(hookItem.key, 0)">
                            <el-icon><FullScreen /></el-icon> 全屏编辑
                          </el-button>
                          <el-button size="small" text type="danger" @click="clearHook(hookItem.key)" v-if="selectedNode.properties.hooks?.[hookItem.key]">
                            <el-icon><Delete /></el-icon> 清空
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </div>
                </el-form>
              </div>
            </el-tab-pane>
          </el-tabs>

          <div class="drawer-footer">
            <el-button type="danger" plain @click="confirmDeleteSelected" class="drawer-delete-btn">
              <el-icon class="mr-1"><Delete /></el-icon> 删除
            </el-button>
            <el-button @click="closePropertyPanel">关闭</el-button>
            <el-button type="primary" @click="updateNodeData">应用更改</el-button>
          </div>
        </el-drawer>
      </div>
    </div>

    <!-- Scenario Manager Dialog -->
    <el-dialog v-model="scenarioManagerVisible" title="场景管理" width="800px" class="scenario-dialog">
      <div class="scenario-mgr-layout">
        <div class="mgr-sidebar">
          <el-input v-model="scenarioSearch" placeholder="搜索场景..." size="small" clearable>
            <template #prefix
              ><el-icon><Search /></el-icon
            ></template>
          </el-input>
          <el-scrollbar class="mgr-list">
            <div v-for="s in filteredScenarios" :key="s.id" class="mgr-item" :class="{ active: currentScenario?.id === s.id }" @click="onSelectScenario(s.id)">
              <div class="mgr-name">{{ s.name }}</div>
              <el-button type="danger" text size="small" @click.stop="removeScenario(s.id)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </el-scrollbar>
          <el-button type="primary" class="new-scenario-btn" @click="openCreate">
            <el-icon><Plus /></el-icon> 新建场景
          </el-button>
        </div>
        <div class="mgr-detail" v-if="currentScenario">
          <h3>{{ currentScenario.name }}</h3>
          <p class="mgr-desc">{{ currentScenario.description || '无描述' }}</p>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="场景 ID">{{ currentScenario.id }}</el-descriptions-item>
            <el-descriptions-item label="初始化组件">{{ currentScenario.config?.initFlow?.length || 0 }}</el-descriptions-item>
            <el-descriptions-item label="仿真组件">{{ currentScenario.config?.simFlow?.length || currentScenario.config?.components?.length || 0 }}</el-descriptions-item>
            <el-descriptions-item label="关联图源">{{ currentScenarioImageSource || '未关联' }}</el-descriptions-item>
          </el-descriptions>
          <div class="mgr-actions">
            <el-select v-model="currentScenarioImageSource" placeholder="选择图源" @change="onImageSourceChange">
              <el-option v-for="img in imageStore.imageSources" :key="img.id" :label="img.name" :value="img.id" />
            </el-select>
          </div>
        </div>
        <div class="mgr-detail empty" v-else>
          <el-empty description="选择一个场景查看详情" />
        </div>
      </div>
    </el-dialog>

    <!-- Create Scenario Dialog -->
    <el-dialog v-model="createDialog" title="新建场景" width="420px">
      <el-form :model="form" label-position="top">
        <el-form-item label="场景名称" required>
          <el-input v-model="form.name" placeholder="请输入场景名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选描述信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialog = false">取消</el-button>
        <el-button type="primary" @click="createScenario">创建</el-button>
      </template>
    </el-dialog>

    <!-- Code Editor Dialog -->
    <el-dialog v-model="codeEditorVisible" title="代码编辑器" width="800px" class="code-editor-dialog" :close-on-click-modal="false" destroy-on-close>
      <template #header>
        <div class="editor-header">
          <span class="editor-title">代码编辑 - {{ editingHook ? hookList.find((h) => h.key === editingHook?.type)?.label : '' }}</span>
          <el-select v-model="editorLanguage" size="small" @change="onLanguageChange" style="width: 120px">
            <el-option v-for="opt in languageOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </div>
      </template>

      <div class="code-editor-wrapper" style="border: 1px solid #333; border-radius: 4px; overflow: hidden">
        <codemirror
          v-model="editingCode"
          placeholder="在此输入逻辑代码..."
          :style="{ height: '500px', fontSize: '14px', backgroundColor: '#282c34' }"
          :autofocus="true"
          :indent-with-tab="true"
          :tab-size="4"
          :extensions="extensions"
        />
      </div>

      <template #footer>
        <el-button @click="codeEditorVisible = false">取消</el-button>
        <el-button type="primary" @click="saveCodeEditor">保存</el-button>
      </template>
    </el-dialog>

    <!-- Ghost Element for Dragging -->
    <div ref="dragGhost" class="drag-ghost">
      <div class="ghost-icon">
        <el-icon><component :is="ghostIcon" /></el-icon>
      </div>
      <div class="ghost-text">{{ ghostText }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, reactive, computed, watch, shallowRef, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Check,
  ZoomIn,
  ZoomOut,
  Refresh,
  Collection,
  Menu,
  Grid,
  InfoFilled,
  Close,
  Search,
  Delete,
  Document,
  Ship,
  Location,
  Connection,
  Switch,
  Rank,
  Monitor,
  VideoPlay,
  ArrowRight,
  ArrowLeft,
  Plus,
  DataLine,
  TrendCharts,
  Setting,
  FullScreen,
  PictureFilled
} from '@element-plus/icons-vue'
import { Split } from 'lucide-vue-next'
import { Codemirror } from 'vue-codemirror'
import { java } from '@codemirror/lang-java'
import { python } from '@codemirror/lang-python'
import { javascript } from '@codemirror/lang-javascript'
import { oneDark } from '@codemirror/theme-one-dark'
import { autocompletion, completionKeymap, closeBrackets, closeBracketsKeymap, completeAnyWord, completeFromList } from '@codemirror/autocomplete'
import { keymap } from '@codemirror/view'
import LogicFlow, { PolylineEdge, PolylineEdgeModel } from '@logicflow/core'
import { register, getTeleport, VueNodeModel } from '@logicflow/vue-node-registry'
import '@logicflow/core/es/index.css'
import { useScenarioStore } from '@/stores/scenario'
import { useImageSourceStore } from '@/stores/imageSource'
import CustomNode from '@/components/CustomNode.vue'

const scenarioStore = useScenarioStore()
const imageStore = useImageSourceStore()

// New state for UI
const componentSearch = ref('')
const currentScenarioId = ref('')
const currentScenario = ref<any>(null)
const currentScenarioImageSource = ref<string | undefined>(undefined)
const scenarioManagerVisible = ref(false)
const createDialog = ref(false)
const form = reactive({ name: '', description: '' })
const scenarioSearch = ref('')
const components = computed(() => scenarioStore.components)

const propertyTab = ref('basic')
const cursorPosition = reactive({ x: 0, y: 0 })
const resourcePanelVisible = ref(true)
const activeCollapseNames = ref([] as string[])

// Flow mode toggle: 'init' for initFlow, 'sim' for simFlow
const flowMode = ref<'init' | 'sim'>('sim')
// Cached flow data for switching between modes
const cachedFlowData = reactive<{
  initFlow: { nodes: any[]; edges: any[] } | null
  simFlow: { nodes: any[]; edges: any[] } | null
}>({
  initFlow: null,
  simFlow: null
})

const categoryColorMap: Record<string, string> = {
  data: 'rgba(114, 46, 209, 0.2)',
  entity: 'rgba(82, 196, 26, 0.2)',
  algorithm: 'rgba(250, 140, 22, 0.2)',
  flow: 'rgba(24, 144, 255, 0.2)'
}

const categoryLabelMap: Record<string, string> = {
  data: '数据组件',
  entity: '实体组件',
  algorithm: '算法组件',
  flow: '流程组件'
}

// Component categories from server
const componentCategories = computed(() => {
  const categorySet = new Set(components.value.map((item) => item.category))
  const categories = Array.from(categorySet).map((key) => ({
    key,
    label: categoryLabelMap[key] || key,
    color: categoryColorMap[key] || 'rgba(24, 144, 255, 0.2)'
  }))
  return categories.sort((a, b) => a.label.localeCompare(b.label))
})

watch(componentCategories, (categories) => {
  const keys = categories.map((category) => category.key)
  activeCollapseNames.value = keys
}, { immediate: true })

// 生成唯一编码：组件类型_随机4位字符
const generateUniqueCode = (type: string): string => {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
  let randomPart = ''
  for (let i = 0; i < 4; i++) {
    randomPart += chars.charAt(Math.floor(Math.random() * chars.length))
  }
  return `${type}_${randomPart}`
}

// 检查编码是否在当前画布中唯一
const isCodeUnique = (code: string, excludeNodeId?: string): boolean => {
  if (!lfInstance.value) return true
  const data = lfInstance.value.getGraphData()
  return !(data.nodes || []).some((n: any) => n.properties?.code === code && n.id !== excludeNodeId)
}

// 获取组件的中文名称
const getComponentName = (type: string): string => {
  const comp = components.value.find((c) => c.id === type)
  return comp?.name || type
}

const getCategoryComponents = (categoryKey: string) => {
  const list = components.value.filter((c) => c.category === categoryKey)
  if (!componentSearch.value) return list
  const query = componentSearch.value.toLowerCase()
  return list.filter((c) =>
    c.name.toLowerCase().includes(query) ||
    c.id.toLowerCase().includes(query)
  )
}

const buildConditionAnchorOffsets = (props: Record<string, any> | undefined, width: number, height: number) => {
  const anchors: { id: string; x: number; y: number; edgeAddable?: boolean }[] = []
  anchors.push({ id: 'onInput', x: -width / 2, y: 0, edgeAddable: false })
  const conditions = props?.conditions || []
  if (!conditions.length) return anchors
  const startPercent = 25
  const endPercent = 75
  const range = endPercent - startPercent
  const step = conditions.length > 1 ? range / (conditions.length - 1) : 0
  conditions.forEach((cond: any, idx: number) => {
    const rawName = cond?.output || `onCondition_${idx + 1}`
    const name = rawName.startsWith('on') ? rawName : `on${rawName}`
    const percent = startPercent + step * idx
    const y = -height / 2 + height * (percent / 100)
    anchors.push({ id: name, x: width / 2, y, edgeAddable: true })
  })
  return anchors
}

const buildConditionAnchorsFromOffsets = (offsets: { id: string; x: number; y: number }[], centerX: number, centerY: number) => {
  return offsets.map((anchor) => ({
    ...anchor,
    x: centerX + anchor.x,
    y: centerY + anchor.y
  }))
}

// --- LogicFlow Custom Vue Node ---
// 使用 @logicflow/vue-node-registry 注册 Vue 节点
// TeleportContainer 用于渲染 Vue 节点
const TeleportContainer = getTeleport()
const flowId = ref('')

class CustomNodeModel extends VueNodeModel {
  initNodeData(data: any) {
    super.initNodeData(data)
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    if (Number.isFinite(propWidth) && propWidth > 0) this.width = Math.max(220, propWidth)
    if (Number.isFinite(propHeight) && propHeight > 0) this.height = Math.max(100, propHeight)
    if (!this.width) this.width = 220
    if (!this.height) this.height = 100
    if (this.type === 'condition_judgment') {
      this.width = Math.max(220, this.width)
      this.height = Math.max(100, this.height)
    }
  }

  getDefaultAnchor() {
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    if (this.type !== 'condition_judgment') {
      return super.getDefaultAnchor()
    }
    const offsets = buildConditionAnchorOffsets(this.properties as Record<string, any>, this.width, this.height)
    return buildConditionAnchorsFromOffsets(offsets, this.x, this.y)
  }

  setAttributes() {
    super.setAttributes()
    if (!Number.isFinite(this.x)) this.x = 200
    if (!Number.isFinite(this.y)) this.y = 200
    const propWidth = Number((this.properties as Record<string, any>)?.width)
    const propHeight = Number((this.properties as Record<string, any>)?.height)
    if (Number.isFinite(propWidth) && propWidth > 0) this.width = Math.max(220, propWidth)
    if (Number.isFinite(propHeight) && propHeight > 0) this.height = Math.max(100, propHeight)
    if (this.type === 'condition_judgment') {
      const fixedWidth = Number.isFinite(propWidth) && propWidth > 0 ? Math.max(220, propWidth) : Math.max(220, this.width)
      const fixedHeight = Number.isFinite(propHeight) && propHeight > 0 ? Math.max(100, propHeight) : Math.max(100, this.height)
      this.width = fixedWidth
      this.height = fixedHeight
      const offsets = buildConditionAnchorOffsets(this.properties as Record<string, any>, this.width, this.height)
      this.anchorsOffset = offsets
    }
  }
}

// --- Custom Glow Edge ---
class GlowEdgeModel extends PolylineEdgeModel {
  initEdgeData(data: any) {
    super.initEdgeData(data)
    this.offset = 20 // Orthogonal routing offset
  }

  getEdgeStyle() {
    const style = super.getEdgeStyle()
    style.stroke = '#409eff' // Use visible stroke for better performance
    style.strokeWidth = 2
    return style
  }
}

class GlowEdgeView extends PolylineEdge {
  // Use default rendering for better performance
  // The glow effect is achieved via CSS instead of multiple SVG paths
}

// --- Stores & Refs ---
const lfContainer = ref<HTMLDivElement | null>(null)
const lfInstance = ref<LogicFlow | null>(null)
const dragGhost = ref<HTMLDivElement | null>(null)
const sortedScenarios = computed(() => {
  return [...scenarioStore.scenarios].sort((a, b) => {
    const timeA = a.updatedAt ? new Date(a.updatedAt).getTime() : 0
    const timeB = b.updatedAt ? new Date(b.updatedAt).getTime() : 0
    return timeB - timeA
  })
})
const formatTime = (time?: string) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}
watch(() => currentScenario.value, (val) => {
  if (val) currentScenarioId.value = val.id
})

// State
const selectedNode = ref<any>(null)
const selectedEdge = shallowRef<any>(null)
const isDeleteConfirming = ref(false)
const edgeOutputPort = ref('')
const edgeInputPort = ref('')
const isSyncingEdgePorts = ref(false)
// 跟踪条件节点的输出端口，用于检测变更并同步连线
const lastConditionOutputs = ref<Map<string, Array<{ name: string; label: string }>>>(new Map())
// 判断当前选中的边是否来自判断组件
const isEdgeFromCondition = computed(() => {
  if (!selectedEdge.value || !lfInstance.value) return false
  const sourceNode = lfInstance.value.getNodeModelById(selectedEdge.value.sourceNodeId)
  return sourceNode?.type === 'condition_judgment'
})
// 获取条件连线的条件标签
const conditionEdgeLabel = computed(() => {
  if (!isEdgeFromCondition.value || !selectedEdge.value || !lfInstance.value) return ''
  const sourceNode = lfInstance.value.getNodeModelById(selectedEdge.value.sourceNodeId)
  if (!sourceNode) return ''
  const outputs = getConditionOutputPorts(sourceNode.properties as Record<string, any>)
  const output = outputs.find((o: any) => o.name === edgeOutputPort.value)
  return output?.label || edgeOutputPort.value
})
const canvasScale = ref(1)
const scaleOptions = [0.5, 0.75, 1, 1.25, 1.5]

// Drag State
const ghostIcon = shallowRef(Collection)
const ghostText = ref('Component')

// Filtered Scenarios
const filteredScenarios = computed(() => {
  if (!scenarioSearch.value) return scenarioStore.scenarios
  return scenarioStore.scenarios.filter((s) => s.name.includes(scenarioSearch.value))
})

// Icons Mapping - synced with CustomNode.vue iconMap
const iconMap: Record<string, any> = {
  // Data sources
  flight_data_source: Document,
  csv_data_source: DataLine,
  static_data: Document,
  api_call: Connection,
  api_data: Connection,
  data_process: Setting,
  initialization: Setting,
  // Entity components
  flight_generator: Ship,
  aircraft_generator: Ship,
  entity_generator: Ship,
  entity_destroyer: Delete,
  entity_update: Setting,
  destroyer: Delete,
  // Algorithm components
  runway_manager: Location,
  stand_manager: Location,
  gate_manager: Location,
  path_follower: Connection,
  pathfinder: Connection,
  path_planning: Connection,
  collision_detection: Monitor,
  state_update: Setting,
  resource_coordinate: Location,
  // Flow components
  condition_judgment: Split,
  loop_execution: Refresh,
  // Output components
  custom_logic: Setting,
  statistics_collector: TrendCharts,
  result_writer: Document,
  Box: Collection,
  Folder: Collection,
  Database: DataLine,
  Cpu: Setting,
  Layers: Collection,
  Grid: DataLine,
  Image: PictureFilled,
  FileText: Document,
  Settings: Setting,
  Cloud: Connection,
  MapPin: Location,
  Route: Connection,
  GitBranch: Split,
  RefreshCw: Refresh,
  Trash2: Delete,
  Plane: Ship,
  Activity: TrendCharts,
  Zap: Monitor
}

const getIconForType = (type: string) => {
  const compIcon = components.value.find((comp) => comp.id === type)?.icon
  if (compIcon && compIcon in iconMap) {
    return iconMap[compIcon as keyof typeof iconMap]
  }
  return iconMap[type] || Collection
}

const hookList = [
  { key: 'init', label: 'Initialize', desc: '组件实例化时' },
  { key: 'start', label: 'Start', desc: '仿真开始时' },
  { key: 'update', label: 'Update', desc: '仿真时钟推进时' },
  { key: 'lateUpdate', label: 'LateUpdate', desc: 'Update 完成后' },
  { key: 'pause', label: 'Pause', desc: '仿真暂停时' },
  { key: 'resume', label: 'Resume', desc: '仿真恢复时' },
  { key: 'stop', label: 'Stop', desc: '仿真停止时' },
  { key: 'destroy', label: 'Destroy', desc: '组件销毁时' }
]

const createDefaultHooks = () => ({
  init: '',
  start: '',
  update: '',
  lateUpdate: '',
  pause: '',
  resume: '',
  stop: '',
  destroy: ''
})

const normalizeHooks = (hooks: Record<string, any> | undefined) => {
  const normalized = {
    ...createDefaultHooks(),
    ...(hooks || {})
  }
  // 兼容旧数据：如果是数组则取第一个元素
  Object.keys(normalized).forEach((key) => {
    if (Array.isArray(normalized[key])) {
      normalized[key] = normalized[key][0] || ''
    }
  })
  // 兼容旧的 beforeExec 字段
  if (!normalized.start && hooks?.beforeExec) {
    normalized.start = Array.isArray(hooks.beforeExec) ? hooks.beforeExec[0] || '' : hooks.beforeExec
  }
  return normalized
}

// Code Editor State
const codeEditorVisible = ref(false)
const editingHook = ref<{ type: string; index: number } | null>(null)
const editingCode = ref('')
const editorLanguage = ref(localStorage.getItem('sc_editor_lang') || 'java')
const languageOptions = [
  { label: 'Java', value: 'java' },
  { label: 'Python', value: 'python' },
  { label: 'JavaScript', value: 'javascript' }
]

const javaKeywords = [
  'abstract',
  'assert',
  'boolean',
  'break',
  'byte',
  'case',
  'catch',
  'char',
  'class',
  'const',
  'continue',
  'default',
  'do',
  'double',
  'else',
  'enum',
  'extends',
  'final',
  'finally',
  'float',
  'for',
  'goto',
  'if',
  'implements',
  'import',
  'instanceof',
  'int',
  'interface',
  'long',
  'native',
  'new',
  'package',
  'private',
  'protected',
  'public',
  'return',
  'short',
  'static',
  'strictfp',
  'super',
  'switch',
  'synchronized',
  'this',
  'throw',
  'throws',
  'transient',
  'try',
  'void',
  'volatile',
  'while'
]

const javascriptKeywords = [
  'await',
  'break',
  'case',
  'catch',
  'class',
  'const',
  'continue',
  'debugger',
  'default',
  'delete',
  'do',
  'else',
  'export',
  'extends',
  'finally',
  'for',
  'function',
  'if',
  'import',
  'in',
  'instanceof',
  'let',
  'new',
  'return',
  'super',
  'switch',
  'this',
  'throw',
  'try',
  'typeof',
  'var',
  'void',
  'while',
  'with',
  'yield'
]

const extensions = computed(() => {
  const completionSources = [completeAnyWord]
  if (editorLanguage.value === 'java') {
    completionSources.unshift(completeFromList(javaKeywords))
  } else if (editorLanguage.value === 'javascript') {
    completionSources.unshift(completeFromList(javascriptKeywords))
  }

  const exts = [
    oneDark,
    autocompletion({
      activateOnTyping: true,
      override: completionSources
    }),
    closeBrackets(),
    keymap.of([...closeBracketsKeymap, ...completionKeymap])
  ]
  if (editorLanguage.value === 'java') exts.push(java())
  else if (editorLanguage.value === 'python') exts.push(python())
  else if (editorLanguage.value === 'javascript') exts.push(javascript())
  return exts
})

const editingTarget = ref<'hook' | 'prop'>('hook')

const availableDataNodes = computed(() => {
  if (!lfInstance.value) return []
  return lfInstance.value.getGraphData().nodes
    .filter((n: any) => n.id !== selectedNode.value?.id && (n.type.includes('data') || n.type.includes('source')))
    .map((n: any) => ({
      id: n.id,
      name: n.properties?.name || n.text?.value || n.type
    }))
})

const addGlobalInput = () => {
   if (!selectedNode.value) return
   if (!selectedNode.value.properties.globalInputs) selectedNode.value.properties.globalInputs = []
   selectedNode.value.properties.globalInputs.push('')
}

const removeGlobalInput = (index: number) => {
   if (!selectedNode.value?.properties?.globalInputs) return
   selectedNode.value.properties.globalInputs.splice(index, 1)
}

const openCodeEditor = (key: string, idx: number, target: 'hook' | 'prop' = 'hook') => {
  if (!selectedNode.value) return
  editingHook.value = { type: key, index: idx }
  editingTarget.value = target
  if (target === 'hook') {
    editingCode.value = selectedNode.value.properties.hooks?.[key] || ''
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
    } else {
      selectedNode.value.properties[editingHook.value.type] = editingCode.value
      updateNodeData()
    }
  }
  codeEditorVisible.value = false
}

const onLanguageChange = (val: string) => {
  localStorage.setItem('sc_editor_lang', val)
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

const parseParamsText = (paramsText: string) => {
  if (!paramsText) return []
  try {
    const parsed = JSON.parse(paramsText)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

// Property Drawer Control
const showPropertyDrawer = computed({
  get: () => !!(selectedNode.value || selectedEdge.value),
  set: (val) => {
    if (!val) closePropertyPanel()
  }
})

// --- Actions ---

const zoom = (factor: number) => {
  if (!lfInstance.value) return
  canvasScale.value = Math.min(Math.max(canvasScale.value * factor, 0.2), 3)
  lfInstance.value.zoom(canvasScale.value)
}

const resetZoom = () => {
  if (!lfInstance.value) return
  canvasScale.value = 1
  lfInstance.value.zoom(1)
}

const sanitizeGraphData = (data: { nodes?: any[]; edges?: any[] } | null) => {
  if (!data) return { nodes: [], edges: [] }
  const invalidNodes: Array<{ id: any; type: any; x: any; y: any }> = []
  const nodes = (data.nodes || []).filter((node: any) => {
    const x = Number(node?.x)
    const y = Number(node?.y)
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      invalidNodes.push({ id: node?.id, type: node?.type, x: node?.x, y: node?.y })
      return false
    }
    node.x = x
    node.y = y
    return true
  })
  if (invalidNodes.length) {
    console.warn('[LogicFlow] Dropped nodes with invalid positions', invalidNodes)
  }
  const nodeIds = new Set(nodes.map((node: any) => node.id))
  const edges = (data.edges || []).filter((edge: any) => nodeIds.has(edge.sourceNodeId) && nodeIds.has(edge.targetNodeId))
  return { nodes, edges }
}

// Switch between initFlow and simFlow modes
const switchFlowMode = (mode: 'init' | 'sim') => {
  if (mode === flowMode.value || !lfInstance.value) return

  // Save current flow data to cache
  const currentData = lfInstance.value.getGraphData()
  if (flowMode.value === 'init') {
    cachedFlowData.initFlow = {
      nodes: currentData.nodes || [],
      edges: currentData.edges || []
    }
  } else {
    cachedFlowData.simFlow = {
      nodes: currentData.nodes || [],
      edges: currentData.edges || []
    }
  }

  // Switch mode
  flowMode.value = mode

  scenarioStore.fetchComponents(mode)

  // Load the target flow data
  const targetData = mode === 'init' ? cachedFlowData.initFlow : cachedFlowData.simFlow
  if (targetData) {
    lfInstance.value.render(sanitizeGraphData(targetData))
  } else {
    lfInstance.value.clearData()
  }

  // Clear selection
  closePropertyPanel()
}

const openCreate = () => {
  form.name = ''
  form.description = ''
  createDialog.value = true
}

const createScenario = async () => {
  if (!form.name) return ElMessage.warning('请输入场景名称')
  const res = await scenarioStore.createScenario({ name: form.name, description: form.description })
  createDialog.value = false
  onSelectScenario(res.id, false) // Don't close manager dialog
  ElMessage.success('创建成功')
}

const removeScenario = async (id: string) => {
  await scenarioStore.deleteScenario(id)
  if (currentScenario.value?.id === id) {
    currentScenario.value = null
    lfInstance.value?.clearData()
  }
}

const onSelectScenario = (id: string, closeDialog: boolean = false) => {
  const s = scenarioStore.scenarios.find((i) => i.id === id)
  if (s) {
    currentScenario.value = JSON.parse(JSON.stringify(s))
    currentScenarioImageSource.value = s.imageSourceId
    // Reset flow mode to simFlow when switching scenarios
    flowMode.value = 'sim'
    // Clear cached flow data
    cachedFlowData.initFlow = null
    cachedFlowData.simFlow = null
    const initFlow = currentScenario.value.config?.initFlow || []
    const simFlow = currentScenario.value.config?.simFlow || currentScenario.value.config?.components || []
    ;[...initFlow, ...simFlow].forEach((comp: any) => {
      normalizeComponentRefs(comp.properties || {}, comp.type)
      if (!comp.properties) comp.properties = {}
      comp.properties.hooks = normalizeHooks(comp.properties.hooks)
      if (comp.type === 'condition_judgment' && !comp.properties.conditions) {
        comp.properties.conditions = []
      }
    })
    loadScenarioToLf(currentScenario.value)
    // Only close dialog if explicitly requested
    if (closeDialog) {
      scenarioManagerVisible.value = false
    }
  }
}

const onImageSourceChange = () => {
  if (currentScenario.value) {
    currentScenario.value.imageSourceId = currentScenarioImageSource.value
  }
}

const getConditionOutputPorts = (nodeProps: Record<string, any> | undefined) => {
  const conditions = nodeProps?.conditions || []
  if (!conditions.length) return []
  const outputs = conditions.map((cond: any, idx: number) => {
    const rawName = cond?.output || `onCondition_${idx + 1}`
    const name = rawName.startsWith('on') ? rawName : `on${rawName}`
    const label = cond?.label || `条件 ${idx + 1}`
    return { name, label }
  })
  return outputs
}

// 缓存的边输出/输入端口选项 - 避免模板中重复调用函数导致递归更新
const cachedEdgeOutputOptions = ref<Array<{ name: string; label: string }>>([])
const cachedEdgeInputOptions = ref<Array<{ name: string; label: string }>>([])
// 缓存的可用节点列表 - 用于 component_ref 类型的选择器
const cachedAvailableNodes = ref<Array<{ id: string; name: string }>>([])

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
    return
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

// --- Drag & Drop ---

const onDragStart = (e: DragEvent, comp: any) => {
  const data = JSON.stringify({ type: comp.id, name: comp.name })
  e.dataTransfer?.setData('text/plain', data)

  // Set Ghost
  ghostText.value = comp.name
  ghostIcon.value = getIconForType(comp.id)
  if (dragGhost.value) {
    e.dataTransfer?.setDragImage(dragGhost.value, 20, 20)
  }
}

const onDragEnd = () => {
  // Cleanup if needed
}

const onDropNodeFromSidebar = (e: DragEvent) => {
  e.preventDefault()
  const data = e.dataTransfer?.getData('text/plain')
  if (!data) return
  const rect = lfContainer.value?.getBoundingClientRect()
  const payload = JSON.parse(data)

  onDropNode({
    ...payload,
    x: rect ? e.clientX - rect.left : 200,
    y: rect ? e.clientY - rect.top : 200
  })
}

const onDropNode = (payload: any) => {
  const id = `${payload.type}_${Date.now()}`
  // 生成唯一编码
  let code = generateUniqueCode(payload.type)
  while (!isCodeUnique(code)) {
    code = generateUniqueCode(payload.type)
  }
  const properties: Record<string, any> = {
    name: getComponentName(payload.type), // 使用组件中文名称作为默认名称
    code, // 唯一编码
    type: payload.type,
    hooks: createDefaultHooks()
  }
  // Initialize conditions array for condition_judgment
  if (payload.type === 'condition_judgment') {
    properties.conditions = [
      {
        field: '',
        operator: '==',
        value: '',
        label: '条件 1',
        output: 'onCondition_1'
      }
    ]
    properties.matchMode = 'first'
  }
  if (payload.type === 'aircraft_generator') {
    properties.dataSource = {
      ref: '',
      method: 'getData',
      params: [],
      paramsText: '[]'
    }
    properties.dataProcess = ''
  }
  normalizeComponentRefs(properties, payload.type)

  lfInstance.value?.addNode({
    id,
    type: payload.type,
    x: Number.isFinite(payload.x) ? payload.x : 200,
    y: Number.isFinite(payload.y) ? payload.y : 200,
    properties
  })
}

const onHookDragStart = (e: DragEvent, hookType: string, index: number) => {
  e.dataTransfer?.setData('text/plain', JSON.stringify({ hookType, index }))
  e.dataTransfer!.effectAllowed = 'move'
}

const onHookDrop = (e: DragEvent, targetHookType: string, targetIndex: number) => {
  const data = e.dataTransfer?.getData('text/plain')
  if (!data) return
  try {
    const { hookType, index } = JSON.parse(data)
    if (hookType !== targetHookType) return // Prevent dragging between different hooks for now

    const hooks = selectedNode.value.properties.hooks[hookType]
    const item = hooks[index]
    hooks.splice(index, 1)
    hooks.splice(targetIndex, 0, item)
    updateNodeData()
  } catch (err) {
    console.error(err)
  }
}

// --- Hooks Management ---
// 每个生命周期只能有一个 hook，存储为字符串而非数组
const setHook = (type: string, value: string) => {
  if (!selectedNode.value?.properties) return
  if (!selectedNode.value.properties.hooks) {
    selectedNode.value.properties.hooks = {}
  }
  selectedNode.value.properties.hooks[type] = value
}

const clearHook = (type: string) => {
  if (!selectedNode.value?.properties?.hooks) return
  selectedNode.value.properties.hooks[type] = ''
}

// --- Condition Management for condition_judgment ---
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

const onConditionDragStart = (e: DragEvent, index: number) => {
  e.dataTransfer?.setData('text/plain', JSON.stringify({ type: 'condition', index }))
  e.dataTransfer!.effectAllowed = 'move'
}

const onConditionDrop = (e: DragEvent, targetIndex: number) => {
  const data = e.dataTransfer?.getData('text/plain')
  if (!data) return
  try {
    const { type, index } = JSON.parse(data)
    if (type !== 'condition') return

    const conditions = selectedNode.value.properties.conditions
    const item = conditions[index]
    conditions.splice(index, 1)
    conditions.splice(targetIndex, 0, item)
    updateNodeData()
  } catch (err) {
    console.error(err)
  }
}

const updateNodeData = () => {
  if (!lfInstance.value || !selectedNode.value) return

  // 校验编码唯一性
  const code = selectedNode.value.properties?.code
  if (code && !isCodeUnique(code, selectedNode.value.id)) {
    ElMessage.error('编码已存在，请使用其他编码')
    return
  }

  // 校验航空器生成组件的位置参数必填和模板语法
  if (selectedNode.value.type === 'aircraft_generator') {
    const dataSource = selectedNode.value.properties?.dataSource?.ref
    if (!dataSource) {
      ElMessage.error('源数据为必填项')
      return
    }
  }

  // 条件判断节点：检测输出端口变更并同步连线
  if (selectedNode.value.type === 'condition_judgment') {
    const nodeId = selectedNode.value.id
    const newOutputs = getConditionOutputPorts(selectedNode.value.properties)
    const oldOutputs = lastConditionOutputs.value.get(nodeId) || []
    
    // 查找所有从该节点出发的边
    const graphData = lfInstance.value.getGraphData()
    const outgoingEdges = (graphData.edges || []).filter((e: any) => e.sourceNodeId === nodeId)
    
    // 同步边的输出端口和文本
    outgoingEdges.forEach((edge: any) => {
      const edgeModel = lfInstance.value!.getEdgeModelById(edge.id)
      if (!edgeModel) return
      
      const currentOutputPort = edge.properties?.outputPort
      if (!currentOutputPort) return
      
      // 查找旧输出中对应的项
      const oldOutput = oldOutputs.find((o) => o.name === currentOutputPort)
      if (!oldOutput) return
      
      // 查找新输出中相同位置或相同name的项
      const oldIndex = oldOutputs.findIndex((o) => o.name === currentOutputPort)
      const newOutput = newOutputs[oldIndex] || newOutputs.find((o) => o.name === currentOutputPort)
      
      if (newOutput && (newOutput.name !== currentOutputPort || newOutput.label !== oldOutput.label)) {
        // 输出端口名称或标签发生变化，更新边
        edgeModel.updateText(newOutput.label)
        edgeModel.setProperties({
          ...edge.properties,
          outputPort: newOutput.name
        })
      }
    })
    
    // 更新缓存
    lastConditionOutputs.value.set(nodeId, [...newOutputs])
  }

  // Update the LogicFlow model
  lfInstance.value.setProperties(selectedNode.value.id, {
    ...selectedNode.value.properties
  })
  // Also trigger re-render of Vue node if needed by updating 'name' in properties
  if (selectedNode.value.type === 'condition_judgment') {
    lfInstance.value.getNodeModelById(selectedNode.value.id)?.setProperties({ ...selectedNode.value.properties })
  }

  ElMessage.success('已应用更改')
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
  if (sourceNode?.type === 'condition_judgment') {
    const outputs = getConditionOutputPorts(sourceNode.properties as Record<string, any>)
    label = outputs.find((item) => item.name === outputPort)?.label || outputPort
  } else {
    const outputs = getLifecycleOutputs()
    label = outputs.find((item) => item.name === outputPort)?.label || outputPort
  }
  edgeModel.updateText(label)
  edgeModel.setProperties({
    ...edgeModel.properties,
    outputPort
  })
}

const saveScenario = async () => {
  if (!currentScenario.value || !lfInstance.value) return
  const convertLfDataToComponents = (lfData: { nodes: any[]; edges: any[] }, flowLabel: string) => {
    const errors: string[] = []
    const incomingCount: Record<string, number> = {}
    const outgoingCount: Record<string, number> = {}

    ;(lfData.edges || []).forEach((e: any) => {
      outgoingCount[e.sourceNodeId] = (outgoingCount[e.sourceNodeId] || 0) + 1
      incomingCount[e.targetNodeId] = (incomingCount[e.targetNodeId] || 0) + 1
    })

    const nodes = (lfData.nodes || []).map((n: any) => {
      const props = n.properties || {}
      Object.values(props).forEach((prop: any) => {
        if (prop && typeof prop === 'object' && 'paramsText' in prop) {
          prop.params = parseParamsText(prop.paramsText)
          delete prop.paramsText
        }
      })

      props.hooks = normalizeHooks(props.hooks)

      const compDef = components.value.find((c) => c.id === n.type)
      if (compDef?.properties) {
        compDef.properties.forEach((propDef: any) => {
          const value = props[propDef.name]
          if (propDef.required && (value === undefined || value === null || value === '')) {
            errors.push(`${flowLabel}：${props.name || n.type} 缺少 ${propDef.label}`)
          }
          if (propDef.type === 'json' && typeof value === 'string' && value.trim()) {
            try {
              props[propDef.name] = JSON.parse(value)
            } catch {
              errors.push(`${flowLabel}：${props.name || n.type} ${propDef.label} 不是合法 JSON`)
            }
          }
        })
      }

      if (n.type === 'condition_judgment' && !(props.conditions || []).length) {
        errors.push(`${flowLabel}：${props.name || n.type} 需要至少一个条件输出`)
      }

      // 航空器生成组件位置参数校验
  if (n.type === 'aircraft_generator') {
    const dataSource = props.dataSource?.ref
    if (!dataSource) {
      errors.push(`${flowLabel}：${props.name || n.type} 源数据为必填项`)
    }
  }

      if (compDef?.inputs?.length && !incomingCount[n.id]) {
        errors.push(`${flowLabel}：${props.name || n.type} 缺少输入连接`)
      }
  if (n.type === 'condition_judgment') {
    const outputCount = (props.conditions || []).length
    if (outputCount && !outgoingCount[n.id]) {
      errors.push(`${flowLabel}：${props.name || n.type} 缺少输出连接`)
    }
  }

      return {
        id: n.id,
        type: n.type,
        name: props.name || n.text?.value || n.type,
        position: { x: n.x, y: n.y },
        properties: props,
        connections: []
      }
    })

    ;(lfData.edges || []).forEach((e: any) => {
      const source = nodes.find((n: any) => n.id === e.sourceNodeId)
      if (source) {
        source.connections = source.connections || []
        source.connections.push({
          output: e.properties?.outputPort || e.text?.value || e.text || 'output',
          target: e.targetNodeId,
          input: e.properties?.inputPort || 'onInput'
        })
      }
    })

    nodes.forEach((node: any) => {
      normalizeComponentRefs(node.properties, node.type)
    })

    return { nodes, errors }
  }

  // Save current canvas to the appropriate cache
  const currentData = lfInstance.value.getGraphData()
  if (flowMode.value === 'init') {
    cachedFlowData.initFlow = {
      nodes: currentData.nodes || [],
      edges: currentData.edges || []
    }
  } else {
    cachedFlowData.simFlow = {
      nodes: currentData.nodes || [],
      edges: currentData.edges || []
    }
  }

  // Convert both flows to component format
  const initFlowResult = cachedFlowData.initFlow ? convertLfDataToComponents(cachedFlowData.initFlow, '初始化流程') : { nodes: [], errors: [] }
  const simFlowResult = cachedFlowData.simFlow ? convertLfDataToComponents(cachedFlowData.simFlow, '仿真流程') : { nodes: [], errors: [] }

  const errors = [...initFlowResult.errors, ...simFlowResult.errors]
  if (errors.length) {
    ElMessage.warning(errors[0])
    return
  }

  const payload = {
    name: currentScenario.value.name,
    description: currentScenario.value.description,
    imageSourceId: currentScenarioImageSource.value,
    config: {
      ...currentScenario.value.config,
      imageSourceId: currentScenarioImageSource.value,
      initFlow: initFlowResult.nodes,
      simFlow: simFlowResult.nodes,
      // Keep components for backward compatibility (use simFlow)
      components: simFlowResult.nodes
    }
  }

  await scenarioStore.updateScenario(currentScenario.value.id, payload)
  ElMessage.success('已保存')
  await scenarioStore.fetchScenarios()
}

// --- Utils ---
const getComponentProps = (type: string) => {
  const comp = components.value.find((c) => c.id === type)
  return comp?.properties || []
}

const getLifecycleOutputs = () => {
  return hookList.map((hook) => ({ name: hook.key, label: hook.label }))
}

const getSourceOutputs = (nodeId: string) => {
  if (!lfInstance.value) return []
  const data = lfInstance.value.getGraphData()
  const node = (data.nodes || []).find((n: any) => n.id === nodeId)
  if (!node) return []
  const comp = components.value.find((c) => c.id === node.type)
  if (node.type === 'condition_judgment') {
    return getConditionOutputPorts(node.properties)
  }
  return getLifecycleOutputs()
}

const getTargetInputs = (nodeId: string) => {
  if (!lfInstance.value) return []
  const data = lfInstance.value.getGraphData()
  const node = (data.nodes || []).find((n: any) => n.id === nodeId)
  if (!node) return []
  const comp = components.value.find((c) => c.id === node.type)
  return comp?.inputs || [{ name: 'onInput', label: '默认输入' }]
}

const getAvailableNodes = (excludeId: string) => {
  if (!lfInstance.value) return []
  return lfInstance.value
    .getGraphData()
    .nodes.filter((n: any) => n.id !== excludeId)
    .map((n: any) => ({
      id: n.id,
      name: n.properties?.name || n.text?.value || n.type
    }))
}

const isDynamicParamField = (prop: any) => {
  return (
    ['positionParam', 'targetParam', 'matchField', 'dataProcess'].includes(prop.name) ||
    prop.description?.includes('${flightData.') ||
    prop.description?.includes('${baseData.') ||
    prop.description?.includes('${input.')
  )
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

// Reuse existing helpers
const normalizeComponentRefs = (props: Record<string, any>, componentId: string) => {
  props.hooks = normalizeHooks(props.hooks)
  if (props.inputKey && !props.globalInputs) {
    props.globalInputs = [props.inputKey]
    delete props.inputKey
  }
  if (props.outputKey && !props.globalOutput) {
    props.globalOutput = props.outputKey
    delete props.outputKey
  }
  if (componentId === 'aircraft_generator') {
    if (!props.dataSource) {
      props.dataSource = {
        ref: '',
        method: 'getData',
        params: [],
        paramsText: '[]'
      }
    }
    if (props.dataProcess === undefined) {
      props.dataProcess = ''
    }
  }
  // Initialize conditions for condition_judgment
  if (componentId === 'condition_judgment') {
    if (!props.conditions || !props.conditions.length) {
      props.conditions = [
        {
          field: '',
          operator: '==',
          value: '',
          label: '条件 1',
          output: 'onCondition_1'
        }
      ]
    }
    if (!props.matchMode) props.matchMode = 'first'
  }
  const comp = components.value.find((c) => c.id === componentId)
  if (!comp) return
  comp.properties?.forEach((prop: any) => {
    if (prop.type === 'json') {
      const existingValue = props[prop.name]
      if (existingValue && typeof existingValue === 'object') {
        props[prop.name] = JSON.stringify(existingValue, null, 2)
      }
    }
    if (prop.type !== 'component_ref') return
    const existing = props[prop.name]
    if (typeof existing === 'string' && existing.trim()) {
      props[prop.name] = {
        ref: existing,
        method: prop.default?.method || '',
        params: prop.default?.params || [],
        paramsText: JSON.stringify(prop.default?.params || [])
      }
      return
    }
    if (existing && typeof existing === 'object' && 'ref' in existing) {
      if (!('paramsText' in existing)) {
        existing.paramsText = JSON.stringify(existing.params || [])
      }
      if (!('method' in existing) || existing.method === undefined) {
        existing.method = prop.default?.method || ''
      }
      if (!('params' in existing)) {
        existing.params = prop.default?.params || []
      }
    } else {
      props[prop.name] = {
        ref: '',
        method: prop.default?.method || '',
        params: prop.default?.params || [],
        paramsText: JSON.stringify(prop.default?.params || [])
      }
    }
  })
}

// --- LogicFlow Init ---

const registeredNodeTypes = new Set<string>()
const registerComponentNodes = () => {
  if (!lfInstance.value) return
  components.value.forEach((comp: any) => {
    if (!comp?.id || registeredNodeTypes.has(comp.id)) return

    // 使用 vue-node-registry 注册 Vue 节点
    register({
      type: comp.id,
      component: CustomNode,
      model: CustomNodeModel
    }, lfInstance.value!)
    registeredNodeTypes.add(comp.id)
  })
}

const initLogicFlow = () => {
  if (!lfContainer.value) return
  const lf = new LogicFlow({
    container: lfContainer.value,
    grid: {
      size: 20,
      visible: true,
      type: 'dot',
      config: {
        color: 'rgba(100, 116, 139, 0.5)', // Visible slate-colored dots
        thickness: 2
      }
    },
    background: {
      backgroundColor: '#0f172a' // Use backgroundColor per LogicFlow docs
    },
    edgeType: 'glow-edge' // Use custom edge by default
  })

  lf.setTheme({
    anchorLine: {
      stroke: '#facc15',
      strokeWidth: 2,
      strokeDasharray: '6,4'
    },
    edgeText: {
      fill: '#e2e8f0',
      fontSize: 12,
      fontWeight: 500,
      background: {
        fill: '#0f172a',
        stroke: '#334155',
        radius: 4,
        height: 18
      }
    }
  })

  // Register custom edge
  lf.register({
    type: 'glow-edge',
    view: GlowEdgeView,
    model: GlowEdgeModel
  })

  lf.on('graph:rendered', ({ graphModel }) => {
    flowId.value = graphModel.flowId
  })

  lf.on('node:click', ({ data, isSelected }) => {
    selectedEdge.value = null
    selectedNode.value = { ...data } // Copy
    // Refresh refs
    normalizeComponentRefs(selectedNode.value.properties, selectedNode.value.type)
    // 缓存可用节点列表，避免模板中重复调用 getAvailableNodes
    cachedAvailableNodes.value = getAvailableNodes(data.id)
    // 条件节点：初始化输出端口缓存，用于检测变更
    if (data.type === 'condition_judgment') {
      const outputs = getConditionOutputPorts(data.properties || {})
      lastConditionOutputs.value.set(data.id, [...outputs])
    }
  })

  lf.on('edge:click', async ({ data }) => {
    selectedNode.value = null
    // 先设置同步标志，防止后续赋值触发 @change
    isSyncingEdgePorts.value = true
    selectedEdge.value = {
      id: data.id,
      sourceNodeId: data.sourceNodeId,
      targetNodeId: data.targetNodeId,
      outputPort: data.properties?.outputPort || data.text?.value || 'start',
      inputPort: data.properties?.inputPort || 'onInput'
    }
    await nextTick()
    const outputs = getSourceOutputs(data.sourceNodeId)
    const inputs = getTargetInputs(data.targetNodeId)
    // 缓存选项列表，避免模板中重复调用函数
    cachedEdgeOutputOptions.value = outputs
    cachedEdgeInputOptions.value = inputs
    const nextOutput = outputs.find((out) => out.name === selectedEdge.value.outputPort)?.name || outputs[0]?.name || 'start'
    const nextInput = inputs.find((inp) => inp.name === selectedEdge.value.inputPort)?.name || inputs[0]?.name || ''
    edgeOutputPort.value = nextOutput
    edgeInputPort.value = nextInput
    // 等待 Vue 完成响应式更新后再解除同步标志
    await nextTick()
    isSyncingEdgePorts.value = false
  })

  lf.on('edge:add', async ({ data }) => {
    const edgeModel = lf.getEdgeModelById(data.id)
    if (!edgeModel) return
    const sourceNode = lf.getNodeModelById(data.sourceNodeId)
    // 默认输出端口为 start（对应 Start 生命周期），判断组件除外
    const outputPort = data.sourceAnchorId || edgeModel.sourceAnchorId || (sourceNode?.type === 'condition_judgment' ? 'output' : 'start')
    const inputPort = data.targetAnchorId || 'onInput'
    
    // 判断组件：检查该条件输出是否已有连线，如有则删除新边
    if (sourceNode?.type === 'condition_judgment') {
      const graphData = lf.getGraphData()
      const existingEdge = (graphData.edges || []).find((e: any) => 
        e.id !== data.id && 
        e.sourceNodeId === data.sourceNodeId && 
        (e.properties?.outputPort || e.sourceAnchorId) === outputPort
      )
      if (existingEdge) {
        ElMessage.warning('该条件输出已有连线，每个条件只能连接一条边')
        lf.deleteEdge(data.id)
        return
      }
    }
    
    let label = outputPort
    if (sourceNode?.type === 'condition_judgment') {
      const outputs = getConditionOutputPorts(sourceNode.properties as Record<string, any>)
      label = outputs.find((item) => item.name === outputPort)?.label || outputPort
    } else {
      const outputs = getLifecycleOutputs()
      label = outputs.find((item) => item.name === outputPort)?.label || 'Start'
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
  })

  lf.on('blank:click', () => {
    closePropertyPanel()
  })

  // Mouse Move for Coordinates
  lf.on('blank:mousemove', ({ e }: any) => {
    // LogicFlow mouse event
    const point = lf.getPointByClient(e.clientX, e.clientY)
    cursorPosition.x = point.x
    cursorPosition.y = point.y
  })

  lf.clearData()
  lfInstance.value = lf
}

const loadScenarioToLf = (scenario: any) => {
  if (!lfInstance.value) return

  // Helper function to convert components to LogicFlow format
  const normalizePositionValue = (value: unknown, fallback: number) => {
    const num = typeof value === 'number' ? value : Number(value)
    return Number.isFinite(num) ? num : fallback
  }
  const convertComponentsToLfData = (components: any[]) => {
    const nodes = (components || []).map((c: any) => {
      const props = c.properties || {}
      normalizeComponentRefs(props, c.type)
      props.hooks = normalizeHooks(props.hooks)
      const position = c.position
      const x = Array.isArray(position)
        ? normalizePositionValue(position[0], 200)
        : normalizePositionValue(position?.x, 200)
      const y = Array.isArray(position)
        ? normalizePositionValue(position[1], 200)
        : normalizePositionValue(position?.y, 200)
      return {
        id: c.id,
        type: c.type,
        x,
        y,
        properties: props
      }
    })

    const edges = (components || []).flatMap((c: any) =>
      (c.connections || []).map((conn: any, i: number) => ({
        id: `${c.id}_edge_${i}`,
        type: 'glow-edge',
        sourceNodeId: c.id,
        targetNodeId: conn.target,
        text: conn.output,
        properties: { outputPort: conn.output, inputPort: conn.input || 'onInput' }
      }))
    )

    return sanitizeGraphData({ nodes, edges })
  }

  // Load initFlow data (from scenario.config.initFlow or empty)
  const initFlowComponents = scenario.config?.initFlow || []
  cachedFlowData.initFlow = convertComponentsToLfData(initFlowComponents)

  // Load simFlow data (from scenario.config.simFlow, fallback to components for backward compatibility)
  const simFlowComponents = scenario.config?.simFlow || scenario.config?.components || []
  cachedFlowData.simFlow = convertComponentsToLfData(simFlowComponents)

  // Render the current mode's flow
  const currentData = flowMode.value === 'init' ? cachedFlowData.initFlow : cachedFlowData.simFlow
  lfInstance.value.render(sanitizeGraphData(currentData))
}

// --- Lifecycle ---
const initData = async () => {
  await Promise.all([
    scenarioStore.fetchScenarios(),
    scenarioStore.fetchComponents(flowMode.value),
    imageStore.fetchImageSources()
  ])
  registerComponentNodes()
  if (scenarioStore.scenarios.length > 0) {
    onSelectScenario(scenarioStore.scenarios[0].id)
  }
}

watch(components, registerComponentNodes)

onMounted(() => {
  initLogicFlow()
  initData()
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<style>
/* Global styles for LogicFlow edges - simplified for performance */
.lf-polyline-edge path {
  filter: drop-shadow(0 0 3px rgba(24, 144, 255, 0.5));
}

/* Dragging preview edge (anchor line) */
.logicflow-container :deep(.lf-anchor-line path) {
  stroke: #facc15 !important;
  stroke-width: 2 !important;
  stroke-dasharray: 6 4 !important;
}
</style>

<style scoped>
/* Page Layout */
.scenario-page {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--app-bg-color);
  color: var(--text-color);
}

/* Top Navigation Bar */
.top-nav-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--header-bg);
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  font-size: 18px;
  color: var(--text-color-secondary);
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
}

.brand-icon {
  font-size: 24px;
  color: var(--primary-color);
}

.brand-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--primary-color);
  letter-spacing: 1px;
}

.nav-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.scenario-selector {
  display: flex;
  align-items: center;
  gap: 8px;
}

.scenario-dropdown {
  width: 220px;
}

.add-scenario-btn {
  padding: 8px;
  height: 32px;
}

.scenario-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.scenario-option-name {
  font-weight: 500;
  color: var(--text-color);
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.scenario-option-time {
  font-size: 11px;
  color: var(--text-color-secondary);
}

/* Step Progress */
.step-progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--border-color);
  color: var(--text-color-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.step.active .step-dot {
  background: var(--primary-color);
  color: #fff;
}

.step.completed .step-dot {
  background: var(--success-color, #67c23a);
  color: #fff;
}

.step-label {
  font-size: 13px;
  color: var(--text-color-secondary);
}

.step.active .step-label {
  color: var(--primary-color);
  font-weight: 500;
}

.step-line {
  width: 40px;
  height: 2px;
  background: var(--border-color);
}

/* Main Content */
.main-content {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  position: relative;
}

/* Canvas Area */
.canvas-area {
  flex: 1;
  position: relative;
  height: 100%;
  min-height: 0; /* Allow flex shrinking for proper absolute child bounds */
  background: #0f172a; /* Dark background */
  overflow: hidden;
}

.logicflow-container {
  width: 100%;
  height: 100%;
  background-color: #0f172a; /* Ensure dark background */
}

/* Override LogicFlow internal background to ensure dark theme */
.logicflow-container :deep(.lf-background) {
  background-color: #0f172a !important;
}

.logicflow-container :deep(.lf-grid) {
  background-image: radial-gradient(circle, rgba(100, 116, 139, 0.5) 1px, transparent 1px) !important;
  background-size: 20px 20px !important;
}

/* Floating Resource Panel */
.floating-resource-panel {
  position: absolute;
  top: 16px;
  left: 16px;
  bottom: 16px;
  z-index: 100;
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
  height: auto;
  max-height: calc(100% - 32px); /* parent height - margins */
}

.floating-resource-panel.collapsed {
  left: -260px;
}

.panel-content {
  width: 240px;
  max-height: 100%;
  min-height: 0;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

.panel-title {
  padding: 12px 16px;
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-color);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.panel-search {
  padding: 8px 12px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(71, 85, 105, 0.3);
}

.library-content {
  flex: 1;
  min-height: 0; /* Allow flex shrinking */
  overflow-y: overlay;
  overflow-x: hidden;
  scrollbar-gutter: stable;
}

@supports not (overflow-y: overlay) {
  .library-content {
    overflow-y: auto;
  }
}

/* Scrollbar styling - only visible on hover/scroll */
.library-content::-webkit-scrollbar {
  width: 6px;
}

.library-content::-webkit-scrollbar-track {
  background: transparent;
}

.library-content::-webkit-scrollbar-thumb {
  background: transparent;
  border-radius: 3px;
  transition: background 0.3s ease;
}

.library-content:hover::-webkit-scrollbar-thumb,
.library-content:focus-within::-webkit-scrollbar-thumb,
.library-content:active::-webkit-scrollbar-thumb {
  background: rgba(100, 116, 139, 0.4);
}

.library-content::-webkit-scrollbar-thumb:hover {
  background: rgba(100, 116, 139, 0.5);
}

/* Component Collapse - Match ImageSourceView resource-collapse style */
.component-collapse {
  border: none;
  --el-collapse-header-bg-color: transparent;
  --el-collapse-content-bg-color: transparent;
}

.component-collapse :deep(.el-collapse-item__header) {
  background: transparent;
  border-bottom: 1px solid rgba(71, 85, 105, 0.3);
  color: var(--text-color-secondary);
  font-size: 12px;
  font-weight: 500;
  padding: 0 16px;
  height: 36px;
  line-height: 36px;
}

.component-collapse :deep(.el-collapse-item__header:hover) {
  color: var(--primary-color);
}

.component-collapse :deep(.el-collapse-item__header.is-active) {
  color: var(--primary-color);
}

.component-collapse :deep(.el-collapse-item__wrap) {
  background: transparent;
  border-bottom: none;
}

.component-collapse :deep(.el-collapse-item__content) {
  padding: 8px 12px 12px 12px;
  background: transparent;
}

.category-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 6px;
}

.component-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 10px 6px;
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(71, 85, 105, 0.4);
  border-radius: 6px;
  cursor: grab;
  transition: all 0.2s ease;
  min-height: 60px;
}

.component-card:hover {
  border-color: var(--primary-color);
  background: rgba(24, 144, 255, 0.1);
  box-shadow: 0 0 12px rgba(24, 144, 255, 0.2);
  transform: translateY(-1px);
}

.component-card:active {
  cursor: grabbing;
  transform: scale(0.98);
}

.component-icon {
  font-size: 22px;
  color: var(--text-color-secondary);
  margin-bottom: 4px;
  transition: color 0.2s;
}

.component-card:hover .component-icon {
  color: var(--primary-color);
}

.component-name {
  font-size: 10px;
  color: var(--text-color-secondary);
  text-align: center;
  line-height: 1.3;
  word-break: break-word;
}

/* Panel Toggle Button */
.panel-toggle-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  left: 0;
  z-index: 101;
  width: 20px;
  height: 60px;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-left: none;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-color-secondary);
  transition: all 0.3s ease;
}

.panel-toggle-btn.panel-open {
  left: 256px; /* 16px margin + 240px width */
}

.panel-toggle-btn:hover {
  color: var(--primary-color);
  background: rgba(24, 144, 255, 0.1);
}

/* Zoom Controls (Bottom Right) */
.zoom-controls {
  position: absolute;
  bottom: 16px;
  right: 16px; /* Moved to right */
  left: auto; /* Clear left if it was there */
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  background: rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  z-index: 90;
}

.zoom-value {
  font-size: 12px;
  color: var(--text-color-secondary);
  font-family: monospace;
  min-width: 40px;
  text-align: center;
  margin-right: 8px;
}

/* Canvas Info Overlay */
.canvas-info {
  position: absolute;
  bottom: 16px;
  left: 16px;
  display: flex;
  gap: 16px;
  padding: 6px 12px;
  background: rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  font-size: 11px;
  font-family: monospace;
  color: var(--text-color-secondary);
}

/* Flow Mode Toggle (Bottom Center) */
.flow-mode-toggle {
  position: absolute;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 90;
  background: rgba(15, 23, 42, 0.9);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 4px;
}

.flow-mode-toggle .el-button-group {
  display: flex;
}

.flow-mode-toggle .el-button {
  display: flex;
  align-items: center;
  gap: 4px;
}

.flow-mode-toggle .mr-1 {
  margin-right: 4px;
}

/* Zoom Controls Removed */

/* Property Drawer Styles */
:deep(.property-drawer) {
  background: #0F172A !important; /* 100% 不透明背景 */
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

/* Hooks Section (Existing) */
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
  /* flex-direction: column; */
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

.code-editor-dialog :deep(.el-dialog__body) {
  padding: 16px;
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

/* Scenario Manager Dialog (Existing) */
.scenario-mgr-layout {
  display: flex;
  height: 400px;
  gap: 20px;
}

/* Dark theme fix: Scenario dialog descriptions styling */
:global(.scenario-dialog .el-descriptions) {
  --el-descriptions-item-bordered-label-background: var(--card-bg, rgba(30, 41, 59, 0.6));
}

:global(.scenario-dialog .el-descriptions__label) {
  background-color: var(--card-bg, rgba(30, 41, 59, 0.6));
  color: var(--text-color-secondary, #94a3b8);
  border-color: var(--border-color, #334155);
}

:global(.scenario-dialog .el-descriptions__content) {
  background-color: transparent;
  color: var(--text-color, #f1f5f9);
  border-color: var(--border-color, #334155);
}

:global(.scenario-dialog .el-descriptions__body) {
  background-color: transparent;
}

:global(.scenario-dialog .el-descriptions .el-descriptions__cell) {
  border-color: var(--border-color, #334155) !important;
}

.mgr-sidebar {
  width: 240px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-color);
  padding-right: 20px;
}

.mgr-list {
  flex: 1;
  margin-top: 12px;
}

.mgr-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: all 0.2s;
}

.mgr-item:hover {
  background: var(--hover-bg);
}

.mgr-item.active {
  background: var(--active-bg);
  color: var(--primary-color);
}

.mgr-name {
  font-size: 13px;
  font-weight: 500;
}

.mgr-detail {
  flex: 1;
  padding: 10px;
}

.mgr-detail.empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.mgr-desc {
  color: var(--text-color-secondary);
  font-size: 13px;
  margin-bottom: 16px;
}

.mgr-actions {
  margin-top: 16px;
}

.new-scenario-btn {
  width: 100%;
  margin-top: 12px;
}

/* Ghost */
.drag-ghost {
  position: absolute;
  top: -9999px;
  left: -9999px;
  background: rgba(15, 23, 42, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid var(--primary-color);
  padding: 12px 16px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--text-color);
  z-index: 1000;
  box-shadow: 0 8px 24px rgba(24, 144, 255, 0.3);
}

.ref-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* Conditions Editor Styles */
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

/* Output prefix indicator */
.output-prefix {
  font-size: 11px;
  color: var(--primary-color, #1890ff);
  font-weight: 500;
  opacity: 0.7;
}

/* Field hint text */
.field-hint {
  font-size: 10px;
  color: var(--text-color-secondary, #94a3b8);
  margin-top: 4px;
  opacity: 0.8;
}

/* Utility */
.ml-1 {
  margin-left: 4px;
}
.ml-auto {
  margin-left: auto;
}
.text-primary {
  color: var(--primary-color);
}
.cursor-help {
  cursor: help;
}

/* Drawer wrapper to prevent overlay blocking canvas interactions */
.drawer-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 2000;
}
.drawer-wrapper :deep(.el-overlay) {
  position: absolute;
  background-color: transparent !important;
  pointer-events: none !important;
}
.drawer-wrapper :deep(.el-drawer) {
  pointer-events: auto;
}

/* Drawer no-mask overlay style */
:deep(.drawer-no-mask) {
  pointer-events: none !important;
  background: transparent !important;
}
</style>
