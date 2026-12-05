/**
 * Zod mirrors of the backend's checked component data (prototype/api/board/components.py) and the gen registry
 * (board/gen/catalog.py). The backend defines these (pydantic, `ClosedModel`: strict, no extra keys); this file follows.
 * Strict means: an int field takes only whole numbers, a string field only strings, and an unknown key fails.
 */
import { z } from 'zod'
import { Compose } from './blocks'

const int = (min: number, max: number) => z.number().int().min(min).max(max)
export const Num = int(-10_000, 10_000)
export const Positive = int(1, 10_000)
export const Label = z.string().min(1).max(48)
export const Short = z.string().min(1).max(48)
export const LineText = z.string().min(1).max(72)
const Color = z.string().regex(/^#[0-9a-fA-F]{6}$/)
const Pair = z.tuple([Num, Num])
const obj = z.strictObject

/* ── the 8 built kinds ── */
export const Tree = obj({ component: z.literal('tree'), keys: z.array(Num).min(1).max(10), insert: Num })
export const Funnel = obj({ component: z.literal('funnel'), stages: z.array(obj({ label: Label, count: Positive })).min(3).max(8) })
export const Stack = obj({ component: z.literal('stack'), function: z.enum(['factorial', 'sum']), n: int(2, 10) })
export const Table = obj({
  component: z.literal('table'),
  columns: z.array(Label).min(1).max(4),
  rows: z.array(obj({ label: Label, values: z.array(Num).min(1).max(4) })).min(2).max(8),
  op: z.enum(['at_least', 'greater_than', 'reach_impact_effort']),
  threshold: Num.optional()
})
export const Equation = obj({ component: z.literal('equation'), formula: z.enum(['ltv_cac', 'precision']), values: z.array(Num).min(2).max(4) })
export const Schedule = obj({ component: z.literal('schedule'), processes: z.array(obj({ label: Label, arrive: int(0, 100), burst: int(1, 100) })).min(2).max(8) })
export const Matrix = obj({ component: z.literal('matrix'), a: z.array(Pair).length(2), b: z.array(Pair).length(2), row: z.union([z.literal(0), z.literal(1)]), column: z.union([z.literal(0), z.literal(1)]) })
export const Contrast = obj({ component: z.literal('contrast'), foreground: Color, background: Color, size: z.enum(['body', 'large']) })
export const Built = z.discriminatedUnion('component', [Tree, Funnel, Stack, Table, Equation, Schedule, Matrix, Contrast])

/* ── the gen registry's new checked kinds ── */
const NodeName = z.string().regex(/^[A-Za-z0-9]{1,2}$/)
const Prob = z.string().regex(/^\d{1,2}\/\d{1,2}$/)
const Branch = obj({ label: Short, p: Prob })
export const Graph = obj({ component: z.literal('graph'), nodes: z.array(NodeName).min(3).max(8), edges: z.array(z.array(NodeName).length(2)).min(2).max(12), start: NodeName, order: z.enum(['bfs', 'dfs']), visit: int(2, 8) })
export const Sort = obj({ component: z.literal('sort'), algo: z.enum(['bubble', 'insertion']), nums: z.array(Num).min(4).max(7), after_pass: int(1, 6), position: int(1, 7) })
export const ProbTree = obj({ component: z.literal('probtree'), first: z.array(Branch).min(2).max(3), second: z.array(z.array(Branch)).min(2).max(3), path: z.array(int(0, 2)).length(2) })
export const Confusion = obj({ component: z.literal('confusion'), positive: Short, tp: int(0, 10_000), fp: int(0, 10_000), fn: int(0, 10_000), tn: int(0, 10_000), metric: z.enum(['precision', 'recall', 'accuracy']) })
export const Timeline = obj({ component: z.literal('timeline'), events: z.array(obj({ label: Short, year: int(-3000, 2100) })).min(3).max(8), question: z.enum(['earliest', 'latest', 'gap']), pair: z.array(int(0, 7)).max(2).optional() })
export const Flow = obj({ component: z.literal('flow'), input_label: Short, input_value: Num, checks: z.array(obj({ op: z.enum(['>', '>=', '<', '<=']), value: Num, then: Short })).min(1).max(4), otherwise: Short })
export const Loop = obj({ component: z.literal('loop'), acc: Num, start: int(0, 20), stop: int(1, 21), step: int(1, 5), op: z.enum(['+', '*']), term: z.enum(['i', 'i*i', '2*i']), only: z.enum(['all', 'even', 'odd']).optional() })
export const Chart = obj({ component: z.literal('chart'), title: Short, points: z.array(obj({ label: Short, v: Num })).min(3).max(8), question: z.enum(['biggest_rise', 'average']) })
export const Compound = obj({ component: z.literal('compound'), principal: Positive, rate_percent: int(1, 30), years: int(1, 10) })
export const Market = obj({ component: z.literal('market'), demand_a: Positive, demand_b: Positive, supply_c: Num, supply_d: Positive })

/* ── the gen registry's explain kinds (never graded) ── */
export const Diagram = obj({ component: z.literal('diagram'), nodes: z.array(obj({ id: z.string().regex(/^[a-z][a-z0-9_]{0,15}$/), label: Short })).min(2).max(8), edges: z.array(z.array(Short).min(2).max(3)).max(12) })
export const Compare = obj({ component: z.literal('compare'), left: Short, right: Short, rows: z.array(z.tuple([LineText, LineText])).min(1).max(6) })
export const Steps = obj({ component: z.literal('steps'), items: z.array(LineText).min(2).max(7) })
export const Code = obj({ component: z.literal('code'), language: z.enum(['python', 'sql', 'c', 'java', 'javascript', 'pseudo']), lines: z.array(z.string().max(72)).min(1).max(12), highlight: z.array(int(1, 12)).max(4).optional() })
export const Plot = obj({ component: z.literal('plot'), x_label: Short, y_label: Short, points: z.array(Pair).min(2).max(12) })
export const Grid = obj({ component: z.literal('grid'), columns: z.array(Short).min(2).max(4), rows: z.array(z.array(Short)).min(1).max(6) })

export const GenComponent = z.discriminatedUnion('component', [
  Tree, Funnel, Stack, Table, Equation, Schedule, Matrix, Contrast,
  Graph, Sort, ProbTree, Confusion, Timeline, Flow, Loop, Chart, Compound, Market,
  Diagram, Compare, Steps, Code, Plot, Grid,
  /* P1: a visual composed from designed blocks in a fixed template (blocks.ts). Never graded; the server lays it out. */
  Compose
])
export type GenComponentT = z.infer<typeof GenComponent>
