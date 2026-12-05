/*
 * The Board's layout, as it is on /mvp today, drawn in the wire kit. Round 3 adds things on top of it and never moves it:
 * top left the boards sidebar, mute and flag; top centre the lesson pill and the notebook pane; top right streak, points,
 * speed, outline, words and exit; Plux bottom left with its line; the tools bottom right (snap, pencil, type, talk, pause).
 */
import { useState, type ReactNode } from 'react'
import { Ico, Plux } from '../kit'
import './board.css'

export const IN_PLAN = [
  { id: 'bst', t: 'Where does a new key go?', card: 'Search trees' },
  { id: 'rec', t: 'What does factorial(4) return?', card: 'Recursion' },
  { id: 'sjf', t: 'Shortest job first', card: 'Scheduling' },
  { id: 'ret', t: 'What comes back?', card: 'SQL' },
]
export const OTHER = [
  { id: 'leak', t: 'Where is the leak?', card: 'Funnels' },
  { id: 'cust', t: 'Is a customer worth it?', card: 'Unit economics' },
  { id: 'model', t: 'How good is the model?', card: 'Evaluation' },
  { id: 'read', t: 'Can everyone read this?', card: 'Contrast' },
  { id: 'weak', t: 'Which reason is weakest?', card: 'Arguments' },
  { id: 'week', t: 'Which week moved?', card: 'Timelines' },
]

export function Btn({ label, on, onClick, children }: { label: string; on?: boolean; onClick?: () => void; children?: ReactNode }) {
  return (
    <button className="bf-ib" aria-label={label} data-tip={label} data-on={on ? '' : undefined} onClick={onClick}>
      {children ?? <Ico />}
    </button>
  )
}

export interface FrameProps {
  /** The drawing in the middle. */
  stage: ReactNode
  /** Plux's line, bottom left. Null hides the bubble. */
  say?: ReactNode
  lesson?: { title: string; at: number; of: number } | null
  /** Left sidebar body; the default lists the boards. */
  side?: ReactNode
  sideOpen?: boolean
  onSide?: (open: boolean) => void
  /** The notebook pane on the right (NAV-05). */
  pane?: ReactNode
  paneOpen?: boolean
  onPane?: (open: boolean) => void
  /** Extra tools at the bottom right, before the defaults. */
  tools?: ReactNode
  onType?: () => void
  onTalk?: () => void
  paused?: boolean
  onPause?: () => void
  overlay?: ReactNode
  /** Plux's pose: the bubble reads as thinking while a reply is on its way. */
  thinking?: boolean
}

export function BoardFrame(p: FrameProps) {
  const [muted, setMuted] = useState(false)
  const [sideOwn, setSideOwn] = useState(false)
  const [paneOwn, setPaneOwn] = useState(false)
  const side = p.sideOpen ?? sideOwn
  const pane = p.paneOpen ?? paneOwn
  const setSide = (v: boolean) => (p.onSide ? p.onSide(v) : setSideOwn(v))
  const setPane = (v: boolean) => (p.onPane ? p.onPane(v) : setPaneOwn(v))
  return (
    <div className="bf" data-side={side ? '' : undefined} data-pane={pane ? '' : undefined}>
      <aside className="bf-side" aria-label="Boards" inert={!side}>
        {p.side}
      </aside>
      <div className="bf-board">
        <div className="bf-tl bf-cluster">
          <Btn label={side ? 'Close boards' : 'Boards'} on={side} onClick={() => setSide(!side)} />
          <Btn label={muted ? 'Sound off' : 'Sound on'} on={muted} onClick={() => setMuted(!muted)} />
          <Btn label="Flag this lesson" />
        </div>
        {p.lesson && (
          <div className="bf-tc">
            <div className="bf-cluster bf-lesson">
              <b>{p.lesson.title}</b>
              <span className="bf-steps" aria-label={`Step ${p.lesson.at} of ${p.lesson.of}`}>
                {Array.from({ length: p.lesson.of }, (_, i) => <i key={i} data-on={i < p.lesson!.at ? '' : undefined} data-now={i === p.lesson!.at - 1 ? '' : undefined} />)}
              </span>
            </div>
            <Btn label="Notebook" on={pane} onClick={() => setPane(!pane)} />
          </div>
        )}
        <div className="bf-tr">
          {p.lesson && <span className="bf-cluster bf-stats num"><Ico round />6<Ico />340</span>}
          <span className="bf-cluster"><span className="bf-speed">1x</span><Btn label="Outline" /><Btn label="Words on the board" /></span>
          <span className="bf-cluster"><Btn label="Leave the Board" /></span>
        </div>

        <div className="bf-stage">{p.stage}</div>

        {p.say !== null && p.say !== undefined && (
          <div className="bf-plux" data-thinking={p.thinking ? '' : undefined}>
            <div className="bf-say">{p.say}</div>
            <Plux size={64} />
          </div>
        )}
        <div className="bf-br bf-cluster bf-tools">
          {p.tools}
          <Btn label="Snap a problem" />
          <Btn label="Pencil" />
          <Btn label="Type to Plux" onClick={p.onType} />
          <Btn label="Talk" onClick={p.onTalk} />
          <Btn label={p.paused ? 'Resume' : 'Pause'} on={p.paused} onClick={p.onPause} />
        </div>
        {p.overlay}
      </div>
      <aside className="bf-pane" aria-label="Notebook" inert={!pane}>
        {p.pane}
      </aside>
    </div>
  )
}

/** The default sidebar: named lessons open straight into their lesson (no tour); the tour belongs to the blank Board. */
export function BoardList({ current, onPick, extra }: { current?: string; onPick: (id: string) => void; extra?: ReactNode }) {
  return (
    <div className="col bf-list" style={{ ['--g' as string]: '4px' }}>
      <button className="btn sec sm bf-new" onClick={() => onPick('blank')}>New board</button>
      <span className="c bf-grp">In your plan</span>
      {IN_PLAN.map((l) => <button key={l.id} className="bf-li" data-on={current === l.id ? '' : undefined} onClick={() => onPick(l.id)}>{l.t}</button>)}
      <span className="c bf-grp">Other lessons</span>
      {OTHER.map((l) => <button key={l.id} className="bf-li" data-on={current === l.id ? '' : undefined} onClick={() => onPick(l.id)}>{l.t}</button>)}
      {extra}
    </div>
  )
}

/* ---------- The search tree, drawn as on the real Board (BST checked kind) ---------- */

const NODES = [
  { id: 'n8', v: 8, x: 320, y: 50 },
  { id: 'n3', v: 3, x: 180, y: 130 },
  { id: 'n10', v: 10, x: 460, y: 130 },
  { id: 'n1', v: 1, x: 110, y: 215 },
  { id: 'n6', v: 6, x: 250, y: 215 },
]
const EDGES = [['n8', 'n3'], ['n8', 'n10'], ['n3', 'n1'], ['n3', 'n6']]
const SLOTS = [
  { id: 's1', x: 150, y: 300, from: 'n1', ok: false },
  { id: 's6l', x: 215, y: 300, from: 'n6', ok: false },
  { id: 's6r', x: 285, y: 300, from: 'n6', ok: true },
  { id: 's10', x: 400, y: 215, from: 'n10', ok: false },
]
const at = (id: string) => NODES.find((n) => n.id === id)!

export function TreeStage({ title = 'Where does a new key go?', marks = [], onPart, placed, onSlot, hideKey }: {
  title?: string
  marks?: string[]
  onPart?: (id: string) => void
  placed?: string | null
  onSlot?: (id: string, ok: boolean) => void
  hideKey?: boolean
}) {
  return (
    <div className="bf-scene">
      <span className="c">Checked lesson · Search tree</span>
      <h2 className="bf-chalk">{title}</h2>
      <svg viewBox="0 0 640 340" className="bf-svg" role="img" aria-label="A search tree with root 8">
        {EDGES.map(([a = '', b = '']) => <line key={`${a}${b}`} x1={at(a!).x} y1={at(a!).y} x2={at(b!).x} y2={at(b!).y} className="bf-edge" data-mark={marks.includes(`${a}>${b}`) ? '' : undefined} />)}
        {SLOTS.map((s) => {
          const f = at(s.from)
          const filled = placed === s.id
          return (
            <g key={s.id}>
              <line x1={f.x} y1={f.y} x2={s.x} y2={s.y} className="bf-edge dash" />
              <g className="bf-slot" role="button" tabIndex={onSlot ? 0 : -1} aria-label={`Put 7 here, under ${f.id.slice(1)}`} onClick={() => onSlot?.(s.id, s.ok)} data-filled={filled ? '' : undefined}>
                <circle cx={s.x} cy={s.y} r={22} />
                <text x={s.x} y={s.y + 6}>{filled ? '7' : '?'}</text>
              </g>
            </g>
          )
        })}
        {NODES.map((n) => (
          <g key={n.id} className="bf-node" role="button" tabIndex={onPart ? 0 : -1} aria-label={`Node ${n.v}`} data-mark={marks.includes(n.id) ? '' : undefined} onClick={() => onPart?.(n.id)}>
            <circle cx={n.x} cy={n.y} r={27} />
            <text x={n.x} y={n.y + 7}>{n.v}</text>
          </g>
        ))}
        {!hideKey && placed == null && (
          <g className="bf-node key" role="button" tabIndex={onPart ? 0 : -1} aria-label="The new key, 7" onClick={() => onPart?.('key')} data-mark={marks.includes('key') ? '' : undefined}>
            <circle cx={590} cy={60} r={27} />
            <text x={590} y={67}>7</text>
            <text x={590} y={112} className="bf-note">new key</text>
          </g>
        )}
      </svg>
    </div>
  )
}
