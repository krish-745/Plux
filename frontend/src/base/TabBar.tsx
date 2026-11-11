/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import type { CSSProperties } from 'react'
import Icon from './Icon'

const TABS = [
  { id: 'today', label: 'Today', icon: 'home' },
  { id: 'map', label: 'Plan', icon: 'map' },
  { id: 'board', label: 'Board', icon: 'board' },
  { id: 'you', label: 'You', icon: 'user' }
]

export default function TabBar({ screen, inert }: { screen: string; inert?: boolean }) {
  const at = Math.max(0, TABS.findIndex((t) => t.id === screen))
  return (
    <nav className="tabbar" aria-label="Sections" inert={inert}>
      <ul style={{ '--at': at } as CSSProperties}>
        {TABS.map((t, i) => (
          <li key={t.id} style={{ '--d': i - 1.5 } as CSSProperties}>
            <a href={`#${t.id}`} className={screen === t.id ? 'on' : undefined} aria-current={screen === t.id ? 'page' : undefined}>
              <Icon name={t.icon} bold size={26} />
              <span>{t.label}</span>
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}
