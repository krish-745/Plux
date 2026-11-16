"use client"

import * as React from "react"
import { GraduationCapIcon, SendHorizontalIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import { Marker, MarkerContent } from "@/components/ui/marker"
import { Message, MessageContent, MessageFooter, MessageHeader } from "@/components/ui/message"
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { post, type Action, type ConvRow, type Source, type Turn } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import { SourceChips } from "@/components/funda/source-chip"
import { useRunAction } from "@/components/funda/actions"
import { useStudent } from "@/components/funda/student-context"

type Row = { id: string; role: "student" | "professor"; text: string; source?: string | null; sources?: Source[]; actions?: Action[] }

const STARTERS = ["Why did my plan change?", "What should I do next?", "Am I ready for my goal?", "What do I know?"]

function sourceWord(s?: string | null) {
  if (s === "llm") return "worded by the model, checked against your plan"
  if (s === "rules" || s === "template") return "from your plan"
  return null
}

export function ProfessorDock() {
  const { sid, student, dockOpen, setDockOpen, pending, clearPending, context } = useStudent()
  const conv = useApi<ConvRow[]>(dockOpen ? `students/${sid}/conversation` : null)
  const [rows, setRows] = React.useState<Row[]>([])
  const [text, setText] = React.useState("")
  const [busy, setBusy] = React.useState(false)
  const [used, setUsed] = React.useState<Set<string>>(new Set())
  const session = React.useRef(Math.random().toString(36).slice(2, 10))
  const run = useRunAction()

  React.useEffect(() => {
    if (!conv.data) return
    setRows(
      conv.data.slice(-40).map((r, i) => ({
        id: `h${i}`,
        role: r.role,
        text: r.text,
        source: r.source,
        actions: [], // past actions aren't replayed; ask again to act
      }))
    )
  }, [conv.data])

  const send = React.useCallback(
    async (t: string) => {
      const q = t.trim()
      if (!q || busy) return
      setText("")
      setBusy(true)
      setRows((r) => [...r, { id: `s${Date.now()}`, role: "student", text: q }])
      try {
        const out = await post<Turn>("professor/turn", {
          student_id: sid,
          text: q,
          session_id: session.current,
          ...context,
        })
        setRows((r) => [
          ...r,
          { id: `p${Date.now()}`, role: "professor", text: out.text, source: out.source, sources: out.sources, actions: out.actions },
        ])
      } catch (e) {
        setRows((r) => [
          ...r,
          { id: `e${Date.now()}`, role: "professor", text: `I couldn't answer that just now: ${(e as Error).message}` },
        ])
      } finally {
        setBusy(false)
      }
    },
    [busy, sid, context]
  )

  React.useEffect(() => {
    if (dockOpen && pending && !conv.loading) {
      send(pending)
      clearPending()
    }
  }, [dockOpen, pending, conv.loading, send, clearPending])

  return (
    <Sheet open={dockOpen} onOpenChange={setDockOpen}>
      <SheetContent side="right" className="w-full gap-0 p-0 sm:max-w-md">
        <SheetHeader className="border-b">
          <SheetTitle className="flex items-center gap-2 font-heading text-lg">
            <GraduationCapIcon className="size-5" aria-hidden /> The Professor
          </SheetTitle>
          <SheetDescription>
            Ask about your plan, a topic or a change. It can suggest a change; only you can approve it.
          </SheetDescription>
        </SheetHeader>

        <MessageScrollerProvider autoScroll>
          <MessageScroller className="flex-1">
            <MessageScrollerViewport className="px-4">
              <MessageScrollerContent className="gap-4 py-4">
                {conv.loading && rows.length === 0 && (
                  <MessageScrollerItem messageId="loading">
                    <Marker>
                      <Spinner />
                      <MarkerContent>Loading your conversation…</MarkerContent>
                    </Marker>
                  </MessageScrollerItem>
                )}
                {!conv.loading && rows.length === 0 && (
                  <MessageScrollerItem messageId="hello">
                    <Marker variant="separator">
                      <MarkerContent>
                        {student ? `Hi. I can see your plan toward ${student.goal.toLowerCase()} and every answer behind it.` : "Hi."}
                      </MarkerContent>
                    </Marker>
                  </MessageScrollerItem>
                )}
                {rows.map((m) => (
                  <MessageScrollerItem key={m.id} messageId={m.id} scrollAnchor={m.role === "student"}>
                    <Message align={m.role === "student" ? "end" : "start"}>
                      <MessageContent>
                        {m.role === "professor" && <MessageHeader>Professor</MessageHeader>}
                        <Bubble variant={m.role === "student" ? "default" : "secondary"}>
                          <BubbleContent className="whitespace-pre-line">{m.text}</BubbleContent>
                        </Bubble>
                        {!!m.actions?.length && (
                          <div className="flex flex-wrap gap-2">
                            {m.actions.map((a, i) => {
                              const k = `${m.id}-${i}`
                              const done = used.has(m.id)
                              return (
                                <Button
                                  key={k}
                                  size="sm"
                                  variant={a.type === "dismiss" ? "ghost" : i === 0 ? "default" : "outline"}
                                  disabled={done}
                                  onClick={async () => {
                                    setUsed((u) => new Set(u).add(m.id))
                                    await run(a)
                                  }}
                                >
                                  {a.label}
                                </Button>
                              )
                            })}
                          </div>
                        )}
                        {m.role === "professor" && <SourceChips sources={m.sources} />}
                        {m.role === "professor" && sourceWord(m.source) && (
                          <MessageFooter>{sourceWord(m.source)}</MessageFooter>
                        )}
                      </MessageContent>
                    </Message>
                  </MessageScrollerItem>
                ))}
                {busy && (
                  <MessageScrollerItem messageId="thinking">
                    <Marker>
                      <Spinner />
                      <MarkerContent>Reading your plan and answers…</MarkerContent>
                    </Marker>
                  </MessageScrollerItem>
                )}
              </MessageScrollerContent>
            </MessageScrollerViewport>
            <MessageScrollerButton />
          </MessageScroller>
        </MessageScrollerProvider>

        <div className="flex flex-col gap-2 border-t p-4">
          <div className="flex flex-wrap gap-1.5">
            {STARTERS.map((s) => (
              <Badge
                key={s}
                variant="outline"
                render={<button type="button" onClick={() => send(s)} disabled={busy} />}
                className="cursor-pointer"
              >
                {s}
              </Badge>
            ))}
          </div>
          <form
            className="flex items-end gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              send(text)
            }}
          >
            <label htmlFor="dock-input" className="sr-only">
              Ask the Professor
            </label>
            <Textarea
              id="dock-input"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault()
                  send(text)
                }
              }}
              placeholder="e.g. explain Kruskal's algorithm"
              rows={2}
              className="min-h-0 resize-none"
              maxLength={800}
            />
            <Button type="submit" size="icon-lg" disabled={busy || !text.trim()} aria-label="Send">
              {busy ? <Spinner /> : <SendHorizontalIcon />}
            </Button>
          </form>
        </div>
      </SheetContent>
    </Sheet>
  )
}
