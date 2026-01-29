<template>
  <div class="drawer-wrapper">
    <el-drawer
      :model-value="visible"
      @update:model-value="$emit('update:visible', $event)"
      title="属性配置"
      direction="rtl"
      size="320px"
      :modal="false"
      :lock-scroll="false"
      :append-to-body="false"
      :with-header="true"
      class="property-drawer"
    >
      <el-tabs
        :model-value="propertyTab"
        @update:model-value="$emit('update:propertyTab', $event)"
        class="property-tabs"
      >
        <el-tab-pane name="basic" label="基础属性">
          <!-- Point Properties -->
          <div class="property-content" v-if="selectedPoint && selectedPath">
            <el-form label-position="top" size="small">
              <el-form-item label="所属路径">
                <el-input :value="selectedPath.name" disabled />
              </el-form-item>
              <el-form-item label="点索引">
                <el-input :value="selectedPointIndex" disabled />
              </el-form-item>
              <div class="form-row">
                <el-form-item label="X 坐标">
                  <el-input-number v-model="selectedPoint.x" :controls="false" />
                </el-form-item>
                <el-form-item label="Y 坐标">
                  <el-input-number v-model="selectedPoint.y" :controls="false" />
                </el-form-item>
              </div>
              <el-form-item label="插值类型">
                <el-radio-group v-model="pointTypeComputed" size="small">
                  <el-radio-button value="corner">折线</el-radio-button>
                  <el-radio-button value="smooth">平滑</el-radio-button>
                </el-radio-group>
              </el-form-item>
              <el-form-item v-if="isEndpoint" label="端点标签">
                <el-select
                  v-model="selectedPoint.tags"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  :reserve-keyword="false"
                  placeholder="添加标签"
                >
                  <el-option v-for="tag in existingTags" :key="tag" :label="tag" :value="tag" />
                </el-select>
              </el-form-item>
              <el-form-item label="路径宽度">
                <el-slider
                  v-model="selectedPath.width"
                  :min="1"
                  :max="30"
                  show-input
                  :show-input-controls="false"
                />
              </el-form-item>
              <div class="hint-box">
                <div class="hint-item"><kbd>Alt</kbd> + 点击路径 <span>插入新点</span></div>
                <div class="hint-item"><kbd>Delete</kbd> <span>删除当前点</span></div>
              </div>
              <el-button type="danger" @click="$emit('remove-point')" class="full-width-btn"
                >删除当前点</el-button
              >
            </el-form>
          </div>
          <!-- Path Properties -->
          <div class="property-content" v-else-if="selectedPath">
            <el-form label-position="top" size="small">
              <el-form-item label="路径名称">
                <el-input v-model="selectedPath.name" />
              </el-form-item>
              <el-form-item label="路径宽度">
                <el-slider
                  v-model="selectedPath.width"
                  :min="1"
                  :max="30"
                  show-input
                  :show-input-controls="false"
                />
              </el-form-item>
              <el-form-item label="点数量">
                <el-input :value="selectedPath.points.length" disabled />
              </el-form-item>
              <div class="hint-box">
                <div class="hint-item"><kbd>Alt</kbd> + 点击路径 <span>插入新点</span></div>
              </div>
              <el-button
                type="primary"
                @click="$emit('continue-path')"
                class="full-width-btn continue-draw-btn"
              >
                <el-icon class="mr-1"><EditPen /></el-icon>
                继续绘制
              </el-button>
              <el-button type="danger" @click="$emit('delete-path')" class="full-width-btn"
                >删除路径</el-button
              >
            </el-form>
          </div>
          <!-- Resource Properties -->
          <div class="property-content" v-else-if="selectedRes">
            <el-form label-position="top" size="small">
              <el-form-item label="资源 ID">
                <el-input v-model="selectedRes.id" disabled />
              </el-form-item>
              <el-form-item label="名称">
                <el-input v-model="selectedRes.name" />
              </el-form-item>
              <el-form-item label="类型">
                <el-input :value="selectedRes.type" disabled />
              </el-form-item>
              <div class="form-row">
                <el-form-item label="X 坐标">
                  <el-input-number v-model="selectedRes.position.x" :controls="false" />
                </el-form-item>
                <el-form-item label="Y 坐标">
                  <el-input-number v-model="selectedRes.position.y" :controls="false" />
                </el-form-item>
              </div>
              <el-divider>标题样式</el-divider>
              <div class="form-row">
                <el-form-item label="标题颜色">
                  <el-color-picker v-model="selectedRes.properties.titleColor" show-alpha />
                </el-form-item>
                <el-form-item label="标题位置">
                  <el-select v-model="selectedRes.properties.titlePosition" placeholder="选择位置">
                    <el-option label="顶部" value="top" />
                    <el-option label="底部" value="bottom" />
                    <el-option label="居中" value="center" />
                  </el-select>
                </el-form-item>
              </div>
              <template v-if="selectedRes.type !== 'runway'">
                <el-divider>图标样式</el-divider>
                <div class="form-row">
                  <el-form-item label="图标颜色">
                    <el-color-picker v-model="selectedRes.properties.iconColor" show-alpha />
                  </el-form-item>
                  <el-form-item label="图标大小">
                    <el-input-number
                      v-model="selectedRes.properties.iconScale"
                      :min="0.5"
                      :max="3"
                      :step="0.1"
                      :precision="1"
                    />
                  </el-form-item>
                </div>
              </template>
              <template v-if="selectedRes.type === 'runway'">
                <el-divider>跑道背景</el-divider>
                <el-form-item label="背景颜色">
                  <el-color-picker v-model="selectedRes.properties.backgroundColor" show-alpha />
                </el-form-item>
                <el-form-item label="背景图片">
                  <div class="bg-image-upload">
                    <el-button size="small" @click="$emit('trigger-runway-bg-upload')">
                      {{ selectedRes.properties.backgroundImage ? '更换图片' : '上传图片' }}
                    </el-button>
                    <el-button
                      v-if="selectedRes.properties.backgroundImage"
                      size="small"
                      type="danger"
                      text
                      @click="$emit('clear-runway-bg')"
                    >
                      清除
                    </el-button>
                  </div>
                  <div v-if="selectedRes.properties.backgroundImage" class="bg-preview">
                    <img :src="selectedRes.properties.backgroundImage" alt="背景预览" />
                  </div>
                </el-form-item>
                <el-form-item v-if="selectedRes.properties.backgroundImage" label="填充模式">
                  <el-radio-group v-model="selectedRes.properties.fillMode" size="small">
                    <el-radio-button value="stretch">拉伸</el-radio-button>
                    <el-radio-button value="tile">平铺</el-radio-button>
                  </el-radio-group>
                </el-form-item>
              </template>
              <el-divider>扩展属性</el-divider>
              <template v-for="p in extraProps(selectedRes.type)" :key="p.name">
                <el-form-item :label="p.label">
                  <el-input-number
                    v-if="p.type === 'number'"
                    v-model="selectedRes.properties[p.name]"
                    :controls="false"
                  />
                  <el-input v-else v-model="selectedRes.properties[p.name]" />
                </el-form-item>
              </template>
              <el-button type="danger" @click="$emit('delete-res')" class="full-width-btn"
                >删除资源</el-button
              >
            </el-form>
          </div>
        </el-tab-pane>
        <el-tab-pane name="advanced" label="高级设置">
          <div class="property-content">
            <el-form label-position="top" size="small">
              <el-form-item label="画布宽度">
                <el-input-number
                  v-model="stageCfg.width"
                  :min="800"
                  :max="4000"
                  :step="100"
                />
              </el-form-item>
              <el-form-item label="画布高度">
                <el-input-number
                  v-model="stageCfg.height"
                  :min="600"
                  :max="3000"
                  :step="100"
                />
              </el-form-item>
            </el-form>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { EditPen } from '@element-plus/icons-vue'
import type { ResourceItem, PathItem, PathPoint } from '@/types'

const props = defineProps<{
  visible: boolean
  propertyTab: 'basic' | 'advanced'
  selectedRes: ResourceItem | null
  selectedPath: PathItem | null
  selectedPoint: PathPoint | null
  selectedPointIndex: number | null
  existingTags: string[]
  isEndpoint: boolean
  stageCfg: { width: number; height: number; [key: string]: any }
  extraProps: (type: string) => any[]
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'update:propertyTab', val: 'basic' | 'advanced'): void
  (e: 'delete-res'): void
  (e: 'delete-path'): void
  (e: 'remove-point'): void
  (e: 'continue-path'): void
  (e: 'trigger-runway-bg-upload'): void
  (e: 'clear-runway-bg'): void
  (e: 'toggle-point-type', isSmooth: boolean): void
}>()

const pointTypeComputed = computed({
  get: () => {
    if (!props.selectedPoint) return 'corner'
    return props.selectedPoint.controlPoint1 || props.selectedPoint.controlPoint2
      ? 'smooth'
      : 'corner'
  },
  set: (val) => {
    emit('toggle-point-type', val === 'smooth')
  }
})
</script>

<style scoped lang="scss">
/* Drawer wrapper to prevent overlay blocking */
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

/* Property Drawer */
.property-drawer :deep(.el-drawer) {
  background: #0f172a; /* 100% 不透明背景 */
}

.property-drawer :deep(.el-drawer__header) {
  margin-bottom: 0;
  padding: 16px;
  border-bottom: 1px solid var(--border-color);
  color: var(--primary-color);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.property-drawer :deep(.el-drawer__body) {
  padding: 0;
}

.property-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.property-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 16px;
}

.property-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: auto;
}

.property-content {
  padding: 16px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.hint-box {
  margin: 16px 0;
  padding: 12px;
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-left: 2px solid var(--primary-color);
  border-radius: 4px;
}

.hint-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-bottom: 6px;
}

.hint-item:last-child {
  margin-bottom: 0;
}

.hint-item kbd {
  background: var(--app-bg-color);
  border: 1px solid var(--border-color);
  border-radius: 3px;
  padding: 2px 6px;
  font-family: monospace;
  font-size: 10px;
}

.hint-item span {
  margin-left: auto;
  color: var(--text-color);
}

.full-width-btn {
  width: 100%;
  margin-top: 16px;
}

.continue-draw-btn {
  margin-top: 8px;
}

.continue-draw-btn + .full-width-btn {
  margin-top: 8px;
  margin-left: 0; /* Override Element Plus .el-button + .el-button default 12px margin */
}

.mr-1 {
  margin-right: 4px;
}

/* Background Image Upload */
.bg-image-upload {
  display: flex;
  gap: 8px;
  align-items: center;
}

.bg-preview {
  margin-top: 8px;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  overflow: hidden;
  max-height: 80px;
}

.bg-preview img {
  width: 100%;
  height: auto;
  max-height: 80px;
  object-fit: cover;
  display: block;
}
</style>
