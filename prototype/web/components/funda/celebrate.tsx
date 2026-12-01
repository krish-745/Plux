"use client"

// Success moments, all computed from the answer record (no stored badges): a topic just proven, how close a topic is
// to proof, and milestones. Lines are fixed templates; nothing here nags or counts down (PRN-08).

import * as React from "react"
import { AwardIcon, CheckIcon, FlameIcon, LockIcon, SparklesIcon, TargetIcon, TimerIcon, TrophyIcon } from "lucide-react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Buddy } from "@/components/funda/buddy"
import type { Points } from "@/lib/api"
import { cn } from "@/lib/utils"

const BITS = ["#58CC02", "#FFC800", "#1CB0F6", "#FF8A65", "#7BE02A", "#FFC800", "#58CC02", "#1CB0F6", "#FF8A65", "#7BE02A", "#58CC02", "#FFC800"]

/** A short, one-shot confetti burst (CSS only; nothing under reduced motion). */
export function Confetti() {
  return (
    <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 h-0 motion-reduce:hidden">
      {BITS.map((c, i) => (
        <span
          key={i}
          className="absolute top-6 block size-2 rounded-[2px] opacity-0 [animation:confetti_1100ms_var(--ease-out)_forwards]"
          style={
            {
              left: `${8 + i * 7.5}%`,
              background: c,
              animationDelay: `${(i % 4) * 60}ms`,
              "--dx": `${(i % 2 ? 1 : -1) * (10 + (i * 7) % 30)}px`,
              "--rot": `${(i * 47) % 360}deg`,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  )
}

/** "You proved it": the session's peak, shown when a submit turns a topic proven. */
export function ProvenNow({ topics }: { topics: { id: string; name: string }[] }) {
  if (!topics.length) return null
  return (
    <div
      role="status"
      className="relative overflow-hidden rounded-2xl border border-[color-mix(in_oklab,var(--primary)_45%,transparent)] bg-[color-mix(in_oklab,var(--primary)_12%,var(--card))] px-4 py-4 motion-safe:animate-in motion-safe:zoom-in-95 motion-safe:fade-in"
    >
      <Confetti />
      <div className="flex items-center gap-4">
        <Buddy mood="cheer" size={72} />
        <div className="min-w-0">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-[var(--proof-proven)]">
            <TrophyIcon className="size-4" /> {topics.length === 1 ? "Topic proven" : `${topics.length} topics proven`}
          </p>
          <p className="text-lg leading-snug font-semibold">{topics.map((t) => t.name).join(", ")}</p>
          <p className="text-sm text-muted-foreground">
            Your answers met the bar, so the plan moves you on. It stays proven until a review is due, when a fresh
            question checks it still holds.
          </p>
        </div>
      </div>
    </div>
  )
}

export type ProofProgress = {
  checks: number
  checks_needed: number
  distinct_passes: number
  passes_needed: number
  ability: number
  ability_needed: number
  last_missed?: boolean
}

/** How far along the proof rule a topic is, 0..1: the mean of its three conditions, each capped at met. */
export function proofShare(p: ProofProgress) {
  const part = (a: number, b: number) => (b > 0 ? Math.min(1, a / b) : 1)
  return (part(p.checks, p.checks_needed) + part(p.distinct_passes, p.passes_needed) + part(p.ability, p.ability_needed)) / 3
}

/** What is left to prove, in words (never a raw decimal on its own). */
export function proofLeft(p: ProofProgress): string {
  const left: string[] = []
  if (p.checks < p.checks_needed) left.push(`${p.checks_needed - p.checks} more check${p.checks_needed - p.checks > 1 ? "s" : ""}`)
  if (p.distinct_passes < p.passes_needed)
    left.push(`${p.passes_needed - p.distinct_passes} more different question${p.passes_needed - p.distinct_passes > 1 ? "s" : ""} right`)
  if (p.ability < p.ability_needed) left.push("a few steady right answers in a row")
  if (!left.length) return "Your checks are in. One clear right answer moves this to Proven."
  return `Left to prove: ${left.join(", ")}.`
}

/** The road to proven: three conditions as steps with ticks, and one meter. */
export function ProofRoad({ p }: { p: ProofProgress }) {
  const share = proofShare(p)
  const steps = [
    { label: "Enough checks", met: p.checks >= p.checks_needed, detail: `${p.checks} of ${p.checks_needed}` },
    { label: "Different ones right", met: p.distinct_passes >= p.passes_needed, detail: `${p.distinct_passes} of ${p.passes_needed}` },
    {
      label: "Steady answers",
      met: p.ability >= p.ability_needed,
      detail: `${Math.round(p.ability * 100)} of ${Math.round(p.ability_needed * 100)}`,
    },
  ]
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between text-xs">
        <span className="text-muted-foreground">Road to proven</span>
        <span className="num font-semibold">{Math.round(share * 100)}%</span>
      </div>
      <div className="h-2.5 overflow-hidden rounded-full bg-muted">
        <div
          className={cn("h-full rounded-full transition-[width] duration-700 ease-out", share >= 0.9 ? "bg-[var(--proof-practising)]" : "bg-primary")}
          style={{ width: `${share * 100}%` }}
        />
      </div>
      <ul className="flex flex-wrap gap-1.5">
        {steps.map((s) => (
          <li
            key={s.label}
            className={cn(
              "flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs",
              s.met ? "border-transparent bg-[color-mix(in_oklab,var(--primary)_18%,transparent)]" : "text-muted-foreground",
            )}
          >
            {s.met ? <CheckIcon className="size-3 text-[var(--proof-proven)]" aria-label="met" /> : null}
            {s.label} <span className="num opacity-80">{s.detail}</span>
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">
        {share >= 0.9 && share < 1 ? "Almost there. " : ""}
        {proofLeft(p)}
      </p>
    </div>
  )
}

type Milestone = { id: string; icon: React.ReactNode; name: string; how: string; done: boolean }

/** Milestones from what the student did: unlocked or still ahead, never "lost". */
export function milestones(p: Points | undefined, proven: number, practising: number, almost: number): Milestone[] {
  const pts = p?.points ?? 0
  return [
    { id: "first", icon: <SparklesIcon />, name: "First points", how: "Pass any check", done: pts > 0 },
    { id: "five", icon: <TargetIcon />, name: "Five topics started", how: "Practise 5 topics", done: practising + proven >= 5 },
    { id: "run3", icon: <FlameIcon />, name: "Three-day run", how: "Pass a check on 3 days in a row", done: (p?.longest ?? 0) >= 3 },
    { id: "almost", icon: <TimerIcon />, name: "Nearly there", how: "Get a topic 90% of the way to proven", done: almost > 0 || proven > 0 },
    { id: "proven1", icon: <AwardIcon />, name: "First topic proven", how: "Meet the bar on one topic", done: proven >= 1 },
    { id: "pts500", icon: <SparklesIcon />, name: "500 points", how: "Keep passing checks", done: pts >= 500 },
    { id: "proven5", icon: <TrophyIcon />, name: "Five proven", how: "Prove 5 topics", done: proven >= 5 },
    { id: "run7", icon: <FlameIcon />, name: "A full week", how: "A 7-day run (one rest day is fine)", done: (p?.longest ?? 0) >= 7 },
  ]
}

export function Milestones({ items }: { items: Milestone[] }) {
  const n = items.filter((m) => m.done).length
  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle className="text-base">Milestones</CardTitle>
        <CardDescription>
          {n} of {items.length} unlocked. Each one comes from your answers.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="grid grid-cols-4 gap-2">
          {items.map((m) => (
            <li key={m.id} className="flex flex-col items-center gap-1 text-center" title={m.done ? m.name : `${m.name}: ${m.how}`}>
              <span
                className={cn(
                  "grid size-11 place-items-center rounded-full [&_svg]:size-5",
                  m.done ? "bg-[var(--proof-practising)] text-[#1B1400] shadow-[0_3px_0_0_color-mix(in_oklab,var(--proof-practising)_55%,black)]" : "bg-muted text-muted-foreground",
                )}
              >
                {m.done ? m.icon : <LockIcon />}
              </span>
              <span className={cn("text-[11px] leading-tight", !m.done && "text-muted-foreground")}>{m.name}</span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
