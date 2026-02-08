<template>
  <el-dialog
    :model-value="visible"
    :title="model.name"
    width="80%"
    fullscreen
    @update:model-value="$emit('update:visible', $event)"
    @opened="handleOpened"
    @closed="handleClosed"
    append-to-body
    class="model-preview-dialog"
  >
    <div class="preview-layout">
      <!-- Left: Scene Panel -->
      <div class="scene-panel" :class="{ collapsed: !leftPanelVisible }">
        <div class="panel-header">场景</div>
        <el-input
          v-model="searchText"
          placeholder="搜索节点..."
          size="small"
          clearable
          class="search-input"
        />
        <div class="tree-container">
          <el-tree
            :data="filteredNodes"
            :props="{ label: 'name', children: 'children' }"
            node-key="id"
            highlight-current
            default-expand-all
            @node-click="handleNodeClick"
          >
            <template #default="{ data }">
              <span class="tree-node">
                <span class="node-icon">{{ getNodeIcon(data.type) }}</span>
                <span class="node-name">{{ data.name }}</span>
              </span>
            </template>
          </el-tree>
        </div>
      </div>

      <!-- Left panel toggle -->
      <div
        class="panel-toggle-btn left-toggle-btn"
        :class="{ collapsed: !leftPanelVisible }"
        @click="leftPanelVisible = !leftPanelVisible"
      >
        <el-icon :size="14" color="#fff">
          <DArrowLeft v-if="leftPanelVisible" />
          <DArrowRight v-else />
        </el-icon>
      </div>

      <!-- Center: 3D Canvas -->
      <div class="preview-main">
        <div ref="containerRef" class="canvas-container">
          <!-- Vignette overlay -->
          <div class="vignette-overlay"></div>

          <div v-if="preview.loading.value" class="loading-overlay">
            <el-icon class="is-loading" :size="32"><Loading /></el-icon>
            <span>加载模型中...</span>
          </div>
          <div v-if="preview.error.value" class="error-overlay">
            <el-icon :size="32"><WarningFilled /></el-icon>
            <span>{{ preview.error.value }}</span>
          </div>

          <!-- Gizmo -->
          <div class="scene-gizmo">
            <canvas ref="gizmoCanvasRef" width="100" height="100"></canvas>
          </div>

          <!-- Zoom Controls -->
          <div class="zoom-controls" @click.stop>
            <span class="zoom-value">{{ Math.round(preview.zoomLevel.value * 100) }}%</span>
            <el-button text size="small" @click="preview.zoomIn()" title="放大">
              <el-icon><ZoomIn /></el-icon>
            </el-button>
            <el-button text size="small" @click="preview.zoomOut()" title="缩小">
              <el-icon><ZoomOut /></el-icon>
            </el-button>
            <el-button text size="small" @click="preview.resetView()" title="重置">
              <el-icon><FullScreen /></el-icon>
            </el-button>
          </div>
        </div>
      </div>

      <!-- Right panel toggle -->
      <div
        class="panel-toggle-btn right-toggle-btn"
        :class="{ collapsed: !rightPanelVisible }"
        @click="rightPanelVisible = !rightPanelVisible"
      >
        <el-icon :size="14" color="#fff">
          <DArrowRight v-if="rightPanelVisible" />
          <DArrowLeft v-else />
        </el-icon>
      </div>

      <!-- Right: Properties Panel -->
      <div class="props-panel" :class="{ collapsed: !rightPanelVisible }">
        <div class="panel-header">属性</div>
        <div class="props-content">
          <!-- Model Info -->
          <div class="props-section">
            <div class="section-title">模型信息</div>
            <div class="info-grid">
              <div class="info-row">
                <span class="info-label">名称</span>
                <span class="info-value">{{ model.name }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">编码</span>
                <span class="info-value">{{ model.code }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">格式</span>
                <span class="info-value"><el-tag size="small" effect="dark" type="info">{{ model.fileFormat.toUpperCase() }}</el-tag></span>
              </div>
              <div class="info-row">
                <span class="info-label">大小</span>
                <span class="info-value">{{ formatFileSize(model.fileSize) }}</span>
              </div>
              <template v-if="preview.modelInfo.value">
                <div class="info-row">
                  <span class="info-label">顶点数</span>
                  <span class="info-value">{{ preview.modelInfo.value.vertices.toLocaleString() }}</span>
                </div>
                <div class="info-row">
                  <span class="info-label">三角面</span>
                  <span class="info-value">{{ preview.modelInfo.value.triangles.toLocaleString() }}</span>
                </div>
                <div class="info-row">
                  <span class="info-label">尺寸 X</span>
                  <span class="info-value">{{ preview.modelInfo.value.sizeX }}</span>
                </div>
                <div class="info-row">
                  <span class="info-label">尺寸 Y</span>
                  <span class="info-value">{{ preview.modelInfo.value.sizeY }}</span>
                </div>
                <div class="info-row">
                  <span class="info-label">尺寸 Z</span>
                  <span class="info-value">{{ preview.modelInfo.value.sizeZ }}</span>
                </div>
              </template>
            </div>
          </div>

          <!-- Transform (when node selected) -->
          <template v-if="preview.selectedNodeProps.value">
            <div class="props-section">
              <div class="section-title">变换 — {{ preview.selectedNode.value?.name }}</div>
              <div class="transform-group">
                <div class="transform-label">位置 Position</div>
                <div class="transform-row">
                  <span class="axis x">X</span><span>{{ preview.selectedNodeProps.value.transform.position.x }}</span>
                  <span class="axis y">Y</span><span>{{ preview.selectedNodeProps.value.transform.position.y }}</span>
                  <span class="axis z">Z</span><span>{{ preview.selectedNodeProps.value.transform.position.z }}</span>
                </div>
              </div>
              <div class="transform-group">
                <div class="transform-label">旋转 Rotation</div>
                <div class="transform-row">
                  <span class="axis x">X</span><span>{{ preview.selectedNodeProps.value.transform.rotation.x }}°</span>
                  <span class="axis y">Y</span><span>{{ preview.selectedNodeProps.value.transform.rotation.y }}°</span>
                  <span class="axis z">Z</span><span>{{ preview.selectedNodeProps.value.transform.rotation.z }}°</span>
                </div>
              </div>
              <div class="transform-group">
                <div class="transform-label">缩放 Scale</div>
                <div class="transform-row">
                  <span class="axis x">X</span><span>{{ preview.selectedNodeProps.value.transform.scale.x }}</span>
                  <span class="axis y">Y</span><span>{{ preview.selectedNodeProps.value.transform.scale.y }}</span>
                  <span class="axis z">Z</span><span>{{ preview.selectedNodeProps.value.transform.scale.z }}</span>
                </div>
              </div>
            </div>

            <!-- Materials -->
            <div v-for="(mat, i) in preview.selectedNodeProps.value.materials" :key="i" class="props-section">
              <div class="section-title">材质</div>
              <div class="info-grid">
                <div class="info-row">
                  <span class="info-label">{{ mat.name }}</span>
                </div>
                <div v-if="mat.color" class="info-row">
                  <span class="info-label">颜色</span>
                  <span class="info-value">
                    <span class="color-swatch" :style="{ background: mat.color }"></span>
                  </span>
                </div>
                <div v-if="mat.roughness != null" class="info-row">
                  <span class="info-label">粗糙度</span>
                  <span class="info-value mono">{{ mat.roughness }}</span>
                </div>
                <div v-if="mat.metalness != null" class="info-row">
                  <span class="info-label">金属度</span>
                  <span class="info-value mono">{{ mat.metalness }}</span>
                </div>
              </div>

              <!-- Texture Maps -->
              <div class="texture-section">
                <div class="texture-title">贴图</div>
                <div class="texture-list">
                  <div v-for="tex in mat.textureMaps" :key="tex.name" class="texture-row">
                    <span class="tex-indicator" :class="{ active: tex.hasTexture }"></span>
                    <span class="tex-name">{{ tex.name }}</span>
                    <span v-if="tex.hasTexture" class="tex-badge">ON</span>
                  </div>
                </div>
              </div>

              <!-- Render settings -->
              <div class="info-grid" style="margin-top: 10px;">
                <div v-if="mat.side" class="info-row">
                  <span class="info-label">面</span>
                  <span class="info-value mono">{{ mat.side }}</span>
                </div>
                <div v-if="mat.blending" class="info-row">
                  <span class="info-label">混合</span>
                  <span class="info-value mono">{{ mat.blending }}</span>
                </div>
                <div v-if="mat.opacity != null" class="info-row">
                  <span class="info-label">透明度</span>
                  <span class="info-value mono">{{ mat.opacity }}</span>
                </div>
              </div>
            </div>
          </template>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import { Loading, WarningFilled, ZoomIn, ZoomOut, FullScreen, DArrowLeft, DArrowRight } from '@element-plus/icons-vue'
import { useModelPreview } from '@/views/model-management/composables/useModelPreview'
import type { SceneNode } from '@/views/model-management/composables/useModelPreview'
import type { Model3DItem } from '@/types'

const props = defineProps<{
  visible: boolean
  model: Model3DItem
}>()

defineEmits<{
  (e: 'update:visible', val: boolean): void
}>()

const containerRef = ref<HTMLElement>()
const gizmoCanvasRef = ref<HTMLCanvasElement>()
const preview = useModelPreview()
const searchText = ref('')
const leftPanelVisible = ref(true)
const rightPanelVisible = ref(true)

const filteredNodes = computed(() => {
  if (!searchText.value) return preview.sceneNodes.value
  const keyword = searchText.value.toLowerCase()
  function filterTree(nodes: SceneNode[]): SceneNode[] {
    const result: SceneNode[] = []
    for (const node of nodes) {
      const childMatches = filterTree(node.children)
      if (node.name.toLowerCase().includes(keyword) || childMatches.length > 0) {
        result.push({ ...node, children: childMatches })
      }
    }
    return result
  }
  return filterTree(preview.sceneNodes.value)
})

function getNodeIcon(type: string): string {
  switch (type) {
    case 'Mesh': return '△'
    case 'Group': return '□'
    case 'Object3D': return '○'
    case 'Scene': return '◇'
    case 'Bone': return '⊕'
    case 'SkinnedMesh': return '▲'
    default: return '·'
  }
}

function handleNodeClick(data: SceneNode) {
  preview.selectNode(data.id)
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function handleOpened() {
  await nextTick()
  if (containerRef.value) {
    preview.init(containerRef.value, gizmoCanvasRef.value)
    preview.loadModel(props.model.filePath)
  }
}

function handleClosed() {
  preview.dispose()
  searchText.value = ''
}
</script>

<style scoped lang="scss">
$dark-bg: #1e1e2e;
$dark-bg-light: #252538;
$dark-bg-lighter: #2a2a40;
$dark-border: rgba(255, 255, 255, 0.08);
$dark-text: rgba(255, 255, 255, 0.9);
$dark-text-secondary: rgba(255, 255, 255, 0.5);
$dark-hover: rgba(255, 255, 255, 0.06);

.preview-layout {
  display: flex;
  height: calc(100vh - 55px);
  position: relative;
  background: $dark-bg;
}

// Left: Scene Panel
.scene-panel {
  width: 240px;
  min-width: 240px;
  flex-shrink: 0;
  border-right: 1px solid $dark-border;
  display: flex;
  flex-direction: column;
  background: $dark-bg-light;
  overflow: hidden;
  transition: width 0.25s ease, min-width 0.25s ease, opacity 0.2s ease, border-color 0.2s ease;

  &.collapsed {
    width: 0;
    min-width: 0;
    opacity: 0;
    border-right-color: transparent;
    pointer-events: none;
  }
}

.panel-header {
  padding: 12px 16px;
  font-size: 13px;
  font-weight: 600;
  color: $dark-text;
  border-bottom: 1px solid $dark-border;
}

.search-input {
  margin: 8px;

  :deep(.el-input__wrapper) {
    background: $dark-bg-lighter;
    box-shadow: 0 0 0 1px $dark-border inset;

    .el-input__inner {
      color: $dark-text;

      &::placeholder {
        color: $dark-text-secondary;
      }
    }
  }
}

.tree-container {
  flex: 1;
  overflow-y: auto;
  padding: 0 4px;

  :deep(.el-tree) {
    background: transparent;
    color: $dark-text-secondary;
    --el-tree-node-hover-bg-color: #{$dark-hover};

    .el-tree-node__content:hover {
      background: $dark-hover;
    }

    .is-current > .el-tree-node__content {
      background: rgba(64, 158, 255, 0.15);
    }
  }

  .tree-node {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;

    .node-icon {
      color: $dark-text-secondary;
      font-size: 11px;
      width: 14px;
      text-align: center;
    }

    .node-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }
}

// Floating panel toggle buttons
.panel-toggle-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  background: rgba(255, 255, 255, 0.08);
  border-radius: 4px;
  z-index: 20;
  transition: background 0.2s;
  backdrop-filter: blur(4px);

  &:hover {
    background: rgba(255, 255, 255, 0.15);
  }

  &.left-toggle-btn {
    left: 240px;

    &.collapsed {
      left: 0;
    }
  }

  &.right-toggle-btn {
    right: 280px;

    &.collapsed {
      right: 0;
    }
  }
}

// Center: Canvas
.preview-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  min-width: 0;
}

.canvas-container {
  flex: 1;
  position: relative;
  background: #1a1a2e;

  .loading-overlay,
  .error-overlay {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    color: rgba(255, 255, 255, 0.7);
    z-index: 10;
    background: rgba(26, 26, 46, 0.8);
  }
}

.vignette-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 2;
  background: radial-gradient(
    ellipse at center,
    transparent 50%,
    rgba(26, 26, 46, 0.4) 80%,
    rgba(26, 26, 46, 0.85) 100%
  );
}

.scene-gizmo {
  position: absolute;
  top: 16px;
  right: 16px;
  z-index: 10;

  canvas {
    width: 100px;
    height: 100px;
    background: rgba(0, 0, 0, 0.4);
    border-radius: 50%;
    border: 1px solid rgba(255, 255, 255, 0.15);
  }
}

.zoom-controls {
  position: absolute;
  bottom: 24px;
  right: 24px;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(10px);
  padding: 4px 8px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
  gap: 4px;
  z-index: 10;

  .zoom-value {
    font-size: 12px;
    color: rgba(255, 255, 255, 0.7);
    width: 48px;
    text-align: center;
    margin-right: 4px;
    font-family: monospace;
  }

  :deep(.el-button) {
    color: rgba(255, 255, 255, 0.6);
    &:hover { color: #fff; }
  }
}

// Right: Properties Panel
.props-panel {
  width: 280px;
  min-width: 280px;
  flex-shrink: 0;
  border-left: 1px solid $dark-border;
  display: flex;
  flex-direction: column;
  background: $dark-bg-light;
  overflow: hidden;
  transition: width 0.25s ease, min-width 0.25s ease, opacity 0.2s ease, border-color 0.2s ease;

  &.collapsed {
    width: 0;
    min-width: 0;
    opacity: 0;
    border-left-color: transparent;
    pointer-events: none;
  }
}

.props-content {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}

.props-section {
  padding: 12px 16px;
  border-bottom: 1px solid $dark-border;
}

.section-title {
  font-size: 12px;
  font-weight: 600;
  color: $dark-text;
  margin-bottom: 10px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.info-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;

  .info-label {
    color: $dark-text-secondary;
    flex-shrink: 0;
  }

  .info-value {
    color: $dark-text;
    text-align: right;
    word-break: break-all;
    display: flex;
    align-items: center;
    gap: 6px;

    &.mono {
      font-family: monospace;
    }
  }
}

.transform-group {
  margin-bottom: 10px;

  .transform-label {
    font-size: 11px;
    color: $dark-text-secondary;
    margin-bottom: 4px;
  }

  .transform-row {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 12px;
    font-family: monospace;
    color: $dark-text;

    .axis {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 16px;
      height: 16px;
      border-radius: 3px;
      font-size: 10px;
      font-weight: 700;
      color: #fff;
      margin-left: 6px;

      &.x { background: #e74c3c; }
      &.y { background: #2ecc71; }
      &.z { background: #3498db; }

      &:first-child { margin-left: 0; }
    }

    span:not(.axis) {
      min-width: 40px;
    }
  }
}

.color-swatch {
  display: inline-block;
  width: 20px;
  height: 20px;
  border-radius: 3px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  vertical-align: middle;
}

// Texture maps section
.texture-section {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid $dark-border;

  .texture-title {
    font-size: 11px;
    font-weight: 600;
    color: $dark-text-secondary;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
}

.texture-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.texture-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  padding: 3px 0;

  .tex-indicator {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.15);
    flex-shrink: 0;

    &.active {
      background: #67c23a;
    }
  }

  .tex-name {
    flex: 1;
    color: $dark-text-secondary;
  }

  .tex-badge {
    font-size: 10px;
    font-weight: 600;
    color: #67c23a;
    font-family: monospace;
  }
}
</style>

<style lang="scss">
.model-preview-dialog {
  background: #1e1e2e;

  &.el-dialog.is-fullscreen {
    background: #1e1e2e;
    padding: 0;
    overflow: hidden;
  }

  .el-dialog__header {
    padding: 14px 20px;
    background: #1e1e2e;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.3);
    position: relative;
    z-index: 1;
    margin-right: 0;

    .el-dialog__title {
      color: rgba(255, 255, 255, 0.9);
    }

    .el-dialog__headerbtn .el-dialog__close {
      color: rgba(255, 255, 255, 0.6);

      &:hover {
        color: #fff;
      }
    }
  }
  .el-dialog__body {
    padding: 0;
    overflow: hidden;
  }
  .el-dialog__footer {
    display: none;
  }
}
</style>
