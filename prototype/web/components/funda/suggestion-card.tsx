"use client"

// Part 9, revised 2026-11-29: the Professor suggests a move and the student decides. "See plan history?" with Open and
// Stay here, under the reply, in the style of a suggested reply chip. With "open things without asking" on, the same
// card shows a short countdown with Cancel before the move runs, in the style of an email client's Undo send.

import * as React from "react"
import { ArrowUpRightIcon, BookOpenIcon, FocusIcon, LightbulbIcon, PanelTopIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { Action } from "@/lib/api"
import { COPY } from "@/lib/copy"

const C = COPY.copilot

function Icon({ type }: { type: string }) {
  const cls = "size-4 shrink-0 text-primary"
  if (type === "show_hint") return <LightbulbIcon aria-hidden className={cls} />
  if (type === "open_source") return <BookOpenIcon aria-hidden className={cls} />
  if (type === "focus") return <FocusIcon aria-hidden className={cls} />
  if (type === "open_tab") return <PanelTopIcon aria-hidden className={cls} />
  return <ArrowUpRightIcon aria-hidden className={cls} />
}

export function SuggestionCard({
  action,
  done,
  countdown,
  onOpen,
  onStay,
  onCancel,
}: {
  action: Action
  done?: boolean
  countdown?: { ms: number } | null // the move runs by itself when this ends, unless cancelled
  onOpen: () => void
  onStay: () => void
  onCancel: () => void
}) {
  return (
    <div
      role="group"
      aria-label={C.suggest(action.label)}
      data-suggestion={countdown ? "countdown" : done ? "done" : "waiting"}
      className="relative flex w-full max-w-md items-center gap-2 overflow-hidden rounded-xl border bg-card px-3 py-2 shadow-xs"
    >
      <Icon type={action.type} />
      <span className="min-w-0 flex-1 truncate text-sm" aria-live="polite">
        {countdown ? C.opening(action.label) : C.suggest(action.label)}
      </span>
      {countdown ? (
        <Button size="sm" variant="outline" onClick={onCancel}>
          {C.cancel}
        </Button>
      ) : (
        <>
          <Button size="sm" onClick={onOpen} disabled={done}>
            {C.open}
          </Button>
          <Button size="sm" variant="ghost" onClick={onStay} disabled={done}>
            {C.stay}
          </Button>
        </>
      )}
      {countdown && (
        <span
          aria-hidden
          className="absolute bottom-0 left-0 h-0.5 bg-primary motion-safe:animate-[funda-countdown_linear_forwards]"
          style={{ animationDuration: `${countdown.ms}ms`, width: "100%" }}
        />
      )}
    </div>
  )
}
