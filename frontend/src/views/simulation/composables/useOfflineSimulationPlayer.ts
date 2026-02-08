import { ref, computed, onBeforeUnmount } from 'vue'
import type { TrajectoryFrame, TrajectoryEntity } from '@/types'

// Simulation frame format for canvas rendering
export interface SimulationEntity {
  id: string
  type: string
  position: { x: number; y: number }
  rotation: number
  state: string
  properties: Record<string, unknown>
}

export interface SimulationFrame {
  time: number
  simTime: string
  entities: SimulationEntity[]
  events: unknown[]
}

/**
 * Composable for offline simulation playback
 * Converts TrajectoryFrame[] to SimulationFrame[] format for canvas rendering
 */
export function useOfflineSimulationPlayer() {
  const frames = ref<SimulationFrame[]>([])
  const currentFrameIndex = ref(0)
  const isPlaying = ref(false)
  const playbackSpeed = ref(1)
  const timer = ref<number | null>(null)

  const speedOptions = [1, 2, 5, 10, 20]

  /**
   * Convert trajectory data to simulation frames
   * Maps TrajectoryEntity fields to standard entity format
   */
  function loadTrajectory(data: TrajectoryFrame[]) {
    // Filter out invalid frames (missing syst or actr)
    const validFrames = data.filter(frame => frame && frame.syst && Array.isArray(frame.actr))
    
    frames.value = validFrames.map((frame, index) => ({
      time: index,
      simTime: frame.syst,
      entities: frame.actr.map((entity: TrajectoryEntity, entityIndex: number) => {
        const flno = entity.flno || ''
        const cfno = entity.cfno || ''
        const cftp = entity.cftp || ''
        const trcd = entity.trcd || ''
        const alcp = entity.alcp || ''
        const afn = entity.afn || ''
        const flio = entity.flio || ''
        const ftrt = entity.ftrt ?? 0
        const ftsp = entity.ftsp ?? '0'
        const vip = entity.vip ?? 0
        const ftty = entity.ftty ?? 0

        return {
          id: flno || cfno || `offline_${index}_${entityIndex}`,
          type: 'aircraft',
          position: { x: entity.fttx, y: entity.fttz },
          rotation: ftrt,
          state: 'flying',
          properties: {
            flightNo: flno,
            flno,
            cfno,
            cftp,
            ftrt,
            ftsp,
            trcd,
            alcp,
            afn,
            flio,
            vip,
            fttx: entity.fttx,
            fttz: entity.fttz,
            ftty,
            callsign: cfno,
            speed: String(ftsp),
            height: ftty
          }
        }
      }),
      events: []
    }))
    // Reset to first frame
    currentFrameIndex.value = 0
  }

  // Current frame for rendering
  const currentFrame = computed(() => frames.value[currentFrameIndex.value] || null)
  
  // Total frame count
  const totalFrames = computed(() => frames.value.length)

  // Current entities for canvas
  const currentEntities = computed(() => currentFrame.value?.entities || [])

  // Current simulation time string
  const currentSimTime = computed(() => currentFrame.value?.simTime || '')

  // Last frame simulation time (for duration display)
  const lastSimTime = computed(() => {
    const len = frames.value.length
    return len > 0 ? frames.value[len - 1].simTime : ''
  })

  function stopPlayback() {
    isPlaying.value = false
    if (timer.value) {
      clearInterval(timer.value)
      timer.value = null
    }
  }

  function startPlayback() {
    if (frames.value.length === 0) return
    
    stopPlayback()
    isPlaying.value = true
    
    timer.value = window.setInterval(() => {
      if (currentFrameIndex.value >= totalFrames.value - 1) {
        stopPlayback()
        return
      }
      currentFrameIndex.value = Math.min(
        currentFrameIndex.value + 1,
        totalFrames.value - 1
      )
    }, 1000 / playbackSpeed.value)
  }

  function play() {
    if (!isPlaying.value) {
      startPlayback()
    }
  }

  function pause() {
    stopPlayback()
  }

  function togglePlay() {
    if (isPlaying.value) {
      pause()
    } else {
      play()
    }
  }

  function reset() {
    stopPlayback()
    currentFrameIndex.value = 0
  }

  function seekTo(frameIndex: number) {
    stopPlayback()
    currentFrameIndex.value = Math.max(0, Math.min(frameIndex, totalFrames.value - 1))
  }

  function setSpeed(speed: number) {
    playbackSpeed.value = speed
    // Restart playback with new speed if playing
    if (isPlaying.value) {
      startPlayback()
    }
  }

  function stepForward() {
    stopPlayback()
    currentFrameIndex.value = Math.min(currentFrameIndex.value + 1, totalFrames.value - 1)
  }

  function stepBackward() {
    stopPlayback()
    currentFrameIndex.value = Math.max(currentFrameIndex.value - 1, 0)
  }

  // Cleanup on unmount
  onBeforeUnmount(() => {
    stopPlayback()
  })

  return {
    // State
    frames,
    currentFrame,
    currentFrameIndex,
    totalFrames,
    currentEntities,
    currentSimTime,
    lastSimTime,
    isPlaying,
    playbackSpeed,
    speedOptions,

    // Actions
    loadTrajectory,
    play,
    pause,
    togglePlay,
    reset,
    seekTo,
    setSpeed,
    stepForward,
    stepBackward
  }
}
