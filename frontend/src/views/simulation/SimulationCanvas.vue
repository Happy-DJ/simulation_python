<template>
  <div class="konva-wrap">
    <v-stage :config="stageCfg">
      <v-layer>
        <v-image v-if="bgImage" :config="bgConfig" />
        <template v-for="e in filteredEntities" :key="e.id">
          <!-- Online mode: circle -->
          <template v-if="mode === 'online'">
            <v-circle :config="entityCircleConfig(e)" />
            <v-text :config="entityTextConfig(e)" />
          </template>
          <!-- Offline mode: airplane icon with rotation -->
          <template v-else-if="mode === 'offline'">
            <v-image
              v-if="airplaneIcon"
              :config="entityAirplaneConfig(e)"
            />
            <v-text :config="entityTextConfig(e)" />
          </template>
        </template>
      </v-layer>
    </v-stage>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const getCssVar = (name: string) => {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

interface Props {
  stageCfg: Record<string, unknown>
  bgImage: HTMLImageElement | null
  bgConfig: Record<string, unknown>
  filteredEntities: Array<{
    id: string
    position?: { x: number; y: number }
    rotation?: number
    [key: string]: unknown
  }>
  mode?: 'online' | 'offline'
}

const props = withDefaults(defineProps<Props>(), {
  mode: 'online'
})

// Load airplane icon for offline mode
const airplaneIcon = ref<HTMLImageElement | null>(null)

onMounted(() => {
  const img = new Image()
  img.src = '/icon/airport/airport.png'
  img.onload = () => {
    airplaneIcon.value = img
  }
})

// Helpers for Konva config
const entityCircleConfig = (e: Props['filteredEntities'][number]) => ({
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  radius: 8,
  fill: getCssVar("--primary-color"),
  stroke: getCssVar("--border-color"),
  strokeWidth: 1,
  shadowColor: getCssVar("--primary-color"),
  shadowBlur: 5
})

const entityTextConfig = (e: Props['filteredEntities'][number]) => ({
  x: (e.position?.x || 0) + 10,
  y: (e.position?.y || 0) - 6,
  text: e.id,
  fontSize: 12,
  fill: getCssVar("--text-color"),
  shadowColor: "black",
  shadowBlur: 2
})

// Airplane icon config for offline mode (40x40, centered, with rotation)
const entityAirplaneConfig = (e: Props['filteredEntities'][number]) => ({
  image: airplaneIcon.value,
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  width: 40,
  height: 40,
  offsetX: 20,  // Center the icon horizontally
  offsetY: 20,  // Center the icon vertically
  rotation: e.rotation || 0  // Degrees, 0=up, clockwise
})
</script>

<style scoped lang="scss">
.konva-wrap {
  flex: 1;
  border: 1px solid var(--border-color);
  border-radius: 4px;
  background: var(--canvas-bg);
  backdrop-filter: blur(6px);
  overflow: hidden;
  position: relative;
}
</style>
