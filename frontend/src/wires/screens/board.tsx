/*
 * Round 3 · Board. The layout is the real Board's and doesn't move (board-frame.tsx): sidebar, mute and flag top left;
 * the lesson pill and notebook top centre; numbers, speed, outline, words and exit top right; Plux bottom left; tools
 * bottom right. Each variant adds one thing on top:
 *   1 Ask the board   the agent on the Board: tap to ask, the lesson pauses, notes in the pane, changes wait.
 *   2 New kinds       R-140's four checked kinds (graph traversal, sorting trace, probability tree, confusion matrix).
 *   3 Explainers      the seven kinds PRD v2 added (timeline, source quote, argument map, case cards, flow, chart, code).
 *   4 Saved & named   named lessons open straight in (no tour); saved scenes keep their title and redraw the right one.
 */
import { useState } from 'react'
import { Ph, Plux, type Screen } from '../kit'
import { DevStrip, Notice } from './agent-parts'
import { BoardAgent } from './agent-board'
import { BoardFrame, BoardList, Btn, IN_PLAN, OTHER, TreeStage } from './board-frame'
import { KINDS, KindLesson, type KindDef } from './board-kinds'
import './board.css'

/* ─── 2 and 3: a lesson per kind, picked from the boards sidebar ─────────────── */

function KindsBoard({ tier }: { tier: KindDef['tier'] }) {
  const list = KINDS.filter((k) => k.tier === tier)
  const [id, setId] = useState(list[0]!.id)
  const [side, setSide] = useState(true)
  const [result, setResult] = useState<null | boolean>(null)
  const k = list.find((x) => x.id === id)!
  const at = list.indexOf(k) + 1
  return (
    <BoardFrame
      lesson={{ title: k.card, at: result === null ? 3 : 5, of: 8 }}
      sideOpen={side}
      onSide={setSide}
      side={
        <div className="col bf-list" style={{ ['--g' as string]: '4px' }}>
          <span className="c bf-grp">{tier === 'r140' ? 'New checked kinds · R-140' : 'Explainers added in PRD v2'}</span>
          {list.map((x) => <button key={x.id} className="bf-li" data-on={x.id === id ? '' : undefined} onClick={() => (setId(x.id), setResult(null))}>{x.title}<span className="c" style={{ marginLeft: 8 }}>{x.name}</span></button>)}
          <p className="c" style={{ padding: '16px 12px' }}>
            {tier === 'r140'
              ? 'Answers are computed from the data, so a model can’t mark a right answer wrong. In /mvp each one also needs a unit test that pins its answers and one generated lesson.'
              : 'All seven are built in /mvp. Here each one carries a graded ask, so a lesson can end on the student’s turn.'}
          </p>
        </div>
      }
      stage={<KindLesson key={k.id} k={k} onDone={setResult} />}
      say={result === null ? `${at} of ${list.length}. Answer first; I’ll explain after.` : result ? 'That’s it. +12 points. The next one builds on it.' : 'Close. The board shows what your answer did. Try it once more.'}
    />
  )
}

/* ─── 4: named lessons, the tour, saved scenes ──────────────────────────────── */

interface Saved { id: string; lesson: string; title: string; kind: string; at: string; practice: boolean }
const SKEY = 'wires-board-r3'
function loadSaved(): Saved[] {
  try { return JSON.parse(localStorage.getItem(SKEY) ?? '[]') as Saved[] } catch { return [] }
}
function storeSaved(x: Saved[]) {
  try { localStorage.setItem(SKEY, JSON.stringify(x)) } catch { /* the pane still works for this visit */ }
}
/** Which drawing a named lesson opens. Lessons whose drawing isn't in the wire kit show a labelled placeholder. */
const DRAW: Record<string, string> = { bst: 'tree', week: 'timeline', weak: 'argument', cust: 'cases', model: 'cm' }
const ALL = [...IN_PLAN, ...OTHER]

function Stage({ lesson, practice }: { lesson: string; practice?: boolean }) {
  const l = ALL.find((x) => x.id === lesson)
  const kind = DRAW[lesson]
  const k = KINDS.find((x) => x.id === kind)
  return (
    <div className="col" style={{ ['--g' as string]: '8px', width: '100%', alignItems: 'center' }}>
      {practice && <span className="tag">Practice · this check doesn’t change your proof</span>}
      {kind === 'tree' ? <TreeStage title={l?.t} onSlot={() => undefined} /> : k ? <KindLesson k={{ ...k, title: l?.t ?? k.title }} /> : (
        <div className="bf-scene"><span className="c">Checked lesson · {l?.card}</span><h2 className="bf-chalk">{l?.t}</h2><Ph label={`${l?.card} drawing, as on /mvp`} h={300} /></div>
      )}
    </div>
  )
}

function SavedBoard() {
  const [lesson, setLesson] = useState<string | null>(null)
  const [tour, setTour] = useState<number | null>(null)
  const [side, setSide] = useState(true)
  const [pane, setPane] = useState(false)
  const [saved, setSaved] = useState<Saved[]>(loadSaved)
  const [practice, setPractice] = useState(false)
  const [flash, setFlash] = useState<string | null>(null)
  const [stuck, setStuck] = useState(true)
  const l = ALL.find((x) => x.id === lesson)
  const TOUR = ['I talk to you', 'I draw as I go', 'You answer on the board', 'Save what you want to keep']

  const pick = (id: string) => {
    setPractice(false)
    if (id === 'blank') { setLesson(null); setTour(0); return }
    setTour(null) /* a named lesson is already a choice to start: no tour */
    setLesson(id)
  }
  const save = () => {
    if (!l) return
    const s: Saved = { id: `s${Date.now().toString(36)}`, lesson: l.id, title: l.t, kind: l.card, at: 'step 3', practice: false }
    const next = [s, ...saved.filter((x) => x.lesson !== l.id)]
    setSaved(next); storeSaved(next); setPane(true); setFlash(s.id)
  }
  const redraw = (s: Saved) => { setTour(null); setLesson(s.lesson); setPractice(true) }
  const drop = (id: string) => { const next = saved.filter((x) => x.id !== id); setSaved(next); storeSaved(next) }

  return (
    <BoardFrame
      lesson={l ? { title: l.card, at: 3, of: 8 } : null}
      sideOpen={side}
      onSide={setSide}
      side={<BoardList current={lesson ?? undefined} onPick={pick} extra={<p className="c" style={{ padding: '16px 12px' }}>A named lesson opens straight into its lesson. The tour plays only on a new, blank board.</p>} />}
      paneOpen={pane}
      onPane={setPane}
      pane={
        <div className="bf-pane-in">
          <b className="h3">Saved from the Board</b>
          {!saved.length && <span className="c">Save a scene and it lands here with its own title. Reloading keeps it.</span>}
          {saved.map((s) => (
            <div key={s.id} className="bk-saved" data-fresh={flash === s.id ? '' : undefined}>
              <span className="bk-thumb" aria-hidden />
              <div className="col grow" style={{ ['--g' as string]: '2px' }}>
                <b className="s">{s.title}</b>
                <span className="c">{s.kind} · saved at {s.at}</span>
              </div>
              <div className="col" style={{ ['--g' as string]: '0px' }}>
                <button className="btn txt" onClick={() => redraw(s)}>Draw again</button>
                <button className="btn txt" onClick={() => drop(s.id)}>Remove</button>
              </div>
            </div>
          ))}
        </div>
      }
      tools={l ? <Btn label="Save this scene" onClick={save} /> : undefined}
      stage={
        tour !== null ? (
          <div className="col bk-tour" style={{ ['--g' as string]: '16px' }}>
            <Plux size={72} />
            <h2 className="h1">{TOUR[tour]}</h2>
            <p className="s soft">The tour belongs to the blank Board. It never plays in front of a lesson you picked.</p>
            <div className="row" style={{ ['--g' as string]: '8px', justifyContent: 'center' }}>
              <button className="btn pri" onClick={() => setTour(tour + 1 < TOUR.length ? tour + 1 : null)}>Next</button>
              <button className="btn sec" onClick={() => setTour(null)}>Skip</button>
            </div>
            <span className="bf-steps" style={{ justifyContent: 'center' }}>{TOUR.map((_, i) => <i key={i} data-on={i <= tour ? '' : undefined} data-now={i === tour ? '' : undefined} />)}</span>
          </div>
        ) : l ? <Stage key={`${l.id}-${practice}`} lesson={l.id} practice={practice} /> : (
          <div className="col bk-home" style={{ ['--g' as string]: '14px' }}>
            <Plux size={64} />
            <h2 className="h1">What are we working out?</h2>
            <p className="s soft">Snap a problem, type it or just say it. Or pick up where you left off.</p>
            {stuck && (
              <div className="bk-resume">
                <span className="s grow">Last time you paused at step 4 in Search trees. Pick it up there?</span>
                <button className="btn sec sm" onClick={() => pick('bst')}>Pick it up</button>
                <button className="btn txt" onClick={() => setStuck(false)}>Not now</button>
              </div>
            )}
            {IN_PLAN.slice(0, 3).map((x) => (
              <button key={x.id} className="bk-cont" onClick={() => pick(x.id)}>
                <span className="bk-thumb" aria-hidden />
                <span className="col grow" style={{ ['--g' as string]: '0px', textAlign: 'start' }}><b>{x.card}</b><span className="c">Continue: {x.t}</span></span>
              </button>
            ))}
          </div>
        )
      }
      say={tour !== null ? null : l ? (practice ? 'Same drawing you saved. The check is practice, so take your time.' : `${l.t} Answer on the board. Save the scene to keep it.`) : null}
    />
  )
}

export const board: Screen = {
  id: 'board',
  label: 'Board',
  tab: 'Board',
  variants: [
    { name: 'Ask the board', axis: 'the agent on the Board: tap a part to ask, the lesson pauses, notes in the pane, changes wait', bare: true, render: () => <><BoardAgent style="bubble" /><DevStrip /><Notice /></> },
    { name: 'New kinds', axis: 'R-140: graph traversal, sorting trace, probability tree and confusion matrix, answers computed', bare: true, render: () => <KindsBoard tier="r140" /> },
    { name: 'Explainers', axis: 'the seven kinds PRD v2 added, each ending on a graded ask', bare: true, render: () => <KindsBoard tier="built" /> },
    { name: 'Saved & named', axis: 'named lessons open straight in; saved scenes keep their title and redraw the right drawing', bare: true, render: () => <SavedBoard /> },
  ],
}
