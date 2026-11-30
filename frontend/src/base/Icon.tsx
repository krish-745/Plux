/**
 * UI icons by concept name. Three sets under one API, picked by `look.icons` (A/B, see look.ts):
 *   mx: mx-icons 1.1.2 (MIT), linear unless bold. plux: our own (icons.yaml, draw-icons). kubai: Kubai Icons two-tone (MIT), with their hover motion.
 * The plux and kubai sets don't redraw the old pictures: they map each concept to what it means in the UI
 * (Today is a sunrise, Plan a route, snapping notes a scan). Asking Plux is Plux itself: the mascot from the logo.
 *
 * Our set is sized like type, not like boxes:
 *   - the stroke is set per size so the line lands near Allo's label stem (optical.ts, strokeFor);
 *   - each concept icon is scaled toward the same ink coverage, so a frame doesn't shout next to a person (OPTICAL);
 *   - one alive part per icon moves when its control is hovered (icons-motion.css), and nothing moves under reduced motion.
 */
import type { ComponentType, CSSProperties } from 'react'
import { ICONS } from './icons'
import { PLUX } from './icons/plux'
import { MASCOT } from './icons/mascot'
import { OPTICAL, strokeFor } from './icons/optical'
import { look, type IconSet } from './look'
import { useTrack } from './store'
import { KUBAI } from './icons/kubai'
import './icons-motion.css'

/** Concept → our drawn icon, where the concept got a new picture. */
const PLUX_AS: Record<string, string> = { home: 'sunrise', map: 'route', snap: 'scan' }

type Props = { name: string; size?: number; bold?: boolean; className?: string; style?: CSSProperties; set?: IconSet }

/** Plux itself, as an icon: the mascot's silhouette in the ink colour, the tassel in amber. Framed a touch large, like a face. */
export function MascotIcon({ size = 20, className, style }: Omit<Props, 'name' | 'set' | 'bold'>) {
  return (
    <svg className={className} style={style} width={size} height={size} viewBox="51 23 580 580" aria-hidden="true" data-ic="mascot">
      <g>
        {MASCOT.map((p, i) => (
          <path key={i} className={p.amber ? 'm-tassel' : undefined} d={p.d} fill={p.amber ? 'var(--brand-amber, #d8a25e)' : 'currentColor'} fillRule={p.even ? 'evenodd' : undefined} />
        ))}
      </g>
    </svg>
  )
}

export default function Icon({ name, size = 20, bold, className, style, set }: Props) {
  useTrack(look)
  const use = set ?? look.icons
  if (name === 'spark' && use !== 'mx') return <MascotIcon size={size} className={className} style={style} />
  if (use === 'kubai') {
    const K = KUBAI[name] as ComponentType<{ size?: number; className?: string; style?: CSSProperties; trigger?: 'parent' }> | undefined
    if (K) return <K size={size} className={className} style={style} trigger="parent" />
  }
  if (use === 'plux') {
    const key = PLUX_AS[name] ?? name
    const ic = (bold && PLUX[`${key}-filled`]) || PLUX[key]
    if (ic) {
      const s = OPTICAL[key]
      const body = s ? `<g transform="translate(12 12) scale(${s}) translate(-12 -12)">${ic.b}</g>` : ic.b
      return (
        <svg className={className} style={style} width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeFor(size)} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" data-ic={key} dangerouslySetInnerHTML={{ __html: body }} />
      )
    }
  }
  return <svg className={className} style={style} width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true" dangerouslySetInnerHTML={{ __html: (bold ? ICONS[name]?.b : ICONS[name]?.l) ?? '' }} />
}
