'use client'
import { useEffect, useState } from 'react'

/* One dev-only switch for the overlays (Agentation, the riffs pager). Kept per browser; the toggle lives in DevFeedback. */
const KEY = 'funda.dev.overlays'
const EVENT = 'funda:dev-overlays'

function read(): boolean {
  try {
    return localStorage.getItem(KEY) !== 'off'
  } catch {
    return true
  }
}

export function setDevOverlays(on: boolean) {
  try {
    localStorage.setItem(KEY, on ? 'on' : 'off')
  } catch {}
  window.dispatchEvent(new Event(EVENT))
}

export function useDevOverlays(): boolean {
  const [on, setOn] = useState(true)
  useEffect(() => {
    const sync = () => setOn(read())
    sync()
    window.addEventListener(EVENT, sync)
    return () => window.removeEventListener(EVENT, sync)
  }, [])
  return on
}
