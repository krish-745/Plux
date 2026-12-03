"use client"

import * as React from "react"
import { BookmarkIcon, BrainIcon, GraduationCapIcon, SendHorizontalIcon } from "lucide-react"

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
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { post, type Action, type ConvRow, type Effort, type Turn } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import { useRunAction } from "@/components/funda/actions"
import { useStudent } from "@/components/funda/student-context"

type Row = {
  id: string
  role: "student" | "professor"
  text: string
  source?: string | null
  actions?: Action[]
  thinking?: string | null
  effort?: Effort | null
  reasoningTokens?: number | null
  saved?: Turn["memory_saved"]
}

const EFFORTS: { value: Effort; label: string }[] = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
]
const EFFORT_KEY = "funda.professor.effort"

function effortHint(e: Effort) {
  if (e === "low") return "Quick answers."
  if (e === "medium") return "Thinks it through first. Shows how it thought."
  return "Thinks longest. Can take up to a minute. Shows how it thought."
}

// The provider's reasoning summary uses **headings**; show them as plain lines.
function plainThinking(t: string) {
  return t.replace(/\*\*(.+?)\*\*/g, "$1").trim()
}

const STARTERS = ["Why did my plan change?", "What should I do next?", "Am I ready for my goal?", "What do I know?"]

function sourceWord(s?: string | null) {
  if (s === "llm") return "written by the model, checked against your plan"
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
  const [effort, setEffortState] = React.useState<Effort>("low")

  React.useEffect(() => {
    const saved = window.localStorage.getItem(EFFORT_KEY)
    if (saved === "low" || saved === "medium" || saved === "high") setEffortState(saved)
  }, [])
  const setEffort = (e: Effort) => {
    setEffortState(e)
    window.localStorage.setItem(EFFORT_KEY, e)
  }

  React.useEffect(() => {
    if (!conv.data) return
    setRows(
      conv.data.slice(-40).map((r, i) => ({
        id: `h${i}`,
        role: r.role,
        text: r.text,
        source: r.source,
        actions: [], // past actions aren't replayed; ask again to act
        thinking: r.reply?.thinking ?? null,
        effort: r.reply?.effort ?? null,
        reasoningTokens: r.reply?.reasoning_tokens ?? null,
        saved: r.reply?.memory_saved ?? [],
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
          effort,
          ...context,
        })
        setRows((r) => [
          ...r,
          {
            id: `p${Date.now()}`,
            role: "professor",
            text: out.text,
            source: out.source,
            actions: out.actions,
            thinking: out.thinking ?? null,
            effort: out.effort ?? null,
            reasoningTokens: out.reasoning_tokens ?? null,
            saved: out.memory_saved ?? [],
          },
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
    [busy, sid, context, effort]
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
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 pt-1">
            <span id="effort-label" className="text-xs font-medium text-muted-foreground">
              Thinking
            </span>
            <ToggleGroup
              aria-labelledby="effort-label"
              variant="outline"
              size="sm"
              value={[effort]}
              onValueChange={(v) => {
                const next = v[0]
                if (next === "low" || next === "medium" || next === "high") setEffort(next)
              }}
            >
              {EFFORTS.map((e) => (
                <ToggleGroupItem key={e.value} value={e.value} disabled={busy}>
                  {e.label}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            <span className="text-xs text-muted-foreground" aria-live="polite">
              {effortHint(effort)}
            </span>
          </div>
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
                        {m.role === "professor" && m.thinking && (
                          <details className="group rounded-md border border-dashed px-3 py-2 text-xs text-muted-foreground">
                            <summary className="flex cursor-pointer list-none items-center gap-1.5 font-medium select-none">
                              <BrainIcon className="size-3.5" aria-hidden />
                              <span className="group-open:hidden">Show how it thought</span>
                              <span className="hidden group-open:inline">Hide how it thought</span>
                              {m.reasoningTokens ? <span className="font-normal">· {m.reasoningTokens} reasoning tokens</span> : null}
                            </summary>
                            <p className="mt-2 whitespace-pre-line leading-relaxed">{plainThinking(m.thinking)}</p>
                          </details>
                        )}
                        {m.role === "professor" &&
                          !m.thinking &&
                          m.source === "llm" &&
                          (m.effort === "medium" || m.effort === "high") &&
                          !!m.reasoningTokens && (
                            <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                              <BrainIcon className="size-3.5" aria-hidden />
                              Thought for {m.reasoningTokens} reasoning tokens. The model didn&rsquo;t share its
                              reasoning this time.
                            </p>
                          )}
                        {m.role === "professor" && !!m.saved?.length && (
                          <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                            <BookmarkIcon className="size-3.5" aria-hidden />
                            Saved to memory: {m.saved.map((x) => x.description).join("; ")}
                          </p>
                        )}
                        {m.role === "professor" && sourceWord(m.source) && (
                          <MessageFooter>
                            {sourceWord(m.source)}
                            {m.source === "llm" && m.effort ? ` · ${m.effort} thinking` : ""}
                          </MessageFooter>
                        )}
                      </MessageContent>
                    </Message>
                  </MessageScrollerItem>
                ))}
                {busy && (
                  <MessageScrollerItem messageId="thinking">
                    <Marker>
                      <Spinner />
                      <MarkerContent>
                        {effort === "low" ? "Reading your plan and answers…" : "Reading your plan and answers, then thinking it through…"}
                      </MarkerContent>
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
