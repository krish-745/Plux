/**
 * You riff v1, inside the real /mvp shell (as Today v2 and Plan v1): the TopBar, the agent sidebar, the glass pills and
 * the toaster. Only the page is new.
 *
 * The idea (5 Dec 2026): You is the pass from onboarding, in your hand. Its front is what you'd show anyone, and you
 * decide what's on it. Turn it over (tap it, or the button) and the page turns with it: the back is Plux's side, the
 * record of what it thinks you know, what it keeps, your grades and your rewards, every line correctable in place.
 * One object with two depths, instead of a pass and a passport competing (research: /tmp/you-research, /tmp/you-refs).
 *
 * The turn: the 3D pass spins on its clip (the lanyard's own flip), and one edge sweeps across the page from the pass
 * outwards, uncovering the other side already laid out underneath. No stagger, no second effect.
 * The back's sections sit on the design system's rail (.lu-rail), as Plan's distances do, so the two read as siblings.
 */
import '@/funda/register'
import '@/funda/tokens.css'
import '@fontsource-variable/gabarito'
import '@fontsource-variable/geist'
import '@fontsource-variable/onest'
import '@/base/transitions.css'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import '@/base/assets.css'
import '@/base/glass/glass.tw.css'
import '@/base/glass/glass.css'
import '@/base/look'
import '@/base/theme'
import '@/mvp/mvp.css'
import '@/mvp/holo/holo.css'
import '@/mvp/holo/pack.css'
import './you.css'
import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import Sky from '@/base/Sky'
import Icon from '@/base/Icon'
import TopBar from '@/base/TopBar'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassCheckbox, GlassPills, Toaster, toast } from '@/base/glass'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { subscribe } from 'valtio/vanilla'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import PackLayer from '@/mvp/holo/Pack'
import OpenCardLayer from '@/mvp/holo/OpenCard'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import Pass from '@/base/pass/Pass'
import { fontsReady, front } from '@/base/pass/badge'
import { SECTIONS } from './sections'
import { record } from './record'
import KnowField, { HEX, useDots } from './Field'
import { act, face, FIELDS, FULL, you, type Field, type SectionId, type Side } from './state'

/** the rail's row pitch */
const ROW = 52
/** the sweep across the page: the edge leaves the pass a beat after the card starts to spin */
const SWEEP = { delay: 90, duration: 380 }

/* ── the pass column ─────────────────────────────────────────────────────────────────────────────── */

function PassColumn() {
  useTrack(you)
  const f = face()
  const dots = useDots()
  const rear = useMemo(() => ({ line: 'For you only', count: { n: dots.length, words: 'things Plux knows about you' }, dots: dots.map((d) => (d.hollow ? `${HEX[d.kind]}55` : HEX[d.kind])) }), [dots.map((d) => d.id + (d.hollow ? 'h' : '')).join()])
  return (
    <div className="yo-col">
      <div className="yo-hang">
        <Pass
          className="yo-pass"
          face={f}
          rear={rear}
          turned={you.side === 'back'}
          onTurn={(t) => { const to: Side = t ? 'back' : 'front'; if (to !== you.side) act.turn(to) }}
          size={0.7}
          strapLength={0.5}
        />
      </div>
      <div className="yo-under" key={you.side}>
        {you.side === 'front' ? <FrontUnder /> : <Rail />}
      </div>
    </div>
  )
}

function FrontUnder() {
  return (
    <div className="yo-front-under">
      <span className="yo-hint">Tap the pass, or press T, to turn it</span>
    </div>
  )
}

/** the back's sections on the design system's rail, then what lives elsewhere and is one tap away */
function Rail() {
  useTrack(you)
  const i = Math.max(0, SECTIONS.findIndex((s) => s.id === you.section))
  const was = useRef(i)
  const dir = i < was.current ? 'up' : 'down'
  useEffect(() => { was.current = i }, [i])
  return (
    <nav className="yo-rail" aria-label="Plux’s side">
      <ul className="lu-rail yo-secs" style={{ '--at': i, '--n': SECTIONS.length, '--rail-row': `${ROW}px` } as CSSProperties} data-dir={dir}>
        {SECTIONS.map((s, k) => (
          <li key={s.id}>
            <button type="button" className={cx('yo-sec', k === i && 'on')} aria-current={k === i ? 'page' : undefined} onClick={() => act.open(s.id)}>
              <Icon name={s.icon} size={17} />
              <b>{s.word}</b>
              {s.fact && <span className="yo-sec-n">{s.fact()}</span>}
            </button>
          </li>
        ))}
      </ul>
      <div className="yo-off" aria-label="Elsewhere">
        <a className="yo-offb" href="/riffs/plan/v1?sheet=history"><Icon name="cycle" size={16} />Plan history<Icon name="arrow" size={13} className="yo-out" /></a>
        <a className="yo-offb" href="/riffs/notebook/v1"><Icon name="book" size={16} />One pages<Icon name="arrow" size={13} className="yo-out" /></a>
      </div>
    </nav>
  )
}

/* ── the page: one side at a time, and the sweep between them ────────────────────────────────────── */

function Head({ title, sub, children }: { title: ReactNode; sub?: ReactNode; children?: ReactNode }) {
  return (
    <header className="yo-head">
      <div className="yo-head-t"><h1 className="yo-h1">{title}</h1>{sub != null && <p className="yo-sub">{sub}</p>}</div>
      {children && <div className="yo-head-acts">{children}</div>}
    </header>
  )
}

/** The front's page: what's on your pass, and what you choose to show. Grades and the record never go on it. */
function FrontPage() {
  useTrack(you)
  const save = async () => {
    await fontsReady()
    const a = document.createElement('a')
    a.href = front(face())
    a.download = 'my-pass.png'
    a.click()
    toast.success('Saved your pass', { description: 'my-pass.png, in your downloads' })
  }
  return (
    <div className="yo-page yo-front">
      <Head title="Your pass" sub="What you’d show anyone. Untick a line and it comes off.">
        <button type="button" className="pill small ghosted" onClick={save}><Icon name="tray-down" size={15} />Save as image</button>
      </Head>
      <div className="yo-front-grid">
        <div className="yo-lines" role="group" aria-label="Lines on your pass">
          {FIELDS.map(({ k, word }) => <Line key={k} k={k} word={word} />)}
          <p className="yo-rule"><Icon name="lock" size={14} />Grades and your record never go on it.</p>
        </div>
        <div className="yo-peek">
          <KnowField peek />
        </div>
      </div>
    </div>
  )
}

/** one line of the pass: tick it on or off and the pass in your hand repaints */
function Line({ k, word }: { k: Field; word: string }) {
  useTrack(you)
  const on = you.shown[k]
  return (
    <div className={cx('yo-line', !on && 'off', you.touched === k && 'touched')} data-k={k}>
      <span className="yo-line-k"><GlassCheckbox size="sm" color="#d8a25e" checked={on} onChange={() => act.toggle(k)} label={word} /></span>
      <span className="yo-line-v">{value(k)}</span>
    </div>
  )
}

function value(k: Field): ReactNode {
  switch (k) {
    case 'heading': return <b>{FULL.heading}</b>
    case 'teach': return (
      <span className="yo-teach">
        <b>{FULL.teach.topic}</b>
        <span className="ui-status">{FULL.teach.proven ? 'Proven' : 'You said so'}</span>
        {!FULL.teach.proven && (
          <button type="button" className="pill small matte accent" onClick={() => { act.open('beliefs'); act.turn('back') }}>Prove it · 2 min</button>
        )}
      </span>
    )
    case 'days': return <Days kept={FULL.days.kept} target={FULL.days.target} />
    case 'tags': return <span className="yo-tags">{FULL.tags.map((t) => <span key={t} className="pill small ghosted yo-tag">{t}</span>)}</span>
    case 'intro': return <span className="yo-hand">{FULL.intro}</span>
    case 'line': return <span>{FULL.line}</span>
    case 'term': return <span>{FULL.term}</span>
  }
}

/** this week's proof-days, as the pass prints them: a dot per day, the kept ones inked */
function Days({ kept, target }: { kept: number; target: number }) {
  const days = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
  const done = [0, 2, 3]
  return (
    <span className="yo-days">
      <span className="yo-days-dots" aria-hidden="true">
        {days.map((d, n) => <span key={n} className={cx('yo-day', done.includes(n) && 'kept', n === 4 && 'today')}><i />{d}</span>)}
      </span>
      <span className="yo-days-n"><b>{kept}</b> of {target} proof-days</span>
    </span>
  )
}

function BackPage({ id }: { id: SectionId }) {
  const s = SECTIONS.find((x) => x.id === id) ?? SECTIONS[0]!
  return (
    <div className="yo-page">
      <KnowField />
      <Head title={s.title} sub={s.sub} />
      <div className="yo-body" key={s.id}><s.Body /></div>
    </div>
  )
}

/**
 * The leaf: the side that's up, and during a turn the side going away under it. The new side is laid out at once and
 * uncovered by one edge that sweeps from the pass outwards (clip-path, the system's settle curve); the old side dims as
 * the edge passes. Reduced motion swaps in place.
 */
function Leaf() {
  useTrack(you)
  const [shown, setShown] = useState<Side>(you.side)
  const [old, setOld] = useState<Side | null>(null)
  const top = useRef<HTMLDivElement>(null)
  const under = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    if (you.side === shown) return
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { setShown(you.side); return }
    setOld(shown)
    setShown(you.side)
    you.turning = true
    scrollTo({ top: 0, behavior: 'smooth' })
  }, [you.side])

  useLayoutEffect(() => {
    if (!old || !top.current) return
    const ease = 'cubic-bezier(0.65, 0, 0.35, 1)'
    const a = top.current.animate(
      [{ clipPath: 'inset(-40px 100% -40px -40px)' }, { clipPath: 'inset(-40px -40px -40px -40px)' }],
      { ...SWEEP, easing: ease, fill: 'backwards' },
    )
    under.current?.animate(
      [{ filter: 'brightness(1) blur(0px)' }, { filter: 'brightness(0.55) blur(2px)' }],
      { ...SWEEP, easing: ease, fill: 'forwards' },
    )
    a.onfinish = () => { setOld(null); you.turning = false }
    return () => a.cancel()
  }, [old])

  return (
    <div className="yo-leaf" data-side={shown}>
      {old && <div ref={under} className="yo-leaf-old" aria-hidden="true" inert>{old === 'front' ? <FrontPage /> : <BackPage id={you.section} />}</div>}
      <div ref={top} className="yo-leaf-top" data-turning={old ? '' : undefined}>
        {shown === 'front' ? <FrontPage /> : <BackPage id={you.section} />}
        {old && <span className="yo-edge" aria-hidden="true" style={{ animationDelay: `${SWEEP.delay}ms`, animationDuration: `${SWEEP.duration}ms` }} />}
      </div>
    </div>
  )
}

function Page() {
  /* T turns the pass, as a tap does, when nothing's being typed */
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null
      if (e.metaKey || e.ctrlKey || e.altKey || t?.closest('input, textarea, [contenteditable]')) return
      if (e.key === 't' || e.key === 'T') act.turn()
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  }, [])
  return (
    <main className="yo-main">
      <PassColumn />
      <div className="yo-stage"><Leaf /></div>
    </main>
  )
}

function useUrl() {
  const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search)
  const set = (k: string, v: string) => {
    const u = new URL(location.href)
    u.searchParams.set(k, v)
    history.replaceState(null, '', u)
  }
  return { side: q.get('side') as Side | null, s: q.get('s') as SectionId | null, set }
}

export default function You() {
  useTrack(you, mvpDials)
  const url = useUrl()
  const first = useRef(true)
  if (first.current) {
    first.current = false
    if (url.side === 'back') you.side = 'back'
    if (url.s && SECTIONS.some((s) => s.id === url.s)) you.section = url.s
  }
  useDials(true)
  useEffect(() => {
    const d = document.documentElement.dataset
    d.edition = 'mvp'
    d.screen = 'you'
  }, [])
  /* the stage's fade follows the scroll (you.css, .yo-stage) */
  useEffect(() => {
    let raf = 0
    const set = () => { raf = 0; document.documentElement.style.setProperty('--yo-y', `${window.scrollY}px`) }
    const on = () => { if (!raf) raf = requestAnimationFrame(set) }
    set()
    window.addEventListener('scroll', on, { passive: true })
    return () => { window.removeEventListener('scroll', on); cancelAnimationFrame(raf); document.documentElement.style.removeProperty('--yo-y') }
  }, [])
  useEffect(() => {
    const brace = () => { if (logo.override === 'auto') logo.override = 'braced' }
    brace()
    return subscribe(logo, brace)
  }, [])
  useEffect(() => url.set('side', you.side), [you.side])
  useEffect(() => url.set('s', you.section), [you.section])
  /* a mark in Rewards asks for its day in Proof: follow it, then clear the ask */
  useEffect(() => subscribe(record, () => {
    if (!record.jump) return
    act.open(record.jump)
    record.jump = null
    scrollTo({ top: 0, behavior: 'smooth' })
  }), [])
  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={<TopBar screen="you" />} look={mvpDials.surfaceLook}>
        <Page />
      </Surface>
      <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />
      <PackLayer />
      <OpenCardLayer />
      <GlassPills />
      <Toaster />
    </Mvp.Provider>
  )
}
