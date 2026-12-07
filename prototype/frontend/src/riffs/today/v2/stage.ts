/**
 * The opening's clock and curves, ported number for number from agentiquette.dev's home (its TitleMark, ChapterCarousel
 * and ConfettiBurst, read from the shipped bundle on 4 Dec): five cards pop at the middle of the screen, crouch, are
 * tossed up spinning one after another, land on the arc's top and squash, the wheel fans out on a spring and keeps
 * turning, then Plux bounces in under it and does its spin. Scrolling, a key or a resize hurries whatever is left into
 * 350 ms. Plays once per visit; Replay (the dev bar) resets it.
 *
 * The opening waits for the page to be warm (5 Dec), the way a game holds its loading screen until its shaders are
 * built: the clock stands at 0 (nothing has popped yet) until the fonts are in and the page's first-load work (the
 * mount, the glass's first frame, the canvases' first draws) has stopped taking frames, two quick frames in a row,
 * never longer than READY_CAP. Then it starts from 0, so no beat of it shares a frame with that work.
 */
export const T = { pop: 480, popLen: 300, crouch: 140, toss: 780, rise: 380, spin: 780, spinLen: 680, lag: 80, settled: 0.65, fallLen: 70, squashLen: 160, fanLen: 720, settleLen: 120 }
export const MARK_N = 5
export const T_LAND = T.spin + 4 * T.lag + T.spinLen * T.settled
export const T_HIT = T_LAND + T.fallLen
/** the wheel fans from the landing; Plux bounces in when the fan has settled */
export const FAN_AT = T_HIT
export const AGENT_AT = FAN_AT + T.fanLen
/** the mark is gone once the wheel has taken over */
export const T_GO_SETTLE = FAN_AT + T.settleLen + 20
/** Plux's own beats, from its clock (it starts 500 ms after the page) */
export const BURST = { delay: 500, smile: 300, smileEnd: 1700, windup: 1950, spin: 2470, pull: 2650, pop: 3030, spinEnd: 3950, dizzyEnd: 5370, end: 5770 }
export const HURRY = 350

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x))
export const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3)
export const easeInOut = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2)
export const spring = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 - Math.exp(-6 * x) * Math.cos(10 * x))
export const seg = (e: number, a: number, b: number, f: (x: number) => number = easeOut) => f(clamp01((e - a) / (b - a)))

/** cubic-bezier(0.62, 0.61, 0.02, 1): the spin of each tossed card, slow to start and long to settle */
export function spinEase(x: number) {
  const t = clamp01(x)
  if (t === 0 || t === 1) return t
  const bz = (u: number, a: number, b: number) => ((1 - 3 * b + 3 * a) * u + (3 * b - 6 * a)) * u * u + 3 * a * u
  const dbz = (u: number, a: number, b: number) => 3 * (1 - 3 * b + 3 * a) * u * u + 2 * (3 * b - 6 * a) * u + 3 * a
  let u = t
  for (let i = 0; i < 8; i++) {
    const d = dbz(u, 0.62, 0.02)
    if (Math.abs(d) < 1e-6) break
    u -= (bz(u, 0.62, 0.02) - t) / d
  }
  return bz(u, 0.61, 1)
}

/** Once a hurry starts at stage time `at`, the rest of the timeline (to `end`) is squeezed into HURRY ms. */
export function hurried(at: number, since: number, end: number) {
  const k = Math.min(1, since / HURRY)
  return Math.max(at + since, at + (end - at) * (1 - (1 - k) * (1 - k)) + Math.max(0, since - HURRY))
}

/** One stage clock for the whole opening, so the cards, the wheel and Plux never drift apart. */
export const stage = { start: 0, hurryAt: -1, hurryReal: -1, played: false, run: 0, ready: true }
/** the longest the opening waits for a warm page */
export const READY_CAP = 1000
const readyHooks = new Set<() => void>()
/** called once the opening's clock starts (at once if it has) */
export function onReady(f: () => void) {
  if (stage.ready) return void f()
  readyHooks.add(f)
  return () => void readyHooks.delete(f)
}
function goReady() {
  if (stage.ready) return
  stage.ready = true
  stage.start = performance.now()
  readyHooks.forEach((f) => f())
  readyHooks.clear()
}
/** Holds the clock until the page is warm: fonts loaded, then two frames in a row with no long task in them (under 40 ms), or READY_CAP. */
function awaitWarm(run: number) {
  const t0 = performance.now()
  let fonts = typeof document === 'undefined' || !document.fonts
  document.fonts?.ready.then(() => (fonts = true))
  let last = t0
  let quick = 0
  const tick = (now: number) => {
    if (stage.run !== run || stage.ready) return
    quick = now - last < 40 ? quick + 1 : 0
    last = now
    if ((fonts && quick >= 2 && now - t0 > 120) || now - t0 > READY_CAP) return goReady()
    requestAnimationFrame(tick)
  }
  requestAnimationFrame(tick)
  /* a hidden tab runs no frames: the cap still holds */
  setTimeout(() => stage.run === run && goReady(), READY_CAP + 50)
}
export const END = BURST.delay + BURST.end

export function stageNow(real = performance.now()) {
  if (stage.played) return 1e9
  if (!stage.ready) return 0
  const e = real - stage.start
  if (stage.hurryAt < 0) return e
  return hurried(stage.hurryAt, real - stage.hurryReal, END)
}

export function hurry() {
  if (stage.played || stage.hurryAt >= 0) return
  goReady()
  stage.hurryAt = stageNow()
  stage.hurryReal = performance.now()
  /* the CSS arrivals (Arrive) speed up to land with it */
  document.querySelectorAll<HTMLElement>('.td-arrive').forEach((el) => {
    const a = el.getAnimations()[0]
    if (!a || a.playState === 'finished') return
    const tm = a.effect?.getComputedTiming()
    const delay = Number(tm?.delay ?? 0)
    const now = Number(a.currentTime ?? 0)
    if (now < delay) a.currentTime = Math.max(now, delay - 60)
    a.playbackRate = Math.max(1, Number(tm?.duration ?? 550) / 280)
  })
}

export function restart() {
  stage.start = performance.now()
  stage.hurryAt = -1
  stage.hurryReal = -1
  stage.played = matchMedia('(prefers-reduced-motion: reduce)').matches
  stage.run++
  stage.ready = stage.played
  readyHooks.clear()
  if (!stage.ready) awaitWarm(stage.run)
}

/** While Plux is held, the wheel follows the hand: Plux writes its turn speed here (px/s of wheel travel). */
export const drive = { held: false, v: 0 }
