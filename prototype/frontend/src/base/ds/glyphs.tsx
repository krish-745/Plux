'use client'
/** Small line glyphs for the Arena and Notebook parts (1.5 px, currentColor), and the one hook the voice loop needs. */
import { useEffect, useState, type ReactNode } from 'react'

const G = ({ children, label }: { children: ReactNode; label?: string }) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden={label ? undefined : true} aria-label={label} role={label ? 'img' : undefined}>
    {children}
  </svg>
)

export const Mic = () => (
  <G>
    <rect x="9" y="3.5" width="6" height="11" rx="3" />
    <path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v2.5" />
  </G>
)
export const MicOff = () => (
  <G>
    <path d="M9 9v2.5a3 3 0 0 0 5.1 2.1M15 10V6.5a3 3 0 0 0-5.6-1.5M5.5 11.5a6.5 6.5 0 0 0 10.4 5.2M18.4 13a6.5 6.5 0 0 0 .1-1.5M12 18v2.5M4 4l16 16" />
  </G>
)
export const Stop = () => (
  <G>
    <rect x="7" y="7" width="10" height="10" rx="2.5" fill="currentColor" stroke="none" />
  </G>
)
export const Flag = () => (
  <G>
    <path d="M6 20.5V4.5M6 5h10.5l-2 3.75 2 3.75H6" />
  </G>
)
export const Tick = () => (
  <G>
    <path d="M5 12.5l4.2 4.2L19 7" />
  </G>
)
export const Lock = () => (
  <G>
    <rect x="5.5" y="10.5" width="13" height="9.5" rx="2.5" />
    <path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5" />
  </G>
)
export const CloudOff = () => (
  <G>
    <path d="M7 18h9.5a3.5 3.5 0 0 0 1.6-6.6A5.5 5.5 0 0 0 8.2 8.3 4.5 4.5 0 0 0 7 18zM4 4l16 16" />
  </G>
)
export const Alert = () => (
  <G>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 7.5v5.5M12 16.2v.1" />
  </G>
)
export const Down = () => (
  <G>
    <path d="M12 4v11M7 10.5l5 5 5-5M5 20h14" />
  </G>
)
export const Keys = () => (
  <G>
    <rect x="3" y="6.5" width="18" height="11" rx="2.5" />
    <path d="M7 10.5h.1M10.5 10.5h.1M14 10.5h.1M17 10.5h.1M8 14h8" />
  </G>
)
export const Book = () => (
  <G>
    <path d="M5 5.5A1.5 1.5 0 0 1 6.5 4H18v14H6.5A1.5 1.5 0 0 0 5 19.5zM5 19.5A1.5 1.5 0 0 0 6.5 21H18v-3" />
  </G>
)
export const Undo = () => (
  <G>
    <path d="M8.5 8.5H15a4.5 4.5 0 0 1 0 9H9M8.5 8.5l3-3M8.5 8.5l3 3" />
  </G>
)

/** True while the tab is hidden: the voice level's loop reads this through [data-hidden] and holds still. */
export function usePageHidden() {
  const [hidden, setHidden] = useState(false)
  useEffect(() => {
    const on = () => setHidden(document.visibilityState === 'hidden')
    on()
    document.addEventListener('visibilitychange', on)
    return () => document.removeEventListener('visibilitychange', on)
  }, [])
  return hidden
}
