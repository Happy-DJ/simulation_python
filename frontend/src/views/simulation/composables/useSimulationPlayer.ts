import { ref, watch, onBeforeUnmount } from "vue"
import { useSimulationStore } from "@/stores/simulation"

export function useSimulationPlayer(
  selectedSimulationId: { value: string | null },
  duration: { value: number }
) {
  const simulationStore = useSimulationStore()
  
  const currentTime = ref(0)
  const speed = ref(1)
  const isPlaying = ref(false)
  const timer = ref<number | null>(null)
  
  const speedOptions = [1, 5, 10, 20, 30]

  const fetchFrame = async (time: number) => {
    if (!selectedSimulationId.value) return
    await simulationStore.getFrame(selectedSimulationId.value, time, speed.value)
  }

  const stopPlayback = () => {
    isPlaying.value = false
    if (timer.value) {
      clearInterval(timer.value)
      timer.value = null
    }
  }

  const startPlayback = () => {
    isPlaying.value = true
    stopPlayback()
    timer.value = window.setInterval(async () => {
      if (currentTime.value >= duration.value) {
        stopPlayback()
        return
      }
      currentTime.value = Math.min(currentTime.value + speed.value, duration.value)
      await fetchFrame(currentTime.value)
    }, 1000)
  }

  const togglePlay = () => {
    if (!selectedSimulationId.value) return
    if (isPlaying.value) {
      stopPlayback()
    } else {
      startPlayback()
    }
  }

  const onTimeChange = async () => {
    stopPlayback()
    await fetchFrame(currentTime.value)
  }

  const stepForward = async () => {
    stopPlayback()
    currentTime.value = Math.min(currentTime.value + 1, duration.value)
    await fetchFrame(currentTime.value)
  }

  const stepBackward = async () => {
    stopPlayback()
    currentTime.value = Math.max(currentTime.value - 1, 0)
    await fetchFrame(currentTime.value)
  }

  watch(speed, () => {
    if (isPlaying.value) startPlayback()
  })

  onBeforeUnmount(() => {
    stopPlayback()
  })

  return {
    currentTime,
    speed,
    isPlaying,
    speedOptions,
    
    togglePlay,
    startPlayback,
    stopPlayback,
    onTimeChange,
    stepForward,
    stepBackward,
    fetchFrame
  }
}
