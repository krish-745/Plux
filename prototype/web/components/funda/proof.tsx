import { CircleCheckIcon, CircleDotIcon, CircleIcon, ContrastIcon, MessageCircleIcon, RotateCcwIcon } from "lucide-react"

import { cn } from "@/lib/utils"
import type { ProofState } from "@/lib/api"

// Status is never colour alone: each state has a word and an icon (ui-craft rule 9).
export const PROOF: Record<ProofState, { label: string; hint: string; icon: typeof CircleDotIcon; cls: string }> = {
  not_started: { label: "Not started", hint: "No checks yet.", icon: CircleIcon, cls: "text-proof-not-started" },
  you_said_so: {
    label: "You said so",
    hint: "You told us you know this. A quick check would prove it.",
    icon: MessageCircleIcon,
    cls: "text-proof-claimed",
  },
  practising: {
    label: "Practising",
    hint: "You've answered checks; the bar for proof isn't met yet.",
    icon: ContrastIcon,
    cls: "text-proof-practising",
  },
  proven: { label: "Proven", hint: "Your answers meet the bar for proof.", icon: CircleCheckIcon, cls: "text-proof-proven" },
  review_due: {
    label: "Review due",
    hint: "Proven before; it's time to check it still holds.",
    icon: RotateCcwIcon,
    cls: "text-proof-review",
  },
}

export function ProofBadge({ state, className }: { state: ProofState; className?: string }) {
  const p = PROOF[state] ?? PROOF.not_started
  const Icon = p.icon
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium whitespace-nowrap", p.cls, className)}>
      <Icon className="size-3.5" strokeWidth={1.5} aria-hidden />
      {p.label}
    </span>
  )
}
