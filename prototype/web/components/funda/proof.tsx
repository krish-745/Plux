import { CircleDashedIcon, CircleDotIcon, CircleCheckIcon, MessageCircleIcon, RotateCcwIcon } from "lucide-react"

import { cn } from "@/lib/utils"
import type { ProofState } from "@/lib/api"

// Status is never colour alone: each state has a word and an icon (ui-craft rule 9).
export const PROOF: Record<ProofState, { label: string; hint: string; icon: typeof CircleDotIcon; cls: string }> = {
  not_started: { label: "Not started", hint: "No checks yet.", icon: CircleDashedIcon, cls: "text-proof-not-started" },
  you_said_so: {
    label: "You said so",
    hint: "You told us you know this. A quick check would prove it.",
    icon: MessageCircleIcon,
    cls: "text-proof-claimed",
  },
  practising: {
    label: "Practising",
    hint: "Working toward proof. A proven topic also returns here if a review doesn't hold.",
    icon: CircleDotIcon,
    cls: "text-proof-practising",
  },
  proven: { label: "Proven", hint: "Your answers met the bar. It stays proven until its next review is due.", icon: CircleCheckIcon, cls: "text-proof-proven" },
  review_due: {
    label: "Review due",
    hint: "Still proven. Time for a fresh question: pass to keep it proven, or it returns to Practising.",
    icon: RotateCcwIcon,
    cls: "text-proof-review",
  },
}

export function ProofBadge({ state, className }: { state: ProofState; className?: string }) {
  const p = PROOF[state] ?? PROOF.not_started
  const Icon = p.icon
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium whitespace-nowrap", p.cls, className)}>
      <Icon className="size-3.5" aria-hidden />
      {p.label}
    </span>
  )
}
