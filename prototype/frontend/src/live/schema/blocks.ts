/**
 * Board blocks: the Zod mirror of the server's designed blocks and templates (prototype/api/board/blocks.py, which
 * wins on any difference). The model picks a template, picks blocks from this closed set and fills their props
 * (enumerated variants, bounded text, ids); the server lays them out and sends the boxes (`ComposeLayout`); the
 * Board draws each block in its box. No block takes a coordinate, a colour or a size.
 *
 * `superRefine` runs the model-level rules R1-R11 with the rule id first in the message, as pydantic does, so the
 * shared fixtures (board/gen/fixtures/compose.*.json) can check both sides agree.
 */
import { z } from 'zod'

const obj = z.strictObject
export const BlockId = z.string().regex(/^[a-z][a-z0-9_]{0,15}$/)
/** Bounded text with no markup and no line breaks. */
const t = (n: number) => z.string().min(1).max(n).regex(/^[^<>\n]*$/)
export const Tone = z.enum(['neutral', 'accent', 'good', 'warn', 'bad', 'muted'])
export const Side = z.enum(['left', 'right'])
const int = (lo: number, hi: number) => z.number().int().min(lo).max(hi)

export const Node = obj({ type: z.literal('node'), id: BlockId, label: t(28), variant: z.enum(['plain', 'accent', 'muted', 'start', 'end', 'decision']).default('plain'), side: Side.nullish() })
export const Edge = obj({ type: z.literal('edge'), id: BlockId, from: BlockId, to: BlockId, variant: z.enum(['arrow', 'line', 'dashed']).default('arrow'), label: t(14).nullish() })
export const Label = obj({ type: z.literal('label'), id: BlockId, text: t(40), variant: z.enum(['title', 'caption', 'note']).default('caption'), near: BlockId.nullish(), side: Side.nullish() })
export const Badge = obj({ type: z.literal('badge'), id: BlockId, value: z.string().min(1).max(10).regex(/^[0-9+\-.,/%: ]+$/), unit: t(8).nullish(), tone: Tone.default('neutral'), near: BlockId })
export const Step = obj({ type: z.literal('step'), id: BlockId, text: t(40), state: z.enum(['todo', 'now', 'done']).default('todo'), side: Side.nullish() })
export const Cell = obj({ type: z.literal('cell'), id: BlockId, row: int(0, 5), col: int(0, 3), text: t(20), variant: z.enum(['head', 'body', 'key']).default('body') })
export const Bar = obj({ type: z.literal('bar'), id: BlockId, label: t(14), value: int(0, 100_000), tone: Tone.default('neutral') })
export const Axis = obj({ type: z.literal('axis'), id: BlockId, label: t(20) })
export const Tick = obj({ type: z.literal('tick'), id: BlockId, when: t(12), text: t(32), tone: Tone.default('neutral') })
export const Bracket = obj({ type: z.literal('bracket'), id: BlockId, over: z.array(BlockId).min(2).max(6), text: t(24) })
export const Highlight = obj({ type: z.literal('highlight'), id: BlockId, target: BlockId, tone: z.enum(['focus', 'good', 'warn']).default('focus') })
export const Callout = obj({ type: z.literal('callout'), id: BlockId, text: t(120), title: t(24).nullish(), tone: z.enum(['note', 'key', 'warn']).default('note'), side: Side.nullish() })
export const CodeLine = obj({ type: z.literal('code_line'), id: BlockId, code: z.string().min(1).max(56).regex(/^[^\n]*$/), lang: z.enum(['python', 'sql', 'c', 'java', 'javascript', 'pseudo']).default('pseudo'), state: z.enum(['plain', 'focus', 'dim']).default('plain') })
export const Term = obj({ type: z.literal('term'), id: BlockId, text: t(12), role: z.enum(['var', 'num', 'op', 'eq', 'result']).default('var'), sub: t(6).nullish() })

export const Block = z.discriminatedUnion('type', [Node, Edge, Label, Badge, Step, Cell, Bar, Axis, Tick, Bracket, Highlight, Callout, CodeLine, Term])
export type BlockT = z.infer<typeof Block>
export const Template = z.enum(['chain', 'tree', 'grid', 'axis', 'compare', 'stack'])
export type TemplateT = z.infer<typeof Template>

export const OVERLAYS = new Set(['edge', 'highlight', 'bracket'])
const DECOR = ['label', 'badge', 'highlight', 'bracket']
export const TEMPLATE_BLOCKS: Record<TemplateT, Set<string>> = {
  chain: new Set(['node', 'step', 'term', 'edge', ...DECOR]),
  tree: new Set(['node', 'edge', ...DECOR]),
  grid: new Set(['cell', ...DECOR]),
  axis: new Set(['axis', 'bar', 'tick', ...DECOR]),
  compare: new Set(['node', 'step', 'callout', ...DECOR]),
  stack: new Set(['step', 'code_line', 'callout', 'term', 'node', ...DECOR])
}
const CHAIN_ITEMS = new Set(['node', 'step', 'term'])
const STACK_ITEMS = new Set(['step', 'code_line', 'callout', 'label', 'term', 'node'])

const refsOf = (b: BlockT): string[] =>
  b.type === 'edge' ? [b.from, b.to] : b.type === 'bracket' ? b.over : b.type === 'highlight' ? [b.target] : (b.type === 'label' || b.type === 'badge') && b.near ? [b.near] : []

/** R1-R11 (blocks.py). Returns the first broken rule's message, rule id first, or null. */
export function ruleOf(template: TemplateT, blocks: BlockT[]): string | null {
  const ids = blocks.map((b) => b.id)
  if (new Set(ids).size !== ids.length) return 'R1: block ids must be unique'
  const by = new Map(blocks.map((b) => [b.id, b]))
  for (const b of blocks) {
    if (refsOf(b).some((r) => !by.has(r) || r === b.id)) return `R2: ${b.id} refers to a block that isn't here`
    if (!TEMPLATE_BLOCKS[template].has(b.type)) return `R3: ${template} has no ${b.type} block`
  }
  if (blocks.filter((b) => !OVERLAYS.has(b.type)).length > 12) return 'R4: at most 12 visible blocks'
  const edges = blocks.filter((b): b is z.infer<typeof Edge> => b.type === 'edge')
  if (edges.some((e) => !CHAIN_ITEMS.has(by.get(e.from)!.type) || !CHAIN_ITEMS.has(by.get(e.to)!.type))) return 'R11: edges join nodes, steps or terms'
  if (template === 'chain') {
    const items = blocks.filter((b) => CHAIN_ITEMS.has(b.type)).map((b) => b.id)
    if (items.length < 2 || items.length > 6) return 'R5: a chain has 2 to 6 items'
    if (edges.some((e) => Math.abs(items.indexOf(e.from) - items.indexOf(e.to)) !== 1)) return 'R5: chain edges join neighbours'
  } else if (template === 'tree') {
    const nodes = blocks.filter((b) => b.type === 'node').map((b) => b.id)
    if (nodes.length < 2 || nodes.length > 10) return 'R6: a tree has 2 to 10 nodes'
    const parent = new Map<string, string>()
    for (const e of edges) {
      if (parent.has(e.to)) return 'R6: a tree node has one parent'
      parent.set(e.to, e.from)
    }
    if (nodes.filter((n) => !parent.has(n)).length !== 1) return 'R6: a tree has exactly one root'
    for (const n of nodes) {
      const seen = new Set<string>()
      for (let cur = n; parent.has(cur); cur = parent.get(cur)!) {
        if (seen.has(cur)) return 'R6: a tree has no cycles'
        seen.add(cur)
      }
    }
  } else if (template === 'grid') {
    const cells = blocks.flatMap((b) => (b.type === 'cell' ? [`${b.row},${b.col}`] : []))
    if (!cells.length || new Set(cells).size !== cells.length) return 'R7: grid cells need unique row and column'
  } else if (template === 'axis') {
    const n = (k: string) => blocks.filter((b) => b.type === k).length
    const [bars, ticks] = [n('bar'), n('tick')]
    if (n('axis') !== 1 || (bars && ticks) || bars + ticks < 2 || bars + ticks > 8) return 'R8: one axis with 2 to 8 bars or 2 to 8 ticks'
  } else if (template === 'compare') {
    const sided = blocks.filter((b) => b.type === 'node' || b.type === 'step' || b.type === 'label' || b.type === 'callout') as { type: string; side?: string | null }[]
    if (sided.some((b) => b.side == null)) return 'R9: compare blocks need a side'
    for (const s of ['left', 'right']) if (sided.filter((b) => b.side === s && b.type !== 'label').length > 5) return 'R9: at most 5 items per side'
  } else if (template === 'stack') {
    const n = blocks.filter((b) => STACK_ITEMS.has(b.type) && !(b.type === 'label' && b.near)).length
    if (n < 1 || n > 7) return 'R10: a stack has 1 to 7 items'
  }
  return null
}

export const Compose = obj({ component: z.literal('compose'), template: Template, blocks: z.array(Block).min(1).max(16) }).superRefine((c, ctx) => {
  const broken = ruleOf(c.template, c.blocks)
  if (broken) ctx.addIssue({ code: 'custom', message: broken })
})
export type ComposeT = z.infer<typeof Compose>

/** Visible blocks (L3 counts these): every block but edges, highlights and brackets. */
export const visibleCount = (c: Pick<ComposeT, 'blocks'>) => c.blocks.filter((b) => !OVERLAYS.has(b.type)).length

/* ── the server's layout, sent with a compose draw: slot pixels, text pre-wrapped at 14 px ── */
const px = z.number().min(-1).max(2000)
export const LayoutBox = obj({
  id: BlockId, type: z.string().regex(/^[a-z_]{1,16}$/), x: px, y: px, w: px, h: px,
  lines: z.array(z.string().max(160)).max(12),
  when: z.string().max(12).optional(),
  bar: obj({ x: px, w: px, h: px, base: px, value: z.number() }).optional()
})
export const LayoutLink = z.union([
  obj({ id: BlockId, from: BlockId, to: BlockId, variant: z.enum(['arrow', 'line', 'dashed']), label: z.string().max(14).nullish() }),
  obj({ id: BlockId, highlight: BlockId, tone: z.enum(['focus', 'good', 'warn']) })
])
export const ComposeLayout = obj({ w: px, h: px, template: Template, boxes: z.array(LayoutBox).max(40), links: z.array(LayoutLink).max(32) })
export type ComposeLayoutT = z.infer<typeof ComposeLayout>
export type LayoutBoxT = z.infer<typeof LayoutBox>
