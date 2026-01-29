<template>
  <div class="hidden-inputs">
    <input ref="fileInput" type="file" accept="image/*" class="hidden-input" @change="onFile" />
    <input ref="runwayBgInput" type="file" accept="image/*" class="hidden-input" @change="onRunwayBgFile" />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const emit = defineEmits<{
  (e: 'fileSelected', evt: Event): void
  (e: 'runwayBgSelected', evt: Event): void
}>()

const fileInput = ref<HTMLInputElement | null>(null)
const runwayBgInput = ref<HTMLInputElement | null>(null)

const triggerUpload = () => {
  fileInput.value?.click()
}

const triggerRunwayBgUpload = () => {
  runwayBgInput.value?.click()
}

const onFile = (evt: Event) => {
  emit('fileSelected', evt)
}

const onRunwayBgFile = (evt: Event) => {
  emit('runwayBgSelected', evt)
}

defineExpose({
  triggerUpload,
  triggerRunwayBgUpload
})
</script>

<style scoped lang="scss">
.hidden-inputs {
  display: none;
}
.hidden-input {
  display: none;
}
</style>
