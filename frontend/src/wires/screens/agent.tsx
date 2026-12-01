/*
 * The Professor (PRD 7.5). Its job: answer from the student's own evidence, from any screen, then hand the place back.
 * A reply can be words with citations, a card, a change card, a check or a small scene (PROF-03); the agent proposes,
 * code checks, the student decides (PRN-03). Four interaction models, one exchange each:
 * "Why is Operating Systems before Databases?"
 */
import { useState } from 'react'
import { D, Dots, In, Pin, Plux, Tile, type Screen } from '../kit'
import './agent.css'

const Q = 'Why is Operating Systems before Databases?'
const A = 'Your mid-sem is in 19 days and Scheduling is at 3 of 5. Databases has no exam this month.'
const CITES = ['Next-step rule (HOME-09)', 'Mid-sem calendar', 'Your last 3 checks']

/* The plan page behind the agent, faint, so the agent reads as a layer over where you were */
function PlanBehind({ pick }: { pick?: string }) {
  const rows = [
    { g: 'Systems', items: [['Scheduling', 'In progress · 3 of 5'], ['Operating Systems', 'Up next'], ['Databases', 'Not started']] },
    { g: 'Data structures', items: [['Recursion', 'Shaky'], ['Search trees', 'In progress']] },
  ]
  return (
    <div className="col" style={{ ['--g' as string]: '28px' }}>
      <div className="col" style={{ ['--g' as string]: '6px' }}>
        <h1 className="d2">Your trail</h1>
        <p className="s soft">{D.aimLong}</p>
      </div>
      {rows.map((r) => (
        <div key={r.g} className="col" style={{ ['--g' as string]: '6px' }}>
          <span className="k">{r.g}</span>
          {r.items.map(([t, s]) => (
            <div key={t} className="row ag-trail" data-pick={pick === t ? '' : undefined}>
              <span className="ag-node" />
              <div className="col grow" style={{ ['--g' as string]: '0px' }}><span className="h3">{t}</span><span className="c">{s}</span></div>
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

function Cites() {
  return (
    <div className="row wrap" style={{ ['--g' as string]: '6px' }}>
      {CITES.map((c) => <button key={c} className="tag ag-cite">{c}</button>)}
    </div>
  )
}

function ChangeCard({ done, toggle, flat }: { done: boolean; toggle: () => void; flat?: boolean }) {
  return (
    <div className={flat ? 'col' : 'card tight up col'} style={{ ['--g' as string]: '6px' }}>
      <span className="k">{done ? 'Done by Plux · undo any time' : 'Waiting for you'}</span>
      <span className="h3">Move Databases after the mid-sem</span>
      <span className="c">Frees 2 h a week for Scheduling until 19 Dec</span>
      <div className="row" style={{ marginTop: 6, ['--g' as string]: '6px' }}>
        {done ? <button className="btn txt" style={{ paddingLeft: 0 }} onClick={toggle}>Undo</button> : <><button className="btn sec sm" onClick={toggle}>Approve</button><button className="btn txt">Not this</button></>}
      </div>
    </div>
  )
}

/* 1 ─ Sheet: the dock answers in a sheet that rises from it, over the page you were on. Esc hands the page back. */
function Sheet() {
  const [done, setDone] = useState(false)
  return (
    <>
      <div className="page ag-dim"><PlanBehind pick="Operating Systems" /></div>
      <In i={0} className="ag-sheet">
        <div className="col" style={{ ['--g' as string]: '18px' }}>
          <div className="row between"><span className="ag-you s">{Q}</span><span className="c">Esc to go back</span></div>
          <div className="row" style={{ ['--g' as string]: '12px', alignItems: 'flex-start' }}>
            <Plux size={32} />
            <div className="col grow" style={{ ['--g' as string]: '12px' }}>
              <p className="b">{A}</p>
              <Cites />
            </div>
          </div>
          <In i={2}><ChangeCard done={done} toggle={() => setDone(!done)} /></In>
        </div>
      </In>
      <Pin n={1} float style={{ left: 40, top: 120 }}>The page stays put behind the sheet (PROF-04). The answer is three lines; the change is an object, not a sentence.</Pin>
    </>
  )
}

/* 2 ─ Side panel: what you select is the question’s context. The page reflows; nothing covers it. */
function Side() {
  const [done, setDone] = useState(true)
  return (
    <div className="ag-split">
      <div className="ag-split-page"><PlanBehind pick="Operating Systems" /></div>
      <aside className="ag-panel">
        <In i={0} className="row between"><span className="row" style={{ ['--g' as string]: '10px' }}><Plux size={28} /><span className="h3">Plux</span></span><button className="btn txt">Close</button></In>
        <In i={1} className="ag-context"><span className="k">Looking at</span><span className="s">Operating Systems · Systems</span></In>
        <div className="col grow" style={{ ['--g' as string]: '20px', overflow: 'auto' }}>
          <In i={2} className="ag-you s" style={{ alignSelf: 'flex-end' }}>Why is this before Databases?</In>
          <In i={3} className="col" style={{ ['--g' as string]: '12px' }}>
            <p className="b">{A}</p>
            <div className="card tight sunk row" style={{ ['--g' as string]: '14px' }}>
              <div className="col grow" style={{ ['--g' as string]: '4px' }}><span className="c">Scheduling</span><Dots n={3} of={5} /></div>
              <div className="col" style={{ ['--g' as string]: '4px', alignItems: 'flex-end' }}><span className="c">Mid-sem</span><span className="h3 num">19 days</span></div>
            </div>
            <Cites />
          </In>
          <In i={4}><ChangeCard done={done} toggle={() => setDone(!done)} /></In>
        </div>
        <In i={5} className="ag-input"><span className="grow soft">Ask about Operating Systems…</span><span className="kbd">↵</span></In>
      </aside>
      <Pin n={1} float style={{ left: 40, top: 96 }}>Select anything, the panel reads it as context. Plux already applied the move; Undo is one tap.</Pin>
    </div>
  )
}

/* 3 ─ Canvas: a full-screen session where every reply is an object laid out on a board, not a bubble in a column. */
function Canvas() {
  const [done, setDone] = useState(false)
  return (
    <div className="ag-canvas">
      <In i={0} className="row between ag-canvas-top">
        <span className="row" style={{ ['--g' as string]: '10px' }}><Plux size={32} /><span className="h3">Plux</span><span className="c">· your plan, Systems</span></span>
        <button className="btn sec sm">Back to Plan</button>
      </In>
      <In i={1}><h1 className="d2" style={{ maxWidth: 760 }}>{Q}</h1></In>
      <In i={2}><p className="b soft" style={{ maxWidth: 620, marginTop: 12 }}>Two reasons, both from your own evidence.</p></In>
      <div className="ag-board">
        <In i={3} className="card col" style={{ ['--g' as string]: '10px' }}>
          <span className="k">1 · Your evidence</span>
          <div className="row" style={{ ['--g' as string]: '16px' }}>
            <Tile t="Scheduling" s="progress" n={3} w={128} />
            <div className="col" style={{ ['--g' as string]: '6px' }}><span className="h3">3 of 5 checks</span><span className="c">Two slips on round robin, both timed</span></div>
          </div>
        </In>
        <In i={4} className="card col" style={{ ['--g' as string]: '10px' }}>
          <span className="k">2 · The calendar</span>
          <span className="h2 num">Mid-sem in 19 days</span>
          <span className="c">Operating Systems is on it. Databases has no exam this month.</span>
          <span className="tag" style={{ alignSelf: 'flex-start' }}>Mid-sem calendar</span>
        </In>
        <In i={5} className="card up col" style={{ ['--g' as string]: '10px' }}>
          <span className="k">3 · What I’d change</span>
          <ChangeCard flat done={done} toggle={() => setDone(!done)} />
        </In>
        <In i={6} className="ghost col" style={{ ['--g' as string]: '10px' }}>
          <span className="k">4 · Check it yourself</span>
          <span className="s">Three questions on scheduling, 4 min. Right first try counts as proof.</span>
          <button className="btn txt" style={{ paddingLeft: 0, alignSelf: 'flex-start' }}>Try the check</button>
        </In>
      </div>
      <In i={7} className="ag-prompt"><span className="grow soft">Ask a follow-up, or drag an object to Today…</span><span className="kbd">↵</span></In>
      <Pin n={1} float style={{ right: 40, top: 96 }}>Each part of the reply is a numbered object you can act on: open, approve, try. Text is one line.</Pin>
    </div>
  )
}

/* 4 ─ Talk: voice first. Plux large, push-to-talk, a session with an opener, free turns and a close. */
function Talk() {
  const [held, setHeld] = useState(false)
  const phases = ['Opener', 'Free talk', 'Close']
  return (
    <div className="ag-talk">
      <In i={0} className="row between" style={{ width: '100%' }}>
        <div className="row" style={{ ['--g' as string]: '6px' }}>
          {phases.map((p, i) => <span key={p} className="chip" data-on={i === 1 ? '' : undefined} style={{ height: 28 }}>{p}</span>)}
        </div>
        <span className="s soft num">2:14 of 5:00</span>
        <button className="btn sec sm">End</button>
      </In>
      <div className="col" style={{ alignItems: 'center', ['--g' as string]: '28px', margin: 'auto 0' }}>
        <In i={1}><div className="ag-halo" data-on={held ? '' : undefined}><Plux size={168} /></div></In>
        <In i={2} className="col" style={{ alignItems: 'center', ['--g' as string]: '8px', maxWidth: 640, textAlign: 'center' }}>
          <span className="k">{held ? 'Listening' : 'Plux'}</span>
          <p className="h1">{held ? '“Because the mid-sem is first?”' : 'Right. So why do you think Scheduling comes before Databases for you?'}</p>
        </In>
      </div>
      <In i={3} className="col" style={{ alignItems: 'center', ['--g' as string]: '14px' }}>
        <button className={`btn lg ${held ? 'pri' : 'sec'} ag-ptt`} onPointerDown={() => setHeld(true)} onPointerUp={() => setHeld(false)} onPointerLeave={() => setHeld(false)}>
          {held ? 'Release to send' : 'Hold space to talk'}
        </button>
        <div className="row" style={{ ['--g' as string]: '6px' }}>
          <button className="chip line">Say it again</button>
          <button className="chip line">Slower</button>
          <button className="chip line">Type instead</button>
        </div>
      </In>
      <Pin n={1} float style={{ left: 40, bottom: 40 }}>No corrections mid-talk; feedback comes after the close. The wait gets a thinking pose, not a spinner.</Pin>
    </div>
  )
}

export const agent: Screen = {
  id: 'agent',
  label: 'Agent',
  tab: 'Plan',
  variants: [
    { name: 'Sheet', axis: 'the dock answers in a sheet over the page you were on', render: () => <Sheet /> },
    { name: 'Side panel', axis: 'a docked panel that reads your selection as context', render: () => <Side /> },
    { name: 'Canvas', axis: 'full screen; each reply part is an object on a board', bare: true, render: () => <Canvas /> },
    { name: 'Talk', axis: 'voice first: Plux large, push-to-talk, a session with a shape', bare: true, render: () => <Talk /> },
  ],
}
