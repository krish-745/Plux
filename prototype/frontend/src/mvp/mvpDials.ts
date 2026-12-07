/**
 * Live DialKit controls for the /mvp product (Agent sidebar & surface, Voice orb, Sidebars, Lustre motion, and
 * dev states). Mounted only on `/mvp?dev`, keeping `/` and production `/mvp` untouched (G1).
 */
import { sweepInto } from '@/base/glass/sweep'
import { useDialKit } from 'dialkit'
import { useEffect, useRef } from 'react'
import { agent, closeAgent, openAgent } from '@/agent/agent'
import type { SurfaceLook } from '@/agent/Surface'
import type { OrbLook } from '@/agent/VoiceRoom'
import { look, type IconSet } from '@/base/look'
import { comeback } from './deck'
import { dock, type ModelState } from './dock'
import { mvpDials } from './mvpDialState'
import { devData, setDevData, type DevData } from './worst'
import { PLACES } from '@/studio/plan'
import { CHECKPOINTS, OVERALL, checkpoint, drawn } from './checkpoints'

/* The frontend checklist in DialKit: pick a page (with how much of it is drawn), open it or its checklist. */
const PAGES = PLACES.map((p) => `${p.label} · ${drawn(p.views)}%`)
const pageOf = (label: string) => PLACES[PAGES.indexOf(label)]
const JUMPS = CHECKPOINTS.map((c) => c.label)

export { mvpDials } from './mvpDialState'

export function MvpDials() {
  const page = useRef(PAGES[0]!)
  const jump = useRef(JUMPS[0]!)
  const v = useDialKit(
    'Product',
    {
      Jump: {
        To: { type: 'select', options: JUMPS, default: JUMPS[0]! },
        Go: { type: 'action', label: 'Go' }
      },
      Pages: {
        Drawn: { type: 'action', label: `${OVERALL}% drawn · checklist` },
        Page: { type: 'select', options: PAGES, default: PAGES[0]! },
        'Open page': { type: 'action', label: 'Open page' },
        'Open checklist': { type: 'action', label: 'Open checklist' },
        'Next to draw': { type: 'action', label: 'Next to draw' }
      },
      Agent: {
        'Toggle sidebar': { type: 'action', label: 'Toggle sidebar' },
        'Toggle Just talk': { type: 'action', label: 'Toggle Just talk' },
        'Replay wave': { type: 'action', label: 'Replay wave' },
        Surface: { type: 'select', options: ['frame', 'card', 'push'], default: mvpDials.surfaceLook },
        'Sidebar (px)': [276, 220, 380, 4],
        'Gap (px)': [16, 8, 28, 2],
        'Radius (px)': [28, 12, 40, 2],
        'Slide (ms)': [460, 160, 800, 10],
        'Beam strength': [1, 0, 2, 0.05]
      },
      'Voice orb': {
        Style: { type: 'select', options: ['face', 'glow', 'ring'], default: mvpDials.orbLook },
        'Talk orb (px)': [176, 112, 240, 4],
        'Arena orb (px)': [96, 64, 140, 4]
      },
      Sidebars: {
        'Plan rail (px)': [276, 220, 340, 4],
        'Plan gap (px)': [34, 16, 60, 2],
        'Notebook shelf (px)': [200, 150, 260, 4],
        'Board drawer (px)': [252, 180, 300, 4]
      },
      Lustre: {
        Icons: { type: 'select', options: ['plux', 'kubai', 'mx'], default: look.icons },
        'Press button': [0.97, 0.9, 1, 0.005],
        'Press card': [0.99, 0.95, 1, 0.005],
        'Press icon': [0.94, 0.85, 1, 0.01],
        'Hover (ms)': [150, 60, 350, 10],
        'Enter (ms)': [300, 120, 600, 10],
        'Exit (ms)': [150, 60, 350, 10],
        'Stagger (ms)': [40, 0, 100, 5],
        'Focus ring (px)': [2, 1, 4, 0.5],
        'Header tile (px)': [44, 36, 56, 2],
        'Header radius (px)': [12, 6, 24, 1]
      },
      States: {
        Model: { type: 'select', options: ['live', 'slow', 'down'], default: dock.model },
        Data: { type: 'select', options: ['demo', 'worst', 'empty', 'one'], default: devData() },
        'Cap reached': dock.asked >= dock.cap,
        Comeback: comeback.on
      }
    },
    {
      defaultCollapsed: false,
      onAction: (action) => {
        if (action.endsWith('Drawn')) location.hash = 'studio/plan'
        else if (action.endsWith('Go')) checkpoint(jump.current)?.go()
        else if (action.endsWith('Toggle sidebar')) agent.open ? closeAgent() : openAgent()
        else if (action.endsWith('Toggle Just talk')) agent.talk = !agent.talk
        else if (action.endsWith('Replay wave')) sweepInto(() => {})
        else if (action.endsWith('Open page') || action.endsWith('Open checklist') || action.endsWith('Next to draw')) {
          const p = pageOf(page.current)
          if (!p) return
          const todo = p.views.find((x) => x.design !== 'done')
          const open = p.views.find((x) => x.open)?.open ?? (p.screen ? `#${p.screen}` : null)
          const to = action.endsWith('Open page') ? open : action.endsWith('Next to draw') ? (todo ? `#todo/${todo.id}` : null) : `#studio/plan`
          if (!to) return
          if (to.startsWith('/')) location.href = to
          else location.hash = to
        }
      }
    }
  )

  const prev = useRef({
    surface: v.Agent.Surface,
    orb: v['Voice orb'].Style,
    icons: v.Lustre.Icons,
    model: v.States.Model,
    data: v.States.Data,
    cap: v.States['Cap reached'],
    comeback: v.States.Comeback
  })

  page.current = v.Pages.Page as string
  jump.current = v.Jump.To as string

  useEffect(() => {
    const s = document.documentElement.style
    const a = v.Agent
    s.setProperty('--ag-side', `${a['Sidebar (px)']}px`)
    s.setProperty('--ag-gap', `${a['Gap (px)']}px`)
    s.setProperty('--ag-r', `${a['Radius (px)']}px`)
    s.setProperty('--ag-t', `${a['Slide (ms)']}ms`)
    mvpDials.beamStrength = a['Beam strength']

    const sb = v.Sidebars
    s.setProperty('--mv-rail-w', `${sb['Plan rail (px)']}px`)
    s.setProperty('--mv-rail-gap', `${sb['Plan gap (px)']}px`)
    s.setProperty('--mv-nb-w', `${sb['Notebook shelf (px)']}px`)
    s.setProperty('--boards-w', `${sb['Board drawer (px)']}px`)

    const l = v.Lustre
    s.setProperty('--press-btn', String(l['Press button']))
    s.setProperty('--press-card', String(l['Press card']))
    s.setProperty('--press-icon', String(l['Press icon']))
    s.setProperty('--m-hover', `${l['Hover (ms)']}ms`)
    s.setProperty('--m-enter', `${l['Enter (ms)']}ms`)
    s.setProperty('--m-exit', `${l['Exit (ms)']}ms`)
    s.setProperty('--m-step', `${l['Stagger (ms)']}ms`)
    s.setProperty('--ring-w', `${l['Focus ring (px)']}px`)
    s.setProperty('--tile', `${l['Header tile (px)']}px`)
    s.setProperty('--tile-r', `${l['Header radius (px)']}px`)

    mvpDials.talkOrbSize = v['Voice orb']['Talk orb (px)']
    mvpDials.arenaOrbSize = v['Voice orb']['Arena orb (px)']

    /* Only propagate discrete toggles/selects when edited in DialKit so URL flags aren't clobbered on mount. */
    if (prev.current.surface !== a.Surface) {
      prev.current.surface = a.Surface
      mvpDials.surfaceLook = a.Surface as SurfaceLook
    }
    if (prev.current.orb !== v['Voice orb'].Style) {
      prev.current.orb = v['Voice orb'].Style
      mvpDials.orbLook = v['Voice orb'].Style as OrbLook
    }
    if (prev.current.icons !== l.Icons) {
      prev.current.icons = l.Icons
      look.icons = l.Icons as IconSet
    }
    if (prev.current.model !== v.States.Model) {
      prev.current.model = v.States.Model
      dock.model = v.States.Model as ModelState
    }
    if (prev.current.data !== v.States.Data) {
      prev.current.data = v.States.Data
      setDevData(v.States.Data as DevData)
    }
    if (prev.current.cap !== v.States['Cap reached']) {
      prev.current.cap = v.States['Cap reached']
      dock.asked = v.States['Cap reached'] ? dock.cap : 0
    }
    if (prev.current.comeback !== v.States.Comeback) {
      prev.current.comeback = v.States.Comeback
      comeback.on = v.States.Comeback
    }

    if (typeof window !== 'undefined') window.dispatchEvent(new Event('resize'))
  }, [v])

  return null
}
