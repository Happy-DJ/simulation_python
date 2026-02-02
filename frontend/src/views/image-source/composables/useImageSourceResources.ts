import { ref, h, render } from 'vue'
import { Flag, Plane, DoorOpen } from 'lucide-vue-next'
import type { ResourceItem, KonvaTransformEvent, KonvaDragEndEvent } from '@/types'

export function useImageSourceResources() {
  const resources = ref<ResourceItem[]>([])
  const selectedRes = ref<ResourceItem | null>(null)
  const runwayBgImageCache = new Map<string, HTMLImageElement>()
  const iconUrlCache = new Map<string, HTMLImageElement>()
  const DROPLET_PATH = 'M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z'

  const selectRes = (res: ResourceItem, clearPathSelection?: () => void) => {
    selectedRes.value = res
    clearPathSelection?.()
  }

  const deleteRes = () => {
    if (!selectedRes.value) return
    resources.value = resources.value.filter((r) => r.id !== selectedRes.value?.id)
    selectedRes.value = null
  }

  const onDragEnd = (evt: KonvaDragEndEvent, res: ResourceItem) => {
    const { x, y } = evt.target.position()
    res.position.x = x
    res.position.y = y
  }

  const onTransformEnd = (e: KonvaTransformEvent, res: ResourceItem) => {
    const node = e.target
    const scaleX = node.scaleX()
    const scaleY = node.scaleY()

    node.scaleX(1)
    node.scaleY(1)

    res.properties.width = Math.round(node.width() * scaleX)
    res.properties.height = Math.round(node.height() * scaleY)
    res.position.x = node.x()
    res.position.y = node.y()
  }

  const loadRunwayBgImage = (url: string): HTMLImageElement | null => {
    if (!url) return null
    if (runwayBgImageCache.has(url)) {
      return runwayBgImageCache.get(url) || null
    }
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      runwayBgImageCache.set(url, img)
      resources.value = [...resources.value]
    }
    img.src = url
    return null
  }

  const getRunwayBgImage = (url: string): HTMLImageElement | undefined => {
    if (!url) return undefined
    if (runwayBgImageCache.has(url)) {
      return runwayBgImageCache.get(url)
    }
    loadRunwayBgImage(url)
    return undefined
  }

  const getIconImage = (type: string, color: string = '#ffffff'): HTMLImageElement | undefined => {
    const key = `${type}_${color}`
    if (iconUrlCache.has(key)) return iconUrlCache.get(key)

    let iconComp = null
    if (type === 'runway_head') iconComp = Flag
    else if (type === 'stand') iconComp = Plane
    else if (type === 'gate') iconComp = DoorOpen

    if (!iconComp) return undefined

    try {
      const div = document.createElement('div')
      const vnode = h(iconComp, { size: 24, color: color, strokeWidth: 2 })
      render(vnode, div)
      const svgHtml = div.innerHTML
      // Use encodeURIComponent for proper Unicode handling
      const url = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgHtml)

      const img = new Image()
      img.onerror = () => {
        // Silently handle image load errors - icon will just not display
        iconUrlCache.delete(key)
      }
      img.src = url
      iconUrlCache.set(key, img)
      return img
    } catch {
      // SVG generation failed - return undefined
      return undefined
    }
  }

  const rectCfg = (r: ResourceItem): Record<string, unknown> => {
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'
    const borderColor = rootStyles.getPropertyValue('--border-color').trim() || '#475569'
    const cardBg = rootStyles.getPropertyValue('--card-bg').trim() || '#1E293B'
    
    const bgColor = (r.properties?.backgroundColor as string) || cardBg
    const bgImageUrl = r.properties?.backgroundImage as string | undefined
    const bgImg = bgImageUrl ? getRunwayBgImage(bgImageUrl) : undefined
    const fillMode = (r.properties?.fillMode as string) || 'stretch'

    const config: Record<string, unknown> = {
      x: r.position.x,
      y: r.position.y,
      width: (r.properties.width as number) || 200,
      height: (r.properties.height as number) || 30,
      fill: bgImg ? undefined : bgColor,
      stroke: selectedRes.value?.id === r.id ? primaryColor : borderColor,
      strokeWidth: selectedRes.value?.id === r.id ? 2 : 1,
      shadowEnabled: selectedRes.value?.id === r.id,
      shadowColor: primaryColor,
      shadowBlur: 10,
      draggable: true,
      perfectDrawEnabled: false,
      opacity: r.id === 'preview' ? 0.6 : 1
    }

    if (bgImg) {
      config.fillPatternImage = bgImg
      if (fillMode === 'tile') {
        config.fillPatternRepeat = 'repeat'
        config.fillPatternScale = { x: 1, y: 1 }
      } else {
        config.fillPatternRepeat = 'no-repeat'
        const scaleX = ((r.properties.width as number) || 200) / bgImg.width
        const scaleY = ((r.properties.height as number) || 30) / bgImg.height
        config.fillPatternScale = { x: scaleX, y: scaleY }
      }
    }

    return config
  }

  const textCfg = (r: ResourceItem): Record<string, unknown> => {
    const rootStyles = getComputedStyle(document.documentElement)
    const textColorSecondary = rootStyles.getPropertyValue('--text-color-secondary').trim() || '#ccc'
    const titleColor = (r.properties?.titleColor as string) || textColorSecondary
    const titlePosition = (r.properties?.titlePosition as string) || 'bottom'
    const width = (r.properties?.width as number) || 200
    const height = (r.properties?.height as number) || 30

    const x = r.position.x
    let y = r.position.y

    if (titlePosition === 'top') {
      y = r.position.y - 18
    } else if (titlePosition === 'center') {
      y = r.position.y + height / 2 - 6
    } else {
      y = r.position.y + height + 4
    }

    return {
      x: x,
      y: y,
      text: r.name || r.id,
      fontSize: 12,
      fill: titleColor,
      opacity: r.id === 'preview' ? 0.6 : 1,
      width: width,
      align: 'center',
      listening: false
    }
  }

  const dropletCfg = (res: ResourceItem): Record<string, unknown> => {
    const rootStyles = getComputedStyle(document.documentElement)
    const primaryColor = rootStyles.getPropertyValue('--primary-color').trim() || '#1770E5'
    const borderColor = rootStyles.getPropertyValue('--border-color').trim() || '#475569'
    
    const isSelected = selectedRes.value?.id === res.id
    const scaleVal = ((res.properties?.iconScale as number) ?? 1) * 2
    const fillColor = '#FFFFFF'
    return {
      data: DROPLET_PATH,
      scale: { x: scaleVal, y: scaleVal },
      fill: fillColor,
      stroke: isSelected ? primaryColor : borderColor,
      strokeWidth: isSelected ? 1 : 0.5,
      offsetX: 12,
      offsetY: 22,
      shadowEnabled: isSelected,
      shadowColor: primaryColor,
      shadowBlur: 10,
      opacity: res.id === 'preview' ? 0.6 : 1
    }
  }

  const iconCfg = (res: ResourceItem): Record<string, unknown> => {
    const rootStyles = getComputedStyle(document.documentElement)
    const successColor = rootStyles.getPropertyValue('--success-color').trim() || '#36B35E'
    const color = (res.properties?.iconColor as string) ?? successColor
    const img = getIconImage(res.type, color)
    const scaleVal = (res.properties?.iconScale as number) ?? 1
    return {
      image: img,
      width: 20 * scaleVal,
      height: 20 * scaleVal,
      offsetX: 10 * scaleVal,
      offsetY: 10 * scaleVal,
      x: 0,
      y: -26 * scaleVal,
      opacity: res.id === 'preview' ? 0.6 : 1
    }
  }

  const iconTextCfg = (res: ResourceItem): Record<string, unknown> => {
    const rootStyles = getComputedStyle(document.documentElement)
    const textColorSecondary = rootStyles.getPropertyValue('--text-color-secondary').trim() || '#ccc'
    const titleColor = (res.properties?.titleColor as string) || textColorSecondary
    const titlePosition = (res.properties?.titlePosition as string) || 'bottom'
    const scaleVal = (res.properties?.iconScale as number) ?? 1

    let y = 10

    if (titlePosition === 'top') {
      y = -50 * scaleVal
    } else if (titlePosition === 'center') {
      y = -22 * scaleVal
    } else {
      y = 10
    }

    return {
      x: -30,
      y: y,
      text: res.name || res.id,
      fontSize: 12,
      fill: titleColor,
      align: 'center',
      width: 60,
      opacity: res.id === 'preview' ? 0.6 : 1,
      listening: false
    }
  }

  return {
    resources,
    selectedRes,
    runwayBgImageCache,
    selectRes,
    deleteRes,
    onDragEnd,
    onTransformEnd,
    rectCfg,
    textCfg,
    dropletCfg,
    iconCfg,
    iconTextCfg,
    getIconImage,
    getRunwayBgImage
  }
}
