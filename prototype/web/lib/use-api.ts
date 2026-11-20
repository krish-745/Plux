"use client"

import * as React from "react"

import { api } from "@/lib/api"

// Every change to the plan (an answer, a goal switch, a simulated week) calls refreshAll(), so each screen
// that is showing the plan reloads it. No cache to go stale; the engine is the one source of truth.
const listeners = new Set<() => void>()
export function refreshAll() {
  listeners.forEach((l) => l())
}

export function useApi<T>(path: string | null) {
  const [tick, setTick] = React.useState(0)
  const [res, setRes] = React.useState<{ key: string; data?: T; error: Error | null } | null>(null)
  const key = path ? `${path}#${tick}` : ""

  React.useEffect(() => {
    const l = () => setTick((t) => t + 1)
    listeners.add(l)
    return () => {
      listeners.delete(l)
    }
  }, [])

  React.useEffect(() => {
    if (!path) return
    let live = true
    api<T>(path)
      .then((d) => live && setRes({ key, data: d, error: null }))
      .catch((e: Error) => live && setRes((r) => ({ key, data: r?.data, error: e })))
    return () => {
      live = false
    }
  }, [path, key])

  const reload = React.useCallback(() => setTick((t) => t + 1), [])
  // Keep showing the last data while a reload is in flight, so screens don't flash.
  const fresh = res?.key === key
  return {
    data: res?.data,
    error: fresh ? (res?.error ?? null) : null,
    loading: !!path && !fresh,
    reload,
  }
}
