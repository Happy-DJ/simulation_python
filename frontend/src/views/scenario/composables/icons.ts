import {
  Document,
  DataLine,
  Connection,
  Setting,
  Ship,
  Delete,
  Location,
  Monitor,
  Refresh,
  TrendCharts,
  Collection,
  PictureFilled
} from '@element-plus/icons-vue'
import { Split } from 'lucide-vue-next'
import type { VueIconComponent, ComponentItem } from '@/types'

export const iconMap: Record<string, VueIconComponent> = {
  flight_data_source: Document,
  csv_data_source: DataLine,
  static_data: Document,
  api_call: Connection,
  api_data: Connection,
  data_process: Setting,
  initialization: Setting,
  flight_generator: Ship,
  aircraft_generator: Ship,
  entity_generator: Ship,
  entity_destroyer: Delete,
  entity_update: Setting,
  destroyer: Delete,
  runway_manager: Location,
  stand_manager: Location,
  gate_manager: Location,
  path_follower: Connection,
  pathfinder: Connection,
  path_planning: Connection,
  collision_detection: Monitor,
  state_update: Setting,
  resource_coordinate: Location,
  condition_judgment: Split,
  loop_execution: Refresh,
  custom_logic: Setting,
  statistics_collector: TrendCharts,
  result_writer: Document,
  Box: Collection,
  Folder: Collection,
  Database: DataLine,
  Cpu: Setting,
  Layers: Collection,
  Grid: DataLine,
  Image: PictureFilled,
  FileText: Document,
  Settings: Setting,
  Cloud: Connection,
  MapPin: Location,
  Route: Connection,
  GitBranch: Split,
  RefreshCw: Refresh,
  Trash2: Delete,
  Plane: Ship,
  Activity: TrendCharts,
  Zap: Monitor
}

export const getIconForType = (type: string, components: ComponentItem[]): VueIconComponent => {
  const compIcon = components.find((comp) => comp.id === type)?.icon
  if (compIcon && compIcon in iconMap) {
    return iconMap[compIcon]
  }
  return iconMap[type] || Collection
}
