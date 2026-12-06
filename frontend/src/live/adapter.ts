/**
 * Backend scene → the Board's scene. The backend sends a lesson as beats of commands (board/schema.py); the Board plays
 * a `Scene` (src/scenes/types.ts) through its own loop and draws with its own components. This file is the only place
 * that knows both shapes:
 *
 * - component data: the backend's checked inputs become the frontend component's data, so the drawing, the walk-through
 *   and the "why" a wrong pick is wrong all come from the same numbers the server grades;
 * - targets: `example.node:8` becomes the part `n8`;
 * - answers: a tapped part or a picked number becomes the response the server grades (`option-<i>` or a number);
 * - lines: compiled text with focus offsets becomes the Board's `<f ref>` tags, so the pointer lands on the word;
 * - board state: layout, writes, zoom, cites and checkpoints, as a pure reducer the Board renders around the drawing.
 *
 * Framework-free and pure apart from `LiveLesson`, which collects beats as they arrive.
 */
import { componentOf } from '@/scenes/components'
import type { ComposeLayoutT, ComposeT } from './schema/blocks'
import type { Ask, Beat, Kind, Scene } from '@/scenes/types'
import type { BackendComponent, BeatName, Command, EventOf, LiveBeat, SayFocus, SceneFocus, Slot, Template, WriteKind, WriteStyle } from './types'

/* ── cards: the Board's card ids and the backend's skill ids ── */

export const SKILL_OF: Record<string, string> = {
  bst: 'bst_search_insert',
  metrics: 'fnd_aarrr_funnel',
  recursion: 'recursion_call_stack',
  sched: 'fcfs_sjf_srtf',
  sql: 'sql_select_where',
  priority: 'fnd_prioritising_rice',
  unit: 'fnd_ltv_cac_ratio',
  evalmodel: 'classification_metrics',
  linalg: 'x_matrix_multiplication',
  contrast: 'des_wcag_contrast_ratios'
}
/** How a card asks for its lesson in a turn: words the backend's lesson pick recognises (live.py KEYWORDS). */
export const TOPIC_OF: Record<string, string> = {
  bst: 'binary search tree insert',
  metrics: 'the AARRR funnel',
  recursion: 'recursion and the call stack',
  sched: 'shortest job first scheduling',
  sql: 'the SQL WHERE clause',
  priority: 'prioritising with a RICE score',
  unit: 'LTV and CAC',
  evalmodel: 'precision',
  linalg: 'matrix multiplication',
  contrast: 'WCAG contrast ratio'
}
export const CARD_OF: Record<string, string> = Object.fromEntries(Object.entries(SKILL_OF).map(([c, s]) => [s, c]))
export const cardOf = (skill: string) => CARD_OF[skill] ?? skill
export const skillOf = (card: string) => SKILL_OF[card] ?? card

/* ── component data ── */

export interface Front { kind: Kind; data: unknown; ask: Ask }

export function toFront(d: BackendComponent, prompt?: string): Front {
  const ask = (q: string, fallback: string, at?: number[]): Ask => ({ q, prompt: prompt ?? fallback, ...(at ? { at } : {}) })
  switch (d.component) {
    case 'tree':
      return { kind: 'tree', data: { keys: [...d.keys], insert: d.insert }, ask: ask('place', `Where does ${d.insert} go?`) }
    case 'funnel':
      return { kind: 'funnel', data: { stages: d.stages.map((s) => ({ label: s.label, n: s.count })) }, ask: ask('leak', 'Which step loses the largest share?') }
    case 'stack':
      return { kind: 'stack', data: { fn: d.function, args: [d.n] }, ask: ask('value', `What does ${d.function}(${d.n}) return?`) }
    case 'table': {
      const rows = d.rows.map((r) => [r.label, ...r.values])
      if (d.op === 'reach_impact_effort') {
        const [mul0, mul1, div] = d.columns
        return { kind: 'table', data: { name: 'ideas', cols: ['idea', ...d.columns], rows, score: { mul: [mul0, mul1], div } }, ask: ask('top', 'Which idea scores highest?') }
      }
      return { kind: 'table', data: { name: 'rows', cols: ['row', ...d.columns], rows, where: { col: d.columns[0], op: d.op === 'at_least' ? '>=' : '>', value: d.threshold ?? 0 } }, ask: ask('count', 'How many rows come back?') }
    }
    case 'equation': {
      const v = d.values
      if (d.formula === 'precision')
        return { kind: 'equation', data: { name: 'Precision', expr: 'tp / (tp + fp)', vars: { tp: v[0], fp: v[1] }, traps: [{ expr: 'tp / tp + fp', why: 'Brackets first. Divide by the whole of tp + fp.' }] }, ask: ask('value', 'What is the precision?') }
      return {
        kind: 'equation',
        data: { name: 'LTV ÷ CAC', expr: 'price * margin * months / cac', vars: { price: v[0], margin: v[1]! / 100, months: v[2], cac: v[3] }, traps: [{ expr: 'price * months / cac', why: 'That leaves out the margin. You only keep part of each payment.' }, { expr: 'price * margin / cac', why: 'That’s one month. A customer stays longer.' }] },
        ask: ask('value', 'What is LTV ÷ CAC?')
      }
    }
    case 'schedule':
      return { kind: 'schedule', data: { procs: d.processes.map((p) => ({ id: p.label, arrive: p.arrive, burst: p.burst })), policy: 'sjf' }, ask: ask('wait', 'What is the average wait?') }
    case 'matrix':
      return { kind: 'matrix', data: { a: d.a.map((r) => [...r]), b: d.b.map((r) => [...r]) }, ask: ask('cell', `What goes in row ${d.row + 1}, column ${d.column + 1}?`, [d.row, d.column]) }
    case 'contrast':
      return { kind: 'contrast', data: { fg: d.foreground, bg: d.background, size: d.size, sample: 'Your next class starts in 10 minutes' }, ask: ask('pass', 'Does this text meet WCAG AA contrast?') }
  }
}

const CHECKED = new Set(['tree', 'funnel', 'stack', 'table', 'equation', 'schedule', 'matrix', 'contrast'])

/** The Board's part ids for a backend target's part (`node:8`, `row:2`). Empty for the whole component. */
export function partsFor(kind: Kind, data: unknown, part?: string): string[] {
  if (!part) return []
  const [what, n] = part.split(':') as [string, string | undefined]
  switch (kind) {
    case 'tree':
      return what === 'node' ? [`n${n}`] : []
    case 'funnel':
      return what === 'stage' ? [`b${n}`] : []
    case 'stack':
      return what === 'frame' ? [`f${n}`] : []
    case 'table':
      return what === 'row' ? ((data as { cols: string[] }).cols ?? []).map((_, j) => `c${n}_${j}`) : []
    case 'equation':
      return what === 'input' ? [`v${n}`] : []
    case 'schedule':
      return what === 'job' ? [`p${n}`, `p${n}_1`, `p${n}_2`] : []
    case 'matrix': {
      const m = data as { a: number[][]; b: number[][] }
      const grid = (g: number[][], k: string) => g.flatMap((row, r) => row.map((_, c) => `${k}${r}_${c}`))
      return what === 'left' ? ['A', ...grid(m.a, 'a')] : what === 'right' ? ['B', ...grid(m.b, 'b')] : []
    }
    case 'contrast':
      return what === 'swatch' ? ['sw'] : []
    default:
      return []
  }
}

/** Splits `example.node:8` into the board element and the part inside it. */
export const splitTarget = (t: string) => {
  const i = t.indexOf('.')
  return i < 0 ? { id: t, part: undefined } : { id: t.slice(0, i), part: t.slice(i + 1) }
}

/** The smallest fraction within half a hundredth of a number the Board shows rounded (2.33 → 7/3), so the server's
 *  exact grading sees what the student meant. Whole numbers stay whole. */
export function asFraction(x: number): string {
  if (Number.isInteger(x)) return String(x)
  for (let q = 2; q <= 1000; q++) {
    const p = Math.round(x * q)
    if (Math.abs(p / q - x) <= 0.005 + 1e-9) return `${p}/${q}`
  }
  return String(x)
}

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9.%]+/g, ' ').trim()

/** What the server grades for a pick on the Board: the backend option it names, or the number. Null if it can't tell. */
export function responseFor(f: Front, data: unknown, ask: Ask, pick: string, options?: { id: string; label: string }[]): string | null {
  if (options?.length) {
    const label = componentOf<unknown>(f.kind).options(data as never, ask).find((o) => o.id === pick)?.label ?? pick
    const tries = [label, label.split('→').pop() ?? label, pick].map(norm)
    const hit = options.find((o) => tries.some((t) => t === norm(o.label))) ?? options.find((o) => tries.some((t) => t.startsWith(norm(o.label))))
    return hit?.id ?? null
  }
  if (pick.startsWith('v:')) {
    const n = Number(pick.slice(2))
    return Number.isFinite(n) ? asFraction(n) : null
  }
  return null
}

/* ── lines ── */

/** A compiled line (clean text + focus offsets) as the Board's tagged line: `<f ref="n8">word</f>`. */
export function tagLine(text: string, focus: { offset: number; target: string; action?: string }[], resolve: (target: string) => string | undefined): string {
  let out = ''
  let at = 0
  for (const f of [...focus].sort((a, b) => a.offset - b.offset)) {
    const ref = resolve(f.target)
    if (!ref || f.offset < at || f.offset >= text.length) continue
    const end = text.slice(f.offset).search(/[\s,.;:!?]/)
    const stop = end < 0 ? text.length : f.offset + Math.max(1, end)
    const verb = f.action && f.action !== 'point' ? ` do="${f.action}"` : ''
    out += `${text.slice(at, f.offset)}<f ref="${ref}"${verb}>${text.slice(f.offset, stop)}</f>`
    at = stop
  }
  return out + text.slice(at)
}
export const fromSceneFocus = (f: SceneFocus[] = []) => f.map((x) => ({ offset: x.offset, target: x.target, action: x.action }))
export const fromSayFocus = (f: SayFocus[] = []) => f.map((x) => ({ offset: x.char, target: x.ref, action: x.do }))

/* ── board state around the drawing ── */

export const SLOTS: Record<Template, Slot[]> = { single: ['main'], split: ['left', 'right'], stack: ['top', 'bottom'], grid2x2: ['a', 'b', 'c', 'd'] }

export interface BoardWrite { id: string; slot: Slot; kind: WriteKind; content: string; style: WriteStyle }
/** A composed figure (`compose` draw): its blocks and the server's layout, drawn in `slot` by scenes/blocks/Composed. */
export interface BoardFigure { id: string; slot: Slot; data: ComposeT; layout: ComposeLayoutT }
export interface LiveBoardState {
  template: Template
  /** Where the checked component is drawn, and whether a clear has taken it off. */
  drawSlot: Slot
  drawn: boolean
  writes: BoardWrite[]
  figures: BoardFigure[]
  zoom: { slot?: Slot; target?: string; scale: number; ms: number } | null
  cites: string[]
  checkpoints: string[]
  /** Marks on writes (by id) and on figure blocks (`fig.block`); marks on the checked drawing go to the drawing itself. */
  marked: string[]
}
export const emptyBoard = (): LiveBoardState => ({ template: 'single', drawSlot: 'main', drawn: false, writes: [], figures: [], zoom: null, cites: [], checkpoints: [], marked: [] })

/** One command applied to the board around the drawing. Pure. Say, ask, step, point and component marks are played by
 *  the Board's loop, not here. */
export function applyCommand(st: LiveBoardState, cmd: Command, componentId = 'example'): LiveBoardState {
  switch (cmd.command) {
    case 'board_layout': {
      const slots = SLOTS[cmd.template]
      const fit = (s: Slot) => (slots.includes(s) ? s : slots[0]!)
      return { ...st, template: cmd.template, drawSlot: fit(st.drawSlot), writes: st.writes.map((w) => ({ ...w, slot: fit(w.slot) })), figures: st.figures.map((f) => ({ ...f, slot: fit(f.slot) })) }
    }
    case 'board_clear': {
      const region = cmd.region ?? 'all'
      const keep = new Set(cmd.keep ?? [])
      const gone = (id: string, slot: Slot) => !keep.has(id) && (region === 'all' || region === slot)
      return { ...st, drawn: st.drawn && !gone(componentId, st.drawSlot), writes: st.writes.filter((w) => !gone(w.id, w.slot)), figures: st.figures.filter((f) => !gone(f.id, f.slot)), marked: [], zoom: null }
    }
    case 'board_write': {
      const slot = cmd.slot ?? (cmd.near === componentId ? st.drawSlot : st.writes.find((w) => w.id === cmd.near)?.slot) ?? st.drawSlot
      const w: BoardWrite = { id: cmd.id, slot, kind: cmd.kind ?? 'text', content: cmd.content, style: cmd.style ?? 'plain' }
      return { ...st, writes: [...st.writes.filter((x) => x.id !== cmd.id), w] }
    }
    case 'board_draw':
      /* A compose is drawn beside the checked drawing, never in its place: it needs the server's layout to be drawn. */
      if (cmd.data.component === 'compose') return cmd.layout ? { ...st, figures: [...st.figures.filter((f) => f.id !== cmd.id), { id: cmd.id, slot: cmd.slot, data: cmd.data, layout: cmd.layout }] } : st
      /* A topic's map (an explain lesson's diagram): the topic, then what it leads to, written on the board in its slot. */
      if ((cmd.data as { component: string }).component === 'diagram') {
        const d = cmd.data as unknown as { nodes: { id: string; label: string }[]; edges: [string, string, string?][] }
        const label = new Map(d.nodes.map((n) => [n.id, n.label]))
        const root = d.nodes[0]
        const links = d.edges.map(([a, b, rel]) => (a === root?.id ? `${rel ? rel[0]!.toUpperCase() + rel.slice(1) : 'Leads to'}: ${label.get(b) ?? b}` : `${label.get(a) ?? a} → ${label.get(b) ?? b}`))
        const add: BoardWrite[] = [
          ...(root ? [{ id: `${cmd.id}.node:${root.id}`, slot: cmd.slot, kind: 'callout' as const, content: root.label, style: 'plain' as const }] : []),
          ...(links.length ? [{ id: `${cmd.id}.links`, slot: cmd.slot, kind: 'list' as const, content: links.join('\n'), style: 'plain' as const }] : []),
        ]
        return { ...st, writes: [...st.writes.filter((w) => !add.some((x) => x.id === w.id)), ...add] }
      }
      return { ...st, drawSlot: cmd.slot, drawn: true }
    case 'board_variant':
      return { ...st, drawn: true }
    case 'board_mark': {
      const { id, part } = splitTarget(cmd.target)
      const hit = st.writes.some((w) => w.id === id) ? id : part && st.figures.some((f) => f.id === id && f.layout.boxes.some((x) => x.id === part)) ? cmd.target : null
      return hit ? { ...st, marked: [...new Set([...st.marked, hit])] } : st
    }
    case 'board_zoom':
      return { ...st, zoom: cmd.reset ? null : { slot: cmd.slot, target: cmd.target, scale: cmd.scale ?? 1.4, ms: cmd.ms ?? 150 } }
    case 'board_cite':
      return { ...st, cites: [...new Set([...st.cites, cmd.citation_id])] }
    case 'board_checkpoint':
      return { ...st, checkpoints: [...new Set([...st.checkpoints, cmd.name])] }
    default:
      return st
  }
}

/* ── a lesson as it arrives ── */

const STAND_IN = { keys: [1], insert: 2 }
const RULE_FALLBACK = (title: string) => `${title.replace(/[?.!]+$/, '')}: work it *step by step*.`
/** The rule's key terms in *stars* (the Board underlines them). A rule written without stars gets its longest word. */
function starred(rule: string) {
  if (/\*[^*]+\*/.test(rule)) return rule
  const words = rule.split(/\s+/)
  const long = [...words].sort((a, b) => b.replace(/\W/g, '').length - a.replace(/\W/g, '').length)[0] ?? ''
  const core = long.replace(/^\W+|\W+$/g, '')
  return core ? rule.replace(core, `*${core}*`) : rule
}

/** Collects a live lesson beat by beat and keeps one `Scene` up to date for the Board's loop. The scene object is made
 *  once, at beat 0, and filled in place as later beats arrive, so a lesson already playing sees them. */
export class LiveLesson {
  readonly sessionId: string
  readonly skillId: string
  readonly card: string
  readonly title: string
  readonly source: 'stock' | 'cache' | 'model' | 'explain'
  /** How many beats the lesson has; a later beat event may restate it (the model's lesson swapped in after beat 0). */
  total: number
  readonly beats: (LiveBeat | undefined)[] = []
  /** Spoken lines from `say` events, by the beat they belong to. */
  readonly said = new Map<number, { seq: number; text: string; focus: SayFocus[] }[]>()
  private readonly seqs = new Map<string, number>()
  /** Which backend beat each Board beat plays (same length as scene.beats). */
  beatOf: (number | undefined)[] = []
  scene: Scene | null = null
  front: Front | null = null
  variantFront: Front | null = null
  /** Backend beats whose board commands have been applied. */
  readonly applied = new Set<number>()
  /** Backend beats the server has graded (it grades each once, then moves on), and whether it has said it's done. */
  readonly graded = new Set<number>()
  ended = false
  /** Wakes anything waiting, e.g. after the server says the lesson is done. */
  end() {
    this.ended = true
    this.waiters.splice(0).forEach((w) => w())
  }
  private waiters: (() => void)[] = []

  constructor(start: EventOf<'scene_start'>) {
    this.sessionId = start.session_id
    this.skillId = start.skill_id
    this.card = cardOf(start.skill_id)
    this.title = start.title
    this.source = start.source
    this.total = start.beats
  }

  get complete() {
    return this.total > 0 && this.beats.filter(Boolean).length >= this.total
  }
  indexOf(name: BeatName) {
    return this.beats.findIndex((b) => b?.name === name)
  }
  beatNamed(name: BeatName) {
    return this.beats.find((b) => b?.name === name)
  }

  add(index: number, beat: LiveBeat, total?: number) {
    if (total !== undefined && total > 0) {
      this.total = total
      this.beats.length = Math.min(this.beats.length, total)
    }
    this.beats[index] = beat
    this.rebuild()
  }
  /** A spoken line. Lines of a beat's `board_say` are kept only for their seq (the voice lane's audio key); a line the
   *  server tags with a beat that no `board_say` holds is taught as part of that beat. Chat-reply lines (no beat) stay
   *  out of the lesson. */
  addSay(e: EventOf<'say'>) {
    this.seqs.set(e.text, e.seq)
    if (e.beat === undefined) return
    if ((this.beats[e.beat]?.commands ?? []).some((c) => c.command === 'board_say' && c.text.includes(e.text))) return
    const list = this.said.get(e.beat) ?? []
    if (!list.some((x) => x.seq === e.seq)) list.push({ seq: e.seq, text: e.text, focus: e.focus })
    this.said.set(e.beat, list)
    this.rebuild()
  }
  /** The seq of a spoken line, for the voice lane to find its audio (a board line may be spoken in pieces). */
  seqOf(text: string) {
    return this.seqs.get(text) ?? [...this.seqs].find(([t]) => text.startsWith(t))?.[1]
  }

  /** Resolves when `name` has arrived (or the lesson is complete), false after `ms`. */
  /** The server paces a lesson: it sends beats up to the next one that asks, then waits for the answer. `next-ask`
   *  waits for the teaching up to the student's next question after the placement check. */
  waitFor(name: BeatName | 'all' | 'next-ask', ms = 4000): Promise<boolean> {
    const asksLater = () => this.beats.some((b, i) => i > 0 && b?.commands.some((c) => c.command === 'board_ask'))
    const has = () => this.ended || this.complete || (name === 'all' ? false : name === 'next-ask' ? asksLater() : this.indexOf(name) >= 0)
    if (has()) return Promise.resolve(true)
    return new Promise((ok) => {
      const t = setTimeout(() => ok(has()), ms)
      const check = () => {
        if (!has()) return this.waiters.push(check)
        clearTimeout(t)
        ok(true)
      }
      this.waiters.push(check)
    })
  }

  /** An explain lesson: designed blocks and talk, no checked drawing, so nothing is asked or graded. */
  get explain() {
    return !!this.beats[0] && !this.checkedDraw(this.beats[0])
  }
  /** A drawing the Board can check (toFront knows it). Anything else (a compose, a topic's diagram) makes an explain lesson. */
  private checkedDraw(b: LiveBeat) {
    return b.commands.find((c): c is Extract<Command, { command: 'board_draw' }> & { data: BackendComponent } => c.command === 'board_draw' && CHECKED.has(c.data.component))
  }
  /** Whether `fig.block` names a block of a composed figure this lesson draws. */
  hasBlock(target: string) {
    const { id, part } = splitTarget(target)
    return !!part && this.beats.some((b) => b?.commands.some((c) => c.command === 'board_draw' && c.id === id && c.data.component === 'compose' && c.data.blocks.some((k) => k.id === part)))
  }

  /** The Board's part ids for a backend target, on the current data. A block of a composed figure is its own ref. */
  resolve(target: string, variant = false): string[] {
    if (this.hasBlock(target)) return [target]
    const f = variant && this.variantFront ? this.variantFront : this.front
    if (!f) return []
    return partsFor(f.kind, f.data, splitTarget(target).part)
  }

  private lines(i: number): string[] {
    const b = this.beats[i]
    const variant = b?.name === 'transfer'
    const res = (t: string) => this.resolve(t, variant)[0]
    const fromCmds = (b?.commands ?? []).flatMap((c) => (c.command === 'board_say' ? [tagLine(c.text, fromSceneFocus(c.focus), res)] : []))
    const fromEvents = (this.said.get(i) ?? []).map((x) => tagLine(x.text, fromSayFocus(x.focus), res))
    return [...fromCmds, ...fromEvents]
  }
  private marksOf(i: number): string[] {
    const b = this.beats[i]
    return (b?.commands ?? []).flatMap((c) => (c.command === 'board_mark' || c.command === 'board_point' ? this.resolve(c.target) : []))
  }

  private rebuild() {
    const p = this.beats[0]
    if (!p) return
    if (this.explain) return this.rebuildExplain()
    /* The checked drawing; a compose (P1 blocks) is drawn beside it, never graded. */
    const draw = this.checkedDraw(p)!
    const ask = p!.commands.find((c): c is Extract<Command, { command: 'board_ask' }> => c.command === 'board_ask')
    if (!this.front) this.front = toFront(draw.data, ask?.prompt)
    const f = this.front
    const comp = componentOf<unknown>(f.kind)
    const all = comp.parts(f.data as never).filter((x) => !x.secret && x.t !== 'slot').map((x) => x.id)
    const at = (n: BeatName) => this.indexOf(n)

    const beats: Beat[] = []
    const of: (number | undefined)[] = []
    const push = (b: Beat, i: number | undefined) => (beats.push(b), of.push(i !== undefined && i >= 0 ? i : undefined))
    const why = at('why')
    const opener = (why >= 0 ? this.lines(why) : [])[0] ?? this.lines(0)[0] ?? `${this.title.replace(/[?.!]+$/, '')}. One idea, then you try it.`
    push({ say: opener }, why >= 0 ? why : undefined)
    push({ say: this.lines(0)[1] ?? 'Here it is, a part at a time.', draw: all }, 0)
    for (const n of ['build', 'rule'] as const) {
      const i = at(n)
      if (i < 0) continue
      const ls = this.lines(i)
      const marks = this.marksOf(i)
      if (!ls.length) push({ say: n === 'rule' ? `The rule: ${this.rule().replace(/\*/g, '')}` : 'Watch the drawing as I go.', mark: marks }, i)
      ls.forEach((say, k) => push({ say, ...(k === 0 && marks.length ? { mark: marks } : {}) }, i))
    }
    if (beats.length < 3) push({ say: `The rule: ${this.rule().replace(/\*/g, '')}` }, undefined)
    const turn = at('your_turn')
    push({ say: (turn >= 0 ? this.lines(turn)[0] : undefined) ?? 'Your turn.', ask: f.ask }, turn >= 0 ? turn : undefined)

    const ti = at('transfer')
    const t = ti >= 0 ? this.beats[ti] : undefined
    const vcmd = t?.commands.find((c): c is Extract<Command, { command: 'board_variant' }> => c.command === 'board_variant')
    const vask = t?.commands.find((c): c is Extract<Command, { command: 'board_ask' }> => c.command === 'board_ask')
    if (vcmd && !this.variantFront) this.variantFront = toFront(vcmd.data, vask?.prompt)
    const v = this.variantFront
    const sb = at('say_back')
    const rule = this.rule()
    const terms = [...rule.matchAll(/\*([^*]+)\*/g)].map((m) => m[1]!.trim())
    const items = terms.slice(0, 5).map((term, k) => ({ id: `t${k}`, label: term, any: [term.toLowerCase(), ...term.toLowerCase().split(/\s+/).filter((w) => w.length > 3)].slice(0, 4) }))
    if (items.length < 2) items.push({ id: 'own', label: 'In your own words', any: rule.replace(/\*/g, '').toLowerCase().split(/\W+/).filter((w) => w.length > 3).slice(0, 4) })

    const next = {
      v: 1 as const,
      card: this.card,
      kind: f.kind,
      title: this.title,
      beats,
      rule,
      variant: v ? { data: v.data, ask: v.ask, say: (ti >= 0 ? this.lines(ti)[0] : undefined) ?? 'A new one, on your own.', title: v.ask.prompt } : { data: f.data, ask: f.ask, say: 'One more, on your own.' },
      sayBack: { prompt: (sb >= 0 ? this.lines(sb)[0] : undefined) ?? 'In one line, your own words: what’s the rule?', checklist: items }
    }
    if (!this.scene) this.scene = { ...next, data: f.data }
    else Object.assign(this.scene, next)
    this.beatOf = of
    const ws = this.waiters.splice(0)
    ws.forEach((w) => w())
  }

  /** An explain lesson plays its beats' lines in order, each with the marks its beat makes. The Scene contract wants a
   *  checked kind, so a stand-in fills it; the Board never draws, asks or grades it (`explain`). */
  private rebuildExplain() {
    const beats: Beat[] = []
    const of: (number | undefined)[] = []
    this.beats.forEach((b, i) => {
      if (!b) return
      const marks = this.marksOf(i)
      const ls = this.lines(i)
      if (!ls.length) ls.push('Watch the board as I go.')
      ls.forEach((say, k) => (beats.push({ say, ...(k === 0 && marks.length ? { mark: marks } : {}) }), of.push(i)))
    })
    const ask: Ask = { q: 'place', prompt: '' }
    const next = { v: 1 as const, card: this.card, kind: 'tree' as const, title: this.title, beats, rule: this.rule(), variant: { data: STAND_IN, ask, say: '' }, sayBack: { prompt: '', checklist: [] } }
    if (!this.scene) this.scene = { ...next, data: STAND_IN }
    else Object.assign(this.scene, next)
    this.beatOf = of
    this.waiters.splice(0).forEach((w) => w())
  }

  /** The rule the backend wrote on the board (a `board_write` styled as the rule). */
  rule() {
    for (const b of this.beats) for (const c of b?.commands ?? []) if (c.command === 'board_write' && c.style === 'rule') return starred(c.content)
    return RULE_FALLBACK(this.title)
  }

  /** The ask the backend compiled for a beat, with its options. */
  askOf(i: number) {
    return this.beats[i]?.commands.find((c): c is Extract<Command, { command: 'board_ask' }> => c.command === 'board_ask')
  }
}
