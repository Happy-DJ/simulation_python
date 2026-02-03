<template>
  <div ref="containerRef" class="simulation-3d-canvas">
    <canvas ref="canvasRef"></canvas>
    <div v-if="loading" class="loading-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载3D模型中...</span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 3D Simulation Canvas Component
 * 
 * Uses three.js to render C919 aircraft models with orthographic top-down view.
 * Supports real-time position/rotation updates from trajectory playback.
 * 
 * @file frontend/src/views/simulation/Simulation3DCanvas.vue
 */
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

// ============ Types ============

interface Entity {
  id: string
  position: { x: number; y: number }
  rotation?: number  // degrees, 0 = north, clockwise
  [key: string]: unknown
}

interface Props {
  entities: Entity[]
  backgroundImage?: string
  width?: number
  height?: number
}

// ============ Props ============

const props = withDefaults(defineProps<Props>(), {
  entities: () => [],
  width: 1920,
  height: 1080
})

// ============ Refs ============

const containerRef = ref<HTMLDivElement>()
const canvasRef = ref<HTMLCanvasElement>()
const loading = ref(true)

// ============ Three.js State ============

let scene: THREE.Scene | null = null
let camera: THREE.OrthographicCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let aircraftModel: THREE.Group | null = null
let groundMesh: THREE.Mesh | null = null
let animationFrameId: number | null = null

// Map of entity ID -> cloned aircraft instance
const aircraftInstances = new Map<string, THREE.Group>()

// ============ Lifecycle ============

onMounted(async () => {
  initScene()
  await loadAircraftModel()
  updateAircraftPositions(props.entities)
  startRenderLoop()
  loading.value = false
})

onUnmounted(() => {
  cleanup()
})

// ============ Watchers ============

watch(() => props.entities, (newEntities) => {
  updateAircraftPositions(newEntities)
}, { deep: true })

watch(() => props.backgroundImage, (newBg) => {
  if (newBg) {
    updateGroundTexture(newBg)
  }
})

// ============ Scene Initialization ============

function initScene(): void {
  if (!canvasRef.value || !containerRef.value) return

  // Create scene with sky blue background
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0x87ceeb)

  // Create orthographic camera for top-down view
  const containerWidth = containerRef.value.clientWidth || props.width
  const containerHeight = containerRef.value.clientHeight || props.height
  const aspect = containerWidth / containerHeight
  const frustumSize = props.height

  camera = new THREE.OrthographicCamera(
    -frustumSize * aspect / 2,
    frustumSize * aspect / 2,
    frustumSize / 2,
    -frustumSize / 2,
    1,
    2000
  )
  // Position camera above center, looking down
  camera.position.set(props.width / 2, 1000, props.height / 2)
  camera.lookAt(props.width / 2, 0, props.height / 2)

  // Create renderer
  renderer = new THREE.WebGLRenderer({
    canvas: canvasRef.value,
    antialias: true
  })
  renderer.setSize(containerWidth, containerHeight)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))

  // Add ambient light (soft overall illumination)
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
  scene.add(ambientLight)

  // Add directional light (sun-like)
  const directionalLight = new THREE.DirectionalLight(0xffffff, 0.4)
  directionalLight.position.set(100, 200, 100)
  scene.add(directionalLight)

  // Create ground plane
  createGroundPlane()

  // Listen for window resize
  window.addEventListener('resize', handleResize)
}

function createGroundPlane(): void {
  if (!scene) return

  const groundGeometry = new THREE.PlaneGeometry(props.width, props.height)
  const groundMaterial = new THREE.MeshBasicMaterial({ 
    color: 0x2a2a2a,
    side: THREE.DoubleSide
  })
  groundMesh = new THREE.Mesh(groundGeometry, groundMaterial)
  
  // Rotate to horizontal and position at center
  groundMesh.rotation.x = -Math.PI / 2
  groundMesh.position.set(props.width / 2, 0, props.height / 2)
  
  scene.add(groundMesh)
}

// ============ Model Loading ============

async function loadAircraftModel(): Promise<void> {
  const loader = new GLTFLoader()
  
  try {
    const gltf = await loader.loadAsync('/airport/c919/c919.glb')
    const model = gltf.scene
    
    // Scale model appropriately for the scene
    // Adjust this value based on actual model size vs canvas dimensions
    model.scale.set(10, 10, 10)
    
    // Center the model's pivot point if needed
    const box = new THREE.Box3().setFromObject(model)
    const center = box.getCenter(new THREE.Vector3())
    model.position.sub(center)
    
    aircraftModel = model
  } catch (error) {
    console.error('Failed to load C919 model:', error)
    ElMessage.error('加载飞机模型失败，请检查模型文件')
  }
}

// ============ Aircraft Position Updates ============

function updateAircraftPositions(entities: Entity[]): void {
  if (!scene || !aircraftModel) return

  const currentIds = new Set(entities.map(e => e.id))

  // Remove instances that are no longer in entities
  for (const [id, instance] of aircraftInstances) {
    if (!currentIds.has(id)) {
      scene.remove(instance)
      disposeObject(instance)
      aircraftInstances.delete(id)
    }
  }

  // Update or create instances for each entity
  for (const entity of entities) {
    let instance = aircraftInstances.get(entity.id)

    // Create new instance if doesn't exist
    if (!instance) {
      instance = aircraftModel.clone()
      scene.add(instance)
      aircraftInstances.set(entity.id, instance)
    }

    // Update position: 2D (x, y) -> 3D (x, elevation, z)
    // y in 2D becomes z in 3D (depth), aircraft hovers slightly above ground
    instance.position.set(
      entity.position.x,
      5,  // Slight elevation above ground
      entity.position.y
    )

    // Update rotation around Y axis (vertical axis for top-down view)
    // 0 degrees = facing up (north), clockwise rotation
    if (entity.rotation !== undefined) {
      const radians = THREE.MathUtils.degToRad(-entity.rotation + 90)
      instance.rotation.y = radians
    }
  }
}

// ============ Ground Texture ============

function updateGroundTexture(imagePath: string): void {
  if (!groundMesh) return

  const textureLoader = new THREE.TextureLoader()
  
  textureLoader.load(
    imagePath,
    (texture) => {
      // Dispose old material
      if (groundMesh!.material instanceof THREE.Material) {
        groundMesh!.material.dispose()
      }
      
      // Apply new textured material
      groundMesh!.material = new THREE.MeshBasicMaterial({
        map: texture,
        side: THREE.DoubleSide
      })
    },
    undefined,
    (error) => {
      console.error('Failed to load ground texture:', error)
    }
  )
}

// ============ Render Loop ============

function startRenderLoop(): void {
  function animate(): void {
    animationFrameId = requestAnimationFrame(animate)
    
    if (renderer && scene && camera) {
      renderer.render(scene, camera)
    }
  }
  
  animate()
}

// ============ Resize Handler ============

function handleResize(): void {
  if (!containerRef.value || !renderer || !camera) return

  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight

  // Update renderer size
  renderer.setSize(width, height)

  // Update camera frustum
  const aspect = width / height
  const frustumSize = props.height

  camera.left = -frustumSize * aspect / 2
  camera.right = frustumSize * aspect / 2
  camera.top = frustumSize / 2
  camera.bottom = -frustumSize / 2
  camera.updateProjectionMatrix()
}

// ============ Cleanup ============

function disposeObject(obj: THREE.Object3D): void {
  obj.traverse((child) => {
    if (child instanceof THREE.Mesh) {
      child.geometry?.dispose()
      if (Array.isArray(child.material)) {
        child.material.forEach(m => m.dispose())
      } else if (child.material) {
        child.material.dispose()
      }
    }
  })
}

function cleanup(): void {
  // Stop render loop
  if (animationFrameId !== null) {
    cancelAnimationFrame(animationFrameId)
    animationFrameId = null
  }

  // Remove resize listener
  window.removeEventListener('resize', handleResize)

  // Dispose all aircraft instances
  for (const instance of aircraftInstances.values()) {
    disposeObject(instance)
  }
  aircraftInstances.clear()

  // Dispose ground mesh
  if (groundMesh) {
    disposeObject(groundMesh)
    groundMesh = null
  }

  // Dispose aircraft model template
  if (aircraftModel) {
    disposeObject(aircraftModel)
    aircraftModel = null
  }

  // Dispose renderer
  if (renderer) {
    renderer.dispose()
    renderer = null
  }

  // Clear scene
  if (scene) {
    scene.clear()
    scene = null
  }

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

  canvas {
    display: block;
    width: 100%;
    height: 100%;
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

    .el-icon {
      font-size: 36px;
      color: var(--el-color-primary);
    }

    span {
      font-size: 14px;
      color: #fff;
      letter-spacing: 0.5px;
    }
  }
}
</style>
