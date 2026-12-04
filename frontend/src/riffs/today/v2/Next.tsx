/**
 * The absolute end of Today, after agentiquette.dev's chapter end: the next place's page peeks in under the columns.
 * Keep scrolling at the bottom and the page resists; Today lifts and dims, the Plan page rises, and Plan's own tile in
 * the top nav opens with a ring that fills with the pull (the lead's IMG_3054, in place of agentiquette's black pill).
 * A full ring commits: the page rises over the screen and Plan opens. Let go early and it all settles back.
 * agentiquette's numbers: arms 400 ms after reaching the bottom, within 48 px of it; a wheel step counts at most 140 px;
 * 560 px of resisted pull commits; a 600 ms rise. The peek is a real link, so a click or Enter goes straight there, and
 * reduced motion keeps only that.
 */
import { useEffect, useRef, type RefObject } from 'react'
import Icon from '@/base/Icon'
import { pullTo } from '@/base/navPull'
import { EXAMS } from './data'

const PLACE = 'map'
const HREF = '/mvp#map'
const ARM_MS = 400
const EDGE = 48
const STEP_CAP = 140
const COMMIT = 560
const RESIST = 0.55
const LET_GO = 200
const SETTLE = 360
const RISE = 600
const PULL_LIFT = 150

const settleEase = (x: number) => 1 - Math.pow(1 - x, 3)

function usePull(page: RefObject<HTMLElement | null>, peek: RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let pull = 0
    let atBottomSince = 0
    let lastWheel = 0
    let raf = 0
    let gone = false
    const atBottom = () => scrollY + innerHeight >= document.documentElement.scrollHeight - EDGE
    const paint = (p: number) => {
      const pg = page.current
      const pk = peek.current
      if (pg) {
        pg.style.translate = `0 ${-p * 72}px`
        pg.style.scale = String(1 - p * 0.035)
        pg.style.opacity = String(1 - p * 0.45)
      }
      if (pk) pk.style.translate = `0 ${-p * PULL_LIFT}px`
      pullTo(p > 0 ? PLACE : null, p)
    }
    const settle = () => {
      const from = pull
      const t0 = performance.now()
      const step = (now: number) => {
        const k = Math.min(1, (now - t0) / SETTLE)
        pull = from * (1 - settleEase(k))
        paint(pull / COMMIT)
        if (k < 1) raf = requestAnimationFrame(step)
      }
      raf = requestAnimationFrame(step)
    }
    const commit = () => {
      gone = true
      const pk = peek.current
      if (!pk) return void location.assign(HREF)
      const top = pk.getBoundingClientRect().top
      pk.classList.add('rising')
      const ease = `${RISE}ms cubic-bezier(0.22, 1, 0.36, 1)`
      pk.style.transition = `translate ${ease}, height ${ease}, border-radius ${ease}`
      pk.style.translate = `0 ${-PULL_LIFT - top}px`
      pk.style.height = `${innerHeight}px`
      pk.style.borderRadius = '0'
      if (page.current) {
        page.current.style.transition = 'opacity 180ms ease-out'
        page.current.style.opacity = '0'
      }
      /* a different route loads in full, so the page finishes its rise first */
      setTimeout(() => location.assign(HREF), RISE)
    }
    let quiet = 0
    const onWheel = (e: WheelEvent) => {
      if (gone || e.ctrlKey || Math.abs(e.deltaY) < Math.abs(e.deltaX)) return
      const now = performance.now()
      if (!atBottom()) {
        atBottomSince = 0
        return
      }
      if (!atBottomSince) atBottomSince = now
      if (now - atBottomSince < ARM_MS && pull === 0) return
      lastWheel = now
      if (e.deltaY < 0 && pull === 0) return
      e.preventDefault()
      cancelAnimationFrame(raf)
      const dy = Math.sign(e.deltaY) * Math.min(STEP_CAP, Math.abs(e.deltaY))
      pull = Math.max(0, Math.min(COMMIT, pull + dy * RESIST))
      paint(pull / COMMIT)
      if (pull >= COMMIT) return commit()
      clearTimeout(quiet)
      quiet = window.setTimeout(() => performance.now() - lastWheel >= LET_GO - 10 && !gone && settle(), LET_GO)
    }
    const onScroll = () => {
      if (!atBottom()) atBottomSince = 0
      else if (!atBottomSince) atBottomSince = performance.now()
    }
    addEventListener('wheel', onWheel, { passive: false })
    addEventListener('scroll', onScroll, { passive: true })
    return () => {
      removeEventListener('wheel', onWheel)
      removeEventListener('scroll', onScroll)
      cancelAnimationFrame(raf)
      clearTimeout(quiet)
      pullTo(null)
    }
  }, [page, peek])
}

/** The top of the Plan page as it opens: its heading, its promise, and the next three days. */
export default function Next({ page }: { page: RefObject<HTMLElement | null> }) {
  const peek = useRef<HTMLAnchorElement>(null)
  usePull(page, peek)
  const quiz = EXAMS[0]!
  return (
    <a ref={peek} href={HREF} className="td-next" aria-label={`Next: Plan. Everything between now and the ${quiz.course} quiz.`}>
      <span className="td-next-head">
        <Icon name="map" bold size={22} />
        <b>Plan</b>
        <span className="td-faint">Keep scrolling</span>
      </span>
      <span className="td-next-line">Everything between now and the {quiz.course} quiz on {quiz.when}.</span>
      <span className="td-next-days">
        <span><b>Sat</b> Fest. Five minutes, only if you want.</span>
        <span><b>Sun</b> Heaps, then a new pack.</span>
        <span><b>Mon</b> {quiz.course} quiz: {quiz.what.replace('Quiz: ', '')}.</span>
      </span>
    </a>
  )
}
