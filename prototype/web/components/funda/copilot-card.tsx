"use client"

import * as React from "react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { COPY } from "@/lib/copy"
import { moveKey, movesOn } from "@/lib/copilot/levels"

const C = COPY.copilot

/** Part 9 §9.2: "Let the Professor move the screen", one choice per mode. Off by default in both modes (revised
 *  2026-11-29, lib/copilot/levels.ts movesOn): off means a suggestion card with Open and Stay here. On, a move still
 *  shows "Opening …" with a countdown and Cancel before it runs (lib/copilot/announce.ts). */
const listeners = new Set<() => void>()
const subscribe = (f: () => void) => {
  listeners.add(f)
  return () => void listeners.delete(f)
}
const snapshot = () => `${window.localStorage.getItem(moveKey(true))}|${window.localStorage.getItem(moveKey(false))}`

export function CopilotCard() {
  const saved = React.useSyncExternalStore(subscribe, snapshot, () => null)
  const on = saved === null ? null : (() => {
    const [sp, tx] = saved.split("|")
    return { speech: movesOn(sp === "null" ? null : sp, true), text: movesOn(tx === "null" ? null : tx, false) }
  })()
  const set = (speech: boolean, v: boolean) => {
    window.localStorage.setItem(moveKey(speech), v ? "on" : "off")
    listeners.forEach((f) => f())
  }
  return (
    <Card data-ai-id="you.moves">
      <CardHeader>
        <CardTitle className="text-base">{C.title}</CardTitle>
        <CardDescription>{C.blurb}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {on &&
          ([true, false] as const).map((speech) => (
            <label key={String(speech)} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={speech ? on.speech : on.text}
                onChange={(e) => set(speech, e.target.checked)}
              />
              {speech ? C.whenSpeaking : C.whenTyping}
            </label>
          ))}
      </CardContent>
    </Card>
  )
}
