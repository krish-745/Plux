/**
 * Home: the professor in the middle with the one thing to do next, and a place to talk to it right underneath.
 * What's coming sits on its left, the cards you're collecting on its right, and it reacts to whichever you touch.
 */
import { useEffect, useRef, useState, type CSSProperties, type MouseEvent, type ReactNode } from 'react'
import CardStack from './CardStack'
import Face from './Face'
import Icon from './Icon'
import Develop from './Develop'
import SkillCard from './SkillCard'
import { openSkill } from '@/mvp/holo/skill'
import Stream from './Stream'
import SwapText from './SwapText'
import Tabs from './Tabs'
import { cx } from './cx'
import { activeSkills, goalName, journey, multiplier, nextUnlock, persona, proven, readiness, toGo, type Skill } from './journey'
import type { MoodId } from './moods'
import { reveal } from './reveal'
import { useTrack } from './store'
import { askProfessor, feel, rest } from './theme'
import CalendarStep from '@/mvp/CalendarStep'
import ChangeCards from '@/mvp/ChangeCards'
import OutsideStep from '@/mvp/OutsideStep'
import CardsCollection from '@/mvp/CardsCollection'
import { PHASE_WORD, SEM_END, phaseOn } from '@/mvp/calendar'
import { useMvp } from '@/mvp/edition'
import { log } from '@/mvp/log'
import { NEXT_GAP, RULE_WORD, addOn, candidates, exploring, rank, wordsFor } from '@/mvp/next'
import TimeChips from '@/mvp/TimeChips'
import { EmptyState } from '@/base/motion/EmptyState'
import { Comeback, DailyDeck, FirstQuestion, TodoList, WeekBar, doorAsked } from '@/mvp/Today'
import { comeback, todaysDeck } from '@/mvp/deck'
import { Continuity, PackShelf, Reckoning, StopDay, Weather } from '@/mvp/TodayMore'
import { chargePacks, dayDone, isComeback, rhythm, weather } from '@/mvp/rhythm'
import { JOURNEY_NAME, readinessOf } from '@/mvp/readiness'
import { boardHref } from '@/live/href'

/* MVP only: the face that goes with each rule. */
const MOOD_OF = { sprint: 'deadline', review: 'notYet', unblocks: 'almost', shared: 'asking', next: 'listening' } as const

/* The pile leads with what wants attention: fading first, then what you're working on, then what you've earned. */
const ORDER: Record<Skill['proof'], number> = { fading: 0, practising: 1, proven: 2, claimed: 3, new: 4 }

export default function HomeScreen() {
  useTrack(journey, log, comeback, rhythm, weather)
  const mvp = useMvp()
  /* LOOP-28: every open starts on one loaded question, the deck's first recall, with "Not now". */
  const [door, setDoor] = useState(() => mvp && !doorAsked())
  const doorCard = mvp ? todaysDeck().find((c) => c.kind === 'recall' && c.q) : undefined
  /* CMB: a dev switch (?comeback) stands in for the lapse line until real dates drive it. */
  /* CMB-01: a real comeback is a gap at or over the student's own lapse line (rhythm.ts); ?comeback forces one. */
  useState(() => {
    if (!mvp) return
    if (/[?&]comeback\b/.test(location.search) || (!comeback.on && comeback.stage !== 'done' && isComeback())) {
      comeback.on = true
      rhythm.lastComeback = log.today
    }
    /* PACK-07: charging never pauses; every open of Today charges what's due. ?stop spends the day (ECO-06). */
    chargePacks()
    if (/[?&]stop\b/.test(location.search)) rhythm.spent = 999
  })
  const back = mvp && comeback.on && comeback.stage !== 'done'
  const [picked, setPicked] = useState('bus')
  /* H-T: on /mvp the slot is minutes, starting on the next gap in the day */
  const [minutes, setMinutes] = useState<number>(NEXT_GAP.minutes)
  const [other, setOther] = useState<number | null>(null)
  const [offering, setOffering] = useState(false)
  const p = persona()
  const base = p.steps.find((t) => t.id === picked)!
  /* HOME-08, HOME-09: on /mvp the step is chosen by the rule, unless the calendar takes the top slot. */
  const phase = phaseOn(log.today)
  const calendarSlot = mvp && (phase === 'registration' || phase === 'results' || phase === 'exam' || phase === 'end' || (phase === 'marks' && p.id === 'sde'))
  const ranked = mvp ? rank(candidates(), minutes, exploring()) : []
  const chosen = ranked[other ?? 0] ?? ranked[0]
  const ruled = chosen && { ...wordsFor(chosen), id: `${chosen.id}-${chosen.minutes}`, mood: MOOD_OF[chosen.why] as MoodId, label: base.label }
  const now = mvp && ruled && !calendarSlot ? ruled : base
  const startHref = mvp && chosen ? boardHref(chosen.id) : '#board'
  const alternatives = ranked.filter((r) => r !== chosen).slice(0, 2)
  const extra = mvp && !calendarSlot ? addOn(ranked, chosen, minutes) : undefined
  const later = mvp ? p.later.filter((r) => r.id !== 'moved' && r.id !== 'midsem' && r.id !== 'talks') : p.later
  const options = p.steps.map(({ id, label }) => ({ id, label }))
  /* On /mvp the first screen is only the next step, like the Board: one thing on stage. Everything else is a subpage
     one tap away (#today/changes, #today/coming, #today/cards). */
  const subOf = () => (location.hash.split('/')[1] ?? '') as '' | 'changes' | 'coming' | 'cards' | 'deck' | 'todos' | 'packs' | 'week'
  const [sub, setSub] = useState(subOf)
  useEffect(() => {
    const sync = () => setSub(subOf())
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  const view = mvp ? sub : 'all'
  const SUB_TITLE = { changes: 'What I changed', coming: 'Coming up', cards: 'Your cards', deck: 'Daily deck', todos: 'To-dos', packs: 'Packs', week: 'Last week' } as const
  const [aside, setAside] = useState('')
  const said = aside || now.why
  const deck = [...activeSkills()].sort((a, b) => ORDER[a.proof] - ORDER[b.proof]).slice(0, 5)
  const unlock = nextUnlock()
  const ready = readiness()

  function pick(id: string) {
    setPicked(id)
    setOther(null)
    rest(p.steps.find((t) => t.id === id)!.mood)
  }
  function touch(say: string, mood: MoodId, e: React.SyntheticEvent) {
    setAside(say)
    feel(mood, e.currentTarget)
  }
  const untouch = () => setAside('')

  useEffect(() => {
    rest(now.mood)
    const hello = window.setTimeout(() => feel('note'), 1400)
    return () => {
      clearTimeout(hello)
      rest(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <main className={cx('home', { 'mv-solo': view === '', 'mv-sub': mvp && view !== '' })}>
      {mvp && view !== '' && (
        <header className="mv-sub-head">
          <a className="pill small" href="#today">
            <Icon name="chev" size={14} className="mv-back" /> Today
          </a>
          <h1>{SUB_TITLE[view as keyof typeof SUB_TITLE]}</h1>
        </header>
      )}
      {(view === 'all' || view === 'changes' || view === 'coming') && (
      <section className="h-side h-later" aria-label={view === 'changes' ? 'What I changed' : 'Coming up'}>
        {view === 'changes' && <ChangeCards titled={false} />}
        {view === 'all' && <h2>Coming up</h2>}
        {view === 'coming' && mvp && <TodoList />}
        {view === 'coming' && <OutsideStep />}
        {view !== 'changes' && !(mvp && view === 'coming') && later.map((r) => (
          <a key={r.id} className="row-card" href={`#${r.href}`} onPointerEnter={(e) => touch(r.say, r.mood, e)} onPointerLeave={untouch} onFocus={(e) => touch(r.say, r.mood, e)} onBlur={untouch}>
            <span className="row-face">
              <Face mood={r.mood} size={44} />
            </span>
            <span className="row-copy">
              <b>{r.t}</b>
              <small>{r.s}</small>
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        ))}
        {view === 'coming' && (
          <a className="row-card" href="#fork" data-req="HOME-08" onPointerEnter={(e) => touch('Semester ends soon. Choose how both journeys share the week.', 'asking', e)} onPointerLeave={untouch}>
            <span className="row-face">
              <Face mood="asking" size={44} />
            </span>
            <span className="row-copy">
              <b>{SEM_END - log.today > 0 ? `Checkpoint in ${SEM_END - log.today} days` : 'Checkpoint today'}</b>
              <small>End of Sem 5: choose how your journeys share the week</small>
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        )}
      </section>
      )}

      {mvp && view === 'deck' && <DailyDeck />}
      {mvp && view === 'todos' && <TodoList />}
      {mvp && view === 'packs' && <PackShelf />}
      {mvp && view === 'week' && <Reckoning />}
      {(view === 'all' || view === '') && (
      <section className="h-centre">
        {back ? (
          <Comeback />
        ) : door && doorCard ? (
          <FirstQuestion card={doorCard} onDone={() => setDoor(false)} />
        ) : mvp && dayDone(minutes) ? (
          <StopDay minutes={minutes} />
        ) : calendarSlot ? (
          <CalendarStep phase={phase} />
        ) : (
        <>
        {mvp && view === '' && <Continuity comeback={comeback.on} />}
        <div key={now.id} ref={reveal} className={cx('h-say t-stagger', { 'mv-swap': mvp })}>
          <Develop id={`today-${now.id}`}>
            <h1 className="t-stagger-line t-stagger-line--1">{now.title}</h1>
          </Develop>
        </div>
        <p key={mvp ? `${now.id}-words` : undefined} className={cx('h-words', { 'mv-swap': mvp })}>
          <Stream key={said} text={said} />
        </p>
        {mvp && chosen && <WhyThis rule={`${RULE_WORD[chosen.why]}${phase === 'sprint' ? ` (${PHASE_WORD[phase]})` : ''}`} />}
        {mvp ? (
          <TimeChips
            minutes={minutes}
            onChange={(m) => {
              setMinutes(m)
              setOther(null)
              setOffering(false)
            }}
          />
        ) : (
          <Tabs label="How long have you got?" options={options} value={picked} quiet onChange={pick} />
        )}
        <StartButton href={startHref}>
          <SwapText text={now.cta} />
          <span className="t-learn-chevron">
            <svg width="22" height="22" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
              <path className="t-learn-arm t-learn-arm-top" d="M6 4L10 8" />
              <path className="t-learn-arm t-learn-arm-bot" d="M10 8L6 12" />
            </svg>
          </span>
        </StartButton>
        {mvp && (
          <div className="mv-else" data-req="HOME-01">
            {offering ? (
              alternatives.length ? (
                alternatives.map((o) => (
                  <button
                    key={o.id}
                    className="mv-else-opt fade-up"
                    onClick={() => {
                      setOther(ranked.indexOf(o))
                      setOffering(false)
                      rest(MOOD_OF[o.why])
                    }}
                  >
                    <b>{wordsFor(o).title}</b>
                    <small>{RULE_WORD[o.why]}</small>
                  </button>
                ))
              ) : (
                <EmptyState scene="clear" size="inline">Nothing else fits {minutes} minutes. Pick a longer slot for a new card.</EmptyState>
              )
            ) : (
              <>
              {extra && (
                <a className="mv-else-btn mv-addon" href={boardHref(extra.id)}>
                  + Start {extra.t}
                </a>
              )}
              <button className="mv-else-btn" onClick={() => setOffering(true)}>
                {other === null ? 'Something else' : 'Show me other options'}
              </button>
              {!weather.on && <Weather minutes={minutes} setMinutes={setMinutes} />}
              </>
            )}
            {weather.on && <Weather minutes={minutes} setMinutes={setMinutes} />}
            {other !== null && !offering && (
              <button className="mv-else-btn" onClick={() => setOther(null)}>
                Back to my step
              </button>
            )}
          </div>
        )}
        </>
        )}

        {view === '' && !back && !(door && doorCard) && !dayDone(minutes) && <WeekBar small={comeback.on} />}

        {!mvp && (
        <div className="h-ask">
          <div className="h-bar">
            <button className="h-field" onClick={() => askProfessor()} onPointerEnter={() => feel('listening')}>
              <span>Ask me anything, or show me a problem</span>
              <kbd>/</kbd>
            </button>
            <button className="h-tool" aria-label="Snap a photo" data-tip="Snap the board" onClick={() => askProfessor()}>
              <Icon name="snap" bold size={22} />
            </button>
            <button className="h-tool talk" aria-label="Talk to your professor" data-tip="Just talk" onClick={() => askProfessor({ talk: true })} onPointerEnter={() => feel('listening')}>
              <Icon name="mic" bold size={22} />
            </button>
          </div>
          <div className="h-chips">
            {p.chips.map((c) => (
              <button key={c} onClick={() => askProfessor({ draft: c })}>
                {c}
              </button>
            ))}
          </div>
        </div>
        )}
      </section>
      )}

      {(view === 'all' || view === 'cards') && (
      <section className="h-side h-cards" aria-label="Your cards">
        {view === 'all' ? (
          <h2>
            Your cards <small>{proven()} proven</small>
          </h2>
        ) : (
          <p className="mv-sub-note">
            {proven()} proven{mvp && view === 'cards' ? '. A card counts as proven after two clean passes, one of them fresh and done alone.' : ''}
          </p>
        )}
        <CardStack cards={deck} scale={mvp && view === 'cards' ? 0.7 : 1} face={(card, big) => <SkillCard skill={card} big={big} />} takeover={mvp ? (card, el, rot) => openSkill(el, card, rot) : undefined} />

        {mvp && view === 'cards' ? (
          <CardsCollection />
        ) : mvp ? (
          /* HOME-05: one ring per open journey; the one you lead with comes first. */
          (exploring() ? ([p.id, p.id === 'sde' ? 'pm' : 'sde'] as const) : ([p.id] as const)).map((id, i) => (
            <a key={id} className="row-card h-goal mv-ring" href="#map" data-req="HOME-05">
              <svg className="h-ring" viewBox="0 0 44 44" aria-hidden="true">
                <circle cx="22" cy="22" r="18" />
                <circle className="v" pathLength="1" cx="22" cy="22" r="18" style={{ strokeDasharray: `${readinessOf(id) / 100} 1` } as CSSProperties} />
              </svg>
              <span className="row-copy">
                <b>
                  {JOURNEY_NAME[id]}, {readinessOf(id)}%
                </b>
                <small>{i === 0 ? `In focus · ${toGo()} skills to go` : 'Also open · switch on Plan'}</small>
              </span>
              <Icon name="chev" size={18} className="row-go" />
            </a>
          ))
        ) : (
        <a className="row-card h-goal" href="#map">
          <svg className="h-ring" viewBox="0 0 44 44" aria-hidden="true">
            <circle cx="22" cy="22" r="18" />
            <circle className="v" pathLength="1" cx="22" cy="22" r="18" style={{ strokeDasharray: `${ready / 100} 1` } as CSSProperties} />
          </svg>
          <span className="row-copy">
            <b>
              {goalName()}, {ready}%
            </b>
            <small>{toGo()} skills to go</small>
          </span>
          <Icon name="chev" size={18} className="row-go" />
        </a>
        )}
        {unlock && !(mvp && view === 'cards') && (
          <a className="row-card h-power" href="#map">
            <span className="h-bolt">
              <Icon name="bolt" bold size={20} />
            </span>
            <span className="row-copy">
              <b>
                {journey.points} to spend<i>×{multiplier()} streak</i>
              </b>
              {journey.points >= (unlock.price ?? 0) ? <small>You can open {unlock.t} now</small> : <small>{(unlock.price ?? 0) - journey.points} more to open {unlock.t}</small>}
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
        )}
      </section>
      )}
    </main>
  )
}

/**
 * The day's one action, as a state sequence (after withAnimationUI's sync button, saved on marked.dev):
 * press, and the pill pulls in to a short bar that fills with Allo dots like type being set, then closes to a
 * round badge with a check, then the lesson opens. About 0.9 s from press to page. Reduced motion goes straight there.
 */
/** The Start handoff: the sky's glyph ramp (Sky.tsx) as one wave across the pill. */
const RAMP = ' .·:-=+*#%'
const WAVE_CELLS = 18
const WAVE_STEP = 14 // ms between cells: the crest crosses the pill in about 250 ms
const WAVE_CELL = 130 // ms the crest spends on one cell
const WAVE_MS = WAVE_CELLS * WAVE_STEP + WAVE_CELL
function StartButton({ href, children }: { href: string; children: ReactNode }) {
  const el = useRef<HTMLAnchorElement>(null)
  const wave = useRef<HTMLSpanElement>(null)
  const [state, setState] = useState<'idle' | 'go'>('idle')
  const go = (e: MouseEvent<HTMLAnchorElement>) => {
    if (state !== 'idle' || e.metaKey || e.ctrlKey || e.shiftKey || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    e.preventDefault()
    setState('go')
    // One pass of the sky's glyph ramp across the pill, left to right, then the lesson opens.
    const t0 = performance.now()
    const frame = (now: number) => {
      const t = now - t0
      const cells = wave.current?.children
      if (cells) {
        for (let i = 0; i < cells.length; i++) {
          const x = (t - i * WAVE_STEP) / WAVE_CELL // 0..1 while the crest passes this cell
          const d = x <= 0 || x >= 1 ? 0 : Math.sin(Math.PI * x)
          const c = cells[i]
          if (c) c.textContent = RAMP[Math.round(d * (RAMP.length - 1))] ?? ' '
        }
      }
      if (t < WAVE_MS) requestAnimationFrame(frame)
      else location.hash = href.replace(/^#/, '')
    }
    requestAnimationFrame(frame)
  }
  return (
    <a ref={el} href={href} className="pill accent go t-learn seq" data-state={state} aria-busy={state !== 'idle'} onPointerEnter={() => feel('right')} onClick={go}>
      {children}
      <span ref={wave} className="seq-wave" aria-hidden="true">
        {Array.from({ length: WAVE_CELLS }, (_, i) => <i key={i}> </i>)}
      </span>
    </a>
  )
}

/** HOME-09 on /mvp: the rule that picked the step, one tap away instead of a second paragraph under Plux's own words
 * (R2, a reason said once). Hover or focus shows it; a click pins it. The sentence is always in the accessible name. */
function WhyThis({ rule }: { rule: string }) {
  const [pinned, setPinned] = useState(false)
  return (
    <p className={cx('mv-rule', { pinned })} data-req="HOME-09">
      <button type="button" className="mv-rule-btn" aria-expanded={pinned} aria-describedby="mv-rule-text" onClick={() => setPinned((v) => !v)}>
        Why this one?
      </button>
      <span id="mv-rule-text" className="mv-rule-text" role="note">
        {rule}
      </span>
    </p>
  )
}
