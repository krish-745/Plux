/* The product surface the agent acts on. Plux moves it to a place and points at the thing it changed; Undo puts it back. */
import { D, Ring } from '../kit'
import { useAgent } from '../fixtures/agent'
import { NotebookPeek, YouPeek } from './agent-parts'
import { TreeStage } from './board-frame'

function TodayMini() {
  return (
    <div className="col ag3-surf-today" style={{ ['--g' as string]: '22px' }}>
      <div className="col" style={{ ['--g' as string]: '8px', alignItems: 'center', textAlign: 'center' }}>
        <h1 className="d2">{D.next.what}</h1>
        <p className="s soft">Proven in August, 2 of 4 since. A short review keeps it.</p>
      </div>
      <div className="row" style={{ justifyContent: 'center', ['--g' as string]: '6px' }}>
        {['5 min', '10 min', '30 min'].map((m) => <span key={m} className="chip" data-on={m === '10 min' ? '' : undefined}>{m}</span>)}
      </div>
      <div className="row" style={{ justifyContent: 'center' }}><button className="btn pri lg">Start · 10 min</button></div>
      <div className="row ag3-also" style={{ justifyContent: 'center' }}>
        <Ring v={50} size={40} stroke={4}>5</Ring>
        <span className="c">proofs this week</span>
        <span className="c">· 5 cards in the deck · 3 to-dos · 1 pack</span>
      </div>
    </div>
  )
}

function PlanMini({ moved, ghost }: { moved: boolean; ghost: boolean }) {
  const before = ['Scheduling', 'Operating systems']
  const after = ['Search trees', 'Graphs']
  const Row = ({ t, s, spot }: { t: string; s: string; spot?: boolean }) => (
    <div className="ag3-plan-row" data-spot={spot ? '' : undefined} data-ghost={spot && ghost ? '' : undefined}>
      <i aria-hidden />
      <span className="h3 grow">{t}</span>
      <span className="c">{s}</span>
    </div>
  )
  return (
    <div className="col" style={{ ['--g' as string]: '8px', width: 'min(560px, 100%)' }}>
      <h1 className="h1" style={{ marginBottom: 12 }}>This semester</h1>
      {before.map((t) => <Row key={t} t={t} s="In progress" />)}
      {!moved && <Row t="Databases" s="Up next" spot={ghost} />}
      <div className="ag3-plan-mark"><span className="c">Mid-sem · 19 Dec</span></div>
      {moved && <Row t="Databases" s="Moved here by Plux" spot />}
      {after.map((t) => <Row key={t} t={t} s="Not started" />)}
    </div>
  )
}

export function Surface() {
  const s = useAgent()
  const change = s.tray.find((x) => x.kind === 'plan' && x.what.startsWith('Move Databases'))
  return (
    <div className="ag3-surface" data-place={s.surface.place}>
      <div key={s.surface.place} className="ag3-surface-in">
        {s.surface.place === 'Today' && <TodayMini />}
        {s.surface.place === 'Plan' && <PlanMini moved={change?.state === 'applied'} ghost={change?.state === 'proposed'} />}
        {s.surface.place === 'Notebook' && <NotebookPeek />}
        {s.surface.place === 'You' && <YouPeek />}
        {s.surface.place === 'Board' && (
          <div className="ag3-miniboard"><TreeStage /></div>
        )}
      </div>
      {s.surface.focus && <span className="ag3-pointer c">Plux is pointing at: {s.surface.focus}</span>}
    </div>
  )
}
