/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import { useRef, type CSSProperties } from 'react'
import Icon from './Icon'
import { useMvp } from '@/mvp/edition'

const TABS = [
  { id: 'today', label: 'Today', icon: 'home' },
  { id: 'map', label: 'Plan', icon: 'map' },
  { id: 'board', label: 'Board', icon: 'board' },
  { id: 'you', label: 'You', icon: 'user' }
]
/* /mvp adds PRD v2's two new places, in the rail's order: Today, Plan, Board, Arena, Notebook, You (§3.14). */
const MVP_TABS = [...TABS.slice(0, 3), { id: 'arena', label: 'Arena', icon: 'flag' }, { id: 'notebook', label: 'Notebook', icon: 'notes' }, TABS[3]!]

export default function TabBar({ screen, inert }: { screen: string; inert?: boolean }) {
  /* On /mvp, #lessons is an old alias of the Board. */
  const mvp = useMvp()
  const tabs = mvp ? MVP_TABS : TABS
  const href = (id: string) => id
  const on = (id: string) => screen === id || (mvp && id === 'board' && screen === 'lessons')
  const at = Math.max(0, tabs.findIndex((t) => on(t.id)))
  /* Which way the pill last moved: its leading edge goes first and the trailing edge catches up, so it stretches. */
  const prev = useRef(at)
  const dir = useRef<'l' | 'r'>('r')
  if (prev.current !== at) {
    dir.current = at > prev.current ? 'r' : 'l'
    prev.current = at
  }
  return (
    <nav className="tabbar" aria-label="Sections" inert={inert}>
      <ul data-dir={dir.current} style={{ '--at': at, '--n': tabs.length } as CSSProperties}>
        {tabs.map((t, i) => (
          <li key={t.id} style={{ '--d': i - (tabs.length - 1) / 2 } as CSSProperties}>
            <a href={`#${href(t.id)}`} className={on(t.id) ? 'on' : undefined} aria-current={on(t.id) ? 'page' : undefined}>
              <Icon name={t.icon} bold size={26} />
              <span>{t.label}</span>
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}
