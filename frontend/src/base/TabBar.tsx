/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import type { CSSProperties } from 'react'
import Icon from './Icon'
import { useMvp } from '@/mvp/edition'

const TABS = [
  { id: 'today', label: 'Today', icon: 'home' },
  { id: 'map', label: 'Plan', icon: 'map' },
  { id: 'board', label: 'Board', icon: 'board' },
  { id: 'you', label: 'You', icon: 'user' }
]

export default function TabBar({ screen, inert }: { screen: string; inert?: boolean }) {
  /* On /mvp the Board tab opens the generated lessons; the hand-made board is still on the screen switcher. */
  const mvp = useMvp()
  const href = (id: string) => (mvp && id === 'board' ? 'lessons' : id)
  const on = (id: string) => screen === id || (mvp && id === 'board' && screen === 'lessons')
  const at = Math.max(0, TABS.findIndex((t) => on(t.id)))
  return (
    <nav className="tabbar" aria-label="Sections" inert={inert}>
      <ul style={{ '--at': at } as CSSProperties}>
        {TABS.map((t, i) => (
          <li key={t.id} style={{ '--d': i - 1.5 } as CSSProperties}>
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
