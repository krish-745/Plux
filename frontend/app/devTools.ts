'use client'
import { useEffect, useState } from 'react'
import { hideUnbuilt } from '@/base/demoFlags'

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

/* Today's scenario sheet (Normal, Back after 9 days, Slammed week, Exam week, Replay). Off unless turned on in the
   Student dev panel, and never outside development. */
const SC_KEY = 'funda.dev.scenarios'
const SC_EVENT = 'funda:dev-scenarios'

function readScenarios(): boolean {
  try {
    return localStorage.getItem(SC_KEY) === 'on'
  } catch {
    return false
  }
}

export function setDevScenarios(on: boolean) {
  try {
    localStorage.setItem(SC_KEY, on ? 'on' : 'off')
  } catch {}
  window.dispatchEvent(new Event(SC_EVENT))
}

export function useDevScenarios(): boolean {
  const [on, setOn] = useState(false)
  useEffect(() => {
    const sync = () => setOn(process.env.NODE_ENV === 'development' && !hideUnbuilt && readScenarios())
    sync()
    window.addEventListener(SC_EVENT, sync)
    return () => window.removeEventListener(SC_EVENT, sync)
  }, [])
  return on
}
