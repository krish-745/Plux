/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import { useRef, type CSSProperties } from 'react'
import Icon from './Icon'
import { useMvp } from '@/mvp/edition'
import { useTrack } from './store'
import { navPull } from './navPull'
import { versions } from '@/riffs/versions'

/* /mvp's places, each at its latest riff: the last version of a flow in versions.ts wins. A place with no riff yet
   (the Board) stays on /mvp by its hash. So the nav walks the newest design of every screen, no DialKit needed. */
const FLOW: Record<string, string> = { today: 'today', map: 'plan', arena: 'arena', notebook: 'notebook', you: 'you' }
const LATEST: Record<string, string> = {}
for (const v of versions) {
  const flow = v.url.split('/')[2]
  if (flow) LATEST[flow] = v.url
}
/** where a place lives now: its latest riff, or /mvp#<id> */
export const placeHref = (id: string) => LATEST[FLOW[id] ?? ''] ?? `/mvp#${id}`

const TABS = [
  { id: 'today', label: 'Today', icon: 'home' },
  { id: 'map', label: 'Plan', icon: 'map' },
  { id: 'board', label: 'Board', icon: 'board' },
  { id: 'you', label: 'You', icon: 'user' }
]
/* /mvp adds PRD v2's two new places, in the rail's order: Today, Plan, Board, Arena, Notebook, You (§3.14). */
export const MVP_TABS = [...TABS.slice(0, 3), { id: 'arena', label: 'Arena', icon: 'flag' }, { id: 'notebook', label: 'Notebook', icon: 'notes' }, TABS[3]!]

export default function TabBar({ screen, inert, top }: { screen: string; inert?: boolean; top?: boolean }) {
  /* On /mvp, #lessons is an old alias of the Board. */
  const mvp = useMvp()
  useTrack(navPull)
  const tabs = mvp ? MVP_TABS : TABS
  /* on /mvp and on its riffs, a place is its latest riff; the old prototype at / keeps its hashes */
  const href = (id: string) => (mvp ? placeHref(id) : `#${id}`)
  const on = (id: string) => screen === id || (mvp && id === 'board' && screen === 'lessons')
  const at = Math.max(0, tabs.findIndex((t) => on(t.id)))
  /* Which way the pill last moved: its leading edge goes first and the trailing edge catches up, so it stretches. */
  const prev = useRef(at)
  const dir = useRef<'l' | 'r'>('r')
  if (prev.current !== at) {
    dir.current = at > prev.current ? 'r' : 'l'
    prev.current = at
  }
  /* /mvp's top nav: bare icon tiles centred in the header, the page you're on on a soft square. Pointing at (or tabbing
     to) a tile widens it to show its name. The bar stays centred on its live width (mvp.css: translate -50%), so as a
     name grows the tiles on both sides move outward by the same amount; nothing here measures. The name stays in the
     DOM when folded, so it is still the link's accessible name. */
  if (top)
    return (
      <nav className="mv-topnav" aria-label="Sections">
        <ul>
          {tabs.map((t) => (
            <li key={t.id}>
              <a href={href(t.id)} className={on(t.id) ? 'on' : undefined} aria-current={on(t.id) ? 'page' : undefined} data-pull={navPull.id === t.id ? '' : undefined}>
                {navPull.id === t.id && (
                  <svg className="mv-tn-ring" viewBox="0 0 36 36" aria-hidden="true">
                    <circle cx="18" cy="18" r="16" pathLength="1" />
                    <circle cx="18" cy="18" r="16" pathLength="1" />
                  </svg>
                )}
                <Icon name={t.icon} bold size={20} />
                <span className="mv-tn-label">
                  <span>
                    <span>{t.label}</span>
                  </span>
                </span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
    )
  return (
    <nav className="tabbar" aria-label="Sections" inert={inert}>
      <ul data-dir={dir.current} style={{ '--at': at, '--n': tabs.length } as CSSProperties}>
        {tabs.map((t, i) => (
          <li key={t.id} style={{ '--d': i - (tabs.length - 1) / 2 } as CSSProperties}>
            <a href={href(t.id)} className={on(t.id) ? 'on' : undefined} aria-current={on(t.id) ? 'page' : undefined}>
              <Icon name={t.icon} bold size={26} />
              <span>{t.label}</span>
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}
