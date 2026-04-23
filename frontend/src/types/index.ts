export interface ResourceItem {
  id: string
  type: string
  name: string
  position: { x: number; y: number }
  properties: Record<string, unknown>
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
  properties?: Record<string, unknown>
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
  params: unknown[]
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
  properties: Record<string, unknown>
  connections: ComponentConnection[]
}

export interface ScenarioConfig {
  imageSourceId?: string
  initFlow?: ScenarioComponent[]
  simFlow?: ScenarioComponent[]
  baseData?: Record<string, unknown>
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
  properties: Record<string, unknown>
}

export interface SimulationFrame {
  time: number
  simTime: string
  entities: SimulationFrameEntity[]
  events: unknown[]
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

export type ComponentFormType =
  | 'input'
  | 'textarea'
  | 'input-number'
  | 'switch'
  | 'select'
  | 'radio'
  | 'checkbox'
  | 'upload'
  | 'json-editor'
  | 'component-ref'
  | 'image-source-ref'
  | 'conditions'
  | 'divider'

export interface ComponentPropertyOption {
  key?: string
  value: string | number | boolean
  label: string
  disabled?: boolean
}

export interface ComponentPropertyLayout {
  groupKey?: string
  groupTitle?: string
  span?: number
  row?: number
  inline?: boolean
}

export interface ComponentPropertyUploadConfig {
  accept?: string[]
  multiple?: boolean
  limit?: number
}

export interface ComponentPropertyOptionConfig {
  keyField?: string
  valueField?: string
  labelField?: string
}

export interface ComponentPropertyDef {
  name: string
  label: string
  type?: string // deprecated: legacy type
  formType?: ComponentFormType
  required?: boolean
  disabled?: boolean
  default?: unknown
  formProps?: Record<string, unknown>
  uploadConfig?: ComponentPropertyUploadConfig
  layout?: ComponentPropertyLayout
  options?: ComponentPropertyOption[]
  optionConfig?: ComponentPropertyOptionConfig
  description?: string
  accept?: string // deprecated: legacy file accept
  contentPosition?: 'left' | 'center' | 'right'
  borderStyle?: string
}

export interface ComponentInputDef {
  name: string
  label: string
}

export interface ComponentOutputDef {
  name: string
  label: string
}

export interface ComponentLifecycleDef {
  key:
    | 'init'
    | 'start'
    | 'update'
    | 'lateUpdate'
    | 'pause'
    | 'resume'
    | 'stop'
    | 'destroy'
    | 'entityCreated'
    | 'entityDestroyed'
    | 'flowCondition'
  label: string
  enabled?: boolean
  description?: string
  code?: string
}

export type ComponentMethodReturnType = 'void' | 'string' | 'number' | 'boolean' | 'object' | 'array' | 'any'

export interface ComponentMethodParamDef {
  name: string
  type: string
  required?: boolean
  default?: unknown
  description?: string
}

export interface ComponentMethodDef {
  name: string
  label: string
  params?: ComponentMethodParamDef[]
  returns?: string // deprecated: legacy field
  returnType?: ComponentMethodReturnType
  language?: 'java' | 'python' | 'javascript'
  code?: string
}

export interface ComponentDefinition {
  properties: ComponentPropertyDef[]
  lifecycle?: ComponentLifecycleDef[]
  methods: ComponentMethodDef[]
  inputs?: ComponentInputDef[] // deprecated: compatibility
  outputs?: ComponentOutputDef[] // deprecated: compatibility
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
  category?: string  // Category code (e.g., "data", "entity") - returned by /api/scenarios/components/available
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

// ============ LogicFlow Types ============
// Minimal type definitions for LogicFlow graph data
// (Library does not export these types directly)

export interface LogicFlowNode {
  id: string
  type: string
  x: number
  y: number
  text?: string | { x: number; y: number; value: string }
  properties?: Record<string, unknown>
}

export interface LogicFlowEdge {
  id: string
  type: string
  sourceNodeId: string
  targetNodeId: string
  startPoint?: { x: number; y: number }
  endPoint?: { x: number; y: number }
  text?: string | { x: number; y: number; value: string }
  properties?: Record<string, unknown>
  // Custom properties for scenario flow
  outputPort?: string
  inputPort?: string
}

export interface LogicFlowGraphData {
  nodes: LogicFlowNode[]
  edges: LogicFlowEdge[]
}

// ============ SSE Types ============
// Generic SSE message types for real-time updates

export interface SSEMessage<T = unknown> {
  type: string
  data: T
  timestamp: string
}

export type SSEMessageHandler<T = unknown> = (message: SSEMessage<T>) => void

// SSE message data types for component management
export interface SSECategoryCountUpdate {
  categoryId: string
  componentCount: number
}

export interface SSEComponentEvent {
  type: 'component'
}

export interface SSECategoryEvent {
  type: 'category'
}

// ============ Simulation Statistics Types ============

export interface SimulationHourlyData {
  hour: number
  arrivals: number
  departures: number
  entityCount: number
}

export interface SimulationStatistics {
  totalArrivals: number
  totalDepartures: number
  avgTaxiTime: number
  maxEntities: number
  hourlyStats: SimulationHourlyData[]
}

export interface SimulationEntityTimeline {
  time: number
  state: string
  position: { x: number; y: number }
  properties?: Record<string, unknown>
}

// ============ Konva Types ============
// Minimal type definitions for Konva stage/event handling

export interface KonvaVector2d {
  x: number
  y: number
}

export interface KonvaStageRuntime {
  getPointerPosition: () => KonvaVector2d | null
  position: (pos?: KonvaVector2d) => KonvaVector2d
  setPointersPositions: (evt: DragEvent | MouseEvent) => void
  getAbsoluteTransform: () => KonvaTransform
  container: () => HTMLDivElement
  batchDraw: () => void
}

export interface KonvaTransform {
  copy: () => KonvaTransformCopy
}

export interface KonvaTransformCopy {
  invert: () => KonvaTransformInvert
}

export interface KonvaTransformInvert {
  point: (pos: KonvaVector2d) => KonvaVector2d
}

export interface KonvaStageRef {
  getStage: () => KonvaStageRuntime
}

export interface KonvaStageEvent {
  target: KonvaStageRef & { className?: string; getClassName?: () => string }
  evt?: { detail?: number }
}

export interface KonvaPathLineClickEvent {
  evt?: MouseEvent
  target: KonvaStageRef
}

export interface KonvaNodeRef {
  getNode: () => unknown
}

export interface KonvaPointDragEvent {
  target: { position: () => KonvaVector2d }
}

export interface KonvaTransformNode {
  scaleX(value?: number): number
  scaleY(value?: number): number
  width(): number
  height(): number
  x(): number
  y(): number
}

export interface KonvaTransformEvent {
  target: KonvaTransformNode
}

export interface KonvaDragEndEvent {
  target: { position: () => KonvaVector2d }
}

// ============ Offline Simulation Types ============

export interface TrajectoryEntity {
  cfno?: string  // Call sign (机号)
  cftp?: string  // Aircraft type (机型)
  trcd?: string  // Airline code
  alcp?: string  // Airline name
  afn?: string   // Flight display number
  flio?: string  // Flight in/out flag: A(进港) / D(出港)
  vip?: number   // VIP level
  flno?: string  // Flight number (航班号)
  fttx: number   // X position (pixels)
  fttz: number   // Y position (pixels)
  ftty?: number  // Height (高度，默认0)
  ftrt?: number  // Rotation (degrees, clockwise, 0=up)
  ftsp?: string | number  // Speed
}

export interface TrajectoryFrame {
  syst: string  // System time "YYYY-MM-DD HH:MM:SS"
  actr: TrajectoryEntity[]
}

export interface OfflineSimulationItem {
  id: string
  name: string
  description?: string
  trajectoryPath: string
  backgroundImage?: string
  frameCount: number
  duration: number
  canvasWidth: number
  canvasHeight: number
  createdAt: string
  updatedAt: string
}

export interface OfflineSimulationListResponse {
  items: OfflineSimulationItem[]
  total: number
  page: number
  size: number
}

// ============ Vue Icon Component Type ============
import type { Component, FunctionalComponent, DefineComponent } from 'vue'

export type VueIconComponent = Component | FunctionalComponent | DefineComponent<Record<string, unknown>, Record<string, unknown>, Record<string, unknown>>

// ============ Model Management Types ============

export interface ModelCategory {
  id: string
  name: string
  code: string
  icon: string
  iconColor: string
  parentId: string | null
  sortOrder: number
  modelCount?: number
  createdAt?: string
  updatedAt?: string
  children?: ModelCategory[]
}

export interface Model3DItem {
  id: string
  name: string
  code: string
  description?: string
  categoryId: string | null
  filePath: string
  fileName: string
  fileSize: number
  fileFormat: string
  thumbnailPath?: string
  status: 'enabled' | 'disabled'
  version: number
  tags: string[]
  createdAt?: string
  updatedAt?: string
}

