export type LifecycleKey =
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

export interface LifecycleCatalogItem {
  key: LifecycleKey
  name: string
  desc: string
}

export const LIFECYCLE_CATALOG: LifecycleCatalogItem[] = [
  { key: 'init', name: 'INITIALIZE', desc: '组件实例化时' },
  { key: 'start', name: 'START', desc: '仿真开始时' },
  { key: 'update', name: 'UPDATE', desc: '仿真时钟推进时' },
  { key: 'lateUpdate', name: 'LATEUPDATE', desc: 'Update 完成后' },
  { key: 'pause', name: 'PAUSE', desc: '仿真暂停时' },
  { key: 'resume', name: 'RESUME', desc: '仿真恢复时' },
  { key: 'stop', name: 'STOP', desc: '仿真停止时' },
  { key: 'destroy', name: 'DESTROY', desc: '组件销毁时' },
  { key: 'entityCreated', name: 'ENTITY_CREATED', desc: '实体创建时' },
  { key: 'entityDestroyed', name: 'ENTITY_DESTROYED', desc: '实体销毁时' },
  { key: 'flowCondition', name: 'FLOW_CONDITION', desc: '流程条件触发时' }
]

export const LIFECYCLE_KEY_SET = new Set(LIFECYCLE_CATALOG.map(item => item.key))

export const LIFECYCLE_CATALOG_MAP = new Map(
  LIFECYCLE_CATALOG.map(item => [item.key, item])
)
