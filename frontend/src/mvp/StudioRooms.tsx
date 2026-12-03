/**
 * Studio, a tab inside Arena (`03g` §2, R-355): each task opens with a one-line brief, the workspace in the middle, and
 * ends with the report card (STU-05). Rules and checks are in `studio.ts`; nothing here grades anything.
 *   #arena/studio/game     M21 mental maths sprint, with the ghost run and a result line to copy (R-159, R-151)
 *   #arena/studio/sheet    M16 unit economics: code recomputes every cell
 *   #arena/studio/canvas   M12 fix this screen: code measures each fix, live
 *   #arena/studio/pad      M7 answer writing: limit, shape and coverage by code; content is Practised (STU-03)
 * Talk is the Arena's existing rooms.
 */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { GlassSlider } from '@/base/glass'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { addResult } from './arena'
import { collect } from './economy'
import { record } from './evidence'
import { log } from './log'
import { notebook } from './notebook'
import { GRID, INKS, PAD_TASK, PLANTED, SHEET_INPUTS, SHEET_OUTS, SPRINT, canvasChecks, compareGhost, ghost, keepBest, padChecks, paragraphs, resultLine, sheetChecks, sprintItems, sprintScore, words, type Check, type Screen, type SheetInput, type SheetOut } from './studio'
import './studio.css'

export type Workspace = 'game' | 'sheet' | 'canvas' | 'pad'
export const WORKSPACES: { id: Workspace | 'talk'; icon: string; t: string; s: string; href: string }[] = [
  { id: 'game', icon: 'bolt', t: 'Game', s: 'Mental maths sprint: 80 in 8 minutes', href: '#arena/studio/game' },
  { id: 'sheet', icon: 'cells', t: 'Sheet', s: 'Is a customer worth it? Unit economics', href: '#arena/studio/sheet' },
  { id: 'canvas', icon: 'pen', t: 'Canvas', s: 'Fix a sign-up screen with four planted flaws', href: '#arena/studio/canvas' },
  { id: 'pad', icon: 'notes', t: 'Pad', s: 'A 150-word answer, both sides, then decide', href: '#arena/studio/pad' },
  { id: 'talk', icon: 'mic', t: 'Talk', s: 'Pitch an angel, in a role play', href: '#arena/room/pitch' }
]

/** The Studio row on Arena's home: five workspaces as objects, each one action. */
export function StudioShelf() {
  return (
    <section className="mv-sec" aria-labelledby="ar-studio" data-req="R-355">
      <div className="mv-sec-head">
        <h2 id="ar-studio">Studio</h2>
        <span className="an-meta">Make something. Code checks what it can measure</span>
      </div>
      <div className="ws-shelf">
        {WORKSPACES.map((w, i) => (
          <a key={w.id} className="ws-tile" href={w.href} style={{ '--i': i } as CSSProperties}>
            <span className="ws-tile-icon" aria-hidden="true">
              <Icon name={w.icon} size={26} />
            </span>
            <b>{w.t}</b>
            <small>{w.s}</small>
          </a>
        ))}
      </div>
    </section>
  )
}

type Bar = (p: { children?: ReactNode; leave?: string }) => ReactNode

export function StudioRoom({ ws, Bar }: { ws: string | undefined; Bar: Bar }) {
  const room = ws === 'game' ? <Game /> : ws === 'sheet' ? <Sheet /> : ws === 'canvas' ? <Canvas /> : ws === 'pad' ? <Pad /> : null
  if (!room)
    return (
      <main className="mv-room">
        <Bar />
        <div className="mv-brief an-raised">
          <h1>No workspace called “{ws}”.</h1>
          <a className="pill accent" href="#arena">
            Back to the Arena
          </a>
        </div>
      </main>
    )
  return (
    <main className={cx('mv-room ws-room', `is-${ws}`)}>
      <Bar leave="Leave the studio" />
      {room}
    </main>
  )
}

/* =====================================================================================
   The report card (STU-05): code's checks with their places, the rubric's status, one next step, Save
   ===================================================================================== */

function ReportCard({ title, checks, rubric, next, onSave, onRedo, lit, onLight, extra }: { title: string; checks: Check[]; rubric?: string; next: string; onSave: () => void; onRedo: () => void; lit?: string; onLight?: (where: string) => void; extra?: ReactNode }) {
  const [saved, setSaved] = useState(false)
  const passed = checks.filter((c) => c.pass).length
  return (
    <section className="ws-report an-raised" aria-label="Report card" data-req="STU-05">
      <header>
        <h2>{title}</h2>
        <p>
          {passed} of {checks.length} checks pass, measured by code.
        </p>
      </header>
      {extra}
      <ul className="ws-checks">
        {checks.map((c) => (
          <li key={c.id} data-pass={c.pass || undefined}>
            <button type="button" className={cx('ws-check', { on: lit === c.where })} onPointerEnter={() => onLight?.(c.where)} onPointerLeave={() => onLight?.('')} onFocus={() => onLight?.(c.where)} onBlur={() => onLight?.('')}>
              <span className="ws-mark" aria-label={c.pass ? 'Passes' : 'Fails'}>
                <Icon name={c.pass ? 'check' : 'close'} size={14} />
              </span>
              <span>{c.label}</span>
              {c.note && <small>{c.note}</small>}
            </button>
          </li>
        ))}
      </ul>
      {rubric && <p className="ws-rubric">{rubric}</p>}
      <p className="ws-next">
        <b>Next:</b> {next}
      </p>
      <div className="row">
        <button type="button" className={cx('pill', saved ? 'ghosted' : 'accent')} disabled={saved} onClick={() => (onSave(), setSaved(true))}>
          {saved ? 'Saved to your notebook' : 'Save to notebook'}
        </button>
        <button type="button" className="pill ghosted" onClick={onRedo}>
          Try it again
        </button>
      </div>
    </section>
  )
}

/** STU-05: the card saves to the Notebook as one block, and as a past result in Arena. */
function file(src: string, title: string, checks: Check[], skill: string | null, agreed: string) {
  notebook.blocks.push({ id: `ws-${src}-${Date.now()}`, kind: 'text', src: `${src}-${Date.now()}`, skill, by: 'saved', text: `${title}: ${checks.map((c) => `${c.pass ? '✓' : '✗'} ${c.label}${c.note ? ` (${c.note})` : ''}`).join('; ')}`, from: 'From the Studio · just now', fresh: true })
  addResult({ room: `studio-${src}`, title, state: 'done', agreed })
}

/* =====================================================================================
   Game: M21 sprint
   ===================================================================================== */

/** `?sprint=short` (dev) runs 10 items in a minute, so the whole loop can be seen. */
const shortRun = () => typeof location !== 'undefined' && new URLSearchParams(location.search).get('sprint') === 'short'

function Game() {
  useTrack(ghost)
  const n = shortRun() ? 10 : SPRINT.items
  const total = shortRun() ? 60 : SPRINT.secs
  const [items] = useState(() => sprintItems(log.today + 1000, n))
  const [phase, setPhase] = useState<'brief' | 'live' | 'done'>('brief')
  const [picks, setPicks] = useState<(number | null)[]>([])
  const [left, setLeft] = useState(total)
  const [copied, setCopied] = useState(false)
  const [before, setBefore] = useState<typeof ghost.best>(null)
  const at = picks.length
  const finish = (p: (number | null)[]) => {
    const now = sprintScore(items, p)
    setBefore(ghost.best)
    /* ECO-11: past your own best (never on the first run, which has no ghost to beat) */
    if (ghost.best && now.score > ghost.best.score) collect('Beat your ghost')
    keepBest(now, log.today)
    setPhase('done')
  }
  useEffect(() => {
    if (phase !== 'live') return
    const t = setInterval(() => setLeft((s) => s - 1), 1000)
    return () => clearInterval(t)
  }, [phase])
  useEffect(() => {
    if (phase === 'live' && left <= 0) finish(picks)
  })
  /* Picks also live in a ref, so two quick key presses each land on their own item. */
  const live = useRef<(number | null)[]>([])
  const pick = (v: number) => {
    if (live.current.length >= items.length) return
    const p = [...live.current, v]
    live.current = p
    setPicks(p)
    if (p.length >= items.length) finish(p)
  }
  useEffect(() => {
    if (phase !== 'live') return
    const k = (e: KeyboardEvent) => {
      const i = Number(e.key) - 1
      const it = items[live.current.length]
      if (i >= 0 && i < 4 && it) pick(it.options[i]!)
    }
    addEventListener('keydown', k)
    return () => removeEventListener('keydown', k)
  })

  if (phase === 'brief')
    return (
      <div className="mv-brief an-raised">
        <h1>Mental maths sprint</h1>
        <p className="sub">The quant written test’s opener. Speed counts, and so does not guessing.</p>
        <ul className="mv-rules">
          <li>
            <b>{n}</b> items
          </li>
          <li>
            <b>{Math.round(total / 60)}</b> {total >= 120 ? 'minutes' : 'minute'}
          </li>
          <li>
            <b>±1</b> right, wrong
          </li>
          <li>
            <b>
              <Icon name="arrow" size={22} />
            </b>
            no going back
          </li>
        </ul>
        <p className="ws-ghost-line">{ghost.best ? `Your ghost: ${ghost.best.score}, from ${ghost.best.reached} reached. You’ll see how you did against it after.` : 'No ghost yet. This run becomes the one you race.'}</p>
        <button type="button" className="pill accent" onClick={() => setPhase('live')}>
          Start the clock
        </button>
      </div>
    )

  if (phase === 'live') {
    const it = items[at]!
    return (
      <div className="ws-game" data-req="M21">
        <div className="ws-game-meta">
          <span className={cx('an-timer-face an-sunk', { low: left <= 30 })}>
            {Math.floor(Math.max(0, left) / 60)}:{String(Math.max(0, left) % 60).padStart(2, '0')}
          </span>
          <span>
            {at + 1} of {items.length}
          </span>
        </div>
        <p key={at} className="ws-sum" aria-live="polite">
          {it.a} {it.op} {it.b}
        </p>
        <div className="ws-opts">
          {it.options.map((o, i) => (
            <button key={`${at}-${o}`} type="button" className="pick short" onClick={() => pick(o)}>
              <b>{o}</b>
              <kbd>{i + 1}</kbd>
            </button>
          ))}
        </div>
        <button type="button" className="b-quiet" onClick={() => finish(picks)}>
          Stop here
        </button>
      </div>
    )
  }

  const s = sprintScore(items, picks)
  const line = resultLine(log.today + 1, items, picks, total)
  const checks: Check[] = [
    { id: 'acc', label: 'Right on 9 in 10 you answered', pass: s.reached > 0 && s.right / s.reached >= 0.9, where: 'score', note: s.reached ? `${Math.round((s.right / s.reached) * 100)}%` : 'None answered' },
    { id: 'pace', label: `Reached half the set (${Math.ceil(items.length / 2)})`, pass: s.reached >= items.length / 2, where: 'score', note: `${s.reached} reached` }
  ]
  return (
    <div className="ws-work ws-game-done">
      <ReportCard
        title="Mental maths sprint"
        checks={checks}
        next={s.wrong > s.right / 4 ? 'Slow down by a beat: a wrong answer costs as much as a right one earns.' : 'Same set length tomorrow, and try to pass your ghost.'}
        onSave={() => file('game', 'Mental maths sprint', checks, null, `Score ${s.score}`)}
        onRedo={() => location.reload()}
        extra={
          <div className="ws-score">
            <p className="ws-big">
              {String(s.score).replace('-', '−')} <small>({s.right} right, {s.wrong} wrong)</small>
            </p>
            <p className="ws-ghost-line" data-req="R-159">
              {compareGhost(s, before)}
            </p>
            <div className="ws-copy" data-req="R-151">
              <code>{line}</code>
              <button
                type="button"
                className="pill small ghosted"
                onClick={() => {
                  void navigator.clipboard?.writeText(line).then(() => setCopied(true), () => setCopied(false))
                }}
              >
                {copied ? 'Copied' : 'Copy result'}
              </button>
            </div>
          </div>
        }
      />
    </div>
  )
}

/* =====================================================================================
   Sheet: M16 unit economics
   ===================================================================================== */

function Sheet() {
  const [inputs, setInputs] = useState<SheetInput[]>(() => SHEET_INPUTS.map((x) => ({ ...x })))
  const [typed, setTyped] = useState<Partial<Record<SheetOut, number>>>({})
  const [done, setDone] = useState(false)
  const [lit, setLit] = useState('')
  const [paid, setPaid] = useState(0)
  const checks = sheetChecks(inputs, typed)
  const set = (id: SheetInput['id'], k: 'value' | 'why', v: string) => setInputs((xs) => xs.map((x) => (x.id === id ? { ...x, [k]: k === 'value' ? Number(v) : v } : x)))
  const hand = () => {
    if (checks.every((c) => c.pass)) setPaid(record({ card: 'unit', what: 'Studio: numbers case', strength: 'strong', item: 'studio-sheet', right: true }, log.today))
    setDone(true)
  }
  return (
    <div className="ws-work" data-req="M16">
      <p className="ws-brief">A study app at ₹199 a month. Is a customer worth getting? Fill the grey cells; code recomputes every one.</p>
      <div className={cx('ws-sheet', { lit })} data-lit={lit}>
        <div className="ws-sheet-head" role="presentation">
          <span>Assumption</span>
          <span>Value</span>
          <span>Why you believe it</span>
        </div>
        {inputs.map((x) => (
          <div key={x.id} className={cx('ws-row', { hot: lit === 'inputs' })}>
            <label htmlFor={`ws-${x.id}`}>{x.label}</label>
            <span className="ws-cell">
              {x.unit === '₹' && <i>₹</i>}
              <input id={`ws-${x.id}`} type="number" inputMode="decimal" value={x.value} disabled={done} onChange={(e) => set(x.id, 'value', e.target.value)} />
              {x.unit === '%' && <i>%</i>}
            </span>
            <input className="ws-why" aria-label={`Why ${x.label.toLowerCase()}`} placeholder="Where the number comes from" value={x.why} disabled={done} onChange={(e) => set(x.id, 'why', e.target.value)} />
          </div>
        ))}
        <div className="ws-sheet-head" role="presentation">
          <span>Worked out</span>
          <span>Your answer</span>
          <span>How</span>
        </div>
        {SHEET_OUTS.map((o) => {
          const c = checks.find((x) => x.id === o.id)!
          return (
            <div key={o.id} className={cx('ws-row is-out', { hot: lit === o.id })} data-pass={done ? c.pass || undefined : undefined} data-fail={done && !c.pass ? true : undefined}>
              <label htmlFor={`ws-${o.id}`}>{o.label}</label>
              <span className="ws-cell is-grey">
                <input id={`ws-${o.id}`} type="number" inputMode="decimal" step="any" value={typed[o.id] ?? ''} disabled={done} onChange={(e) => setTyped((t) => ({ ...t, [o.id]: e.target.value === '' ? undefined : Number(e.target.value) }))} />
                <i>{o.unit === '₹' ? '₹' : o.unit}</i>
              </span>
              <small>{o.formula}</small>
            </div>
          )
        })}
      </div>
      {done ? (
        <ReportCard
          title="Numbers case: unit economics"
          checks={checks}
          lit={lit}
          onLight={setLit}
          rubric="Whether the assumptions are sensible is a rubric question. It shows as Practised until that grader agrees with people."
          next={checks.find((c) => c.id === 'ltv' && !c.pass) ? 'Lifetime value is margin × months stayed, not price × months.' : checks.every((c) => c.pass) ? `Unit economics counted as strong evidence${paid ? `, +${paid} points` : ''}. Try a market size next.` : 'Fix the failing cells, then hand it in again.'}
          onSave={() => file('sheet', 'Numbers case: unit economics', checks, 'Unit economics', `${checks.filter((c) => c.pass).length} of ${checks.length}`)}
          onRedo={() => setDone(false)}
        />
      ) : (
        <button type="button" className="pill accent" onClick={hand}>
          Hand it in
        </button>
      )}
    </div>
  )
}

/* =====================================================================================
   Canvas: M12 fix this screen
   ===================================================================================== */

function Canvas() {
  const [s, setS] = useState<Screen>({ ...PLANTED })
  const [done, setDone] = useState(false)
  const [lit, setLit] = useState('')
  const checks = canvasChecks(s)
  const live = (id: string) => checks.find((c) => c.id === id)!
  return (
    <div className="ws-work ws-canvas-wrap" data-req="M12">
      <p className="ws-brief">A sign-up screen with four planted flaws. Fix them with the controls; code measures as you go.</p>
      <div className="ws-canvas">
        <figure className="ws-art" aria-label="The screen you're fixing" data-lit={lit}>
          <div className="ws-screen" style={{ background: s.bg, gap: s.gap }}>
            <h3 data-where="title">Join the study circle</h3>
            <p data-where="body" style={{ color: s.bodyInk }}>
              Weekly problem sets, a shared notebook and a mock every Friday. Free for students.
            </p>
            <button type="button" tabIndex={-1} data-where="button" className="ws-primary" style={{ height: s.buttonH }}>
              Sign up
            </button>
            <button type="button" tabIndex={-1} data-where="secondary" className={s.secondary === 'primary' ? 'ws-primary' : 'ws-link'}>
              Learn more
            </button>
          </div>
        </figure>
        <div className="ws-controls">
          <fieldset>
            <legend>Body text colour</legend>
            <div className="chips-row">
              {INKS.map((ink) => (
                <button key={ink} type="button" className={cx('chip ws-ink', { on: s.bodyInk === ink })} aria-pressed={s.bodyInk === ink} disabled={done} onClick={() => setS({ ...s, bodyInk: ink })}>
                  <i style={{ background: ink }} aria-hidden="true" />
                  {ink}
                </button>
              ))}
            </div>
            <small data-pass={live('contrast').pass || undefined}>{live('contrast').note}</small>
          </fieldset>
          <fieldset>
            <legend>Button height</legend>
            <div className="ws-slider" data-off={done || undefined}>
              <GlassSlider size="sm" min={16} max={56} step={2} value={s.buttonH} startIcon="none" endIcon="none" showValue label="Button height in pixels" onChange={(v) => !done && setS({ ...s, buttonH: v })} />
            </div>
            <small data-pass={live('target').pass || undefined}>{live('target').note}</small>
          </fieldset>
          <fieldset>
            <legend>Space between blocks</legend>
            <div className="chips-row">
              {[8, 12, 13, 16, 24].map((g) => (
                <button key={g} type="button" className={cx('chip', { on: s.gap === g })} aria-pressed={s.gap === g} disabled={done} onClick={() => setS({ ...s, gap: g })}>
                  {g}
                </button>
              ))}
            </div>
            <small data-pass={live('grid').pass || undefined}>
              {live('grid').note}, grid of {GRID}
            </small>
          </fieldset>
          <fieldset>
            <legend>“Learn more” as</legend>
            <div className="chips-row">
              {(['primary', 'link'] as const).map((v) => (
                <button key={v} type="button" className={cx('chip', { on: s.secondary === v })} aria-pressed={s.secondary === v} disabled={done} onClick={() => setS({ ...s, secondary: v })}>
                  {v === 'primary' ? 'A button' : 'A link'}
                </button>
              ))}
            </div>
          </fieldset>
        </div>
      </div>
      {done ? (
        <ReportCard
          title="Fix this screen"
          checks={checks}
          lit={lit}
          onLight={setLit}
          next={checks.every((c) => c.pass) ? 'All four found. Next, a critique: list what’s wrong before you fix it.' : 'Hover a failing check to see where it is on the screen.'}
          onSave={() => file('canvas', 'Fix this screen', checks, null, `${checks.filter((c) => c.pass).length} of 4 fixed`)}
          onRedo={() => (setS({ ...PLANTED }), setDone(false))}
          extra={<p className="ws-note">This counts toward the Designer journey once it has a plan. For now it’s practice.</p>}
        />
      ) : (
        <button type="button" className="pill accent" onClick={() => setDone(true)}>
          Hand it in
        </button>
      )}
    </div>
  )
}

/* =====================================================================================
   Pad: answer writing
   ===================================================================================== */

function Pad() {
  const [text, setText] = useState('')
  const [done, setDone] = useState(false)
  const box = useRef<HTMLTextAreaElement>(null)
  const n = words(text)
  const checks = padChecks(text)
  const over = n > PAD_TASK.max
  return (
    <div className="ws-work ws-pad-wrap" data-req="M7 M23">
      <p className="ws-brief">{PAD_TASK.q}</p>
      <div className="ws-pad">
        <textarea ref={box} value={text} readOnly={done} aria-label="Your answer" placeholder={'An opening line.\n\nBoth sides.\n\nYour decision.'} onChange={(e) => setText(e.target.value)} />
        <p className={cx('ws-count', { over })} aria-live="polite">
          {n} of {PAD_TASK.min} to {PAD_TASK.max} words · {paragraphs(text).length} {paragraphs(text).length === 1 ? 'paragraph' : 'paragraphs'}
        </p>
      </div>
      {done ? (
        <ReportCard
          title="Answer writing"
          checks={checks}
          rubric="The content itself (how good the arguments are) is a rubric. It shows as Practised until its grader agrees with people: κ 0.6 or more on 50 labelled answers."
          next={over ? 'Cut to the limit first: an examiner stops reading at the word count.' : checks.every((c) => c.pass) ? 'Next, the 250-word version with a diagram.' : 'Fix what failed and hand it in again.'}
          onSave={() => file('pad', 'Answer writing', checks, null, 'Practised')}
          onRedo={() => setDone(false)}
        />
      ) : (
        <button type="button" className="pill accent" disabled={n === 0} onClick={() => setDone(true)}>
          Hand it in
        </button>
      )}
    </div>
  )
}
