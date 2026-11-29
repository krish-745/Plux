'use client'
/**
 * The dev review strip: every place, and above it the views the active place still needs (PLACES, from the gaps
 * note). A built screen opens itself; every planned view opens its brief at #todo/<id>, so nothing is drawn
 * before it's designed. Dev only (App shows it with ?dev on /mvp).
 */
import { PLACES, viewById } from './plan'
import { cx } from '@/base/cx'

const DOT: Record<string, string> = { Exists: 'ok', Partial: 'part', Missing: 'miss' }
const dot = (status: string) => DOT[status.split(' ')[0]!] ?? 'else'

export default function ReviewStrip({ screen, screens, mvp }: { screen: string; screens: { id: string; label: string }[]; mvp: boolean }) {
  const sub = location.hash.split('/')[1] ?? ''
  const todo = screen === 'todo' ? viewById(sub) : null
  const active = todo?.place ?? PLACES.find((p) => p.screen === screen && p.id !== 'dock') ?? null

  return (
    <nav className="proto rs" aria-label="Prototype screens">
      {active && (
        <div className="rs-views" aria-label={`${active.label}: views to design`}>
          <span className="rs-k">{active.label}</span>
          {active.views.map((v) => (
            <a key={v.id} href={`#todo/${v.id}`} className={cx({ on: todo?.view.id === v.id })} title={`${v.status} · ${v.pri}`}>
              <i className={`rs-dot ${dot(v.status)}`} aria-hidden="true" />
              {v.name}
            </a>
          ))}
        </div>
      )}
      <div className="rs-places">
        {mvp && <span className="mv-badge-nav">MVP</span>}
        {screens.map((s) => (
          <a key={s.id} href={`#${s.id}`} className={cx({ on: screen === s.id || active?.screen === s.id })}>
            {s.label}
          </a>
        ))}
        {PLACES.filter((p) => p.isNew).map((p) => (
          <a key={p.id} href={`#todo/${p.views[0]!.id}`} className={cx('rs-new', { on: active?.id === p.id })}>
            {p.label}
          </a>
        ))}
        <a href="#todo/dock-dock" className={cx('rs-new', { on: active?.id === 'dock' })}>
          Dock
        </a>
        <a href="#studio" className={cx('rs-studio', { on: screen === 'studio' })}>
          Studio
        </a>
      </div>
    </nav>
  )
}
