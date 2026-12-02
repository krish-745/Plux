"use client"

// The lesson screen for open_lesson (prototype/api/v2tools/open_lesson.py). It shows the handoff the tool built: the
// card, the level, the page it came from, and Plux's own plan (what the student should get, the steps in order, the
// question to end on). The board lesson that plays this plan is not built yet.
// TODO(open_lesson-teach): render the runner's scene here (Plux typing on the board) once handoff.run carries one.

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowRightIcon, BookOpenIcon, MessageCircleIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { BuddySays } from "@/components/funda/buddy"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { LESSON_KEY, type Handoff } from "@/components/funda/tool-cards"
import { TOOL_COPY } from "@/lib/tool-copy"

const C = TOOL_COPY.lesson

const noSubscribe = () => () => {}

function rawHandoff(card: string): string | null {
  try {
    return sessionStorage.getItem(LESSON_KEY(card))
  } catch {
    return null
  }
}

function parse(raw: string | null): Handoff | null {
  try {
    return raw ? (JSON.parse(raw) as Handoff) : null
  } catch {
    return null
  }
}

export default function LessonPage() {
  const { sid, card: param } = useParams<{ sid: string; card: string }>()
  const card = decodeURIComponent(param)
  const { ask, setDockOpen } = useStudent()
  // the tab's own storage, read on the client only ("" on the server, so nothing renders until it's read)
  const raw = React.useSyncExternalStore(noSubscribe, () => rawHandoff(card), () => "")
  const h = React.useMemo(() => (raw === "" ? undefined : parse(raw)), [raw])
  useDockContext({ screen: "lesson", topic: card })

  if (h === undefined) return null

  const back = (
    <Button nativeButton={false} render={<Link href={`/s/${sid}`} />} variant="outline" className="self-start">
      {C.backToday} <ArrowRightIcon />
    </Button>
  )

  if (!h)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <BuddySays mood="think" size={80}>{C.lost}</BuddySays>
        {back}
      </div>
    )

  const ins = h.instructions ?? {}
  const steps = (ins.steps as string[] | null) ?? []
  const teachInChat = () => {
    setDockOpen(true)
    ask(`${C.askInChat}: ${h.name ?? card}`)
  }

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5 py-4">
      <div className="flex flex-col gap-1">
        <p className="flex items-center gap-2 text-sm text-muted-foreground">
          <BookOpenIcon className="size-4" aria-hidden /> {TOOL_COPY.lesson.card}
          {h.level && <Badge variant="secondary">{C.level[h.level] ?? h.level}</Badge>}
        </p>
        <h1 className="text-2xl font-bold text-balance">{h.name ?? card}</h1>
      </div>

      <Card>
        <CardHeader>
          {ins.goal && (
            <>
              <CardDescription>{C.goal}</CardDescription>
              <CardTitle className="text-base text-pretty">{String(ins.goal)}</CardTitle>
            </>
          )}
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {!!steps.length && (
            <div>
              <p className="mb-1 text-sm font-medium">{C.steps}</p>
              <ol className="flex list-decimal flex-col gap-1 pl-5 text-sm text-pretty">
                {steps.map((s, k) => (
                  <li key={k}>{s}</li>
                ))}
              </ol>
            </div>
          )}
          {ins.check && (
            <div>
              <p className="mb-1 text-sm font-medium">{C.check}</p>
              <p className="text-sm text-pretty text-muted-foreground">{String(ins.check)}</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* The board goes here once the lesson runner exists. */}
      <div className="flex flex-col gap-3 rounded-2xl border border-dashed px-4 py-5" aria-live="polite">
        <BuddySays mood="think">{C.notBuilt}</BuddySays>
        <Button className="self-start" onClick={teachInChat}>
          <MessageCircleIcon /> {C.askInChat}
        </Button>
      </div>
      {back}
    </div>
  )
}
