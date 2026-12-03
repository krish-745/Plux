"use client"

// Success moments, all computed from the answer record (no stored badges): a topic just proven, how close a topic is
// to proof, and milestones. Lines are fixed templates; nothing here nags or counts down (PRN-08).

import * as React from "react"
import {
  AwardIcon,
  CalendarDaysIcon,
  CircleCheckIcon,
  CoinsIcon,
  GaugeIcon,
  ListChecksIcon,
  LockIcon,
  TargetIcon,
} from "lucide-react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import type { Points } from "@/lib/api"
import { cn } from "@/lib/utils"

/** Kept for older callers: there is no confetti any more (the proof receipt is the moment). */
export function Confetti() {
  return null
}

/** The proof receipt: the session's peak, shown when a submit turns a topic proven. Crisp, like a passing CI check. */
export function ProvenNow({ topics }: { topics: { id: string; name: string }[] }) {
  if (!topics.length) return null
  return (
    <div
      role="status"
      className="overflow-hidden rounded-md border border-[color-mix(in_oklab,var(--proof-proven)_40%,var(--border))] bg-card motion-safe:animate-[fade-up_200ms_var(--ease-out)]"
    >
      <ul className="divide-y">
        {topics.map((t) => (
          <li key={t.id} className="flex min-h-10 items-center gap-2.5 px-3 py-2">
            <CircleCheckIcon className="size-4 shrink-0 text-[var(--proof-proven)]" strokeWidth={2} aria-hidden />
            <p className="min-w-0 flex-1 text-sm font-semibold">
              <span className="text-[var(--proof-proven)]">Proven:</span> {t.name}
            </p>
            <span className="hidden shrink-0 font-mono text-xs text-muted-foreground sm:inline">{t.id}</span>
          </li>
        ))}
      </ul>
      <div className="flex flex-col gap-1 border-t bg-muted/40 px-3 py-2">
        <p className="font-mono text-xs text-muted-foreground">
          enough checks ✓ · different questions right ✓ · ability ≥ bar ✓
        </p>
        <p className="text-xs text-muted-foreground">
          The plan stops re-teaching {topics.length === 1 ? "this" : "these"} and moves on. One quick review comes back
          later so it sticks.
        </p>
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
  if (!left.length) return "Every condition is met."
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
        <span className="font-mono font-medium">{Math.round(share * 100)}%</span>
      </div>
      <div className="h-1 overflow-hidden rounded-[2px] bg-muted">
        <div
          className={cn(
            "h-full rounded-[2px] transition-[width] duration-200 ease-out",
            share >= 1 ? "bg-[var(--proof-proven)]" : "bg-[var(--proof-practising)]",
          )}
          style={{ width: `${share * 100}%` }}
        />
      </div>
      <ul className="flex flex-wrap gap-1.5">
        {steps.map((s) => (
          <li
            key={s.label}
            className={cn(
              "flex items-center gap-1 rounded-[4px] border px-1.5 py-0.5 text-xs",
              !s.met && "text-muted-foreground",
            )}
          >
            {s.met ? (
              <CircleCheckIcon className="size-3 text-[var(--proof-proven)]" strokeWidth={2} aria-label="met" />
            ) : (
              <span className="size-3 rounded-full border border-current opacity-60" aria-label="not met yet" />
            )}
            {s.label} <span className="font-mono">{s.detail}</span>
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">
        {share >= 0.9 && share < 1 ? "Close. " : ""}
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
    { id: "first", icon: <CoinsIcon />, name: "First points", how: "Pass any check", done: pts > 0 },
    { id: "five", icon: <TargetIcon />, name: "5 topics started", how: "Practise 5 topics", done: practising + proven >= 5 },
    { id: "run3", icon: <CalendarDaysIcon />, name: "3 active days in a row", how: "Pass a check on 3 days in a row", done: (p?.longest ?? 0) >= 3 },
    { id: "almost", icon: <GaugeIcon />, name: "90% to proven", how: "Get one topic 90% of the way to proven", done: almost > 0 || proven > 0 },
    { id: "proven1", icon: <CircleCheckIcon />, name: "First topic proven", how: "Meet the bar on one topic", done: proven >= 1 },
    { id: "pts500", icon: <CoinsIcon />, name: "500 pts", how: "Keep passing checks", done: pts >= 500 },
    { id: "proven5", icon: <ListChecksIcon />, name: "5 topics proven", how: "Prove 5 topics", done: proven >= 5 },
    { id: "run7", icon: <AwardIcon />, name: "7 active days in a row", how: "A 7-day run (one rest day is fine)", done: (p?.longest ?? 0) >= 7 },
  ]
}

export function Milestones({ items }: { items: Milestone[] }) {
  const n = items.filter((m) => m.done).length
  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle className="text-base">Milestones</CardTitle>
        <CardDescription>
          <span className="font-mono">
            {n} of {items.length}
          </span>{" "}
          unlocked. Each one comes from your answers.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="grid gap-x-4">
          {items.map((m) => (
            <li key={m.id} className="flex min-h-9 items-center gap-2.5 border-b py-1.5 text-sm">
              <span
                className={cn(
                  "grid size-6 shrink-0 place-items-center rounded-[4px] border [&_svg]:size-3.5",
                  m.done ? "bg-muted text-foreground" : "border-dashed text-muted-foreground",
                )}
                aria-hidden
              >
                {m.done ? m.icon : <LockIcon />}
              </span>
              <span className="min-w-0 flex-1">
                <span className={cn("block leading-tight", m.done ? "font-medium" : "text-muted-foreground")}>{m.name}</span>
                {!m.done && <span className="block text-xs leading-tight text-muted-foreground">{m.how}</span>}
              </span>
              <span className={cn("shrink-0 text-xs", m.done ? "text-[var(--proof-proven)]" : "text-muted-foreground")}>
                {m.done ? "Unlocked" : "Locked"}
              </span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
