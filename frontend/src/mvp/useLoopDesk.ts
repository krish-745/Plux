/**
 * The practice desk on the core loop, as one piece both Arenas use (the /mvp tab and /riffs/arena/v2): the state, the
 * calls and the wording. Each Arena draws it in its own kit.
 *
 * The loop picks each question after the one before it (practice, a check question to confirm the topic, a review),
 * so the desk asks one at a time: next -> show -> hint (a nudge, then a worked step) -> answer -> result -> next. A
 * wrong first try in practice may be retried once; "Show me" is a give-up and is recorded as one. Time is counted on
 * the question only (a hidden or unfocused tab pauses it). A numeric question takes a typed number, a pick-several
 * question takes a set of picks, as the mock does.
 */
import { useEffect, useRef, useState } from 'react'
import { ApiError } from '@/api/client'
import { deskError, fetchLoopDesk, loopAnswer, loopFinish, loopHint, loopNext, rightIndex, type LoopAsk, type LoopDesk, type LoopGiven, type LoopResult } from './arenaApi'

/** One answered question. `question` and `answer` let the end page say which question it was (6 Dec, demo). */
export type LoopLog = { ok: boolean; hints: number; shown: boolean; topic: string; mode: string; question?: string; answer?: string | null }

/** Seconds on the question itself: the tab being hidden or the window away from it does not count. */
export function useActiveSeconds(resetKey: unknown) {
  const acc = useRef(0)
  const since = useRef<number | null>(null)
  useEffect(() => {
    const on = () => document.visibilityState === 'visible' && document.hasFocus()
    const start = () => { if (since.current == null && on()) since.current = Date.now() }
    const stop = () => { if (since.current != null) acc.current += Date.now() - since.current; since.current = null }
    const sync = () => (on() ? start() : stop())
    acc.current = 0
    since.current = null
    sync()
    document.addEventListener('visibilitychange', sync)
    window.addEventListener('focus', sync)
    window.addEventListener('blur', sync)
    return () => {
      document.removeEventListener('visibilitychange', sync)
      window.removeEventListener('focus', sync)
      window.removeEventListener('blur', sync)
    }
  }, [resetKey])
  return () => (acc.current + (since.current != null ? Date.now() - since.current : 0)) / 1000
}

export type LoopPhase = 'asking' | 'ready' | 'empty' | 'done'

export function useLoopDesk(room: string, desk: LoopDesk) {
  const [q, setQ] = useState<LoopAsk | null>(null)
  const [given, setGiven] = useState<LoopGiven>(null)
  const [rung, setRung] = useState(0)
  const [texts, setTexts] = useState<Record<number, string>>({})
  const [tried, setTried] = useState<number[]>([])
  const [retried, setRetried] = useState(false)
  const [res, setRes] = useState<LoopResult | null>(null)
  const [log, setLog] = useState<LoopLog[]>([])
  const [attempts, setAttempts] = useState<string[]>([])
  const [solo, setSolo] = useState<{ alone: number; tried: number } | null>(null)
  const [phase, setPhase] = useState<LoopPhase>('asking')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const seconds = useActiveSeconds(q?.attempt_id)

  async function finish(all: string[]) {
    setBusy(true)
    setErr(null)
    try {
      const d = await loopFinish(room, all)
      setSolo(d.solo)
      setPhase('done')
    } catch (e) {
      setErr(deskError(e, 'saved'))
    } finally {
      setBusy(false)
    }
  }
  /** The next question: the topic the loop would ask on (due reviews first), or the next one when it has nothing here. */
  async function advance(all: string[], first?: string | null) {
    setBusy(true)
    setErr(null)
    try {
      let topic = first !== undefined ? first : (await fetchLoopDesk(room)).next_topic
      /* A topic with nothing to ask right now (proven and not due, or no question ready) must not end the desk: the
         loop may name the same topic again, so move on to the desk's next topic not tried yet (6 Dec, demo). */
      const tried = new Set<string>()
      for (let hop = 0; topic && hop < Math.max(desk.topics.length, 1) + 1; hop++) {
        tried.add(topic)
        const ask = await loopNext(room, topic).catch((e) => {
          if (e instanceof ApiError && e.status === 409) return null // not askable this week: try the next topic
          throw e
        })
        if (ask?.question) {
          setQ(ask)
          setGiven(null)
          setRung(ask.hints)
          setTexts({})
          setTried([])
          setRetried(ask.retry)
          setRes(null)
          setPhase('ready')
          return
        }
        const d = await fetchLoopDesk(room)
        topic = d.next_topic && !tried.has(d.next_topic) ? d.next_topic : desk.topics.map((t) => t.topic).find((t) => !tried.has(t)) ?? null
      }
      if (all.length) await finish(all)
      else setPhase('empty')
    } catch (e) {
      setErr(deskError(e, 'checked'))
    } finally {
      setBusy(false)
    }
  }
  useEffect(() => {
    void advance([], desk.next_topic)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [room])

  const qu = q?.question ?? null
  const fmt = qu?.format === 'numeric' ? 'numeric' : qu?.format === 'msq' ? 'msq' : 'mcq'
  const options = qu?.options ?? []
  const confirmish = q?.mode === 'confirm' || q?.mode === 'review_confirm'
  const shown = !!res?.shown
  const ok = res?.correct === true
  const right = res && fmt === 'mcq' ? rightIndex(res.answer, options) : -1
  const retrying = !res && retried
  const canCheck = given != null && (typeof given === 'string' ? given.trim() !== '' : Array.isArray(given) ? given.length > 0 : true)
  const answerText = res?.answer ?? null

  /** Pick one (mcq), toggle one (msq), or type (numeric). */
  const choose = (i: number) => {
    if (res || busy) return
    if (fmt === 'msq') setGiven((g) => (Array.isArray(g) ? (g.includes(i) ? g.filter((x) => x !== i) : [...g, i].sort((a, b) => a - b)) : [i]))
    else setGiven(i)
  }
  const type = (s: string) => { if (!res && !busy) setGiven(s) }

  /** The right answer in words: the option's own text for a pick-one question, else what the server said. */
  const said = (r: LoopResult) => {
    const i = fmt === 'mcq' ? rightIndex(r.answer, options) : -1
    return i >= 0 ? options[i]! : r.answer ?? null
  }
  async function check() {
    const attempt = q?.attempt_id
    if (!attempt || busy || !canCheck) return
    setBusy(true)
    setErr(null)
    try {
      const r = await loopAnswer(attempt, given, seconds())
      if (r.retry) {
        setRetried(true)
        if (typeof given === 'number') setTried((t) => [...t, given])
      } else {
        setRes(r)
        setLog((l) => [...l, { ok: r.correct === true && !retried, hints: rung, shown: false, topic: r.topic, mode: r.mode, question: q?.question?.text, answer: said(r) }])
        setAttempts((a) => [...a, attempt])
      }
      setGiven(null)
    } catch (e) {
      setErr(deskError(e, 'checked'))
    } finally {
      setBusy(false)
    }
  }
  async function reveal() {
    const attempt = q?.attempt_id
    if (!attempt || busy || res) return
    setBusy(true)
    setErr(null)
    try {
      const r = await loopAnswer(attempt, null, seconds(), true)
      setRes(r)
      setRung(3)
      setLog((l) => [...l, { ok: false, hints: rung, shown: true, topic: r.topic, mode: r.mode, question: q?.question?.text, answer: said(r) }])
      setAttempts((a) => [...a, attempt])
    } catch (e) {
      setErr(deskError(e, 'shown'))
    } finally {
      setBusy(false)
    }
  }
  /** Rungs 0 and 1 are the nudge and the worked step; rung 2 is "show me". */
  function openRung(i: number) {
    const attempt = q?.attempt_id
    if (!attempt || busy || res || confirmish) return
    if (i === 2) return void reveal()
    setErr(null)
    setRung(i + 1)
    setTexts((t) => ({ ...t, [i]: '…' }))
    loopHint(attempt, (i + 1) as 1 | 2)
      .then((h) => setTexts((t) => ({ ...t, [i]: h.text ?? 'There is no hint stored for this one.' })))
      .catch(() => setTexts((t) => ({ ...t, [i]: 'The hint didn’t load. Try the next rung, or ask again later.' })))
  }
  const last = log.length >= desk.n
  function next() {
    if (busy) return
    if (last) void finish(attempts)
    else void advance(attempts)
  }
  const retry = () => void (log.length && !q ? finish(attempts) : advance(attempts, desk.next_topic))

  const verdict = res
    ? shown
      ? 'Shown. It counts as one you gave up on.'
      : ok
        ? res.certified
          ? 'Right, and that proves this topic.'
          : retried
            ? 'Right on the second go.'
            : rung
              ? `Right, with ${rung === 1 ? 'a nudge' : 'a worked step'}.`
              : 'Right. First try, no hints.'
        : answerText
          ? `Not quite. It’s ${fmt === 'mcq' && right >= 0 ? options[right] : answerText}.`
          : 'Not quite.'
    : retrying
      ? 'Not this one. Try once more, or ask to be shown.'
      : null

  return {
    phase, q, qu, fmt, options, given, canCheck, choose, type, tried, retried, retrying, res, shown, ok, right, answerText, verdict,
    rung, texts, confirmish, busy, err, log, solo, last, position: Math.min(desk.n, log.length + (res ? 0 : 1)), total: desk.n,
    check, reveal, openRung, next, retry,
  }
}
