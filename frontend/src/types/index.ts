export interface ResourceItem {
  id: string
  type: string
  name: string
  position: { x: number; y: number }
  properties: Record<string, any>
  icon?: string
  image?: string
}

export interface PathPoint {
  x: number
  y: number
  controlPoint1?: { x: number; y: number }
  controlPoint2?: { x: number; y: number }
  tags?: string[]
  tag?: string
}

export interface PathItem {
  id: string
  name: string
  points: PathPoint[]
  width?: number
  properties?: Record<string, any>
}

export interface ImageSourceConfig {
  width: number
  height: number
  scale: number
  resources: ResourceItem[]
  paths: PathItem[]
}

export interface ImageSourceItem {
  id: string
  name: string
  description?: string
  backgroundImage?: string
  config: ImageSourceConfig
  createdAt?: string
  updatedAt?: string
}

export interface ComponentRef {
  ref: string
  method: string
  params: any[]
}

export interface ComponentConnection {
  output: string
  target: string
  input: string
}

export interface ScenarioComponent {
  id: string
  type: string
  name: string
  position: { x: number; y: number }
  properties: Record<string, any>
  connections: ComponentConnection[]
}

export interface ScenarioConfig {
  imageSourceId?: string
  components: ScenarioComponent[]
  initFlow?: ScenarioComponent[]
  simFlow?: ScenarioComponent[]
  baseData?: Record<string, any>
  simulationDuration: number
  stepSize: number
}

export interface ScenarioItem {
  id: string
  name: string
  description?: string
  imageSourceId?: string
  config: ScenarioConfig
  createdAt?: string
  updatedAt?: string
}

export interface SimulationFrameEntity {
  id: string
  type: string
  position: { x: number; y: number }
  state: string
  properties: Record<string, any>
}

export interface SimulationFrame {
  time: number
  simTime: string
  entities: SimulationFrameEntity[]
  events: any[]
}

export interface SimulationItem {
  id: string
  scenarioId: string
  status: string
  progress: number
  duration: number
  resultPath?: string
  errorMessage?: string
  startedAt?: string
  completedAt?: string
  createdAt?: string
}
