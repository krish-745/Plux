/**
 * Today riff v2, inside the real /mvp shell (src/base/App.tsx's mvp branch): the TopBar (places with their hover tiles,
 * the exam flag, the streak, points, and the prompt bar with its veil), the agent sidebar (Surface + AgentLayer), the
 * pack and open-card layers, the glass pills and the toaster. Only the page is new.
 *
 * The page follows the lead's sketch: a hero (the deck as agentiquette.dev's wheel of plain cards, Plux overlapping
 * its top with the cards cut back round it, and the step with its minutes under them), then three columns: Waiting on you,
 * This week (the proof object), and Packs as chest slots. The opening is agentiquette's, number for number (stage.ts).
 * The dev bar switches the day (?sc=normal|comeback|slammed|exam) and replays the opening.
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
import './today.css'
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import Sky from '@/base/Sky'
import Icon from '@/base/Icon'
import TopBar from '@/base/TopBar'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { GlassPills, Toaster } from '@/base/glass'
import { useDials } from '@/base/dials'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import type { MoodId } from '@/base/moods'
import Wheel, { type WheelItem } from './Wheel'
import Plux from './Plux'
import Play from './Play'
import Packs from './Packs'
import DayList from './List'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Waiting, Week } from './Rows'
import { KIND, SCENARIOS, WEEK_CARDS, type Kind, type Scenario } from './data'
import { byTopic } from './live'
import { PackLayers, SET, cardOf, topicFamily, type FamilyKey, type SetCard, type TaskKind } from '@/base/cards'
import { findSkill, persona } from '@/base/journey'
import { act, applyLive, cardDone, dayDone, dealt, liveOn, stepNone, stepOf, today } from './state'
import { loadToday } from './api'
import OfflineNotice from '@/api/OfflineNotice'
import LoadError from '@/api/LoadError'
import LiveWait from '@/base/LiveWait'
import { strictLive } from '@/api/client'
import { onPlanChanged } from '@/api/planChanged'
import { hideUnbuilt } from '@/base/demoFlags'
import { useDevScenarios } from '../../../../app/devTools'
import { AGENT_AT, hurry, onReady, restart, stage } from './stage'
import { placeSeen } from '@/base/placeNav'
import { useSnap } from './snap'

/** The wheel's cards, the one at the top first: the step (the warm-up on a comeback), then the deck in its order. */
/** The skill a card names ("Graphs, for CS 210", "CS 201: Search trees"), as its card in the set, so its creature can show. */
function skillIn(title: string, topic?: string): SetCard | undefined {
  /* live: the topic's own card from /model, or none. The sample persona's skills never stand in for a real student's. */
  if (liveOn(today)) { const id = topic ? today.live.cards?.[topic] : undefined; return id ? SET.find((k) => k.id === id) : undefined }
  const known = topic ? findSkill(topic) : undefined
  if (known) return cardOf(known)
  const t = title.toLowerCase()
  const all = persona().branches.flatMap((b) => [...b.skills, b.more])
  const s = all.find((k) => t.startsWith(k.t.toLowerCase()) || t.includes(`: ${k.t.toLowerCase()}`))
  return s ? cardOf(s) : undefined
}
/** A live topic's subject (its skill card's family, else its course's), so card-less faces differ by subject. */
function familyIn(title: string, topic?: string): FamilyKey | undefined {
  if (!liveOn(today)) return undefined
  return topicFamily({ card: topic ? today.live.cards?.[topic] : undefined, topic, name: title }, today.live.courses)
}
/** A saved mistake is a recall card that opens on the student's own wrong answer (03:287). */
const kindOf = (c: { id: string; kind: Kind; line?: string }): TaskKind => (c.kind === 'recall' && (c.id.endsWith('-mis') || c.line?.startsWith('You missed')) ? 'mistake' : c.kind)

export function wheelItems(): WheelItem[] {
  const s = today
  const st = stepOf(s)
  const step: WheelItem = { id: 'step', word: KIND.step.word, title: st.title, kind: 'step', skill: skillIn(st.title, st.topic), family: familyIn(st.title, st.topic), done: s.stepDone || stepNone(s) }
  /* two questions on one topic are one face ("2 questions"): it stands for the picked one, else the next open one, so
     the play order inside stays as dealt */
  const cards = byTopic(dealt(s), s.sel, (id) => cardDone(s, id)).map(({ card: c, all: g }) => {
    return { id: c.id, word: KIND[c.kind].word, title: c.title, kind: kindOf(c), skill: skillIn(c.title, c.topic), family: familyIn(c.title, c.topic), done: g.every((x) => cardDone(s, x.id)), optional: g.every((x) => x.optional), count: g.length }
  })
  const day = s.scenario === 'comeback' ? [cards[0]!, step, ...cards.slice(1)] : [step, ...cards]
  /* round the loop: today (its first card on top), the weekend ahead, then Monday to Thursday behind you, so Sunday
     meets Monday at the seam. Back after nine days, the days behind you were missed, not proven. */
  const week = (w: (typeof WEEK_CARDS)[number], when: WheelItem['when']): WheelItem =>
    ({ id: w.id, word: KIND[w.kind].word, title: w.title, kind: w.kind, skill: skillIn(w.title, w.topic), family: w.kind === 'warm' ? undefined : familyIn(w.title, w.topic), done: when === 'past', when, day: w.day, days: w.days })
  /* live: this week's other days from the planner (a day with nothing is a Free card); the days behind you are "planned",
     because the plan doesn't say which of them were kept. The sample keeps its own Friday evening. */
  const on = liveOn(s) && s.live.week.on
  const ahead = on ? s.live.week.ahead.map((w) => week(w, 'planned'))
    : WEEK_CARDS.filter((w) => w.day === 'Sat' || w.day === 'Sun').map((w) => week(w, 'coming'))
  const behind = on ? s.live.week.behind.map((w) => week(w, 'planned'))
    : WEEK_CARDS.filter((w) => w.day !== 'Sat' && w.day !== 'Sun').map((w) => week(w, s.scenario === 'comeback' ? 'missed' : 'past'))
  return [...day, ...ahead, ...behind]
}

/** Plux's resting face follows the day. */
function restMood(): MoodId {
  const last = today.deck[today.sel]
  if (today.started) return 'looking'
  if (dayDone(today)) return 'proven'
  if (last === 'right') return 'right'
  if (last === 'wrong') return 'almost'
  return 'rest'
}

/** agentiquette's Arrive: a rise-in at a fixed point on the stage clock, hurried with the rest. */
function Arrive({ at, children, className }: { at: number; children: ReactNode; className?: string }) {
  return <div className={cx('td-arrive', className)} style={{ '--d': `${stage.played ? 0 : at}ms` } as CSSProperties}>{children}</div>
}
const arrive = (i: number) => AGENT_AT - 200 + (i + 1) * 90

function useUrl() {
  const q = typeof location === 'undefined' ? new URLSearchParams() : new URLSearchParams(location.search)
  const set = (k: string, v: string) => {
    const u = new URL(location.href)
    u.searchParams.set(k, v)
    history.replaceState(null, '', u)
  }
  return { sc: q.get('sc') as Scenario | null, setSc: (s: Scenario) => (act.scenario(s), set('sc', s)) }
}

/** Wheel or list: the student's pick, remembered on this browser; ?view=list|wheel opens one directly. */
type View = 'wheel' | 'list'
function useView() {
  const [view, setView] = useState<View>(() => {
    const q = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('view')
    if (q === 'list' || q === 'wheel') return q
    try { return localStorage.getItem('funda.today.view') === 'list' ? 'list' : 'wheel' } catch { return 'wheel' }
  })
  const pick = (v: View) => {
    setView(v)
    try { localStorage.setItem('funda.today.view', v) } catch { /* private window: the pick lasts this visit */ }
  }
  return [view, pick] as const
}

function Page({ run }: { run: number }) {
  useTrack(today)
  const [view, setView] = useView()
  const [spinAt, setSpinAt] = useState({ at: -1e9, k: 1 })
  const cols = useRef<HTMLDivElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useSnap(cols, run)
  /* the arrivals wait, paused, for the opening's clock (stage.ts: it starts once the page is warm) */
  const [ready, setReady] = useState(stage.ready)
  useEffect(() => {
    setReady(stage.ready)
    return onReady(() => setReady(true))
  }, [run])
  return (
    <main key={run} className="td-page" data-ready={ready || stage.played ? '' : undefined}>
      <div ref={body} className="td-body-wrap">
        <SegmentedControl className="ui-seg td-view" aria-label="Show today as" value={view} onValueChange={(v) => v && setView(v as View)}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          <SegmentedControlItem value="wheel" className="ui-seg-item">Cards</SegmentedControlItem>
          <SegmentedControlItem value="list" className="ui-seg-item">List</SegmentedControlItem>
        </SegmentedControl>
        {view === 'wheel' ? (
          <section className="td-hero" aria-label="Today’s deck">
            <Wheel items={wheelItems()} sel={today.sel} onPick={act.pick} spinAt={spinAt} />
            <Plux rest={restMood()} onSpin={(k) => setSpinAt({ at: performance.now(), k })} />
            <Arrive at={arrive(0)} className="td-hero-play"><Play /></Arrive>
          </section>
        ) : (
          <section className="td-hero td-hero-list" aria-label="Today’s plan">
            <DayList><div className="td-hero-play td-plan-play"><Play /></div></DayList>
          </section>
        )}
        <div ref={cols} className="td-cols">
          <Arrive at={arrive(1)}><Waiting /></Arrive>
          <Arrive at={arrive(2)}><Week /></Arrive>
          <Arrive at={arrive(3)}><Packs /></Arrive>
        </div>
      </div>
    </main>
  )
}

export default function Today() {
  useTrack(today, mvpDials)
  const url = useUrl()
  const scenarios = useDevScenarios()
  const [run, setRun] = useState(0)
  const first = useRef(true)
  if (first.current) {
    first.current = false
    if (url.sc) act.scenario(url.sc)
    restart()
    /* back on Today after visiting elsewhere: no opening, the deck is simply there (placeNav.ts) */
    if (placeSeen('today')) stage.played = true
  }
  useDials(true)
  const [tries, setTries] = useState(0)
  useEffect(() => {
    let alive = true
    /* strict live mode: loadToday rejects (api/client.ts), and <LoadError> below speaks for it */
    void loadToday(today.min).then((live) => { if (!alive) return; today.live = live; applyLive(live) }).catch(() => {})
    return () => { alive = false }
  }, [tries])
  /* a change approved in the sidebar (agent/Proposal): read today again */
  useEffect(() => onPlanChanged(() => setTries((n) => n + 1)), [])
  useEffect(() => {
    const d = document.documentElement.dataset
    d.edition = 'mvp'
    d.screen = 'today'
    /* agentiquette's hurry: a scroll, a wheel, a paging key or a resize finishes the opening in 350 ms */
    const keys = new Set(['ArrowDown', 'ArrowUp', 'PageDown', 'PageUp', 'Home', 'End', ' '])
    const onKey = (e: KeyboardEvent) => keys.has(e.key) && !(e.target as HTMLElement).closest('input, textarea, select, button') && hurry()
    const onWheel = (e: WheelEvent) => !e.ctrlKey && Math.abs(e.deltaY) >= Math.abs(e.deltaX) && e.deltaY !== 0 && hurry()
    addEventListener('keydown', onKey)
    addEventListener('wheel', onWheel, { passive: true })
    addEventListener('resize', hurry)
    let t = 0
    const off = onReady(() => (t = window.setTimeout(() => (stage.played = true), 7000)))
    return () => {
      removeEventListener('keydown', onKey)
      removeEventListener('wheel', onWheel)
      removeEventListener('resize', hurry)
      clearTimeout(t)
      off?.()
    }
  }, [run])
  const waiting = strictLive() && !today.live
  const replay = () => {
    restart()
    setRun((r) => r + 1)
  }
  return (
    <Mvp.Provider value>
      {/* /mvp's own ground, exactly as App draws it on Today. */}
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={<TopBar screen="today" />} look={mvpDials.surfaceLook}>
        {/* strict live: the student's own day or nothing, never the sample's while it loads or after a failed load */}
        {waiting ? <LiveWait what="your day" /> : <Page run={run} />}
      </Surface>
      <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />
      {!waiting && <PackLayers />}
      {!waiting && <GlassPills />}
      <Toaster />
      <OfflineNotice />
      <LoadError what="your day" onRetry={() => setTries((n) => n + 1)} />
      {scenarios && !hideUnbuilt && <div className="td-dev" aria-label="Riff controls">
        {SCENARIOS.map((s) => <button key={s.id} className={cx('pill small ghosted', today.scenario === s.id && 'picked')} onClick={() => (url.setSc(s.id), replay())}>{s.word}</button>)}
        <i />
        <button className="pill small ghosted" onClick={replay}><Icon name="undo" size={14} />Replay</button>
      </div>}
    </Mvp.Provider>
  )
}
