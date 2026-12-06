/**
 * Everything the agent adds on /mvp, mounted once from App so the conversation survives moving between places:
 * the sidebar, the beam on what Plux points at, the wave across the surface at the big moments, and Talk.
 */
import { useEffect, useState } from 'react'
import { useTrack } from '@/base/store'
import { agent } from './agent'
import { dock } from '@/mvp/dock'
import AgentSidebar from './AgentSidebar'
import Spotlight from './spot'
import TalkScreen from './TalkScreen'
import { LOOKS, type SurfaceLook } from './Surface'
import { useKeptPlace } from '@/base/sharedTop'
import { warmEars } from '@/voice/talk'
import { speechConfig } from './api'
import './agent.css'

/**
 * A kept place (app/PlaceKeep.tsx) leaves this to the one PlaceKeep draws itself (`shared`): five copies of the sidebar
 * meant a change of place swapped one for another, so the frame shut and reopened, the conversation's scroll began
 * again and a half-typed message stayed behind in the copy that was hidden.
 */
export default function AgentLayer({ look, setLook, shared = false }: { look: SurfaceLook; setLook: (l: SurfaceLook) => void; shared?: boolean }) {
  const kept = useKeptPlace()
  if (kept && !shared) return null
  return <Layer look={look} setLook={setLook} />
}

function Layer({ look, setLook }: { look: SurfaceLook; setLook: (l: SurfaceLook) => void }) {
  useTrack(agent)

  /* What's selected belongs to the page it was selected on: a new place starts with nothing selected. */
  useEffect(() => {
    const clear = () => (dock.subject = null)
    addEventListener('hashchange', clear)
    return () => removeEventListener('hashchange', clear)
  }, [])

  /* Talk's ears load while the page is idle, so the first hold to talk doesn't wait ~0.66 GB of model. Only when the
     server has voice on; the browser keeps the files, so later visits load from its cache. */
  useEffect(() => {
    let off = false
    const go = () => void speechConfig().then((c) => { if (!off && c.enabled) void warmEars() }, () => {})
    const idle = (globalThis as { requestIdleCallback?: (f: () => void, o?: { timeout: number }) => number }).requestIdleCallback
    const t = idle ? idle(go, { timeout: 5000 }) : window.setTimeout(go, 2500)
    return () => {
      off = true
      const cancel = (globalThis as { cancelIdleCallback?: (n: number) => void }).cancelIdleCallback
      if (idle && cancel) cancel(t)
      else clearTimeout(t)
    }
  }, [])

  const [proto] = useState(() => typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'agent')
  return (
    <>
      <AgentSidebar />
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
