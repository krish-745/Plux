'use client'
import dynamic from 'next/dynamic'
import { setDevOverlays, useDevOverlays } from './devTools'
import DevStudent from './DevStudent'
import { hideUnbuilt } from '@/base/demoFlags'

/* Agentation: click anything in the running app, leave a note, and Claude Code reads it through the
   agentation MCP server on localhost:4747. Development only: the production build drops this branch,
   so the package never ships and the app makes no extra network call (PS section 5).
   A small dev-only toggle (top right) turns the dev overlays (Agentation and the riffs pager) on and off. */
const Agentation = dynamic(() => import('agentation').then((m) => m.Agentation), { ssr: false })

export default function DevFeedback() {
  const on = useDevOverlays()

  /* the judges' build (NEXT_PUBLIC_DEMO_HIDE_UNBUILT=1) hides the dev chrome even under next dev */
  if (process.env.NODE_ENV !== 'development' || hideUnbuilt) return null

  return (
    <>
      <button
        type="button"
        onClick={() => setDevOverlays(!on)}
        aria-pressed={on}
        title="Dev only: show or hide the dev overlays (Agentation notes and the riffs pager)"
        style={{
          position: 'fixed',
          top: 88,
          right: 8,
          zIndex: 2147483647,
          padding: '4px 8px',
          font: '12px/1.2 system-ui, sans-serif',
          color: '#fff',
          background: on ? 'rgba(20,20,20,0.75)' : 'rgba(120,120,120,0.6)',
          border: '1px solid rgba(255,255,255,0.25)',
          borderRadius: 6,
          cursor: 'pointer',
        }}
      >
        Dev tools {on ? 'on' : 'off'}
      </button>
      {on && <DevStudent />}
      {on && <Agentation endpoint="http://localhost:4747" appName="Funda prototype" useHashLocation />}
    </>
  )
}
