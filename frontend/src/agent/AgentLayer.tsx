/**
 * Everything the agent adds on /mvp, mounted once from App so the conversation survives moving between places:
 * the sidebar, the beam on what Plux points at, the wave across the surface at the big moments, and Talk.
 */
import { useEffect, useRef, useState } from 'react'
import { useTrack } from '@/base/store'
import { agent } from './agent'
import { dock } from '@/mvp/dock'
import AgentSidebar from './AgentSidebar'
import { Sweep, type SweepHandle } from './fx'
import Spotlight from './spot'
import TalkScreen from './TalkScreen'
import { LOOKS, type SurfaceLook } from './Surface'
import './agent.css'

export default function AgentLayer({ look, setLook }: { look: SurfaceLook; setLook: (l: SurfaceLook) => void }) {
  useTrack(agent)
  const sweep = useRef<SweepHandle>(null)
  /* The hand-over: the wave crosses the surface from the sidebar's edge as the product makes room. Only on opening,
     never on each turn (the more often people see it, the less it moves). */
  const was = useRef(agent.open)
  useEffect(() => {
    if (agent.open && !was.current) window.setTimeout(() => sweep.current?.play(), 80)
    was.current = agent.open
  }, [agent.open])
  /* Plux swapping the view gets the wave too. */
  const swaps = useRef(agent.swaps)
  useEffect(() => {
    if (agent.swaps !== swaps.current && agent.open) sweep.current?.play()
    swaps.current = agent.swaps
  }, [agent.swaps, agent.open])

  /* What's selected belongs to the page it was selected on: a new place starts with nothing selected. */
  useEffect(() => {
    const clear = () => (dock.subject = null)
    addEventListener('hashchange', clear)
    return () => removeEventListener('hashchange', clear)
  }, [])

  const [proto] = useState(() => typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'agent')
  return (
    <>
      <AgentSidebar />
      <div className="ag-sweep-frame" aria-hidden="true">
        <Sweep ref={sweep} type="horizontal" />
      </div>
      <Spotlight />
      {agent.talk && <TalkScreen />}
      {proto && <LookPicker look={look} setLook={setLook} />}
    </>
  )
}

/** Dev only (`?dev&proto=agent`): flip between the three ways the surface makes room. */
function LookPicker({ look, setLook }: { look: SurfaceLook; setLook: (l: SurfaceLook) => void }) {
  const names: Record<SurfaceLook, string> = { frame: 'Frame', card: 'Card', push: 'Push' }
  function pick(l: SurfaceLook) {
    setLook(l)
    const u = new URL(location.href)
    u.searchParams.set('av', String(LOOKS.indexOf(l) + 1))
    history.replaceState(null, '', u)
  }
  return (
    <nav className="proto-picker ag-picker" data-position="top" data-ready="" aria-label="Prototype variants">
      {LOOKS.map((l) => (
        <button key={l} type="button" className={l === look ? 'proto-picker-item on' : 'proto-picker-item'} aria-pressed={l === look} onClick={() => pick(l)}>
          {names[l]}
        </button>
      ))}
      <button type="button" className="proto-picker-item proto-picker-replay" onClick={() => ((agent.open = false), window.setTimeout(() => (agent.open = true), 520))}>
        Replay
      </button>
    </nav>
  )
}
