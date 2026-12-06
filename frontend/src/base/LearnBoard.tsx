/**
 * The board: one lesson, taught out loud, a beat at a time. The script below is the Vue version's, unchanged in shape:
 * its state lives in one valtio store per board, so the async teaching loop reads pause, speed and side questions live.
 */
import { ENTER, Entering } from './Entering'
import { placeHref } from './places'
import { goPlace } from './placeNav'
import { chosenSid, get, post, strictLive } from '@/api/client'
import { loadTopCounts, top } from '@/base/topCounts'
import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { AssistantRuntimeProvider, ComposerPrimitive, ThreadPrimitive, useAui, useAuiState, useExternalStoreRuntime, type ThreadMessageLike } from '@assistant-ui/react'
import { proxy } from 'valtio/vanilla'
import AnswerChoices from './AnswerChoices'
import Chapters from './Chapters'
import Count from './Count'
import Dim from './Dim'
import Guide, { type GuideHandle } from './Guide'
import Icon from './Icon'
import MathText from './MathText'
import PlayMark from './PlayMark'
import Sky from './Sky'
import StepPlayer from './StepPlayer'
import { Transition } from './Transition'
import { cx } from './cx'
import { activeSkills, award as prove, journey, levelOf } from './journey'
import { CHAPTERS, EDGES, LADDER, NEW_EDGE, NEW_NODE, NODES, PATH_TO_NEW, SLOTS, type Slot, edgePath, wobble } from './lesson'
import type { MoodId } from './moods'
import { useMvp } from '@/mvp/edition'
import { GlassBadge, GlassDialog, GlassDialogContent, GlassDialogClose, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle, toast } from '@/base/glass'
import { SideSheet } from './Sheet'
import { NotebookPane, NotebookPaneButton } from '@/riffs/notebook/v2/Pane'
import { Progress, ProgressIndicator, ProgressLabel, ProgressTrack, ProgressValue } from '@ui-sdk/react/progress'
import { AssistantMessage, CitedText, ContextChips, JumpToLatest, LineBand, SendKey, SourceList, ThreadList, UserMessage, type Source, type ThreadInfo } from '@/base/chat'
import { add, log, record } from '@/mvp/log'
import { evidenceFor, meetsBar, record as recordEvidence } from '@/mvp/evidence'
import { candidates, exploring, rank } from '@/mvp/next'
import { ARC, asRecords, type Evidence as LessonEvidence, type Strength } from '@/scenes/arc'
import { componentOf, reveal as revealLabels } from '@/scenes/components'
import SceneView, { anchorOf } from '@/scenes/SceneView'
import { LEAD_MS, parseFocus, plain } from '@/scenes/focus'
import { charOfWord, drawPlan, strokeFloor, voice } from '@/voice'
import { boardCommand, CMD_SAID, type BoardCmd } from '@/voice/commands'
import { useMicrophone } from 'voice-glow'
import { Voice } from '@/agent/fx'
import { missStart, stampFor, type Stamp } from '@/scenes/arc'
import { isCached, loadScene, prewarm, type Generate, type Loaded, type LoadStep } from '@/scenes/source'
import { STOCK, stockFor } from '@/scenes/stock'
import LiveWait from './LiveWait'
import { SkillCoin, cardOf, familyArt, kindArt, topicFamily, type Course, type FamilyKey } from '@/base/cards'
import { SET, type SetCard } from '@/base/cards/set'
import { boardHref } from '@/live/href'
import { gradeSayBack } from '@/scenes/validate'
import { SOURCES, acceptNotes, declineNotes, draftNotes, isSaved, isStored, isUnsent, makeNotes, notebook, notes, saveLessonLine, saveScene, saveSide } from '@/mvp/notebook'
import { CHALK, collect, lifetime, tierOf } from '@/mvp/economy'
import '@/mvp/board-clean.css'
import { useTrack } from './store'
import { MOCK_LESSONS } from '@/live/mock'
import { LiveLesson, SKILL_OF, cardOf as cardOfSkill, TOPIC_OF, applyCommand, emptyBoard, responseFor, skillOf, type LiveBoardState } from '@/live/adapter'
import { LiveClient, bases, liveScenes, studentFor } from '@/live/client'
import LiveStage from '@/live/LiveStage'
import StageFit from '@/scenes/StageFit'
import type { BeatName, ServerEvent, Transport, TurnMode } from '@/live/types'
import { frameOf } from '@/scenes/SceneView'

type Phase = 'intro' | 'idle' | 'loading' | 'guess' | 'lesson' | 'done'
type Stage = 'none' | 'ask' | 'ladder' | 'sayback' | 'catch'


/** Typed words that mean "go on" at a step with nothing to answer. */
const NEXT_WORDS = /^(next|ok|okay|go on|continue|got it|yes|yep|sure|show me|keep going|carry on)\b/i
/** A line that opens "by the way", "btw" or "/btw" (any case, optional comma) is a side question: returns the question
 *  without the prefix ('' when nothing follows it), or null when the line isn't one. Typed and spoken lines share it. */
export function btwQuestion(text: string): string | null {
  const m = /^\s*(?:\/btw|by the way|btw)(?![\w])[\s,.:;\u2014-]*/i.exec(text)
  return m ? text.slice(m[0].length).trim() : null
}
/** The student plainly asks to learn a topic: that turn may open or switch a lesson (everything else is an aside). */
const TEACH_WORDS = /^(please\s+)?(teach|show|explain|walk me through|take me through|let'?s learn|i want to learn|help me learn)\b/i

type PracticeQ = { item_id: string; text: string; stem?: string | null; options: string[] }
type Practice = { topic: string; qs: PracticeQ[]; i: number; picked: number | null; right: number | null; solution: string; correct: boolean | null; score: number; state: 'loading' | 'ask' | 'busy' | 'shown' | 'empty'; said?: string; unmatched?: boolean }
/** Bank text (TeX, markdown) as plain words, for matching a dictated answer. */
const plainOf = (t: string) => t.replace(/\\(frac|dfrac)\{([^{}]*)\}\{([^{}]*)\}/g, '$2/$3').replace(/\\[a-zA-Z]+/g, ' ').replace(/[$\\{}*`]/g, ' ').replace(/\s+/g, ' ').trim()
const LETTERS = 'ABCDEFGH'
/** A typed or spoken pick: "a", "b)", "option 2", "2", or the option's own words. */
export function pickOf(text: string, options: string[]): number | null {
  const t = text.toLowerCase().replace(/[^a-z0-9\s]/g, ' ').replace(/\s+/g, ' ').trim()
  const m = /^(?:option |answer |its |it s |the )?([a-h])$/.exec(t) || /^(?:option |answer )?([1-8])$/.exec(t)
  if (m) {
    const k = /[a-h]/.test(m[1]!) ? m[1]!.charCodeAt(0) - 97 : Number(m[1]) - 1
    return k >= 0 && k < options.length ? k : null
  }
  const norm = (x: string) => x.toLowerCase().replace(/[^a-z0-9]/g, '')
  const hits = options.map((o) => plainOf(o)).map((o, k) => (norm(o) && (norm(o) === norm(t) || (norm(t).length > 3 && norm(o).includes(norm(t))) || (norm(o).length > 3 && norm(t).includes(norm(o)))) ? k : -1)).filter((k) => k >= 0)
  return hits.length === 1 ? hits[0]! : null
}

function createBoard(mvp = false, showTour = true) {
  function seenIntro() {
    try {
      return sessionStorage.getItem('funda-board-intro') === '1'
    } catch {
      return false
    }
  }
  const S = proxy({
    phase: (!showTour || seenIntro() ? 'idle' : 'intro') as Phase,
    gain: '',
    notes: [] as string[],
    saved: new Set<string>(),
    guessed: '',
    loadingAt: 0,
    /** BRD-20, 03b Thinking: a lesson being written for over 600 ms shows the "Drawing it out" pose. */
    drawingOut: false,
    loadingSteps: [] as string[],
    introAt: 0,
    /** The tour's two try-it steps: Space or / pressed on step 2, the sample question answered on step 4. */
    introTried: { talk: false, pick: null as number | null },
    stage: 'none' as Stage,
    boardsOpen: false,
    drawerOpen: false,
    topicsOpen: false,
    flagOpen: false,
    typing: false,
    listening: false,
    paused: false,
    muted: false,
    speed: 1,
    draft: '',
    toast: '',
    line: '',
    /** The student's last ask and Plux's whole answer, on the Board until closed (typing always shows something). */
    reply: null as null | { id: string; q: string; a: string; state: 'thinking' | 'done' },
    /** Where the live lesson came from (stock, cache, model, explain, explain+plux): only stock and cache are full lessons. */
    liveSource: '',
    /** Practice from the question bank after a lesson that isn't a full one: graded on the server, one click a step. */
    practice: null as null | Practice,
    /** A plan change Plux proposed: the student decides (Accept or Not now). */
    change: null as null | { id: number | null; text: string; state: 'open' | 'busy' | 'done'; result?: string },
    lineKey: 0,
    interject: '',
    transcript: [] as string[],
    drawn: new Set<string>(),
    showFocus: false,
    showRule: false,
    showKey: false,
    showSlots: false,
    showWhy: false,
    dim: false,
    picked: null as Slot | null,
    showScaffold: false,
    ladderAt: 0,
    ladderMiss: false,
    lit: false,
    ring: null as { x: number; y: number } | null,
    pencil: null as { x: number; y: number } | null,
    beatAt: 0,
    beatFill: 0,
    reached: 0,
    browsing: false,
    byScroll: false,
    pull: 0,
    leaveOpen: false,
    btw: null as { q: string; a: string; about?: string } | null,
    /* The dock's "By the way" chip: the next line is a side question, answered in the chat panel. */
    /* /mvp: the board's side talk (side questions, questions that aren't answers) as assistant-ui messages. */
    talk: [] as { id: string; role: 'user' | 'assistant'; text: string; at: number; sources?: Source[] }[],
    pointing: null as { x: number; y: number } | null,
    stageBox: { w: 1200, h: 800 },
    earned: 0,
    nailed: false,
    /* MVP: how far up the hint ladder the student went (BRD-15). 0 is none, 4 is "just show me". */
    hint: 0,
    /* V2: on a phone the hint ladder folds into one "Stuck?" button until it's opened. */
    helpOpen: false,
    flagKind: '',
    /* Scene mode: the Board plays a generated or stock scene (src/scenes) through the same loop. */
    scene: false,
    sVar: false,
    /** LOOP-29: the lesson opens on its own question; a pass skips the teaching. */
    sCheck: false,
    /* R-223: on an Intermediate+ card Plux stays quiet: it speaks on a miss or when asked. */
    quiet: false,
    /* R-224: the one mistake Plux plants for "Catch it?" (an option id), shown on the drawing. */
    plant: null as { pick: string; label: string } | null,
    sAnswered: false,
    sTries: 0,
    sWalk: -1,
    sMark: [] as string[],
    sEvidence: [] as LessonEvidence[],
    sResult: null as null | { proof: 'proven' | 'practising' | 'unchanged'; paid: number; stamp: Stamp | null },
    /* Live lessons (src/live): what the backend has put on the board around the drawing, and how the lesson was made
       (the agent's tool calls, the source, the latency), for the quiet "how this was made" line on the title. */
    board: emptyBoard() as LiveBoardState,
    made: [] as string[],
    via: '' as Transport | ''
  })
  /* The scene itself stays out of the store: it's data the loop reads, not state the page tracks. */
  const X = { holdUntil: 0, loaded: null as Loaded | null, live: null as LiveLesson | null, client: null as LiveClient | null, chatReply: '', feedback: null as string | null }
  const face = { current: null as GuideHandle | null }
  const stageEl = { current: null as HTMLElement | null }
  const guideEl = { current: null as HTMLDivElement | null }
  const inputEl = { current: null as HTMLInputElement | HTMLTextAreaElement | null }
  /* /mvp: assistant-ui owns the composer's text; the Board clears it through this once it has taken a line. */
  const composer = { clear: () => {} }
  const pageEl = { current: null as HTMLElement | null }
  const treeEl = { current: null as SVGSVGElement | null }
  /* Vue's nextTick: run once the DOM has caught up with the store. The component flushes this after each commit. */
  const later: (() => void)[] = []
  function nextTick(fn: () => void) {
    later.push(fn)
    window.setTimeout(flush, 50)
  }
  function flush() {
    while (later.length) later.shift()!()
  }

  /* /mvp: one short line a step; the demo under it does the explaining (taste.md: objects, not paragraphs). */
  const INTRO = mvp
    ? [
        { art: 'book', t: 'I teach out loud', s: 'I ask, then answer. Sound on.' },
        { art: 'query', t: 'Cut in any time', s: 'Try it: hold Space, or press /.' },
        { art: 'tree', t: 'Just say it', s: 'Plain words work.' },
        { art: 'shield', t: 'Then a quick check', s: 'Try one: tap an answer.' }
      ]
    : [
        { art: 'book', t: 'I talk to you', s: 'Turn your sound on. I teach out loud and write as I go.' },
        { art: 'query', t: 'You can talk back', s: 'Hold Space and interrupt me. Typing works too.' },
        { art: 'tree', t: 'Just have a conversation', s: 'Ask why, say you’re lost, change the topic.' }
      ]




  /* The lesson's beats, in order. The bar sits on one and fills as the professor actually gets through it. */
  const BEATS = CHAPTERS.map((c) => c.t)
  /* You can always go back, and you can skip the explaining. You can't skip past a question you haven't answered, or the arrows would hand you the answer. */
  const FIRST_QUESTION = 3
  const jumpLimit = () => Math.max(FIRST_QUESTION, S.reached)
  function beat(at: number) {
    S.beatAt = at
    S.beatFill = 0
    S.reached = Math.max(S.reached, at)
  }

  /* One chapter at a time is how the board teaches. Scrolling past the edge of the page pulls back from it:
     the board shrinks under the hand, and past the catch the chapters take its place until one is picked. */
  let heldPause = false
  function browse(scrolled = false) {
    if (S.browsing || (S.phase !== 'lesson' && S.phase !== 'done')) return
    letGo()
    heldPause = S.paused
    S.paused = true
    S.byScroll = scrolled
    S.typing = false
    S.drawerOpen = false
    S.browsing = true
  }
  function backToLesson() {
    if (!S.browsing) return
    S.browsing = false
    S.paused = heldPause
    spend()
    if (S.stage === 'sayback') openTyping()
  }
  function pickChapter(i: number) {
    if (i === S.beatAt && S.phase === 'lesson') {
      heldPause = false
      backToLesson()
    } else {
      spend()
      jump(i)
    }
  }

  /* One scroll does one thing. It either moves the page, or pulls back from it, or has already been used up;
     it only gets to choose again after the wheel has been quiet for a moment, so a coasting trackpad cannot do two. */
  const CATCH = 150
  let wheelDoes: 'none' | 'page' | 'pull' | 'spent' = 'none'
  let wheelAt = 0
  let pulled = 0
  let slack = 0
  function letGo() {
    clearTimeout(slack)
    pulled = 0
    S.pull = 0
  }
  function spend() {
    wheelDoes = 'spent'
    wheelAt = performance.now()
  }
  function roomFor(down: boolean) {
    const el = pageEl.current
    /* a page that only overflows by a sliver has nothing worth scrolling to, so the pull starts straight away */
    if (!el || el.scrollHeight - el.clientHeight < 80) return false
    return down ? el.scrollTop + el.clientHeight < el.scrollHeight - 1 : el.scrollTop > 0
  }
  function onWheel(e: WheelEvent) {
    if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return
    if (e.timeStamp - wheelAt > 180) wheelDoes = 'none'
    wheelAt = e.timeStamp
    if (wheelDoes === 'spent') return e.preventDefault()
    if (wheelDoes === 'page' || (wheelDoes === 'none' && roomFor(e.deltaY > 0))) {
      wheelDoes = 'page'
      return
    }
    wheelDoes = 'pull'
    e.preventDefault()
    pulled += Math.abs(e.deltaMode === 1 ? e.deltaY * 32 : e.deltaY)
    S.pull = Math.min(1, pulled / CATCH)
    clearTimeout(slack)
    if (pulled >= CATCH) {
      wheelDoes = 'spent'
      browse(true)
    } else slack = window.setTimeout(letGo, 220)
  }
  let touchY = 0
  let touchPulls = false
  function onTouchStart(e: TouchEvent) {
    touchY = e.touches[0]?.clientY ?? 0
    touchPulls = false
  }
  function onTouchMove(e: TouchEvent) {
    const y = e.touches[0]?.clientY ?? touchY
    if (!touchPulls && roomFor(touchY > y)) {
      touchY = y
      return
    }
    touchPulls = true
    S.pull = Math.min(1, Math.abs(touchY - y) / CATCH)
    if (S.pull >= 1) browse(true)
  }

  const LEAVE = [
    { href: placeHref('today'), icon: 'home', t: 'Home', i: 2 },
    { href: placeHref('map'), icon: 'map', t: 'Plan', i: 1 },
    { href: placeHref('you'), icon: 'user', t: 'You', i: 0 }
  ]



  let run = 0
  let saying = 0
  const stale = Symbol('stale')

  async function wait(ms: number, id: number) {
    let left = ms / S.speed
    while (left > 0 || S.paused || S.btw || S.interject) {
      if (id !== run) throw stale
      await new Promise((r) => setTimeout(r, 40))
      if (!S.paused && !S.btw && !S.interject) left -= 40
    }
    if (id !== run) throw stale
  }

  /* Voice (src/voice/): the Board's listening flag is push to talk, its mute is the voice's, and barge-in holds it. */
  voice.attach(S)
  /** One 20 ms tick of a spoken line; a pause or side question holds it. Returns the line ms it covered (speed applies). */
  async function lineTick(id: number) {
    do {
      if (id !== run) throw stale
      await new Promise((r) => setTimeout(r, 20))
    } while (S.paused || S.btw || S.interject)
    if (id !== run) throw stale
    return 20 * S.speed
  }

  /** Speaks a line. `span` is the stretch of the bar these words fill; null leaves the bar to something else.
   *  BRD-22, 04b §A.4: caption, pointer and voice run on one clock per line (src/voice/lineClock.ts). A cue's time is
   *  its word's char offset ÷ line length × the clip's real duration, and the pencil leaves 150 ms early; voice off,
   *  the same maths runs on the 52 ms word timer. */
  async function say(text: string, id: number, span: [number, number] | null = [0, 1], cues: { word: number; fn: () => void; lead?: number }[] = [], minMs = 0) {
    S.transcript.push(text)
    S.lineKey += 1
    const words = text.split(' ')
    saying += 1
    try {
      const { voiced } = await voice.line(text, {
        cues: cues.map((c) => ({ char: charOfWord(text, c.word), fn: c.fn, lead: c.lead })),
        minMs,
        tick: () => lineTick(id),
        held: () => S.paused || !!S.btw || !!S.interject,
        show: (n) => {
          S.line = words.slice(0, n).join(' ')
          if (span) S.beatFill = span[0] + ((span[1] - span[0]) * n) / words.length
          face.current?.bob()
        }
      })
      /* A cut line (barge-in) holds the lesson where the voice stopped; the student's turn takes it from there. */
      await wait(voiced ? 250 : 420, id)
    } finally {
      saying -= 1
    }
  }
  /** The end card waits for the last spoken line: the server's closing `say` arrives right after the last grade. It
   *  shows once that line has finished (audio end, or the word reveal's time with voice off), never on the grade. */
  async function settleEnd() {
    const t0 = Date.now()
    while (Date.now() - t0 < 9000 && (Date.now() < X.holdUntil || saying > 0 || voice.player.speaking || S.paused || S.btw)) await new Promise((r) => setTimeout(r, 80))
  }

  async function draw(key: string, at: { x: number; y: number }, id: number) {
    S.pencil = at
    await wait(300, id)
    S.drawn = new Set(S.drawn).add(key)
    await wait(380, id)
  }

  function scrollDown() {
    nextTick(() => pageEl.current?.scrollTo({ top: pageEl.current.scrollHeight, behavior: 'smooth' }))
  }
  /* A lesson keeps its chalk title and drawing in view (review B2): it scrolls to the top, or only as far as a new
     block needs, never to the bottom. */
  function scrollTop() {
    nextTick(() => pageEl.current?.scrollTo({ top: 0, behavior: 'smooth' }))
  }
  function scrollTo(sel: string) {
    nextTick(() => pageEl.current?.querySelector(sel)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }))
  }
  /* V2: opening the hint ladder scrolls it clear of the speech bubble, which sits over the page's bottom on a phone. */
  function toggleHelp() {
    S.helpOpen = !S.helpOpen
    if (S.helpOpen) clearBubble()
  }
  /* On a phone the question's help row scrolls up just clear of the speech bubble; elsewhere the page goes to the top. */
  function askScroll() {
    if (phone()) clearBubble()
    else scrollTop()
  }
  function clearBubble() {
    nextTick(() => {
      const page = pageEl.current
      const row = page?.querySelector('.mv-help')
      const bubble = document.querySelector('.speech .bubble')
      if (!page || !row) return
      const limit = bubble ? bubble.getBoundingClientRect().top - 12 : page.getBoundingClientRect().bottom - 12
      const over = row.getBoundingClientRect().bottom - limit
      if (over > 0) page.scrollTo({ top: page.scrollTop + over, behavior: 'smooth' })
    })
  }

  function reset() {
    S.paused = false
    run += 1
    S.stage = 'none'
    S.line = ''
    S.interject = ''
    S.transcript = []
    S.drawn = new Set()
    S.showFocus = S.showRule = S.showKey = S.showSlots = S.showWhy = false
    S.dim = S.showScaffold = S.lit = S.ladderMiss = false
    S.picked = null
    S.ladderAt = 0
    S.hint = 0
    S.helpOpen = false
    S.ring = S.pencil = S.pointing = null
    S.beatAt = 0
    S.beatFill = 0
    S.reached = 0
    S.btw = null
    S.typing = false
    S.draft = ''
    composer.clear()
    S.browsing = false
    S.sVar = S.sAnswered = S.sCheck = false
    S.sTries = 0
    S.sWalk = -1
    S.sMark = []
    S.board = emptyBoard()
    X.live?.applied.clear()
  }

  function nextIntro() {
    face.current?.react('nod')
    if (S.introAt < INTRO.length - 1) S.introAt += 1
    else {
      try {
        sessionStorage.setItem('funda-board-intro', '1')
      } catch {
        /* It shows once more next visit. */
      }
      S.phase = 'idle'
    }
  }

  /** A lesson is being written now (BRD-20). The board names the step at once, and past 600 ms Plux takes the Thinking
   *  pose with "Drawing it out." If writing fails, startScene opens the stock scene with no error in between. */
  /** BRD-20: the named steps follow the real pipeline: writing, checking every answer, one repair, and the checked
   *  lesson when the written one still fails (04b §A.6). */
  const STEP_WORDS: Record<LoadStep, string> = { write: 'Writing this lesson for you', check: 'Checking every answer', repair: 'Fixing what didn’t check out', fallback: 'Opening the lesson checked ahead of time' }
  function onLoadStep(st: LoadStep) {
    const w = STEP_WORDS[st]
    const at = S.loadingSteps.indexOf(w)
    if (at >= 0) S.loadingAt = at
    else {
      S.loadingSteps = [...S.loadingSteps.slice(0, S.loadingAt + 1), w]
      S.loadingAt = S.loadingSteps.length - 1
    }
  }
  function drafting() {
    S.phase = 'loading'
    S.scene = true
    S.loadingSteps = ['Finding where you left off', 'Writing this lesson for you']
    S.loadingAt = 1
    S.drawingOut = false
    const t = setTimeout(() => {
      S.drawingOut = true
      face.current?.settle('thinking')
    }, 600)
    return () => {
      clearTimeout(t)
      S.drawingOut = false
      face.current?.settle(null)
    }
  }

  /* ── scene mode ───────────────────────────────────────────── */
  const sc = () => X.loaded!.scene
  const comp = () => componentOf<unknown>(sc().kind)
  const sData = () => (S.sVar ? sc().variant.data : sc().data)
  const sAsk = () => (S.sVar ? sc().variant.ask : (sc().beats.find((x) => x.ask)?.ask ?? sc().variant.ask))
  const sWalkLines = () => comp().walk(sData() as never, sAsk())
  function keepEv(e: LessonEvidence) {
    S.sEvidence = [...S.sEvidence.filter((x) => x.what !== e.what), e]
  }
  /** Everything on the board except what gives the answer away. */
  function revealAll() {
    S.drawn = new Set(comp().parts(sData() as never).filter((p) => p.t !== 'slot' && !p.secret).map((p) => p.id))
  }

  /* ── live lessons (src/live) ───────────────────────────────── */
  /** Puts one backend beat's board commands on the board, once: layout, writes, zoom, cites, checkpoints, and a step
   *  that adds a key to the drawing. Lines, marks and the ask are played by the loop through the adapted scene. */
  function applyLive(index: number | undefined) {
    const l = X.live
    if (!l || index === undefined || index < 0 || l.applied.has(index)) return
    const bt = l.beats[index]
    if (!bt) return
    l.applied.add(index)
    let st = S.board
    for (const cmd of bt.commands) {
      st = applyCommand(st, cmd)
      if (cmd.command === 'board_step' && l.front?.kind === 'tree') {
        const d = l.front.data as { keys: number[] }
        if (!d.keys.includes(cmd.value)) d.keys.push(cmd.value)
        S.drawn = new Set([...S.drawn, `e${cmd.value}`, `n${cmd.value}`])
      }
      if (cmd.command === 'board_checkpoint') S.made = [...S.made, `Checkpoint: ${cmd.name}`]
    }
    S.board = st
  }
  const liveBeat = (name: BeatName) => X.live && applyLive(X.live.indexOf(name))
  /** BRD-12 on the server: the answer is graded where the lesson was checked. The Board's own component works out the
   *  same answer, so a slow or missing grade falls back to it and the student is never left waiting. */
  async function gradeLive(pick: string, local: boolean) {
    const l = X.live
    const client = X.client
    if (!l || !client) return local
    const name: BeatName = S.sCheck ? 'placement' : S.sVar ? 'transfer' : 'your_turn'
    let beat = l.indexOf(name)
    if (beat < 0) beat = l.indexOf('placement')
    /* The server grades each question once and moves on; a retry after a walk-through is the drawing's own check. */
    if (l.graded.has(beat)) return local
    l.graded.add(beat)
    const front = S.sVar ? (l.variantFront ?? l.front!) : l.front!
    const response = responseFor(front, sData(), sAsk(), pick, l.askOf(beat)?.options ?? l.askOf(0)?.options)
    if (response === null) return local
    const g = await client.answer(l.sessionId, beat, response)
    /* The server says its own verdict (feedback_say_seq): the Board speaks that line, so its audio plays in step. */
    X.feedback = g?.feedback_say_seq !== undefined ? await voice.lineText(g.feedback_say_seq) : null
    if (g?.done) l.end()
    if (g && g.correct !== local) S.made = [...S.made, 'Graded on the server; it overruled the drawing’s own check']
    return g ? g.correct : local
  }
  /** Opens a lesson on this board. The loading steps say where it came from: checked ahead of time, or written now. */
  async function startScene(l: Loaded) {
    reset()
    paid.clear()
    X.loaded = l
    if (X.live && X.live.scene !== l.scene) X.live = null
    if (X.live) {
      /* A live lesson: the steps named while it was found are the real ones (the agent's tools); beat 0 is here, so
         it opens now while the later beats are still on their way. */
      S.scene = true
      S.sEvidence = []
      S.sResult = null
      S.earned = 0
      S.plant = null
      S.quiet = mvp && quietFor(l.scene.card)
      S.phase = 'loading'
      S.loadingSteps = [...S.loadingSteps.filter((x) => x !== 'Setting up the board'), 'Setting up the board']
      S.loadingAt = S.loadingSteps.length - 1
      const id = run
      try {
        await wait(150, id)
        S.loadingAt = S.loadingSteps.length
        /* An explain lesson has nothing to ask first: it teaches from its opening line. */
        void (X.live.explain ? teachScene() : openCheck())
      } catch (e) {
        if (e !== stale) throw e
      }
      return
    }
    S.scene = true
    S.sEvidence = []
    S.sResult = null
    S.earned = 0
    S.plant = null
    S.quiet = mvp && quietFor(l.scene.card)
    const id = run
    S.phase = 'loading'
    /* BRD-20, R-139: a cached lesson opens in under 300 ms, with one step named and no wait. */
    /* After a live draft the steps it named stay on screen and the list carries on; otherwise name the short path. */
    const drafted = !l.cached && l.tries > 0 && S.loadingSteps.length > 1
    const from = drafted ? S.loadingSteps.length : 0
    S.loadingSteps = l.cached ? ['Opening the lesson written for you'] : drafted ? [...S.loadingSteps, 'Setting up the board'] : ['Finding where you left off', 'Opening a lesson checked ahead of time', 'Setting up the board']
    S.loadingAt = from
    try {
      if (l.cached) {
        S.loadingAt = 1
        await wait(150, id)
        void openCheck()
        return
      }
      for (let i = from; i < S.loadingSteps.length; i++) {
        S.loadingAt = i
        await wait(700, id)
      }
      S.loadingAt = S.loadingSteps.length
      face.current?.react('cheer')
      await wait(400, id)
      void openCheck()
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  /** LOOP-29: every lesson opens with its own short check, on the whole drawing, before any teaching. No help on it:
   *  it asks what the student already knows. */
  async function openCheck() {
    if (S.quiet && plantFor()) return void catchIt()
    const id = ++run
    S.phase = 'lesson'
    try {
      await wait(300, id)
      S.showFocus = true
      S.sCheck = true
      S.drawerOpen = false
      revealAll()
      liveBeat('placement')
      const opening = X.live?.beats[0]?.commands.find((c) => c.command === 'board_say')
      await say(opening?.command === 'board_say' ? opening.text : 'Before I teach it, one question. Get it and we skip ahead.', id, [0, 0.15])
      S.stage = 'ask'
      S.showSlots = true
      askScroll()
    } catch (e) {
      if (e !== stale) throw e
    }
  }

  /** The mistake to plant: a wrong option, the first one the drawing can point at (or any wrong one). */
  function plantFor() {
    const c = comp()
    const d = sData() as never
    const a = sAsk()
    const right = c.answer(d, a)
    const pts = c.points?.(d, a) ?? null
    const wrong = c.options(d, a).filter((o) => o.id !== right)
    const o = wrong.find((x) => !pts || pts[x.id]?.length) ?? wrong[0]
    return o ? { pick: o.id, label: o.label } : null
  }
  /** R-224, the quiet opener: Plux answers the opening question itself, wrong on purpose, and asks "Catch it?". */
  async function catchIt() {
    const id = ++run
    S.phase = 'lesson'
    try {
      await wait(300, id)
      S.showFocus = true
      S.drawerOpen = false
      revealAll()
      const p = plantFor()!
      S.plant = p
      await say('You know this one, so I’ll keep quiet. Watch me.', id, [0, 0.1])
      const pts = comp().points?.(sData() as never, sAsk())
      const at = pts?.[p.pick] ?? []
      const part = comp().parts(sData() as never).find((x) => x.id === at[0])
      if (part) S.pencil = anchorOf(part)
      S.sMark = at
      await wait(LEAD_MS, id)
      await say(`My answer: ${p.label}. Catch it?`, id, [0.1, 0.2])
      S.pencil = null
      S.stage = 'catch'
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  /** "That's wrong": the slip is caught (M11 proof), then the student places it themselves as the opening check. */
  async function caught() {
    if (S.stage !== 'catch') return
    const id = ++run
    S.stage = 'none'
    keepEv({ what: 'Caught the slip', strength: 'strong', right: true })
    face.current?.feel('right')
    try {
      await say('Caught it. Your answer, then.', id, [0.2, 0.25])
      S.sMark = []
      S.plant = null
      S.sCheck = true
      S.stage = 'ask'
      S.showSlots = true
      askScroll()
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  /** "Looks right": the slip got through. Plux owns it, corrects it on the board, and teaches from where it slipped. */
  async function missedSlip() {
    if (S.stage !== 'catch' || !S.plant) return
    const id = ++run
    const c = comp()
    const d = sData() as never
    const a = sAsk()
    const p = S.plant
    S.stage = 'none'
    S.quiet = false
    keepEv({ what: 'Caught the slip', strength: 'weak', right: false })
    record('memories', `Missed a planted slip: ${sc().title}`, c.why(d, a, p.pick))
    face.current?.feel('notYet')
    try {
      await say(`I slipped on purpose. ${c.why(d, a, p.pick)}`, id, [0.2, 0.3])
      S.sMark = c.shows(d, a)
      await wait(900, id)
      S.sMark = []
      S.plant = null
      S.drawn = new Set()
      void teachScene(missStart(sc()))
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  /** Undo the quiet: Plux talks it through, from the usual opening check. */
  function talkMeThrough() {
    S.quiet = false
    S.plant = null
    S.sMark = []
    S.stage = 'none'
    void openCheck()
  }

  /** A generated lesson's chapters, for the pull-back view: the arc's seven steps, each with a line from what Plux says
   *  in it (the opening chapters) or what it asks of the student (the rest). */
  function sceneChapters() {
    const scene = sc()
    const said = (i: number) => {
      const bt = scene.beats[i]
      const t = bt ? plain(parseFocus(bt.say).text) : ''
      return (/^[^.?!]*[.?!]/.exec(t)?.[0] ?? t).trim()
    }
    const lines = [said(0) || 'Where this turns up, and today’s one question.', said(1) || 'The drawing goes on the board, a part at a time.', said(2) || scene.rule.replace(/\*/g, ''), sAsk().prompt, 'Through it a line at a time, with Plux.', scene.variant.title ?? 'A fresh one, on your own.', 'One line, in your own words, so it stays.']
    return ARC.map((t, i) => ({ t, d: lines[i]!, mins: CHAPTERS[i]?.mins ?? 1 }))
  }
  /** Which chapters of a generated lesson open: the one you're on, and any of the first four already reached (they
   *  re-teach from there). The later ones carry on only from where they are. */
  const sceneOpenable = (i: number) => i === S.beatAt || (i <= FIRST_QUESTION && i <= jumpLimit())
  /** Jumping back in a generated lesson: the board keeps what the earlier beats drew and teaches on from that chapter. */
  function jumpScene(to: number) {
    if (!sceneOpenable(to) || to > FIRST_QUESTION) return
    const beats = sc().beats
    const from = Math.min(to, beats.length - 1)
    S.browsing = false
    S.paused = false
    S.stage = 'none'
    S.sAnswered = false
    S.sCheck = false
    S.sVar = false
    S.showScaffold = false
    S.showSlots = false
    S.showRule = false
    S.sWalk = -1
    S.sMark = []
    S.plant = null
    S.dim = false
    S.lit = false
    S.drawn = new Set(beats.slice(0, from).flatMap((x) => x.draw ?? []))
    face.current?.react('nod')
    if (to <= 2) nextTick(() => pageEl.current?.scrollTo({ top: 0 }))
    void teachScene(from)
  }

  async function teachScene(from = 0) {
    const id = ++run
    S.phase = 'lesson'
    try {
      await wait(400, id)
      S.showFocus = true
      /* A live lesson's later beats are usually here by now; if not, wait a moment for them, then teach what came. */
      if (X.live && !X.live.complete) await X.live.waitFor('next-ask', 4000)
      if (id !== run) return
      const beats = sc().beats
      for (let i = from; i < beats.length; i++) {
        const bt = beats[i]!
        beat(Math.min(i, 3))
        applyLive(X.live?.beatOf[i])
        S.sMark = bt.mark ?? []
        /* BRD-22: focus tags come off the line before it's spoken; the pencil goes to each tagged part and arrives
           before the word that names it (04b §A.4). */
        const { text: line, tags } = parseFocus(bt.say)
        if (bt.draw?.length) {
          /* B3 on the line's clock (04b:84-87): the pencil draws each part in, in drawing order, as the line is
             spoken. Each part is a pair of cues: the pencil leaves 150 ms before its word, the stroke lands on it.
             No timers of their own: with voice they follow the clip, without it the word timer (src/voice). */
          const all = comp().parts(sData() as never)
          const plan = drawPlan(line, bt.draw, tags)
          let n = 0
          const strokes = plan.flatMap((s) => {
            const p = all.find((x) => x.id === s.ref)
            return [
              {
                word: s.word,
                fn: () => {
                  if (p) S.pencil = anchorOf(p)
                  /* 04b §A.6: with reduced motion the pencil is gone, so the part it would be drawing holds a steady mark. */
                  if (p && stillMotion()) S.sMark = [...(bt.mark ?? []), s.ref]
                }
              },
              {
                word: s.word,
                lead: 0,
                fn: () => {
                  S.drawn = new Set(S.drawn).add(s.ref)
                  S.beatFill = ++n / plan.length
                }
              }
            ]
          })
          await say(line, id, null, strokes, strokeFloor(plan.length))
          S.pencil = null
          S.sMark = bt.mark ?? []
        } else {
          /* A line with no tags but a mark still points: at the first marked part, before the first word. */
          const plan = tags.length ? tags : bt.mark?.length ? [{ ref: bt.mark[0]!, word: 0 }] : []
          if (!plan.length) await say(line, id)
          else {
            const all = comp().parts(sData() as never)
            const go = (ref: string) => {
              const p = all.find((x) => x.id === ref)
              /* A block of a composed figure has no pencil point; it takes the mark. */
              if (!p && !X.live?.hasBlock(ref)) return
              if (p) S.pencil = anchorOf(p)
              S.sMark = [...new Set([...(bt.mark ?? []), ref])]
            }
            /* Anything due at the first word goes now, and the line waits one lead so the pencil lands first. */
            const first = plan.filter((x) => x.word === 0)
            first.forEach((x) => go(x.ref))
            if (first.length) await wait(LEAD_MS, id)
            await say(line, id, [0, 1], plan.filter((x) => x.word > 0).map((x) => ({ word: x.word, fn: () => go(x.ref) })))
            S.pencil = null
          }
        }
        if (i >= 2 && !X.live?.explain) S.showRule = true
      }
      S.sMark = []
      if (X.live?.explain) {
        /* An explain lesson has nothing to answer: once its last beat is in (Plux's words on the Board), practice from
           the question bank takes over, so the student always has something to click. */
        const lv = X.live
        for (let t = 0; t < 160 && X.live === lv && !lv.beats.some((x) => x?.name === 'say_back'); t++) await wait(250, id)
        if (X.live !== lv) return
        await wait(1200, id)
        /* no say-back prompt: Plux already asked and answered every goal; practice follows on its own */
        S.typing = false
        void startPractice(lv.skillId)
        return
      }
      revealAll()
      liveBeat('your_turn')
      S.stage = 'ask'
      S.showSlots = true
      askScroll()
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  async function answerScene(pick: string) {
    if (S.stage !== 'ask' || !S.scene) return
    const c = comp()
    const d = sData() as never
    const a = sAsk()
    const id = ++run
    S.stage = 'none'
    S.showSlots = false
    face.current?.react('nod')
    const ok = await gradeLive(pick, pick === c.answer(d, a))
    /* The verdict: the server's own line when it graded (its audio is in step), then the Board's line after its
       first sentence; the Board's whole line when it graded locally. */
    const spoken = X.feedback
    X.feedback = null
    async function verdict(local: string, id: number, span: [number, number] | null = [0, 1]) {
      if (!spoken) return say(local, id, span)
      await say(spoken, id, span)
      const rest = local.replace(/^[^.?!]*[.?!]\s*/, '')
      if (rest) await say(rest, id, span)
    }
    if (id !== run) return
    try {
      if (S.sCheck) {
        S.sCheck = false
        if (ok) {
          /* A pass is strong evidence; the unseen variant, done alone, makes the second. Lesson skipped. */
          keepEv({ what: 'Checked first', strength: 'strong', right: true })
          S.lit = true
          face.current?.feel('firstTry')
          /* A live lesson the server has closed on this pass has no unseen one to give. */
          if (X.live?.ended && X.live.indexOf('transfer') < 0) {
            await verdict('First try, no hints. Lesson skipped.', id)
            return await sayBack(id)
          }
          await verdict('First try, no hints. Lesson skipped. One new one, on your own, makes it proof.', id)
          return await sceneVariant(id)
        }
        keepEv({ what: 'Checked first', strength: 'weak', right: false })
        face.current?.feel('notYet')
        record('memories', `Missed the opening check: ${sc().title}`, c.why(d, a, pick))
        await verdict(`Not yet. ${c.why(d, a, pick)} Let’s build it.`, id, [0, 0.2])
        S.lit = false
        S.drawn = new Set()
        return void teachScene(missStart(sc()))
      }
      if (S.sVar) {
        keepEv({ what: 'On your own', strength: ok ? 'strong' : 'medium', right: ok })
        S.sAnswered = true
        S.lit = true
        face.current?.feel(ok ? 'firstTry' : 'notYet')
        await verdict(ok ? 'Right, with no help at all. That’s the proof.' : `Not this time. ${c.why(d, a, pick)}`, id)
        return await sayBack(id)
      }
      S.sTries += 1
      if (ok) {
        const first = S.sTries === 1 && S.hint === 0
        keepEv({ what: 'Your turn', strength: (first ? 'strong' : 'medium') as Strength, right: true })
        S.sAnswered = true
        S.lit = true
        S.dim = false
        S.showScaffold = false
        face.current?.feel(first ? 'firstTry' : 'right')
        await verdict(first ? 'First try, no hints. That counts.' : 'That’s it. It counts, a little less because you had help.', id)
        return await sceneVariant(id)
      }
      S.dim = true
      face.current?.feel('notYet')
      record('memories', `Missed: ${sc().title}`, c.why(d, a, pick))
      await verdict(`Not yet. ${c.why(d, a, pick)}`, id, [0.5, 1])
      await walkScene(id)
    } catch (e) {
      if (e !== stale) throw e
    }
  }
  async function walkScene(id: number) {
    S.showScaffold = true
    S.sWalk = 0
    S.stage = 'ladder'
    beat(4)
    liveBeat('feedback')
    scrollTo('.scaffold')
    await say(sWalkLines()[0]!, id, null)
  }
  function stepScene() {
    if (S.stage !== 'ladder') return
    const lines = sWalkLines()
    face.current?.react('nod')
    if (S.sWalk + 1 < lines.length) {
      S.sWalk += 1
      S.beatFill = (S.sWalk + 1) / lines.length
      const id = ++run
      say(lines[S.sWalk]!, id, null).catch((e) => {
        if (e !== stale) throw e
      })
      return
    }
    S.stage = 'ask'
    S.showSlots = true
    S.dim = false
    S.interject = 'Your turn again.'
    setTimeout(() => S.interject === 'Your turn again.' && (S.interject = ''), 2200)
  }
  async function sceneVariant(id: number) {
    beat(5)
    await wait(700, id)
    /* A live lesson's unseen one is its transfer beat. If it never came, there is nothing unseen to give: go on to
       saying it back rather than repeat the same drawing. */
    if (X.live) {
      await X.live.waitFor('transfer', 3000)
      if (id !== run) throw stale
      if (X.live.indexOf('transfer') < 0) return await sayBack(id)
    }
    liveBeat('transfer')
    S.sVar = true
    S.sAnswered = false
    /* NB-04, NAV-05: the notes pane closes for a check done alone. */
    S.drawerOpen = false
    S.lit = false
    S.showScaffold = false
    S.showRule = false
    S.sWalk = -1
    S.drawn = new Set()
    scrollTop()
    await wait(200, id)
    revealAll()
    await say(plain(sc().variant.say), id)
    S.stage = 'ask'
    S.showSlots = true
    askScroll()
  }
  async function endScene(text: string) {
    const g = gradeSayBack(sc(), text)
    keepEv({ what: 'Say it back', strength: 'medium', right: g.met === g.of })
    S.stage = 'none'
    S.typing = false
    /* Read before the evidence lands, which may move the card off its claim. */
    const was = activeSkills().find((x) => x.id === sc().card)?.proof
    const claimed = was === 'claimed'
    let got = 0
    for (const r of asRecords(sc().card, S.sEvidence)) got += recordEvidence(r, log.today)
    const proven = meetsBar(evidenceFor(sc().card))
    if (proven) add({ tier: 1, title: `${sc().title}: proven on the Board`, why: `Two strong passes, one an unseen one done alone.${got ? ` +${got} points.` : ''}`, source: 'The Board', state: 'applied' })
    S.sResult = { proof: proven ? 'proven' : S.sEvidence.some((e) => e.right && e.strength !== 'weak') ? 'practising' : 'unchanged', paid: got, stamp: stampFor(S.sEvidence, proven, claimed, proven && was !== 'proven' && was !== 'fading') }
    /* ECO-11: the stamp also goes in the stamp book on You */
    if (S.sResult.stamp) collect(S.sResult.stamp)
    S.earned = got
    if (got) {
      S.gain = `+${got}`
      setTimeout(() => (S.gain = ''), 1300)
    }
    face.current?.feel(proven ? 'proven' : 'almost')
    S.beatFill = 1
    await settleEnd()
    S.phase = 'done'
  }

  async function startLesson(steps = ['Finding where you left off', 'Setting up the board', 'Pulling this week’s PYQs']) {
    reset()
    paid.clear()
    const id = run
    S.boardsOpen = false
    S.phase = 'loading'
    S.loadingSteps = steps
    S.loadingAt = 0
    try {
      for (let i = 0; i < steps.length; i++) {
        S.loadingAt = i
        await wait(ENTER.step, id)
      }
      S.loadingAt = steps.length
      face.current?.react('cheer')
      await wait(380 + ENTER.open, id)
      S.phase = 'guess'
    } catch (e) {
      if (e !== stale) throw e
    }
  }

  function snapToStart() {
    face.current?.feel('looking')
    void startLesson(['Reading your photo', 'Working out the topic', 'Setting up the board'])
  }

  function guess(pick: string, e: { currentTarget: EventTarget | null }) {
    S.guessed = pick
    face.current?.lookAt(e.currentTarget as Element)
    face.current?.feel(pick === 'Yes' ? 'surprised' : pick === 'No' ? 'notYet' : 'sheepish', 600)
    setTimeout(teach, 620)
  }

  /** The first four beats, from whichever one you ask for. */
  async function teach(from = 0) {
    const id = ++run
    S.phase = 'lesson'
    try {
      await wait(from ? 120 : 400, id)
      S.showFocus = true
      if (from <= 0) {
        beat(0)
        await say('Binary search trees today. They come up in round one of SDE interviews, so this one pays off.', id)
      }
      if (from <= 1) {
        beat(1)
        /* The tree draws on the line's clock (04b:84-87): each edge, then its node, as cues of the line. */
        const line = 'Every key takes the same small test at each node it meets.'
        const keys = NODES.flatMap((n) => [EDGES.find((e) => e.to === n.id)?.key, n.id].filter((k): k is string => !!k))
        const at = (k: string) => NODES.find((n) => n.id === k) ?? NODES.find((n) => n.id === EDGES.find((e) => e.key === k)?.to)!
        let done = 0
        const strokes = drawPlan(line, keys).flatMap((s) => [
          { word: s.word, fn: () => void (S.pencil = at(s.ref)) },
          {
            word: s.word,
            lead: 0,
            fn: () => {
              S.drawn = new Set(S.drawn).add(s.ref)
              if (NODES.some((n) => n.id === s.ref)) S.beatFill = ++done / NODES.length
            }
          }
        ])
        await say(line, id, null, strokes, strokeFloor(keys.length))
        S.pencil = null
      }
      S.showRule = true
      S.showWhy = true
      if (from <= 2) {
        beat(2)
        await say('Smaller goes left. Bigger goes right.', id)
      }
      S.showKey = true
      S.showSlots = true
      S.stage = 'ask'
      beat(3)
      scrollDown()
      await say('So where does 7 go? Tap a spot, or tell me.', id, [0, 0.5])
    } catch (e) {
      if (e !== stale) throw e
    }
  }

  async function pointAt(node: string, id: number) {
    const el = treeEl.current?.querySelector(`[data-node="${node}"]`)
    if (!el || !guideEl.current) return
    const box = el.getBoundingClientRect()
    S.pointing = { x: box.left + box.width / 2, y: box.top + box.height / 2 }
    const n = NODES.find((x) => x.id === node)!
    await wait(620, id)
    S.ring = { x: n.x, y: n.y }
    await wait(900, id)
    S.ring = null
    S.pointing = null
    await wait(420, id)
  }

  async function answer(slot: Slot) {
    if (S.stage !== 'ask') return
    const id = ++run
    S.stage = 'none'
    S.showSlots = false
    S.picked = slot
    try {
      if (slot.right) return await finish(id)
      S.dim = true
      face.current?.feel('notYet')
      await say(`Not yet. ${slot.miss}`, id, [0.5, 1])
      await pointAt(slot.blame, id)
      await walkDown(id)
    } catch (e) {
      if (e !== stale) throw e
    }
  }

  async function walkDown(id: number) {
    S.showScaffold = true
    S.ladderAt = 1
    S.stage = 'ladder'
    beat(4)
    S.beatFill = 1 / LADDER.length
    scrollDown()
    await say('Walk it down with me. 7 against 3: which way?', id, null)
  }

  async function chooseLadder(dir: 'left' | 'right') {
    if (S.stage !== 'ladder') return
    const row = LADDER[S.ladderAt]!
    if (row.answer !== dir) {
      S.ladderMiss = true
      face.current?.feel('recheck')
      S.interject = `Look at it again: is 7 bigger or smaller than ${row.against}?`
      setTimeout(() => (S.interject = ''), 2600)
      return
    }
    S.ladderMiss = false
    face.current?.react('nod')
    S.ladderAt += 1
    const id = ++run
    try {
      if (S.ladderAt >= LADDER.length) {
        S.stage = 'none'
        return await finish(id)
      }
      S.beatFill = S.ladderAt / LADDER.length
      const next = LADDER[S.ladderAt]!
      await say(`Good. 7 against ${next.against}?`, id, null)
    } catch (e) {
      if (e !== stale) throw e
    }
  }

  async function finish(id: number, replay = false) {
    S.dim = false
    S.picked = null
    S.showKey = false
    beat(5)
    await draw(NEW_EDGE.key, NEW_NODE, id)
    S.beatFill = 0.2
    await draw(NEW_NODE.id, NEW_NODE, id)
    S.beatFill = 0.4
    S.pencil = null
    S.lit = true
    if (!replay) face.current?.feel(S.ladderAt === 0 ? 'firstTry' : 'right')
    if (!replay) {
      /* Right without help moves the card. Right after a walk-through still pays, but the card waits for a clean one. */
      S.nailed = S.ladderAt === 0 && !S.hint
      award(10, 'placed', S.nailed ? 'Placed 7 first try, no hints' : S.hint ? 'Placed 7 with help' : 'One right placement after a walk-through', S.nailed)
    }
    await say('Right of 6. Smaller than 8, bigger than 3, bigger than 6.', id, [0.4, 1])
    await sayBack(id)
  }

  async function sayBack(id: number) {
    /* A lesson that isn't a full one (Plux's explanation): practice from the question bank instead of a say-back
       nobody knows how to answer. Every step is a click. */
    if (X.live && !['stock', 'cache'].includes(S.liveSource)) {
      S.typing = false
      S.showWhy = false
      beat(6)
      liveBeat('say_back')
      void startPractice(X.live.skillId)
      return
    }
    S.stage = 'sayback'
    S.typing = true
    S.showWhy = false
    beat(6)
    liveBeat('say_back')
    focusInput()
    await say(S.scene ? sc().sayBack.prompt : 'Last thing. Say the rule back in one line, your own words.', id, [0, 0.25])
  }

  /**
   * BRD-15 / STR-01, MVP only: a nudge, then one worked step, then the full walk-through. "Just show me" is always
   * there. Help lowers how strong the evidence is; it never costs points and is never refused.
   */
  const HINTS = ['Start at the top. Is 7 bigger or smaller than 8?', '7 is smaller than 8, so it goes left, to 3. Now: 7 against 3?']
  function help(level: 1 | 2 | 3) {
    if (S.stage !== 'ask') return
    S.hint = Math.max(S.hint, level)
    face.current?.feel('listening')
    if (S.scene) {
      if (level < 3) {
        S.interject = level === 1 ? `The rule: ${sc().rule.replace(/\*/g, '')}` : sWalkLines()[0]!
        S.transcript.push(S.interject)
        const said = S.interject
        setTimeout(() => S.interject === said && (S.interject = ''), 4800)
        return
      }
      const id = ++run
      S.stage = 'none'
      S.showSlots = false
      S.dim = true
      walkScene(id).catch((e) => {
        if (e !== stale) throw e
      })
      return
    }
    if (level < 3) {
      S.interject = HINTS[level - 1]!
      S.transcript.push(S.interject)
      setTimeout(() => S.interject === HINTS[level - 1] && (S.interject = ''), 4200)
      return
    }
    const id = ++run
    S.stage = 'none'
    S.showSlots = false
    S.dim = true
    walkDown(id).catch((e) => {
      if (e !== stale) throw e
    })
  }
  function showMe() {
    if (S.stage !== 'ask' && S.stage !== 'ladder') return
    S.hint = 4
    if (S.scene) {
      S.stage = 'none'
      S.showSlots = false
      S.showScaffold = false
      S.dim = false
      S.sAnswered = true
      S.lit = true
      keepEv({ what: S.sVar ? 'On your own' : 'Your turn', strength: 'weak', right: false })
      const id = ++run
      ;(async () => {
        await say(`${sWalkLines().at(-1)} I showed you this one, so it counts as practice, not proof.`, id)
        if (S.sVar) await sayBack(id)
        else await sceneVariant(id)
      })().catch((e) => {
        if (e !== stale) throw e
      })
      return
    }
    S.stage = 'none'
    S.showSlots = false
    S.showScaffold = false
    const id = ++run
    finish(id).catch((e) => {
      if (e !== stale) throw e
    })
  }

  /** Jumping to a chapter puts the board where that chapter starts and teaches on from there. Your words and notes stay. */
  function jump(to: number) {
    if (S.scene) return jumpScene(to)
    if (to < 0 || to >= BEATS.length || to > jumpLimit()) return
    const said = S.transcript
    const got = S.reached
    reset()
    S.transcript = said
    S.reached = got
    S.paused = false
    S.phase = 'lesson'
    face.current?.react('nod')
    S.showFocus = to >= 1
    if (to >= 2) S.drawn = new Set([...EDGES.map((e) => e.key), ...NODES.map((n) => n.id)])
    if (to >= 3) S.showRule = true
    if (to <= 2) nextTick(() => pageEl.current?.scrollTo({ top: 0 }))
    S.beatAt = to
    const id = ++run
    let going: Promise<unknown>
    if (to <= FIRST_QUESTION) going = teach(to)
    else if (to === 4) {
      S.dim = true
      S.showKey = true
      S.picked = SLOTS.find((s) => !s.right) ?? null
      going = walkDown(id)
    } else if (to === 5) going = finish(id, true)
    else {
      S.drawn = new Set([...S.drawn, NEW_EDGE.key, NEW_NODE.id])
      S.lit = true
      going = sayBack(id)
    }
    going.catch((e) => {
      if (e !== stale) throw e
    })
  }

  /* Going back over a chapter doesn't pay out twice. */
  const paid = new Set<string>()
  function award(n: number, what: string, ev?: string, moves = false) {
    if (paid.has(what)) return
    paid.add(what)
    let got = n
    if (ev) got = prove('bst', ev, moves)
    else journey.points += n
    S.earned += got
    S.gain = `+${got}`
    setTimeout(() => (S.gain = ''), 1300)
  }

  function save(key: string, text: string) {
    if (S.saved.has(key)) return
    S.saved = new Set(S.saved).add(key)
    S.notes.push(text)
    face.current?.feel('saved')
  }

  function why() {
    S.interject = 'Because everything smaller than 8 lives on its left. 7 is smaller, so left is the only place it can be.'
    S.transcript.push(S.interject)
    S.showWhy = false
    setTimeout(() => (S.interject = ''), 4200)
  }

  async function endLesson() {
    S.stage = 'none'
    S.typing = false
    face.current?.feel('almost')
    award(15, 'said-back')
    S.beatFill = 1
    await settleEnd()
    S.phase = 'done'
  }

  /** Out of a lesson goes to a blank board. Out of a blank board goes home. */
  function exitBoard() {
    if (S.phase === 'idle') {
      void goPlace(placeHref('today'))
      return
    }
    reset()
    S.scene = false
    X.loaded = null
    X.live = null
    S.made = []
    S.phase = 'idle'
    if (location.hash.startsWith('#board/') || location.hash.startsWith('#lessons/')) location.hash = 'board'
  }
  /** No hover on a touch screen, so the first tap opens the three ways out. */
  function tapExit(e: MouseEvent) {
    if ((e as PointerEvent).pointerType === 'touch' && !S.leaveOpen) S.leaveOpen = true
    else exitBoard()
  }

  /** Typed answers in a lesson: the option whose label the student typed (or most of it), else nothing. */
  function matchOption(text: string) {
    const norm = (x: string) => x.toLowerCase().replace(/[^a-z0-9.%-]+/g, ' ').trim()
    const t = norm(text)
    const opts = comp().options(sData() as never, sAsk())
    const exact = opts.find((o) => norm(o.label) === t || o.id.toLowerCase() === t)
    if (exact) return exact.id
    const hits = opts.filter((o) => norm(o.label).includes(t) || (t.length > 2 && t.includes(norm(o.label))))
    return hits.length === 1 ? hits[0]!.id : null
  }

  /* ── practice: bank questions on the Board ───────────────────────────────────────────── */
  /** Plux reads a practice line aloud (server voice over the open socket); captions only when it can't. */
  function speakPractice(text: string) {
    const sid = chosenSid()
    if (!sid || S.muted || !text.trim()) return
    void post('/api/board/live/say', { student_id: sid, text: text.slice(0, 1200) }).catch(() => {})
  }
  function readQuestion(p: Practice) {
    const q = p.qs[p.i]
    if (!q) return
    speakPractice(`Question ${p.i + 1}. ${plainOf(q.text)} ${q.options.map((o, k) => `${LETTERS[k]}: ${plainOf(o)}.`).join(' ')}`)
  }
  async function startPractice(topic: string) {
    const sid = chosenSid()
    if (!sid) return void finishPractice()
    S.practice = { topic, qs: [], i: 0, picked: null, right: null, solution: '', correct: null, score: 0, state: 'loading' }
    let qs: PracticeQ[] = []
    try {
      const r = await get<{ questions?: { item_id: string; text: string; stem?: string | null; options?: string[] | null }[] }>(`/api/students/${encodeURIComponent(sid)}/topics/${encodeURIComponent(topic)}/check`)
      qs = (r.questions ?? []).filter((q) => (q.options?.length ?? 0) >= 2).map((q) => ({ item_id: q.item_id, text: q.text, stem: q.stem, options: q.options! }))
    } catch {
      qs = []
    }
    if (S.practice?.topic !== topic) return
    S.practice = { ...S.practice, qs, state: qs.length ? 'ask' : 'empty' }
    if (qs.length) {
      speakPractice(`Now a quick check, ${qs.length === 1 ? 'one question' : `${qs.length} questions`}. Tap or say your answer.`)
      readQuestion(S.practice)
    } else speakPractice('No practice questions for this one yet.')
  }
  async function answerPractice(k: number | null, shown = false) {
    const p = S.practice
    const sid = chosenSid()
    const q = p?.qs[p.i]
    if (!p || !q || !sid || p.state !== 'ask') return
    p.state = 'busy'
    p.picked = k
    try {
      const r = await post<{ results?: { correct: boolean | null; answer?: string | null; solution?: string | null }[] }>(
        `/api/students/${encodeURIComponent(sid)}/topics/${encodeURIComponent(p.topic)}/check/answers`,
        { answers: [{ item_id: q.item_id, response: shown ? null : k, shown }] })
      const res = r.results?.[0]
      const letter = (res?.answer ?? '').trim().charAt(0).toUpperCase()
      p.right = LETTERS.includes(letter) && letter ? LETTERS.indexOf(letter) : null
      p.correct = shown ? null : (res?.correct ?? (p.right !== null ? p.right === k : null))
      p.solution = (res?.solution ?? '').trim()
      if (p.correct) p.score += 1
      face.current?.feel(p.correct ? 'right' : 'almost')
      const said = (S.interject = p.correct ? 'Right.' : shown ? 'Here it is.' : `Not quite. It’s ${plainOf(res?.answer ?? 'the marked one')}.`)
      setTimeout(() => S.interject === said && (S.interject = ''), 3200)
      const why = plainOf(p.solution).split(/(?<=[.!?])\s+/)[0] ?? ''
      speakPractice(`${said} ${why}`)
    } catch {
      p.correct = null
      p.solution = 'That didn’t reach the server. Tap Next to go on.'
    }
    p.state = 'shown'
  }
  function nextPractice() {
    const p = S.practice
    if (!p) return
    if (p.i + 1 < p.qs.length) {
      S.practice = { ...p, i: p.i + 1, picked: null, right: null, solution: '', correct: null, state: 'ask', said: undefined, unmatched: false }
      readQuestion(S.practice)
    } else {
      speakPractice(`That's it. ${p.score} of ${p.qs.length} right.`)
      finishPractice()
    }
  }
  /** A card with no lesson anywhere (the channel sent nothing, no stock): never a dead loading screen. */
  function noLesson(card: string) {
    S.phase = 'idle'
    void startPractice(skillOf(card))
  }
  function finishPractice() {
    S.practice = null
    S.interject = ''
    if (S.scene) void endScene(S.draft.trim())
    else S.phase = 'idle'
  }

  /** The student's call on a change card: the Professor's own approve/decline routes. */
  async function decideChange(yes: boolean) {
    const c = S.change
    const sid = chosenSid()
    if (!c || !c.id || !sid || c.state !== 'open') return
    c.state = 'busy'
    const base = `/api/students/${encodeURIComponent(sid)}/proposals/${c.id}`
    try {
      const r = await post<{ status?: string }>(yes ? `${base}/approve` : `${base}/decline`, yes ? {} : { reason: 'something_else' })
      c.result = r?.status === 'applied' ? 'Done. Your plan has it now.' : !yes || r?.status === 'declined' ? 'Okay, nothing changed.' : 'The plan couldn’t take that. Nothing changed.'
    } catch {
      c.result = 'That didn’t go through. Nothing changed.'
    }
    c.state = 'done'
    setTimeout(() => S.change === c && (S.change = null), 4000)
  }

  /** Voice control: a short line that is only a command runs the Board's own action (never sent to Plux). */
  function command(cmd: BoardCmd) {
    switch (cmd) {
      case 'skip':
        if (S.practice) finishPractice()
        else if (S.stage === 'sayback' && S.scene) void endScene('')
        break
      case 'show':
        if (S.practice?.state === 'ask') void answerPractice(null, true)
        else showMe()
        break
      case 'next':
        if (S.practice?.state === 'shown') nextPractice()
        else if (S.practice?.state === 'empty') finishPractice()
        else if (S.stage === 'ladder') stepScene()
        else if (S.paused) S.paused = false
        break
      case 'pause':
        voice.typed()
        S.paused = true
        break
      case 'resume':
        S.paused = false
        break
      case 'faster':
        S.speed = Math.min(1.5, S.speed + 0.25)
        break
      case 'slower':
        S.speed = Math.max(0.75, S.speed - 0.25)
        break
      case 'mute':
        S.muted = true
        break
      case 'unmute':
        S.muted = false
        break
      case 'notes':
        S.drawerOpen = true
        break
      case 'close':
        if (S.reply) S.reply = null
        else if (S.drawerOpen) closeDrawer()
        else S.typing = false
        break
      case 'lessons':
        location.hash = '#board'
        break
      case 'typing':
        openTyping()
        break
    }
    /* next, pause and resume show themselves; a bubble here would hold the lesson (S.interject pauses it) */
    if (cmd === 'next' || cmd === 'pause' || cmd === 'resume') return
    const said = (S.interject = CMD_SAID[cmd])
    setTimeout(() => S.interject === said && (S.interject = ''), 1800)
  }

  function submit() {
    const text = S.draft.trim()
    if (!text) return
    S.draft = ''
    composer.clear()
    const cmd = boardCommand(text)
    if (cmd) return void command(cmd)
    if (S.practice?.state === 'ask') {
      const k = pickOf(text, S.practice.qs[S.practice.i]!.options)
      S.practice.said = text
      S.practice.unmatched = k === null
      if (k !== null) return void answerPractice(k)
      speakPractice('Which option is that? Say A, B, C or D.')
      return
    }
    const side = btwQuestion(text)
    if (side !== null) {
      if (side) sideTalk(side)
      return
    }
    if (S.phase === 'idle' && liveTurn(text)) return
    if (S.phase === 'idle') return void startLesson(['Reading your question', 'Finding the right starting point', 'Setting up the board'])
    if (S.scene && S.stage === 'ask') {
      const pick = matchOption(text)
      if (pick) return void answerScene(pick)
      return void converse(text)
    }
    if (S.scene && S.stage === 'ladder') return NEXT_WORDS.test(text) ? stepScene() : void converse(text)
    if (S.stage === 'ask') {
      const t = text.toLowerCase()
      const slot = SLOTS.find((s) => s.match.test(t))
      if (slot) return void answer(slot)
      return void converse(text)
    }
    if (S.stage === 'ladder') {
      const t = text.toLowerCase()
      if (!/\b(left|right)\b/.test(t)) return void converse(text)
      return void chooseLadder(t.includes('left') ? 'left' : 'right')
    }
    if (S.stage === 'sayback') return S.scene ? endScene(text) : endLesson()
    converse(text)
  }
  /** A line that isn't an answer: a conversation turn. While a lesson is on the board it is an aside (the server
   *  answers in chat and never opens or switches the lesson) unless the student plainly asks to learn something. */
  function converse(text: string, mode: TurnMode = 'type') {
    const aside = S.phase !== 'idle' && !TEACH_WORDS.test(text.trim())
    if (liveTurn(text, mode, aside)) return
    S.interject = 'I can’t reach my notes right now. The board still works.'
    setTimeout(() => (S.interject = ''), 2800)
  }
  /** "By the way": a side conversation in the chat panel. The lesson waits while it is open. */
  function sideTalk(q: string, mode: TurnMode = 'type') {
    S.btw = { q, a: '' }
    S.drawerOpen = true
    liveTurn(q, mode, true, true)
  }
  /** A spoken line: an answer to the open question if it reads as one, else a conversation turn. */
  function spoken(t: string, mode: TurnMode) {
    const cmd = boardCommand(t)
    if (cmd) return void command(cmd)
    if (S.practice?.state === 'ask') {
      const k = pickOf(t, S.practice.qs[S.practice.i]!.options)
      S.practice.said = t
      S.practice.unmatched = k === null
      if (k !== null) return void answerPractice(k)
      speakPractice('Which option is that? Say A, B, C or D.')
      return
    }
    if (S.stage === 'sayback' && S.scene && !S.practice) return void endScene(t)
    const side = btwQuestion(t)
    if (side !== null) return void (side && sideTalk(side, mode))
    if (S.phase === 'idle') return void liveTurn(t, mode)
    if (S.scene && S.stage === 'ask') {
      const pick = matchOption(t)
      if (pick) return void answerScene(pick)
    }
    converse(t, mode)
  }
  /* ── the live channel (src/live): Plux's agent, lessons beat by beat, grading ──────────────── */
  let opening: ((started: boolean) => void) | null = null
  let chat: { id: string; text: string; side?: boolean; turn?: string } | null = null
  /** A late event from an earlier turn (a lesson's opening) must not touch the reply being written now. */
  const mine = (e: ServerEvent) => !chat?.turn || !e.turn_id || chat.turn === e.turn_id
  let turnTools: string[] = []
  const TOOL_WORDS: Record<string, string> = { find_skill: 'Finding the right lesson', open_lesson: 'Opening a lesson checked ahead of time', ground: 'Reading your notes', recall_student: 'Finding where you left off', select_scene: 'Opening the lesson', write_scene: 'Writing this lesson for you', check_scene: 'Checking every answer' }
  const toolWords = (name: string) => TOOL_WORDS[name] ?? `${name.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())}`
  function nameStep(w: string) {
    if (S.loadingSteps.includes(w)) return
    S.loadingSteps = [...S.loadingSteps, w]
    S.loadingAt = S.loadingSteps.length - 1
  }
  /** Shown while a reply streams: its last two sentences, so the bubble stays one short thought (voice copy rule). */
  const tail = (t: string) => (t.match(/[^.!?]+[.!?]+\s*|[^.!?]+$/g) ?? [t]).slice(-2).join('').trim()
  function onLive(e: ServerEvent) {
    switch (e.type) {
      case 'turn_start':
        turnTools = []
        if (chat && !chat.turn && e.turn_id) chat.turn = e.turn_id
        return
      case 'tool':
        turnTools.push(e.result_summary ? `${e.name}: ${e.result_summary}` : e.name)
        if (S.phase === 'loading') nameStep(toolWords(e.name))
        return
      case 'text_delta': {
        if (!chat || !mine(e)) return
        chat.text += e.text
        const m = S.talk.find((x) => x.id === chat!.id)
        if (m) m.text = chat.text
        if (chat.side && S.btw) S.btw.a = chat.text
        else if (S.reply?.id === chat.id) S.reply.a = chat.text
        else if (S.phase !== 'loading') {
          const said = (S.interject = tail(chat.text))
          setTimeout(() => S.interject === said && (S.interject = ''), 20000) // a dropped socket never holds the lesson
        }
        return
      }
      case 'change': {
        S.change = { id: e.proposal?.id ?? null, text: e.text, state: e.proposal?.id ? 'open' : 'done' }
        if (!e.proposal?.id) setTimeout(() => S.change?.text === e.text && (S.change = null), 6000)
        return
      }
      case 'scene_start': {
        X.live = new LiveLesson(e)
        S.reply = null
        S.liveSource = e.source ?? ''
        S.practice = null
        S.made = [...turnTools, e.source === 'model' ? 'Written for you, every answer checked' : e.source === 'cache' ? 'Written for you earlier, opened from cache' : 'Checked ahead of time']
        if (chat) S.interject = ''
        if (S.phase !== 'loading') {
          S.phase = 'loading'
          S.scene = true
          S.loadingSteps = turnTools.length ? turnTools.map((t) => toolWords(t.split(':')[0]!)) : ['Finding the right lesson']
          S.loadingAt = S.loadingSteps.length - 1
        }
        return
      }
      case 'beat': {
        const l = X.live
        if (!l || l.sessionId !== e.session_id) return
        const had = !!l.scene
        l.add(e.index, e.beat, e.beats)
        if (!had && l.scene) {
          opening?.(true)
          void startScene({ scene: l.scene, origin: l.source === 'model' ? 'live' : 'stock', tries: 0, errors: [], cached: l.source === 'cache' })
        }
        return
      }
      case 'say': {
        X.live?.addSay(e)
        /* A closing line is coming to the ear: the end card holds until it has played (voice), or until its words
           have had time to be read (voice off). */
        if (S.phase === 'lesson') X.holdUntil = Math.max(X.holdUntil, Date.now() + 900 + (S.muted ? e.text.split(' ').length * 60 : 0))
        return
      }
      case 'turn_end': {
        const ms = e.latency.first_beat_ms
        if (X.live && ms !== null && !S.made.some((x) => x.startsWith('First beat'))) S.made = [...S.made, `First beat in ${ms} ms`]
        opening?.(false)
        if (chat && !mine(e)) {
          /* an earlier turn ended; the reply being written goes on */
        } else if (chat?.side) chat = null
        else if (chat && S.reply?.id === chat.id) {
          if (!S.reply.a) S.reply.a = 'Here it is on the Board.'
          S.reply.state = 'done'
          chat = null
        } else if (chat) {
          const said = S.interject
          chat = null
          setTimeout(() => S.interject === said && (S.interject = ''), 4200)
        }
        return
      }
      case 'error':
        /* Never a dead end: an opening lesson falls back to the checked one; a chat turn says so in a line. */
        if (opening) return opening(false)
        if (chat && mine(e)) {
          const m = S.talk.find((x) => x.id === chat!.id)
          if (m && !m.text) m.text = 'I can’t reach my notes right now. The board still works.'
          if (chat.side && S.btw) S.btw.a = m?.text ?? ''
          else if (S.reply?.id === chat.id) S.reply = { ...S.reply, a: S.reply.a || 'I can’t reach my notes right now. Ask me again.', state: 'done' }
          else S.interject = 'I can’t reach my notes right now. The board still works.'
          chat = null
          setTimeout(() => (S.interject = ''), 3200)
        }
        return
    }
  }
  /** Opens the channel for the student the Board follows (journey.personaId → GET /api/board/students). */
  async function connectLive() {
    if (X.client) return X.client
    const client = new LiveClient(null)
    X.client = client
    client.on(onLive)
    voice.bindClient(client, { seqOf: (t) => X.live?.seqOf(t), turn: (t, mode) => void spoken(t, mode) })
    /* The student onboarding or the dev tools chose; a demo persona only when nobody has been picked. */
    const mine = chosenSid()
    const st = mine ? { id: mine } : studentFor(journey.personaId, await client.students())
    S.via = (st ? await client.setStudent(st.id) : null) ?? (await client.connect())
    return client
  }
  async function followPersona(personaId: string) {
    const client = X.client
    if (!client || chosenSid()) return // a real student stays; personas only steer the demo
    const st = studentFor(personaId, await client.students())
    if (st) S.via = (await client.setStudent(st.id)) ?? S.via
  }
  /** A card opened on the Board asks the live channel for its lesson. Resolves true once beat 0 is drawing; false if
   *  nothing came (the caller opens the checked stock lesson instead). */
  async function openLive(card: string, title: string) {
    S.phase = 'loading'
    S.scene = true
    S.loadingSteps = ['Finding where you left off']
    S.loadingAt = 0
    const client = await connectLive()
    chat = null
    return new Promise<boolean>((ok) => {
      const timer = setTimeout(() => done(false), 15000)
      function done(v: boolean) {
        if (opening !== done) return
        opening = null
        clearTimeout(timer)
        ok(v)
      }
      opening = done
      void client.turn(`Teach me ${title}`, { voice: !S.muted, mode: 'type', skill: skillOf(card) })
    })
  }
  /** A typed line that isn't an answer goes to Plux's agent. The reply streams into the thread and the bubble; if the
   *  agent opens a lesson, it arrives beat by beat on this board. */
  function liveTurn(text: string, mode: TurnMode = 'type', aside = false, side = false) {
    if (!X.client && !mvp) return false
    const at = Date.now()
    chat = { id: `a${at}-${S.talk.length}`, text: '', side }
    S.talk.push({ id: `u${at}-${S.talk.length}`, role: 'user', text, at }, { id: chat.id, role: 'assistant', text: '', at })
    S.transcript.push(text)
    if (!side) S.reply = { id: chat.id, q: text, a: '', state: 'thinking' }
    face.current?.feel('listening')
    const send = (c: LiveClient) => void c.turn(text, { voice: !S.muted, mode, ...(aside ? { aside: true } : {}) })
    if (X.client) send(X.client)
    else void connectLive().then(send)
    return true
  }

  /** A side question and Plux's answer, kept in the board's thread (assistant-ui messages on /mvp). */
  function talk(q: string, a: string, sources?: Source[]) {
    const at = Date.now()
    S.talk.push({ id: `u${at}-${S.talk.length}`, role: 'user', text: q, at }, { id: `a${at}-${S.talk.length}`, role: 'assistant', text: a, at, sources })
  }
  /** 04b §A.5: "what is this?" about a drawn part. The part goes along as context and Plux points at it; the answer
   *  comes from the lesson itself (its rule), and cites it. The lesson waits while the side talk is open. */
  function askAbout(partId: string) {
    if (!S.scene || S.stage === 'ask' || S.stage === 'catch') return
    const part = comp().parts(sData() as never).find((x) => x.id === partId)
    if (!part || !('label' in part)) return
    const label = part.label
    const rule = sc().rule.replace(/\*/g, '')
    const q = `What is ${label} here?`
    const a = `${label} is part of the ${comp().name.toLowerCase()} this lesson is built on, and it follows the lesson’s rule: ${rule} [1]`
    S.pencil = anchorOf(part)
    S.sMark = [partId]
    S.btw = { q, a, about: label }
    S.drawerOpen = true
    talk(q, a, [{ id: `lesson-${sc().card}`, n: 1, title: sc().title, snippet: rule, where: X.loaded?.origin === 'stock' ? 'Checked lesson' : 'Written for you', kind: 'note' }])
    S.transcript.push(`asked about ${label}`)
  }

  /** Closing the chat panel ends a side talk: the lesson picks up where it paused. */
  function closeDrawer() {
    S.drawerOpen = false
    if (S.btw) {
      S.btw = null
      S.sMark = []
      S.pencil = null
    }
  }
  function focusInput() {
    nextTick(() => inputEl.current?.focus())
  }
  function openTyping() {
    S.typing = true
    focusInput()
  }
  function cycleSpeed() {
    S.speed = S.speed === 1 ? 1.25 : S.speed === 1.25 ? 1.5 : S.speed === 1.5 ? 0.75 : 1
  }
  function sendFlag() {
    S.flagOpen = false
    /* BRD-18: recorded, and visible to admins. */
    record('flags', `Flag: ${S.flagKind || 'Something else'}`, `Board, ${BEATS[S.beatAt] ?? 'lesson'}`)
    S.flagKind = ''
    face.current?.feel('sheepish')
    // /mvp: the app's glass toast stack. The frozen prototype (/) keeps its own strip.
    if (mvp) return void toast.success('Flagged', { description: 'This moment goes to review with the board attached.' })
    S.toast = 'Flagged. This moment goes to review with the board attached.'
    setTimeout(() => (S.toast = ''), 3000)
  }

  const inField = (e: KeyboardEvent) => ['INPUT', 'TEXTAREA'].includes((e.target as HTMLElement).tagName)

  function onKeyDown(e: KeyboardEvent) {
    if (S.phase === 'intro' && mvp) {
      if (S.introAt === 1 && (e.code === 'Space' || e.key === '/')) {
        e.preventDefault()
        S.introTried.talk = true
        face.current?.react('nod')
        return
      }
      if (S.introAt === 3 && /^[abc]$/i.test(e.key)) {
        S.introTried.pick = e.key.toLowerCase().charCodeAt(0) - 97
        return
      }
      if (e.key === 'Enter' || e.key === 'ArrowRight') {
        e.preventDefault()
        nextIntro()
      }
      return
    }
    if (e.key === 'Escape') {
      if (S.reply && !S.typing) S.reply = null
      else if (S.browsing) backToLesson()
      else if (S.flagOpen) S.flagOpen = false
      else if (S.topicsOpen) S.topicsOpen = false
      else if (S.drawerOpen) closeDrawer()
      else if (S.typing) S.typing = false
      return
    }
    if (inField(e) || S.browsing) return
    /* No speech to text on this build: Space and v open typing instead of a mic that can't hear. */
    const ears = voice.state.sttUp
    if (e.code === 'Space') {
      e.preventDefault()
      if (ears) S.listening = true
      else openTyping()
    } else if (e.key === '/') {
      e.preventDefault()
      openTyping()
    } else if (e.key === 'v') {
      if (ears) S.listening = !S.listening
      else openTyping()
    }
  }
  function onKeyUp(e: KeyboardEvent) {
    if (e.code === 'Space' && !inField(e)) S.listening = false
  }
  function measure() {
    const el = stageEl.current
    if (el) S.stageBox = { w: el.clientWidth, h: el.clientHeight }
  }

  const phone = () => S.stageBox.w < 640
  const guideSize = () => (phone() ? 72 : 100)

  const guideTransform = () => {
    const size = guideSize()
    const pad = phone() ? 12 : 28
    const homeTop = S.stageBox.h - size - (phone() ? 14 : 22)
    if (S.pointing && stageEl.current) {
      const b = stageEl.current.getBoundingClientRect()
      const x = S.pointing.x - b.left - pad - size / 2
      const y = S.pointing.y - b.top - homeTop - size / 2
      return `translate(${x}px, ${y}px) scale(0.26)`
    }
    if (S.phase === 'intro' || S.phase === 'idle' || S.phase === 'loading' || S.phase === 'guess') {
      const x = S.stageBox.w / 2 - pad - size / 2
      /* V3: on a phone the toolbar wraps, so on /mvp the guide waits below it instead of sitting on the speed control. */
      const idleTop = mvp && phone() ? 92 : 46
      const y = (S.phase === 'loading' ? S.stageBox.h / 2 - size - 96 : S.phase === 'idle' ? idleTop : 54) - homeTop
      return `translate(${x}px, ${y}px) scale(1.15)`
    }
    return 'translate(0, 0)'
  }

  /** What the professor looks like right now, from what the lesson is doing. */
  const mood = (): MoodId => {
    if (S.flagOpen) return 'flagged'
    if (S.browsing) return 'rest'
    if (S.paused) return 'paused'
    if (S.listening) return 'listening'
    /* an empty board: the blank hexagon cell (the egg is retired; lead, 5 Dec: use Plux's states everywhere) */
    if (S.phase === 'idle' || S.phase === 'intro') return 'newBoard'
    if (S.phase === 'loading') return 'thinking'
    if (S.phase === 'guess' || S.stage === 'ask' || S.stage === 'ladder' || S.btw) return 'asking'
    if (S.stage === 'sayback') return 'listening'
    if (S.phase === 'done') return 'almost'
    return 'rest'
  }

  /* Where the mic sits, measured from the bar's right edge, so the fill starts on it. */
  const micRight = () => {
    const tool = S.typing ? 48 : 56
    return 5 + (S.phase === 'lesson' || (S.typing && S.draft) ? tool : 0) + tool / 2
  }
  const bubble = () => S.interject || S.line
  /** One line on what to do now (the Board's coach), by where the lesson is. */
  const coach = () => {
    const talk = voice.state.sttUp ? 'hold Space to talk' : 'press / to type'
    if (S.phase === 'idle') return `Pick a lesson below, or ask Plux anything: ${talk}.`
    if (S.phase === 'done') return 'Pick what’s next below, or ask Plux anything.'
    if (S.practice?.state === 'ask') return 'Tap an answer, or say “a”, “b” or “c”.'
    if (S.practice?.state === 'shown') return 'Tap Next, or say “next”.'
    if (S.phase !== 'lesson') return ''
    if (X.live?.explain) return ''
    if (S.stage === 'ask') return 'Tap an answer on the Board, or say it.'
    if (S.stage === 'ladder') return 'Say “next” to go on.'
    if (S.stage === 'sayback') return 'Say what it’s for in one line, then tap Check.'
    if (S.paused) return 'Paused. Say “resume” to go on.'
    return `Listen along. Say “pause”, or ask a question: ${talk}.`
  }
  const placeholder = () => {
    if (S.phase === 'idle') return voice.state.sttUp ? 'Ask Plux anything, or hold Space to talk' : 'Ask anything, or paste a question'
    if (S.stage === 'sayback') return 'In your own words…'
    if (S.stage === 'ask' || S.stage === 'ladder') return 'Answer, or ask me anything'
    return 'Ask anything. Start with “by the way” for a side question'
  }

  /* The page takes the wheel natively: React's wheel listener is passive, and a pull has to cancel the scroll. */
  function setPage(el: HTMLElement | null) {
    pageEl.current?.removeEventListener('wheel', onWheel)
    pageEl.current = el
    el?.addEventListener('wheel', onWheel, { passive: false })
  }
  function unmount() {
    run += 1
    X.client?.close()
    X.client = null
  }

  return {
    drafting,
    onLoadStep,
    S, face, stageEl, guideEl, inputEl, composer, treeEl, setPage, flush, unmount,
    INTRO, BEATS, LEAVE, jumpLimit, sceneChapters, sceneOpenable, browse, backToLesson, pickChapter, onTouchStart, onTouchMove, letGo,
    caught, missedSlip, talkMeThrough, askAbout,
    nextIntro, startLesson, snapToStart, guess, teach, answer, chooseLadder, jump, save, why, endLesson, tapExit,
    submit, closeDrawer, openTyping, cycleSpeed, sendFlag, help, toggleHelp, showMe, onKeyDown, onKeyUp, measure, exitBoard,
    phone, guideSize, guideTransform, mood, micRight, bubble, placeholder, coach,
    X, sc, comp, sData, sAsk, sWalkLines, startScene, answerScene, stepScene,
    connectLive, openLive, followPersona, liveTurn, decideChange, startPractice, answerPractice, nextPractice, finishPractice, noLesson, command,
    /** For the voice lane (src/voice/): the live client (setAudioSink, interrupt) and a spoken line's seq. */
    liveClient: () => X.client,
    seqOf: (text: string) => X.live?.seqOf(text)
  }
}

function devGenerator(): Generate | undefined {
  const q = new URLSearchParams(typeof location === 'undefined' ? '' : location.search)
  const g = q.has('dev') ? q.get('gen') : null
  if (g !== 'slow' && g !== 'fail' && g !== 'live') return undefined
  const ms = g === 'live' ? 300 : g === 'slow' ? 4000 : 1400
  return (card) => new Promise((ok, no) => setTimeout(() => (g === 'fail' ? no(new Error('The writer timed out')) : ok(stockFor(card))), ms))
}

/** `?mock#board/<skill_id>`: a recorded mock lesson (like the DNS explain one) opens through the same live path as a stock card. */
const mockLessonFor = (card: string) => bases().mock && MOCK_LESSONS.has(card)

/** The Board. With `card` (from #board/<card>) it opens that card's lesson, a scene played through the same loop. */
export default function LearnBoard({ card }: { card?: string }) {
  const mvp = useMvp()
  // A named lesson is already a choice to start; the tour belongs to the blank Board.
  const [b] = useState(() => createBoard(mvp, !card))
  const S = b.S
  const starts = S.phase === 'idle' && mvp ? lessonCards() : { rows: [], starters: [] }
  const liveStarts = useLiveStarts(!!mvp && !card)
  const mine = liveStarts.rows
  /* a chosen student's own counts (rewards: weeks kept, chalk to spend), never the demo persona's */
  const own = !!chosenSid() && strictLive()
  useTrack(top)
  useEffect(() => { if (own) void loadTopCounts(chosenSid()!) }, [own])
  /* NB-04, NAV-05: the notes pane stays shut while a check is answered alone (the opening check, the unseen one). */
  const closedForCheck = S.stage === 'ask' && (S.sCheck || S.sVar)
  useEffect(() => {
    if (!card) return
    let live = true
    /* Dev only (?dev&gen=slow|fail|live): stands in for the backend's scene writer, so the waiting and fallback states
       can be seen. No network; the frontend never calls a model. */
    const gen = devGenerator()
    const student = { goal: journey.personas[journey.personaId].goal, level: 'practising' as const, mistakes: [] }
    const local = () => {
      /* BRD-20: a cached scene opens at once, so there is nothing to draw out. */
      const done = gen && !isCached(card, student) ? b.drafting() : () => {}
      loadScene(card, student, gen, gen && !isCached(card, student) ? b.onLoadStep : undefined).then((l) => {
        done()
        if (live && l) void b.startScene(l)
        else if (live && !l) b.noLesson(card)
        /* R-139: write the next two cards ahead while this one is played. */
        if (live) void prewarm(rank(candidates(), 30, exploring()).map((p) => p.id).filter((id) => id !== card), student, gen)
      })
    }
    /* A card the backend teaches comes over the live channel (or its mock), beat by beat; anything else, or a channel
       that sends nothing, opens the checked stock lesson here. */
    /* a chosen student's own topic (Today's step, a row below) has no stock scene: the live channel teaches it */
    const own = !!chosenSid() && strictLive() && !stockFor(card)
    if (!gen && (SKILL_OF[card] || mockLessonFor(card) || own)) void b.openLive(card, TOPIC_OF[card] ?? MOCK_LESSONS.get(card)?.title ?? liveNames.get(card) ?? card.replace(/_/g, ' ')).then((ok) => live && !ok && local())
    else local()
    return () => {
      live = false
    }
  }, [card, b])
  /* The blank Board talks to Plux's agent too: open the channel once there is no card to open it. */
  useEffect(() => {
    if (!card) void b.connectLive()
  }, [card, b])
  useTrack(S, journey, notebook, voice.state)
  /* The voice (src/voice): a mic or speech problem is said once, on the Board's own toast, in words that name the way
     round it. The listening pill below takes the mic's level for its glow while the student holds to talk. */
  const V = voice.state
  useEffect(() => {
    if (!V.problem) return
    if (mvp) toast.warning(V.problem)
    else {
      const said = (S.toast = V.problem)
      setTimeout(() => S.toast === said && (S.toast = ''), 4000)
    }
    voice.state.problem = ''
  }, [V.problem, mvp, S])
  const mic = useMicrophone()
  const hearing = S.listening && V.sttUp
  useEffect(() => {
    if (hearing) void mic.start()
    else mic.stop()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hearing])
  const transcribing = V.phase === 'transcribing'
  /* The Board follows the chosen persona's synthetic student on the backend. */
  const personaId = journey.personaId
  useEffect(() => {
    void b.followPersona(personaId)
  }, [personaId, b])
  // Run what the script asked to do once the DOM caught up (Vue's nextTick).
  useLayoutEffect(() => b.flush())

  const firstBoards = useRef(true)
  useEffect(() => {
    if (firstBoards.current) {
      firstBoards.current = false
      return
    }
    b.measure()
  }, [S.boardsOpen, b])
  /* While you say the rule back, the bar fills as you write. */
  const firstDraft = useRef(true)
  useEffect(() => {
    if (firstDraft.current) {
      firstDraft.current = false
      return
    }
    if (S.stage === 'sayback') S.beatFill = 0.25 + 0.7 * Math.min(1, S.draft.trim().length / 48)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [S.draft])
  useEffect(() => {
    b.measure()
    const ro = new ResizeObserver(b.measure)
    if (b.stageEl.current) ro.observe(b.stageEl.current)
    window.addEventListener('keydown', b.onKeyDown)
    window.addEventListener('keyup', b.onKeyUp)
    return () => {
      b.unmount()
      ro.disconnect()
      window.removeEventListener('keydown', b.onKeyDown)
      window.removeEventListener('keyup', b.onKeyUp)
    }
  }, [b])

  const { INTRO, BEATS, LEAVE } = b
  const phase = S.phase
  const stage = S.stage
  const bubble = b.bubble()
  const guideSize = b.guideSize()
  const inLesson = phase === 'lesson' || phase === 'done'
  const ink = (n: { x: number; y: number }, i: number) => wobble(n.x, n.y, 30, i + 2)
  /* "Saved" is said once the notebook holds the line (NB-10); until then it is "Not saved yet" and retries. */
  const saveBtn = (key: string, text: string) => {
    const src = `board-${key}`
    const kept = mvp ? isStored(src) : S.saved.has(key)
    const unsent = mvp && isUnsent(src)
    return (
      <button className={cx(mvp ? 'pill small ghosted mv-save' : 'save', { on: kept })} onClick={() => (b.save(key, text), mvp && saveLessonLine(src, text, own && card && !stockFor(card) ? skillOf(card) : BOARD_SKILL))}>
        <Icon name={kept ? 'check' : 'plus'} size={13} /> {kept ? 'Saved' : unsent ? 'Not saved yet' : 'Save to notes'}
      </button>
    )
  }

  return (
    <BoardTalk b={b}>
    <div className={cx('learn', { 'boards-on': S.boardsOpen })} style={mvp ? ({ '--chalk': CHALK[tierOf(lifetime()).tier] } as CSSProperties) : undefined}>
      <div className="learn-sky">
        <Sky />
      </div>
      <NotebookPane />
      {/* The shell: it lives under the board, and the board slides over to uncover it. The three icons move in here, the panel button exactly where it was. */}
      <aside className={cx('boards', { open: S.boardsOpen })} inert={!S.boardsOpen} aria-label="Boards">
        <header className="b-tools">
          <button className="ghost" style={{ '--i': 0 } as CSSProperties} aria-label="Hide boards" title="Hide boards" onClick={() => (S.boardsOpen = false)}>
            <Icon name="panel" />
          </button>
          <button className="ghost" style={{ '--i': 1 } as CSSProperties} aria-label={S.muted ? 'Unmute' : 'Mute'} title="Voice" onClick={() => (S.muted = !S.muted)}>
            <Icon name={S.muted ? 'mute' : 'sound'} />
          </button>
          <button className="ghost" style={{ '--i': 2 } as CSSProperties} aria-label="Flag this" title="Flag this" onClick={() => (S.flagOpen = true)}>
            <Icon name="flag" />
          </button>
        </header>
        {mvp ? <LessonRows b={b} /> : (<>
        <button
          className="board-new"
          onClick={() => {
            b.exitBoard()
            S.boardsOpen = false
          }}
        >
          <Icon name="plus" size={16} /> New board
        </button>
        <h4>Courses</h4>
        <div className="course-row">
          <div>
            <b>Data Structures</b>
            <small>3 boards</small>
          </div>
          <button className="ghost" aria-label="New board in Data Structures">
            <Icon name="plus" size={16} />
          </button>
        </div>
        <button className="board-row on">Binary search trees</button>
        <button className="board-row">Recursion, by hand</button>
        <button className="board-row">Heaps vs trees</button>
        <div className="course-row">
          <div>
            <b>Operating Systems</b>
            <small>Mid-sem in 19 days</small>
          </div>
          <button className="ghost" aria-label="New board in Operating Systems">
            <Icon name="plus" size={16} />
          </button>
        </div>
        <h4>General</h4>
        <button className="board-row">Why is quicksort fast?</button>
        <p className="muted">Boards you start with your own question show up here.</p>
        </>)}
      </aside>

      <main
        ref={(el) => {
          b.stageEl.current = el
        }}
        className="stage"
      >
        <header className="bar">
          <div className={cx('tools glass left', { away: S.boardsOpen })} inert={S.boardsOpen}>
            <button className="ghost" style={{ '--d': -1 } as CSSProperties} aria-label="Show boards" title="Boards" onClick={() => (S.boardsOpen = true)}>
              <Icon name="panel" />
            </button>
            <button className="ghost" style={{ '--d': 0 } as CSSProperties} aria-label={S.muted ? 'Unmute' : 'Mute'} title="Voice" onClick={() => (S.muted = !S.muted)}>
              <Icon name={S.muted ? 'mute' : 'sound'} />
            </button>
            <button className="ghost" style={{ '--d': 1 } as CSSProperties} aria-label="Flag this" title="Flag this" onClick={() => (S.flagOpen = true)}>
              <Icon name="flag" />
            </button>
            <NotebookPaneButton className="ghost" bare label="Notebook" />
          </div>
          {inLesson && (
            <StepPlayer
              steps={S.scene ? ARC.length : BEATS.length}
              names={S.scene ? ARC : BEATS}
              at={S.beatAt}
              fill={S.beatFill}
              playing={!S.paused && phase === 'lesson'}
              jumps
              limit={b.jumpLimit()}
              chapters={S.browsing}
              onChapters={() => (S.browsing ? b.backToLesson() : b.browse())}
              onJump={b.jump}
              onToggle={() => (phase === 'lesson' ? (S.paused = !S.paused) : phase === 'done' ? (location.hash = '#board') : void b.startLesson())}
            >
              {S.scene && b.X.loaded ? topicOf(b.sc().card, b.sc().title) : 'Search trees'}
            </StepPlayer>
          )}
          <div className="tools-r">
            {inLesson && (
              <span className="meters board-meters">
                <span>
                  <Icon name="flame" bold size={18} />
                  <Count value={own ? top.weeks : journey.streak} />
                </span>
                <span className="xp">
                  <Icon name="bolt" bold size={18} />
                  <Count value={own ? top.wallet : journey.points} />
                  {S.gain && <em className="gain">{S.gain}</em>}
                </span>
              </span>
            )}
            <div className="tools glass">
              <button className="ghost speed" aria-label="Speaking speed" title="Speaking speed" onClick={b.cycleSpeed}>
                {S.speed}x
              </button>
              <button className="ghost" aria-label="What's left to cover" title="What's left" onClick={() => (S.topicsOpen = true)}>
                <Icon name="list" />
              </button>
              <button className="ghost" aria-label="Words and notes" title={closedForCheck ? 'Closed during the check' : 'Words and notes'} disabled={closedForCheck} onClick={() => (S.drawerOpen ? b.closeDrawer() : (S.drawerOpen = true))}>
                <Icon name="notes" />
              </button>
            </div>
            <div className="leave-slot">
              <nav className={cx('leave glass', { open: S.leaveOpen })} aria-label="Leave the board">
                {LEAVE.map((l) => (
                  <a key={l.href} className="ghost tip-down" href={l.href} aria-label={l.t} data-tip={l.t} style={{ '--i': l.i } as CSSProperties}>
                    <Icon name={l.icon} size={22} />
                  </a>
                ))}
                <button className="ghost tip-down" aria-label="Exit board" data-tip="Exit" onClick={(e) => b.tapExit(e.nativeEvent)}>
                  <Icon name="exit" />
                </button>
              </nav>
            </div>
          </div>
        </header>

        {phase === 'intro' && mvp ? (
          /* /mvp: Plux says each step itself, in its own hand, with the thing shown working rather than a picture of
             it. Step 1 lights the real Voice button up top. Skip is always there. */
          <section className="intro mv-intro" data-step={S.introAt} aria-live="polite">
            <div key={S.introAt} className="mv-intro-say">
              <p className="mv-intro-count">
                {S.introAt + 1} of {INTRO.length}
              </p>
              <h2>{INTRO[S.introAt]!.t}</h2>
              <p className="mv-intro-hand">{INTRO[S.introAt]!.s}</p>
              <IntroDemo art={INTRO[S.introAt]!.art} talked={S.introTried.talk} picked={S.introTried.pick} onPick={(k) => (S.introTried.pick = k)} />
              <div className="mv-intro-acts">
                <button className="pill accent" onClick={b.nextIntro} autoFocus>
                  {S.introAt < INTRO.length - 1 ? 'Next' : 'Let’s go'} <Icon name="arrow" size={16} />
                </button>
                {S.introAt < INTRO.length - 1 && (
                  <button
                    className="pill ghosted"
                    onClick={() => {
                      S.introAt = INTRO.length - 1
                      b.nextIntro()
                    }}
                  >
                    Skip
                  </button>
                )}
              </div>
              <div className="mv-intro-pips" aria-hidden="true">
                {INTRO.map((_, n) => (
                  <i key={n} className={cx({ on: n === S.introAt, done: n < S.introAt })} />
                ))}
              </div>
            </div>
          </section>
        ) : phase === 'intro' ? (
          <section className="intro">
            <div key={S.introAt} className="intro-card pop-in">
              <div className="sunburst">
                <Dim name={INTRO[S.introAt]!.art} size={110} />
              </div>
              <h2>{INTRO[S.introAt]!.t}</h2>
              <p>{INTRO[S.introAt]!.s}</p>
              <button className="pill accent block" onClick={b.nextIntro}>
                {S.introAt < INTRO.length - 1 ? 'Next' : 'Let’s go'}
              </button>
              <div className="pips">
                {INTRO.map((_, n) => (
                  <i key={n} className={n === S.introAt ? 'on' : undefined} />
                ))}
              </div>
            </div>
          </section>
        ) : phase === 'idle' ? (
          /* Empty board: also the new-board screen. Image, text or voice all start from the dock. */
          <section className="idle">
            <h2 className="board-q fade-up">What are we working out?</h2>
            <p className="fade-up idle-sub" style={{ '--i': 1 } as CSSProperties}>
              Snap a problem, type it or just say it. Or pick up where you left off.
            </p>
            {mvp ? (
              <>
                {mine ? <>
                <div className="cards">
                  {mine.slice(0, 3).map((l, i) => (
                    <a key={l.topic} className="fade-up card row-card" style={{ '--i': i + 2 } as CSSProperties} href={`#board/${encodeURIComponent(l.topic)}`}>
                      <span className={cx('tile art', ['blue', 'pis', 'lav', 'mar'][i % 4])} style={!l.card && l.family ? { background: `url(${familyArt(l.family)}) center / cover` } : undefined}>
                        {l.card ? <SkillCoin c={l.card} s={64} /> : <img src={kindArt('step')} alt="" width={64} height={64} style={{ objectFit: 'contain' }} />}
                      </span>
                      <span className="row-copy">
                        <b>
                          {l.name}
                          <em className={cx('mv-row-why', { first: i === 0 })}>{l.why}</em>
                        </b>
                        <small>{l.line}</small>
                      </span>
                      <span className="row-c">
                        <Icon name="chev" size={16} />
                      </span>
                    </a>
                  ))}
                </div>
                <LessonCatalogue />
                {mine.length > 3 && (
                  <div className="any fade-up" style={{ '--i': 7 } as CSSProperties}>
                    {mine.slice(3).map((t) => <a key={t.topic} href={`#board/${encodeURIComponent(t.topic)}`}>{t.name}</a>)}
                  </div>
                )}
                </> : own ? (
                  /* strict live, a chosen student: their own steps or a wait, never the demo persona's lessons */
                  liveStarts.failed ? (
                    <p className="fade-up idle-sub" role="alert" style={{ '--i': 2 } as CSSProperties}>
                      Your lessons didn’t load. <button type="button" className="pill small ghosted" onClick={liveStarts.retry}>Try again</button>
                    </p>
                  ) : <LiveWait what="your lessons" compact />
                ) : <>
                <div className="cards">
                  {starts.rows.map((l, i) => (
                    <a key={l.card} className="fade-up card row-card" style={{ '--i': i + 2 } as CSSProperties} href={l.href}>
                      <span className={cx('tile art', ['blue', 'pis', 'lav', 'mar'][i % 4])}>
                        {cardOf(l.skill).art ? <SkillCoin c={cardOf(l.skill)} s={64} /> : <Dim name="tree" size={56} />}
                      </span>
                      <span className="row-copy">
                        <b>
                          {l.topic}
                          {l.why && <em className={cx('mv-row-why', { first: i === 0 })}>{l.why}</em>}
                        </b>
                        <small>{l.line}</small>
                      </span>
                      <span className="row-c">
                        <Icon name="chev" size={16} />
                      </span>
                    </a>
                  ))}
                </div>
                <LessonCatalogue />
                {starts.starters.length > 0 && (
                  <div className="any fade-up" style={{ '--i': 7 } as CSSProperties}>
                    {starts.starters.map((t) => (
                      <a key={t.t} href={t.href}>
                        {t.t}
                      </a>
                    ))}
                  </div>
                )}
                </>}
              </>
            ) : (
            <div className="cards">
              <button className="fade-up card row-card" style={{ '--i': 2 } as CSSProperties} onClick={() => void b.startLesson()}>
                <span className="tile blue">
                  <Dim name="tree" size={56} />
                </span>
                <span className="row-copy">
                  <b>Binary search trees</b>
                  <small>Continue: where does a new key go?</small>
                </span>
                <span className="row-c">
                  <Icon name="chev" size={16} />
                </span>
              </button>
              <button className="fade-up card row-card" style={{ '--i': 3 } as CSSProperties} onClick={() => void b.startLesson()}>
                <span className="tile pis">
                  <Dim name="schedule" size={56} />
                </span>
                <span className="row-copy">
                  <b>Scheduling</b>
                  <small>Operating Systems, mid-sem in 19 days</small>
                </span>
                <span className="row-c">
                  <Icon name="chev" size={16} />
                </span>
              </button>
              <button className="fade-up card row-card" style={{ '--i': 4 } as CSSProperties} onClick={() => void b.startLesson(['Picking 10 questions', 'Matching them to your goal', 'Setting up the board'])}>
                <span className="tile lav">
                  <Dim name="query" size={56} />
                </span>
                <span className="row-copy">
                  <b>Find my gaps</b>
                  <small>10 questions, then a plan</small>
                </span>
                <span className="row-c">
                  <Icon name="chev" size={16} />
                </span>
              </button>
            </div>
            )}
            {!mvp && (
            <div className="any fade-up" style={{ '--i': 5 } as CSSProperties}>
              {['Why is quicksort fast?', 'Explain deadlocks', 'Normal forms, simply'].map((t) => (
                <button key={t} onClick={() => void b.startLesson(['Reading your question', 'Finding the right starting point', 'Setting up the board'])}>
                  {t}
                </button>
              ))}
            </div>
            )}
          </section>
        ) : phase === 'loading' ? (
          /* the way into a lesson: the same Entering as an Arena studio, inside the board's own frame */
          <section className="loading">
            <Entering
              inline
              art={<Dim name={(S.scene && b.X.loaded && ART[b.X.loaded.scene.kind]) || 'tree'} size={44} />}
              title={S.scene && b.X.loaded ? topicOf(b.sc().card, b.sc().title) : (card && stockFor(card) ? topicOf(card, stockFor(card)!.title) : 'Your lesson')}
              steps={S.drawingOut ? [...S.loadingSteps, 'Drawing it out'] : S.loadingSteps}
              at={S.loadingAt}
              phase={S.loadingAt >= S.loadingSteps.length && S.loadingSteps.length > 0 ? 'open' : 'work'}
            />
          </section>
        ) : phase === 'guess' ? (
          <section className="guess">
            <div className="guess-card pop-in">
              <small>Quick guess before we start</small>
              <h2>In a search tree, is the smallest key always the leftmost?</h2>
              <div className="row">
                {['Yes', 'No', 'Not sure'].map((g) => (
                  <button key={g} className={cx('pill ghosted', { picked: S.guessed === g })} onClick={(e) => b.guess(g, e)}>
                    {g}
                  </button>
                ))}
              </div>
              <button
                className={mvp ? 'pill small ghosted mv-skip-ask' : 'quiet-link'}
                onClick={() => {
                  b.face.current?.feel('bored')
                  void b.teach()
                }}
              >
                Skip lesson prompts
              </button>
            </div>
          </section>
        ) : (
          <section
            ref={b.setPage}
            className={cx('page', { quiet: phase === 'done', away: S.browsing, pulling: S.pull > 0, stage: !!S.scene && b.X.loaded })}
            style={{ '--pull': S.pull } as CSSProperties}
            inert={S.browsing}
            onTouchStart={(e) => b.onTouchStart(e.nativeEvent)}
            onTouchMove={(e) => b.onTouchMove(e.nativeEvent)}
            onTouchEnd={b.letGo}
            onTouchCancel={b.letGo}
          >
            {S.scene && b.X.loaded ? (
              <ScenePage b={b} />
            ) : (
            <>
            {S.showFocus && (
              <div className="focus write-in">
                <small>Today’s focus</small>
                <h2>
                  <mark>Where does a new key go?</mark>
                </h2>
                {saveBtn('focus', 'Where does a new key go? Walk down, comparing at each node.')}
              </div>
            )}

            <svg
              ref={(el) => {
                b.treeEl.current = el
              }}
              className={cx('tree', { dim: S.dim })}
              viewBox="0 0 640 372"
              role="img"
              aria-label="A binary search tree: 8 at the root, 3 and 10 below it, 1 and 6 below 3."
            >
              {EDGES.map((e) => (
                <g key={e.key}>{S.drawn.has(e.key) && <path className={cx('ink', { lit: S.lit && PATH_TO_NEW.includes(e.key) })} pathLength={1} d={edgePath(e.from, e.to)} />}</g>
              ))}
              {S.drawn.has(NEW_EDGE.key) && <path className="ink lit" pathLength={1} d={edgePath(NEW_EDGE.from, NEW_EDGE.to)} />}
              {NODES.map((n, i) => (
                <g key={n.id} data-node={n.id}>
                  {S.drawn.has(n.id) && (
                    <>
                      <path className={cx('ink node', { lit: S.lit && PATH_TO_NEW.includes(n.id) })} pathLength={1} d={ink(n, i)} />
                      <text className="write-in" x={n.x} y={n.y + 9}>
                        {n.label}
                      </text>
                    </>
                  )}
                </g>
              ))}
              {S.drawn.has(NEW_NODE.id) && (
                <g className="proven">
                  <path className="ink node lit" pathLength={1} d={ink(NEW_NODE, 8)} />
                  <text className="write-in" x={NEW_NODE.x} y={NEW_NODE.y + 9}>
                    7
                  </text>
                </g>
              )}

              {S.showKey && (
                <g className="key write-in">
                  <path className="ghostline" d={wobble(566, 56, 30, 11)} />
                  <text x="566" y="65">
                    7
                  </text>
                  <text className="note" x="566" y="112">
                    new key
                  </text>
                </g>
              )}

              {S.showSlots &&
                SLOTS.map((s) => (
                  <g
                    key={s.id}
                    className="slot"
                    role="button"
                    tabIndex={0}
                    aria-label={s.label}
                    onClick={() => void b.answer(s)}
                    onKeyDown={(e) => e.key === 'Enter' && void b.answer(s)}
                    onPointerEnter={(e) => b.face.current?.lookAt(e.currentTarget, 0.9)}
                  >
                    <path className="ghostline" d={edgePath(s.parent, s.id, s)} />
                    <circle cx={s.x} cy={s.y} r="26" />
                    <text x={s.x} y={s.y + 7}>
                      ?
                    </text>
                  </g>
                ))}
              {S.picked && !S.picked.right && (
                <g className="missed write-in">
                  <circle cx={S.picked.x} cy={S.picked.y} r="26" />
                  <text x={S.picked.x} y={S.picked.y + 9}>
                    7
                  </text>
                </g>
              )}

              {S.ring && <circle className="ring" pathLength={1} cx={S.ring.x} cy={S.ring.y} r="42" />}

              {S.pencil && (
                <g className="pencil" style={{ transform: `translate(${S.pencil.x + 20}px, ${S.pencil.y - 42}px)` }}>
                  <path d="M0 40L6 22 26 2l12 12-20 20z" fill="var(--text)" />
                  <path className="tip" d="M0 40l6-18 12 12z" fill="var(--accent)" />
                </g>
              )}
            </svg>

            {S.showRule && (
              <p className="rule write-in">
                Smaller goes <mark>left</mark>. Bigger goes <mark>right</mark>. {saveBtn('rule', 'Smaller goes left. Bigger goes right.')}
              </p>
            )}

            {mvp && (stage === 'ask' || stage === 'ladder') && (
              <div className="mv-help fade-up" data-req="BRD-15" role="group" aria-label="Help">
                <span>Stuck?</span>
                {stage === 'ask' && (
                  <>
                    <button className={cx('pill small ghosted', { picked: S.hint >= 1 })} onClick={() => b.help(1)}>
                      A nudge
                    </button>
                    <button className={cx('pill small ghosted', { picked: S.hint >= 2 })} disabled={S.hint < 1} onClick={() => b.help(2)}>
                      One step
                    </button>
                    <button className="pill small ghosted" disabled={S.hint < 2} onClick={() => b.help(3)}>
                      Walk me through
                    </button>
                  </>
                )}
                <button className="pill small" onClick={b.showMe}>
                  Just show me
                </button>
                <small>Help never costs points. It only changes how strongly this counts.</small>
              </div>
            )}

            </>
            )}

            {stage === 'sayback' && !S.practice && (
              <button className={cx('pill accent check-my fade-up', { dull: !S.draft.trim() })} onClick={b.submit}>
                Check my answer
              </button>
            )}

            {S.showScaffold && !S.scene && (
              <div className="scaffold fade-up">
                <p className="notyet">{S.hint === 3 ? 'Walk it down with me:' : 'Not yet. Walk it down:'}</p>
                {LADDER.map((r, i) => (
                  <div key={r.against} className={cx('rung', { done: i < S.ladderAt, now: i === S.ladderAt })}>
                    <span>7 vs {r.against}</span>
                    <i>→</i>
                    {i < S.ladderAt ? (
                      <b>{r.answer}</b>
                    ) : i === S.ladderAt ? (
                      <span className="choices">
                        <button className="pill matte" onClick={() => void b.chooseLadder('left')}>
                          left
                        </button>
                        <button className="pill matte" onClick={() => void b.chooseLadder('right')}>
                          right
                        </button>
                      </span>
                    ) : (
                      <b className="blank">______</b>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* Outside the scrolling page: the card never moves the drawing, and the scrim covers the whole canvas. */}
          {phase === 'done' && S.scene && b.X.loaded && <SceneEnd b={b} />}
          {phase === 'done' && !S.scene && (
            <div className="end-wrap">
              <div className="endcard pop-in">
                <div className="end-top">
                  <span className={cx('tile', S.nailed ? 'pis' : 'neutral')}>
                    <Dim name={S.nailed ? 'shield' : 'sprout'} size={60} />
                  </span>
                  <div>
                    <small>{S.nailed ? 'Proven' : 'Almost proven'}</small>
                    <h2>Inserting into a search tree</h2>
                  </div>
                </div>
                {S.nailed ? (
                  <p>
                    Right on the first try, with no hints. <b>Strong evidence.</b> Your Search trees card is yours, and it comes back for review before it fades.
                  </p>
                ) : S.hint === 4 ? (
                  <p>
                    You asked me to show you, so this one is <b>weak evidence</b>. Next time you’ll get an unseen tree to place alone, and passing that counts as proven.
                  </p>
                ) : S.hint ? (
                  <p>
                    Right, with a hint. <b>Medium evidence:</b> one fresh tree without help and this counts as proven.
                  </p>
                ) : (
                  <p>
                    One right placement after a walk-through. <b>Medium evidence:</b> one fresh tree without help and this counts as proven.
                  </p>
                )}
                <div className="tally">
                  <span>
                    <Dim name="bolt" size={22} /> +{S.earned} points
                  </span>
                  <span>
                    <Dim name="flame" size={22} /> Day {journey.streak} kept
                  </span>
                </div>
                <ul>
                  <li>
                    <span>Next open</span>Deleting a node with two children
                  </li>
                  <li>
                    <span>Comes back</span>Thursday, in your daily set
                  </li>
                </ul>
                <div className="row">
                  <button className="pill dark" onClick={() => void b.startLesson()}>
                    Try a fresh tree
                  </button>
                  <a className="pill outline" href={placeHref('today')}>
                    Back to today
                  </a>
                </div>
              </div>
            </div>
          )}

        {inLesson && (
          <p className={cx('pull-hint glass', { pulling: S.pull > 0 })} style={{ '--pull': S.pull } as CSSProperties} aria-hidden="true">
            <Icon name="book" size={16} />
            Keep going for chapters
          </p>
        )}

        <Transition name="chap">
          {S.browsing &&
            (S.scene && b.X.loaded ? (
              <Chapters key="chapters" at={S.beatAt} reached={S.reached} limit={b.jumpLimit()} done={phase === 'done'} swallow={S.byScroll} onPick={b.pickChapter} onClose={b.backToLesson} list={b.sceneChapters()} openable={b.sceneOpenable} thumb={(i) => <SceneThumb b={b} i={i} />} />
            ) : (
              <Chapters key="chapters" at={S.beatAt} reached={S.reached} limit={b.jumpLimit()} done={phase === 'done'} swallow={S.byScroll} onPick={b.pickChapter} onClose={b.backToLesson} />
            ))}
        </Transition>

        {/* The guide, its words and the dock stay at the bottom left. */}
        {phase === 'lesson' && !S.browsing && (
          <div className="speech">
            {S.showWhy && stage !== 'ladder' && (
              <button className={mvp ? 'pill small ghosted fade-up' : 'why fade-up'} onClick={b.why}>
                wait, why left at 8?
              </button>
            )}
            {bubble && (
              <div key={S.lineKey} className={cx('bubble', { behind: S.btw })} aria-live="polite">
                {bubble.split(' ').map((w, i) => (
                  <span key={i} className="w">
                    {w}&nbsp;
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        <div
          ref={(el) => {
            b.guideEl.current = el
          }}
          className="guide"
          style={{ transform: b.guideTransform(), width: `${guideSize}px`, height: `${guideSize}px` }}
        >
          <Guide ref={b.face} mood={b.mood()} size={guideSize} tone="Moon" />
        </div>

        {/* Practice from the question bank: every step is a click (or a word), graded on the server. */}
        {S.practice && !S.browsing && (() => {
          const p = S.practice
          const q = p.qs[p.i]
          return (
            <section className="board-practice" aria-label="Practice">
              <header>
                <span>{p.state === 'empty' ? 'Practice' : `Practice · ${p.i + 1} of ${p.qs.length}`}</span>
                {p.qs.length > 0 && <span>{p.score} right</span>}
              </header>
              {p.state === 'loading' && <p className="bp-q">Finding questions from your course…</p>}
              {p.state === 'empty' && (
                <>
                  <p className="bp-q">No practice questions for this one yet. You’ve got the idea on the Board.</p>
                  <div className="bp-row">
                    <button className="pill small" onClick={b.finishPractice}>Done</button>
                  </div>
                </>
              )}
              {q && p.state !== 'loading' && p.state !== 'empty' && (
                <>
                  {q.stem && <p className="bp-stem"><MathText text={q.stem} /></p>}
                  <p className="bp-q"><MathText text={q.text} /></p>
                  <ol className="bp-opts">
                    {q.options.map((o, k) => (
                      <li key={k}>
                        <button
                          className={cx('bp-opt', { right: p.state === 'shown' && p.right === k, wrong: p.state === 'shown' && p.picked === k && p.right !== k, picked: p.picked === k })}
                          disabled={p.state !== 'ask'}
                          onClick={() => void b.answerPractice(k)}
                        >
                          <b>{LETTERS[k]}</b>
                          <span><MathText text={o} /></span>
                        </button>
                      </li>
                    ))}
                  </ol>
                  {p.said && (
                    <p className="bp-said">
                      {p.unmatched && p.state === 'ask' ? 'I heard: ' : 'You said: '}
                      <MathText text={p.said} />
                      {p.unmatched && p.state === 'ask' ? ' Which option is that?' : ''}
                    </p>
                  )}
                  {p.state === 'shown' && p.solution && <p className="bp-sol"><MathText text={p.solution} /></p>}
                  <div className="bp-row">
                    {p.state === 'ask' && (
                      <button className="pill small ghosted" onClick={() => void b.answerPractice(null, true)}>Show me the answer</button>
                    )}
                    {p.state === 'shown' && (
                      <button className="pill small" onClick={b.nextPractice}>{p.i + 1 < p.qs.length ? 'Next question' : 'Finish'}</button>
                    )}
                    <button className="pill small ghosted" onClick={b.finishPractice}>Skip</button>
                  </div>
                </>
              )}
            </section>
          )
        })()}

        {/* Say it back in a full lesson: a way forward by click too (Check, or Skip). */}
        {stage === 'sayback' && phase === 'lesson' && !S.practice && S.scene && !S.browsing && (
          <div className="board-sayback">
            <button className={cx('pill small', { dull: !S.draft.trim() })} onClick={() => (S.draft.trim() ? b.submit() : b.openTyping())}>
              {S.draft.trim() ? 'Check my answer' : 'Type my answer'}
            </button>
            <button className="pill small ghosted" onClick={() => b.command('skip')}>Skip</button>
          </div>
        )}

        {/* Plux's answer to what the student just typed or said: on the Board until closed. */}
        {S.reply && !S.browsing && phase !== 'intro' && (
          <div className="board-reply" role="status" aria-live="polite">
            <button className="board-reply-x" aria-label="Close" onClick={() => (S.reply = null)}>
              <Icon name="close" size={16} />
            </button>
            <p className="board-reply-q">You: {S.reply.q}</p>
            <p className="board-reply-a">{S.reply.a || (S.reply.state === 'thinking' ? 'Plux is reading your notes…' : '')}</p>
          </div>
        )}
        {b.coach() && phase !== 'intro' && phase !== 'loading' && !S.browsing && (
          <p className={cx('board-coach', { low: phase === 'done' })}>{b.coach()}</p>
        )}

        {/* Ask the professor: a plan change Plux proposed (the student decides), and one-tap asks once a lesson is said back. */}
        {(S.change || ((phase === 'done' || stage === 'sayback') && !S.browsing && !S.practice)) && (
          <div className="board-ask" style={{ position: 'absolute', left: '50%', bottom: phase === 'done' ? 40 : 128, transform: 'translateX(-50%)', zIndex: 30, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, maxWidth: 'min(640px, calc(100vw - 32px))' }}>
            {S.change && (
              <div className="bubble" role="status" style={{ display: 'flex', flexDirection: 'column', gap: 10, alignItems: 'flex-start' }}>
                <span>{S.change.result ?? S.change.text}</span>
                {S.change.state !== 'done' && S.change.id && (
                  <span style={{ display: 'flex', gap: 8 }}>
                    <button className="pill small" disabled={S.change.state === 'busy'} onClick={() => void b.decideChange(true)}>Accept</button>
                    <button className="pill small ghosted" disabled={S.change.state === 'busy'} onClick={() => void b.decideChange(false)}>Not now</button>
                  </span>
                )}
              </div>
            )}
            {(phase === 'done' || stage === 'sayback') && !S.change && !S.practice && (
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', justifyContent: 'center' }}>
                {['Explain it another way', 'Give me a practice question', 'Add this to my plan'].map((q) => (
                  <button key={q} className="pill small ghosted" onClick={() => b.liveTurn(q)}>
                    {q}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {phase !== 'done' && phase !== 'intro' && phase !== 'loading' && phase !== 'guess' && (
          <footer className={cx('controls', { typing: S.typing, listening: S.listening, 'at-idle': phase === 'idle', stowed: S.browsing, 'beside-chat': mvp && S.drawerOpen })} inert={S.browsing}>
            {/* One element the whole way: the capsule widens, the field opens inside it and the tools slide along. Nothing is swapped out. */}
            <div className={cx('dock', { open: S.typing })} style={{ '--n': phase === 'idle' ? 3 : 5, '--mic-r': `${b.micRight()}px` } as CSSProperties}>
              {mvp ? (
                /* /mvp: assistant-ui's composer, the chat kit's way; the Board reads its text through BoardTalk. */
                <BoardComposer typing={S.typing} placeholder={b.placeholder()} into={b.inputEl} />
              ) : (
              <form
                className="field"
                inert={!S.typing}
                onSubmit={(e) => {
                  e.preventDefault()
                  b.submit()
                }}
              >
                <input
                  ref={(el) => {
                    b.inputEl.current = el
                  }}
                  value={S.draft}
                  onChange={(e) => (S.draft = e.target.value)}
                  placeholder={b.placeholder()}
                  aria-label="Your message"
                  tabIndex={S.typing ? 0 : -1}
                />
              </form>
              )}
              <button className="tool grow" aria-label="Add a file" data-tip="Add a file" tabIndex={S.typing ? 0 : -1}>
                <Icon name="plus" bold size={26} />
              </button>
              <button className="tool" aria-label="Add a photo of your working" data-tip="Photo" onClick={() => (phase === 'idle' ? b.snapToStart() : undefined)}>
                <Icon name="snap" bold size={26} />
              </button>
              {phase !== 'idle' && (
                <button className="tool" aria-label="Draw on the board" data-tip="Draw">
                  <Icon name="pen" bold size={26} />
                </button>
              )}
              <button className="tool swap" aria-label={S.typing ? 'Close typing' : 'Type'} data-tip={S.typing ? 'Close' : 'Type, or press /'} onClick={() => (S.typing ? (S.typing = false) : b.openTyping())}>
                <span className={S.typing ? 'off' : undefined}>
                  <Icon name="keyboard" bold size={26} />
                </span>
                <span className={!S.typing ? 'off' : undefined}>
                  <Icon name="close" bold size={26} />
                </span>
              </button>
              {V.sttUp && (
                <button className="tool" aria-label="Talk" data-tip="Talk, or hold Space" onClick={() => (S.listening = !S.listening)}>
                  <Icon name="mic" bold size={26} />
                </button>
              )}
              <span className={cx('end', { on: phase === 'lesson' || (S.typing && !!S.draft) })}>
                {phase === 'lesson' && (
                  <button className={cx('tool', { off: S.typing && !!S.draft })} aria-label={S.paused ? 'Resume' : 'Pause'} data-tip={S.paused ? 'Resume' : 'Pause'} onClick={() => (S.paused = !S.paused)}>
                    <PlayMark className="pm" playing={!S.paused} size={24} />
                  </button>
                )}
                {mvp ? (
                  /* The design system's send key (chat kit), in every composer. */
                  <span className={cx('send-slot', { off: !(S.typing && S.draft) })}>
                    <SendKey stop={false} />
                  </span>
                ) : (
                <button className={cx('round send', { off: !(S.typing && S.draft) })} aria-label="Send" tabIndex={S.typing && S.draft ? 0 : -1} onClick={b.submit}>
                  <Icon name="send" size={20} />
                </button>
                )}
              </span>
              {/* The listening pill, in the voice glow VoiceRoom uses: the mic's level while held, gathered while the words
                  are worked out. Same spot and footprint as before. */}
              <button className={cx('listen', { on: hearing || transcribing })} aria-label={transcribing ? 'Getting your words' : 'Stop listening'} tabIndex={S.listening ? 0 : -1} onClick={() => (S.listening = false)}>
                <i className="listen-bloom" aria-hidden="true" />
                <Voice className="listen-glow" type="pill" stream={hearing ? mic.stream : null} level={0.3} thinking={transcribing} active={hearing || transcribing}>
                  <span>{transcribing ? 'Getting your words' : 'Listening'}</span>
                </Voice>
              </button>
            </div>
          </footer>
        )}

        <aside className={cx('drawer', { open: S.drawerOpen, talk: mvp })} aria-label={mvp ? 'Chat with Plux' : 'Words and notes'}>
          <header>
            <strong>{mvp ? (S.btw ? 'By the way' : 'Chat with Plux') : 'Words and notes'}</strong>
            {S.btw && <small className="drawer-hold">Lesson paused here</small>}
            <button className="ghost" aria-label="Close" onClick={() => b.closeDrawer()}>
              <Icon name="close" size={18} />
            </button>
          </header>
          {mvp && S.btw?.about && <ContextChips items={[{ id: 'part', label: `${S.btw.about} on the board`, kind: 'selection', icon: 'node-tree' }]} />}
          {mvp ? (
            <>
              <ThreadPrimitive.Root className="cht btw-talk">
                <ThreadPrimitive.Viewport className="cht-log" aria-label="Your chat with Plux">
                  <ThreadPrimitive.Empty>
                    <p className="muted">Ask anything while you learn. Your questions and my answers stay here.</p>
                  </ThreadPrimitive.Empty>
                  <ThreadPrimitive.Messages components={{ UserMessage, AssistantMessage }} />
                  <LineBand />
                  <JumpToLatest />
                </ThreadPrimitive.Viewport>
              </ThreadPrimitive.Root>
              {S.btw && S.btw.a && (
                <button
                  className="pill ghosted small keep"
                  onClick={() => {
                    b.save('btw', S.btw!.q + ': ' + S.btw!.a)
                    saveSide(`btw-${S.btw!.q}`, S.btw!.q + ': ' + S.btw!.a, BOARD_SKILL)
                    b.closeDrawer()
                  }}
                >
                  Keep as a note
                </button>
              )}
              {S.transcript.length > 0 && (
                <details className="said-all">
                  <summary>What I said in this lesson</summary>
                  {S.transcript.map((t, i) => (
                    <p key={i} className="said">
                      {t}
                    </p>
                  ))}
                </details>
              )}
              {S.notes.length > 0 && (
                <>
                  <h4>Saved</h4>
                  {S.notes.map((n) => (
                    <p key={n} className="said">
                      {n}
                    </p>
                  ))}
                </>
              )}
              {S.scene && b.X.loaded && !S.btw && <MakeNotes card={b.X.loaded.scene.card} />}
            </>
          ) : (
            <>
              {!S.transcript.length && <p className="muted">The guide’s words show up here as it talks.</p>}
              {S.transcript.map((t, i) => (
                <p key={i} className="said">
                  {t}
                </p>
              ))}
              {S.notes.length > 0 && (
                <>
                  <h4>Saved</h4>
                  {S.notes.map((n) => (
                    <p key={n} className="said">
                      {n}
                    </p>
                  ))}
                </>
              )}
              <h4>From the class notes · example</h4>
              <p className="muted">Unit 3, section 2: search trees. Came up in 4 of the last 5 papers.</p>
            </>
          )}
        </aside>

        {mvp && <TopicsSheet b={b} />}
        {!mvp && S.topicsOpen && (
          <div className="scrim" onClick={(e) => e.target === e.currentTarget && (S.topicsOpen = false)}>
            <section className="sheet" aria-label="What's left to cover">
              <i className="grab" />
              <h2>Data Structures</h2>
              <p className="muted">2 of 14 skills proven</p>
              <div className="left-card">
                <h3>What’s left to cover</h3>
                <p>You’re on search trees. Next up is deletion, then 11 more skills before the DSA mid-sem.</p>
                <div className="meter">
                  <i style={{ transform: 'scaleX(0.14)' }} />
                </div>
                <button className="pill accent" onClick={() => (S.topicsOpen = false)}>
                  Next topic <Icon name="arrow" size={15} />
                </button>
              </div>
              <ul className="units">
                <li className="here">
                  <div>
                    <b>Inserting into a search tree</b>
                    <small>Learn, then one check</small>
                  </div>
                  <em>You’re here</em>
                </li>
                <li>
                  <div>
                    <b>Deleting a node</b>
                    <small>Three cases</small>
                  </div>
                  <button className="pill ghosted small">Open</button>
                </li>
                <li>
                  <div>
                    <b>Balancing, the idea</b>
                    <small>Why rotations exist</small>
                  </div>
                  <button className="pill ghosted small">Open</button>
                </li>
              </ul>
            </section>
          </div>
        )}

        {mvp && <FlagDialog b={b} />}
        {!mvp && S.flagOpen && (
          <div className="scrim center" onClick={(e) => e.target === e.currentTarget && (S.flagOpen = false)}>
            <form
              className="flag"
              onSubmit={(e) => {
                e.preventDefault()
                b.sendFlag()
              }}
            >
              <h3>What’s wrong here?</h3>
              <div className="chips">
                {['Wrong', 'Confusing', 'Inappropriate', 'Something else'].map((f) => (
                  <label key={f}>
                    <input type="radio" name="flag" onChange={() => (S.flagKind = f)} />
                    <span>{f}</span>
                  </label>
                ))}
              </div>
              <textarea rows={3} placeholder="Tell us what you saw (optional)" aria-label="Details" />
              <p className="muted">This board moment is attached.</p>
              <button className="pill accent block">Send</button>
            </form>
          </div>
        )}

        {!mvp && (
          <div className={cx('toast t-toast', { 'is-open': !!S.toast })} role="status">
            {S.toast || 'Flagged. This moment goes to review with the board attached.'}
          </div>
        )}
      </main>
    </div>
    </BoardTalk>
  )
}

/* ── scene mode, drawn in the Board's own grammar: the focus line, chalk on the page, the rule, rungs ── */
type Board = ReturnType<typeof createBoard>
/** What's left to cover (/mvp): the design system's side sheet from the right, the course's progress as the system's
 * meter. Where you are shows by the row itself (loudest, first), never a "You're here" chip. */
function TopicsSheet({ b }: { b: Board }) {
  const S = b.S
  const units = [
    { t: 'Inserting into a search tree', m: 'Learn, then one check', now: true },
    { t: 'Deleting a node', m: 'Three cases' },
    { t: 'Balancing, the idea', m: 'Why rotations exist' }
  ]
  return (
    <SideSheet
      open={S.topicsOpen}
      onOpenChange={(o) => (S.topicsOpen = o)}
      title="Data Structures"
      icon="node-tree"
      tint="var(--c-pis)"
      foot={
        <button className="pill accent" onClick={() => (S.topicsOpen = false)}>
          Go to next topic <Icon name="arrow" size={15} />
        </button>
      }
    >
      <Progress className="ui-progress ui-meter" data-tone="good" value={14}>
        <ProgressLabel className="ui-progress-label">2 of 14 skills proven</ProgressLabel>
        <ProgressValue className="ui-progress-value" />
        <ProgressTrack className="ui-progress-track">
          <ProgressIndicator className="ui-progress-ind" />
        </ProgressTrack>
      </Progress>
      <p className="mv-topics-next">Next: delete a node. 11 more before mid-sem.</p>
      <ul className="mv-topics">
        {units.map((u) => (
          <li key={u.t} className={cx({ now: u.now })} aria-current={u.now ? 'step' : undefined}>
            <span>
              <b>{u.t}</b>
              <small>{u.m}</small>
            </span>
            {!u.now && <button className="pill ghosted small">Open</button>}
          </li>
        ))}
      </ul>
    </SideSheet>
  )
}

const FLAGS = ['Wrong', 'Confusing', 'Inappropriate', 'Something else']

/** Flag this moment (/mvp, BRD-18): the glass dialog with the reasons as the system's pills, as the chat kit's
 * feedback dialog asks "What was off?". */
function FlagDialog({ b }: { b: Board }) {
  const S = b.S
  return (
    <GlassDialog open={S.flagOpen} onOpenChange={(o) => (S.flagOpen = o)}>
      <GlassDialogContent className="cht-fb">
        <GlassDialogTitle>What’s wrong here?</GlassDialogTitle>
        <GlassDialogDescription>This moment on the board is attached for you.</GlassDialogDescription>
        <div className="cht-chips cht-fb-reasons" role="group" aria-label="Reasons">
          {FLAGS.map((f) => (
            <button key={f} type="button" className={cx('pill small', { ghosted: S.flagKind !== f })} aria-pressed={S.flagKind === f} onClick={() => (S.flagKind = S.flagKind === f ? '' : f)}>
              {f}
            </button>
          ))}
        </div>
        <label className="cht-label" htmlFor="mv-flag-note">
          Anything else
        </label>
        <textarea id="mv-flag-note" className="cht-fb-note" rows={3} placeholder="Tell us what you saw" />
        <GlassDialogFooter>
          <GlassDialogClose>Cancel</GlassDialogClose>
          <GlassDialogClose variant="solid" onClick={b.sendFlag}>
            Send
          </GlassDialogClose>
        </GlassDialogFooter>
      </GlassDialogContent>
    </GlassDialog>
  )
}

/** Which notebook skill a Board card's class notes are filed under (the course graph's tag). */
const NOTES_SKILL: Record<string, string> = { bst: 'BST insert' }

/** NAV-05, NB-09, R-186: Make me notes, beside the lesson. Plux drafts from the student's class notes only (the
 *  Notebook's own draft), every line cited with the kit's citation; Keep files them under the skill, Not now files
 *  nothing. A topic with no class notes says so. */
function MakeNotes({ card }: { card: string }) {
  useTrack(notebook)
  useTrack(notes)
  const skill = NOTES_SKILL[card]
  const part = skill ? draftNotes([skill])[0] : undefined
  const lines = part?.lines ?? []
  const sources: Source[] = lines.map((l, i) => ({ id: l.cite, n: i + 1, title: SOURCES[l.cite]!.title, snippet: SOURCES[l.cite]!.line, where: SOURCES[l.cite]!.label, kind: 'note' }))
  const open = notes.draft?.parts.some((p) => p.skill === skill)
  const kept = lines.length > 0 && lines.every((l) => isSaved(`notes-${l.cite}`))
  return (
    <section className={cx('mv-make-notes', { open: open && !kept })} aria-label="Make me notes">
      <h4>From your class notes{sources.length ? ` · ${sources.map((x) => x.where).join(', ')}` : ''}</h4>
      {!lines.length ? (
        <p className="muted">No class notes for this topic. Add a Notebook page for Plux to draft from.</p>
      ) : kept ? (
        <p className="muted">
          <Icon name="check" size={13} /> Your notes are in the Notebook.
        </p>
      ) : !open ? (
        <button className="pill small ghosted" onClick={() => makeNotes(`Notes for ${skill}`, [skill!])}>
          <Icon name="notes" size={14} /> Make me notes
        </button>
      ) : (
        <>
          <div className="mv-notes-draft">
            {lines.map((l, i) => (
              <CitedText key={l.cite} text={`${l.text} [${i + 1}]`} sources={sources} className="mv-notes-line" />
            ))}
          </div>
          <SourceList sources={sources} />
          <div className="mv-notes-acts">
            <button className="pill small accent" onClick={() => acceptNotes()}>
              Keep in Notebook
            </button>
            <button className="pill small ghosted" onClick={() => declineNotes()}>
              Not now
            </button>
          </div>
        </>
      )}
    </section>
  )
}

/**
 * The Board's assistant-ui runtime (/mvp): an external store over the board's side talk. The dock's composer sends
 * through it, so a typed line reaches the teaching loop exactly as before (`submit`), and side questions come back as
 * thread messages the chat kit draws. Nothing is fetched; the answers are the board's own samples.
 */
function BoardTalk({ b, children }: { b: Board; children: ReactNode }) {
  const S = b.S
  const n = S.talk.length
  /* a reply streams into its message in place, so the thread follows the text too */
  const grown = S.talk.reduce((t, m) => t + m.text.length, 0)
  const messages = useMemo<ThreadMessageLike[]>(
    () => S.talk.map((m) => ({ id: m.id, role: m.role, content: [{ type: 'text', text: m.text }], createdAt: new Date(m.at), ...(m.sources ? { metadata: { custom: { sources: m.sources } } } : {}) })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n, grown]
  )
  const runtime = useExternalStoreRuntime<ThreadMessageLike>({
    messages,
    convertMessage: (m) => m,
    onNew: async (m) => {
      S.draft = m.content.flatMap((p) => (p.type === 'text' ? [p.text] : [])).join(' ')
      b.submit()
    }
  })
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <DraftSync b={b} />
      {children}
    </AssistantRuntimeProvider>
  )
}

/** Mirrors the composer's text into the board's store (the dock's widths, the say-back bar read it) and hands the
 * board a way to clear it. */
function DraftSync({ b }: { b: Board }) {
  const text = useAuiState((s) => s.composer.text)
  const aui = useAui()
  useEffect(() => {
    b.S.draft = text
  }, [text, b])
  useEffect(() => {
    b.composer.clear = () => aui.composer().setText('')
    return () => void (b.composer.clear = () => {})
  }, [aui, b])
  return null
}

const ART: Record<string, string> = { tree: 'tree', funnel: 'chart', stack: 'stack', table: 'code', equation: 'exam', contrast: 'sprout', schedule: 'schedule', matrix: 'stack', graph: 'globe', sort: 'stack', probtree: 'tree', confusion: 'chart' }
const STRENGTH: Record<Strength, string> = { strong: 'Strong', medium: 'Medium', weak: 'Weak' }

/** A chosen student's own starts (strict live): tonight's step and the other open steps from GET /today, each drawn with
 *  its skill card's art from /model `card`, or the step kind's art when no card covers the topic. A row opens that topic's
 *  lesson over the live channel (the card effect below). */
type LiveStart = { topic: string; name: string; why: string; line: string; card: SetCard | null; family?: FamilyKey }
type LiveStep = { topic?: string; topic_name?: string; why?: string; reason_words?: string; minutes?: number }
const liveNames = new Map<string, string>()
type ModelTopic = { topic: string; card?: string | null; for_goal?: boolean; claimed_level?: string | null; diagnostic_pct?: number | null }
let modelAsk: { sid: string; p: Promise<{ topics?: ModelTopic[] }> } | null = null
/** The chosen student's /model, asked once per student and shared by the start rows and the lesson list. */
function studentModel(sid: string) {
  if (modelAsk?.sid !== sid) {
    const p = get<{ topics?: ModelTopic[] }>(`/api/students/${encodeURIComponent(sid)}/model`)
    modelAsk = { sid, p }
    p.catch(() => { if (modelAsk?.p === p) modelAsk = null }) // a failed ask is asked again next time
  }
  return modelAsk.p
}
function useLiveStarts(on: boolean): { rows: LiveStart[] | null; failed: boolean; retry: () => void } {
  const [rows, setRows] = useState<LiveStart[] | null>(null)
  const [failed, setFailed] = useState(false)
  const [tries, setTries] = useState(0)
  useEffect(() => {
    const sid = chosenSid()
    if (!on || !sid || !strictLive()) return
    let off = false
    setFailed(false)
    const base = `/api/students/${encodeURIComponent(sid)}`
    void Promise.all([
      get<{ step?: LiveStep | null; alternatives?: LiveStep[] }>(`${base}/today?minutes=10`),
      studentModel(sid),
      /* the week's sessions name their courses: a card-less step's subject field (base/cards/family.ts); a failure leaves the kind's own look */
      get<{ days?: { sessions: { t: string; card?: string; course?: string | null; course_code?: string | null }[] }[] }>(`${base}/plan/days`).catch(() => null),
    ]).then(([t, m, wk]) => {
      const courses: Course[] = (wk?.days ?? []).flatMap((d) => d.sessions.filter((x) => x.course || x.course_code).map((x) => ({ code: x.course_code, name: x.course, feeds: [x.t, ...(x.card ? [x.card] : [])] })))
      if (off) return
      const cards = new Map((m.topics ?? []).filter((x) => x.card).map((x) => [x.topic, x.card!]))
      const seen = new Set<string>()
      const steps = [t.step, ...(t.alternatives ?? [])].filter((x): x is LiveStep & { topic: string } => !!x?.topic && !seen.has(x.topic) && !!seen.add(x.topic))
      setRows(steps.slice(0, 6).map((x, i) => {
        const name = x.topic_name ?? x.topic.replace(/_/g, ' ')
        liveNames.set(x.topic, name)
        const id = cards.get(x.topic)
        const full = !!stockFor(x.topic) || Object.values(SKILL_OF).includes(x.topic)
        return { topic: x.topic, name, why: i === 0 ? 'Tonight’s step' : 'Also open', line: [x.reason_words ? x.reason_words[0]!.toUpperCase() + x.reason_words.slice(1) : x.why ?? 'Start from the first step', x.minutes ? `${x.minutes} min` : '', full ? 'Full lesson' : 'Explain + practice'].filter(Boolean).join(' · '), card: (id && SET.find((k) => k.id === id)) || null, family: topicFamily({ card: id, topic: x.topic, name }, courses) }
      }))
    }).catch(() => { if (!off) setFailed(true) })
    return () => void (off = true)
  }, [on, tries])
  return { rows, failed, retry: () => setTries((n) => n + 1) }
}

/** The new-board list on /mvp (review B5): the chosen student's own cards that a lesson teaches, the plan's pick first,
 * then the ones that need work (fading, practising, new). Each row is titled by the topic, the question as the line
 * under it, and one tag says why this one now. What's left over become the starter questions. */
const PROOF_ORDER: Record<string, number> = { fading: 0, practising: 1, new: 2, claimed: 3, proven: 4 }
function lessonCards() {
  const mine = activeSkills()
  const top = rank(candidates(), 30, exploring()).find((p) => boardHref(p.id) !== '#board')
  const teachable = mine.filter((m) => boardHref(m.id) !== '#board')
  const ordered = [...(top ? teachable.filter((m) => m.id === top.id) : []), ...teachable.filter((m) => m.id !== top?.id).sort((a, b) => (PROOF_ORDER[a.proof] ?? 5) - (PROOF_ORDER[b.proof] ?? 5))]
  const row = (m: (typeof mine)[number], i: number) => {
    const s = stockFor(m.id)
    const q = s ? s.title.charAt(0).toLowerCase() + s.title.slice(1) : ''
    const started = m.proof !== 'new'
    const why = i === 0 && top ? 'Your plan’s pick' : m.proof === 'practising' ? 'One more to prove it' : m.proof === 'fading' ? 'Fading' : m.proof === 'proven' ? 'Proven' : 'New'
    return { card: m.id, href: boardHref(m.id), topic: m.t, line: q ? `${started ? 'Continue' : 'Start'}: ${q}` : started ? 'Pick up where you left off' : 'Start from the first step', skill: m, why }
  }
  const rows = ordered.slice(0, 3).map(row)
  const starters = ordered.slice(3, 6).flatMap((m) => {
    const s = stockFor(m.id)
    return s ? [{ t: `${m.t}: ${s.title.charAt(0).toLowerCase()}${s.title.slice(1)}`, href: boardHref(m.id) }] : []
  })
  return { rows, starters }
}

type CatalogueGroup = { id: string; name: string; lessons: { card: string; title: string; live: boolean; href: string; set: string }[] }
/** What the chosen student's lessons are ordered by: their goal's cards, the cards they've claimed or tested, and the
 *  card families their goal sits in (code for a software goal, math and quant for a quant goal, prod for a founder). */
type Leaning = { goal: ReadonlySet<string>; mine: ReadonlySet<string>; families: ReadonlyMap<string, number> }
function leaningOf(topics: readonly ModelTopic[]): Leaning {
  const goal = new Set<string>(), mine = new Set<string>(), families = new Map<string, number>()
  for (const t of topics) {
    if (!t.card) continue
    if (t.for_goal) {
      goal.add(t.card)
      const f = SET.find((k) => k.id === t.card)?.family
      if (f) families.set(f, (families.get(f) ?? 0) + 1)
    }
    if (t.claimed_level || t.diagnostic_pct != null) mine.add(t.card)
  }
  return { goal, mine, families }
}
const FAMILY_NAME: Record<string, string> = { code: 'Code', sys: 'Systems', build: 'Building', math: 'Maths and statistics', quant: 'Quant', prod: 'Product', design: 'Design', exam: 'Exams' }
const leanScore = (l: Leaning, set: string) => (l.goal.has(set) ? 4 : 0) + (l.mine.has(set) ? 2 : 0) + Math.min(1, (l.families.get(SET.find((k) => k.id === set)?.family ?? '') ?? 0) / 3)
/** Every lesson the Board can open, grouped by the family it sits under in the journey (a lesson outside every
 *  family goes under "More lessons"). `live` marks the ones the backend writes live for the student; the rest are
 *  checked stock scenes that open at once. */
function catalogue(liveCards: ReadonlySet<string>, lean?: Leaning): CatalogueGroup[] {
  const families = new Map<string, CatalogueGroup>()
  const skills = Object.values(journey.personas).flatMap((p) => p.branches.flatMap((br) => [...br.skills, br.more].map((sk) => ({ br, sk }))))
  for (const s of STOCK) {
    const hit = skills.find((x) => x.sk.id === s.card)
    const own = lean && !hit ? SET.find((k) => k.id === cardOf({ id: s.card, t: s.title }).id) : undefined
    /* for a student, a lesson outside every journey family goes under its card's family (Maths and statistics), so
       their goal's lessons aren't left at the bottom under More lessons */
    const fam = own ? FAMILY_NAME[own.family] : undefined
    const id = hit?.br.id ?? (fam ? [...families.values()].find((g) => g.name === fam)?.id ?? `more-${own!.family}` : 'more')
    const g = families.get(id) ?? { id, name: hit?.br.t ?? fam ?? 'More lessons', lessons: [] }
    const title = hit?.sk.t ?? own?.name ?? s.title
    if (!g.lessons.some((l) => l.card === s.card)) g.lessons.push({ card: s.card, title, live: liveCards.has(s.card), href: boardHref(s.card), set: cardOf({ id: s.card, t: title }).id })
    families.set(id, g)
  }
  const groups = [...families.values()]
  if (!lean) return groups.sort((a, b) => (a.id === 'more' ? 1 : b.id === 'more' ? -1 : 0))
  /* a student's own: the lessons on their goal's cards in a group of their own on top, then every family by how much
     of it their goal and their cards lean on, and inside a family their lessons first */
  const score = (l: CatalogueGroup['lessons'][number]) => leanScore(lean, l.set)
  const weight = (g: CatalogueGroup) => g.lessons.reduce((n, l) => n + score(l), 0) / Math.sqrt(g.lessons.length)
  for (const g of groups) g.lessons.sort((a, b) => score(b) - score(a))
  groups.sort((a, b) => (a.id === 'more' ? 1 : b.id === 'more' ? -1 : 0) || weight(b) - weight(a))
  const forGoal = groups.flatMap((g) => g.lessons).filter((l) => lean.goal.has(l.set)).sort((a, b) => score(b) - score(a))
  return forGoal.length ? [{ id: 'goal', name: 'For your goal', lessons: forGoal }, ...groups] : groups
}

/** The start screen's full list: a count per family and a total; a family opens in place, so the screen never scrolls. */
function LessonCatalogue() {
  const [live, setLive] = useState<ReadonlySet<string>>(new Set())
  const [open, setOpen] = useState<string | null>(null)
  const [lean, setLean] = useState<Leaning | undefined>(undefined)
  useEffect(() => {
    let off = false
    void liveScenes().then((l) => !off && setLive(new Set(l.map((x) => cardOfSkill(x.skill_id)))))
    const sid = chosenSid()
    if (sid && strictLive()) void studentModel(sid).then((m) => !off && setLean(leaningOf(m.topics ?? []))).catch(() => {})
    return () => void (off = true)
  }, [])
  const groups = useMemo(() => catalogue(live, lean), [live, lean])
  const total = groups.filter((g) => g.id !== 'goal').reduce((n, g) => n + g.lessons.length, 0)
  const shown = groups.find((g) => g.id === open)
  return (
    <section className="mv-cat fade-up" style={{ '--i': 6 } as CSSProperties} aria-label="All lessons">
      <p className="mv-cat-head">
        <b>All lessons</b> · {total} in {groups.filter((g) => g.id !== 'goal').length} groups{live.size ? `, ${live.size} written live` : ''}
      </p>
      <div className="mv-cat-groups" role="group" aria-label="Lesson groups">
        {groups.map((g) => (
          <button key={g.id} type="button" className={cx('mv-cat-g', { on: g.id === open })} aria-expanded={g.id === open} onClick={() => setOpen(g.id === open ? null : g.id)}>
            {g.name} <em>{g.lessons.length}</em>
          </button>
        ))}
      </div>
      {shown && (
        <ul className="mv-cat-list">
          {shown.lessons.map((l) => (
            <li key={l.card}>
              <a href={l.href}>
                <span>{l.title}</span>
                <small>{l.live ? 'Written live' : 'Ready'}</small>
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** The original lesson teaches where a new key goes: the notebook files its lines under BST insert (NB-03). */
const BOARD_SKILL = 'BST insert'

/** NB-01, NB-02: keep the whole scene. The notebook draws it again from the checked stock scene, never a picture. */
function SaveScene({ card, title }: { card: string; title: string }) {
  useTrack(notebook)
  const done = isSaved(`scene-${card}`)
  return (
    <button type="button" className={cx('pill small', done ? 'ghosted' : 'outline', 'end-save')} disabled={done} onClick={() => saveScene(card, title, topicOf(card, title))}>
      <Icon name={done ? 'check' : 'plus'} size={13} /> {done ? 'In your notebook' : 'Save this scene'}
    </button>
  )
}

/** Reduced motion asks for a steady highlight in place of the pencil's travel (04b §A.6). */
const stillMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** R-223: Intermediate and up (proven, or proven and fading) is where Plux goes quiet. */
function quietFor(card: string) {
  const s = activeSkills().find((x) => x.id === card)
  const lv = s ? levelOf(s, s.proof) : null
  return lv === 'Intermediate' || lv === 'Advanced'
}

/** The card's own name ("Search trees"), as the original's step player showed it. */
const topicOf = (card: string, fallback: string) =>
  Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => b.skills).find((s) => s.id === card)?.t ?? fallback

/** A rule as chalk: words in *stars* are underlined, like the original's "Smaller goes left". */
const chalk = (rule: string) => rule.split('*').map((w, i) => (i % 2 ? <mark key={i}>{w}</mark> : w))

/** The Boards drawer on /mvp: every checked lesson is a thread on assistant-ui's thread list (the chat kit's
 * ThreadList), grouped by whether it's in your plan, the open one marked. A row is the topic you know, with the
 * lesson's question under it. New board goes back to the blank Board. */
function LessonRows({ b }: { b: Board }) {
  const S = b.S
  const now = S.scene && b.X.loaded ? b.X.loaded.scene.card : undefined
  const mine = new Set(journey.personas[journey.personaId].branches.flatMap((x) => x.skills).map((x) => x.id))
  /* A lesson outside every journey has no topic name: its question is the title, said once. */
  const threads: ThreadInfo[] = STOCK.map((s) => {
    const title = topicOf(s.card, s.title)
    return { id: s.card, title, last: title === s.title ? '' : s.title, group: mine.has(s.card) ? IN_PLAN : OTHER }
  })
  return (
    <ThreadList
      threads={threads}
      current={now}
      now={Date.now()}
      label="Boards"
      newLabel="New board"
      groups={[IN_PLAN, OTHER]}
      archivable={false}
      foot="Boards you start with your own question show up here."
      onSwitch={(id) => {
        S.boardsOpen = false
        location.hash = `board/${id}`
      }}
      onNew={() => {
        S.boardsOpen = false
        if (S.phase !== 'idle') b.exitBoard()
      }}
    />
  )
}
/** The same question, give or take case, spacing and its question mark. */
const sameWords = (a: string, b: string) => {
  const n = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
  return n(a) === n(b)
}
/** A chapter of a generated lesson, from above: the lesson's own drawing as it stands when that chapter ends, or its
 *  words where the chapter is talk (the opening, saying it back). */
function SceneThumb({ b, i }: { b: Board; i: number }) {
  const mvp = useMvp()
  const scene = b.sc()
  const c = b.comp()
  const variant = i === 5
  const data = (variant ? scene.variant.data : scene.data) as never
  const ask = b.sAsk()
  const parts = c.parts(data)
  const beats = scene.beats
  const drawn = new Set(i >= 3 ? parts.filter((p) => p.t !== 'slot').map((p) => p.id) : beats.slice(0, i + 1).flatMap((x) => x.draw ?? []))
  if (i === 6 || !drawn.size)
    return (
      <span className="snap-words">
        <small>{i === 6 ? 'In your own words' : 'Today’s focus'}</small>
        <strong>{i === 6 ? 'Say the rule back in one line.' : <mark>{scene.title}</mark>}</strong>
        {i === 6 && <i className="snap-line" />}
      </span>
    )
  const lit = new Set(i === 4 ? c.shows(scene.data as never, ask) : [])
  return <SceneView crisp={mvp} parts={parts} shown={drawn} marked={new Set()} lit={lit} taps={[]} title={`${c.name}: ${variant ? 'on your own' : scene.title}`} />
}
const IN_PLAN = 'In your plan'
const OTHER = 'Other lessons'

function ScenePage({ b }: { b: Board }) {
  const S = b.S
  const mvp = useMvp()
  const scene = b.sc()
  const c = b.comp()
  const data = b.sData() as never
  const ask = b.sAsk()
  const parts = c.parts(data)
  const options = c.options(data, ask)
  const shows = c.shows(data, ask)
  const asking = S.stage === 'ask'
  const points = c.points?.(data, ask) ?? null
  /* B1: when every answer has a place on the drawing, the student taps the drawing; text choices only otherwise. */
  const taps = asking && points ? options.map((o) => ({ ...o, parts: points[o.id] ?? [] })) : []
  const answered = S.sAnswered
  const shown = new Set([...S.drawn, ...(answered ? parts.filter((p) => p.t !== 'slot').map((p) => p.id) : [])])
  const lit = new Set(answered ? shows : S.stage === 'ladder' ? shows.slice(0, S.sWalk + 1) : [])
  const lines = b.sWalkLines()
  const heading = S.sVar ? (scene.variant.title ?? ask.prompt) : scene.title
  const live = b.X.live
  /* How this was made: for a live lesson, the agent's tool calls, the source and the first-beat time, on the same quiet
     line that already says where a lesson came from. */
  const from = `${b.X.loaded!.origin === 'stock' ? 'Checked lesson' : 'Written for you'} · ${c.name}${live && S.made.length ? ` · ${S.made.join(' · ')}` : ''}`
  const drawing = (
    <div className={cx('mv-scene', { dim: S.dim })}>
      <SceneView crisp={mvp} pencil={S.pencil} parts={parts} shown={shown} marked={new Set(S.sMark)} lit={lit} taps={taps} onTap={(id) => void b.answerScene(id)} onAsk={S.phase === 'lesson' && S.stage !== 'ask' && S.stage !== 'catch' ? b.askAbout : undefined} labels={revealLabels(scene.kind, data, ask, answered)} title={`${c.name}: ${scene.title}`} />
    </div>
  )
  /* A zoom on a part grows the drawing from that part. */
  const zt = S.board.zoom?.target && live ? live.resolve(S.board.zoom.target, S.sVar)[0] : undefined
  const zp = zt ? parts.find((p) => p.id === zt) : undefined
  const zoomOrigin = zp
    ? (() => {
        const [x0, y0, w, h] = frameOf(parts).split(' ').map(Number) as [number, number, number, number]
        const a = anchorOf(zp)
        return `${(((a.x - x0) / w) * 100).toFixed(1)}% ${(((a.y - y0) / h) * 100).toFixed(1)}%`
      })()
    : undefined
  const walking = S.stage === 'ladder' && S.showScaffold && S.sWalk >= 0
  const help = (S.stage === 'ask' || S.stage === 'ladder') && !S.sCheck
  return (
    <div className={cx('cv', { walking })}>
      {S.showFocus && (
        <div className="focus write-in" data-tip={mvp ? from : undefined}>
          {/* No eyebrow (craft floor): where the lesson came from is the quiet line under its title. */}
          <h2>
            <mark>{heading}</mark>
          </h2>
          <small className="mv-focus-from">
            {from}
            {/* R-045: a fallback says so, once, with the reason a tap away. */}
            {b.X.loaded!.origin === 'stock' && b.X.loaded!.tries > 0 && (
              <span className="mv-fallback" data-tip={b.X.loaded!.errors[0] ?? 'The written lesson didn’t pass its check'}>
                {' '}· yours didn’t check out, so this one
              </span>
            )}
          </small>
        </div>
      )}
      {/* One stage: the drawing and the walk-through share it. Walking opens the second column and the drawing
          steps aside into the first; putting the walk away closes it again. Nothing is added under the fold. */}
      <div className="cv-main">
        <StageFit className="cv-art" align={walking ? 'top' : 'center'}>
          <div className="cv-group">
          {live ? <LiveStage board={S.board} drawing={live.explain ? null : drawing} marks={S.sMark} zoomOrigin={zoomOrigin} /> : drawing}
          {S.showRule && !S.sVar && S.stage !== 'ladder' && <p className="rule write-in">{chalk(scene.rule)}</p>}
          {asking && (
            <div className="mv-scene-ask fade-up">
              {/* On the drawing, the Professor's line asks, as on the original; text choices need the question above them. */}
              {/* The question once: not again under a heading that already asks it. */}
              {(!points || (S.sVar && scene.variant.title)) && !sameWords(ask.prompt, heading) && <p className="mv-scene-q">{ask.prompt}</p>}
              {!points && <AnswerChoices choices={options} onPick={(id) => void b.answerScene(id)} />}
            </div>
          )}
          {S.stage === 'catch' && S.plant && (
            /* R-224: Plux's answer is an object: marked on the drawing, or picked among the choices when the answer has no
               place to point at. Then one question, two answers, and the way back to a talked-through lesson. */
            <div className="mv-scene-ask fade-up" role="group" aria-label="Catch it?">
              {!points && (
                <>
                  {!sameWords(ask.prompt, heading) && <p className="mv-scene-q">{ask.prompt}</p>}
                  <AnswerChoices className="mv-plant" choices={options} picked={S.plant.pick} label={`Plux’s answer: ${S.plant.label}`} />
                </>
              )}
              <div className="choices">
                <button className="pill accent" onClick={() => void b.caught()}>
                  That’s wrong
                </button>
                <button className="pill ghosted" onClick={() => void b.missedSlip()}>
                  Looks right
                </button>
                <button className="pill small ghosted" onClick={b.talkMeThrough}>
                  Talk me through it
                </button>
              </div>
            </div>
          )}
          {help && (
            <div className={cx('mv-help fade-up', { shut: !S.helpOpen })} data-req="BRD-15" role="group" aria-label="Help">
              <button className="pill small mv-stuck" aria-expanded={S.helpOpen} onClick={b.toggleHelp}>
                Stuck?
              </button>
              <span data-tip={mvp ? (S.sVar ? 'Showing it is always allowed; it just won’t count as proof.' : 'Help never costs points. It only changes how strongly this counts.') : undefined}>{S.sVar ? 'This one is yours alone.' : 'Stuck?'}</span>
              {S.stage === 'ask' && !S.sVar && (
                <>
                  <button className={cx('pill small ghosted', { picked: S.hint >= 1 })} onClick={() => b.help(1)}>
                    A nudge
                  </button>
                  <button className={cx('pill small ghosted', { picked: S.hint >= 2 })} disabled={S.hint < 1} onClick={() => b.help(2)}>
                    One step
                  </button>
                  <button className="pill small ghosted" disabled={S.hint < 2} onClick={() => b.help(3)}>
                    Walk me through
                  </button>
                </>
              )}
              <button className="pill small ghosted" onClick={b.showMe}>
                Just show me
              </button>
              {!mvp && <small>{S.sVar ? 'Showing it is always allowed; it just won’t count as proof.' : 'Help never costs points. It only changes how strongly this counts.'}</small>}
            </div>
          )}
          </div>
        </StageFit>
        <StageFit className="cv-walk" natural={400} align="top" hAlign="start">
          <div className="scaffold" inert={!walking} aria-hidden={!walking}>
            <p className="notyet">{S.hint === 3 ? 'Walk it with me' : 'Not yet. Walk it with me'}</p>
            {lines.slice(0, Math.max(S.sWalk, 0) + 1).map((w, i) => (
              <div key={i} className={cx('rung mv-rung', { done: i < S.sWalk, now: i === S.sWalk })}>
                <span>{w}</span>
              </div>
            ))}
            {walking && (
              <button className="pill accent cv-next" onClick={b.stepScene}>
                {S.sWalk + 1 < lines.length ? 'Next step' : 'Try it now'}
              </button>
            )}
          </div>
        </StageFit>
      </div>
    </div>
  )
}

function SceneEnd({ b }: { b: Board }) {
  const S = b.S
  const r = S.sResult
  const mvp = useMvp()
  if (!r) return null
  /* Per-beat result only when it tells the beats apart: right (and how strongly) or missed. */
  const beatRows = S.sEvidence.map((e) => ({ what: e.what, got: e.right ? STRENGTH[e.strength] : 'Missed' }))
  return (
    <div className="end-wrap">
      <div className="endcard pop-in">
        <div className="end-top">
          <span className={cx('tile', r.proof === 'proven' ? 'pis' : 'neutral')}>
            <Dim name={r.proof === 'proven' ? 'shield' : 'sprout'} size={60} />
          </span>
          <div>
            <small>{r.proof === 'proven' ? 'Proven' : r.proof === 'practising' ? 'In progress' : 'Not yet'}</small>
            <h2>{b.sc().title}</h2>
          </div>
        </div>
        <p>
          {r.proof === 'proven' ? (
            <>
              Two strong passes, one of them an unseen one done alone. <b>The card is yours</b>, and it comes back for review before it fades.
            </>
          ) : r.proof === 'practising' ? (
            <>
              Counted. <b>One more clean pass</b>, with no help, proves it.
            </>
          ) : (
            <>Nothing lost. Next time starts where you slipped.</>
          )}
        </p>
        <div className="tally">
          <span className="tally-points">
            <Dim name="bolt" size={22} /> +{r.paid} points
            {r.stamp && <GlassBadge className="mv-stamp">{r.stamp}</GlassBadge>}
          </span>
          <span>
            <Dim name="flame" size={22} /> Day {journey.streak} kept
          </span>
        </div>
        {beatRows.length > 1 && new Set(beatRows.map((x) => x.got)).size > 1 && (
          <ul>
            {beatRows.map((x) => (
              <li key={x.what}>
                <span>{x.what}</span>
                {x.got}
              </li>
            ))}
          </ul>
        )}
        {mvp && <SaveScene card={b.sc().card} title={b.sc().title} />}
        <div className="row">
          <a className="pill dark" href="#board">
            Another lesson
          </a>
          <a className="pill outline" href={placeHref('today')}>
            Back to today
          </a>
        </div>
      </div>
    </div>
  )
}

/** The Board intro's live demos (/mvp): each is the thing itself, small. Pure CSS motion; still under reduced motion. */
function IntroDemo({ art, talked, picked, onPick }: { art: string; talked: boolean; picked: number | null; onPick: (k: number) => void }) {
  if (art === 'book')
    return (
      <div className="mv-demo mv-demo-voice" aria-hidden="true">
        {Array.from({ length: 13 }, (_, i) => (
          <i key={i} style={{ '--i': i } as CSSProperties} />
        ))}
      </div>
    )
  if (art === 'query')
    return (
      <div className="mv-demo mv-demo-space">
        <kbd className={cx('ui-kbd', { on: talked })}>{talked ? 'Got it' : 'Space'}</kbd>
        <span>{talked ? 'That’s all it takes. I stop and listen.' : 'or  /  to type'}</span>
      </div>
    )
  if (art === 'tree')
    return (
      <div className="mv-demo mv-demo-chips" aria-hidden="true">
        {['pause', 'next', 'slower', 'why?', 'show me'].map((t, i) => (
          <span key={t} className="pill small" style={{ '--i': i } as CSSProperties}>
            “{t}”
          </span>
        ))}
      </div>
    )
  const opts = ['10', '11', '01']
  return (
    <div className="mv-demo mv-demo-check">
      <p>2 in binary is…</p>
      <div>
        {opts.map((o, k) => (
          <button key={o} className={cx('bp-opt', { right: picked !== null && k === 0, wrong: picked === k && k !== 0 })} disabled={picked !== null} onClick={() => onPick(k)}>
            <b>{'ABC'[k]}</b>
            <span>{o}</span>
          </button>
        ))}
      </div>
      <small>{picked === null ? 'Or press A, B or C. You can say it too.' : picked === 0 ? 'Right. That’s how every check works.' : 'Not quite: it’s 10. I always show why.'}</small>
    </div>
  )
}

/* The dock's composer, kept out of the board's renders: the board re-renders on every beat, and assistant-ui's input
   (react-textarea-autosize) measured itself, forcing a layout, each time. It only needs its own props. */
const BoardComposer = memo(function BoardComposer({ typing, placeholder, into }: { typing: boolean; placeholder: string; into: { current: HTMLInputElement | HTMLTextAreaElement | null } }) {
  const ref = useCallback((el: HTMLTextAreaElement | null) => {
    into.current = el
  }, [into])
  return (
    <ComposerPrimitive.Root className="field" inert={!typing}>
      <ComposerPrimitive.Input ref={ref} rows={1} maxRows={1} placeholder={placeholder} aria-label="Your message" tabIndex={typing ? 0 : -1} />
    </ComposerPrimitive.Root>
  )
})
