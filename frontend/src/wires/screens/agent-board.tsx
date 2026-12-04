/*
 * The agent on the Board. The Board is focused work, so Plux behaves differently here than on Today:
 *   - It never opens a sidebar or covers the drawing. It answers in its own line, bottom left, where it already teaches.
 *   - Asking pauses the lesson; "Back to the lesson" resumes at the same beat.
 *   - Tap any part of the drawing to ask about exactly that part (04b A.4 point to ask). It may circle or point, never
 *     at the open answer (lint L6), and nothing it draws in conversation is graded (A.5 step 7).
 *   - A plan change asked for mid-lesson waits in the tray until the lesson ends; it doesn't move the plan under you.
 *   - Notes go to the notebook pane on the right (NAV-05), not a new page.
 */
import { useState, type ReactNode } from 'react'
import { Plux } from '../kit'
import { POINT, ask, resume, setOffRecord, useAgent } from '../fixtures/agent'
import { NotebookPeek, OffRecordBar, Orb, Tray, TurnBody, useTalk, waitingCount } from './agent-parts'
import { BoardFrame, BoardList, Btn, TreeStage } from './board-frame'

export type BoardStyle = 'bubble' | 'receipts' | 'margin' | 'talk' | 'palette'

export function BoardAgent({ style, input }: { style: BoardStyle; input?: (close: () => void) => ReactNode }) {
  const s = useAgent()
  const [typing, setTyping] = useState(false)
  const [point, setPoint] = useState<string | null>(null)
  const [placed, setPlaced] = useState<string | null>(null)
  const [graded, setGraded] = useState<null | boolean>(null)
  const [pane, setPane] = useState<'notes' | 'tray' | null>(style === 'receipts' ? 'tray' : null)
  const [side, setSide] = useState(false)
  const [v, setV] = useState('')
  const talk = useTalk((q) => ask(q))
  const last = [...s.turns].reverse().find((t) => t.where === 'board')
  const p = point ? POINT[point] : null

  const send = (q: string) => { if (q.trim()) { ask(q); setPoint(null); setTyping(false); setV('') } }
  const lessonSay = graded === null
    ? 'Before I teach it, one question. Where does 7 go? Tap the spot.'
    : graded
      ? 'Right of 6. 7 beats 3, then beats 6, so it goes right. +12 points.'
      : 'Not there: 7 is bigger than 3, so it can’t sit on 3’s left. Try again.'

  /* What Plux's line says right now: the point-to-ask answer, the last asked turn, or the lesson. */
  let say: ReactNode = lessonSay
  if (p) {
    say = (
      <div className="col" style={{ ['--g' as string]: '6px' }}>
        <span className="c">You tapped {point === 'key' ? 'the new key' : `node ${point!.slice(1)}`} · {p.q}</span>
        <span>{p.a}</span>
        <span className="c">Drew: {p.draws} · not graded</span>
      </div>
    )
  } else if (last && s.lessonPaused) {
    const change = last.body.k === 'change'
    say = (
      <div className="col" style={{ ['--g' as string]: '8px' }}>
        <span className="c">You asked: {last.q}</span>
        {change ? (
          <span>I’ve drafted it and put it in your tray. It waits until this lesson ends, so your plan doesn’t move mid-lesson.</span>
        ) : style === 'margin' && (last.body.k === 'say' || last.body.k === 'cards') ? (
          <span>I wrote it next to the tree.</span>
        ) : (
          <TurnBody t={last} go={(pl) => setPane(pl === 'Notebook' ? 'notes' : 'tray')} />
        )}
      </div>
    )
  }

  const margin = style === 'margin' && s.lessonPaused && last && (last.body.k === 'say' || last.body.k === 'cards') ? last : null

  return (
    <BoardFrame
      lesson={{ title: 'Search trees', at: 3, of: 8 }}
      sideOpen={side}
      onSide={setSide}
      side={<BoardList current="bst" onPick={() => setSide(false)} />}
      paneOpen={pane !== null}
      onPane={(o) => setPane(o ? 'notes' : null)}
      pane={
        <div className="bf-pane-in">
          <div className="ag3-seg" role="tablist">
            <button role="tab" data-on={pane === 'notes' ? '' : undefined} onClick={() => setPane('notes')}>Notes</button>
            <button role="tab" data-on={pane === 'tray' ? '' : undefined} onClick={() => setPane('tray')}>Changes{waitingCount(s) ? ` · ${waitingCount(s)}` : ''}</button>
          </div>
          {pane === 'tray' ? <Tray flat /> : (
            <>
              <NotebookPeek />
              <button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => ask('note: Smaller goes left, bigger goes right, at every node')}>Save the rule line</button>
            </>
          )}
        </div>
      }
      thinking={false}
      stage={
        <div className="ag3-bstage">
          <TreeStage
            marks={point ? [point] : []}
            onPart={(id) => setPoint(point === id ? null : id)}
            placed={placed}
            onSlot={(id, ok) => { setPlaced(id); setGraded(ok); setPoint(null) }}
          />
          {margin && (
            <div className="ag3-margin-note">
              <span className="c">Plux · in the margin · not graded</span>
              <TurnBody t={margin} />
            </div>
          )}
        </div>
      }
      say={style === 'talk' ? (talk.caption || say) : say}
      paused={s.lessonPaused}
      onPause={() => (s.lessonPaused ? resume() : undefined)}
      onType={() => setTyping(true)}
      onTalk={() => (style === 'talk' ? talk.down() : setTyping(true))}
      tools={
        <>
          <Btn label={s.offRecord ? 'Off the record' : 'Go off the record'} on={s.offRecord} onClick={() => setOffRecord(!s.offRecord)} />
          <Btn label="Changes" on={pane === 'tray'} onClick={() => setPane(pane === 'tray' ? null : 'tray')}>{waitingCount(s) ? <b className="num ag3-count">{waitingCount(s)}</b> : undefined}</Btn>
        </>
      }
      overlay={
        <>
          {style === 'talk' && (
            <div className="ag3-board-orb" onPointerDown={talk.down} onPointerUp={() => talk.up('What is this tree for?')}>
              <Orb mood={talk.mood} size={96} />
              <span className="c">Hold to ask · the lesson pauses</span>
            </div>
          )}
          <div className="ag3-board-top">
            <OffRecordBar />
            {s.lessonPaused && <button className="btn sec sm" onClick={resume}>Back to the lesson · step 3</button>}
          </div>
          {typing && (input ? input(() => setTyping(false)) : (
            <form className="ag3-board-type" onSubmit={(e) => (e.preventDefault(), send(v))}>
              <Plux size={22} />
              <input autoFocus value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => e.key === 'Escape' && setTyping(false)} placeholder={s.offRecord ? 'Off the record · about this board' : 'Ask about this board · the lesson pauses'} aria-label="Ask Plux about the board" />
              <span className="kbd">↵</span>
            </form>
          ))}
        </>
      }
    />
  )
}
