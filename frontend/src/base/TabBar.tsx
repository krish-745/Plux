/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import { useLayoutEffect, useRef, type CSSProperties } from 'react'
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

export default function TabBar({ screen, inert, top }: { screen: string; inert?: boolean; top?: boolean }) {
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
  /* /mvp's top nav: icons only, centred in the header. The page you're on shows its name; any other grows its name while
     you point at it or tab to it. The bar centres on its resting width (`--rest`, measured here), so a name growing on
     hover only pushes to the right and the icon under the cursor never moves. The name stays in the DOM when folded, so
     it is still the link's accessible name. */
  const bar = useRef<HTMLUListElement>(null)
  useLayoutEffect(() => {
    if (!top) return
    const ul = bar.current
    if (!ul) return
    const measure = () => {
      const clips = [...ul.querySelectorAll<HTMLElement>('.mv-tn-label > span')]
      const folded = ul.offsetWidth - clips.reduce((w, c) => w + c.offsetWidth, 0)
      const name = ul.querySelector<HTMLElement>('a.on .mv-tn-label > span > span')
      ul.parentElement!.style.setProperty('--rest', `${folded + (name?.offsetWidth ?? 0)}px`)
      ul.parentElement!.dataset.ready = ''
    }
    measure()
    document.fonts?.ready.then(measure)
  }, [top, at])
  if (top)
    return (
      <nav className="mv-topnav" aria-label="Sections">
        <ul ref={bar}>
          {tabs.map((t) => (
            <li key={t.id}>
              <a href={`#${href(t.id)}`} className={on(t.id) ? 'on' : undefined} aria-current={on(t.id) ? 'page' : undefined}>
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
