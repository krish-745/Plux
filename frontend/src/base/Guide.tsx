import { useEffect, useImperativeHandle, useRef, useState, type Ref } from 'react'
import FundaAvatar, { type FundaAvatarHandle } from '@/funda/FundaAvatar'
import ASCIIWake, { type ASCIIWakeHandle } from './ASCIIWake'
import { Transition } from './Transition'
import { cx } from './cx'
import { MOODS, type Mood, type MoodId } from './moods'

export type { Beat } from './moods'
type AnyBeat = 'hop' | 'nod' | 'shake' | 'tilt' | 'perk' | 'cheer' | 'surprise'

export interface GuideHandle {
  react(kind: AnyBeat): void
  feel(id: MoodId, hold?: number): void
  settle(id: MoodId | null): void
  lookAt(target: Element | { x: number; y: number } | null | undefined, seconds?: number): void
  bob(): void
}

export interface GuideProps {
  size?: number
  mood?: MoodId
  tone?: string
  idle?: boolean
  wakeGlyph?: number
  className?: string
  ref?: Ref<GuideHandle | null>
}

export default function Guide({ size = 88, mood = 'rest', tone = 'Paper', idle = true, wakeGlyph, className, ref }: GuideProps) {
  const body = useRef<HTMLSpanElement>(null)
  const inner = useRef<HTMLSpanElement>(null)
  const face = useRef<FundaAvatarHandle>(null)
  const [beat, setBeat] = useState('')
  /** What it is doing for now, what it goes back to. */
  const [passing, setPassing] = useState<MoodId | null>(null)
  const [resting, setResting] = useState<MoodId | null>(null)
  const now: Mood = MOODS[passing ?? resting ?? mood]
  const timers = useRef({ clear: 0, moodOff: 0, beats: 0 })
  // The idle loop reads these between renders.
  const live = useRef({ beat, idle, state: now.state })
  live.current = { beat, idle, state: now.state }

  function play(kind: string) {
    const el = body.current
    if (!el) return
    setBeat(kind)
    clearTimeout(timers.current.clear)
    timers.current.clear = window.setTimeout(() => setBeat(''), 760)
  }

  /** A passing reaction: the face and its beat, then back to the resting mood. */
  function feel(id: MoodId, hold?: number) {
    const m: Mood = MOODS[id]
    setPassing(id)
    if (m.beat) play(m.beat)
    clearTimeout(timers.current.moodOff)
    timers.current.moodOff = window.setTimeout(() => setPassing(null), hold ?? m.hold ?? 1600)
  }

  function react(kind: AnyBeat) {
    if (kind === 'cheer') return feel('right')
    if (kind === 'surprise') return feel('surprised')
    play(kind)
  }

  /** Changes the mood it returns to. Null hands it back to the prop. */
  function settle(id: MoodId | null) {
    setResting(id)
    setPassing(null)
    clearTimeout(timers.current.moodOff)
  }

  function lookAt(target: Element | { x: number; y: number } | null | undefined, seconds?: number) {
    if (!target) return
    if ('getBoundingClientRect' in target) {
      const b = target.getBoundingClientRect()
      face.current?.lookAt(b.left + b.width / 2, b.top + b.height / 2, seconds)
    } else face.current?.lookAt(target.x, target.y, seconds)
  }

  /** One small lift per spoken word. */
  function bob() {
    const amount = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--bob')) || 0
    if (!amount || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    inner.current?.animate(
      [{ transform: 'none' }, { transform: `translateY(${-1.6 * amount}px) scale(${1 - 0.008 * amount}, ${1 + 0.022 * amount})` }, { transform: 'none' }],
      { duration: 190, easing: 'cubic-bezier(.22,1,.36,1)' }
    )
  }

  useImperativeHandle(ref, () => ({ react, feel, settle, lookAt, bob }))

  useEffect(() => {
    const t = timers.current
    const idleBeat = () => {
      t.beats = window.setTimeout(() => {
        const on = getComputedStyle(document.documentElement).getPropertyValue('--idle-beats').trim() !== '0'
        const l = live.current
        if (on && l.idle && !l.beat && l.state === 'idle') play(Math.random() < 0.5 ? 'tilt' : 'perk')
        idleBeat()
      }, 6500 + Math.random() * 5000)
    }
    idleBeat()
    return () => {
      clearTimeout(t.clear)
      clearTimeout(t.moodOff)
      clearTimeout(t.beats)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /* Under the hand it turns into a halftone of itself, live, and the hand drags 0s and 1s through it. */
  const [waking, setWaking] = useState(false)
  const [wakeSize, setWakeSize] = useState(8)
  const [wakeZoom, setWakeZoom] = useState(1)
  const [wakeFeel, setWakeFeel] = useState({ lag: 50, follow: 0.8, reach: 92, trail: 1.4, in: 100, out: 100 })
  const wake = useRef<ASCIIWakeHandle>(null)
  const picture = () => inner.current?.querySelector<HTMLCanvasElement>(':scope > canvas')
  function handIn(e: React.PointerEvent) {
    if (e.pointerType === 'touch' || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const read = (name: string, fallback: number) => {
      const v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue(name))
      return Number.isNaN(v) ? fallback : v
    }
    setWakeFeel({ lag: read('--wake-lag', 50), follow: read('--wake-follow', 0.8), reach: read('--wake-reach', 92), trail: read('--wake-trail', 1.4), in: read('--wake-in', 100), out: read('--wake-out', 100) })
    const seen = body.current?.getBoundingClientRect().width ?? size
    const k = seen / size
    setWakeZoom(k)
    setWakeSize(wakeGlyph ?? Math.min(11, Math.max(6, seen / 14)) / k)
    setWaking(true)
  }
  /* It starts going back the moment the hand leaves: the dots shrink away as the professor fades up. */
  function handOut() {
    wake.current?.release()
    setWaking(false)
  }

  return (
    <span
      ref={body}
      className={cx('gd', beat && `gd-${beat}`, { 'gd-waking': waking }, className)}
      data-beat={beat}
      data-mood={passing ?? resting ?? mood}
      style={{ width: `${size}px`, height: `${size}px` }}
      onPointerEnter={(e) => {
        play('tilt')
        handIn(e)
      }}
      onPointerLeave={handOut}
    >
      <span ref={inner} className="gd-in">
        <FundaAvatar ref={face} state={now.state} expression={now.expression ?? 'neutre'} size={size} tone={tone} follow />
        <Transition name="gd-asc">
          {waking && (
            <ASCIIWake
              key="wake"
              ref={wake}
              className="gd-asc"
              glyphs="Binary"
              width={size}
              height={size}
              size={wakeSize}
              zoom={wakeZoom}
              reach={wakeFeel.reach}
              trail={wakeFeel.trail}
              lag={wakeFeel.lag}
              follow={wakeFeel.follow}
              fadeIn={wakeFeel.in}
              fadeOut={wakeFeel.out}
              source={picture}
            />
          )}
        </Transition>
      </span>
    </span>
  )
}
