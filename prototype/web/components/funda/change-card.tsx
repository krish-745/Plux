"use client"

import * as React from "react"
import { MessageCircleQuestionIcon, MinusIcon, PlusIcon, SparklesIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { api, type Change } from "@/lib/api"
import { useStudent } from "@/components/funda/student-context"
import { FeedbackBar } from "@/components/funda/feedback-bar"

type Named = { id: string; name: string }
type ChangeWithNames = Change & {
  named?: { added: Named[]; removed: Named[]; inserted: Named[]; pruned: Named[] }
}

function DiffRow({ sign, label, items }: { sign: "+" | "-"; label: string; items: Named[] }) {
  if (!items.length) return null
  const Icon = sign === "+" ? PlusIcon : MinusIcon
  return (
    <div className="flex flex-col gap-1.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <ul className="flex flex-wrap gap-1.5">
        {items.slice(0, 8).map((x) => (
          <li key={x.id}>
            <Badge variant={sign === "+" ? "secondary" : "outline"}>
              <Icon data-icon="inline-start" aria-label={sign === "+" ? "added" : "removed"} />
              {x.id !== x.name && /^[A-Z]{2,}\d/.test(x.id) ? `${x.id} ${x.name}` : x.name}
            </Badge>
          </li>
        ))}
        {items.length > 8 && <li className="text-xs text-muted-foreground">and {items.length - 8} more</li>}
      </ul>
    </div>
  )
}

export function ChangeCard({ change, compact = false }: { change: ChangeWithNames; compact?: boolean }) {
  const { sid, ask } = useStudent()
  // The template words show at once; the model's words replace them when they arrive (never blocking).
  const [fetched, setFetched] = React.useState<{ v: number; text: string; source: string } | null>(null)
  const mine = fetched?.v === change.version ? fetched : null
  const text = mine?.text || change.text
  const source = mine?.source ?? change.source
  const waiting = change.pending_words && !mine
  // The engine appends what the catalogue can't cover. It's true and required, but long: keep it one tap away.
  const cut = text.search(/ (Coverage of |The catalogue has nothing on)/)
  const main = cut > 0 ? text.slice(0, cut) : text
  const coverage = cut > 0 ? text.slice(cut + 1) : ""

  React.useEffect(() => {
    if (!change.pending_words) return
    let live = true
    api<{ text: string; source: string }>(`students/${sid}/changes/${change.version}/explanation`)
      .then((r) => live && setFetched({ v: change.version, text: r.text, source: r.source }))
      .catch(() => live && setFetched({ v: change.version, text: change.text, source: change.source }))
    return () => {
      live = false
    }
  }, [change.version, change.pending_words, change.text, change.source, sid])

  const n = change.named
  const initial = change.initial
  return (
    <Card size={compact ? "sm" : undefined} className="animate-in fade-in-0 slide-in-from-bottom-1 duration-300">
      <CardHeader>
        <CardTitle className="font-heading text-base">
          {initial ? "Your first plan" : `Plan changed: version ${change.version}`}
        </CardTitle>
        <CardDescription>{change.why}</CardDescription>
        <CardAction>
          <Badge variant="outline" className="num">
            v{change.version}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {n && !compact && (
          <>
            <DiffRow sign="+" label="Courses added" items={n.added} />
            <DiffRow sign="-" label="Courses dropped" items={n.removed} />
            <DiffRow sign="+" label="Topics added to your weeks" items={n.inserted} />
            <DiffRow sign="-" label="Topics taken off" items={n.pruned} />
          </>
        )}
        {waiting ? (
          <div className="flex flex-col gap-2" role="status" aria-label="Writing the explanation">
            <p className="line-clamp-4 text-sm text-muted-foreground">{main}</p>
            <Skeleton className="h-3 w-2/3" />
          </div>
        ) : (
          <p className={compact ? "line-clamp-3 text-sm" : "text-sm"}>{main}</p>
        )}
        {coverage && !compact && (
          <details className="group rounded-lg border px-3 py-2 text-sm">
            <summary className="cursor-pointer text-muted-foreground select-none">What this plan can&apos;t cover yet</summary>
            <p className="mt-2 max-h-48 overflow-y-auto text-xs text-muted-foreground">{coverage}</p>
          </details>
        )}
      </CardContent>
      <CardFooter className="flex flex-wrap items-center justify-between gap-2">
        {!initial && !compact && <FeedbackBar version={change.version} initial={change.feedback} />}
        <span className="flex items-center gap-1 text-xs text-muted-foreground">
          {source === "llm" ? (
            <>
              <SparklesIcon className="size-3.5" aria-hidden /> Worded by the model; every number checked against
              the plan
            </>
          ) : (
            "Written from the plan's own record"
          )}
        </span>
        <Button size="sm" variant="ghost" onClick={() => ask(`Why did my plan change to version ${change.version}?`)}>
          <MessageCircleQuestionIcon data-icon="inline-start" />
          Ask why
        </Button>
      </CardFooter>
    </Card>
  )
}
