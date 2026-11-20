"use client"

import * as React from "react"
import { ChevronRightIcon, GraduationCapIcon, HistoryIcon, MicIcon, PlusIcon, SendHorizontalIcon, SquareIcon } from "lucide-react"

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
import {
  api,
  post,
  streamTurn,
  type Action,
  type Effort,
  type Nudge,
  type ProposalCard,
  type Resume,
  type Source,
  type Thread,
  type ThreadListRow,
  type Turn,
  type TurnRow,
} from "@/lib/api"
import { COPY } from "@/lib/copy"
import { SourceChips } from "@/components/funda/source-chip"
import { useRunAction } from "@/components/funda/actions"
import { useStudent } from "@/components/funda/student-context"
import { useSpeech } from "@/lib/speech/use-speech"

type Row = {
  id: string
  dbId?: number | null
  role: "student" | "professor" | "code"
  kind: "main" | "aside" | "note"
  text: string
  source?: string | null
  sources?: Source[]
  actions?: Action[]
  resume?: Resume | null
  status?: string | null // while streaming: the status label until the first sentence
  streaming?: boolean
  saved?: boolean
  used?: { id: number; description: string }[]
  proposal?: ProposalCard | null
  declining?: boolean
  thinking?: string | null // the model's own working, streamed before the answer
  thinkingOpen?: boolean // open while it streams, folded once the answer starts; the student can reopen it
}

const EFFORTS: Effort[] = ["low", "medium", "high"]
const EFFORT_KEY = "funda.professor.effort"

const STARTERS = ["Why did my plan change?", "What should I do next?", "Am I ready for my goal?", "What do I know?"]

function sourceWord(s?: string | null) {
  if (s === "llm") return "worded by the model, checked against your plan"
  if (s === "rules" || s === "template") return "from your plan"
  return null
}

function uuid() {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now().toString(36)}${Math.random().toString(36).slice(2)}`
}

function proposalActions(id: number): Action[] {
  return [
    { type: "approve_proposal", label: COPY.changes.approve, payload: { id: String(id) } },
    { type: "decline_proposal", label: COPY.changes.notThis, payload: { id: String(id) } },
    { type: "ask", label: COPY.changes.tellMore, payload: { text: "Tell me more about this change" } },
  ]
}

function fromRow(r: TurnRow, open: Set<number>): Row {
  const p = r.reply?.proposal ?? null
  // Part 4 §4.3 step 8: a proposal still waiting gets its buttons back after a reload; past answers don't replay
  const actions = p && !p.applied && open.has(p.id) ? proposalActions(p.id) : []
  return {
    id: `h${r.id}`,
    dbId: r.id,
    role: r.role,
    kind: r.kind ?? "main",
    text: r.text,
    source: r.source,
    sources: r.reply?.sources,
    resume: r.reply?.resume ?? null,
    proposal: p,
    actions,
    thinking: r.reply?.thinking ?? null,
  }
}

/** The resume target as an action the dock already knows how to run. */
function resumeAction(r: Resume): Action {
  const s = r.target.screen
  if (s === "practise") return { type: "back", label: r.label }
  if (s === "plan") return { type: "open", label: r.label, target: r.target.view ? `plan?tab=${r.target.view}` : "plan" }
  if (s === "you") return { type: "open", label: r.label, target: "you" }
  return { type: "open", label: r.label, target: "today" }
}

export function ProfessorDock() {
  const { sid, student, dockOpen, setDockOpen, pending, clearPending, context } = useStudent()
  const [thread, setThread] = React.useState<Thread | null>(null)
  const [rows, setRows] = React.useState<Row[]>([])
  const [loading, setLoading] = React.useState(false)
  const [text, setText] = React.useState("")
  const [busy, setBusy] = React.useState(false)
  const [used, setUsed] = React.useState<Set<string>>(new Set())
  const [hideAsides, setHideAsides] = React.useState(false)
  const [showSummary, setShowSummary] = React.useState(false)
  const [list, setList] = React.useState<ThreadListRow[] | null>(null)
  const [nudges, setNudges] = React.useState<Nudge[]>([])
  const queued = React.useRef<string[]>([]) // typed while a turn streams: sent after its final event
  const [effort, setEffortState] = React.useState<Effort>("low")
  React.useEffect(() => {
    const saved = window.localStorage.getItem(EFFORT_KEY)
    if (saved === "low" || saved === "medium" || saved === "high") setEffortState(saved)
  }, [])
  const setEffort = (e: Effort) => {
    setEffortState(e)
    window.localStorage.setItem(EFFORT_KEY, e)
  }
  // Part 5 v3: the voice agent. The card in focus, and a decision waiting for "confirm" (with its countdown).
  const [focused, setFocused] = React.useState<{ kind: string; id: string } | null>(null)
  const [pendingVoice, setPendingVoice] = React.useState<{ id: number; strict: boolean; until: number } | null>(null)
  const [now, setNow] = React.useState(() => Date.now())
  const sendRef = React.useRef<(t: string, o?: { speech?: boolean; overlapped?: boolean }) => void>(() => {})
  const autoSend = React.useRef<number | null>(null)
  const lastSpoken = React.useRef<{ turn: string; base: number } | null>(null) // the reply being spoken, for barge-in
  const speech = useSpeech(sid, ({ text: heard, overlapped }) => {
    // the transcript shows, editable, for 1.5 s, then goes as a spoken turn (v2 §5.4)
    setText(heard)
    if (autoSend.current) window.clearTimeout(autoSend.current)
    autoSend.current = window.setTimeout(() => {
      autoSend.current = null
      sendRef.current(heard, { speech: true, overlapped })
    }, 1500)
  }, (played) => {
    // barge-in (§5.8): the reply stopped part way; the server keeps how many of its lines were spoken
    const ls = lastSpoken.current
    if (ls) void post(`students/${sid}/speech/spoken-upto`, { turn_id: ls.turn, upto: Math.max(0, played - ls.base) }).catch(() => {})
  })
  React.useEffect(() => {
    if (dockOpen && speech.on && !speech.loaded) void speech.load() // the model is ready before the first press
  }, [dockOpen, speech])
  const spokenNudges = React.useRef<Set<number>>(new Set())
  React.useEffect(() => {
    // a nudge is spoken once, only with speech on (PROF-11's moments; Part 5 v3 §5.4)
    if (!dockOpen || !speech.on) return
    const fresh = nudges.filter((n) => !spokenNudges.current.has(n.id))
    if (!fresh.length) return
    fresh.forEach((n) => spokenNudges.current.add(n.id))
    speech.speak(fresh.map((n) => ({ ref: `nudge:${n.id}`, sid })))
  }, [dockOpen, nudges, speech, sid])
  React.useEffect(() => {
    if (!pendingVoice) return
    const t = window.setInterval(() => setNow(Date.now()), 500)
    return () => window.clearInterval(t)
  }, [pendingVoice])
  const secondsLeft = pendingVoice ? Math.max(0, Math.ceil((pendingVoice.until - now) / 1000)) : 0
  React.useEffect(() => {
    if (pendingVoice && secondsLeft === 0) setPendingVoice(null) // expired: the card keeps its normal buttons
  }, [pendingVoice, secondsLeft])
  const run = useRunAction()

  // A practise screen talks on that card's board; everywhere else, the student's dock thread (Part 2 §2.2).
  const surface = context.screen === "practise" && context.topic ? context.topic : null

  const load = React.useCallback(
    async (tid?: string) => {
      setLoading(true)
      try {
        const th = tid
          ? { id: tid }
          : await post<Thread>(`students/${sid}/threads`, surface ? { kind: "board", surface_key: surface } : { kind: "dock" })
        const [full, open] = await Promise.all([
          api<Thread>(`threads/${th.id}?limit=60`),
          api<ProposalCard[]>(`students/${sid}/proposals`).catch(() => [] as ProposalCard[]),
        ])
        const openIds = new Set(open.map((x) => x.id))
        setThread(full)
        setRows((full.turns ?? []).map((r) => fromRow(r, openIds)))
        api<Nudge[]>(`students/${sid}/nudges`).then(setNudges).catch(() => setNudges([]))
        setFocused(null)
        setShowSummary(false)
      } catch {
        setRows([])
      } finally {
        setLoading(false)
      }
    },
    [sid, surface]
  )

  React.useEffect(() => {
    if (dockOpen) load()
  }, [dockOpen, load])

  const patch = (id: string, f: (r: Row) => Row) => setRows((rs) => rs.map((r) => (r.id === id ? f(r) : r)))

  const send = React.useCallback(
    async (t: string, opts?: { aside?: boolean; speech?: boolean; overlapped?: boolean }) => {
      const q = t.trim()
      if (!q) return
      if (busy) {
        queued.current.push(q)
        setText("")
        return
      }
      setText("")
      setBusy(true)
      const ctid = uuid()
      const looksAside = opts?.aside || q.startsWith("/btw") || (context.screen === "practise" && !!context.item_id)
      const sId = `s-${ctid}`
      const pId = `p-${ctid}`
      setRows((r) => [
        ...r,
        { id: sId, role: "student", kind: looksAside ? "aside" : "main", text: q.replace(/^\/btw\s*/, "") },
        { id: pId, role: "professor", kind: looksAside ? "aside" : "main", text: "", status: COPY.dock.status.thinking, streaming: true },
      ])
      const body = {
        student_id: sid,
        text: q,
        thread_id: thread?.id,
        client_turn_id: ctid,
        mode: opts?.aside ? "aside" : undefined,
        screen: context.screen,
        topic: context.topic,
        item_id: context.item_id,
        page: context,
        effort,
        ...(opts?.speech
          ? {
              modality: "speech",
              voice: {
                mode: speech.handsFree ? "hands_free" : "hold",
                overlapped_playback: !!opts.overlapped,
                playing: speech.playing,
                pending_id: pendingVoice?.id,
                focused,
              },
            }
          : {}),
      }
      const finish = (out: Turn) => {
        patch(pId, (r) => ({
          ...r,
          text: out.text,
          source: out.source,
          sources: out.sources,
          actions: out.actions,
          resume: out.resume ?? null,
          dbId: out.row_id ?? null,
          used: out.used_memories ?? [],
          proposal: out.proposal ?? null,
          thinking: out.thinking ?? null,
          thinkingOpen: false,
          status: null,
          streaming: false,
        }))
        const vs = out.voice?.status
        if (vs && ["confirmed", "cancelled", "refused", "failed", "none", "stopped", "listed"].includes(vs))
          setPendingVoice(null)
        if (out.voice?.focus) setFocused(out.voice.focus)
        if (out.intent === "new_chat" && out.thread_id) load(out.thread_id)
        else if (out.thread_id && out.thread_id !== thread?.id) load(out.thread_id)
      }
      try {
        let said = ""
        const out = await streamTurn(body, (e) => {
          if (e.event === "ack") {
            const kind = e.data.kind === "aside" ? "aside" : "main"
            patch(sId, (r) => ({ ...r, kind }))
            patch(pId, (r) => ({ ...r, kind }))
          } else if (e.event === "status") {
            patch(pId, (r) => (r.text ? r : { ...r, status: COPY.dock.status[e.data.code] ?? COPY.dock.status.thinking }))
          } else if (e.event === "thinking") {
            const piece = e.data.text
            patch(pId, (r) => ({ ...r, thinking: (r.thinking ?? "") + piece, thinkingOpen: !r.text }))
          } else if (e.event === "focus") {
            setFocused(e.data)
          } else if (e.event === "confirm") {
            setPendingVoice({ id: e.data.pending_id, strict: e.data.strict, until: Date.parse(e.data.expires_at) })
          } else if (e.event === "sentence") {
            if (opts?.speech && e.data.say_refs?.length) {
              if (lastSpoken.current?.turn !== ctid) lastSpoken.current = { turn: ctid, base: speech.playedLines() }
              speech.speak(e.data.say_refs.map((ref) => ({ ref, sid })))
            }
            said = said ? `${said} ${e.data.text}` : e.data.text
            const now = said
            patch(pId, (r) => ({ ...r, text: now, status: null, thinkingOpen: false }))
          }
        })
        finish(out) // the final text replaces what streamed (a sentence that failed a check gives the template)
      } catch {
        try {
          finish(await post<Turn>("professor/turn", body)) // same client_turn_id: stored once on the server
        } catch (e) {
          patch(pId, (r) => ({ ...r, text: `${COPY.dock.cantAnswer} ${(e as Error).message}`, status: null, streaming: false }))
        }
      } finally {
        setBusy(false)
      }
    },
    [busy, sid, context, thread?.id, load, speech, pendingVoice, focused, effort]
  )
  React.useEffect(() => {
    sendRef.current = (t, o) => void send(t, o)
  }, [send])

  async function tapDecision(kind: "confirm" | "cancel") {
    if (!pendingVoice) return
    const id = pendingVoice.id
    setPendingVoice(null)
    try {
      const out = await post<{ say?: string; say_tpl?: string; result_ref?: string }>(
        `students/${sid}/voice/pending/${id}/${kind}`
      )
      const line = out.say ?? (kind === "cancel" ? "Okay, nothing changed." : "Done.")
      setRows((r) => [...r, { id: `v${Date.now()}`, role: "professor", kind: "main", text: line }])
      if (out.result_ref) speech.speak([{ ref: out.result_ref, sid }])
      else if (out.say_tpl) speech.speak([{ ref: `tpl:${out.say_tpl}`, sid: null }])
    } catch {}
  }

  // Send what was typed while the last turn streamed.
  React.useEffect(() => {
    if (!busy && queued.current.length) send(queued.current.shift() as string)
  }, [busy, send])

  React.useEffect(() => {
    if (dockOpen && pending && !loading && thread) {
      send(pending)
      clearPending()
    }
  }, [dockOpen, pending, loading, thread, send, clearPending])

  async function saveAside(r: Row) {
    if (!thread || !r.dbId) return
    try {
      await post(`threads/${thread.id}/asides/${r.dbId}/save`)
      patch(r.id, (x) => ({ ...x, saved: true }))
    } catch {}
  }

  async function openList() {
    if (list) return setList(null)
    try {
      setList(await api<ThreadListRow[]>(`students/${sid}/threads?limit=12`))
    } catch {
      setList([])
    }
  }

  const summarisedUpTo = thread?.summary ? thread.summary_upto : 0
  const firstLive = rows.findIndex((r) => !r.dbId || r.dbId > summarisedUpTo)
  const visible = rows.filter((r) => !(hideAsides && r.kind === "aside"))
  const hasAsides = rows.some((r) => r.kind === "aside")

  return (
    <Sheet open={dockOpen} onOpenChange={setDockOpen}>
      <SheetContent side="right" className="w-full gap-0 p-0 sm:max-w-md">
        <SheetHeader className="border-b">
          <SheetTitle className="flex items-center gap-2 font-heading text-lg">
            <GraduationCapIcon className="size-5" aria-hidden /> The Professor
          </SheetTitle>
          <SheetDescription>
            {thread?.kind === "board" && thread.title
              ? `${COPY.dock.board}: ${thread.title}`
              : "Ask about your plan, a topic or a change. It can suggest a change; only you can approve it."}
          </SheetDescription>
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <Button size="sm" variant="outline" disabled={busy} onClick={() => send("/new")}>
              <PlusIcon /> {COPY.dock.newChat}
            </Button>
            <Button size="sm" variant="ghost" onClick={openList} aria-expanded={!!list}>
              <HistoryIcon /> {COPY.dock.earlier}
            </Button>
            {hasAsides && (
              <Button size="sm" variant="ghost" onClick={() => setHideAsides((v) => !v)}>
                {hideAsides ? COPY.dock.showAsides : COPY.dock.hideAsides}
              </Button>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span id="effort-label" className="font-medium">
              {COPY.dock.effort.label}
            </span>
            <ToggleGroup
              aria-labelledby="effort-label"
              variant="outline"
              size="sm"
              spacing={0}
              value={[effort]}
              onValueChange={(v: string[]) => {
                const next = v[0]
                if (next === "low" || next === "medium" || next === "high") setEffort(next)
              }}
            >
              {EFFORTS.map((e) => (
                <ToggleGroupItem key={e} value={e} className="px-2.5 text-xs">
                  {COPY.dock.effort.levels[e]}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            <span aria-live="polite">{COPY.dock.effort.hint[effort]}</span>
          </div>
          {list && (
            <ul className="flex max-h-48 flex-col gap-1 overflow-auto rounded-md border p-2 text-sm">
              {list.length === 0 && <li className="text-muted-foreground">{COPY.dock.noEarlier}</li>}
              {list.map((t) => (
                <li key={t.id}>
                  <button
                    type="button"
                    className="w-full truncate rounded px-2 py-1 text-left hover:bg-muted"
                    onClick={() => {
                      setList(null)
                      load(t.id)
                    }}
                  >
                    {t.title || (t.kind === "board" ? t.surface_key : "Chat")}
                    <span className="text-muted-foreground">
                      {" "}
                      · {t.turns} · {t.status === "open" ? COPY.dock.open : new Date(t.last_turn_at).toLocaleDateString()}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </SheetHeader>

        <MessageScrollerProvider autoScroll>
          <MessageScroller className="flex-1">
            <MessageScrollerViewport className="px-4">
              <MessageScrollerContent className="gap-4 py-4">
                {loading && rows.length === 0 && (
                  <MessageScrollerItem messageId="loading">
                    <Marker>
                      <Spinner />
                      <MarkerContent>Loading your conversation…</MarkerContent>
                    </Marker>
                  </MessageScrollerItem>
                )}
                {!loading && rows.length === 0 && (
                  <MessageScrollerItem messageId="hello">
                    <Marker variant="separator">
                      <MarkerContent>
                        {student ? `Hi. I can see your plan toward ${student.goal.toLowerCase()} and every answer behind it.` : "Hi."}
                      </MarkerContent>
                    </Marker>
                  </MessageScrollerItem>
                )}
                {visible.map((m) => (
                  <React.Fragment key={m.id}>
                    {summarisedUpTo > 0 && rows[firstLive]?.id === m.id && (
                      <MessageScrollerItem messageId="summary">
                        <Marker variant="separator">
                          <MarkerContent>
                            {COPY.dock.summarised} ·{" "}
                            <button type="button" className="underline" onClick={() => setShowSummary((v) => !v)}>
                              {showSummary ? COPY.dock.hideSummary : COPY.dock.showSummary}
                            </button>
                          </MarkerContent>
                        </Marker>
                        {showSummary && (
                          <p className="mt-2 whitespace-pre-line rounded-md bg-muted p-3 text-sm text-muted-foreground">
                            {thread?.summary}
                          </p>
                        )}
                      </MessageScrollerItem>
                    )}
                    {m.kind === "note" ? (
                      <MessageScrollerItem messageId={m.id}>
                        <Marker>
                          <MarkerContent className="text-xs text-muted-foreground">{m.text}</MarkerContent>
                        </Marker>
                      </MessageScrollerItem>
                    ) : (
                      <MessageScrollerItem messageId={m.id} scrollAnchor={m.role === "student"}>
                        <Message align={m.role === "student" ? "end" : "start"}>
                          <MessageContent>
                            {m.role === "professor" && (
                              <MessageHeader>{m.kind === "aside" ? `Professor · ${COPY.dock.aside}` : "Professor"}</MessageHeader>
                            )}
                            {m.role === "student" && m.kind === "aside" && <MessageHeader>{COPY.dock.aside}</MessageHeader>}
                            {m.role === "professor" && !!m.thinking && (
                              <ThinkingPanel
                                text={m.thinking}
                                live={!!m.streaming && !m.text}
                                open={!!m.thinkingOpen}
                                onOpenChange={(o) => patch(m.id, (x) => ({ ...x, thinkingOpen: o }))}
                              />
                            )}
                            <Bubble
                              variant={m.kind === "aside" ? "tinted" : m.role === "student" ? "default" : "secondary"}
                              className={
                                focused && m.proposal && focused.kind === "proposal" && String(m.proposal.id) === focused.id
                                  ? "rounded-xl ring-2 ring-primary ring-offset-2"
                                  : undefined
                              }
                            >
                              <BubbleContent className="whitespace-pre-line">
                                {m.text || (
                                  <span className="flex items-center gap-2 text-muted-foreground">
                                    <Spinner /> {m.status ?? COPY.dock.status.thinking}
                                  </span>
                                )}
                              </BubbleContent>
                            </Bubble>
                            {!m.streaming && (!!m.actions?.length || (m.kind === "aside" && m.resume)) && (
                              <div className="flex flex-wrap gap-2">
                                {m.kind === "aside" && m.resume && (
                                  <Button size="sm" variant="default" onClick={() => run(resumeAction(m.resume as Resume))}>
                                    {m.resume.label}
                                  </Button>
                                )}
                                {m.kind === "aside" && m.role === "professor" && m.dbId && (
                                  <Button size="sm" variant="outline" disabled={m.saved} onClick={() => saveAside(m)}>
                                    {m.saved ? COPY.dock.savedAside : COPY.dock.saveAside}
                                  </Button>
                                )}
                                {(m.actions ?? [])
                                  .filter((a) => !(m.kind === "aside" && (a.type === "back" || a.type === "open")))
                                  .map((a, i) => {
                                    const done = used.has(m.id)
                                    return (
                                      <Button
                                        key={`${m.id}-${i}`}
                                        size="sm"
                                        variant={a.type === "dismiss" ? "ghost" : i === 0 && m.kind !== "aside" ? "default" : "outline"}
                                        disabled={done}
                                        onClick={async () => {
                                          if (a.type === "decline_proposal") {
                                            patch(m.id, (x) => ({ ...x, declining: true }))
                                            return
                                          }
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
                            {m.declining && m.proposal && (
                              <div className="flex flex-wrap gap-1.5" role="group" aria-label={COPY.changes.notThis}>
                                {Object.entries(COPY.changes.reasons).map(([k, label]) => (
                                  <Button
                                    key={k}
                                    size="sm"
                                    variant="outline"
                                    onClick={async () => {
                                      setUsed((u) => new Set(u).add(m.id))
                                      patch(m.id, (x) => ({ ...x, declining: false }))
                                      await run({ type: "decline_proposal", label, payload: { id: String(m.proposal?.id), reason: k } })
                                    }}
                                  >
                                    {label}
                                  </Button>
                                ))}
                              </div>
                            )}
                            {m.proposal && !m.streaming && <ProposalSummary p={m.proposal} />}
                            {m.role === "professor" && !m.streaming && <SourceChips sources={m.sources} />}
                            {m.role === "professor" && !m.streaming && !!m.used?.length && (
                              <div className="flex flex-wrap gap-1">
                                {m.used.map((u) => (
                                  <Badge key={u.id} variant="outline" className="text-xs">
                                    {COPY.memory.usedChip}: {u.description}
                                  </Badge>
                                ))}
                              </div>
                            )}
                            {m.role === "professor" && !m.streaming && sourceWord(m.source) && (
                              <MessageFooter>{sourceWord(m.source)}</MessageFooter>
                            )}
                          </MessageContent>
                        </Message>
                      </MessageScrollerItem>
                    )}
                  </React.Fragment>
                ))}
                {nudges.map((n) => (
                  <MessageScrollerItem key={`n${n.id}`} messageId={`n${n.id}`}>
                    <Message align="start">
                      <MessageContent>
                        <MessageHeader>Professor</MessageHeader>
                        <Bubble variant="muted">
                          <BubbleContent>{n.text}</BubbleContent>
                        </Bubble>
                        <div className="flex gap-2">
                          <Button
                            size="sm"
                            onClick={() => {
                              post(`students/${sid}/nudges/${n.id}/opened`).catch(() => {})
                              setNudges((x) => x.filter((y) => y.id !== n.id))
                              send(n.moment === "plan_change" ? "Why did my plan change?" : n.moment === "session_start"
                                ? "Let's pick up where we left off" : "What should I do next?")
                            }}
                          >
                            Yes
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => {
                              post(`students/${sid}/nudges/${n.id}/dismissed`).catch(() => {})
                              setNudges((x) => x.filter((y) => y.id !== n.id))
                            }}
                          >
                            {COPY.nudge.dismiss}
                          </Button>
                        </div>
                      </MessageContent>
                    </Message>
                  </MessageScrollerItem>
                ))}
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
                render={<button type="button" onClick={() => send(s)} />}
                className="cursor-pointer"
              >
                {s}
              </Badge>
            ))}
          </div>
          {pendingVoice && (
            <div role="group" aria-label={COPY.speech.confirm} className="flex items-center gap-2 rounded-md border bg-muted/40 p-2">
              <Button size="sm" onClick={() => tapDecision("confirm")}>{COPY.speech.confirm}</Button>
              <Button size="sm" variant="ghost" onClick={() => tapDecision("cancel")}>{COPY.speech.cancel}</Button>
              <span className="ml-auto text-xs text-muted-foreground" aria-live="polite">
                {COPY.speech.secondsLeft(secondsLeft)}
              </span>
            </div>
          )}
          {speech.on && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              {!speech.voiceUp && <span>{COPY.speech.noVoice}</span>}
              {speech.recording && <span aria-live="polite">{COPY.speech.listening}</span>}
              {speech.hearing && <span aria-live="polite">{COPY.speech.hearing}</span>}
              {speech.progress !== null && <span>{COPY.speech.downloading} {Math.round(speech.progress * 100)}%</span>}
              {speech.playing && (
                <Button size="sm" variant="ghost" onClick={speech.stopTalking}>
                  <SquareIcon /> {COPY.speech.stop}
                </Button>
              )}
              <label className="ml-auto flex items-center gap-1">
                <input
                  type="checkbox"
                  checked={speech.handsFree}
                  onChange={(e) => void speech.setHandsFree(e.target.checked)}
                />
                {COPY.speech.handsFree}
              </label>
              {speech.echo === false && <span>{COPY.speech.handsFreeUnavailable}</span>}
            </div>
          )}
          {text.startsWith("/") && <p className="text-xs text-muted-foreground">{COPY.dock.slashHint}</p>}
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
              onChange={(e) => {
                if (autoSend.current) {  // the student is editing the transcript: don't send it for them
                  window.clearTimeout(autoSend.current)
                  autoSend.current = null
                }
                setText(e.target.value)
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault()
                  send(text)
                }
              }}
              placeholder="e.g. explain Kruskal's algorithm, or /btw a side question"
              rows={2}
              className="min-h-0 resize-none"
              maxLength={800}
            />
            {speech.on && (
              <Button
                type="button"
                size="icon-lg"
                variant={speech.recording ? "default" : "outline"}
                aria-label={COPY.speech.hold}
                aria-pressed={speech.recording}
                data-ready={speech.loaded ? "true" : "false"}
                onPointerDown={(e) => {
                  e.preventDefault()
                  void speech.startHold()
                }}
                onPointerUp={() => void speech.stopHold()}
                onPointerLeave={() => speech.recording && void speech.stopHold()}
                onKeyDown={(e) => (e.key === " " || e.key === "Enter") && !speech.recording && void speech.startHold()}
                onKeyUp={(e) => (e.key === " " || e.key === "Enter") && void speech.stopHold()}
              >
                <MicIcon />
              </Button>
            )}
            <Button type="submit" size="icon-lg" disabled={!text.trim()} aria-label="Send">
              {busy ? <Spinner /> : <SendHorizontalIcon />}
            </Button>
          </form>
        </div>
      </SheetContent>
    </Sheet>
  )
}


/** The model's own working, shown as it streams, then folded under the answer. Not checked: it says so. */
function ThinkingPanel({
  text,
  live,
  open,
  onOpenChange,
}: {
  text: string
  live: boolean
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  return (
    <details
      open={open}
      onToggle={(e) => {
        const o = (e.currentTarget as HTMLDetailsElement).open
        if (o !== open) onOpenChange(o)
      }}
      className="group rounded-md border border-dashed px-3 py-2 text-xs text-muted-foreground"
    >
      <summary className="flex cursor-pointer select-none list-none items-center gap-2 font-medium [&::-webkit-details-marker]:hidden">
        {live ? (
          <Spinner />
        ) : (
          <ChevronRightIcon className="size-3.5 transition-transform duration-150 ease-out group-open:rotate-90" aria-hidden />
        )}
        {live ? COPY.dock.thinking.live : COPY.dock.thinking.done}
      </summary>
      <p className="mt-2 max-h-60 overflow-auto whitespace-pre-line leading-relaxed">{text}</p>
      <p className="mt-2 italic">{COPY.dock.thinking.note}</p>
    </details>
  )
}

/** What a Change card shows: what moves, and the surprises that made it ask. */
function ProposalSummary({ p }: { p: ProposalCard }) {
  const rows = [
    ...p.preview.removed.map((c) => `Out: ${c}`),
    ...p.preview.added.map((c) => `In: ${c}`),
    ...p.preview.moved.map((c) => `Moves: ${c}`),
  ]
  if (!rows.length && !p.preview.week_changes) return null
  return (
    <ul className="flex flex-col gap-0.5 rounded-md border p-2 text-xs text-muted-foreground">
      {rows.slice(0, 6).map((r) => (
        <li key={r}>{r}</li>
      ))}
      {!!p.preview.week_changes && <li>{p.preview.week_changes} steps in your week change</li>}
    </ul>
  )
}
