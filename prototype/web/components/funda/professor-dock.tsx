"use client"

import * as React from "react"
import { ChevronRightIcon, GraduationCapIcon, HistoryIcon, PlusIcon, SendHorizontalIcon, SquareIcon } from "lucide-react"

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
import { refreshAll } from "@/lib/use-api"
import { SourceChips } from "@/components/funda/source-chip"
import { useAutoMove, useMove, useRunAction } from "@/components/funda/actions"
import { ProposalCardView, type ChangeState } from "@/components/funda/proposal-card"
import { isToolCard, ToolCard } from "@/components/funda/tool-cards"
import { HandsFreeStatus, MicButton, MicStatus } from "@/components/funda/mic-button"
import { SuggestionCard } from "@/components/funda/suggestion-card"
import { COUNTDOWN_MS, isTyping, MOVE_DELAY_MS, moveKey, movesOn, planMoves, suggestionOf } from "@/lib/copilot/levels"
import { useWide } from "@/lib/use-wide"
import { availableActions } from "@/lib/copilot/registry"
import { useStudent } from "@/components/funda/student-context"
import { browserVoice } from "@/lib/speech/client"
import { useSpeech } from "@/lib/speech/use-speech"
import { handsFreeView } from "@/lib/speech/hands-free-state"
import { useSpokenDraft } from "@/lib/speech/use-draft"
import { cancelAnnouncement } from "@/lib/copilot/announce"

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
  change?: ChangeState // the Change card's state: waiting, applied, rejected, ...
  suggest?: boolean // the latest reply's first view-only move shows as a suggestion card
  countdown?: boolean // ...and, with "open things without asking" on, it runs when the countdown ends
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

/** The Change card handles these itself; they never show as loose buttons under a proposal. */
const CARD_ACTIONS = new Set(["approve_proposal", "decline_proposal", "undo"])
const TELL_MORE = "Tell me more about this change"

function changeOf(p: ProposalCard, open?: Set<number>): ChangeState {
  if (p.applied) return { state: "applied", version: p.version }
  if (!open || open.has(p.id)) return { state: "waiting" }
  return { state: "closed" }
}

function fromRow(r: TurnRow, open: Set<number>): Row {
  const p = r.reply?.proposal ?? null
  // Part 4 §4.3 step 8: a proposal still waiting gets its card back after a reload; past answers don't replay
  const actions: Action[] = []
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
    change: p ? changeOf(p, open) : undefined,
    actions,
    thinking: r.reply?.thinking ?? null,
  }
}

/** The buttons a reply shows under it: the Change card's own actions, and an aside's open/back, are left out. */
function cardActs(m: Row): Action[] {
  return (m.actions ?? []).filter(
    (a) =>
      !isToolCard(a) && // the v2 tools' cards render as cards, below
      !(m.kind === "aside" && (a.type === "back" || a.type === "open")) &&
      !(m.proposal && (CARD_ACTIONS.has(a.type) || (a.type === "ask" && a.payload?.text === TELL_MORE)))
  )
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
  const { sid, student, dockOpen, setDockOpen, pending, clearPending, context, movedAway, setMovedAway } = useStudent()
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
  const reflexRef = React.useRef<(t: string) => void>(() => {}) // speech.reflexOnSend, set once speech exists
  const lastSpoken = React.useRef<{ turn: string; base: number } | null>(null) // the reply being spoken, for barge-in
  // The spoken draft (2026-11-30, lib/speech/use-draft.ts): segments append, and it sends only when the student has
  // finished (an adaptive wait with a ring on Send). Talking again stops the wait; touching the text stops it for good.
  const [patience, setPatience] = React.useState<"quick" | "normal" | "patient">("normal")
  const draft = useSpokenDraft({
    setText,
    onSend: React.useCallback((t: string, o: boolean) => {
      reflexRef.current(t) // the reflex lane (R-101): a fixed line now, while the reply is made
      sendRef.current(t, { speech: true, overlapped: o })
    }, []),
    patience,
    // a card waits for a yes or no: a short command then goes quickly (endpoint.ts)
    decisionWaiting:
      !!pendingVoice ||
      rows.some((x) => x.change?.state === "waiting" || (x.suggest && !x.countdown && !used.has(x.id))),
  })
  const speech = useSpeech(
    sid,
    draft.onHeard,
    (played) => {
      // barge-in (§5.8): the reply stopped part way; the server keeps how many of its lines were spoken
      const ls = lastSpoken.current
      if (ls) void post(`students/${sid}/speech/spoken-upto`, { turn_id: ls.turn, upto: Math.max(0, played - ls.base) }).catch(() => {})
    },
    draft.onVoicing
  )
  React.useEffect(() => setPatience(speech.prefs?.voice_patience ?? "normal"), [speech.prefs])
  React.useEffect(() => {
    reflexRef.current = speech.reflexOnSend
  }, [speech.reflexOnSend])
  // hands-free shows one state at a time (2026-11-30): listening, hearing you, sending in n, thinking, speaking
  const [hfNow, setHfNow] = React.useState(() => Date.now())
  React.useEffect(() => {
    if (!draft.sendAt) return
    setHfNow(Date.now())
    const t = window.setInterval(() => setHfNow(Date.now()), 200)
    return () => window.clearInterval(t)
  }, [draft.sendAt])
  const hfView = handsFreeView({
    on: speech.on && speech.handsFree,
    error: speech.micError ?? (speech.error ? "MIC_FAILED" : null),
    paused: speech.handsFreePaused,
    voiceSince: speech.voiceSince,
    transcribing: speech.hearing,
    sendAt: draft.sendAt,
    held: draft.held,
    thinking: busy,
    speaking: speech.playing,
    now: hfNow,
  })
  // The newest suggestion card still waiting ("See plan history?"), so "open it" or "stay here" can answer it.
  const liveSuggestion = React.useRef<{ row: string; action: Action } | null>(null)
  React.useEffect(() => {
    const r = [...rows].reverse().find((x) => x.suggest && !x.countdown && !used.has(x.id))
    const a = r ? suggestionOf(cardActs(r)) : null
    liveSuggestion.current = r && a ? { row: r.id, action: a } : null
  }, [rows, used])
  React.useEffect(() => {
    // the model is ready before the first press. Not again after a failed load: `speech` changes every render, so a
    // retry here spawned a new worker each render until the tab crashed (2026-12-02)
    if (dockOpen && speech.on && !speech.loaded && !speech.error) void speech.load()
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
  const move = useMove()
  const autoMove = useAutoMove()
  const wide = useWide()
  const textRef = React.useRef("")
  React.useEffect(() => {
    textRef.current = text
  }, [text])
  const playingRef = React.useRef(false)
  React.useEffect(() => {
    playingRef.current = speech.playing
  }, [speech.playing])
  React.useEffect(() => {
    if (dockOpen) setMovedAway(false)
  }, [dockOpen, setMovedAway])

  /** Part 9, revised: the latest reply's first view-only move shows as a suggestion card ("See plan history?" with
   *  Open and Stay here). Nothing moves without a tap, unless the student turned "open things without asking" on:
   *  then the card counts down for COUNTDOWN_MS with Cancel, and the move runs at the end if every rule still allows
   *  it (not an aside, not flagged, not replayed, the student isn't typing). */
  const timers = React.useRef<Map<string, number>>(new Map())
  const cancelCountdown = React.useCallback((id: string) => {
    const t = timers.current.get(id)
    if (t) window.clearTimeout(t)
    timers.current.delete(id)
    cancelAnnouncement() // the pill at the top counts the same countdown
    setRows((rs) => rs.map((r) => (r.id === id ? { ...r, countdown: false } : r)))
  }, [])
  const maybeMove = React.useCallback(
    (rowId: string, out: Turn, f: { aside: boolean; speech: boolean }) => {
      if (f.aside || out.replayed) return
      const acts = out.actions ?? []
      const typingNow = () => isTyping(document.activeElement as HTMLTextAreaElement | null) || !!textRef.current.trim()
      const { auto } = planMoves(acts, {
        latest: true,
        replayed: out.replayed,
        autoOk: out.auto_ok,
        aside: f.aside,
        setting: movesOn(window.localStorage.getItem(moveKey(f.speech)), f.speech),
        typing: typingNow(),
      })
      const offer = auto ?? suggestionOf(acts)
      if (!offer) return
      setRows((rs) => rs.map((r) => (r.id === rowId ? { ...r, suggest: true, countdown: !!auto } : r)))
      if (!auto) return
      const go = async () => {
        timers.current.delete(rowId)
        if (typingNow()) return cancelCountdown(rowId)
        if (f.speech) speech.speak([{ ref: "tpl:move.opening", sid: null }])
        // the countdown runs on the pill at the top too, so it shows even with the dock folded
        const moved = await autoMove(auto, () => !typingNow())
        if (moved) setUsed((u) => new Set(u).add(rowId))
        setRows((rs) => rs.map((r) => (r.id === rowId ? { ...r, countdown: false } : r)))
      }
      timers.current.set(rowId, window.setTimeout(() => void go(), MOVE_DELAY_MS))
    },
    [autoMove, cancelCountdown, speech]
  )
  React.useEffect(() => {
    const t = timers.current
    return () => t.forEach((x) => window.clearTimeout(x))
  }, [])

  /** A Change card's buttons: the result lands on the card, so the decision stays visible. */
  async function decideChange(m: Row, how: { accept: true } | { reason: string }) {
    const p = m.proposal
    if (!p) return
    patch(m.id, (x) => ({ ...x, change: { state: "working" } }))
    if ("accept" in how) {
      const out = (await run({ type: "approve_proposal", label: COPY.changes.approve, payload: { id: String(p.id) } })) as
        | { status?: string; version?: number; changed?: boolean; stale?: number }
        | undefined
      const next: ChangeState =
        out?.status === "applied"
          ? { state: "applied", version: out.version, changed: out.changed }
          : out?.stale
            ? { state: "stale" }
            : { state: "waiting" }
      patch(m.id, (x) => ({ ...x, change: next }))
      if (out?.stale) sendRef.current(TELL_MORE) // the server shows a fresh preview of the same change
      return
    }
    const out = await run({ type: "decline_proposal", label: COPY.changes.notThis, payload: { id: String(p.id), reason: how.reason } })
    patch(m.id, (x) => ({ ...x, change: out ? { state: "rejected", reason: how.reason } : { state: "waiting" } }))
  }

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

  /** After a decision made by voice: a card still marked waiting whose proposal is no longer open has been decided. */
  const syncChanges = React.useCallback(async () => {
    try {
      const open = new Set((await api<ProposalCard[]>(`students/${sid}/proposals`)).map((x) => x.id))
      setRows((rs) =>
        rs.map((r) => (r.proposal && r.change?.state === "waiting" && !open.has(r.proposal.id) ? { ...r, change: { state: "closed" } } : r))
      )
    } catch {}
  }, [sid])

  const send = React.useCallback(
    async (t: string, opts?: { aside?: boolean; speech?: boolean; overlapped?: boolean }) => {
      const q = t.trim()
      // whatever sends it (Enter, Send, the draft's own timer), the draft is done: nothing can send it twice
      draft.done()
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
      const offered = opts?.speech ? liveSuggestion.current : null // "open it" / "stay here" answer this card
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
        page: { ...context, available: availableActions().map(({ type, args }) => ({ type, args })) },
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
                suggestion: offered ? { type: offered.action.type, label: offered.action.label } : undefined,
              },
            }
          : {}),
      }
      let ackAside = looksAside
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
          change: out.proposal ? changeOf(out.proposal) : undefined,
          thinking: out.thinking ?? null,
          thinkingOpen: false,
          status: null,
          streaming: false,
        }))
        const vs = out.voice?.status
        if (vs && ["confirmed", "cancelled", "refused", "failed", "none", "stopped", "listed"].includes(vs))
          setPendingVoice(null)
        if (vs === "confirmed" || vs === "cancelled") void syncChanges()
        if (vs === "suggestion" && offered) {
          // the card's own Open or Stay here, said instead of tapped
          if (out.voice?.choice === "open") {
            setUsed((u) => new Set(u).add(offered.row))
            void move(offered.action)
          } else patch(offered.row, (x) => ({ ...x, suggest: false }))
        }
        if (out.proposal) refreshAll() // the Plan screen's "waiting for you" list, and the plan itself if applied
        if (out.voice?.focus) setFocused(out.voice.focus)
        if (out.intent === "new_chat" && out.thread_id) load(out.thread_id)
        else if (out.thread_id && out.thread_id !== thread?.id) load(out.thread_id)
        else maybeMove(pId, out, { aside: ackAside, speech: !!opts?.speech })
      }
      try {
        let said = ""
        const out = await streamTurn(body, (e) => {
          if (e.event === "ack") {
            const kind = e.data.kind === "aside" ? "aside" : "main"
            ackAside = kind === "aside"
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
    [busy, sid, context, thread?.id, load, speech, pendingVoice, focused, effort, maybeMove, syncChanges, draft, move]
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
      void syncChanges()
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
    <>
    {movedAway && !dockOpen && (
      <Button
        size="sm"
        variant="secondary"
        className="fixed right-4 bottom-4 z-40 shadow-md"
        onClick={() => {
          setMovedAway(false)
          setDockOpen(true)
        }}
      >
        <GraduationCapIcon data-icon="inline-start" /> {COPY.copilot.backToChat}
      </Button>
    )}
    {/* Wide screens: a side panel beside the page (no backdrop, the page stays usable, a click on it doesn't close
        the chat). Narrow screens: a sheet over the page, as before. */}
    <Sheet open={dockOpen} onOpenChange={setDockOpen} modal={!wide} disablePointerDismissal={wide}>
      <SheetContent side="right" overlay={!wide} className="w-full gap-0 p-0 sm:max-w-md">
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
                            <Bubble variant={m.kind === "aside" ? "tinted" : m.role === "student" ? "default" : "secondary"}>
                              <BubbleContent className="whitespace-pre-line">
                                {m.text || (
                                  <span className="flex items-center gap-2 text-muted-foreground">
                                    <Spinner /> {m.status ?? COPY.dock.status.thinking}
                                  </span>
                                )}
                              </BubbleContent>
                            </Bubble>
                            {m.proposal && m.change && !m.streaming && (
                              <ProposalCardView
                                p={m.proposal}
                                status={m.change}
                                focused={!!focused && focused.kind === "proposal" && String(m.proposal.id) === focused.id}
                                onAccept={() => void decideChange(m, { accept: true })}
                                onReject={(reason) => void decideChange(m, { reason })}
                                onMore={() => send(TELL_MORE)}
                                onUndo={(v) => void run({ type: "undo", label: COPY.changes.undo, payload: { version: String(v) } })}
                              />
                            )}
                            {!m.streaming &&
                              (m.actions ?? []).filter(isToolCard).map((a, i) => <ToolCard key={`${m.id}-t${i}`} action={a} />)}
                            {(() => {
                              if (m.streaming) return null
                              const acts = cardActs(m)
                              const offer = m.suggest ? suggestionOf(acts) : null
                              const rest = offer ? acts.filter((a) => a !== offer) : acts
                              const done = used.has(m.id)
                              return (
                                <>
                                  {offer && (
                                    <SuggestionCard
                                      action={offer}
                                      done={done}
                                      countdown={m.countdown ? { ms: MOVE_DELAY_MS + COUNTDOWN_MS } : null}
                                      onOpen={async () => {
                                        setUsed((u) => new Set(u).add(m.id))
                                        // "Opening plan history…" at the top first, then the move (actions.ts)
                                        if (!(await move(offer))) setUsed((u) => { const n = new Set(u); n.delete(m.id); return n })
                                      }}
                                      onStay={() => patch(m.id, (x) => ({ ...x, suggest: false }))}
                                      onCancel={() => cancelCountdown(m.id)}
                                    />
                                  )}
                                  {(!!rest.length || (m.kind === "aside" && m.resume)) && (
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
                                      {rest.map((a, i) => (
                                        <Button
                                          key={`${m.id}-${i}`}
                                          size="sm"
                                          variant={a.type === "dismiss" ? "ghost" : i === 0 && !offer && m.kind !== "aside" ? "default" : "outline"}
                                          disabled={done}
                                          onClick={async () => {
                                            setUsed((u) => new Set(u).add(m.id))
                                            await run(a)
                                          }}
                                        >
                                          {a.label}
                                        </Button>
                                      ))}
                                    </div>
                                  )}
                                </>
                              )
                            })()}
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
          {speech.on && !speech.handsFree && <MicStatus speech={speech} />}
          {hfView.kind !== "off" && (
            <HandsFreeStatus view={hfView} speech={speech} onSendNow={draft.sendNow} onHold={draft.hold} />
          )}
          {speech.on && !pendingVoice && rows.some((x) => x.change?.state === "waiting") && (
            <p className="text-xs text-muted-foreground">{COPY.speech.decideHint}</p>
          )}
          {speech.on && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              {!speech.voiceUp && (
                <span>{browserVoice(speech.cfg?.tts.engine) ? COPY.speech.noVoiceDevice : COPY.speech.noVoice}</span>
              )}
              {speech.missed > 0 && speech.micState === "idle" && (
                <span key={speech.missed} aria-live="polite">{COPY.speech.notHeard}</span>
              )}
              {speech.progress !== null && speech.micState === "idle" && (
                <span>{COPY.speech.downloading} {Math.round(speech.progress * 100)}%</span>
              )}
              {speech.playing && !speech.handsFree && (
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
              {speech.handsFree && (
                <span className="flex w-full items-center gap-2">
                  <span id="patience-label">{COPY.speech.patience.label}</span>
                  <ToggleGroup
                    aria-labelledby="patience-label"
                    variant="outline"
                    size="sm"
                    spacing={0}
                    value={[speech.prefs?.voice_patience ?? "normal"]}
                    onValueChange={(v: string[]) => {
                      const next = v[0]
                      if (next === "quick" || next === "normal" || next === "patient")
                        void speech.savePrefs({ voice_patience: next })
                    }}
                  >
                    {(["quick", "normal", "patient"] as const).map((k) => (
                      <ToggleGroupItem key={k} value={k} className="h-6 px-2 text-xs">
                        {COPY.speech.patience[k]}
                      </ToggleGroupItem>
                    ))}
                  </ToggleGroup>
                </span>
              )}
              {speech.echo === false && <span>{COPY.speech.handsFreeUnavailable}</span>}
            </div>
          )}
          {text.startsWith("/") && <p className="text-xs text-muted-foreground">{COPY.dock.slashHint}</p>}
          {!speech.handsFree && (draft.sending || draft.held) && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground" aria-live="polite" data-draft={draft.sending ? "sending" : "held"}>
              <span>{draft.sending ? COPY.speech.draft.sending : COPY.speech.draft.held}</span>
              {draft.sending && (
                <Button size="sm" variant="ghost" className="ml-auto h-6 px-2 text-xs" onClick={draft.hold}>
                  {COPY.speech.draft.wait}
                </Button>
              )}
            </div>
          )}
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
                draft.typed(e.target.value) // the student is editing a spoken draft: they send it themselves
                setText(e.target.value)
              }}
              onPointerDown={draft.hold}
              onKeyDown={(e) => {
                if (e.key === "Escape" && draft.isSpoken()) {
                  // Esc on a spoken draft: it goes away unsent
                  e.preventDefault()
                  draft.clear()
                  return
                }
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
            {speech.on && <MicButton speech={speech} />}
            <span className="relative inline-flex">
              <Button type="submit" size="icon-lg" disabled={!text.trim()} aria-label="Send">
                {busy ? <Spinner /> : <SendHorizontalIcon />}
              </Button>
              {draft.sending && <SendRing key={draft.sending.key} ms={draft.sending.ms} />}
            </span>
          </form>
        </div>
      </SheetContent>
    </Sheet>
    </>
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


/** The ring round Send while a spoken draft waits to go: it fills over `ms`, and talking again restarts it. Under
 *  reduced motion it is a still ring. */
function SendRing({ ms }: { ms: number }) {
  return (
    <svg aria-hidden viewBox="0 0 44 44" className="pointer-events-none absolute -inset-1 size-[calc(100%+0.5rem)] -rotate-90">
      <circle
        cx="22"
        cy="22"
        r="20"
        fill="none"
        stroke="var(--primary)"
        strokeWidth="2.5"
        strokeLinecap="round"
        pathLength={100}
        strokeDasharray="100"
        className="motion-safe:animate-[funda-ring_linear_forwards]"
        style={{ animationDuration: `${ms}ms`, strokeDashoffset: 0 }}
      />
    </svg>
  )
}
