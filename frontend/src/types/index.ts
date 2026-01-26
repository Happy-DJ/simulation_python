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


// ============ Component Management Types ============

export interface ComponentCategory {
  id: string
  name: string
  code: string
  icon: string
  iconColor: string
  parentId: string | null
  sortOrder: number
  type: 'image_source' | 'scenario'
  componentCount?: number
  createdAt?: string
  updatedAt?: string
  children?: ComponentCategory[]
}

export interface ComponentPropertyOption {
  value: string
  label: string
}

export interface ComponentPropertyDef {
  name: string
  label: string
  type: string // string, number, boolean, select, file, json, component_ref, image_source_ref, conditions
  required?: boolean
  default?: any
  options?: ComponentPropertyOption[]
  description?: string
  accept?: string
}

export interface ComponentInputDef {
  name: string
  label: string
}

export interface ComponentOutputDef {
  name: string
  label: string
}

export interface ComponentMethodDef {
  name: string
  label: string
  params?: string[]
  returns?: string
}

export interface ComponentDefinition {
  properties: ComponentPropertyDef[]
  inputs: ComponentInputDef[]
  outputs: ComponentOutputDef[]
  methods: ComponentMethodDef[]
}

export interface ComponentItem {
  id: string
  name: string
  code: string
  description?: string
  icon: string
  iconColor: string
  backgroundColor: string
  titleColor: string
  titlePosition: 'top' | 'center' | 'bottom'
  categoryId: string | null
  type: 'image_source' | 'scenario'
  scope: 'init' | 'sim' | 'common' | null
  status: 'enabled' | 'disabled'
  version: number
  definition: ComponentDefinition
  createdAt?: string
  updatedAt?: string
}

export interface ComponentVersion {
  id: string
  componentId: string
  version: number
  changeSummary?: string
  definition: ComponentDefinition
  createdAt?: string
}
