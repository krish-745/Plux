// From Liquid Glass UI (MIT, © 2026 Bilal Abdullah Gürşen, github.com/bilalgursen/liquid-glass; see frontend/LICENSE). Adapted for Funda.
// Theme colors shared by every canvas glass control; light/dark match the hero slider.
export type GlassThemeName = 'light' | 'dark'

export type GlassTokens = {
  /** Page color the glass refracts where nothing is drawn beneath it. */
  surface: string
  track: string
  accent: string
  accentDeep: string
  frostCenter: string
  frostEdge: string
  text: string
  textMuted: string
  well: string
}

export const glassTokens: Record<GlassThemeName, GlassTokens> = {
  light: {
    surface: '#dedfe2',
    track: '#c6c5c9',
    accent: '#3291FF',
    accentDeep: '#02458f',
    frostCenter: '#f9fafc',
    frostEdge: '#e2e4e9',
    text: '#1d1d1f',
    textMuted: '#6e6e75',
    well: 'rgba(0, 0, 0, 0.055)',
  },
  // Funda: our ground, and a track a step up from it. The accent is read from the page (onPage).
  dark: {
    surface: '#1e1e1e',
    track: '#3a3936',
    accent: '#3291FF',
    accentDeep: '#02458f',
    frostCenter: '#2a2c31',
    frostEdge: '#1c1d21',
    text: '#f5f5f7',
    textMuted: '#8d8d95',
    well: 'rgba(255, 255, 255, 0.06)',
  },
}

export function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace('#', '')
  const n = parseInt(h.length === 3 ? h.replace(/./g, '$&$&') : h.slice(0, 6), 16)
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]
}

/** Funda: the accent and ground come from the page's own tokens (--accent, --ground), so a look or a theme carries over. */
const hexOf = new Map<string, string>()
function toHex(css: string) {
  if (!css) return ''
  let hex = hexOf.get(css)
  if (hex === undefined) {
    const ctx = document.createElement('canvas').getContext('2d')
    if (ctx) {
      ctx.fillStyle = '#000000'
      ctx.fillStyle = css
      hex = ctx.fillStyle.startsWith('#') ? ctx.fillStyle : ''
    }
    hexOf.set(css, (hex ??= ''))
  }
  return hex
}

export function onPage(base: GlassTokens, el: Element): GlassTokens {
  const st = getComputedStyle(el)
  const accent = toHex(st.getPropertyValue('--accent').trim())
  const surface = toHex(st.getPropertyValue('--ground').trim())
  return { ...base, accent: accent || base.accent, accentDeep: accent || base.accentDeep, surface: surface || base.surface }
}
