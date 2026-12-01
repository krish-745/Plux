/**
 * The wireframe lab (/wires). One screen at a time, full size, inside a chosen app frame.
 *   Variant picker (bottom centre): the prototype skill's picker, verbatim. 1–9 or ←/→ switch, R replays.
 *   Lab bar (bottom left): screen ([ and ]), frame (F), notes (N), clean (C) for screenshots.
 * Everything is in the URL (?s=today&v=2&f=pill&notes), so a reload or a shared link lands on the same view.
 * Agentation runs here too (root layout), so notes can be left on any element.
 */
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import '../mvp/exp/exp.css'
import './wires.css'
import { D, Ico, Plux, TABS, type FrameKind, type Screen } from './kit'
import { today } from './screens/today'
import { plan } from './screens/plan'
import { agent } from './screens/agent'
import { arenaHome } from './screens/arena-home'
import { arenaRoom } from './screens/arena-room'
import { arenaReport } from './screens/arena-report'
import { notebook } from './screens/notebook'
import { you } from './screens/you'
import { onboarding } from './screens/onboarding'
import { board } from './screens/board'
import { admin } from './screens/admin'

const SCREENS: Screen[] = [onboarding, today, plan, board, agent, arenaHome, arenaRoom, arenaReport, notebook, you, admin]
const FRAMES: FrameKind[] = ['pill', 'rail', 'tabs']
const FRAME_WORD: Record<FrameKind, string> = { pill: 'Icon pill', rail: 'Side rail', tabs: 'Word tabs', none: 'None' }

const q = () => new URLSearchParams(location.search)
function setQ(k: string, v: string | null) {
  const u = new URL(location.href)
  if (v === null) u.searchParams.delete(k)
  else u.searchParams.set(k, v)
  history.replaceState(null, '', u)
}

function Frame({ kind, tab }: { kind: FrameKind; tab: string }) {
  if (kind === 'none') return null
  const stats = (
    <>
      <span className="stat num"><Ico round />{D.streak} days</span>
      <span className="stat num"><Ico />{D.points}</span>
    </>
  )
  const dock = (
    <div className="dock" role="search">
      <Plux size={30} />
      <span className="grow">Ask Plux anything</span>
      <span className="kbd">/</span>
    </div>
  )
  if (kind === 'rail') {
    return (
      <>
        <aside className="fr-rail">
          <div className="brand"><Plux size={30} />plux</div>
          <nav>{TABS.map((t) => <button key={t} data-on={t === tab ? '' : undefined}><Ico />{t}</button>)}</nav>
          <div className="col" style={{ marginTop: 'auto', ['--g' as string]: '10px', padding: '0 12px' }}>{stats}</div>
        </aside>
        {dock}
      </>
    )
  }
  if (kind === 'tabs') {
    return (
      <>
        <header className="fr-top">
          <div className="brand"><Plux size={30} /></div>
          <nav className="tabs-text">{TABS.map((t) => <button key={t} data-on={t === tab ? '' : undefined}>{t}</button>)}</nav>
          <span className="grow" />
          {stats}
          <button className="btn sec sm"><Plux size={18} />Ask Plux <span className="kbd">/</span></button>
        </header>
      </>
    )
  }
  return (
    <>
      <header className="fr-top">
        <div className="brand"><Plux size={30} />plux</div>
        <nav className="tabs-pill">{TABS.map((t) => <button key={t} aria-label={t} data-on={t === tab ? '' : undefined}><Ico /></button>)}</nav>
        <span className="grow" />
        {stats}
      </header>
      {dock}
    </>
  )
}

export default function Lab() {
  const [si, setSi] = useState(() => Math.max(0, SCREENS.findIndex((s) => s.id === q().get('s'))))
  const screen = SCREENS[si]!
  const n = screen.variants.length
  const [vi, setVi] = useState(() => {
    const v = Number(q().get('v'))
    return v >= 1 && v <= n ? v - 1 : 0
  })
  const [frame, setFrame] = useState<FrameKind>(() => (FRAMES as string[]).includes(q().get('f') ?? '') ? (q().get('f') as FrameKind) : 'pill')
  const [notes, setNotes] = useState(() => q().has('notes'))
  const [clean, setClean] = useState(() => q().has('clean'))
  const [key, setKey] = useState(0)
  const variant = screen.variants[Math.min(vi, n - 1)]!

  const goScreen = (i: number) => {
    const next = (i + SCREENS.length) % SCREENS.length
    setSi(next); setVi(0); setKey((k) => k + 1)
    setQ('s', SCREENS[next]!.id); setQ('v', '1')
  }
  const goVariant = (i: number) => {
    if (i < 0 || i >= n) return
    setVi(i); setKey((k) => k + 1); setQ('v', String(i + 1))
  }

  // the picker's sliding highlight
  const pickerRef = useRef<HTMLElement>(null)
  const hiRef = useRef<HTMLSpanElement>(null)
  useLayoutEffect(() => {
    const items = pickerRef.current?.querySelectorAll<HTMLButtonElement>('.proto-picker-item:not(.proto-picker-replay)')
    const el = items?.[vi]
    if (el && hiRef.current) {
      hiRef.current.style.width = `${el.offsetWidth}px`
      hiRef.current.style.transform = `translateX(${el.offsetLeft}px)`
    }
  }, [vi, si])
  useEffect(() => {
    requestAnimationFrame(() => requestAnimationFrame(() => pickerRef.current?.setAttribute('data-ready', '')))
  }, [])

  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable) return
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const d = parseInt(e.key, 10)
      if (d >= 1 && d <= n) goVariant(d - 1)
      else if (e.key === 'ArrowRight') goVariant((vi + 1) % n)
      else if (e.key === 'ArrowLeft') goVariant((vi - 1 + n) % n)
      else if (e.key === 'r' || e.key === 'R') setKey((k) => k + 1)
      else if (e.key === ']') goScreen(si + 1)
      else if (e.key === '[') goScreen(si - 1)
      else if (e.key === 'f' || e.key === 'F') { const f = FRAMES[(FRAMES.indexOf(frame) + 1) % FRAMES.length]!; setFrame(f); setQ('f', f) }
      else if (e.key === 'n' || e.key === 'N') { setNotes((x) => (setQ('notes', x ? null : ''), !x)) }
      else if (e.key === 'c' || e.key === 'C') { setClean((x) => (setQ('clean', x ? null : ''), !x)) }
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  })

  useEffect(() => { document.title = `${screen.label} · ${variant.name} · wires` }, [screen, variant])

  const kind: FrameKind = variant.bare ? 'none' : frame
  return (
    <div className="wf" data-frame={kind} data-notes={notes ? '' : undefined} data-clean={clean ? '' : undefined}>
      <Frame kind={kind} tab={screen.tab} />
      <main key={`${si}-${vi}-${key}`}>{variant.render()}</main>

      <div className="wf-axis">{screen.label} · {variant.name}: {variant.axis}</div>
      <nav className="proto-picker" data-position="top" aria-label="Prototype variants" ref={pickerRef}>
        <span className="proto-picker-highlight" aria-hidden="true" ref={hiRef} />
        {screen.variants.map((v, i) => (
          <button key={v.name} className="proto-picker-item" data-active={i === vi ? '' : undefined} aria-current={i === vi ? 'true' : undefined} onClick={() => goVariant(i)}>{v.name}</button>
        ))}
        <span className="proto-picker-divider" aria-hidden="true" />
        <button className="proto-picker-item proto-picker-replay" aria-label="Replay animation (R)" onClick={() => setKey((k) => k + 1)}>↻</button>
      </nav>
      <nav className="wf-lab" aria-label="Lab">
        {SCREENS.map((s, i) => <button key={s.id} data-on={i === si ? '' : undefined} onClick={() => goScreen(i)}>{s.label}</button>)}
        <i />
        {FRAMES.map((f) => <button key={f} data-on={f === frame ? '' : undefined} onClick={() => (setFrame(f), setQ('f', f))}>{FRAME_WORD[f]}</button>)}
        <i />
        <button data-on={notes ? '' : undefined} onClick={() => setNotes((x) => (setQ('notes', x ? null : ''), !x))}>Notes</button>
      </nav>
    </div>
  )
}
