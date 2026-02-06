import {
  Scene, PerspectiveCamera, WebGLRenderer,
  AmbientLight, DirectionalLight, HemisphereLight,
  GridHelper, Color, Box3, Vector3,
} from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { ref, onBeforeUnmount } from 'vue'

export function useModelPreview() {
  const loading = ref(false)
  const error = ref<string | null>(null)

  let scene: Scene | null = null
  let camera: PerspectiveCamera | null = null
  let renderer: WebGLRenderer | null = null
  let controls: OrbitControls | null = null
  let animationId = 0

  function init(container: HTMLElement) {
    const w = container.clientWidth
    const h = container.clientHeight

    // Scene
    scene = new Scene()
    scene.background = new Color(0x1a1a2e)

    // Camera
    camera = new PerspectiveCamera(50, w / h, 0.1, 10000)
    camera.position.set(5, 4, 5)

    // Renderer
    renderer = new WebGLRenderer({ antialias: true, alpha: false })
    renderer.setSize(w, h)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.shadowMap.enabled = true
    container.appendChild(renderer.domElement)

    // Controls
    controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.08
    controls.minDistance = 0.5
    controls.maxDistance = 500
    controls.target.set(0, 0, 0)

    // Lights
    const ambient = new AmbientLight(0xffffff, 0.6)
    scene.add(ambient)

    const dirLight = new DirectionalLight(0xffffff, 1.0)
    dirLight.position.set(5, 10, 5)
    dirLight.castShadow = true
    scene.add(dirLight)

    const hemiLight = new HemisphereLight(0xb1e1ff, 0x444444, 0.5)
    scene.add(hemiLight)

    // Grid
    const grid = new GridHelper(100, 100, 0x444466, 0x333355)
    scene.add(grid)

    // Animate
    function animate() {
      animationId = requestAnimationFrame(animate)
      controls?.update()
      if (renderer && scene && camera) {
        renderer.render(scene, camera)
      }
    }
    animate()

    // Resize
    const observer = new ResizeObserver(() => {
      if (!container || !camera || !renderer) return
      const nw = container.clientWidth
      const nh = container.clientHeight
      camera.aspect = nw / nh
      camera.updateProjectionMatrix()
      renderer.setSize(nw, nh)
    })
    observer.observe(container)
  }

  async function loadModel(url: string) {
    if (!scene || !camera || !controls) return
    loading.value = true
    error.value = null

    // Remove old model
    const old = scene.getObjectByName('__model__')
    if (old) scene.remove(old)

    try {
      const loader = new GLTFLoader()
      const gltf = await loader.loadAsync(url)
      const model = gltf.scene
      model.name = '__model__'

      // Center model at origin
      const box = new Box3().setFromObject(model)
      const center = box.getCenter(new Vector3())
      const size = box.getSize(new Vector3())
      model.position.sub(center)
      model.position.y -= box.min.y - center.y // Place on ground

      scene.add(model)

      // Adjust camera
      const maxDim = Math.max(size.x, size.y, size.z)
      const dist = maxDim * 2
      camera.position.set(dist, dist * 0.7, dist)
      controls.target.set(0, size.y / 2 - (box.min.y - center.y), 0)
      controls.update()
    } catch (e) {
      error.value = e instanceof Error ? e.message : '加载模型失败'
    } finally {
      loading.value = false
    }
  }

  function resetView() {
    if (!camera || !controls) return
    camera.position.set(5, 4, 5)
    controls.target.set(0, 0, 0)
    controls.update()
  }

  function dispose() {
    cancelAnimationFrame(animationId)
    controls?.dispose()
    renderer?.dispose()
    if (renderer?.domElement?.parentElement) {
      renderer.domElement.parentElement.removeChild(renderer.domElement)
    }
    scene = null
    camera = null
    renderer = null
    controls = null
  }

  onBeforeUnmount(dispose)

  return { loading, error, init, loadModel, resetView, dispose }
}
