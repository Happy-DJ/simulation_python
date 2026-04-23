<template>
  <div
    ref="containerRef"
    class="simulation-3d-canvas"
    :class="{ 'picking-mode': isPickingMode }"
    @wheel="handleWheel"
    @click="handleCanvasClick"
    @mousemove="handleMouseMove"
    @mouseleave="handleMouseLeave"
  >
    <canvas ref="canvasRef"></canvas>
    <div class="vignette-overlay"></div>
    <div v-if="loading" class="loading-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载3D模型中...</span>
    </div>

    <!-- Picked Point Markers -->
    <div
      v-for="(marker, index) in pickedMarkers"
      :key="marker.id"
      class="marker-pin"
      :style="getMarkerScreenStyle(marker)"
      @click.stop="copyMarkerCoord(marker)"
    >
      <el-icon class="pin-icon"><LocationFilled /></el-icon>
      <div class="marker-delete" @click.stop="removeMarker(index)">
        <el-icon><Close /></el-icon>
      </div>
    </div>

    <!-- Mouse Follow Coordinate (when picking) -->
    <div
      v-if="isPickingMode && mouseCoord"
      class="mouse-coord-follow"
      :style="{ left: mouseCoord.screenX + 'px', top: mouseCoord.screenY + 'px' }"
    >
      X: {{ mouseCoord.canvasX.toFixed(0) }}, Y: {{ mouseCoord.canvasY.toFixed(0) }}
    </div>

    <!-- 3D Gizmo and Camera Height -->
    <div class="scene-gizmo">
      <canvas ref="gizmoCanvasRef" width="100" height="100"></canvas>
      <div class="camera-height">H: {{ cameraHeight.toFixed(0) }}</div>
    </div>

    <!-- Zoom Controls -->
    <div class="zoom-controls" @click.stop>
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
      <el-divider direction="vertical" />
      <el-button
        text
        size="small"
        :class="{ 'is-active': isPickingMode }"
        @click="togglePickMode"
        title="取点工具"
      >
        <el-icon><Aim /></el-icon>
      </el-button>
      <el-button
        v-if="pickedMarkers.length > 0"
        text
        size="small"
        @click="copyAllMarkers"
        title="复制全部坐标"
      >
        <el-icon><CopyDocument /></el-icon>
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
import { Loading, ZoomIn, ZoomOut, FullScreen, Aim, LocationFilled, Close, CopyDocument } from '@element-plus/icons-vue'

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

interface EntitySelectEmit {
  (e: 'entity-select', entityId: string): void
}

const emit = defineEmits<EntitySelectEmit>()

const props = withDefaults(defineProps<Props>(), {
  entities: () => [],
  width: 1920,
  height: 1080
})

const containerRef = ref<HTMLDivElement>()
const canvasRef = ref<HTMLCanvasElement>()
const gizmoCanvasRef = ref<HTMLCanvasElement>()
const loading = ref(true)
const zoomLevel = ref(1)
const cameraHeight = ref(500)

let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let labelRenderer: CSS2DRenderer | null = null
let controls: OrbitControls | null = null
let aircraftModel: THREE.Group | null = null
let groundMesh: THREE.Mesh | null = null
let gridHelper: THREE.GridHelper | null = null
let gridFloor: THREE.Mesh | null = null
let animationFrameId: number | null = null
let raycaster: THREE.Raycaster | null = null
const aircraftInstances = new Map<string, THREE.Group>()
const aircraftLabels = new Map<string, CSS2DObject>()
const aircraftTargets = new Map<string, { x: number; y: number; z: number; rotY: number }>()
let aircraftModelHeight = 5  // 模型实际高度（默认值）

// Pick point tool state
const isPickingMode = ref(false)
const mouseCoord = ref<{ screenX: number; screenY: number; canvasX: number; canvasY: number } | null>(null)

interface PickedMarker {
  id: string
  x: number
  y: number
  z: number
}
const pickedMarkers = ref<PickedMarker[]>([])
let markerIdCounter = 0

// 实际画布尺寸（优先使用背景图片原始尺寸）
const actualCanvasWidth = ref(props.width)
const actualCanvasHeight = ref(props.height)

const ZOOM_FACTOR = 1.5
const GROUND_EXPAND_PER_SIDE = 4000

function getEntityProperties(entity: Entity): Record<string, unknown> {
  return ((entity.properties as Record<string, unknown>) || {})
}

function getEntityFlightNo(entity: Entity): string {
  const propsData = getEntityProperties(entity)
  const afn = String(propsData.afn || '').trim()
  const flightNo = String(propsData.flightNo || propsData.flno || '').trim()
  return afn || flightNo || entity.id
}

function getEntityAirline(entity: Entity): string {
  const propsData = getEntityProperties(entity)
  return String(propsData.alcp || propsData.trcd || '').trim() || '--'
}

function getFlioMeta(entity: Entity): { text: string; className: string } {
  const propsData = getEntityProperties(entity)
  const flio = String(propsData.flio || '').trim().toUpperCase()
  if (flio === 'A') {
    return { text: '进港', className: 'is-arrival' }
  }
  if (flio === 'D') {
    return { text: '出港', className: 'is-departure' }
  }
  return { text: '未知', className: 'is-unknown' }
}

onMounted(async () => {
  initScene()
  await loadAircraftModel()
  if (props.backgroundImage) {
    updateGroundTexture(props.backgroundImage)
  }
  updateAircraftPositions(props.entities)
  startRenderLoop()
  loading.value = false
  window.addEventListener('keydown', handleKeyDown)
})

onUnmounted(() => {
  cleanup()
  window.removeEventListener('keydown', handleKeyDown)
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

  // 创建网格与深色背景（按宽高分别外扩100）
  const gridWidth = actualCanvasWidth.value + GROUND_EXPAND_PER_SIDE * 2
  const gridHeight = actualCanvasHeight.value + GROUND_EXPAND_PER_SIDE * 2
  const cellSize = 100
  const totalCells = Math.ceil(Math.max(gridWidth, gridHeight) / cellSize)
  gridHelper = new THREE.GridHelper(Math.max(gridWidth, gridHeight), totalCells, 0xffffff, 0x666666)
  gridHelper.scale.set(gridWidth / Math.max(gridWidth, gridHeight), 1, gridHeight / Math.max(gridWidth, gridHeight))
  gridHelper.position.set(actualCanvasWidth.value / 2, 0, actualCanvasHeight.value / 2)
  gridHelper.renderOrder = 0
  if (Array.isArray(gridHelper.material)) {
    gridHelper.material.forEach(m => { m.depthWrite = false })
  } else {
    gridHelper.material.depthWrite = false
  }
  scene.add(gridHelper)

  const floorGeometry = new THREE.PlaneGeometry(gridWidth, gridHeight)
  const floorMaterial = new THREE.MeshBasicMaterial({ color: 0x1a1a2e, side: THREE.DoubleSide })
  gridFloor = new THREE.Mesh(floorGeometry, floorMaterial)
  gridFloor.rotation.x = -Math.PI / 2
  gridFloor.position.set(actualCanvasWidth.value / 2, -1, actualCanvasHeight.value / 2)
  gridFloor.renderOrder = -1
  scene.add(gridFloor)

  raycaster = new THREE.Raycaster()
  window.addEventListener('resize', handleResize)
}

function createSkyBox(): void {
  if (!scene) return

  const loader = new THREE.CubeTextureLoader()
  loader.load(
    [
      skyBoxPosX,
      skyBoxNegX,
      skyBoxPosY,
      skyBoxNegY,
      skyBoxPosZ,
      skyBoxNegZ
    ],
    (texture) => {
      if (!scene) return

      // 使用立方体纹理作为场景背景，确保天空盒可见
      scene.background = texture
      scene.environment = texture
    },
    undefined,
    (error) => {
      console.error('Failed to load skybox:', error)
    }
  )
}

function createCamera(width: number, height: number): void {
  const aspect = width / height

  // 计算能看到全场景的初始高度
  const fovRad = THREE.MathUtils.degToRad(60 / 2)
  const heightForScene = Math.max(
    actualCanvasWidth.value / aspect,
    actualCanvasHeight.value
  ) / (2 * Math.tan(fovRad))
  const initialHeight = heightForScene * 1.65  // 升高相机，场景缩小约50%

  const sceneMax = Math.max(actualCanvasWidth.value, actualCanvasHeight.value)
  const cameraFar = Math.max(3000, sceneMax * 8)
  camera = new THREE.PerspectiveCamera(60, aspect, 1, cameraFar)
  camera.position.set(actualCanvasWidth.value / 2, initialHeight, actualCanvasHeight.value / 2)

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
    controls.minPolarAngle = 0  // 允许90度垂直俯视
    controls.maxPolarAngle = Math.PI / 2 - 0.05  // 严格限制不能低于地面
    controls.enableZoom = false  // 禁用内置缩放，使用自定义滚轮
    controls.update()
  }

  // 更新缩放显示
  zoomLevel.value = 1
}

function createGroundPlane(): void {
  if (!scene) return
  const groundGeometry = new THREE.PlaneGeometry(actualCanvasWidth.value, actualCanvasHeight.value)
  const groundMaterial = new THREE.MeshStandardMaterial({
    color: 0x2a2a2a,
    side: THREE.DoubleSide,
    roughness: 0.8,
    metalness: 0.2,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1
  })
  groundMesh = new THREE.Mesh(groundGeometry, groundMaterial)
  groundMesh.rotation.x = -Math.PI / 2
  groundMesh.position.set(actualCanvasWidth.value / 2, 0, actualCanvasHeight.value / 2)
  groundMesh.receiveShadow = true
  groundMesh.renderOrder = 1
  scene.add(groundMesh)
}

async function loadAircraftModel(): Promise<void> {
  const loader = new GLTFLoader()
  try {
    const gltf = await loader.loadAsync('/airport/c919/c919.glb')
    const model = gltf.scene
    model.scale.set(120, 120, 120)

    const box = new THREE.Box3().setFromObject(model)
    // 计算模型实际高度（缩放后）
    aircraftModelHeight = box.max.y - box.min.y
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

function createAircraftLabelElement(entity: Entity): HTMLDivElement {
  const wrapper = document.createElement('div')
  wrapper.className = 'aircraft-label'

  const content = document.createElement('div')
  content.className = 'aircraft-label-content'

  const top = document.createElement('div')
  top.className = 'aircraft-label-top'

  const bottom = document.createElement('div')
  bottom.className = 'aircraft-label-bottom'

  content.appendChild(top)
  content.appendChild(bottom)
  wrapper.appendChild(content)
  updateAircraftLabelElement(wrapper, entity)

  return wrapper
}

function updateAircraftLabelElement(wrapper: HTMLElement, entity: Entity): void {
  const top = wrapper.querySelector('.aircraft-label-top') as HTMLElement | null
  const bottom = wrapper.querySelector('.aircraft-label-bottom') as HTMLElement | null
  const flioMeta = getFlioMeta(entity)

  wrapper.classList.remove('is-arrival', 'is-departure', 'is-unknown')
  wrapper.classList.add(flioMeta.className)

  if (top) {
    top.textContent = `${getEntityAirline(entity)} · ${flioMeta.text}`
  }
  if (bottom) {
    bottom.textContent = getEntityFlightNo(entity)
  }
}

function resolveAircraftIdFromObject(object: THREE.Object3D | null): string | null {
  let current: THREE.Object3D | null = object
  while (current) {
    for (const [id, instance] of aircraftInstances) {
      if (instance === current) {
        return id
      }
    }
    current = current.parent
  }
  return null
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
      aircraftTargets.delete(id)
      aircraftInstances.delete(id)
    }
  }

  for (const entity of entities) {
    let instance = aircraftInstances.get(entity.id)
    let isNew = false
    if (!instance) {
      isNew = true
      instance = aircraftModel.clone()
      instance.traverse((child) => {
        if (child instanceof THREE.Mesh) {
          child.castShadow = true
        }
      })
      scene.add(instance)
      aircraftInstances.set(entity.id, instance)

      // 创建 POI 标签
      const labelDiv = createAircraftLabelElement(entity)
      const label = new CSS2DObject(labelDiv)
      label.position.set(0, aircraftModelHeight + 2, 0)
      instance.add(label)
      aircraftLabels.set(entity.id, label)
    }

    // 计算目标旋转
    const targetRotY = entity.rotation !== undefined
      ? THREE.MathUtils.degToRad(-entity.rotation - 90)
      : instance.rotation.y

    // 读取高度参数 ftty（默认0，贴地）
    const entityProps = getEntityProperties(entity)
    const ftty = Number(entityProps.ftty ?? entityProps.height ?? 0) || 0

    // 设置目标位置
    aircraftTargets.set(entity.id, {
      x: entity.position.x,
      y: ftty,
      z: entity.position.y,
      rotY: targetRotY
    })

    // 新创建的实例直接设置到目标位置
    if (isNew) {
      instance.position.set(entity.position.x, ftty, entity.position.y)
      instance.rotation.y = targetRotY
    }

    // 更新标签文本
    const label = aircraftLabels.get(entity.id)
    if (label && label.element) {
      updateAircraftLabelElement(label.element, entity)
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
      metalness: 0.2,
      polygonOffset: true,
      polygonOffsetFactor: -1,
      polygonOffsetUnits: -1
    })
    groundMesh = new THREE.Mesh(groundGeometry, groundMaterial)
    groundMesh.rotation.x = -Math.PI / 2
    groundMesh.position.set(imgWidth / 2, 0, imgHeight / 2)
    groundMesh.receiveShadow = true
    groundMesh.renderOrder = 1
    scene!.add(groundMesh)

    // 更新相机位置和target（自动计算适配高度）
    if (camera && controls && containerRef.value) {
      const aspect = containerRef.value.clientWidth / containerRef.value.clientHeight
      const fovRad = THREE.MathUtils.degToRad(60 / 2)
      const heightForScene = Math.max(imgWidth / aspect, imgHeight) / (2 * Math.tan(fovRad))
      camera.position.set(imgWidth / 2, heightForScene * 1.65, imgHeight / 2)
      const sceneMax = Math.max(imgWidth, imgHeight)
      camera.far = Math.max(3000, sceneMax * 8)
      camera.updateProjectionMatrix()
      controls.target.set(imgWidth / 2, 0, imgHeight / 2)
      controls.update()
      zoomLevel.value = 1
    }

    // 更新网格与深色背景（按宽高分别外扩100）
    if (scene) {
      if (gridHelper) { scene.remove(gridHelper) }
      const gridWidth = imgWidth + GROUND_EXPAND_PER_SIDE * 2
      const gridHeight = imgHeight + GROUND_EXPAND_PER_SIDE * 2
      const gridBase = Math.max(gridWidth, gridHeight)
      const totalCells = Math.ceil(gridBase / 100)
      gridHelper = new THREE.GridHelper(gridBase, totalCells, 0xffffff, 0x666666)
      gridHelper.scale.set(gridWidth / gridBase, 1, gridHeight / gridBase)
      gridHelper.position.set(imgWidth / 2, 0, imgHeight / 2)
      gridHelper.renderOrder = 0
      if (Array.isArray(gridHelper.material)) {
        gridHelper.material.forEach(m => { m.depthWrite = false })
      } else {
        gridHelper.material.depthWrite = false
      }
      scene.add(gridHelper)

      if (gridFloor) { scene.remove(gridFloor); disposeObject(gridFloor) }
      const floorGeometry2 = new THREE.PlaneGeometry(gridWidth, gridHeight)
      const floorMaterial2 = new THREE.MeshBasicMaterial({ color: 0x1a1a2e, side: THREE.DoubleSide })
      gridFloor = new THREE.Mesh(floorGeometry2, floorMaterial2)
      gridFloor.rotation.x = -Math.PI / 2
      gridFloor.position.set(imgWidth / 2, -1, imgHeight / 2)
      gridFloor.renderOrder = -1
      scene.add(gridFloor)

      // 同步更新天空盒子尺寸
      createSkyBox()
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
  if (!camera) return
  const minHeight = 50  // 最低高度
  const newY = camera.position.y / ZOOM_FACTOR
  camera.position.y = Math.max(newY, minHeight)
  if (controls) {
    controls.update()
  }
  updateZoomDisplay()
}

function zoomOut(): void {
  if (!camera) return
  // 最大高度：网格范围（场景最大边 * 2）
  const maxHeight = Math.max(actualCanvasWidth.value, actualCanvasHeight.value) * 2
  const newY = camera.position.y * ZOOM_FACTOR
  camera.position.y = Math.min(newY, maxHeight)
  if (controls) {
    controls.update()
  }
  updateZoomDisplay()
}

function resetView(): void {
  if (!camera || !controls || !containerRef.value) return
  const aspect = containerRef.value.clientWidth / containerRef.value.clientHeight
  const fovRad = THREE.MathUtils.degToRad(60 / 2)
  const heightForScene = Math.max(
    actualCanvasWidth.value / aspect,
    actualCanvasHeight.value
  ) / (2 * Math.tan(fovRad))
  camera.position.set(actualCanvasWidth.value / 2, heightForScene * 1.1, actualCanvasHeight.value / 2)
  controls.target.set(actualCanvasWidth.value / 2, 0, actualCanvasHeight.value / 2)
  camera.zoom = 1
  camera.updateProjectionMatrix()
  controls.update()
  zoomLevel.value = 1
}

function updateZoomDisplay(): void {
  if (!camera || !containerRef.value) return
  const aspect = containerRef.value.clientWidth / containerRef.value.clientHeight
  const fovRad = THREE.MathUtils.degToRad(60 / 2)
  const initialHeight = Math.max(
    actualCanvasWidth.value / aspect,
    actualCanvasHeight.value
  ) / (2 * Math.tan(fovRad)) * 1.65
  // 缩放比例 = 初始高度 / 当前高度（高度越低越大）
  zoomLevel.value = initialHeight / camera.position.y
}

function handleWheel(e: WheelEvent): void {
  e.preventDefault()
  if (e.deltaY < 0) zoomIn()
  else zoomOut()
}

// Pick point tool functions
function handleKeyDown(e: KeyboardEvent) {
  if (e.code === 'Escape' && isPickingMode.value) {
    isPickingMode.value = false
    mouseCoord.value = null
  }
}

function togglePickMode() {
  isPickingMode.value = !isPickingMode.value
  if (!isPickingMode.value) {
    mouseCoord.value = null
  }
}

function handleMouseMove(e: MouseEvent) {
  if (!isPickingMode.value || !containerRef.value || !camera || !raycaster || !groundMesh) return

  const rect = containerRef.value.getBoundingClientRect()
  const screenX = e.clientX - rect.left
  const screenY = e.clientY - rect.top
  const mouseX = (screenX / rect.width) * 2 - 1
  const mouseY = -(screenY / rect.height) * 2 + 1

  raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera)
  const intersects = raycaster.intersectObject(groundMesh)

  if (intersects.length > 0) {
    const point = intersects[0].point
    mouseCoord.value = {
      screenX: screenX + 15,
      screenY: screenY - 30,
      canvasX: point.x,
      canvasY: point.z
    }
  } else {
    mouseCoord.value = null
  }
}

function handleMouseLeave() {
  mouseCoord.value = null
}

function handleCanvasClick(e: MouseEvent) {
  if (!containerRef.value || !camera || !raycaster) return

  const rect = containerRef.value.getBoundingClientRect()
  const mouseX = ((e.clientX - rect.left) / rect.width) * 2 - 1
  const mouseY = -((e.clientY - rect.top) / rect.height) * 2 + 1

  raycaster.setFromCamera(new THREE.Vector2(mouseX, mouseY), camera)

  if (isPickingMode.value) {
    if (!groundMesh) return
    const intersects = raycaster.intersectObject(groundMesh)
    if (intersects.length > 0) {
      const point = intersects[0].point
      const marker: PickedMarker = {
        id: `marker_${++markerIdCounter}`,
        x: point.x,
        y: point.y,
        z: point.z
      }
      pickedMarkers.value.push(marker)
      copyCoordToClipboard(point.x, point.z)
    }
    return
  }

  const aircraftObjects = Array.from(aircraftInstances.values())
  if (aircraftObjects.length === 0) return
  const intersects = raycaster.intersectObjects(aircraftObjects, true)
  if (intersects.length === 0) return

  const entityId = resolveAircraftIdFromObject(intersects[0].object)
  if (entityId) {
    emit('entity-select', entityId)
  }
}

function getMarkerScreenStyle(marker: PickedMarker) {
  if (!camera || !containerRef.value) return { display: 'none' }

  const vector = new THREE.Vector3(marker.x, marker.y, marker.z)
  vector.project(camera)

  const rect = containerRef.value.getBoundingClientRect()
  const x = (vector.x * 0.5 + 0.5) * rect.width
  const y = (-vector.y * 0.5 + 0.5) * rect.height

  return {
    left: `${x}px`,
    top: `${y}px`
  }
}

function removeMarker(index: number) {
  pickedMarkers.value.splice(index, 1)
}

function copyMarkerCoord(marker: PickedMarker) {
  copyCoordToClipboard(marker.x, marker.z)
}

async function copyCoordToClipboard(x: number, y: number) {
  const text = `X: ${x.toFixed(0)}, Y: ${y.toFixed(0)}`
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(`已复制: ${text}`)
  } catch {
    ElMessage.error('复制失败')
  }
}

async function copyAllMarkers() {
  const text = pickedMarkers.value
    .map((m, i) => `${i + 1}. X: ${m.x.toFixed(0)}, Y: ${m.z.toFixed(0)}`)
    .join('\n')
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(`已复制 ${pickedMarkers.value.length} 个坐标`)
  } catch {
    ElMessage.error('复制失败')
  }
}

function renderGizmo(): void {
  if (!gizmoCanvasRef.value || !camera) return
  const ctx = gizmoCanvasRef.value.getContext('2d')
  if (!ctx) return

  const w = 100, h = 100
  const cx = w / 2, cy = h / 2
  const len = 30

  ctx.clearRect(0, 0, w, h)

  // 获取相机方向矩阵
  const mat = new THREE.Matrix4()
  mat.extractRotation(camera.matrixWorldInverse)

  // 三个轴方向
  const axes = [
    { dir: new THREE.Vector3(1, 0, 0), color: '#ff4444', label: 'X' },
    { dir: new THREE.Vector3(0, 1, 0), color: '#44ff44', label: 'Y' },
    { dir: new THREE.Vector3(0, 0, 1), color: '#4488ff', label: 'Z' }
  ]

  // 按深度排序（先画远的）
  const projected = axes.map(axis => {
    const v = axis.dir.clone().applyMatrix4(mat)
    return { ...axis, x: v.x * len, y: -v.y * len, depth: v.z }
  }).sort((a, b) => a.depth - b.depth)

  for (const axis of projected) {
    // 画轴线
    ctx.beginPath()
    ctx.moveTo(cx, cy)
    ctx.lineTo(cx + axis.x, cy + axis.y)
    ctx.strokeStyle = axis.color
    ctx.lineWidth = 2
    ctx.stroke()

    // 画箭头圆点
    ctx.beginPath()
    ctx.arc(cx + axis.x, cy + axis.y, 4, 0, Math.PI * 2)
    ctx.fillStyle = axis.color
    ctx.fill()

    // 画标签
    ctx.font = 'bold 11px monospace'
    ctx.fillStyle = axis.color
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(axis.label, cx + axis.x * 1.25, cy + axis.y * 1.25)
  }

  // 更新相机高度
  cameraHeight.value = camera.position.y
}

const SMOOTH_SPEED = 1  // 平滑速度系数（k=3时约1秒到达95%，匹配每秒更新间隔）
const SNAP_THRESHOLD = 0.1  // 距离小于此值直接吸附
let lastFrameTime = 0

function updateSmoothPositions(): void {
  const now = performance.now()
  const deltaTime = lastFrameTime ? Math.min((now - lastFrameTime) / 1000, 0.05) : 0.016
  lastFrameTime = now

  // 帧率无关的插值因子: 1 - e^(-speed * dt)
  const factor = 1 - Math.exp(-SMOOTH_SPEED * deltaTime)
  const labelScale = getLabelScaleByZoom()

  for (const [id, instance] of aircraftInstances) {
    const target = aircraftTargets.get(id)
    if (!target) continue

    // 计算距离
    const dx = target.x - instance.position.x
    const dy = target.y - instance.position.y
    const dz = target.z - instance.position.z
    const dist = Math.sqrt(dx * dx + dy * dy + dz * dz)

    if (dist < SNAP_THRESHOLD) {
      // 距离很近，直接吸附
      instance.position.set(target.x, target.y, target.z)
    } else {
      // 平滑插值
      instance.position.x += dx * factor
      instance.position.y += dy * factor
      instance.position.z += dz * factor
    }

    // 旋转平滑插值
    let deltaRot = target.rotY - instance.rotation.y
    while (deltaRot > Math.PI) deltaRot -= Math.PI * 2
    while (deltaRot < -Math.PI) deltaRot += Math.PI * 2
    if (Math.abs(deltaRot) < 0.001) {
      instance.rotation.y = target.rotY
    } else {
      instance.rotation.y += deltaRot * factor
    }

    const label = aircraftLabels.get(id)
    if (label?.element) {
      const content = label.element.querySelector('.aircraft-label-content') as HTMLElement | null
      if (content) {
        content.style.transform = `scale(${labelScale})`
        content.style.transformOrigin = 'center top'
      }
    }
  }
}


function getLabelScaleByZoom(): number {
  const zoom = zoomLevel.value
  if (!Number.isFinite(zoom) || zoom <= 0) return 0.3

  // 更激进的缩放曲线：
  // zoom=1 时约 0.3，避免默认视角遮挡模型
  // 远景（zoom<1）更小，近景（zoom>1）适度放大
  const curved = 0.08 + 0.22 * Math.pow(zoom, 0.65)
  return Math.min(1.0, Math.max(0.18, curved))
}

function startRenderLoop(): void {
  function animate(): void {
    animationFrameId = requestAnimationFrame(animate)
    controls?.update()
    updateSmoothPositions()
    if (renderer && scene && camera) {
      renderer.render(scene, camera)
      labelRenderer?.render(scene, camera)
      renderGizmo()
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
  aircraftTargets.clear()
  if (groundMesh) { disposeObject(groundMesh); groundMesh = null }
  if (gridFloor) { disposeObject(gridFloor); gridFloor = null }
  gridHelper = null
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

  &.picking-mode {
    cursor: crosshair;
  }

  canvas { display: block; width: 100%; height: 100%; }

  // 航空器 POI 标签样式
  :deep(.aircraft-label) {
    position: relative;
    pointer-events: none;

    .aircraft-label-content {
      display: inline-flex;
      flex-direction: column;
      align-items: flex-start;
      transform-origin: center top;
      will-change: transform;
    }

    .aircraft-label-top {
      position: relative;
      max-width: 180px;
      padding: 2px 10px;
      border-radius: 8px 8px 0 0;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.2px;
      color: #ffffff;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      border: 1px solid transparent;

      &::after {
        content: '';
        position: absolute;
        right: -1px;
        bottom: -1px;
        width: 10px;
        height: 10px;
        background: var(--canvas-bg, #1a1a2e);
        border-top-left-radius: 10px;
      }
    }

    .aircraft-label-bottom {
      margin-top: 0;
      padding: 4px 12px;
      border-radius: 0 8px 8px 8px;
      font-size: 16px;
      font-weight: 800;
      color: #ffffff;
      white-space: nowrap;
      max-width: 220px;
      overflow: hidden;
      text-overflow: ellipsis;
      border: 1px solid transparent;
      border-top: 0;
      box-shadow: none;
    }

    &.is-arrival {
      .aircraft-label-top,
      .aircraft-label-bottom {
        background: rgba(47, 127, 255, 0.6);
        border-color: #2f7fff;
      }
    }

    &.is-departure {
      .aircraft-label-top,
      .aircraft-label-bottom {
        background: rgba(255, 204, 64, 0.6);
        border-color: #ffcc40;
      }
    }

    &.is-unknown {
      .aircraft-label-top,
      .aircraft-label-bottom {
        background: rgba(16, 16, 16, 0.6);
        border-color: #101010;
      }
    }
  }
  .loading-overlay {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    z-index: 30;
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

  .vignette-overlay {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 2;
    background: radial-gradient(
      ellipse at center,
      transparent 58%,
      rgba(26, 26, 46, 0.24) 82%,
      rgba(26, 26, 46, 0.62) 100%
    );
  }


  .scene-gizmo {
    position: absolute;
    top: 16px;
    right: 16px;
    display: flex;
    flex-direction: column;
    align-items: center;
    z-index: 10;

    canvas {
      width: 100px;
      height: 100px;
      background: rgba(0, 0, 0, 0.4);
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.15);
    }

    .camera-height {
      margin-top: 4px;
      font-size: 11px;
      font-family: monospace;
      color: rgba(255, 255, 255, 0.7);
      background: rgba(0, 0, 0, 0.5);
      padding: 2px 8px;
      border-radius: 4px;
    }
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
      &.is-active { color: var(--el-color-primary); }
    }
    :deep(.el-divider--vertical) {
      margin: 0 4px;
      height: 16px;
    }
  }

  .marker-pin {
    position: absolute;
    transform: translate(-50%, -100%);
    cursor: pointer;
    z-index: 20;
    transition: transform 0.1s ease;

    &:hover {
      transform: translate(-50%, -100%) scale(1.1);
    }

    .pin-icon {
      font-size: 28px;
      color: var(--el-color-danger);
      filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.3));
    }

    .marker-delete {
      position: absolute;
      top: -4px;
      right: -10px;
      width: 16px;
      height: 16px;
      background: var(--el-color-danger);
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      opacity: 0;
      transition: opacity 0.2s ease;

      .el-icon {
        font-size: 10px;
        color: #fff;
      }
    }

    &:hover .marker-delete {
      opacity: 1;
    }
  }

  .mouse-coord-follow {
    position: absolute;
    pointer-events: none;
    background: rgba(0, 0, 0, 0.75);
    color: #fff;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
    font-family: monospace;
    white-space: nowrap;
    z-index: 100;
  }
}
</style>
