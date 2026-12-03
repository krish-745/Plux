"use client"

import * as React from "react"
import { CheckIcon, ThumbsDownIcon, ThumbsUpIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { COPY } from "@/lib/copy"
import { post, type ChangeFeedback } from "@/lib/api"
import { useStudent } from "@/components/funda/student-context"

// S5: "Was this change right? Yes / Not this", one tap. The reason is optional and comes after the tap.
export function FeedbackBar({ version, initial }: { version: number; initial: ChangeFeedback | null | undefined }) {
  const { sid } = useStudent()
  const [fb, setFb] = React.useState<ChangeFeedback | null>(initial ?? null)
  const [busy, setBusy] = React.useState(false)
  const [reason, setReason] = React.useState(initial?.reason ?? "")
  const [error, setError] = React.useState(false)

  async function send(verdict: "yes" | "not_this", why?: string) {
    setBusy(true)
    setError(false)
    try {
      const r = await post<{ feedback: ChangeFeedback }>(`students/${sid}/changes/${version}/feedback`, {
        verdict,
        reason: why || undefined,
      })
      setFb(r.feedback)
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }

  const c = COPY.feedback
  return (
    <div className="flex w-full flex-col gap-2 border-t pt-3" aria-label={c.ask}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-medium" id={`fb-${version}`}>
          {c.ask}
        </span>
        <div role="group" aria-labelledby={`fb-${version}`} className="flex gap-1">
          <Button size="sm" variant={fb?.verdict === "yes" ? "default" : "outline"} disabled={busy} aria-pressed={fb?.verdict === "yes"} onClick={() => send("yes")}>
            <ThumbsUpIcon data-icon="inline-start" />
            {c.yes}
          </Button>
          <Button size="sm" variant={fb?.verdict === "not_this" ? "default" : "outline"} disabled={busy} aria-pressed={fb?.verdict === "not_this"} onClick={() => send("not_this")}>
            <ThumbsDownIcon data-icon="inline-start" />
            {c.notThis}
          </Button>
        </div>
      </div>
      {fb && (
        <p className="flex items-center gap-1 text-xs text-muted-foreground" role="status">
          <CheckIcon className="size-3.5" aria-hidden />
          {fb.verdict === "yes" ? c.thanksYes : c.thanksNotThis}
        </p>
      )}
      {fb?.verdict === "not_this" && (
        <div className="flex flex-col gap-2">
          <label htmlFor={`fbr-${version}`} className="text-xs text-muted-foreground">
            {c.reasonLabel}
          </label>
          <Textarea id={`fbr-${version}`} value={reason} maxLength={500} rows={2} onChange={(e) => setReason(e.target.value)} />
          <Button size="sm" variant="outline" className="self-start" disabled={busy} onClick={() => send("not_this", reason.trim())}>
            {c.send}
          </Button>
        </div>
      )}
      {error && (
        <p className="text-xs text-destructive" role="alert">
          {c.failed}
        </p>
      )}
    </div>
  )
}
