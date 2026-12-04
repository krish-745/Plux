"use client"

// The "Opening Plan history…" pill (2026-11-30): shown at the top of the page before any screen move the Professor
// makes, so the student sees what is about to change and why, even when the dock is folded. Cancel or Esc stops it.

import * as React from "react"
import { ArrowUpRightIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { cancelAnnouncement, currentAnnouncement, subscribe } from "@/lib/copilot/announce"
import { COPY } from "@/lib/copy"

export function MovePill() {
  const a = React.useSyncExternalStore(subscribe, currentAnnouncement, () => null)
  React.useEffect(() => {
    if (!a) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") cancelAnnouncement()
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [a])
  return (
    <div className="pointer-events-none fixed inset-x-0 top-3 z-[60] flex justify-center px-4" aria-live="polite">
      {a && (
        <div
          key={a.id}
          role="status"
          data-move-pill={a.auto ? "auto" : "now"}
          className="pointer-events-auto relative flex items-center gap-2 overflow-hidden rounded-full border bg-popover py-1.5 pr-1.5 pl-3 text-sm shadow-md motion-safe:animate-[funda-pill-in_160ms_ease-out]"
        >
          <ArrowUpRightIcon aria-hidden className="size-4 shrink-0 text-primary" />
          <span className="max-w-[60vw] truncate">{COPY.copilot.openingNow(a.label)}</span>
          <Button size="sm" variant="ghost" className="h-7 rounded-full" onClick={cancelAnnouncement}>
            {COPY.copilot.cancel}
          </Button>
          <span
            aria-hidden
            className="absolute bottom-0 left-0 h-0.5 bg-primary motion-safe:animate-[funda-countdown_linear_forwards]"
            style={{ animationDuration: `${a.ms}ms`, width: "100%" }}
          />
        </div>
      )}
    </div>
  )
}
