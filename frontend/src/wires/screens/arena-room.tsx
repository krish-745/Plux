/*
 * Arena room, round 3: one variant per room type, each playable end to end into its report card. Call is the base
 * for anything spoken; "Call + board" tests how close a call should get to the Board's feel.
 *   Call          M5 interview: two tiles, live captions, hold to talk or Space, cut in, reflex lane, 12-turn cap
 *   Call + board  the same call shrunk beside a shared board that Plux pins your points onto
 *   Customer      M17: fix the planted script, then a customer with 5 hidden facts
 *   Market floor  M20: quote two-sided on three dice against seeded order flow
 *   Mock hall     M4 timed mock, Mock this paper (EXM-03), and the Quant online test
 *   Practice desk M3 with the free three-rung hint ladder
 *   Sprint        M21 80 in 8 with the ghost and the spoiler-free line
 *   Studio        Sheet M16, Canvas M12, Pad M7 with code checks
 *   Quant path    R-363 learn → practise → Quant-format mock
 */
import { useState, type ReactNode } from 'react'
import { In, type Screen } from '../kit'
import { ROOMS, type Result } from '../fixtures/arena'
import { CanvasFlow, CustomerFlow, InterviewFlow, MarketFlow, MockFlow, PadFlow, PracticeFlow, QuantFlow, ReportCard, SheetFlow, SprintFlow, type Done } from './arena-flows'
import './arena.css'

/** Plays a flow, lands on its report, and starts over on leave or Another round */
function Solo({ play, pick }: { play: (p: { onDone: Done; onLeave: () => void }) => ReactNode; pick?: ReactNode }) {
  const [run, setRun] = useState(0)
  const [r, setR] = useState<Result | null>(null)
  const again = () => { setR(null); setRun((n) => n + 1) }
  if (r) return <ReportCard r={r} onBack={again} onAgain={again} />
  return <div key={run}>{pick}{play({ onDone: setR, onLeave: again })}</div>
}

function Picker<T extends string>({ opts, on, set }: { opts: [T, string][]; on: T; set: (t: T) => void }) {
  return (
    <In className="ar3-picker">
      {opts.map(([id, t]) => <button key={id} className="chip" data-on={on === id ? '' : undefined} onClick={() => set(id)}>{t}</button>)}
    </In>
  )
}

function CallRoom({ board }: { board?: boolean }) {
  const [room, setRoom] = useState<'tech' | 'viva' | 'pitch' | 'prof'>('tech')
  return (
    <div className="ar3-haspick">
      <Picker opts={(['tech', 'viva', 'pitch', 'prof'] as const).map((id) => [id, ROOMS[id]!.title] as [typeof id, string])} on={room} set={setRoom} />
      <Solo key={room + String(board)} play={(p) => <InterviewFlow roomId={room} board={board} {...p} />} />
    </div>
  )
}
function MockHall() {
  const [m, setM] = useState<'oa' | 'osmid' | 'quant'>('oa')
  return (
    <div className="ar3-haspick">
      <Picker opts={[['oa', 'OA mock'], ['osmid', 'Mock this paper: OS mid-sem'], ['quant', 'Quant online test']]} on={m} set={setM} />
      <Solo key={m} play={(p) => (m === 'quant' ? <QuantFlow {...p} /> : <MockFlow roomId={m} {...p} />)} />
    </div>
  )
}
function StudioRoom() {
  const [w, setW] = useState<'sheet' | 'canvas' | 'pad'>('sheet')
  return (
    <div className="ar3-haspick">
      <Picker opts={[['sheet', 'Sheet · unit economics'], ['canvas', 'Canvas · fix this screen'], ['pad', 'Pad · answer writing']]} on={w} set={setW} />
      <Solo key={w} play={(p) => (w === 'sheet' ? <SheetFlow {...p} /> : w === 'canvas' ? <CanvasFlow {...p} /> : <PadFlow {...p} />)} />
    </div>
  )
}

export const arenaRoom: Screen = {
  id: 'arena-room',
  label: 'Arena · Room',
  tab: 'Arena',
  variants: [
    { name: 'Call', axis: 'a call you already know: two tiles, live captions, hold to talk, cut in', bare: true, render: () => <CallRoom /> },
    { name: 'Call + board', axis: 'how close to the Board: the call shrinks beside a board Plux pins your points to', bare: true, render: () => <CallRoom board /> },
    { name: 'Customer', axis: 'M17: mark the planted questions, then find the 5 hidden facts', bare: true, render: () => <Solo play={(p) => <CustomerFlow {...p} />} /> },
    { name: 'Market floor', axis: 'M20: quote a market on three dice; code scores P&L, spread, inventory', bare: true, render: () => <Solo play={(p) => <MarketFlow {...p} />} /> },
    { name: 'Mock hall', axis: 'timed, notebook closed: the OA, a past paper’s format, the Quant test', bare: true, render: () => <MockHall /> },
    { name: 'Practice desk', axis: 'hints are free: nudge, worked step, just show me', bare: true, render: () => <Solo play={(p) => <PracticeFlow {...p} />} /> },
    { name: 'Sprint', axis: '80 in 8 against your ghost, shown after, never during', bare: true, render: () => <Solo play={(p) => <SprintFlow {...p} />} /> },
    { name: 'Studio', axis: 'make something; code checks what it can measure', bare: true, render: () => <StudioRoom /> },
    { name: 'Quant path', axis: 'R-363: a Board scene, three practice items, then the Quant-format mock', bare: true, render: () => <Solo play={(p) => <QuantFlow {...p} />} /> },
  ],
}
