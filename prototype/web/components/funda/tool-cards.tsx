"use client"

// The LLM v2 tools' cards in a reply (prototype/api/v2tools): forget's "Forget this?" card, show_cards' cards and map,
// open_lesson's lesson card and start_modality's card. Each arrives as an entry in the reply's actions (a `show` event
// with `kind` and `data`, or `forget_memory`); code filled every field, the model wrote none of the numbers.

import * as React from "react"
import { useRouter } from "next/navigation"
import {
  ArrowRightIcon,
  BookOpenIcon,
  CircleCheckIcon,
  CircleDashedIcon,
  CircleDotIcon,
  ClockIcon,
  RotateCcwIcon,
  Trash2Icon,
  TrophyIcon,
} from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { useRunAction } from "@/components/funda/actions"
import { useStudent } from "@/components/funda/student-context"
import { del, type Action } from "@/lib/api"
import { refreshAll } from "@/lib/use-api"
import { TOOL_COPY } from "@/lib/tool-copy"
import { isWide } from "@/lib/use-wide"
import { cn } from "@/lib/utils"

const T = TOOL_COPY

/** An action entry that one of the v2 tools put in the reply. */
export type ToolAction = Action & { kind?: string; data?: unknown; confirm?: string }

export type SkillCard = { id: string; name: string; proof_word: string }
export type MapNode = SkillCard & { side: "center" | "before" | "after"; step: number }
export type MapData = {
  skill: string
  nodes: MapNode[]
  edges: { src: string; dst: string; type: string; status: string }[]
  before_total?: number
  after_total?: number
}
export type Handoff = {
  tool: string
  card: string | null
  name?: string
  level?: string | null
  kind?: string
  context?: { page: Record<string, string>; focused: { kind: string; id: string } | null }
  instructions: Record<string, string | string[] | number | null>
  todo?: string | null
  run?: Record<string, unknown> | null
}

const SHOW_KINDS = new Set(["cards", "map", "lesson", "modality"])

export function isToolCard(a: Action): boolean {
  const t = a as ToolAction
  return t.type === "forget_memory" || (t.type === "show" && SHOW_KINDS.has(t.kind ?? ""))
}

export function ToolCard({ action }: { action: Action }) {
  const a = action as ToolAction
  if (a.type === "forget_memory") return <ForgetCard action={a} />
  if (a.kind === "cards") return <CardsView cards={(a.data as { cards: SkillCard[] }).cards} />
  if (a.kind === "map") return <MapView data={a.data as MapData} />
  if (a.kind === "lesson") return <LessonCard h={a.data as Handoff} />
  if (a.kind === "modality") return <ModalityCard h={a.data as Handoff} />
  return null
}

// ---- proof words: a word and an icon, never colour alone (ui-craft rule 9); the same tokens as ProofBadge ----

const WORD: Record<string, { icon: typeof CircleDotIcon; cls: string }> = {
  Proven: { icon: CircleCheckIcon, cls: "text-proof-proven" },
  Shaky: { icon: RotateCcwIcon, cls: "text-proof-review" },
  "In progress": { icon: CircleDotIcon, cls: "text-proof-practising" },
  "Not started": { icon: CircleDashedIcon, cls: "text-proof-not-started" },
}

export function ProofWord({ word, className }: { word: string; className?: string }) {
  const w = WORD[word] ?? WORD["Not started"]
  const Icon = w.icon
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium whitespace-nowrap", w.cls, className)}>
      <Icon className="size-3.5" aria-hidden />
      {T.proof[word] ?? word}
    </span>
  )
}

// ---- forget: only the student forgets; nothing is deleted until this tap ----

function ForgetCard({ action }: { action: ToolAction }) {
  const { sid } = useStudent()
  const [state, setState] = React.useState<"ask" | "working" | "done" | "kept" | "gone" | "failed">("ask")
  const id = String((action.payload as Record<string, unknown> | undefined)?.id ?? "")
  const what = (action.confirm ?? "").replace(/^Forget this\?\s*/, "")

  async function forget() {
    setState("working")
    try {
      await del(`students/${sid}/memory/${id}`)
      setState("done")
      refreshAll()
    } catch (e) {
      setState(/404|no such memory/i.test((e as Error).message) ? "gone" : "failed")
    }
  }

  return (
    <Card size="sm" className="max-w-sm">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-sm">
          <Trash2Icon className="size-4 text-muted-foreground" aria-hidden /> {T.forget.title}
        </CardTitle>
        {what && <CardDescription className="text-pretty">{what}</CardDescription>}
      </CardHeader>
      <CardFooter className="gap-2">
        {state === "ask" || state === "working" || state === "failed" ? (
          <>
            <Button size="sm" variant="destructive" disabled={state === "working"} onClick={forget}>
              {state === "working" ? T.forget.working : T.forget.yes}
            </Button>
            <Button size="sm" variant="ghost" disabled={state === "working"} onClick={() => setState("kept")}>
              {T.forget.no}
            </Button>
            {state === "failed" && (
              <span role="alert" className="text-xs text-destructive">
                {T.forget.failed}
              </span>
            )}
          </>
        ) : (
          <p role="status" className="text-sm text-muted-foreground">
            {state === "done" ? T.forget.done : state === "gone" ? T.forget.gone : T.forget.kept}
          </p>
        )}
      </CardFooter>
    </Card>
  )
}

// ---- show_cards: cards ----

function CardsView({ cards }: { cards: SkillCard[] }) {
  const run = useRunAction()
  return (
    <div className="flex max-w-sm flex-col gap-2" aria-label={T.cards.title}>
      {cards.map((c) => (
        <div key={c.id} className="flex items-center gap-3 rounded-xl border bg-card px-3 py-2">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">{c.name}</p>
            <ProofWord word={c.proof_word} />
          </div>
          <Button size="sm" variant="outline" onClick={() => run({ type: "practise", label: T.cards.practise, payload: { topic: c.id } })}>
            {T.cards.practise}
          </Button>
        </div>
      ))}
    </div>
  )
}

// ---- show_cards: the map around one skill (DAT-05), what feeds it and what leans on it ----

function MapSide({ title, nodes, total }: { title: string; nodes: MapNode[]; total: number }) {
  const run = useRunAction()
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <p className="text-xs font-medium text-muted-foreground">{title}</p>
      {!nodes.length && <p className="text-xs text-muted-foreground">{T.map.none}</p>}
      {nodes.map((n) => (
        <button
          key={n.id}
          type="button"
          onClick={() => run({ type: "practise", label: T.cards.practise, payload: { topic: n.id } })}
          className={cn(
            "flex flex-col items-start rounded-lg border bg-card px-2 py-1.5 text-left transition-[background-color,transform] duration-150 ease-out hover:bg-muted focus-visible:outline-2 focus-visible:outline-ring active:scale-[0.96] motion-reduce:transition-none motion-reduce:active:scale-100",
            n.step === 2 && "ml-3 border-dashed",
          )}
        >
          <span className="w-full truncate text-xs font-semibold">{n.name}</span>
          <span className="flex items-center gap-2">
            <ProofWord word={n.proof_word} />
            {n.step === 2 && <span className="text-[0.7rem] text-muted-foreground">{T.map.step2}</span>}
          </span>
        </button>
      ))}
      {total > nodes.length && <p className="text-xs text-muted-foreground tabular-nums">{T.map.more(total - nodes.length)}</p>}
    </div>
  )
}

function MapView({ data }: { data: MapData }) {
  const center = data.nodes.find((n) => n.side === "center")
  const before = data.nodes.filter((n) => n.side === "before")
  const after = data.nodes.filter((n) => n.side === "after")
  const hedge = data.edges.some((e) => e.status !== "reviewed")
  return (
    <Card size="sm" className="max-w-md">
      <CardHeader>
        <CardTitle className="text-sm text-balance">{T.map.title(center?.name ?? data.skill)}</CardTitle>
        {center && <ProofWord word={center.proof_word} />}
      </CardHeader>
      <CardContent className="grid grid-cols-2 gap-3">
        <MapSide title={T.map.before} nodes={before} total={data.before_total ?? before.length} />
        <MapSide title={T.map.after} nodes={after} total={data.after_total ?? after.length} />
      </CardContent>
      {hedge && (
        <CardFooter>
          <p className="text-xs text-pretty text-muted-foreground">{T.map.hedge}</p>
        </CardFooter>
      )}
    </Card>
  )
}

// ---- open_lesson: the card in the reply; the lesson screen reads the same handoff ----

export const LESSON_KEY = (card: string) => `funda.lesson.${card}`

function LessonCard({ h }: { h: Handoff }) {
  const router = useRouter()
  const { sid, setDockOpen } = useStudent()
  const goal = h.instructions?.goal as string | null
  function open() {
    try {
      sessionStorage.setItem(LESSON_KEY(h.card ?? ""), JSON.stringify(h))
    } catch {
      // private mode: the lesson screen shows its empty state and offers the chat
    }
    if (!isWide()) setDockOpen(false)
    router.push(`/s/${sid}/lesson/${encodeURIComponent(h.card ?? "")}`)
  }
  return (
    <Card size="sm" className="max-w-sm">
      <CardHeader>
        <CardDescription className="flex items-center gap-1.5">
          <BookOpenIcon className="size-3.5" aria-hidden /> {T.lesson.card}
          {h.level && <Badge variant="secondary">{T.lesson.level[h.level] ?? h.level}</Badge>}
        </CardDescription>
        <CardTitle className="text-sm text-balance">{h.name ?? h.card}</CardTitle>
        {goal && <p className="text-xs text-pretty text-muted-foreground">{goal}</p>}
      </CardHeader>
      <CardFooter>
        <Button size="sm" onClick={open}>
          {T.lesson.open} <ArrowRightIcon />
        </Button>
      </CardFooter>
    </Card>
  )
}

// ---- start_modality: a card the student taps to start; the session runner isn't built yet ----

const MODALITY_ICON: Record<string, typeof ClockIcon> = { M3: ClockIcon, M4: TrophyIcon }

function ModalityCard({ h }: { h: Handoff }) {
  const { ask } = useStudent()
  const ins = h.instructions ?? {}
  const focus = (ins.focus as string[] | null) ?? []
  const rubric = (ins.rubric as string[] | null) ?? []
  const minutes = ins.minutes as number | null
  const ready = !!h.run?.session_id
  const Icon = MODALITY_ICON[h.kind ?? ""] ?? CircleDotIcon
  return (
    <Card size="sm" className="max-w-sm">
      <CardHeader>
        <CardDescription className="flex items-center gap-1.5">
          <Icon className="size-3.5" aria-hidden /> {T.modality.card}
          {minutes ? <span className="tabular-nums">· {T.modality.minutes(minutes)}</span> : null}
        </CardDescription>
        <CardTitle className="text-sm">{h.name}</CardTitle>
        {ins.setup && <p className="text-xs text-pretty text-muted-foreground">{String(ins.setup)}</p>}
      </CardHeader>
      {(!!focus.length || !!rubric.length) && (
        <CardContent className="flex flex-col gap-2 text-xs">
          {!!focus.length && (
            <div>
              <p className="font-medium">{T.modality.focus}</p>
              <ul className="list-disc pl-4 text-muted-foreground">
                {focus.map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
            </div>
          )}
          {!!rubric.length && (
            <div>
              <p className="font-medium">{T.modality.rubric}</p>
              <p className="text-muted-foreground">{rubric.join(" · ")}</p>
            </div>
          )}
        </CardContent>
      )}
      <CardFooter className="flex-wrap gap-2">
        {/* TODO(start_modality-run): Start opens the session once the runner returns a session_id */}
        <Button size="sm" disabled={!ready}>
          {T.modality.start}
        </Button>
        {!ready && (
          <>
            <span className="text-xs text-muted-foreground">{T.modality.notBuilt}</span>
            <Button size="sm" variant="outline" onClick={() => ask(T.modality.insteadAsk)}>
              {T.modality.instead}
            </Button>
          </>
        )}
      </CardFooter>
    </Card>
  )
}
