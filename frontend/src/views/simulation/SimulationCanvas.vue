<template>
  <div class="konva-wrap">
    <v-stage :config="stageCfg">
      <v-layer>
        <v-image v-if="bgImage" :config="bgConfig" />
        <template v-for="e in filteredEntities" :key="e.id">
          <v-circle :config="entityCircleConfig(e)" />
          <v-text :config="entityTextConfig(e)" />
        </template>
      </v-layer>
    </v-stage>
  </div>
</template>

<script setup lang="ts">
const getCssVar = (name: string) => {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

defineProps<{
  stageCfg: any
  bgImage: HTMLImageElement | null
  bgConfig: any
  filteredEntities: any[]
}>()

// Helpers for Konva config
const entityCircleConfig = (e: any) => ({
  x: e.position?.x || 0,
  y: e.position?.y || 0,
  radius: 8,
  fill: getCssVar("--primary-color"),
  stroke: getCssVar("--border-color"),
  strokeWidth: 1,
  shadowColor: getCssVar("--primary-color"),
  shadowBlur: 5
})

const entityTextConfig = (e: any) => ({
  x: (e.position?.x || 0) + 10,
  y: (e.position?.y || 0) - 6,
  text: e.id,
  fontSize: 12,
  fill: getCssVar("--text-color"),
  shadowColor: "black",
  shadowBlur: 2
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
