"use client"

// Fundu, the study buddy: a round friend in a graduation cap (original art, inline SVG, nothing fetched).
// It reacts to what the student did and never guilt-trips (PRN-08): its lines are fixed templates, never the model.

import * as React from "react"

import { cn } from "@/lib/utils"
import type { Points } from "@/lib/api"

export type Mood = "happy" | "cheer" | "think" | "wave" | "rest"

function Face({ mood }: { mood: Mood }) {
  const eyeY = 52
  if (mood === "rest")
    return (
      <g stroke="var(--buddy-ink)" strokeWidth="3" strokeLinecap="round" fill="none">
        <path d={`M34 ${eyeY} q6 4 12 0`} />
        <path d={`M54 ${eyeY} q6 4 12 0`} />
        <path d="M44 66 q6 3 12 0" />
      </g>
    )
  const eyes =
    mood === "cheer" ? (
      <g stroke="var(--buddy-ink)" strokeWidth="3.2" strokeLinecap="round" fill="none">
        <path d={`M34 ${eyeY + 2} q6 -7 12 0`} />
        <path d={`M54 ${eyeY + 2} q6 -7 12 0`} />
      </g>
    ) : (
      <g fill="var(--buddy-ink)">
        <ellipse cx={mood === "think" ? 42 : 40} cy={mood === "think" ? eyeY - 2 : eyeY} rx="4" ry="5" />
        <ellipse cx={mood === "think" ? 62 : 60} cy={mood === "think" ? eyeY - 2 : eyeY} rx="4" ry="5" />
        <circle cx={mood === "think" ? 43.5 : 41.5} cy={eyeY - 2} r="1.4" fill="#fff" />
        <circle cx={mood === "think" ? 63.5 : 61.5} cy={eyeY - 2} r="1.4" fill="#fff" />
      </g>
    )
  const mouth =
    mood === "cheer" ? (
      <path d="M40 63 q10 12 20 0 z" fill="var(--buddy-ink)" />
    ) : mood === "think" ? (
      <path d="M45 67 h9" stroke="var(--buddy-ink)" strokeWidth="3" strokeLinecap="round" />
    ) : (
      <path d="M42 64 q8 7 16 0" stroke="var(--buddy-ink)" strokeWidth="3" strokeLinecap="round" fill="none" />
    )
  return (
    <>
      {eyes}
      {mouth}
      <ellipse cx="31" cy="62" rx="5" ry="3" fill="var(--buddy-cheek)" opacity="0.7" />
      <ellipse cx="69" cy="62" rx="5" ry="3" fill="var(--buddy-cheek)" opacity="0.7" />
    </>
  )
}

export function Buddy({ mood = "happy", size = 72, className }: { mood?: Mood; size?: number; className?: string }) {
  return (
    <svg
      viewBox="0 0 100 100"
      width={size}
      height={size}
      role="img"
      aria-label={`Fundu, your study buddy, looking ${mood === "think" ? "thoughtful" : mood === "rest" ? "relaxed" : "happy"}`}
      className={cn(
        "shrink-0 overflow-visible [--buddy-body:#7BE02A] [--buddy-cheek:#FF8A65] [--buddy-ink:#13241A] [--buddy-cap:#1C2B33]",
        mood === "cheer" ? "motion-safe:animate-[buddy-hop_700ms_var(--ease-out)_2]" : "motion-safe:animate-[buddy-bob_3.2s_ease-in-out_infinite]",
        className,
      )}
    >
      {/* arms */}
      {mood === "cheer" || mood === "wave" ? (
        <g stroke="var(--buddy-body)" strokeWidth="7" strokeLinecap="round">
          <path d="M18 58 L8 40" />
          <path d={mood === "cheer" ? "M82 58 L92 40" : "M82 60 L92 66"} />
        </g>
      ) : (
        <g stroke="var(--buddy-body)" strokeWidth="7" strokeLinecap="round">
          <path d="M17 62 L10 70" />
          <path d={mood === "think" ? "M78 66 L62 70" : "M83 62 L90 70"} />
        </g>
      )}
      {/* body */}
      <ellipse cx="50" cy="58" rx="34" ry="32" fill="var(--buddy-body)" />
      <ellipse cx="50" cy="72" rx="20" ry="12" fill="#fff" opacity="0.18" />
      <Face mood={mood} />
      {/* graduation cap */}
      <g>
        <path d="M50 14 L82 25 L50 36 L18 25 Z" fill="var(--buddy-cap)" stroke="#0B1418" strokeWidth="1.5" />
        <path d="M34 30 v8 q16 7 32 0 v-8" fill="var(--buddy-cap)" />
        <path d="M78 26 v14" stroke="#FFC800" strokeWidth="2.5" strokeLinecap="round" />
        <circle cx="78" cy="42" r="3.2" fill="#FFC800" />
      </g>
      {mood === "think" && (
        <g fill="var(--muted-foreground)" className="motion-safe:animate-pulse">
          <circle cx="88" cy="16" r="3" />
          <circle cx="95" cy="8" r="2" />
        </g>
      )}
      {mood === "rest" && (
        <text x="80" y="20" fontSize="14" fontWeight="700" fill="var(--muted-foreground)">
          z
        </text>
      )}
    </svg>
  )
}

/** The buddy with a speech bubble. */
export function BuddySays({
  mood,
  children,
  size = 64,
  className,
}: {
  mood: Mood
  children: React.ReactNode
  size?: number
  className?: string
}) {
  return (
    <div className={cn("flex min-w-0 items-end gap-3", className)}>
      <Buddy mood={mood} size={size} />
      <div
        role="status"
        className="relative mb-3 min-w-0 max-w-md rounded-2xl rounded-bl-sm border bg-card px-4 py-2.5 text-sm leading-snug shadow-sm motion-safe:animate-in motion-safe:fade-in motion-safe:slide-in-from-left-1"
      >
        {children}
      </div>
    </div>
  )
}

/** What Fundu says on the home screen: from what the student did, never guilt (PRN-08, PTS-12). */
export function homeLine(p: Points, name: string | null, hasChecks: boolean): { mood: Mood; text: string } {
  const hi = name ? `Hi ${name}!` : "Hi!"
  if (!hasChecks && p.points === 0) return { mood: "wave", text: `${hi} Your first steps this week are outside Funda. I've lined them up below.` }
  if (p.studied_today) return { mood: "cheer", text: `Nice work today. You've got ${p.points.toLocaleString()} points, and today already counts.` }
  if (p.broken) return { mood: "wave", text: `${hi} Breaks are normal. Let's pick up right where you stopped, five minutes is plenty.` }
  if (p.streak >= 3) return { mood: "happy", text: `${p.streak} days in a row. One short check keeps it rolling.` }
  if (p.points === 0) return { mood: "wave", text: `${hi} I'm Fundu. Pick how long you've got and I'll find the best next step.` }
  return { mood: "happy", text: `${hi} Ready when you are. Your next step is waiting below.` }
}

/** What Fundu says after a block. */
export function finishLine(right: number, graded: number, earned: number): { mood: Mood; text: string } {
  if (!graded) return { mood: "think", text: "Nothing was graded this time. That's fine, the plan stays as it was." }
  const share = right / graded
  if (share === 1) return { mood: "cheer", text: `All ${graded} right! +${earned} points. That's real proof.` }
  if (share >= 0.6) return { mood: "cheer", text: `${right} of ${graded} right, +${earned} points. Look at the ones you missed below, they're the quickest wins.` }
  return {
    mood: "happy",
    text: `${right} of ${graded} this time. Mistakes are how the plan learns what to show you next, so this helped.`,
  }
}
