<template>
  <div
    ref="containerRef"
    class="simulation-3d-canvas"
    @wheel="handleWheel"
    @click="handleCanvasClick"
  >
    <canvas ref="canvasRef"></canvas>
    <div v-if="loading" class="loading-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载3D模型中...</span>
    </div>

    <!-- Pick Point Tool -->
    <div class="pick-tool">
      <el-button
        :type="isPickingMode ? 'primary' : 'default'"
        size="small"
        @click="togglePickMode"
        title="取点工具"
      >
        <el-icon><Aim /></el-icon>
      </el-button>
      <div v-if="pickedCoord" class="coord-display">
        X: {{ pickedCoord.x.toFixed(0) }}, Y: {{ pickedCoord.z.toFixed(0) }}
      </div>
    </div>

    <!-- Zoom Controls -->
    <div class="zoom-controls">
      <span class="zoom-value">{{ Math.round(zoomLevel * 100) }}%</span>
      <el-button text size="small" @click="zoomIn" title="放大">
        <el-icon><ZoomIn /></el-icon>
      </el-button>
      <el-button text size="small" @click="zoomOut" title="缩小">
        <el-icon><ZoomOut /></el-icon>
      </el-button>
      <el-button text size="small" @click="resetView" title="重置">
        <el-icon><FullScreen /></el-icon>
      </el-button>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js'
import { ElMessage } from 'element-plus'
import { Loading, ZoomIn, ZoomOut, FullScreen, Aim } from '@element-plus/icons-vue'

// 天空盒子纹理
import skyBoxPosX from '@/assets/skyBox/posx.jpg'
import skyBoxNegX from '@/assets/skyBox/negx.jpg'
import skyBoxPosY from '@/assets/skyBox/posy.jpg'
import skyBoxNegY from '@/assets/skyBox/negy.jpg'
import skyBoxPosZ from '@/assets/skyBox/posz.jpg'
import skyBoxNegZ from '@/assets/skyBox/negz.jpg'

interface Entity {
  id: string
  position: { x: number; y: number }
  rotation?: number
  [key: string]: unknown
}

interface Props {
  entities: Entity[]
  backgroundImage?: string
  width?: number
  height?: number
}

const props = withDefaults(defineProps<Props>(), {
  entities: () => [],
  width: 1920,
  height: 1080
})

const containerRef = ref<HTMLDivElement>()
const canvasRef = ref<HTMLCanvasElement>()
const loading = ref(true)
const zoomLevel = ref(1)
const viewMode = ref<'perspective'>('perspective')

let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let labelRenderer: CSS2DRenderer | null = null
let controls: OrbitControls | null = null
let aircraftModel: THREE.Group | null = null
let groundMesh: THREE.Mesh | null = null
let animationFrameId: number | null = null
let raycaster: THREE.Raycaster | null = null
const aircraftInstances = new Map<string, THREE.Group>()
const aircraftLabels = new Map<string, CSS2DObject>()

// Pick point tool state
const isPickingMode = ref(false)
const pickedCoord = ref<{ x: number; y: number; z: number } | null>(null)

// 实际画布尺寸（优先使用背景图片原始尺寸）
const actualCanvasWidth = ref(props.width)
const actualCanvasHeight = ref(props.height)

const ZOOM_FACTOR = 1.5
const MIN_ZOOM = 0.05
const MAX_ZOOM = 10

onMounted(async () => {
  initScene()
  await loadAircraftModel()
  if (props.backgroundImage) {
    updateGroundTexture(props.backgroundImage)
  }
  updateAircraftPositions(props.entities)
  startRenderLoop()
  loading.value = false
})

onUnmounted(() => {
  cleanup()
})

watch(() => props.entities, (newEntities) => {
  updateAircraftPositions(newEntities)
}, { deep: true })

watch(() => props.backgroundImage, (newBg) => {
  if (newBg) updateGroundTexture(newBg)
})

function initScene(): void {
  if (!canvasRef.value || !containerRef.value) return

  scene = new THREE.Scene()

  const containerWidth = containerRef.value.clientWidth || props.width
  const containerHeight = containerRef.value.clientHeight || props.height

  // 先创建渲染器
  renderer = new THREE.WebGLRenderer({ canvas: canvasRef.value, antialias: true })
  renderer.setSize(containerWidth, containerHeight)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  // 启用阴影映射
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap  // 柔和阴影

  // 创建标签渲染器
  labelRenderer = new CSS2DRenderer()
  labelRenderer.setSize(containerWidth, containerHeight)
  labelRenderer.domElement.style.position = 'absolute'
  labelRenderer.domElement.style.top = '0px'
  labelRenderer.domElement.style.left = '0px'
  labelRenderer.domElement.style.pointerEvents = 'none'
  containerRef.value.appendChild(labelRenderer.domElement)

  // 创建相机和控制器（在 renderer 之后）
  createCamera(containerWidth, containerHeight)

  // 创建天空盒子
  createSkyBox()

  const ambientLight = new THREE.AmbientLight(0xffffff, 0.8)
  scene.add(ambientLight)
  const directionalLight = new THREE.DirectionalLight(0xffffff, 1.0)
  directionalLight.position.set(actualCanvasWidth.value / 2, 800, actualCanvasHeight.value / 2 - 200)
  directionalLight.castShadow = true
  directionalLight.shadow.camera.left = -actualCanvasWidth.value
  directionalLight.shadow.camera.right = actualCanvasWidth.value
  directionalLight.shadow.camera.top = actualCanvasHeight.value
  directionalLight.shadow.camera.bottom = -actualCanvasHeight.value
  directionalLight.shadow.camera.near = 1
  directionalLight.shadow.camera.far = 2000
  directionalLight.shadow.mapSize.width = 2048
  directionalLight.shadow.mapSize.height = 2048
  directionalLight.shadow.bias = -0.001
  scene.add(directionalLight)
  // 添加半球光增加光泽
  const hemisphereLight = new THREE.HemisphereLight(0xffffff, 0x444444, 0.6)
  scene.add(hemisphereLight)

  createGroundPlane()
  raycaster = new THREE.Raycaster()
  window.addEventListener('resize', handleResize)
}

function createSkyBox(): void {
  if (!scene) return

  const loader = new THREE.CubeTextureLoader()
  loader.load(
    [
      skyBoxPosX, // +X (right)
      skyBoxNegX, // -X (left)
      skyBoxPosY, // +Y (top)
      skyBoxNegY, // -Y (bottom)
      skyBoxPosZ, // +Z (front)
      skyBoxNegZ  // -Z (back)
    ],
    (texture) => {
      // 纹理加载完成后设置为背景
      if (scene) {
        scene.background = texture
      }
    },
    undefined,
    (error) => {
      console.error('Failed to load skybox:', error)
    }
  )
}

function createCamera(width: number, height: number): void {
  const aspect = width / height

  camera = new THREE.PerspectiveCamera(60, aspect, 1, 10000)
  camera.position.set(actualCanvasWidth.value / 2, 500, actualCanvasHeight.value / 2)

  if (renderer && camera) {
    controls?.dispose()
    controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.05
    controls.target.set(actualCanvasWidth.value / 2, 0, actualCanvasHeight.value / 2)
    controls.mouseButtons = {
      LEFT: THREE.MOUSE.PAN,
      MIDDLE: THREE.MOUSE.DOLLY,
      RIGHT: THREE.MOUSE.ROTATE
    }
    controls.minPolarAngle = 0.1
    controls.maxPolarAngle = Math.PI / 2
    controls.enableZoom = false
    controls.update()
  }
}

function createGroundPlane(): void {
  if (!scene) return
  const groundGeometry = new THREE.PlaneGeometry(actualCanvasWidth.value, actualCanvasHeight.value)
  const groundMaterial = new THREE.MeshStandardMaterial({
    color: 0x2a2a2a,
    side: THREE.DoubleSide,
    roughness: 0.8,
    metalness: 0.2
  })
  groundMesh = new THREE.Mesh(groundGeometry, groundMaterial)
  groundMesh.rotation.x = -Math.PI / 2
  groundMesh.position.set(actualCanvasWidth.value / 2, 0, actualCanvasHeight.value / 2)
  groundMesh.receiveShadow = true
  groundMesh.renderOrder = -1
  scene.add(groundMesh)
}

async function loadAircraftModel(): Promise<void> {
  const loader = new GLTFLoader()
  try {
    const gltf = await loader.loadAsync('/airport/c919/c919.glb')
    const model = gltf.scene
    model.scale.set(60, 60, 60)

    const box = new THREE.Box3().setFromObject(model)
    const center = box.getCenter(new THREE.Vector3())

    // 创建容器Group作为航空器的根节点
    const container = new THREE.Group()

    // 将模型添加到容器，调整位置：
    // - X和Z居中（使模型水平中心在容器原点）
    // - Y调整使模型底部在Y=0（贴地）
    model.position.set(-center.x, -box.min.y, -center.z)
    container.add(model)

    // 设置模型投射阴影
    model.traverse((child) => {
      if (child instanceof THREE.Mesh) {
        child.castShadow = true
      }
    })

    aircraftModel = container
  } catch (error) {
    console.error('Failed to load C919 model:', error)
    ElMessage.error('加载飞机模型失败')
  }
}

function updateAircraftPositions(entities: Entity[]): void {
  if (!scene || !aircraftModel) return
  const currentIds = new Set(entities.map(e => e.id))

  // 移除不存在的航空器和标签
  for (const [id, instance] of aircraftInstances) {
    if (!currentIds.has(id)) {
      // 先移除标签（标签是instance的子对象）
      const label = aircraftLabels.get(id)
      if (label) {
        instance.remove(label)  // 从instance中移除
        label.element?.remove()  // 移除DOM元素
        aircraftLabels.delete(id)
      }
      scene.remove(instance)
      disposeObject(instance)
      aircraftInstances.delete(id)
    }
  }

  for (const entity of entities) {
    let instance = aircraftInstances.get(entity.id)
    if (!instance) {
      instance = aircraftModel.clone()
      // 确保克隆的实例也投射阴影
      instance.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          child.castShadow = true
        }
      })
      scene.add(instance)
      aircraftInstances.set(entity.id, instance)

      // 创建 POI 标签
      const labelDiv = document.createElement('div')
      labelDiv.className = 'aircraft-label'
      labelDiv.textContent = entity.id
      const label = new CSS2DObject(labelDiv)
      label.position.set(0, 1, 0)  // 标签在航空器上方
      instance.add(label)
      aircraftLabels.set(entity.id, label)
    }

    // 直接使用entity坐标，模型已在容器内居中并贴地
    instance.position.set(entity.position.x, 0, entity.position.y)
    if (entity.rotation !== undefined) {
      instance.rotation.y = THREE.MathUtils.degToRad(-entity.rotation - 90)
    }

    // 更新标签文本
    const label = aircraftLabels.get(entity.id)
    if (label && label.element) {
      label.element.textContent = entity.id
    }
  }
}

function updateGroundTexture(imagePath: string): void {
  if (!groundMesh || !scene) return
  const textureLoader = new THREE.TextureLoader()
  textureLoader.load(imagePath, (texture) => {
    // 获取图片原始尺寸
    const imgWidth = texture.image.width
    const imgHeight = texture.image.height

    // 更新实际画布尺寸
    actualCanvasWidth.value = imgWidth
    actualCanvasHeight.value = imgHeight

    // 移除旧地面
    scene!.remove(groundMesh!)
    disposeObject(groundMesh!)

    // 创建新地面（使用图片原始尺寸）
    const groundGeometry = new THREE.PlaneGeometry(imgWidth, imgHeight)
    const groundMaterial = new THREE.MeshStandardMaterial({
      map: texture,
      side: THREE.DoubleSide,
      roughness: 0.8,
      metalness: 0.2
    })
    groundMesh = new THREE.Mesh(groundGeometry, groundMaterial)
    groundMesh.rotation.x = -Math.PI / 2
    groundMesh.position.set(imgWidth / 2, 0, imgHeight / 2)
    groundMesh.receiveShadow = true
    groundMesh.renderOrder = -1
    scene!.add(groundMesh)

    // 更新相机位置和target
    if (camera && controls) {
      camera.position.set(imgWidth / 2, 500, imgHeight / 2)
      controls.target.set(imgWidth / 2, 0, imgHeight / 2)
      controls.update()
    }

    // 更新方向光位置和阴影范围
    scene!.traverse((child) => {
      if (child instanceof THREE.DirectionalLight) {
        child.position.set(imgWidth / 2, 800, imgHeight / 2 - 200)
        child.shadow.camera.left = -imgWidth
        child.shadow.camera.right = imgWidth
        child.shadow.camera.top = imgHeight
        child.shadow.camera.bottom = -imgHeight
        child.shadow.camera.updateProjectionMatrix()
      }
    })
  })
}

function zoomIn(): void {
  zoomLevel.value = Math.min(zoomLevel.value * ZOOM_FACTOR, MAX_ZOOM)
  updateCameraZoom()
}

function zoomOut(): void {
  zoomLevel.value = Math.max(zoomLevel.value / ZOOM_FACTOR, MIN_ZOOM)
  updateCameraZoom()
}

function resetView(): void {
  zoomLevel.value = 1
  if (containerRef.value) createCamera(containerRef.value.clientWidth, containerRef.value.clientHeight)
}

function updateCameraZoom(): void {
  if (!camera || !containerRef.value) return
  if (camera instanceof THREE.PerspectiveCamera) {
    camera.zoom = zoomLevel.value
    camera.updateProjectionMatrix()
  }
}

function handleWheel(e: WheelEvent): void {
  e.preventDefault()
  if (e.deltaY < 0) zoomIn()
  else zoomOut()
}

// Pick point tool functions
function togglePickMode() {
  isPickingMode.value = !isPickingMode.value
  if (!isPickingMode.value) {
    pickedCoord.value = null
  }
}

function handleCanvasClick(e: MouseEvent) {
  if (!isPickingMode.value || !containerRef.value || !camera || !raycaster || !groundMesh) return

  const rect = containerRef.value.getBoundingClientRect()
  const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1
  const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1

  raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera)
  const intersects = raycaster.intersectObject(groundMesh)

  if (intersects.length > 0) {
    const point = intersects[0].point
    pickedCoord.value = { x: point.x, y: point.y, z: point.z }
  }
}

function startRenderLoop(): void {
  function animate(): void {
    animationFrameId = requestAnimationFrame(animate)
    controls?.update()
    if (renderer && scene && camera) {
      renderer.render(scene, camera)
      labelRenderer?.render(scene, camera)
    }
  }
  animate()
}

function handleResize(): void {
  if (!containerRef.value || !renderer) return
  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight
  renderer.setSize(width, height)
  labelRenderer?.setSize(width, height)
  createCamera(width, height)
}

function disposeObject(obj: THREE.Object3D): void {
  obj.traverse((child) => {
    if (child instanceof THREE.Mesh) {
      child.geometry?.dispose()
      if (Array.isArray(child.material)) child.material.forEach(m => m.dispose())
      else child.material?.dispose()
    }
  })
}

function cleanup(): void {
  if (animationFrameId !== null) cancelAnimationFrame(animationFrameId)
  window.removeEventListener('resize', handleResize)
  // 清理标签
  for (const label of aircraftLabels.values()) {
    label.element?.remove()
  }
  aircraftLabels.clear()
  for (const instance of aircraftInstances.values()) disposeObject(instance)
  aircraftInstances.clear()
  if (groundMesh) { disposeObject(groundMesh); groundMesh = null }
  if (aircraftModel) { disposeObject(aircraftModel); aircraftModel = null }
  controls?.dispose(); controls = null
  raycaster = null
  // 清理标签渲染器
  if (labelRenderer) {
    labelRenderer.domElement.remove()
    labelRenderer = null
  }
  renderer?.dispose(); renderer = null
  scene?.clear(); scene = null
  camera = null
}
</script>

<style scoped lang="scss">
.simulation-3d-canvas {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  border-radius: 4px;
  background: var(--canvas-bg, #1a1a2e);

  canvas { display: block; width: 100%; height: 100%; }

  // 航空器 POI 标签样式
  :deep(.aircraft-label) {
    background: rgba(0, 120, 255, 0.85);
    color: #fff;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 500;
    white-space: nowrap;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
    border: 1px solid rgba(255, 255, 255, 0.2);
    pointer-events: none;

    &::after {
      content: '';
      position: absolute;
      bottom: -6px;
      left: 50%;
      transform: translateX(-50%);
      border-left: 6px solid transparent;
      border-right: 6px solid transparent;
      border-top: 6px solid rgba(0, 120, 255, 0.85);
    }
  }

  .loading-overlay {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    padding: 24px 32px;
    background: rgba(0, 0, 0, 0.6);
    border-radius: 8px;
    backdrop-filter: blur(4px);
    .el-icon { font-size: 36px; color: var(--el-color-primary); }
    span { font-size: 14px; color: #fff; }
  }

  .zoom-controls {
    position: absolute;
    bottom: 64px;
    right: 24px;
    background: var(--glass-bg);
    backdrop-filter: blur(10px);
    padding: 4px 8px;
    border-radius: 8px;
    border: 1px solid var(--border-color);
    box-shadow: 0 4px 12px var(--shadow-color);
    display: flex;
    align-items: center;
    gap: 4px;
    z-index: 10;

    .zoom-value {
      font-size: 12px;
      color: var(--text-color-secondary);
      width: 48px;
      text-align: center;
      margin-right: 4px;
      font-family: monospace;
    }
    :deep(.el-button) {
      color: var(--text-color-secondary);
      &:hover { color: var(--text-color); }
    }
  }

  .pick-tool {
    position: absolute;
    bottom: 120px;
    right: 24px;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 8px;
    z-index: 10;

    .coord-display {
      background: var(--glass-bg);
      backdrop-filter: blur(10px);
      padding: 4px 12px;
      border-radius: 4px;
      border: 1px solid var(--border-color);
      font-size: 12px;
      font-family: monospace;
      color: var(--text-color);
    }
  }
}
</style>
