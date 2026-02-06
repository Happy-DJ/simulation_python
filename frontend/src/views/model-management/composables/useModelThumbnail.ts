import {
  Scene, PerspectiveCamera, WebGLRenderer,
  AmbientLight, DirectionalLight,
  Color, Box3, Vector3,
} from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

export async function generateThumbnail(fileUrl: string, width = 400, height = 300): Promise<Blob> {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height

  const scene = new Scene()
  scene.background = new Color(0x1a1a2e)

  const camera = new PerspectiveCamera(50, width / height, 0.1, 10000)
  const renderer = new WebGLRenderer({ canvas, antialias: true })
  renderer.setSize(width, height)

  // Lights
  scene.add(new AmbientLight(0xffffff, 0.7))
  const dir = new DirectionalLight(0xffffff, 1.0)
  dir.position.set(5, 10, 5)
  scene.add(dir)

  // Load model
  const loader = new GLTFLoader()
  const gltf = await loader.loadAsync(fileUrl)
  const model = gltf.scene

  // Center
  const box = new Box3().setFromObject(model)
  const center = box.getCenter(new Vector3())
  const size = box.getSize(new Vector3())
  model.position.sub(center)
  model.position.y -= box.min.y - center.y
  scene.add(model)

  // Position camera
  const maxDim = Math.max(size.x, size.y, size.z)
  const dist = maxDim * 1.8
  camera.position.set(dist * 0.8, dist * 0.6, dist * 0.8)
  camera.lookAt(0, size.y * 0.3, 0)

  // Render
  renderer.render(scene, camera)

  // Export
  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        renderer.dispose()
        if (blob) resolve(blob)
        else reject(new Error('Failed to generate thumbnail'))
      },
      'image/png'
    )
  })
}
