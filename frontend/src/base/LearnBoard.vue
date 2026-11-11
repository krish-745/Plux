<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Count from './Count.vue'
import Dim from './Dim.vue'
import Guide from './Guide.vue'
import Icon from './Icon.vue'
import PlayMark from './PlayMark.vue'
import Sky from './Sky.vue'
import Chapters from './Chapters.vue'
import StepPlayer from './StepPlayer.vue'
import type { MoodId } from './moods'
import { award as prove, points, streak } from './journey'
import { CHAPTERS, EDGES, LADDER, NEW_EDGE, NEW_NODE, NODES, PATH_TO_NEW, SLOTS, type Slot, edgePath, wobble } from './lesson'

type Phase = 'intro' | 'idle' | 'loading' | 'guess' | 'lesson' | 'done'
type Stage = 'none' | 'ask' | 'ladder' | 'sayback'

function seenIntro() {
  try {
    return sessionStorage.getItem('funda-board-intro') === '1'
  } catch {
    return false
  }
}
const phase = ref<Phase>(seenIntro() ? 'idle' : 'intro')
const face = ref<InstanceType<typeof Guide> | null>(null)
const gain = ref('')
const notes = ref<string[]>([])
const saved = ref(new Set<string>())
const guessed = ref('')
const loadingAt = ref(0)
const loadingSteps = ref<string[]>([])
const INTRO = [
  { art: 'book', t: 'I talk to you', s: 'Turn your sound on. I teach out loud and write as I go.' },
  { art: 'query', t: 'You can talk back', s: 'Hold Space and interrupt me. Typing works too.' },
  { art: 'tree', t: 'Just have a conversation', s: 'Ask why, say you’re lost, change the topic.' }
]
const introAt = ref(0)
const stage = ref<Stage>('none')

const boardsOpen = ref(false)
const drawerOpen = ref(false)
const topicsOpen = ref(false)
const flagOpen = ref(false)
const typing = ref(false)
const listening = ref(false)
const paused = ref(false)
const muted = ref(false)
const speed = ref(1)
const draft = ref('')
const toast = ref('')

const line = ref('')
const lineKey = ref(0)
const interject = ref('')
const transcript = ref<string[]>([])

const drawn = ref(new Set<string>())
const showFocus = ref(false)
const showRule = ref(false)
const showKey = ref(false)
const showSlots = ref(false)
const showWhy = ref(false)
const dim = ref(false)
const picked = ref<Slot | null>(null)
const showScaffold = ref(false)
const ladderAt = ref(0)
const ladderMiss = ref(false)
const lit = ref(false)
const ring = ref<{ x: number; y: number } | null>(null)
const pencil = ref<{ x: number; y: number } | null>(null)

/* The lesson's beats, in order. The bar sits on one and fills as the professor actually gets through it. */
const BEATS = CHAPTERS.map((c) => c.t)
const beatAt = ref(0)
const beatFill = ref(0)
/* You can always go back, and you can skip the explaining. You can't skip past a question you haven't answered, or the arrows would hand you the answer. */
const FIRST_QUESTION = 3
const reached = ref(0)
const jumpLimit = computed(() => Math.max(FIRST_QUESTION, reached.value))
function beat(at: number) {
  beatAt.value = at
  beatFill.value = 0
  reached.value = Math.max(reached.value, at)
}

/* One chapter at a time is how the board teaches. Scrolling past the edge of the page pulls back from it:
   the board shrinks under the hand, and past the catch the chapters take its place until one is picked. */
const browsing = ref(false)
const byScroll = ref(false)
const pull = ref(0)
let heldPause = false
function browse(scrolled = false) {
  if (browsing.value || (phase.value !== 'lesson' && phase.value !== 'done')) return
  letGo()
  heldPause = paused.value
  paused.value = true
  byScroll.value = scrolled
  typing.value = false
  drawerOpen.value = false
  browsing.value = true
}
function backToLesson() {
  if (!browsing.value) return
  browsing.value = false
  paused.value = heldPause
  spend()
  if (stage.value === 'sayback') openTyping()
}
function pickChapter(i: number) {
  if (i === beatAt.value && phase.value === 'lesson') {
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
  pull.value = 0
}
function spend() {
  wheelDoes = 'spent'
  wheelAt = performance.now()
}
function roomFor(down: boolean) {
  const el = pageEl.value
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
  pull.value = Math.min(1, pulled / CATCH)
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
  pull.value = Math.min(1, Math.abs(touchY - y) / CATCH)
  if (pull.value >= 1) browse(true)
}

const LEAVE = [
  { href: '#today', icon: 'home', t: 'Home', i: 2 },
  { href: '#map', icon: 'map', t: 'Plan', i: 1 },
  { href: '#you', icon: 'user', t: 'You', i: 0 }
]
const leaveOpen = ref(false)

const btw = ref<{ q: string; a: string } | null>(null)

const pointing = ref<{ x: number; y: number } | null>(null)
const stageEl = ref<HTMLElement | null>(null)
const guideEl = ref<HTMLElement | null>(null)
const inputEl = ref<HTMLInputElement | null>(null)
const pageEl = ref<HTMLElement | null>(null)
const treeEl = ref<SVGSVGElement | null>(null)
const stageBox = ref({ w: 1200, h: 800 })

let run = 0
const stale = Symbol('stale')

async function wait(ms: number, id: number) {
  let left = ms / speed.value
  while (left > 0 || paused.value || btw.value || interject.value) {
    if (id !== run) throw stale
    await new Promise((r) => setTimeout(r, 40))
    if (!paused.value && !btw.value && !interject.value) left -= 40
  }
  if (id !== run) throw stale
}

/** Speaks word by word. `span` is the stretch of the bar these words fill; null leaves the bar to something else. */
async function say(text: string, id: number, span: [number, number] | null = [0, 1]) {
  transcript.value.push(text)
  lineKey.value += 1
  const words = text.split(' ')
  for (let i = 1; i <= words.length; i++) {
    line.value = words.slice(0, i).join(' ')
    if (span) beatFill.value = span[0] + ((span[1] - span[0]) * i) / words.length
    face.value?.bob()
    await wait(52, id)
  }
  await wait(420, id)
}

async function draw(key: string, at: { x: number; y: number }, id: number) {
  pencil.value = at
  await wait(300, id)
  drawn.value = new Set(drawn.value).add(key)
  await wait(380, id)
}

function scrollDown() {
  nextTick(() => pageEl.value?.scrollTo({ top: pageEl.value.scrollHeight, behavior: 'smooth' }))
}

function reset() {
  run += 1
  stage.value = 'none'
  line.value = ''
  interject.value = ''
  transcript.value = []
  drawn.value = new Set()
  showFocus.value = showRule.value = showKey.value = showSlots.value = showWhy.value = false
  dim.value = showScaffold.value = lit.value = ladderMiss.value = false
  picked.value = null
  ladderAt.value = 0
  ring.value = pencil.value = pointing.value = null
  beatAt.value = 0
  beatFill.value = 0
  reached.value = 0
  btw.value = null
  typing.value = false
  draft.value = ''
  browsing.value = false
}

function nextIntro() {
  face.value?.react('nod')
  if (introAt.value < INTRO.length - 1) introAt.value += 1
  else {
    try {
      sessionStorage.setItem('funda-board-intro', '1')
    } catch {
      /* It shows once more next visit. */
    }
    phase.value = 'idle'
  }
}

async function startLesson(steps = ['Finding where you left off', 'Setting up the board', 'Pulling this week’s PYQs']) {
  reset()
  paid.clear()
  const id = run
  boardsOpen.value = false
  phase.value = 'loading'
  loadingSteps.value = steps
  loadingAt.value = 0
  try {
    for (let i = 0; i < steps.length; i++) {
      loadingAt.value = i
      await wait(760, id)
    }
    loadingAt.value = steps.length
    face.value?.react('cheer')
    await wait(460, id)
    phase.value = 'guess'
  } catch (e) {
    if (e !== stale) throw e
  }
}

function snapToStart() {
  face.value?.feel('looking')
  void startLesson(['Reading your photo', 'Working out the topic', 'Setting up the board'])
}

function guess(pick: string, e: Event) {
  guessed.value = pick
  face.value?.lookAt(e.currentTarget as Element)
  face.value?.feel(pick === 'Yes' ? 'surprised' : pick === 'No' ? 'notYet' : 'sheepish', 600)
  setTimeout(teach, 620)
}

/** The first four beats, from whichever one you ask for. */
async function teach(from = 0) {
  const id = ++run
  phase.value = 'lesson'
  try {
    await wait(from ? 120 : 400, id)
    showFocus.value = true
    if (from <= 0) {
      beat(0)
      await say('Binary search trees today. They come up in round one of SDE interviews, so this one pays off.', id)
    }
    if (from <= 1) {
      beat(1)
      const start = say('Every key takes the same small test at each node it meets.', id, null)
      start.catch(() => {})
      let done = 0
      for (const n of NODES) {
        const edge = EDGES.find((e) => e.to === n.id)
        if (edge) await draw(edge.key, NODES.find((p) => p.id === edge.to)!, id)
        await draw(n.id, n, id)
        beatFill.value = ++done / NODES.length
      }
      await start
      pencil.value = null
    }
    showRule.value = true
    showWhy.value = true
    if (from <= 2) {
      beat(2)
      await say('Smaller goes left. Bigger goes right.', id)
    }
    showKey.value = true
    showSlots.value = true
    stage.value = 'ask'
    beat(3)
    scrollDown()
    await say('So where does 7 go? Tap a spot, or tell me.', id, [0, 0.5])
  } catch (e) {
    if (e !== stale) throw e
  }
}

async function pointAt(node: string, id: number) {
  const el = treeEl.value?.querySelector(`[data-node="${node}"]`)
  if (!el || !guideEl.value) return
  const box = el.getBoundingClientRect()
  pointing.value = { x: box.left + box.width / 2, y: box.top + box.height / 2 }
  const n = NODES.find((x) => x.id === node)!
  await wait(620, id)
  ring.value = { x: n.x, y: n.y }
  await wait(900, id)
  ring.value = null
  pointing.value = null
  await wait(420, id)
}

async function answer(slot: Slot) {
  if (stage.value !== 'ask') return
  const id = ++run
  stage.value = 'none'
  showSlots.value = false
  picked.value = slot
  try {
    if (slot.right) return await finish(id)
    dim.value = true
    face.value?.feel('notYet')
    await say(`Not yet. ${slot.miss}`, id, [0.5, 1])
    await pointAt(slot.blame, id)
    await walkDown(id)
  } catch (e) {
    if (e !== stale) throw e
  }
}

async function walkDown(id: number) {
  showScaffold.value = true
  ladderAt.value = 1
  stage.value = 'ladder'
  beat(4)
  beatFill.value = 1 / LADDER.length
  scrollDown()
  await say('Walk it down with me. 7 against 3: which way?', id, null)
}

async function chooseLadder(dir: 'left' | 'right') {
  if (stage.value !== 'ladder') return
  const row = LADDER[ladderAt.value]!
  if (row.answer !== dir) {
    ladderMiss.value = true
    face.value?.feel('recheck')
    interject.value = `Look at it again: is 7 bigger or smaller than ${row.against}?`
    setTimeout(() => (interject.value = ''), 2600)
    return
  }
  ladderMiss.value = false
  face.value?.react('nod')
  ladderAt.value += 1
  const id = ++run
  try {
    if (ladderAt.value >= LADDER.length) {
      stage.value = 'none'
      return await finish(id)
    }
    beatFill.value = ladderAt.value / LADDER.length
    const next = LADDER[ladderAt.value]!
    await say(`Good. 7 against ${next.against}?`, id, null)
  } catch (e) {
    if (e !== stale) throw e
  }
}

async function finish(id: number, replay = false) {
  dim.value = false
  picked.value = null
  showKey.value = false
  beat(5)
  await draw(NEW_EDGE.key, NEW_NODE, id)
  beatFill.value = 0.2
  await draw(NEW_NODE.id, NEW_NODE, id)
  beatFill.value = 0.4
  pencil.value = null
  lit.value = true
  if (!replay) face.value?.feel(ladderAt.value === 0 ? 'firstTry' : 'right')
  if (!replay) {
    /* Right without help moves the card. Right after a walk-through still pays, but the card waits for a clean one. */
    nailed.value = ladderAt.value === 0
    award(10, 'placed', nailed.value ? 'Placed 7 first try, no hints' : 'One right placement after a walk-through', nailed.value)
  }
  await say('Right of 6. Smaller than 8, bigger than 3, bigger than 6.', id, [0.4, 1])
  await sayBack(id)
}

async function sayBack(id: number) {
  stage.value = 'sayback'
  typing.value = true
  showWhy.value = false
  beat(6)
  focusInput()
  await say('Last thing. Say the rule back in one line, your own words.', id, [0, 0.25])
}

/** Jumping to a chapter puts the board where that chapter starts and teaches on from there. Your words and notes stay. */
function jump(to: number) {
  if (to < 0 || to >= BEATS.length || to > jumpLimit.value) return
  const said = transcript.value
  const got = reached.value
  reset()
  transcript.value = said
  reached.value = got
  paused.value = false
  phase.value = 'lesson'
  face.value?.react('nod')
  showFocus.value = to >= 1
  if (to >= 2) drawn.value = new Set([...EDGES.map((e) => e.key), ...NODES.map((n) => n.id)])
  if (to >= 3) showRule.value = true
  if (to <= 2) nextTick(() => pageEl.value?.scrollTo({ top: 0 }))
  beatAt.value = to
  const id = ++run
  let going: Promise<unknown>
  if (to <= FIRST_QUESTION) going = teach(to)
  else if (to === 4) {
    dim.value = true
    showKey.value = true
    picked.value = SLOTS.find((s) => !s.right) ?? null
    going = walkDown(id)
  } else if (to === 5) going = finish(id, true)
  else {
    drawn.value = new Set([...drawn.value, NEW_EDGE.key, NEW_NODE.id])
    lit.value = true
    going = sayBack(id)
  }
  going.catch((e) => {
    if (e !== stale) throw e
  })
}

/* Going back over a chapter doesn't pay out twice. */
const paid = new Set<string>()
const earned = ref(0)
const nailed = ref(false)
function award(n: number, what: string, ev?: string, moves = false) {
  if (paid.has(what)) return
  paid.add(what)
  let got = n
  if (ev) got = prove('bst', ev, moves)
  else points.value += n
  earned.value += got
  gain.value = `+${got}`
  setTimeout(() => (gain.value = ''), 1300)
}

function save(key: string, text: string) {
  if (saved.value.has(key)) return
  saved.value = new Set(saved.value).add(key)
  notes.value.push(text)
  face.value?.feel('saved')
}

function why() {
  interject.value = 'Because everything smaller than 8 lives on its left. 7 is smaller, so left is the only place it can be.'
  transcript.value.push(interject.value)
  showWhy.value = false
  setTimeout(() => (interject.value = ''), 4200)
}

function endLesson() {
  stage.value = 'none'
  typing.value = false
  face.value?.feel('almost')
  award(15, 'said-back')
  beatFill.value = 1
  phase.value = 'done'
  scrollDown()
}

/** Out of a lesson goes to a blank board. Out of a blank board goes home. */
function exitBoard() {
  if (phase.value === 'idle') {
    location.hash = 'today'
    return
  }
  reset()
  phase.value = 'idle'
}
/** No hover on a touch screen, so the first tap opens the three ways out. */
function tapExit(e: MouseEvent) {
  if ((e as PointerEvent).pointerType === 'touch' && !leaveOpen.value) leaveOpen.value = true
  else exitBoard()
}

function submit() {
  const text = draft.value.trim()
  if (!text) return
  draft.value = ''
  if (text.startsWith('/btw')) {
    const q = text.replace('/btw', '').trim() || 'how is a heap different?'
    btw.value = {
      q,
      a: 'A heap only promises that a parent beats its children. A search tree orders left against right, which is why it can find a key and a heap can’t. (Sample answer in this prototype.)'
    }
    transcript.value.push(`btw: ${q}`)
    return
  }
  if (phase.value === 'idle') return void startLesson(['Reading your question', 'Finding the right starting point', 'Setting up the board'])
  if (stage.value === 'ask') {
    const t = text.toLowerCase()
    const slot = SLOTS.find((s) => s.match.test(t))
    if (slot) return void answer(slot)
    interject.value = 'Tap a spot on the board, or say something like "left of 10".'
    setTimeout(() => (interject.value = ''), 2600)
    return
  }
  if (stage.value === 'ladder') {
    const t = text.toLowerCase()
    return void chooseLadder(t.includes('left') ? 'left' : 'right')
  }
  if (stage.value === 'sayback') return endLesson()
  interject.value = 'Good question. I’ll answer on this board, then come back here. (Sample reply in this prototype.)'
  setTimeout(() => (interject.value = ''), 2800)
}

function focusInput() {
  nextTick(() => inputEl.value?.focus())
}
function openTyping() {
  typing.value = true
  focusInput()
}
function cycleSpeed() {
  speed.value = speed.value === 1 ? 1.25 : speed.value === 1.25 ? 1.5 : speed.value === 1.5 ? 0.75 : 1
}
function sendFlag() {
  flagOpen.value = false
  face.value?.feel('sheepish')
  toast.value = 'Flagged. This moment goes to review with the board attached.'
  setTimeout(() => (toast.value = ''), 3000)
}

const inField = (e: KeyboardEvent) => ['INPUT', 'TEXTAREA'].includes((e.target as HTMLElement).tagName)

function onKeyDown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    if (browsing.value) backToLesson()
    else if (btw.value) btw.value = null
    else if (flagOpen.value) flagOpen.value = false
    else if (topicsOpen.value) topicsOpen.value = false
    else if (drawerOpen.value) drawerOpen.value = false
    else if (typing.value) typing.value = false
    return
  }
  if (inField(e) || browsing.value) return
  if (e.code === 'Space') {
    e.preventDefault()
    listening.value = true
  } else if (e.key === '/') {
    e.preventDefault()
    openTyping()
  } else if (e.key === 'v') {
    listening.value = !listening.value
  }
}
function onKeyUp(e: KeyboardEvent) {
  if (e.code === 'Space' && !inField(e)) listening.value = false
}
function measure() {
  const el = stageEl.value
  if (el) stageBox.value = { w: el.clientWidth, h: el.clientHeight }
}

const phone = computed(() => stageBox.value.w < 640)
const guideSize = computed(() => (phone.value ? 72 : 100))

const guideTransform = computed(() => {
  const size = guideSize.value
  const pad = phone.value ? 12 : 28
  const homeTop = stageBox.value.h - size - (phone.value ? 14 : 22)
  if (pointing.value && stageEl.value) {
    const b = stageEl.value.getBoundingClientRect()
    const x = pointing.value.x - b.left - pad - size / 2
    const y = pointing.value.y - b.top - homeTop - size / 2
    return `translate(${x}px, ${y}px) scale(0.26)`
  }
  if (phase.value === 'intro' || phase.value === 'idle' || phase.value === 'loading' || phase.value === 'guess') {
    const x = stageBox.value.w / 2 - pad - size / 2
    const y = (phase.value === 'loading' ? stageBox.value.h / 2 - size - 96 : phase.value === 'idle' ? 46 : 54) - homeTop
    return `translate(${x}px, ${y}px) scale(1.15)`
  }
  return 'translate(0, 0)'
})

/** What the professor looks like right now, from what the lesson is doing. */
const mood = computed<MoodId>(() => {
  if (flagOpen.value) return 'flagged'
  if (browsing.value) return 'rest'
  if (paused.value) return 'paused'
  if (listening.value) return 'listening'
  if (phase.value === 'idle' || phase.value === 'intro') return 'newBoard'
  if (phase.value === 'loading') return 'thinking'
  if (phase.value === 'guess' || stage.value === 'ask' || stage.value === 'ladder' || btw.value) return 'asking'
  if (stage.value === 'sayback') return 'listening'
  if (phase.value === 'done') return 'almost'
  return 'rest'
})

/* Where the mic sits, measured from the bar's right edge, so the fill starts on it. */
const micRight = computed(() => {
  const tool = typing.value ? 48 : 56
  return 5 + (phase.value === 'lesson' || (typing.value && draft.value) ? tool : 0) + tool / 2
})
const bubble = computed(() => interject.value || line.value)
const placeholder = computed(() => {
  if (phase.value === 'idle') return 'Ask anything, or paste a question'
  if (stage.value === 'sayback') return 'In your own words…'
  if (stage.value === 'ask' || stage.value === 'ladder') return '…answer and I’ll check'
  return 'Ask, or /btw for a side question'
})
const ink = (n: { x: number; y: number }, i: number) => wobble(n.x, n.y, 30, i + 2)

watch(boardsOpen, () => nextTick(measure))
/* While you say the rule back, the bar fills as you write. */
watch(draft, (d) => {
  if (stage.value === 'sayback') beatFill.value = 0.25 + 0.7 * Math.min(1, d.trim().length / 48)
})
let ro: ResizeObserver | null = null
onMounted(() => {
  measure()
  ro = new ResizeObserver(measure)
  if (stageEl.value) ro.observe(stageEl.value)
  window.addEventListener('keydown', onKeyDown)
  window.addEventListener('keyup', onKeyUp)
})
onBeforeUnmount(() => {
  run += 1
  ro?.disconnect()
  window.removeEventListener('keydown', onKeyDown)
  window.removeEventListener('keyup', onKeyUp)
})
</script>

<template>
  <div class="learn" :class="{ 'boards-on': boardsOpen }">
    <div class="learn-sky"><Sky /></div>
    <!-- The shell: it lives under the board, and the board slides over to uncover it. The three icons move in here, the panel button exactly where it was. -->
    <aside class="boards" :class="{ open: boardsOpen }" :inert="!boardsOpen" aria-label="Boards">
      <header class="b-tools">
        <button class="ghost" style="--i: 0" aria-label="Hide boards" title="Hide boards" @click="boardsOpen = false"><Icon name="panel" /></button>
        <button class="ghost" style="--i: 1" :aria-label="muted ? 'Unmute' : 'Mute'" title="Voice" @click="muted = !muted"><Icon :name="muted ? 'mute' : 'sound'" /></button>
        <button class="ghost" style="--i: 2" aria-label="Flag this" title="Flag this" @click="flagOpen = true"><Icon name="flag" /></button>
      </header>
      <button class="board-new" @click="exitBoard(); boardsOpen = false"><Icon name="plus" :size="16" /> New board</button>
      <h4>Courses</h4>
      <div class="course-row"><div><b>Data Structures</b><small>3 boards</small></div><button class="ghost" aria-label="New board in Data Structures"><Icon name="plus" :size="16" /></button></div>
      <button class="board-row on">Binary search trees</button>
      <button class="board-row">Recursion, by hand</button>
      <button class="board-row">Heaps vs trees</button>
      <div class="course-row"><div><b>Operating Systems</b><small>Mid-sem in 19 days</small></div><button class="ghost" aria-label="New board in Operating Systems"><Icon name="plus" :size="16" /></button></div>
      <h4>General</h4>
      <button class="board-row">Why is quicksort fast?</button>
      <p class="muted">Boards you start with your own question show up here.</p>
    </aside>

    <main ref="stageEl" class="stage">
      <header class="bar">
        <div class="tools glass left" :class="{ away: boardsOpen }" :inert="boardsOpen">
          <button class="ghost" style="--d: -1" aria-label="Show boards" title="Boards" @click="boardsOpen = true"><Icon name="panel" /></button>
          <button class="ghost" style="--d: 0" :aria-label="muted ? 'Unmute' : 'Mute'" title="Voice" @click="muted = !muted"><Icon :name="muted ? 'mute' : 'sound'" /></button>
          <button class="ghost" style="--d: 1" aria-label="Flag this" title="Flag this" @click="flagOpen = true"><Icon name="flag" /></button>
        </div>
        <StepPlayer v-if="phase === 'lesson' || phase === 'done'" :steps="BEATS.length" :names="BEATS" :at="beatAt" :fill="beatFill" :playing="!paused && phase === 'lesson'" jumps :limit="jumpLimit" :chapters="browsing" @chapters="browsing ? backToLesson() : browse()" @jump="jump" @toggle="phase === 'lesson' ? (paused = !paused) : startLesson()">Search trees</StepPlayer>
        <div class="tools-r">
          <span v-if="phase === 'lesson' || phase === 'done'" class="meters board-meters"><span><Icon name="flame" bold :size="18" />{{ streak }}</span><span class="xp"><Icon name="bolt" bold :size="18" /><Count :value="points" /><em v-if="gain" class="gain">{{ gain }}</em></span></span>
          <div class="tools glass">
            <button class="ghost speed" aria-label="Speaking speed" title="Speaking speed" @click="cycleSpeed">{{ speed }}x</button>
            <button class="ghost" aria-label="What's left to cover" title="What's left" @click="topicsOpen = true"><Icon name="list" /></button>
            <button class="ghost" aria-label="Words and notes" title="Words and notes" @click="drawerOpen = !drawerOpen"><Icon name="notes" /></button>
          </div>
          <div class="leave-slot">
            <nav class="leave glass" :class="{ open: leaveOpen }" aria-label="Leave the board">
              <a v-for="l in LEAVE" :key="l.href" class="ghost tip-down" :href="l.href" :aria-label="l.t" :data-tip="l.t" :style="{ '--i': l.i }"><Icon :name="l.icon" :size="22" /></a>
              <button class="ghost tip-down" aria-label="Exit board" data-tip="Exit" @click="tapExit"><Icon name="exit" /></button>
            </nav>
          </div>
        </div>
      </header>

      <section v-if="phase === 'intro'" class="intro">
        <div :key="introAt" class="intro-card pop-in">
          <div class="sunburst"><Dim :name="INTRO[introAt]!.art" :size="110" /></div>
          <h2>{{ INTRO[introAt]!.t }}</h2>
          <p>{{ INTRO[introAt]!.s }}</p>
          <button class="pill accent block" @click="nextIntro">{{ introAt < INTRO.length - 1 ? 'Next' : 'Let’s go' }}</button>
          <div class="pips"><i v-for="(_, n) in INTRO" :key="n" :class="{ on: n === introAt }" /></div>
        </div>
      </section>

      <!-- Empty board: also the new-board screen. Image, text or voice all start from the dock. -->
      <section v-else-if="phase === 'idle'" class="idle">
        <h2 class="board-q fade-up">What are we working out?</h2>
        <p class="fade-up idle-sub" style="--i: 1">Snap a problem, type it or just say it. Or pick up where you left off.</p>
        <div class="cards">
          <button class="fade-up card row-card" style="--i: 2" @click="startLesson()"><span class="tile blue"><Dim name="tree" :size="56" /></span><span class="row-copy"><b>Binary search trees</b><small>Continue: where does a new key go?</small></span><span class="row-c"><Icon name="chev" :size="16" /></span></button>
          <button class="fade-up card row-card" style="--i: 3" @click="startLesson()"><span class="tile pis"><Dim name="schedule" :size="56" /></span><span class="row-copy"><b>Scheduling</b><small>Operating Systems, mid-sem in 19 days</small></span><span class="row-c"><Icon name="chev" :size="16" /></span></button>
          <button class="fade-up card row-card" style="--i: 4" @click="startLesson(['Picking 10 questions', 'Matching them to your goal', 'Setting up the board'])"><span class="tile lav"><Dim name="query" :size="56" /></span><span class="row-copy"><b>Find my gaps</b><small>10 questions, then a plan</small></span><span class="row-c"><Icon name="chev" :size="16" /></span></button>
        </div>
        <div class="any fade-up" style="--i: 5"><button v-for="t in ['Why is quicksort fast?', 'Explain deadlocks', 'Normal forms, simply']" :key="t" @click="startLesson(['Reading your question', 'Finding the right starting point', 'Setting up the board'])">{{ t }}</button></div>
      </section>

      <section v-else-if="phase === 'loading'" class="loading">
        <div class="named">
          <ul><li v-for="(s, i) in loadingSteps" :key="s" :class="{ done: i < loadingAt, now: i === loadingAt }"><span class="tick"><span v-if="i < loadingAt" class="t-success-check" data-state="in"><svg viewBox="0 0 24 24" fill="none"><path d="M6 13l4 4 8-9" /></svg></span></span><span :class="{ 't-shimmer': i === loadingAt }" :data-text="s">{{ s }}</span></li></ul>
          <div v-if="loadingAt >= 1" class="cover pop-in"><Dim name="tree" :size="92" /></div>
        </div>
      </section>

      <section v-else-if="phase === 'guess'" class="guess">
        <div class="guess-card pop-in">
          <small>Quick guess before we start</small>
          <h2>In a search tree, is the smallest key always the leftmost?</h2>
          <div class="row"><button class="pill ghosted" :class="{ picked: guessed === 'Yes' }" @click="guess('Yes', $event)">Yes</button><button class="pill ghosted" :class="{ picked: guessed === 'No' }" @click="guess('No', $event)">No</button><button class="pill ghosted" :class="{ picked: guessed === 'Not sure' }" @click="guess('Not sure', $event)">Not sure</button></div>
          <button class="quiet-link" @click="face?.feel('bored'); teach()">Don’t ask before lessons</button>
        </div>
      </section>

      <section v-else ref="pageEl" class="page" :class="{ quiet: phase === 'done', away: browsing, pulling: pull > 0 }" :style="{ '--pull': pull }" :inert="browsing" @wheel="onWheel" @touchstart.passive="onTouchStart" @touchmove.passive="onTouchMove" @touchend.passive="letGo" @touchcancel.passive="letGo">
        <div v-if="showFocus" class="focus write-in">
          <small>Today&rsquo;s focus</small>
          <h2><mark>Where does a new key go?</mark></h2>
          <button class="save" :class="{ on: saved.has('focus') }" @click="save('focus', 'Where does a new key go? Walk down, comparing at each node.')"><Icon :name="saved.has('focus') ? 'check' : 'plus'" :size="13" /> {{ saved.has('focus') ? 'Saved' : 'Save to notes' }}</button>
        </div>

        <svg ref="treeEl" class="tree" :class="{ dim }" viewBox="0 0 640 372" role="img" aria-label="A binary search tree: 8 at the root, 3 and 10 below it, 1 and 6 below 3.">
          <g v-for="e in EDGES" :key="e.key">
            <path v-if="drawn.has(e.key)" class="ink" pathLength="1" :d="edgePath(e.from, e.to)" :class="{ lit: lit && PATH_TO_NEW.includes(e.key) }" />
          </g>
          <path v-if="drawn.has(NEW_EDGE.key)" class="ink lit" pathLength="1" :d="edgePath(NEW_EDGE.from, NEW_EDGE.to)" />
          <g v-for="(n, i) in NODES" :key="n.id" :data-node="n.id">
            <template v-if="drawn.has(n.id)">
              <path class="ink node" pathLength="1" :d="ink(n, i)" :class="{ lit: lit && PATH_TO_NEW.includes(n.id) }" />
              <text class="write-in" :x="n.x" :y="n.y + 9">{{ n.label }}</text>
            </template>
          </g>
          <g v-if="drawn.has(NEW_NODE.id)" class="proven">
            <path class="ink node lit" pathLength="1" :d="ink(NEW_NODE, 8)" />
            <text class="write-in" :x="NEW_NODE.x" :y="NEW_NODE.y + 9">7</text>
          </g>

          <g v-if="showKey" class="key write-in">
            <path class="ghostline" :d="wobble(566, 56, 30, 11)" /><text x="566" y="65">7</text>
            <text class="note" x="566" y="112">new key</text>
          </g>

          <template v-if="showSlots">
            <g v-for="s in SLOTS" :key="s.id" class="slot" role="button" tabindex="0" :aria-label="s.label" @click="answer(s)" @keydown.enter="answer(s)" @pointerenter="face?.lookAt($event.currentTarget as Element, 0.9)">
              <path class="ghostline" :d="edgePath(s.parent, s.id, s)" />
              <circle :cx="s.x" :cy="s.y" r="26" />
              <text :x="s.x" :y="s.y + 7">?</text>
            </g>
          </template>
          <g v-if="picked && !picked.right" class="missed write-in">
            <circle :cx="picked.x" :cy="picked.y" r="26" /><text :x="picked.x" :y="picked.y + 9">7</text>
          </g>

          <circle v-if="ring" class="ring" pathLength="1" :cx="ring.x" :cy="ring.y" r="42" />

          <g v-if="pencil" class="pencil" :style="{ transform: `translate(${pencil.x + 20}px, ${pencil.y - 42}px)` }">
            <path d="M0 40L6 22 26 2l12 12-20 20z" fill="var(--text)" /><path class="tip" d="M0 40l6-18 12 12z" fill="var(--accent)" />
          </g>
        </svg>

        <p v-if="showRule" class="rule write-in">Smaller goes <mark>left</mark>. Bigger goes <mark>right</mark>. <button class="save" :class="{ on: saved.has('rule') }" @click="save('rule', 'Smaller goes left. Bigger goes right.')"><Icon :name="saved.has('rule') ? 'check' : 'plus'" :size="13" /> {{ saved.has('rule') ? 'Saved' : 'Save to notes' }}</button></p>

        <button v-if="stage === 'sayback'" class="pill accent check-my fade-up" :class="{ dull: !draft.trim() }" @click="submit">Check my answer</button>

        <div v-if="showScaffold" class="scaffold fade-up">
          <p class="notyet">Not yet. Walk it down:</p>
          <div v-for="(r, i) in LADDER" :key="r.against" class="rung" :class="{ done: i < ladderAt, now: i === ladderAt }">
            <span>7 vs {{ r.against }}</span><i>&rarr;</i>
            <b v-if="i < ladderAt">{{ r.answer }}</b>
            <span v-else-if="i === ladderAt" class="choices"><button class="pill matte" @click="chooseLadder('left')">left</button><button class="pill matte" @click="chooseLadder('right')">right</button></span>
            <b v-else class="blank">______</b>
          </div>
        </div>

        <div v-if="phase === 'done'" class="end-wrap">
          <div class="endcard pop-in">
            <div class="end-top"><span class="tile pis"><Dim name="shield" :size="60" /></span><div><small>{{ nailed ? 'Proven' : 'Almost proven' }}</small><h2>Inserting into a search tree</h2></div></div>
            <p v-if="nailed">Right on the first try, with no hints. <b>Strong evidence.</b> Your Search trees card is yours, and it comes back for review before it fades.</p>
            <p v-else>One right placement after a walk-through. <b>Medium evidence:</b> one fresh tree without help and this counts as proven.</p>
            <div class="tally"><span><Dim name="bolt" :size="22" /> +{{ earned }} points</span><span><Dim name="flame" :size="22" /> Day {{ streak }} kept</span></div>
            <ul>
              <li><span>Next open</span>Deleting a node with two children</li>
              <li><span>Comes back</span>Thursday, in your daily set</li>
            </ul>
            <div class="row">
              <button class="pill dark" @click="startLesson()">Try a fresh tree</button>
              <a class="pill outline" href="#today">Back to today</a>
            </div>
          </div>
        </div>
      </section>

      <p v-if="phase === 'lesson' || phase === 'done'" class="pull-hint glass" :class="{ pulling: pull > 0 }" :style="{ '--pull': pull }" aria-hidden="true"><Icon name="book" :size="16" />Keep going for chapters</p>

      <Transition name="chap">
        <Chapters v-if="browsing" :at="beatAt" :reached="reached" :limit="jumpLimit" :done="phase === 'done'" :swallow="byScroll" @pick="pickChapter" @close="backToLesson" />
      </Transition>

      <!-- The guide, its words and the dock stay at the bottom left. -->
      <div v-if="phase === 'lesson' && !browsing" class="speech">
        <button v-if="showWhy && stage !== 'ladder'" class="why fade-up" @click="why">wait, why left at 8?</button>
        <div v-if="bubble" :key="lineKey" class="bubble" :class="{ behind: btw }" aria-live="polite"><span v-for="(w, i) in bubble.split(' ')" :key="i" class="w">{{ w }}&nbsp;</span></div>
      </div>

      <div v-if="btw" class="btw" role="dialog" aria-label="Side question">
        <header><small>btw &middot; lesson paused here</small><button class="ghost" aria-label="Close and go back" @click="btw = null"><Icon name="close" :size="16" /></button></header>
        <p class="q">{{ btw.q }}</p>
        <p>{{ btw.a }}</p>
        <button class="pill ghosted small" @click="save('btw', btw!.q + ': ' + btw!.a); btw = null">Keep as a note</button>
      </div>

      <div ref="guideEl" class="guide" :style="{ transform: guideTransform, width: `${guideSize}px`, height: `${guideSize}px` }">
        <Guide ref="face" :mood="mood" :size="guideSize" tone="Moon" />
      </div>

      <footer v-if="phase !== 'done' && phase !== 'intro' && phase !== 'loading' && phase !== 'guess'" class="controls" :class="{ typing, listening, 'at-idle': phase === 'idle', stowed: browsing }" :inert="browsing">
        <!-- One element the whole way: the capsule widens, the field opens inside it and the tools slide along. Nothing is swapped out. -->
        <div class="dock" :class="{ open: typing }" :style="{ '--n': phase === 'idle' ? 3 : 5, '--mic-r': `${micRight}px` }">
          <form class="field" :inert="!typing" @submit.prevent="submit">
            <input ref="inputEl" v-model="draft" :placeholder="placeholder" aria-label="Your message" :tabindex="typing ? 0 : -1" />
          </form>
          <button class="tool grow" aria-label="Add a file" data-tip="Add a file" :tabindex="typing ? 0 : -1"><Icon name="plus" bold :size="26" /></button>
          <button class="tool" aria-label="Add a photo of your working" data-tip="Photo" @click="phase === 'idle' ? snapToStart() : undefined"><Icon name="snap" bold :size="26" /></button>
          <button v-if="phase !== 'idle'" class="tool" aria-label="Draw on the board" data-tip="Draw"><Icon name="pen" bold :size="26" /></button>
          <button class="tool swap" :aria-label="typing ? 'Close typing' : 'Type'" :data-tip="typing ? 'Close' : 'Type, or press /'" @click="typing ? (typing = false) : openTyping()">
            <span :class="{ off: typing }"><Icon name="keyboard" bold :size="26" /></span>
            <span :class="{ off: !typing }"><Icon name="close" bold :size="26" /></span>
          </button>
          <button class="tool" aria-label="Talk" data-tip="Talk, or hold Space" @click="listening = !listening"><Icon name="mic" bold :size="26" /></button>
          <span class="end" :class="{ on: phase === 'lesson' || (typing && draft) }">
            <button v-if="phase === 'lesson'" class="tool" :class="{ off: typing && draft }" :aria-label="paused ? 'Resume' : 'Pause'" :data-tip="paused ? 'Resume' : 'Pause'" @click="paused = !paused"><PlayMark class="pm" :playing="!paused" :size="24" /></button>
            <button class="round send" :class="{ off: !(typing && draft) }" aria-label="Send" :tabindex="typing && draft ? 0 : -1" @click="submit"><Icon name="send" :size="20" /></button>
          </span>
          <button class="listen" :class="{ on: listening }" aria-label="Stop listening" :tabindex="listening ? 0 : -1" @click="listening = false"><span>Listening</span></button>
        </div>
      </footer>

      <aside class="drawer" :class="{ open: drawerOpen }" aria-label="Words and notes">
        <header><strong>Words and notes</strong><button class="ghost" aria-label="Close" @click="drawerOpen = false"><Icon name="close" :size="18" /></button></header>
        <p v-if="!transcript.length" class="muted">The guide&rsquo;s words show up here as it talks.</p>
        <p v-for="(t, i) in transcript" :key="i" class="said">{{ t }}</p>
        <template v-if="notes.length"><h4>Saved</h4><p v-for="n in notes" :key="n" class="said">{{ n }}</p></template>
        <h4>From the class notes</h4>
        <p class="muted">Unit 3, section 2: search trees. Came up in 4 of the last 5 papers.</p>
      </aside>

      <div v-if="topicsOpen" class="scrim" @click.self="topicsOpen = false">
        <section class="sheet" aria-label="What's left to cover">
          <i class="grab" />
          <h2>Data Structures</h2><p class="muted">2 of 14 skills proven</p>
          <div class="left-card">
            <h3>What&rsquo;s left to cover</h3>
            <p>You&rsquo;re on search trees. Next up is deletion, then 11 more skills before the DSA mid-sem.</p>
            <div class="meter"><i style="transform: scaleX(0.14)" /></div>
            <button class="pill accent" @click="topicsOpen = false">Go to next topic <Icon name="arrow" :size="15" /></button>
          </div>
          <ul class="units">
            <li class="here"><div><b>Inserting into a search tree</b><small>Learn, then one check</small></div><em>You&rsquo;re here</em></li>
            <li><div><b>Deleting a node</b><small>Three cases</small></div><button class="pill ghosted small">Open</button></li>
            <li><div><b>Balancing, the idea</b><small>Why rotations exist</small></div><button class="pill ghosted small">Open</button></li>
          </ul>
        </section>
      </div>

      <div v-if="flagOpen" class="scrim center" @click.self="flagOpen = false">
        <form class="flag" @submit.prevent="sendFlag">
          <h3>What&rsquo;s wrong here?</h3>
          <div class="chips"><label v-for="f in ['Wrong', 'Confusing', 'Inappropriate', 'Something else']" :key="f"><input type="radio" name="flag" /><span>{{ f }}</span></label></div>
          <textarea rows="3" placeholder="Tell us what you saw (optional)" aria-label="Details" />
          <p class="muted">This moment on the board is attached for you.</p>
          <button class="pill accent block">Send</button>
        </form>
      </div>

      <div class="toast t-toast" :class="{ 'is-open': toast }" role="status">{{ toast || 'Flagged. This moment goes to review with the board attached.' }}</div>
    </main>
  </div>
</template>
