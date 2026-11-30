/** DialKit: one panel tunes every screen, because everything reads these CSS variables. Dev tool only. */
import { useDialKit } from 'dialkit'
import { useEffect } from 'react'
import { lesson } from './lesson'
import { LOGO_VARIANTS, logo, type LogoVariant } from './logoStore'
import { BUTTON_STYLES, PALETTES } from './palettes'
import { skyDials } from './skyDials'
import { theme } from './theme'

export const BOARD_FONTS: Record<string, string> = {
  /* The look of a Manim scene: TeX-like serif on clean strokes. System faces only, nothing fetched. */
  Manim: "'Latin Modern Roman', 'CMU Serif', 'STIX Two Text', 'Cambria Math', Georgia, serif",
  Virgil: "'Virgil', 'Allo', system-ui, sans-serif",
  'Architects Daughter': "'Architects Daughter', 'Virgil', cursive",
  Gaegu: "'Gaegu', cursive",
  'Instrument Serif': "'Instrument Serif', Georgia, serif",
  Geist: "'Geist Variable', system-ui, sans-serif",
  'Patrick Hand': "'Patrick Hand', cursive",
  'Shantell Sans': "'Shantell Sans Variable', cursive"
}

const UI_FONTS: Record<string, string> = {
  Allo: "'Allo', system-ui, sans-serif",
  Onest: "'Onest Variable', system-ui, sans-serif",
  Gabarito: "'Gabarito Variable', system-ui, sans-serif",
  Geist: "'Geist Variable', system-ui, sans-serif"
}

/** `?palette=Dusk` opens on a scheme (for screenshots and links); otherwise the saved pick, else Slate and sky. */
const urlPalette = () => {
  if (typeof location === 'undefined') return null
  const q = new URLSearchParams(location.search).get('palette')
  return PALETTES.find((p) => p.id.toLowerCase() === q?.toLowerCase())?.id ?? null
}
const urlFlag = (k: string) => typeof location !== 'undefined' && new URLSearchParams(location.search).has(k)

interface Curve {
  type: string
  duration?: number
  ease?: number[]
}

export function useDials(defaultCollapsed = false) {
  const v = useDialKit(
    'Funda',
    {
    Theme: {
      Palette: { type: 'select', options: PALETTES.map((p) => p.id), default: urlPalette() ?? 'Slate and sky' },
      'Button style': { type: 'select', options: BUTTON_STYLES, default: 'Top light' },
      'Calm Today': false
    },
    /* Lo-fi wireframe of any page: grey blocks on a dark ground, real text and real motion kept (wire.css). `?wire` turns it on. */
    Wireframe: {
      On: urlFlag('wire'),
      'Show boxes': true,
      '8px grid': false
    },
    Sky: {
      Scale: [0.67, 0, 1, 0.01],
      Warp: [0.55, 0, 1.4, 0.01],
      Wind: [0.48, 0, 1, 0.01],
      Speed: [0.36, 0, 1, 0.01],
      Direction: { type: 'select', options: ['Left', 'Right', 'Up', 'Down'], default: 'Up' },
      Noise: [0.022, 0, 0.14, 0.002],
      Soften: [0, 0, 40, 1],
      Crest: [0.72, 0, 1, 0.01],
      Strength: [0.7, 0, 1, 0.01],
      'Onboarding hint': [0.9, 0, 1, 0.01],
      'Use my colours': false,
      Deep: { type: 'color', default: '#0a1020' },
      Mid: { type: 'color', default: '#14305f' },
      Bright: { type: 'color', default: '#2f66b8' },
      Cloud: { type: 'color', default: '#a9cdf7' }
    },
    Motion: {
      'Fade up': { type: 'easing', duration: 0.5, ease: [0.12, 0.23, 0.5, 1] },
      Pop: { type: 'easing', duration: 0.4, ease: [0.12, 0.8, 0.35, 1.2] },
      Settle: { type: 'easing', duration: 0.38, ease: [0.22, 1, 0.36, 1] },
      Stagger: [100, 0, 240, 5],
      Press: [150, 60, 320, 10]
    },
    Avatar: {
      'Reaction size': [1, 0, 2.4, 0.05],
      'Talk bob': [1, 0, 3, 0.1],
      'Idle beats': true,
      'Wake follow': [0.8, 0.1, 1, 0.05],
      'Wake delay (ms)': [50, 0, 600, 10],
      'Wake fade in (ms)': [100, 0, 600, 10],
      'Wake fade out (ms)': [100, 0, 600, 10],
      'Wake width': [92, 0, 100, 1],
      'Wake trail (s)': [1.4, 0.2, 4, 0.1]
    },
    'Prompt bar': {
      'Morph (ms)': [460, 160, 900, 10],
      'Inner glow': [0.2, 0, 0.6, 0.01],
      'Bloom (ms)': [1000, 300, 2000, 20],
      'Bloom strength': [0.5, 0, 1, 0.01],
      'Bloom blur': [6, 0, 28, 1]
    },
    Type: {
      'UI font': { type: 'select', options: Object.keys(UI_FONTS), default: 'Allo' }
    },
    Surfaces: {
      Radius: [24, 8, 44, 1],
      'Logo height': [26, 16, 44, 1],
      Logo: { type: 'select', options: LOGO_VARIANTS, default: 'auto' },
      'Button top light': [0.25, 0, 0.5, 0.01]
    },
    Board: {
      Font: { type: 'select', options: Object.keys(BOARD_FONTS), default: 'Virgil' },
      'Text size': [0.86, 0.8, 1.6, 0.02],
      'Word gap': [0, -0.4, 0.2, 0.01],
      'Letter gap': [0, -0.06, 0.06, 0.002],
      'Line wobble': [1, 0, 2.4, 0.1]
    }
  }, { defaultCollapsed, persist: true })

  useEffect(() => {
    const s = document.documentElement.style
    const d = v
    theme.paletteId = d.Theme.Palette as string
    theme.buttonStyle = d.Theme['Button style'] as string
    const k = d.Sky
    Object.assign(skyDials, { scale: k.Scale, warp: k.Warp, wind: k.Wind, speed: k.Speed, direction: k.Direction, noise: k.Noise, crest: k.Crest, custom: k['Use my colours'], colors: [k.Deep, k.Mid, k.Bright, k.Cloud] })
    s.setProperty('--sky-soften', `${k.Soften}px`)
    s.setProperty('--sky-home', String(k.Strength))
    const root = document.documentElement
    const flag = (name: string, on: boolean) => (on ? root.setAttribute(name, '') : root.removeAttribute(name))
    flag('data-calm-today', d.Theme['Calm Today'] as boolean)
    flag('data-wire', d.Wireframe.On as boolean)
    flag('data-wire-boxes', d.Wireframe['Show boxes'] as boolean)
    flag('data-wire-space', d.Wireframe['8px grid'] as boolean)
    s.setProperty('--sky-hint', String(k['Onboarding hint']))
    const curve = (name: string, c: Curve) => {
      if (c.type !== 'easing' || !c.ease) return
      s.setProperty(`--dur-${name}`, `${Math.round((c.duration ?? 0.4) * 1000)}ms`)
      s.setProperty(`--ease-${name}`, `cubic-bezier(${c.ease.join(',')})`)
    }
    curve('up', d.Motion['Fade up'] as Curve)
    curve('pop', d.Motion.Pop as Curve)
    curve('settle', d.Motion.Settle as Curve)
    s.setProperty('--stagger', `${d.Motion.Stagger}ms`)
    s.setProperty('--press', `${d.Motion.Press}ms`)
    s.setProperty('--amp', String(d.Avatar['Reaction size']))
    s.setProperty('--bob', String(d.Avatar['Talk bob']))
    s.setProperty('--idle-beats', d.Avatar['Idle beats'] ? '1' : '0')
    s.setProperty('--wake-follow', String(d.Avatar['Wake follow']))
    s.setProperty('--wake-lag', String(d.Avatar['Wake delay (ms)']))
    s.setProperty('--wake-in', `${d.Avatar['Wake fade in (ms)']}ms`)
    s.setProperty('--wake-out', `${d.Avatar['Wake fade out (ms)']}ms`)
    s.setProperty('--wake-reach', String(d.Avatar['Wake width']))
    s.setProperty('--wake-trail', String(d.Avatar['Wake trail (s)']))
    s.setProperty('--morph', `${d['Prompt bar']['Morph (ms)']}ms`)
    s.setProperty('--prompt-glow', String(d['Prompt bar']['Inner glow']))
    s.setProperty('--bloom', `${d['Prompt bar']['Bloom (ms)']}ms`)
    s.setProperty('--bloom-amt', String(d['Prompt bar']['Bloom strength']))
    s.setProperty('--bloom-blur', `${d['Prompt bar']['Bloom blur']}px`)
    s.setProperty('--logo-h', `${d.Surfaces['Logo height']}px`)
    logo.override = d.Surfaces.Logo as LogoVariant
    s.setProperty('--ui', UI_FONTS[d.Type['UI font'] as string] ?? UI_FONTS.Allo!)
    s.setProperty('--r-card', `${d.Surfaces.Radius}px`)
    s.setProperty('--hi', String(d.Surfaces['Button top light']))
    s.setProperty('--board', BOARD_FONTS[d.Board.Font as string] ?? BOARD_FONTS.Virgil!)
    s.setProperty('--board-scale', String(d.Board['Text size']))
    s.setProperty('--board-word', `${d.Board['Word gap']}em`)
    s.setProperty('--board-letter', `${d.Board['Letter gap']}em`)
    lesson.lineWobble = d.Board['Line wobble'] as number
  }, [v])
}
