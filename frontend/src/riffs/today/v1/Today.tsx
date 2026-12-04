/**
 * Today riff v1. One centred column on the sky (agentiquette.dev's restraint on our ground): the day's deck as an arc
 * with Plux in its bowl, the picked card played under it, and the rest of the day as two hairline lists.
 * Two directions behind the dev bar (?v=arc|stack) and four days (?sc=normal|comeback|slammed|exam). Both live in the
 * URL only; nothing is remembered.
 */
import '@/funda/register'
import '@/funda/tokens.css'
import '@/base/transitions.css'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import '@/base/assets.css'
import '@/base/look'
import '@/base/glass/glass.css'
import './today.css'
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Sky from '@/base/Sky'
import Logo from '@/base/Logo'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassPills, Toaster } from '@/base/glass'
import { useDials } from '@/base/dials'
import { Mvp } from '@/mvp/edition'
import type { MoodId } from '@/base/moods'
import Arc, { apexOrder, type ArcItem, type Phase } from './Arc'
import Play from './Play'
import Rows from './Rows'
import { EXAMS, KIND, SCENARIOS, type Scenario } from './data'
import { act, cardDone, dayDone, dealt, stepOf, today } from './state'

type Dir = 'arc' | 'stack'
const NAV = [
  { id: 'today', icon: 'sunrise', word: 'Today' },
  { id: 'plan', icon: 'route', word: 'Plan' },
  { id: 'board', icon: 'board', word: 'Board' },
  { id: 'arena', icon: 'flag', word: 'Arena' },
  { id: 'notebook', icon: 'notes', word: 'Notebook' },
  { id: 'you', icon: 'user', word: 'You' },
]

function useUrl() {
  const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search)
  const [dir, setDir] = useState<Dir>(q.get('v') === 'stack' ? 'stack' : 'arc')
  const set = (k: string, v: string) => { const u = new URL(location.href); u.searchParams.set(k, v); history.replaceState(null, '', u) }
  return { dir, setDir: (d: Dir) => { setDir(d); set('v', d) }, setSc: (s: Scenario) => { act.scenario(s); set('sc', s) }, sc: q.get('sc') as Scenario | null }
}

/** The opening: pile, fan, Plux, then the column. Reduced motion lands on the last frame at once. */
function useIntro(run: number) {
  const [phase, setPhase] = useState<Phase>('pile')
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { setPhase('ready'); return }
    setPhase('pile')
    const t = [setTimeout(() => setPhase('fan'), 650), setTimeout(() => setPhase('plux'), 1350), setTimeout(() => setPhase('ready'), 1900)]
    return () => t.forEach(clearTimeout)
  }, [run])
  return phase
}

function items(): ArcItem[] {
  const s = today
  const st = stepOf(s)
  const step: ArcItem = { id: 'step', word: `${st.min} min step`, icon: KIND.step.icon, tint: KIND.step.tint, done: s.stepDone }
  const cards = dealt(s).map((c) => ({ id: c.id, word: KIND[c.kind].word, icon: KIND[c.kind].icon, tint: KIND[c.kind].tint, done: cardDone(s, c.id), optional: c.optional }))
  return s.scenario === 'comeback' ? apexOrder(cards[0]!, [step, ...cards.slice(1)]) : apexOrder(step, cards)
}

/** Plux's face follows the day: thinking while it deals, pleased on a right answer, resting once the day is done. */
function useMood(phase: Phase): { mood: MoodId; burst: number } {
  useTrack(today)
  const proofs = Object.values(today.deck).filter((a) => a === 'right').length + (today.stepDone ? 1 : 0)
  const last = today.deck[today.sel]
  if (phase === 'pile' || phase === 'fan') return { mood: 'thinking', burst: proofs }
  if (today.started) return { mood: 'looking', burst: proofs }
  if (dayDone(today)) return { mood: 'proven', burst: proofs }
  if (last === 'right') return { mood: 'right', burst: proofs }
  if (last === 'wrong') return { mood: 'almost', burst: proofs }
  return { mood: 'rest', burst: proofs }
}

function Stack() {
  useTrack(today)
  const list = items()
  const order = [list.find((i) => i.id === 'step')!, ...list.filter((i) => i.id !== 'step')]
  return (
    <div className="td-stack" role="tablist" aria-label="Today’s deck">
      {order.map((it) => it.id === today.sel ? (
        <div key={it.id} className="td-stack-open" role="tabpanel"><Play /></div>
      ) : (
        <button key={it.id} role="tab" aria-selected={false} className={cx('td-stack-row', it.done && 'done')} style={{ '--tint': it.tint } as CSSProperties} onClick={() => act.pick(it.id)}>
          <Icon name={it.icon} size={18} /><span>{it.word}</span>{it.done && <Icon name="check" size={14} />}
        </button>
      ))}
    </div>
  )
}

export default function Today() {
  useTrack(today)
  const url = useUrl()
  const [run, setRun] = useState(0)
  const phase = useIntro(run)
  const { mood, burst } = useMood(phase)
  const first = useRef(true)
  useEffect(() => { if (first.current && url.sc) act.scenario(url.sc); first.current = false }, [url.sc])
  const exam = EXAMS[0]!
  /* The /mvp ground: the dials' palette (Chalkboard) and sky, and the edition flag the sky's column reads. */
  useDials(true)
  useEffect(() => { document.documentElement.dataset.edition = 'mvp' }, [])
  return (
    <Mvp.Provider value>
    <div className="td-root" data-look="ascii" data-phase={phase}>
      {/* Onboarding's ground (OnboardingScreen, onboarding v4): the deep chalkboard and the sky's glow rising from below. */}
      <div className="td-ground" aria-hidden="true"><div className="stg"><div className="stg-glow"><Sky still /></div></div></div>
      <header className="td-top">
        <a className="td-logo" href="/mvp#today" aria-label="Plux, Today"><Logo variant="braced" /></a>
        <nav className="td-nav" aria-label="Places">
          {NAV.map((n) => (
            <a key={n.id} href={n.id === 'today' ? undefined : `/mvp#${n.id}`} aria-current={n.id === 'today' ? 'page' : undefined} className={cx('td-nav-i', n.id === 'today' && 'on')} aria-label={n.word}>
              <Icon name={n.icon} size={20} /><span>{n.word}</span>
            </a>
          ))}
        </nav>
        <span className="td-exam-chip" title={`${exam.course} ${exam.what}, ${exam.when}`}>{today.scenario === 'exam' ? 'Exam week' : `${exam.course} quiz in ${exam.inDays} days`}</span>
      </header>

      <main className={cx('td-col', `dir-${url.dir}`)}>
        {url.dir === 'arc' ? (
          <>
            <Arc items={items()} sel={today.sel} onPick={act.pick} phase={phase} mood={mood} burst={burst} />
            <div className="td-rise" style={{ '--i': 0 } as CSSProperties}><Play /></div>
          </>
        ) : (
          <div className="td-rise" style={{ '--i': 0 } as CSSProperties}><Stack /></div>
        )}
        <div className="td-rise" style={{ '--i': 1 } as CSSProperties}><Rows /></div>
      </main>

      <button className="td-dock" onClick={() => document.querySelector<HTMLInputElement>('.td-own input')?.focus()} aria-label="Ask Plux about today">
        <MascotIcon size={20} /><span>Ask about today</span><kbd>/</kbd>
      </button>

      <div className="td-dev" aria-label="Riff controls">
        {(['arc', 'stack'] as Dir[]).map((d) => <button key={d} className={cx('pill small ghosted', url.dir === d && 'picked')} onClick={() => url.setDir(d)}>{d === 'arc' ? 'A · Arc' : 'B · Stack'}</button>)}
        <i />
        {SCENARIOS.map((s) => <button key={s.id} className={cx('pill small ghosted', today.scenario === s.id && 'picked')} onClick={() => { url.setSc(s.id); setRun((r) => r + 1) }}>{s.word}</button>)}
        <i />
        <button className="pill small ghosted" onClick={() => setRun((r) => r + 1)}><Icon name="undo" size={14} />Replay</button>
      </div>
      <GlassPills />
      <Toaster />
    </div>
    </Mvp.Provider>
  )
}
