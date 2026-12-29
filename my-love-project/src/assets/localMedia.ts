import fallback from '../../public/style/img/like.svg'

// 未启用本机素材或换机后没有对应图片时，避免破图。
export function fallbackImage(event: Event) {
  const image = event.target as HTMLImageElement
  if (image.getAttribute('src') !== fallback) image.src = fallback
}
