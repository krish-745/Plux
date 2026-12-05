/**
 * Board blocks and patterns (P1, product lead 5 Dec: "make the components more granular so that it can auto-use").
 * The model composes a visual from small designed blocks placed in a fixed pattern; code does all layout, spacing and
 * drawing (src/scenes/blocks/). Every field is bounded: enumerated variants, tones rather than colours, short texts,
 * capped counts, ids a focus tag can point at (`<compose id>.<block id>`). There is no free coordinate, size, colour,
 * style or block type, and nothing here is graded (graded asks stay on checked kinds).
 *
 * The backend's pydantic types (board/blocks.py, lane D) are the contract; this mirrors them and the shared fixtures
 * (board/gen/fixtures) pin the two to the same verdicts.
 */
import { z } from 'zod'

const obj = z.strictObject
const text = (max: number) => z.string().min(1).max(max)
const int = (min: number, max: number) => z.number().int().min(min).max(max)

export const BlockId = z.string().regex(/^[a-z][a-z0-9_]{0,15}$/)
/** Colour comes from tone only: the board's palette decides what each means. */
export const Tone = z.enum(['plain', 'accent', 'good', 'warn', 'muted'])
export const OPS = ['+', '−', '×', '÷', '=', '→'] as const

/* ── blocks ── */
export const Node = obj({ block: z.literal('node'), id: BlockId, label: text(24), tone: Tone.optional(), shape: z.enum(['round', 'box']).optional() })
export const StepB = obj({ block: z.literal('step'), id: BlockId, label: text(48), tone: Tone.optional() })
export const Badge = obj({ block: z.literal('badge'), id: BlockId, label: text(16), value: text(12), tone: Tone.optional() })
export const LabelB = obj({ block: z.literal('label'), id: BlockId, text: text(48), tone: Tone.optional() })
export const Cell = obj({ block: z.literal('cell'), id: BlockId, text: text(20), variant: z.enum(['head', 'plain', 'value']).optional(), tone: Tone.optional() })
export const Bar = obj({ block: z.literal('bar'), id: BlockId, label: text(16), value: int(-10_000, 10_000), tone: Tone.optional() })
export const PointB = obj({ block: z.literal('point'), id: BlockId, x: int(-10_000, 10_000), y: int(-10_000, 10_000), label: text(16).optional(), tone: Tone.optional() })
export const Band = obj({ block: z.literal('band'), id: BlockId, from: int(-10_000, 10_000), to: int(-10_000, 10_000), label: text(16), tone: Tone.optional() })
export const Bracket = obj({ block: z.literal('bracket'), id: BlockId, from: BlockId, to: BlockId, label: text(24) })
export const Callout = obj({ block: z.literal('callout'), id: BlockId, text: text(120), variant: z.enum(['note', 'rule', 'warn']).optional() })
export const CodeLine = obj({ block: z.literal('codeline'), id: BlockId, text: z.string().max(72), hl: z.boolean().optional(), indent: int(0, 4).optional() })
export const Term = obj({ block: z.literal('term'), id: BlockId, text: text(16), op: z.enum(OPS).optional(), tone: Tone.optional() })
export const Tick = obj({ block: z.literal('tick'), id: BlockId, at: text(12), text: text(40), tone: Tone.optional() })

export const ChainItem = z.discriminatedUnion('block', [Node, StepB, Badge])
export const TreeNode = Node.extend({ parent: BlockId.optional() })
export const StackItem = z.discriminatedUnion('block', [Callout, CodeLine, Term, Tick, LabelB, Badge, StepB])
const Side = obj({ title: text(24), tone: Tone.optional(), items: z.array(LabelB).min(1).max(5) })

/* ── patterns: where code puts the blocks ── */
export const Chain = obj({ pattern: z.literal('chain'), direction: z.enum(['across', 'down']).optional(), items: z.array(ChainItem).min(2).max(6), links: z.array(z.string().max(16)).optional(), brackets: z.array(Bracket).max(2).optional() })
export const TreeP = obj({ pattern: z.literal('tree'), nodes: z.array(TreeNode).min(2).max(10) })
export const GridP = obj({ pattern: z.literal('grid'), head: z.array(Cell).min(1).max(5), rows: z.array(z.array(Cell).min(1).max(5)).min(1).max(6), band: obj({ row: int(0, 5).optional(), col: int(0, 4).optional(), tone: Tone }).optional() })
export const Axis = obj({ pattern: z.literal('axis'), x: text(16), y: text(16), bars: z.array(Bar).min(2).max(8).optional(), points: z.array(PointB).min(2).max(12).optional(), join: z.boolean().optional(), band: Band.optional() })
export const CompareP = obj({ pattern: z.literal('compare'), left: Side, right: Side, verdict: Callout.optional() })
export const StackP = obj({ pattern: z.literal('stack'), items: z.array(StackItem).min(1).max(10) })

const ids = (spec: Pattern): string[] => {
  switch (spec.pattern) {
    case 'chain':
      return [...spec.items.map((b) => b.id), ...(spec.brackets ?? []).map((b) => b.id)]
    case 'tree':
      return spec.nodes.map((n) => n.id)
    case 'grid':
      return [...spec.head, ...spec.rows.flat()].map((c) => c.id)
    case 'axis':
      return [...(spec.bars ?? []), ...(spec.points ?? []), ...(spec.band ? [spec.band] : [])].map((b) => b.id)
    case 'compare':
      return [...spec.left.items, ...spec.right.items, ...(spec.verdict ? [spec.verdict] : [])].map((b) => b.id)
    case 'stack':
      return spec.items.map((b) => b.id)
  }
}

/** L3: what a student sees as separate things. Runs of code lines, equation terms or timeline ticks read as one. */
export function visibleCount(spec: Pattern): number {
  switch (spec.pattern) {
    case 'chain':
      return spec.items.length + (spec.brackets?.length ?? 0)
    case 'tree':
      return spec.nodes.length
    case 'grid':
      return spec.rows.length + 1
    case 'axis':
      return (spec.bars?.length ?? 0) + (spec.points?.length ?? 0) + (spec.band ? 1 : 0)
    case 'compare':
      return spec.left.items.length + spec.right.items.length + (spec.verdict ? 1 : 0)
    case 'stack': {
      let n = 0
      spec.items.forEach((b, i) => {
        const group = b.block === 'codeline' || b.block === 'term' || b.block === 'tick'
        if (!group || spec.items[i - 1]?.block !== b.block) n++
      })
      return n
    }
  }
}

export const Pattern = z
  .discriminatedUnion('pattern', [Chain, TreeP, GridP, Axis, CompareP, StackP])
  .superRefine((spec, ctx) => {
    const all = ids(spec)
    if (new Set(all).size !== all.length) ctx.addIssue({ code: 'custom', message: 'block ids must be unique' })
    if (visibleCount(spec) > 12) ctx.addIssue({ code: 'custom', message: 'L3: at most 12 visible elements' })
    if (spec.pattern === 'chain') {
      if (spec.links && spec.links.length !== spec.items.length - 1) ctx.addIssue({ code: 'custom', message: 'a chain has one link label per gap' })
      const at = (id: string) => spec.items.findIndex((b) => b.id === id)
      for (const b of spec.brackets ?? []) if (at(b.from) < 0 || at(b.to) < at(b.from)) ctx.addIssue({ code: 'custom', message: 'a bracket spans items of the chain, in order' })
    }
    if (spec.pattern === 'tree') {
      const roots = spec.nodes.filter((n) => !n.parent)
      const byId = new Map(spec.nodes.map((n) => [n.id, n]))
      if (roots.length !== 1) ctx.addIssue({ code: 'custom', message: 'a tree has exactly one root' })
      for (const n of spec.nodes) {
        if (n.parent && !byId.has(n.parent)) ctx.addIssue({ code: 'custom', message: `no parent "${n.parent}"` })
        let d = 0
        for (let p = n.parent; p && d < 12; p = byId.get(p)?.parent) d++
        if (d > 3) ctx.addIssue({ code: 'custom', message: 'a tree is at most 4 levels deep' })
        if (spec.nodes.filter((c) => c.parent === n.id).length > 3) ctx.addIssue({ code: 'custom', message: 'a node has at most 3 children' })
      }
    }
    if (spec.pattern === 'grid' && spec.rows.some((r) => r.length !== spec.head.length)) ctx.addIssue({ code: 'custom', message: 'every row has one cell per column' })
    if (spec.pattern === 'axis') {
      if (!!spec.bars === !!spec.points) ctx.addIssue({ code: 'custom', message: 'an axis shows bars or points, not both' })
      if (spec.band && spec.band.to <= spec.band.from) ctx.addIssue({ code: 'custom', message: 'a band runs from low to high' })
    }
  })
export type Pattern = z.infer<typeof Chain> | z.infer<typeof TreeP> | z.infer<typeof GridP> | z.infer<typeof Axis> | z.infer<typeof CompareP> | z.infer<typeof StackP>
export type Block = z.infer<typeof Node> | z.infer<typeof StepB> | z.infer<typeof Badge> | z.infer<typeof LabelB> | z.infer<typeof Cell> | z.infer<typeof Bar> | z.infer<typeof PointB> | z.infer<typeof Band> | z.infer<typeof Bracket> | z.infer<typeof Callout> | z.infer<typeof CodeLine> | z.infer<typeof Term> | z.infer<typeof Tick>
export type ToneT = z.infer<typeof Tone>
export const blockIds = ids
