'use client'
/**
 * Vue's <Transition> and <TransitionGroup>, small enough to read. They put the same class names on the
 * same element at the same moments (`name-enter-from`, `-enter-active`, `-enter-to`, the `leave` trio and,
 * for groups, `-move`), so `transitions.css` and `base.css` carried over unchanged.
 *
 * A host child (`<div>`, `<li>`) gets the classes itself. A component child is wrapped in a
 * `display: contents` box and its first element gets them.
 */
import {
  Children,
  cloneElement,
  createElement,
  isValidElement,
  useLayoutEffect,
  useRef,
  useState,
  type ReactElement,
  type ReactNode,
  type Ref
} from 'react'

type Phase = 'enter' | 'leave'


/** How long the classes on `el` animate for, read the way Vue reads it. */
function timeoutOf(el: Element) {
  const cs = getComputedStyle(el)
  const ms = (list: string) => list.split(',').map((v) => (v.trim().endsWith('ms') ? parseFloat(v) : parseFloat(v) * 1000) || 0)
  const longest = (d: string, l: string) => {
    const ds = ms(d)
    const ls = ms(l)
    return Math.max(0, ...ds.map((v, i) => v + (ls[i % ls.length] ?? 0)))
  }
  return Math.max(longest(cs.transitionDuration, cs.transitionDelay), longest(cs.animationDuration, cs.animationDelay))
}

/** Runs one enter or leave on `el`, then calls `done`. Returns a cancel. */
function run(el: Element, name: string, phase: Phase, done: () => void) {
  const from = `${name}-${phase}-from`
  const active = `${name}-${phase}-active`
  const to = `${name}-${phase}-to`
  let timer = 0
  let raf = 0
  let over = false
  /* Enter: settle on the from-state before the transition is switched on. A screen that measures itself in its own
     layout effect (they run before this one) has already resolved the element at full opacity; adding from and
     active together would then animate visible → from → to, so the enter never showed. /mvp only: / is frozen as it
     is, bug included. */
  el.classList.add(from)
  if (phase === 'enter' && document.documentElement.dataset.edition === 'mvp') void (el as HTMLElement).offsetHeight
  el.classList.add(active)
  const finish = () => {
    if (over) return
    over = true
    el.classList.remove(from, active, to)
    done()
  }
  raf = requestAnimationFrame(() => {
    raf = requestAnimationFrame(() => {
      el.classList.remove(from)
      el.classList.add(to)
      timer = window.setTimeout(finish, timeoutOf(el) + 20)
    })
  })
  return () => {
    over = true
    cancelAnimationFrame(raf)
    clearTimeout(timer)
    el.classList.remove(from, active, to)
  }
}

function keyOf(el: ReactElement) {
  return el.key ?? '__'
}

/** Attaches `ref` to a host child, or wraps a component child so its first element can be found. */
function withNode(child: ReactElement, set: (el: Element | null) => void): ReactElement {
  if (typeof child.type === 'string') {
    const own = (child.props as { ref?: Ref<Element> }).ref
    return cloneElement(child as ReactElement<{ ref?: Ref<Element> }>, {
      ref: (el: Element | null) => {
        set(el)
        if (typeof own === 'function') own(el)
        else if (own && typeof own === 'object') (own as { current: Element | null }).current = el
      }
    })
  }
  return createElement('div', { key: child.key, style: { display: 'contents' }, 'data-tw': '', ref: (el: HTMLDivElement | null) => set(el?.firstElementChild ?? null) }, child)
}

interface Entry {
  key: string
  el: ReactElement
  phase: Phase | null
}

/**
 * One child at a time. Change its `key` (or render `null`) and the old one leaves while the new one enters.
 * `mode="out-in"` waits for the leave to end first.
 */
export function Transition({ name, mode, appear = false, children }: { name: string; mode?: 'out-in'; appear?: boolean; children?: ReactNode }) {
  const child = Children.toArray(children).find(isValidElement) as ReactElement | undefined
  const [entries, setEntries] = useState<Entry[]>(() => (child ? [{ key: keyOf(child), el: child, phase: appear ? 'enter' : null }] : []))
  const nodes = useRef(new Map<string, Element | null>())
  const cancels = useRef(new Map<string, () => void>())

  // Reconcile the incoming child against what is on screen ("storing information from previous renders").
  const [prev, setPrev] = useState(children)
  if (children !== prev) {
    setPrev(children)
    setEntries((list) => {
      const k = child ? keyOf(child) : null
      const wait = `__wait__${k}`
      if (child && list.some((e) => e.phase !== 'leave' && (e.key === k || e.key === wait))) {
        return list.map((e) => (e.phase !== 'leave' && (e.key === k || e.key === wait) ? { ...e, el: child } : e))
      }
      const kept = list.filter((e) => !e.key.startsWith('__wait__')).map((e) => (e.phase === 'leave' ? e : { ...e, phase: 'leave' as const }))
      if (!child) return kept
      // A child coming back while it is still leaving re-enters.
      const back = kept.filter((e) => e.key !== k)
      if (mode === 'out-in' && back.some((e) => e.phase === 'leave')) return [...back, { key: wait, el: child, phase: null }]
      return [...back, { key: k!, el: child, phase: 'enter' }]
    })
  }

  useLayoutEffect(() => {
    for (const e of entries) {
      if (!e.phase || cancels.current.has(e.key + e.phase)) continue
      const el = nodes.current.get(e.key)
      const finish = () => {
        cancels.current.delete(e.key + e.phase)
        setEntries((list) => {
          if (e.phase === 'enter') return list.map((x) => (x.key === e.key ? { ...x, phase: null } : x))
          const rest = list.filter((x) => x.key !== e.key)
          // out-in: the waiting child enters once the last leave is done.
          if (rest.some((x) => x.phase === 'leave')) return rest
          return rest.map((x) => (x.key.startsWith('__wait__') ? { key: x.key.slice(8), el: x.el, phase: 'enter' as const } : x))
        })
      }
      if (!el) {
        finish()
        continue
      }
      // A child turning back mid-way cancels its other half. Forget it too, or its next leave would be skipped as
      // "already running" and an out-in switch would wait for it forever.
      const other = e.key + (e.phase === 'enter' ? 'leave' : 'enter')
      cancels.current.get(other)?.()
      cancels.current.delete(other)
      cancels.current.set(e.key + e.phase, run(el, name, e.phase, finish))
    }
  }, [entries, name])

  useLayoutEffect(() => () => cancels.current.forEach((c) => c()), [])

  return (
    <>
      {entries
        .filter((e) => !e.key.startsWith('__wait__'))
        .map((e) => {
          const node = withNode(e.el, (el) => nodes.current.set(e.key, el))
          return cloneElement(node, { key: e.key })
        })}
    </>
  )
}

/**
 * A keyed list. Items entering or leaving play `name-enter-*` / `name-leave-*`; items that only moved slide
 * to their new place with `name-move` (FLIP), as Vue's <TransitionGroup> does.
 */
export function TransitionGroup({ tag = 'div', name, className, children }: { tag?: string; name: string; className?: string; children?: ReactNode }) {
  const incoming = Children.toArray(children).filter(isValidElement) as ReactElement[]
  const [entries, setEntries] = useState<Entry[]>(() => incoming.map((el) => ({ key: keyOf(el), el, phase: null })))
  const nodes = useRef(new Map<string, Element | null>())
  const cancels = useRef(new Map<string, () => void>())
  const rects = useRef(new Map<string, DOMRect>())
  const prevKeys = useRef(entries.map((e) => e.key).join('|'))

  // Merge: keep leaving items where they were, add new ones in order.
  const want = incoming.map((el) => keyOf(el))
  const [prev, setPrev] = useState(children)
  if (children !== prev) {
    setPrev(children)
    // Positions before the change, for FLIP.
    for (const [k, el] of nodes.current) if (el) rects.current.set(k, el.getBoundingClientRect())
    setEntries((list) => {
      const byKey = new Map(incoming.map((el) => [keyOf(el), el]))
      const out: Entry[] = []
      const seen = new Set<string>()
      let i = 0
      for (const e of list) {
        if (byKey.has(e.key)) {
          // Emit any new items that come before this one.
          while (i < incoming.length && keyOf(incoming[i]!) !== e.key) {
            const nk = keyOf(incoming[i]!)
            if (!seen.has(nk) && !list.some((x) => x.key === nk)) {
              out.push({ key: nk, el: incoming[i]!, phase: 'enter' })
              seen.add(nk)
            }
            i++
          }
          out.push({ ...e, el: byKey.get(e.key)!, phase: e.phase === 'leave' ? 'enter' : e.phase })
          seen.add(e.key)
          i++
        } else {
          out.push(e.phase === 'leave' ? e : { ...e, phase: 'leave' })
        }
      }
      for (const el of incoming) {
        const nk = keyOf(el)
        if (!seen.has(nk) && !out.some((x) => x.key === nk)) out.push({ key: nk, el, phase: 'enter' })
      }
      // Reorders among kept items follow the incoming order.
      const order = new Map(want.map((k, n) => [k, n]))
      const kept = out.filter((e) => order.has(e.key)).sort((a, b) => order.get(a.key)! - order.get(b.key)!)
      let j = 0
      return out.map((e) => (order.has(e.key) ? kept[j++]! : e))
    })
  }

  useLayoutEffect(() => {
    const keys = entries.map((e) => e.key).join('|')
    // FLIP: anything that stayed but moved slides from its old place.
    if (keys !== prevKeys.current) {
      prevKeys.current = keys
      for (const e of entries) {
        if (e.phase) continue
        const el = nodes.current.get(e.key) as HTMLElement | null | undefined
        const before = rects.current.get(e.key)
        if (!el || !before) continue
        const now = el.getBoundingClientRect()
        const dx = before.left - now.left
        const dy = before.top - now.top
        if (!dx && !dy) continue
        el.style.transform = `translate(${dx}px, ${dy}px)`
        el.style.transitionDuration = '0s'
        void el.offsetHeight
        el.classList.add(`${name}-move`)
        el.style.transform = ''
        el.style.transitionDuration = ''
        const end = () => el.classList.remove(`${name}-move`)
        window.setTimeout(end, timeoutOf(el) + 20)
      }
      rects.current.clear()
    }
    for (const e of entries) {
      if (!e.phase || cancels.current.has(e.key + e.phase)) continue
      const el = nodes.current.get(e.key)
      const finish = () => {
        cancels.current.delete(e.key + e.phase)
        setEntries((list) => (e.phase === 'enter' ? list.map((x) => (x.key === e.key ? { ...x, phase: null } : x)) : list.filter((x) => x.key !== e.key)))
      }
      if (!el) {
        finish()
        continue
      }
      cancels.current.get(e.key + (e.phase === 'enter' ? 'leave' : 'enter'))?.()
      cancels.current.delete(e.key + (e.phase === 'enter' ? 'leave' : 'enter'))
      cancels.current.set(e.key + e.phase, run(el, name, e.phase, finish))
    }
  }, [entries, name])

  useLayoutEffect(() => () => cancels.current.forEach((c) => c()), [])

  return createElement(
    tag,
    { className },
    entries.map((e) => cloneElement(withNode(e.el, (el) => nodes.current.set(e.key, el)), { key: e.key }))
  )
}
