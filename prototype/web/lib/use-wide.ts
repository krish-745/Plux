"use client"

import * as React from "react"

/** Wide screens (1024 px and up) keep the Professor open as a side panel beside the page, so a move the student
 *  taps happens in view while the chat stays put. Narrow screens fold the dock instead. */
export const WIDE_QUERY = "(min-width: 1024px)"

export function isWide(): boolean {
  return typeof window !== "undefined" && !!window.matchMedia?.(WIDE_QUERY).matches
}

export function useWide(): boolean {
  return React.useSyncExternalStore(
    (f) => {
      const m = window.matchMedia(WIDE_QUERY)
      m.addEventListener("change", f)
      return () => m.removeEventListener("change", f)
    },
    isWide,
    () => false
  )
}
