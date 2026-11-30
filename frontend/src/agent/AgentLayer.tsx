/**
 * Everything the agent adds on /mvp, mounted once from App so the conversation survives moving between places.
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { useTrack } from '@/base/store'
import { askProfessor } from '@/base/theme'
import { cx } from '@/base/cx'
import { dock } from '@/mvp/dock'
import { PROMPT_LOOKS, mvpDials, type PromptLook } from '@/mvp/mvpDialState'
import { agent } from './agent'
import AgentSidebar from './AgentSidebar'
import FullScreenChat from './FullScreenChat'
import { Beam, Sweep, type SweepHandle } from './fx'
import Spotlight from './spot'
import TalkScreen from './TalkScreen'
import { LOOKS, type SurfaceLook } from './Surface'
import './agent.css'

const BEAM_RUN_MS = 1150
const PROMPT_LABELS: Record<PromptLook, string> = {
  'subtle-rise': 'Subtle + Rise',
  'orange-beam': 'Orange Beam',
  'halo-sweep': 'Halo + Rise'
}

export default function AgentLayer({ look, setLook }: { look: SurfaceLook; setLook: (l: SurfaceLook) => void }) {
  useTrack(agent, mvpDials)
  const sweep = useRef<SweepHandle>(null)
  const [sidebarBeam, setSidebarBeam] = useState(false)
  const [replayN, setReplayN] = useState(0)

  /* Play surface wave + border beam only on prompt-driven sidebar entry, never on manual pop-over. */
  const fxSidebar = useRef(agent.fx.sidebar)
  useEffect(() => {
    if (agent.fx.sidebar === fxSidebar.current) return
    fxSidebar.current = agent.fx.sidebar
    if (!agent.open) return
    const t0 = window.setTimeout(() => sweep.current?.play(), 16)
    setSidebarBeam(true)
    const t1 = window.setTimeout(() => setSidebarBeam(false), BEAM_RUN_MS)
    return () => {
      window.clearTimeout(t0)
      window.clearTimeout(t1)
    }
  }, [agent.fx.sidebar, agent.open])

  useEffect(() => {
    if (!agent.open) setSidebarBeam(false)
  }, [agent.open])

  const swaps = useRef(agent.swaps)
  useEffect(() => {
    if (agent.swaps !== swaps.current && agent.open) sweep.current?.play()
    swaps.current = agent.swaps
  }, [agent.swaps, agent.open])

  useEffect(() => {
    const clear = () => (dock.subject = null)
    addEventListener('hashchange', clear)
    return () => removeEventListener('hashchange', clear)
  }, [])

  const [proto] = useState(() => typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'agent')
  const [promptProto] = useState(() => typeof location !== 'undefined' && new URLSearchParams(location.search).has('dev') && new URLSearchParams(location.search).get('proto') === 'prompt')

  const pickPrompt = useCallback((p: PromptLook) => {
    mvpDials.promptLook = p
    if (typeof location !== 'undefined') {
      const u = new URL(location.href)
      u.searchParams.set('pv', String(PROMPT_LOOKS.indexOf(p) + 1))
      history.replaceState(null, '', u)
    }
    setReplayN((n) => n + 1)
  }, [])

  const replayActive = useCallback(() => {
    if (agent.fullscreen) agent.fx.fullscreen += 1
    else if (agent.open) agent.fx.sidebar += 1
    else if (agent.promptOpen) setReplayN((n) => n + 1)
    else askProfessor()
  }, [])

  return (
    <>
      <PromptStage open={agent.promptOpen} look={mvpDials.promptLook} replayN={replayN} />
      <AgentSidebar />
      <div className="ag-sweep-frame" aria-hidden="true">
        <Sweep ref={sweep} type="horizontal" />
        <Beam active={agent.open && sidebarBeam} size="md" strength={0.9} bright={1.35} duration={1.05} borderRadius={28} className="ag-vp-beam">
          <div className="ag-vp-beam-fill" />
        </Beam>
      </div>
      <Spotlight />
      <FullScreenChat />
      {(agent.promptOpen || agent.fullscreen) && <FullScreenFx />}
      {agent.talk && <TalkScreen />}
      {promptProto && !agent.talk && <PromptPicker look={mvpDials.promptLook} setLook={pickPrompt} onReplay={replayActive} />}
      {proto && <LookPicker look={look} setLook={setLook} />}
    </>
  )
}

/** Pre-mounts with the prompt bar so the bottom-up orange wave fires on submit with zero WebGL compile hitch. */
function FullScreenFx() {
  useTrack(agent)
  const fxWrap = useRef<HTMLDivElement>(null)
  const sweep = useRef<SweepHandle>(null)
  const [entryBeam, setEntryBeam] = useState(false)
  const lastFx = useRef(agent.fx.fullscreen)

  useEffect(() => {
    if (!agent.fullscreen || agent.fx.fullscreen === lastFx.current) return
    lastFx.current = agent.fx.fullscreen
    const frame = fxWrap.current?.getBoundingClientRect()
    const anchor = agent.promptAnchor
    const source =
      frame && anchor
        ? {
            x: Math.max(0, anchor.left - frame.left),
            y: Math.max(0, anchor.top - frame.top),
            w: anchor.width,
            h: anchor.height
          }
        : undefined
    const t0 = window.setTimeout(() => sweep.current?.play(source ? { source } : undefined), 16)
    setEntryBeam(true)
    const t1 = window.setTimeout(() => setEntryBeam(false), BEAM_RUN_MS)
    return () => {
      window.clearTimeout(t0)
      window.clearTimeout(t1)
    }
  }, [agent.fullscreen, agent.fx.fullscreen])

  return (
    <div className={cx('ag-fs-fx', { open: agent.fullscreen })} ref={fxWrap} aria-hidden="true">
      <Sweep ref={sweep} type="vertical" cornerRadius={24} className="ag-fs-sweep" />
      <Beam active={agent.fullscreen && entryBeam} size="md" strength={0.95} bright={1.35} duration={1.05} borderRadius={24} className="ag-vp-beam">
        <div className="ag-vp-beam-fill" />
      </Beam>
    </div>
  )
}

function PromptStage({ open, look, replayN }: { open: boolean; look: PromptLook; replayN: number }) {
  const waveFrame = useRef<HTMLDivElement>(null)
  const sweep = useRef<SweepHandle>(null)
  const hasBeamOnOpen = look === 'orange-beam' || look === 'halo-sweep'

  useEffect(() => {
    if (!open || look !== 'orange-beam') {
      sweep.current?.reset()
      return
    }
    const frame = waveFrame.current?.getBoundingClientRect()
    const anchor = agent.promptAnchor
    const source =
      frame && anchor
        ? {
            x: Math.max(0, anchor.left - frame.left),
            y: Math.max(0, anchor.top - frame.top),
            w: anchor.width,
            h: anchor.height
          }
        : undefined
    sweep.current?.reset()
    const t = window.setTimeout(() => sweep.current?.play(source ? { source } : undefined), 16)
    return () => window.clearTimeout(t)
  }, [open, look, replayN])

  return (
    <>
      <div className={cx('ag-prompt-scrim', `is-${look}`, { open })} aria-hidden="true">
        <i className="ag-prompt-hint" />
      </div>
      {hasBeamOnOpen && (
        <div ref={waveFrame} className={cx('ag-prompt-wave-frame', { open })} aria-hidden="true">
          <Sweep ref={sweep} type="vertical" cornerRadius={24} className="ag-prompt-sweep" />
          <Beam active={open} size="md" strength={look === 'halo-sweep' ? 0.95 : 0.85} bright={1.35} duration={1.05} borderRadius={24} className="ag-vp-beam">
            <div className="ag-vp-beam-fill" />
          </Beam>
        </div>
      )}
    </>
  )
}

function PromptPicker({ look, setLook, onReplay }: { look: PromptLook; setLook: (l: PromptLook) => void; onReplay: () => void }) {
  const nav = useRef<HTMLElement>(null)
  const hl = useRef<HTMLSpanElement>(null)
  const [ready, setReady] = useState(false)

  useLayoutEffect(() => {
    const el = nav.current?.querySelector<HTMLButtonElement>('[data-active]')
    if (el && hl.current) {
      hl.current.style.width = `${el.offsetWidth}px`
      hl.current.style.transform = `translateX(${el.offsetLeft}px)`
    }
  }, [look])

  useEffect(() => {
    let f2 = 0
    const f1 = requestAnimationFrame(() => {
      f2 = requestAnimationFrame(() => setReady(true))
    })
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable || e.metaKey || e.ctrlKey || e.altKey) return
      const i = PROMPT_LOOKS.indexOf(look)
      if (e.key === 'ArrowRight') setLook(PROMPT_LOOKS[(i + 1) % PROMPT_LOOKS.length]!)
      else if (e.key === 'ArrowLeft') setLook(PROMPT_LOOKS[(i - 1 + PROMPT_LOOKS.length) % PROMPT_LOOKS.length]!)
      else if (e.key === 'r' || e.key === 'R') onReplay()
    }
    window.addEventListener('keydown', onKey)
    return () => {
      cancelAnimationFrame(f1)
      cancelAnimationFrame(f2)
      window.removeEventListener('keydown', onKey)
    }
  }, [look, setLook, onReplay])

  return (
    <nav ref={nav} className="proto-picker ag-prompt-picker" data-ready={ready ? '' : undefined} aria-label="Prompt animation variants">
      <span ref={hl} className="proto-picker-highlight" aria-hidden="true" />
      {PROMPT_LOOKS.map((l) => (
        <button key={l} type="button" className="proto-picker-item" data-active={l === look ? '' : undefined} aria-current={l === look ? 'true' : undefined} onClick={() => setLook(l)}>
          {PROMPT_LABELS[l]}
        </button>
      ))}
      <span className="proto-picker-divider" aria-hidden="true" />
      <button type="button" className="proto-picker-item proto-picker-replay" aria-label="Replay animation (R)" onClick={onReplay}>
        ↻
      </button>
    </nav>
  )
}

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
