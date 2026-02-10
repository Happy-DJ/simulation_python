<template>
  <div class="lifecycle-hooks-panel">
    <el-divider>生命周期 Hooks</el-divider>

    <div v-if="mode === 'hooks'" class="hooks-section">
      <div v-for="hookItem in hookList" :key="hookItem.key" class="hook-group">
        <div class="hook-label">
          <span class="hook-title">{{ hookItem.name || hookItem.label }}</span>
          <span v-if="hookItem.desc" class="hook-desc">{{ hookItem.desc }}</span>
        </div>
        <div class="hook-item">
          <el-input
            :model-value="hooksValue[hookItem.key] || ''"
            type="textarea"
            :rows="3"
            placeholder="输入逻辑代码..."
            resize="vertical"
            @update:model-value="updateHook(hookItem.key, $event)"
          />
          <div class="hook-actions">
            <el-button
              v-if="showCodeActions"
              size="small"
              text
              class="icon-action-btn"
              @click="$emit('openCodeEditor', hookItem.key, 0, 'hook')"
            >
              <el-icon><FullScreen /></el-icon>
              <template v-if="!actionIconOnly">全屏编辑</template>
            </el-button>
            <el-button
              v-if="hooksValue?.[hookItem.key]"
              size="small"
              text
              type="danger"
              class="icon-action-btn"
              @click="updateHook(hookItem.key, '')"
            >
              <el-icon><Delete /></el-icon>
              <template v-if="!actionIconOnly">清空</template>
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="hooks-section">
      <div v-for="(item, index) in selectedDefinitions" :key="`${item.key}-${index}`" class="hook-group">
        <div class="hook-label">
          <span class="hook-title">{{ item.name }}</span>
          <span class="hook-desc">{{ item.desc }}</span>
        </div>
        <div class="hook-item">
          <el-input
            :model-value="item.code"
            type="textarea"
            :rows="3"
            placeholder="输入逻辑代码..."
            resize="vertical"
            @update:model-value="updateDefinitionCode(item.key, $event)"
          />
          <div class="hook-actions">
            <el-button
              v-if="showCodeActions"
              size="small"
              text
              class="icon-action-btn"
              @click="$emit('openCodeEditor', item.key, index, 'hook')"
            >
              <el-icon><FullScreen /></el-icon>
              <template v-if="!actionIconOnly">全屏编辑</template>
            </el-button>
            <el-button v-if="allowRemove" size="small" text type="danger" class="icon-action-btn" @click="removeDefinition(index)">
              <el-icon><Delete /></el-icon>
              <template v-if="!actionIconOnly">移除</template>
            </el-button>
          </div>
        </div>
      </div>
      <el-empty v-if="selectedDefinitions.length === 0" description="暂无生命周期配置" :image-size="72" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Delete, FullScreen } from '@element-plus/icons-vue'

type HookListItem = { key: string; label?: string; name?: string; desc?: string }
type LifecycleDefinitionItem = {
  key: string
  label?: string
  enabled?: boolean
  description?: string
  code?: string
}

const props = withDefaults(
  defineProps<{
    mode?: 'hooks' | 'definitions'
    hookList: HookListItem[]
    hooks?: Record<string, string>
    definitions?: LifecycleDefinitionItem[]
    showCodeActions?: boolean
    allowRemove?: boolean
    actionIconOnly?: boolean
  }>(),
  {
    mode: 'hooks',
    hooks: () => ({}),
    definitions: () => [],
    showCodeActions: true,
    allowRemove: false,
    actionIconOnly: false
  }
)

const emit = defineEmits<{
  (e: 'update:hooks', val: Record<string, string>): void
  (e: 'update:definitions', val: LifecycleDefinitionItem[]): void
  (e: 'openCodeEditor', key: string, idx: number, target: 'hook' | 'prop'): void
}>()

const hooksValue = computed(() => props.hooks || {})
const definitionsValue = computed(() => props.definitions || [])
const actionIconOnly = computed(() => props.actionIconOnly)

const hookMap = computed(() => {
  const map = new Map<string, HookListItem>()
  props.hookList.forEach(item => map.set(item.key, item))
  return map
})

const selectedDefinitions = computed(() =>
  definitionsValue.value
    .map(def => {
      const meta = hookMap.value.get(def.key)
      if (!meta) return null
      return {
        key: def.key,
        name: meta.name || meta.label || def.key,
        desc: meta.desc || def.description || '',
        code: def.code || ''
      }
    })
    .filter((item): item is { key: string; name: string; desc: string; code: string } => !!item)
)

const updateHook = (key: string, code: string) => {
  emit('update:hooks', {
    ...hooksValue.value,
    [key]: code
  })
}

const updateDefinitionCode = (key: string, code: string) => {
  const next = definitionsValue.value.map(item => {
    if (item.key !== key) return item
    return {
      ...item,
      code
    }
  })
  emit('update:definitions', next)
}

const removeDefinition = (index: number) => {
  const target = selectedDefinitions.value[index]
  if (!target) return
  const next = definitionsValue.value.filter(item => item.key !== target.key)
  emit('update:definitions', next)
}
</script>

<style scoped lang="scss">
.hooks-section {
  margin-top: 12px;
}

.hook-group {
  margin-bottom: 16px;
  background: var(--card-bg);
  padding: 12px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
}

.hook-label {
  font-size: 12px;
  color: var(--text-color-secondary);
  margin-bottom: 10px;
  letter-spacing: 0.5px;
  font-weight: 600;
  display: flex;
  gap: 4px;
}

.hook-title {
  color: var(--text-color);
  font-weight: 600;
}

.hook-desc {
  font-size: 11px;
  color: var(--text-color-secondary);
}

.hook-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 4px;
}

.hook-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.icon-action-btn {
  :deep(.el-icon) {
    margin-right: 0;
  }
}
</style>

