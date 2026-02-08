import {
  Scene, PerspectiveCamera, WebGLRenderer,
  AmbientLight, DirectionalLight, HemisphereLight,
  GridHelper, Color, Box3, Vector3, Mesh, Matrix4,
  MathUtils, FogExp2,
} from 'three'
import type { Object3D, Material } from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { ref, computed, onBeforeUnmount } from 'vue'

interface SceneNode {
  id: string
  name: string
  type: string
  children: SceneNode[]
  object3d: Object3D
}

interface ModelInfo {
  vertices: number
  triangles: number
  sizeX: number
  sizeY: number
  sizeZ: number
}

interface NodeTransform {
  position: { x: number; y: number; z: number }
  rotation: { x: number; y: number; z: number }
  scale: { x: number; y: number; z: number }
}

interface TextureMapInfo {
  name: string
  hasTexture: boolean
  color?: string
}

interface NodeMaterial {
  name: string
  type: string
  color?: string
  roughness?: number
  metalness?: number
  opacity?: number
  side?: string
  blending?: string
  textureMaps: TextureMapInfo[]
}

export type { SceneNode, ModelInfo, NodeTransform, NodeMaterial, TextureMapInfo }

export function useModelPreview() {
  const loading = ref(false)
  const error = ref<string | null>(null)
  const modelInfo = ref<ModelInfo | null>(null)
  const sceneNodes = ref<SceneNode[]>([])
  const selectedNode = ref<SceneNode | null>(null)
  const zoomLevel = ref(1)

  let scene: Scene | null = null
  let camera: PerspectiveCamera | null = null
  let renderer: WebGLRenderer | null = null
  let controls: OrbitControls | null = null
  let animationId = 0
  let initialCameraDist = 10
  let gizmoCanvas: HTMLCanvasElement | null = null

  const selectedNodeProps = computed<{ transform: NodeTransform; materials: NodeMaterial[] } | null>(() => {
    const node = selectedNode.value
    if (!node) return null
    const obj = node.object3d
    const transform: NodeTransform = {
      position: { x: +obj.position.x.toFixed(3), y: +obj.position.y.toFixed(3), z: +obj.position.z.toFixed(3) },
      rotation: {
        x: +MathUtils.radToDeg(obj.rotation.x).toFixed(1),
        y: +MathUtils.radToDeg(obj.rotation.y).toFixed(1),
        z: +MathUtils.radToDeg(obj.rotation.z).toFixed(1),
      },
      scale: { x: +obj.scale.x.toFixed(3), y: +obj.scale.y.toFixed(3), z: +obj.scale.z.toFixed(3) },
    }
    const materials: NodeMaterial[] = []
    if (obj instanceof Mesh) {
      const mats: Material[] = Array.isArray(obj.material) ? obj.material : [obj.material]
      for (const m of mats) {
        const mat: NodeMaterial = { name: m.name || '(unnamed)', type: m.type, textureMaps: [] }
        const a = m as unknown as Record<string, unknown>
        if (a.color && typeof (a.color as { getHexString?: unknown }).getHexString === 'function') {
          mat.color = '#' + (a.color as { getHexString(): string }).getHexString()
        }
        if (typeof a.roughness === 'number') mat.roughness = +a.roughness.toFixed(2)
        if (typeof a.metalness === 'number') mat.metalness = +a.metalness.toFixed(2)
        mat.opacity = +(m.opacity ?? 1).toFixed(2)

        const sideMap: Record<number, string> = { 0: 'FrontSide', 1: 'BackSide', 2: 'DoubleSide' }
        mat.side = sideMap[m.side] || String(m.side)

        const blendMap: Record<number, string> = { 0: 'NoBlending', 1: 'NormalBlending', 2: 'AdditiveBlending', 3: 'SubtractiveBlending', 4: 'MultiplyBlending', 5: 'CustomBlending' }
        mat.blending = blendMap[m.blending] || String(m.blending)

        const texNames: [string, string][] = [
          ['normalMap', '法线贴图'], ['vertexColors', '顶点颜色'],
          ['emissiveMap', '自发光贴图'], ['alphaMap', '透明贴图'],
          ['bumpMap', '凹凸贴图'], ['displacementMap', '位移贴图'],
          ['roughnessMap', '粗糙贴图'], ['metalnessMap', '金属贴图'],
          ['lightMap', '光照贴图'],
        ]
        for (const [key, label] of texNames) {
          const val = a[key]
          if (key === 'vertexColors') {
            mat.textureMaps.push({ name: label, hasTexture: !!val })
          } else {
            mat.textureMaps.push({ name: label, hasTexture: val != null })
          }
        }
        materials.push(mat)
      }
    }
    return { transform, materials }
  })

  function buildSceneTree(obj: Object3D): SceneNode {
    return {
      id: obj.uuid,
      name: obj.name || obj.type,
      type: obj.type,
      children: obj.children.map(c => buildSceneTree(c)),
      object3d: obj,
    }
  }

  function selectNode(nodeId: string) {
    function find(nodes: SceneNode[]): SceneNode | null {
      for (const n of nodes) {
        if (n.id === nodeId) return n
        const found = find(n.children)
        if (found) return found
      }
      return null
    }
    selectedNode.value = find(sceneNodes.value)
  }

  function renderGizmo(): void {
    if (!gizmoCanvas || !camera) return
    const ctx = gizmoCanvas.getContext('2d')
    if (!ctx) return

    const w = 100, h = 100
    const cx = w / 2, cy = h / 2
    const len = 30

    ctx.clearRect(0, 0, w, h)

    const mat = new Matrix4()
    mat.extractRotation(camera.matrixWorldInverse)

    const axes = [
      { dir: new Vector3(1, 0, 0), color: '#ff4444', label: 'X' },
      { dir: new Vector3(0, 1, 0), color: '#44ff44', label: 'Y' },
      { dir: new Vector3(0, 0, 1), color: '#4488ff', label: 'Z' },
    ]

    const projected = axes.map(axis => {
      const v = axis.dir.clone().applyMatrix4(mat)
      return { ...axis, x: v.x * len, y: -v.y * len, depth: v.z }
    }).sort((a, b) => a.depth - b.depth)

    for (const axis of projected) {
      ctx.beginPath()
      ctx.moveTo(cx, cy)
      ctx.lineTo(cx + axis.x, cy + axis.y)
      ctx.strokeStyle = axis.color
      ctx.lineWidth = 2
      ctx.stroke()

      ctx.beginPath()
      ctx.arc(cx + axis.x, cy + axis.y, 4, 0, Math.PI * 2)
      ctx.fillStyle = axis.color
      ctx.fill()

      ctx.font = 'bold 11px monospace'
      ctx.fillStyle = axis.color
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(axis.label, cx + axis.x * 1.25, cy + axis.y * 1.25)
    }
  }

  function init(container: HTMLElement, gizmoCanvasEl?: HTMLCanvasElement) {
    const w = container.clientWidth
    const h = container.clientHeight

    gizmoCanvas = gizmoCanvasEl || null

    scene = new Scene()
    scene.background = new Color(0x1a1a2e)
    scene.fog = new FogExp2(0x1a1a2e, 0.015)

    camera = new PerspectiveCamera(50, w / h, 0.1, 10000)
    camera.position.set(5, 4, 5)

    renderer = new WebGLRenderer({ antialias: true, alpha: false })
    renderer.setSize(w, h)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.shadowMap.enabled = true
    container.appendChild(renderer.domElement)

    controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.08
    controls.minDistance = 0.5
    controls.maxDistance = 500
    controls.target.set(0, 0, 0)

    const ambient = new AmbientLight(0xffffff, 0.6)
    scene.add(ambient)

    const dirLight = new DirectionalLight(0xffffff, 1.0)
    dirLight.position.set(5, 10, 5)
    dirLight.castShadow = true
    scene.add(dirLight)

    const hemiLight = new HemisphereLight(0xb1e1ff, 0x444444, 0.5)
    scene.add(hemiLight)

    const grid = new GridHelper(100, 100, 0x444466, 0x333355)
    scene.add(grid)

    function animate() {
      animationId = requestAnimationFrame(animate)
      controls?.update()
      if (renderer && scene && camera) {
        renderer.render(scene, camera)
        renderGizmo()
      }
      updateZoomDisplay()
    }
    animate()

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

  function updateZoomDisplay() {
    if (!camera || !controls) return
    const dist = camera.position.distanceTo(controls.target)
    zoomLevel.value = initialCameraDist / dist
  }

  async function loadModel(url: string) {
    if (!scene || !camera || !controls) return
    loading.value = true
    error.value = null
    modelInfo.value = null
    sceneNodes.value = []
    selectedNode.value = null

    const old = scene.getObjectByName('__model__')
    if (old) scene.remove(old)

    try {
      const loader = new GLTFLoader()
      const gltf = await loader.loadAsync(url)
      const model = gltf.scene
      model.name = '__model__'

      // Geometry stats
      let totalVertices = 0, totalTriangles = 0
      model.traverse(child => {
        if (child instanceof Mesh) {
          const geo = child.geometry
          totalVertices += geo.attributes.position?.count || 0
          totalTriangles += geo.index ? geo.index.count / 3 : (geo.attributes.position?.count || 0) / 3
        }
      })

      const box = new Box3().setFromObject(model)
      const center = box.getCenter(new Vector3())
      const size = box.getSize(new Vector3())
      model.position.sub(center)
      model.position.y -= box.min.y - center.y

      modelInfo.value = {
        vertices: totalVertices,
        triangles: Math.floor(totalTriangles),
        sizeX: +size.x.toFixed(3),
        sizeY: +size.y.toFixed(3),
        sizeZ: +size.z.toFixed(3),
      }

      scene.add(model)

      // Build scene tree
      sceneNodes.value = [buildSceneTree(model)]

      // Adjust camera
      const maxDim = Math.max(size.x, size.y, size.z)
      const dist = maxDim * 2
      initialCameraDist = dist
      camera.position.set(dist, dist * 0.7, dist)
      controls.target.set(0, size.y / 2 - (box.min.y - center.y), 0)
      controls.update()
      zoomLevel.value = 1
    } catch (e) {
      error.value = e instanceof Error ? e.message : '加载模型失败'
    } finally {
      loading.value = false
    }
  }

  function zoomIn() {
    if (!camera || !controls) return
    const dir = new Vector3().subVectors(camera.position, controls.target)
    dir.multiplyScalar(0.8)
    camera.position.copy(controls.target).add(dir)
    controls.update()
  }

  function zoomOut() {
    if (!camera || !controls) return
    const dir = new Vector3().subVectors(camera.position, controls.target)
    dir.multiplyScalar(1.25)
    camera.position.copy(controls.target).add(dir)
    controls.update()
  }

  function resetView() {
    if (!camera || !controls) return
    const dist = initialCameraDist
    camera.position.set(dist, dist * 0.7, dist)
    controls.target.set(0, 0, 0)
    controls.update()
    zoomLevel.value = 1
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
    gizmoCanvas = null
    modelInfo.value = null
    sceneNodes.value = []
    selectedNode.value = null
  }

  onBeforeUnmount(dispose)

  return {
    loading, error, modelInfo, sceneNodes, selectedNode, selectedNodeProps,
    zoomLevel, init, loadModel, selectNode, zoomIn, zoomOut, resetView, dispose,
  }
}
