/**
 * The mock server: when the backend is down, it answers the live channel with the same events, replaying a recorded
 * stock lesson, so the Board always works. It compiles scripts the way the backend's runtime does (clean text plus
 * focus offsets, asks with their computed prompt and `option-<i>` choices) and grades with the mirror of the backend's
 * exercise code. No network, no model. Captions only: it never sends audio.
 */
import { exercise, grade, type Exercise } from './exercise'
import { MOCK_EXPLAIN, MOCK_SCRIPTS, MOCK_TOPICS, type Script } from './mockLessons'
import type { BackendComponent, ClientMsg, Command, LiveBeat, SceneFocus, ServerEvent } from './types'

const FOCUS = /<f ref="([a-z][a-z0-9_.:-]{0,95})"(?: do="(circle|zoom|underline)")?>([^<>]+)<\/f>/g

export function compileText(text: string): { text: string; focus: SceneFocus[] } {
  let clean = ''
  let end = 0
  const focus: SceneFocus[] = []
  for (const m of text.matchAll(FOCUS)) {
    clean += text.slice(end, m.index)
    focus.push({ target: m[1]!, action: (m[2] as SceneFocus['action']) ?? 'point', offset: clean.length })
    clean += m[3]
    end = m.index! + m[0].length
  }
  return { text: clean + text.slice(end), focus }
}

export interface Compiled { skill_id: string; title: string; beats: LiveBeat[]; checks: (Exercise | null)[] }

/** The backend's compile step, for the commands the mock needs: text, asks, variants and steps. */
export function compile(s: Script): Compiled {
  const comps = new Map<string, BackendComponent>()
  const checks: (Exercise | null)[] = []
  const beats = s.beats.map((b) => {
    let check: Exercise | null = null
    const commands = b.commands.map((raw) => {
      const c = { ...raw } as Record<string, unknown>
      if (c.command === 'board_say' || c.command === 'board_write') {
        const key = c.command === 'board_say' ? 'text' : 'content'
        const out = compileText(String(c[key]))
        c[key] = out.text
        c.focus = out.focus
      } else if (c.command === 'board_draw' || c.command === 'board_variant') {
        comps.set(String(c.id ?? c.component_id), c.data as BackendComponent)
      } else if (c.command === 'board_step') {
        const d = comps.get(String(c.component_id))
        if (d?.component === 'tree') comps.set(String(c.component_id), { ...d, keys: [...d.keys, Number(c.value)] })
      } else if (c.command === 'board_ask') {
        const ex = exercise(comps.get(String(c.component_id))!)
        check = ex
        c.prompt = ex.prompt
        if (ex.choices.length) c.options = ex.choices.map((label, i) => ({ id: `option-${i}`, label }))
      }
      return c as unknown as Command
    })
    checks.push(check)
    return { name: b.name, commands } as LiveBeat
  })
  return { skill_id: s.skill_id, title: s.title, beats, checks }
}

export const MOCK_LESSONS = new Map([...MOCK_SCRIPTS, ...MOCK_EXPLAIN].map((s) => [s.skill_id, compile(s)]))

export function pickSkill(text: string, fallback = 'bst_search_insert') {
  const direct = MOCK_LESSONS.has(text) ? text : undefined
  return direct ?? MOCK_TOPICS.find(([re]) => re.test(text))?.[1] ?? fallback
}

const words = (t: string) => t.match(/\S+\s*/g) ?? [t]

/** Plays one turn or one answer as timed events. `emit` gets them in order; `stop()` cancels what's left. */
export class MockServer {
  private timers: ReturnType<typeof setTimeout>[] = []
  private sessions = new Map<string, Compiled>()
  private seq = 0
  private n = 0
  constructor(private emit: (e: ServerEvent) => void, private speed = 1) {}

  hello() {
    this.emit({ type: 'speech', up: false })
  }

  stop() {
    this.timers.forEach(clearTimeout)
    this.timers = []
  }

  private at(ms: number, e: ServerEvent) {
    this.timers.push(setTimeout(() => this.emit(e), ms / this.speed))
  }

  send(msg: ClientMsg & { skill_id?: string }) {
    if (msg.type === 'turn') return this.turn(msg.text, msg.conversation_id, msg.skill_id)
    if (msg.type === 'answer') return this.answer(msg.session_id, msg.beat, String(msg.response))
  }

  private turn(text: string, conversation: string | null, skill?: string) {
    const turn_id = `mock-${++this.n}`
    const lesson = MOCK_LESSONS.get(pickSkill(skill ?? text))!
    const session_id = `mock${this.n.toString(16).padStart(28, '0')}`
    this.sessions.set(session_id, lesson)
    const t0 = 0
    this.at(t0, { turn_id, type: 'turn_start', conversation_id: conversation ?? `mock-conv-${this.n}` })
    this.at(60, { turn_id, type: 'tool', name: 'find_skill', args: { query: text.slice(0, 60) }, result_summary: lesson.skill_id })
    const asks = lesson.checks.some(Boolean)
    const reply = `Let’s do this on the board: ${lesson.title.replace(/\?$/, '')}. ${asks ? 'One question first, then I’ll draw it.' : 'I’ll draw it as I go.'}`
    let ms = 120
    for (const w of words(reply)) this.at((ms += 24), { turn_id, type: 'text_delta', text: w })
    this.at(160, { turn_id, type: 'tool', name: 'open_lesson', args: { skill_id: lesson.skill_id }, result_summary: asks ? 'stock lesson, every answer checked' : 'explain lesson, built by code' })
    this.at(220, { turn_id, type: 'scene_start', session_id, skill_id: lesson.skill_id, title: lesson.title, source: asks ? 'stock' : 'explain', beats: lesson.beats.length })
    lesson.beats.forEach((beat, index) => {
      const when = 260 + index * 220
      this.at(when, { turn_id, type: 'beat', session_id, index, beat })
      for (const c of beat.commands) if (c.command === 'board_say') this.at(when + 5, { turn_id, type: 'say', seq: ++this.seq, text: c.text, beat: index, focus: (c.focus ?? []).map((f) => ({ ref: f.target, do: f.action, char: f.offset })) })
    })
    const end = 300 + lesson.beats.length * 220
    this.at(end, { turn_id, type: 'turn_end', latency: { first_text_ms: 144, first_beat_ms: 260, first_audio_ms: null, total_ms: end } })
  }

  private answer(session_id: string, beat: number, response: string) {
    const lesson = this.sessions.get(session_id)
    const turn_id = `mock-${++this.n}`
    /* The Board may re-ask a graded beat's question (a retry after a walk-through): grade it against the nearest
       earlier check, as the server would against its open check. */
    let i = beat
    while (i > 0 && !lesson?.checks[i]) i--
    const check = lesson?.checks[i]
    if (!lesson || !check) return this.at(40, { turn_id, type: 'error', code: 'no_check', message: 'This beat has no open question' })
    const correct = grade(check, response)
    this.at(120, { turn_id, type: 'graded', session_id, beat, correct, answer: correct ? response : undefined })
  }
}
