'use client'
/**
 * Arena's parts (PRD v2 §3.3 M4 to M9, §3.4 VOX, §3.14; R-105, R-107; 03b line 98; 04 "graded 3 times").
 * Pure components: every state is a prop, so the Studio lab can show them all at once. Copy is sample copy.
 */
import { GlassSwap } from '@/base/glass/glass-layer'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { EmptyState } from '@/base/motion/EmptyState'
import type { CSSProperties, ReactNode } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { Flag, Keys, Mic, MicOff, Stop, usePageHidden } from './glyphs'
import './arena-notebook.css'

/* ---------- Scenario card ---------- */

export type Role = { glyph: string; /** a Plux icon drawn in place of the letter (icons.yaml: no letters inside icons) */ icon?: string; kind?: 'interviewer' | 'investor' | 'prof'; title: string; who: string }
export type ScenarioState = 'offered' | 'not-offered' | 'text-only'

/** `primary` makes Start the paper button; a page with several cards sets it on one at most (one key per view). */
export function ScenarioCard({ role, brief, chips, state = 'offered', primary = true, cap = true, foot, onStart }: { role: Role; brief: string; chips: string[]; state?: ScenarioState; primary?: boolean; cap?: boolean; foot?: string; onStart?: () => void }) {
  const off = state === 'not-offered'
  return (
    <article className={cx('an an-scenario an-raised', { 'is-off': off })} aria-label={role.title}>
      <div className="an-scenario-top">
        <span className={cx('an-role', role.kind && `is-${role.kind}`)} aria-hidden="true">
          {role.icon ? <Icon name={role.icon} size={22} /> : role.glyph}
        </span>
        <div>
          <h3>{role.title}</h3>
          <span className="an-meta">{role.who}</span>
        </div>
      </div>
      <p>{brief}</p>
      <div className="an-scenario-chips">
        {chips.map((c) => (
          <span key={c} className="an-chip">
            {c}
          </span>
        ))}
        {state === 'text-only' && (
          <span className="an-chip">
            <Keys /> Text, no mic
          </span>
        )}
        {cap && <span className="an-chip is-cap">Practice only</span>}
      </div>
      <div className="an-scenario-foot">
        {off ? (
          <>
            <span className="an-meta">Not in your picks</span>
            <button type="button" className="pill small" onClick={onStart}>
              Try it anyway
            </button>
          </>
        ) : (
          <>
            <span className="an-meta">{foot ?? (state === 'text-only' ? 'You type, it reads' : 'Voice, or type any time')}</span>
            <button type="button" className={cx('pill small', { accent: primary })} onClick={onStart}>
              Start
            </button>
          </>
        )}
      </div>
    </article>
  )
}

/* ---------- Timer (three readings: digits · ring · bar) ---------- */

export type TimerStyle = 'digits' | 'ring' | 'bar'
export type TimerZone = 'calm' | 'minute' | 'ten' | 'paused' | 'over'

export function zoneOf(left: number, paused = false): TimerZone {
  if (left <= 0) return 'over'
  if (paused) return 'paused'
  if (left <= 10) return 'ten'
  if (left <= 60) return 'minute'
  return 'calm'
}

export const clock = (s: number) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.max(0, Math.ceil(s) % 60)).padStart(2, '0')}`

const SAY: Record<TimerZone, (left: number) => string> = {
  calm: () => 'Time left',
  minute: () => 'Last minute',
  ten: () => 'Wrap up',
  paused: () => 'Paused',
  over: () => 'Time’s up'
}

export function Timer({ left, total, look = 'digits', paused = false }: { left: number; total: number; look?: TimerStyle; paused?: boolean }) {
  const zone = zoneOf(left, paused)
  const share = Math.max(0, Math.min(1, left / total))
  const say = SAY[zone](left)
  /* The live region speaks only at the thresholds, never every second. */
  const label = `${clock(left)} left. ${say}`
  if (look === 'ring') {
    const c = 2 * Math.PI * 27
    return (
      <div className="an an-timer is-ring" data-zone={zone} role="timer" aria-label={label}>
        <span className="an-ring">
          <svg viewBox="0 0 64 64" aria-hidden="true">
            <circle className="an-ring-track" cx="32" cy="32" r="27" />
            <circle className="an-ring-fill" cx="32" cy="32" r="27" strokeDasharray={c} strokeDashoffset={c * (1 - share)} />
          </svg>
          <b><RollingNumber value={clock(left)} /></b>
        </span>
        <span className="an-timer-say" aria-live="polite"><GlassSwap>{say}</GlassSwap></span>
      </div>
    )
  }
  if (look === 'bar') {
    return (
      <div className="an an-timer is-bar" data-zone={zone} role="timer" aria-label={label}>
        <span className="an-timer-say" aria-live="polite"><GlassSwap>{say}</GlassSwap></span>
        <span className="an-timer-face"><RollingNumber value={clock(left)} /></span>
        <span className="an-bar an-sunk" aria-hidden="true">
          <i style={{ scale: `${share} 1` }} />
        </span>
      </div>
    )
  }
  return (
    <div className="an an-timer is-digits" data-zone={zone} role="timer" aria-label={label}>
      <span className="an-timer-face an-sunk"><RollingNumber value={clock(left)} /></span>
      <span className="an-timer-say" aria-live="polite"><GlassSwap>{say}</GlassSwap></span>
    </div>
  )
}

/** The turn cap for a role play (R-255: 12 turns or 15 minutes). */
export function TurnCount({ used, cap = 12 }: { used: number; cap?: number }) {
  return (
    <span className="an an-level-word" aria-label={`Turn ${used} of ${cap}`}>
      <span className="an-turns" aria-hidden="true">
        {Array.from({ length: cap }, (_, i) => (
          <i key={i} className={cx({ on: i < used })} style={{ '--i': i } as CSSProperties} />
        ))}
      </span>
      Turn {used} of {cap}
    </span>
  )
}

/* ---------- Talk control ---------- */

export type TalkMode = 'push' | 'free'
export type TalkState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'interrupted' | 'failed'

const TALK: Record<TalkState, { b: string; s: (m: TalkMode) => ReactNode }> = {
  idle: { b: 'Hold to talk', s: (m) => (m === 'push' ? <>Or hold <kbd className="ui-kbd">Space</kbd></> : 'Hands-free is off') },
  listening: { b: 'Listening', s: (m) => (m === 'push' ? 'Let go when you’re done' : 'Pause to hand over') },
  thinking: { b: 'Thinking', s: () => 'About your answer' },
  speaking: { b: 'Speaking', s: (m) => (m === 'free' ? 'Talk over it to cut in' : 'Hold to cut in') },
  interrupted: { b: 'You cut in', s: () => 'It stopped. Your turn' },
  failed: { b: 'Mic is off', s: () => 'Type your answer instead' }
}

/** `them` names who is speaking in the speaking state (the role Plux plays). */
export function TalkControl({ mode = 'push', state = 'idle', still, them = 'Interviewer', onPress }: { mode?: TalkMode; state?: TalkState; still?: boolean; them?: string; onPress?: (down: boolean) => void }) {
  const t = TALK[state]
  const live = state === 'listening' || state === 'speaking'
  /* The level is the part's one loop: it holds still while the tab is hidden (and under reduced motion, in CSS). */
  const hidden = usePageHidden()
  return (
    <div className="an an-talk an-raised" data-state={state} data-mode={mode} data-still={still || undefined} data-hidden={hidden || undefined}>
      {state === 'failed' ? (
        <>
          <span className="an-talk-key" aria-hidden="true">
            <MicOff />
          </span>
          <div className="an-talk-type">
            <input className="ui-input" aria-label="Your answer" placeholder="Type your answer" />
            <button type="button" className="pill small accent">
              Send
            </button>
          </div>
        </>
      ) : (
        <>
          <button
            type="button"
            className="an-talk-key"
            aria-label={state === 'listening' ? 'Stop talking' : 'Hold to talk'}
            aria-pressed={state === 'listening'}
            onPointerDown={() => onPress?.(true)}
            onPointerUp={() => onPress?.(false)}
            onPointerLeave={() => state === 'listening' && onPress?.(false)}
            onKeyDown={(e) => {
              if (e.key !== ' ' || e.repeat) return
              e.preventDefault()
              onPress?.(true)
            }}
            onKeyUp={(e) => {
              if (e.key !== ' ') return
              e.preventDefault()
              onPress?.(false)
            }}
          >
            {state === 'listening' || state === 'interrupted' ? <Stop /> : state === 'speaking' || state === 'thinking' ? <MascotIcon size={22} /> : <Mic />}
          </button>
          <div className="an-talk-body" aria-live="polite">
            <b>{state === 'speaking' ? them : t.b}</b>
            <small>{t.s(mode)}</small>
          </div>
          {state === 'thinking' ? (
            <span className="an-dots" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
          ) : live ? (
            <span className="an-level" aria-hidden="true">
              {Array.from({ length: 7 }, (_, i) => (
                <i key={i} />
              ))}
            </span>
          ) : null}
        </>
      )}
    </div>
  )
}

/* ---------- Live transcript ---------- */

export type Turn = { who: 'them' | 'you'; name?: string; text: string; at: string; partial?: boolean; cut?: boolean; reflex?: boolean }

export function Transcript({ turns, them = 'Interviewer' }: { turns: Turn[]; them?: string }) {
  return (
    <ol className="an an-transcript" aria-label="Transcript" aria-live="polite">
      {turns.map((t, i) => (
        <li key={i} className={cx('an-turn', `is-${t.who}`, { 'is-partial': t.partial, 'is-reflex': t.reflex })}>
          <span className="an-turn-mark" aria-hidden="true">
            {t.who === 'them' ? <MascotIcon size={18} className="an-plux" /> : <i className="an-you" />}
          </span>
          <span className="an-turn-who">{t.who === 'them' ? (t.name ?? them) : 'You'}</span>
          <time>{t.at}</time>
          <p>
            {t.text}
            {t.cut && <span className="an-cut">cut off here</span>}
          </p>
        </li>
      ))}
    </ol>
  )
}

/* ---------- Plux in and out of character ---------- */

export type CharacterState = 'step-out' | 'in' | 'back'

/** `as` names the part Plux plays, in the step-out line ("your interviewer", "an investor"). */
export function Character({ state, role, mins = 15, as = 'your interviewer', onReady }: { state: CharacterState; role: Role; mins?: number; as?: string; onReady?: () => void }) {
  if (state === 'in') {
    return (
      <span className="an an-role-badge an-quiet" aria-label={`Plux, playing ${role.title}`}>
        <span className={cx('an-role', role.kind && `is-${role.kind}`)} aria-hidden="true">
          {role.icon ? <Icon name={role.icon} size={22} /> : role.glyph}
        </span>
        {role.title}
        <small>Plux, in character</small>
      </span>
    )
  }
  return (
    <div className="an an-stepout an-raised">
      <MascotIcon size={34} className="an-plux" />
      <p>{state === 'step-out' ? `For ${mins} minutes I’m ${as}, and I won’t be nice.` : 'Back to me. Your report is below.'}</p>
      {state === 'step-out' && (
        <button type="button" className="pill small accent" onClick={onReady}>
          I’m ready
        </button>
      )}
    </div>
  )
}

/* ---------- Rubric report ---------- */

export type Criterion = { name: string; grades: (number | null)[]; quote: string; why: string }
export const LEVELS = ['Missing', 'Thin', 'Solid', 'Strong'] as const

/** Three gradings count when they agree: all within one level of each other (04 §4, "agreement rule"). */
export function agreement(grades: (number | null)[]): 'pending' | 'agree' | 'split' {
  if (grades.some((g) => g == null)) return 'pending'
  const g = grades as number[]
  return Math.max(...g) - Math.min(...g) <= 1 ? 'agree' : 'split'
}

const median = (g: number[]) => [...g].sort((a, b) => a - b)[Math.floor(g.length / 2)] ?? 0

export function CriterionCard({ c }: { c: Criterion }) {
  const a = agreement(c.grades)
  const done = c.grades.filter((g) => g != null) as number[]
  const level = a === 'agree' ? median(done) : null
  return (
    <article className={cx('an-crit', a === 'split' ? 'is-split' : 'an-raised', { 'is-pending': a === 'pending' })} aria-label={c.name}>
      <div className="an-crit-top">
        <b>{c.name}</b>
        <span className="an-level-word">
          <span className="an-pips" aria-hidden="true">
            {[1, 2, 3, 4].map((n) => (
              <i key={n} className={cx({ on: level != null && n <= level })} style={{ '--i': n - 1 } as CSSProperties} />
            ))}
          </span>
          {a === 'pending' ? 'Grading' : a === 'split' || level == null ? 'No score' : `${LEVELS[level - 1]} ${level}/4`}
        </span>
      </div>
      <blockquote>{c.quote}</blockquote>
      <p className="an-crit-why">{c.why}</p>
      <div className="an-gradings">
        <span aria-hidden="true">
          {c.grades.map((g, i) => (
            <i key={i} className={cx({ 'is-wait': g == null, 'is-off': a === 'split' && g != null && Math.abs(g - median(done)) > 1 })}>
              {g ?? '·'}
            </i>
          ))}
        </span>
        {a === 'pending' && `Graded ${done.length} of 3`}
        {a === 'agree' && 'Graded 3 times, agreed'}
        {a === 'split' && 'Gradings split, not counted'}
      </div>
    </article>
  )
}

export function RubricReport({ title, criteria, onPractise }: { title: string; criteria: Criterion[]; onPractise?: () => void }) {
  const states = criteria.map((c) => agreement(c.grades))
  const pending = states.filter((s) => s === 'pending').length
  const agreed = states.filter((s) => s === 'agree').length
  /* The one action names its target: the lowest agreed score (a split criterion has no score to practise against). */
  const weakest = criteria.filter((c) => agreement(c.grades) === 'agree').sort((x, y) => median(x.grades as number[]) - median(y.grades as number[]))[0]
  return (
    <section className="an an-report an-raised" aria-label={title}>
      <header className="an-report-head">
        <div>
          <p className="an-eyebrow">Report</p>
          <h3>{title}</h3>
          <p>{pending ? `Grading ${criteria.length - pending} of ${criteria.length} criteria, 3 times each` : `${agreed} of ${criteria.length} scored, each graded 3 times`}</p>
        </div>
        <span className="an-chip is-cap">Practice score</span>
      </header>
      <div className="an-crit-grid">
        {criteria.map((c) => (
          <CriterionCard key={c.name} c={c} />
        ))}
      </div>
      <footer className="an-report-foot">
        <span className="an-meta">Counts as practice, capped, never proof alone</span>
        <button type="button" className="pill small accent" disabled={pending > 0} onClick={onPractise}>
          {weakest ? `Practise ${weakest.name.toLowerCase()}` : 'Practise again'}
        </button>
      </footer>
    </section>
  )
}

/* ---------- Past results ---------- */

export type Result = { title: string; when: string; state: 'done' | 'grading' | 'split'; agreed?: string; level?: number }

export function PastResults({ results, onOpen }: { results: Result[]; onOpen?: (r: Result) => void }) {
  if (!results.length) {
    return (
      <EmptyState scene="results" title="No results yet">
        Your first mock lands here with its feedback.
      </EmptyState>
    )
  }
  return (
    <div className="an an-results">
      {results.map((r) => (
        <button key={r.title + r.when} type="button" className={cx('an-ticket', r.state === 'done' ? 'an-raised' : 'is-quiet')} onClick={() => onOpen?.(r)}>
          <span className="an-meta">{r.when}</span>
          <b>{r.title}</b>
          <span className="an-ticket-foot">
            {r.state === 'done' && (
              <span className="an-level-word">
                <span className="an-pips" aria-hidden="true">
                  {[1, 2, 3, 4].map((n) => (
                    <i key={n} className={cx({ on: n <= (r.level ?? 0) })} style={{ '--i': n - 1 } as CSSProperties} />
                  ))}
                </span>
                {r.agreed}
              </span>
            )}
            {r.state === 'grading' && (
              <span className="ui-status" data-state="working">
                Grading, 2 of 3
              </span>
            )}
            {r.state === 'split' && (
              <span className="an-meta">Split, not counted</span>
            )}
          </span>
        </button>
      ))}
    </div>
  )
}

/* ---------- Mock flag (NB-04): flag quietly, save later ---------- */

export function MockFlag({ flagged, onToggle }: { flagged: boolean; onToggle?: () => void }) {
  return (
    <button type="button" className="an an-flag" aria-pressed={flagged} onClick={onToggle}>
      <Flag />
      {flagged ? 'Flagged' : 'Flag'}
    </button>
  )
}

/* ---------- Save on the results screen (NB-04): only flagged and wrong answers, only after the mock ---------- */

export function SaveMistake({ q, saved, onSave }: { q: string; saved: boolean; onSave?: () => void }) {
  return (
    <div className="an an-save an-quiet">
      <p>{q}</p>
      {saved ? (
        <span className="ui-status" data-state="done" role="status">
          Saved to notebook
        </span>
      ) : (
        <button type="button" className="pill small" onClick={onSave}>
          Save
        </button>
      )}
    </div>
  )
}
