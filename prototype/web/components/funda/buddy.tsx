"use client"

// The buddy's voice, as a quiet inline note (no character art): a small cap glyph in a 20px square and one line,
// like a GitHub or Linear notice. It reacts to what the student did and never guilt-trips (PRN-08): its lines are
// fixed templates, never the model. Copy is short, dry and numbers-first.

import * as React from "react"
import { GraduationCapIcon } from "lucide-react"

import { cn } from "@/lib/utils"
import type { Points } from "@/lib/api"

/** Kept for callers; the note looks the same in every mood (colour is reserved for status). */
export type Mood = "happy" | "cheer" | "think" | "wave" | "rest"

/** The note's glyph: a graduation cap in a 20px bordered square. `size` is accepted for older callers and ignored. */
export function Buddy({ mood = "happy", size: _size, className }: { mood?: Mood; size?: number; className?: string }) {
  void _size
  return (
    <span
      role="img"
      aria-label="Funda note"
      data-mood={mood}
      className={cn(
        "inline-grid size-5 shrink-0 place-items-center rounded-[4px] border bg-card text-muted-foreground [&_svg]:size-3.5",
        className,
      )}
    >
      <GraduationCapIcon strokeWidth={1.5} aria-hidden />
    </span>
  )
}

/** A one-line note from the buddy. */
export function BuddySays({
  mood,
  children,
  size: _size,
  className,
}: {
  mood: Mood
  children: React.ReactNode
  size?: number
  className?: string
}) {
  void _size
  return (
    <div
      role="status"
      data-mood={mood}
      className={cn(
        "flex min-w-0 items-start gap-2.5 rounded-md border bg-muted/40 px-3 py-2 text-sm leading-snug motion-safe:animate-[fade-up_180ms_var(--ease-out)]",
        className,
      )}
    >
      <Buddy mood={mood} className="mt-px" />
      <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">{children}</div>
    </div>
  )
}

/** The home-screen note: from what the student did, never guilt (PRN-08, PTS-12). */
export function homeLine(p: Points, name: string | null, hasChecks: boolean): { mood: Mood; text: string } {
  const hi = name ? `Hi ${name}. ` : ""
  if (!hasChecks && p.points === 0) return { mood: "wave", text: `${hi}This week starts outside Funda. The first steps are listed below.` }
  if (p.studied_today) return { mood: "cheer", text: `Today counts. ${p.points.toLocaleString()} pts so far.` }
  if (p.broken) return { mood: "wave", text: `${hi}Breaks happen. Pick up where you stopped; 5 minutes is enough.` }
  if (p.streak >= 3) return { mood: "happy", text: `${p.streak} active days in a row. One short check today keeps the run.` }
  if (p.points === 0) return { mood: "wave", text: `${hi}Pick how long you have. The next step is chosen from what you've shown.` }
  return { mood: "happy", text: `${hi}Your next step is below.` }
}

/** The note after a block. */
export function finishLine(right: number, graded: number, earned: number): { mood: Mood; text: string } {
  if (!graded) return { mood: "think", text: "Nothing was graded this time. The plan stays as it was." }
  const share = right / graded
  if (share === 1) return { mood: "cheer", text: `${graded} of ${graded} right · +${earned} pts. That counts as proof.` }
  if (share >= 0.6) return { mood: "cheer", text: `${right} of ${graded} right · +${earned} pts. The misses below are the quickest wins.` }
  return {
    mood: "happy",
    text: `${right} of ${graded} right. The misses tell the plan what to show you next.`,
  }
}
