/**
 * You riff v1, inside the real /mvp shell (as Today v2 and Plan v1): the TopBar, the agent sidebar, the glass pills and
 * the toaster. Only the page is new.
 *
 * The idea (5 Dec 2026): You is the pass from onboarding, in your hand. Its front is what you'd show anyone, and you
 * decide what's on it. Turn it over (tap it, or the button) and the page turns with it: the back is Plux's side, the
 * record of what it thinks you know, what it keeps, your grades and your rewards, every line correctable in place.
 * One object with two depths, instead of a pass and a passport competing (research: /tmp/you-research, /tmp/you-refs).
 *
 * The turn: the 3D pass spins on its clip (the lanyard's own flip), and the page changes sides with /mvp's own page
 * transition. No stagger, no second effect.
 * The back's parts are tabs on the page (the glass kit's tabs); the pass column holds only the pass and its turn.
 */
import LoadError from '@/api/LoadError'
import { loadYou, refreshYou } from './api'
import { loadPass } from './api-prefs'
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
import { useEffect, useMemo, useRef, type ReactNode } from 'react'
import Sky from '@/base/Sky'
import Icon from '@/base/Icon'
import TopBar from '@/base/TopBar'
import { usePluxRest } from '@/base/pluxCues'
import { feel } from '@/base/theme'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassPills, Toaster, toast } from '@/base/glass'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { subscribe } from 'valtio/vanilla'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import { PackLayers } from '@/base/cards'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import Pass from '@/base/pass/Pass'
import { Transition } from '@/base/Transition'
import { fontsReady, front } from '@/base/pass/badge'
import { SECTIONS } from './sections'
import UnderTabs from './Tabs'
import { record } from './record'
import { CHALK, tierOf } from './data'
import { advice, HEX, LIGHTS, useDots } from './Field'
import { act, face, fields, full, has, you, type Field, type SectionId, type Side } from './state'

/* ── the pass column: the pass, and one way to turn it. Nothing else lives under it. ─────────────────── */

function PassColumn() {
  useTrack(you, record)
  const f = face()
  const dots = useDots()
  /* the back of the pass is the overview: every dot Plux holds, and the part the open tab is about lit */
  const lit = LIGHTS[you.section]
  const rear = useMemo(() => ({
    line: 'For you only',
    count: { n: dots.length, words: 'things Plux knows about you' },
    dots: dots.map((d) => `${HEX[d.kind]}${!lit.includes(d.kind) ? '3a' : d.hollow ? '66' : ''}`),
  }), [dots.map((d) => d.id + (d.hollow ? 'h' : '')).join(), lit.join()])
  const back = you.side === 'back'
  return (
    <div className="yo-col">
      {/* the pass lowers in on its strap (no sideways swing in, so it never leaves its column) */}
      <div className="yo-hang">
        <Pass
          className="yo-pass"
          face={f}
          rear={rear}
          turned={back}
          onTurn={(t) => { const to: Side = t ? 'back' : 'front'; if (to !== you.side) act.turn(to) }}
          size={0.7}
          strapLength={0.5}
          intro={false}
          chalk={CHALK[tierOf(record.points + record.spent).tier]}
        />
      </div>
      <button type="button" className="pill small matte yo-turn" onClick={() => act.turn()}>
        <Icon name="cycle" size={14} />{back ? 'Turn it back' : 'Turn it over'}<kbd className="yo-key">T</kbd>
      </button>
    </div>
  )
}

/* ── the page: one side at a time ─────────────────────────────────────────────────────────────────── */

function Head({ title, sub, children }: { title: ReactNode; sub?: ReactNode; children?: ReactNode }) {
  return (
    <header className="yo-head">
      <div className="yo-head-t"><h1 className="yo-h1">{title}</h1>{sub != null && <p className="yo-sub">{sub}</p>}</div>
      {children && <div className="yo-head-acts">{children}</div>}
    </header>
  )
}

/** The front's page: which lines are on your pass, as one row of toggles. The pass in your hand shows the lines
 *  themselves, so the page never repeats them. Grades and the record never go on it. */
function FrontPage() {
  useTrack(you)
  const save = async () => {
    await fontsReady()
    const a = document.createElement('a')
    a.href = front(face())
    a.download = 'my-pass.png'
    a.click()
    toast.success('Saved your pass', { description: 'my-pass.png, in your downloads' })
    feel('saved')
  }
  const shown = fields().filter(({ k }) => you.shown[k]).length
  /* the pass stays blank until the student is found; a failed lookup says so and offers a retry (never a sample student) */
  if (!you.live) return (
    <div className="yo-page yo-front">
      <Head title="Your pass" sub={you.passFailed ? 'Your pass didn’t load, so it’s blank for now.' : 'Loading your pass.'}>
        {you.passFailed && <button type="button" className="pill small" onClick={() => void loadPass()}><Icon name="cycle" size={15} />Try again</button>}
      </Head>
    </div>
  )
  return (
    <div className="yo-page yo-front">
      <Head title="Your pass" sub="What you’d show anyone. Tap a line to hide it or show it.">
        <button type="button" className="pill small ghosted" onClick={save}><Icon name="tray-down" size={15} />Save as image</button>
      </Head>
      <section className="yo-on" aria-labelledby="yo-on-h">
        <h2 id="yo-on-h" className="yo-k">On your pass <span className="num">{shown} of {fields().length}</span></h2>
        <ul className="yo-lines">
          {fields().map(({ k, word }) => {
            const on = you.shown[k]
            return (
              <li key={k}>
                <button type="button" aria-pressed={on} className={cx('yo-line', !on && 'off', you.touched === k && 'touched')} onClick={() => act.toggle(k)}>
                  <span className="yo-line-k">{word}</span>
                  <span className="yo-line-v">{line(k)}</span>
                  <span className="yo-line-s">{on ? 'Shown' : 'Hidden'}</span>
                </button>
              </li>
            )
          })}
        </ul>
      </section>
      {has('teach') && !full().teach.proven && (
        <section className="yo-ask">
          <p>Your pass says you can teach <b>{full().teach.topic}</b>, on your word. Two minutes with Plux and it says <em>Proven</em>.</p>
          <button type="button" className="pill small matte accent" onClick={() => { act.open('beliefs'); act.turn('back') }}>Prove it</button>
        </section>
      )}
      <p className="yo-rule"><Icon name="lock" size={14} />Grades and your record never go on it.</p>
    </div>
  )
}

/** a line of the pass as plain words */
function line(k: Field): string {
  const F = full()
  const v = F[k]
  if (k === 'teach') return F.teach.topic
  if (k === 'days') return `${F.days.kept} of ${F.days.target} proof-days this week`
  if (Array.isArray(v)) return v.join(', ')
  return String(v)
}

/** Plux's one line on its side: the most useful thing it needs from you, on the tab it's about. */
function Advice() {
  useTrack(you, record)
  const a = advice()
  if (!a || a.to !== you.section) return null
  return (
    <div className="yo-advice" aria-live="polite">
      <span className="yo-advice-who">Plux</span>
      <p>{a.line}</p>
    </div>
  )
}

/** The back's page: Plux's side, its parts as tabs. An amber dot marks the tab Plux needs you on. */
function BackPage({ id }: { id: SectionId }) {
  useTrack(record)
  const s = SECTIONS.find((x) => x.id === id) ?? SECTIONS[0]!
  const wants = advice()?.to
  return (
    <div className="yo-page yo-back">
      <Head title="Plux’s side" sub="What I think you know, and why. Every line is yours to fix." />
      <UnderTabs
        className="yo-tabs"
        label="Plux’s side"
        value={s.id}
        onChange={(v) => act.open(v)}
        items={SECTIONS.map((x) => ({ value: x.id, label: <>{x.word}{wants === x.id && x.id !== s.id && <i className="yo-tab-dot" aria-label="Plux needs you here" />}</> }))}
      />
      <div className="yo-body" key={s.id}>
        <Advice />
        <s.Body />
      </div>
    </div>
  )
}

/**
 * The leaf: the side that's up. The pass spins on its clip in your hand, and the page changes sides the way /mvp changes
 * places (the design system's page transition: the old side fades fast, the new one rises out of a short blur). Light on
 * purpose: the pass's own spin is the moment, and nothing photographs the page, so the live sky never freezes.
 */
function Leaf() {
  useTrack(you)
  useEffect(() => { scrollTo({ top: 0 }) }, [you.side])
  return (
    <div className="yo-leaf" data-side={you.side}>
      <Transition name="yo-side" mode="out-in">
        <div key={you.side} className="yo-leaf-top">
          {you.side === 'front' ? <FrontPage /> : <BackPage id={you.section} />}
        </div>
      </Transition>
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
  /* the pass front reads the live student too, not only the back's sections. The first run loads; a later run is the
     page shown again (a kept place is revealed and its effects re-run), so it reads everything again. */
  const shownBefore = useRef(false)
  useEffect(() => {
    if (shownBefore.current) refreshYou()
    else loadYou()
    shownBefore.current = true
  }, [])
  /* the plan changed somewhere (a goal switch, a put-back): the pass and Plux's side read again */
  useEffect(() => {
    const on = () => refreshYou()
    window.addEventListener('funda:plan-changed', on)
    return () => window.removeEventListener('funda:plan-changed', on)
  }, [])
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
  /* the page about the student: Plux listens while it's up */
  usePluxRest('listening')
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
      <PackLayers />
      <GlassPills />
      <Toaster />
      <LoadError what="your profile" />
    </Mvp.Provider>
  )
}
