/**
 * Zod schemas for every Board command (prototype/api/board/schema.py, plus the gen registry's draw data and the P1
 * compose kind), and the parse step every command goes through on arrival. Two shapes:
 * - draft: exactly what the backend's pydantic model accepts from the model (the parity fixtures test this one);
 * - wire: a compiled command as the server sends it, which may add the fields its compiler fills in (focus offsets,
 *   say seqs, an ask's prompt and options, a compose's layout). Anything else extra fails.
 */
import { z } from 'zod'
import { ComposeLayout } from './blocks'
import { GenComponent } from './components'
import type { Command, LiveBeat, ServerEvent } from '../types'

const obj = z.strictObject
export const Id = z.string().regex(/^[a-z][a-z0-9_-]{0,63}$/)
export const Target = z.string().regex(/^[a-z][a-z0-9_.:-]{0,95}$/)
export const Text = z.string().min(1).max(280)
export const Slot = z.enum(['main', 'left', 'right', 'top', 'bottom', 'a', 'b', 'c', 'd'])
export const BeatName = z.enum(['placement', 'why', 'build', 'rule', 'your_turn', 'feedback', 'transfer', 'say_back'])

export const Layout = obj({ command: z.literal('board_layout'), template: z.enum(['single', 'split', 'stack', 'grid2x2']) })
export const Clear = obj({ command: z.literal('board_clear'), region: z.union([Slot, z.literal('all')]).optional(), keep: z.array(Id).max(12).optional() })
export const Write = obj({ command: z.literal('board_write'), id: Id, slot: Slot.nullish(), near: Id.nullish(), kind: z.enum(['text', 'math', 'code', 'list', 'callout', 'quote']).optional(), content: Text, style: z.enum(['plain', 'rule', 'muted']).optional() })
export const Draw = obj({ command: z.literal('board_draw'), id: Id, slot: Slot, data: GenComponent })
export const Step = obj({ command: z.literal('board_step'), component_id: Id, op: z.literal('insert'), value: z.number().int().min(-10_000).max(10_000) })
export const Mark = obj({ command: z.literal('board_mark'), target: Target, style: z.enum(['circle', 'underline', 'highlight', 'arrow']), from: Target.nullish() })
export const Point = obj({ command: z.literal('board_point'), target: Target, hold_ms: z.number().int().min(0).max(3000).optional() })
export const Zoom = obj({ command: z.literal('board_zoom'), target: Target.nullish(), slot: Slot.nullish(), reset: z.boolean().optional(), scale: z.number().min(1).max(3).optional(), ms: z.number().int().min(0).max(1000).optional() })
export const Say = obj({ command: z.literal('board_say'), text: Text })
export const AskC = obj({ command: z.literal('board_ask'), component_id: Id, ask: z.enum(['choose', 'fill', 'tap', 'type']) })
export const Variant = obj({ command: z.literal('board_variant'), component_id: Id, data: GenComponent })
export const Cite = obj({ command: z.literal('board_cite'), citation_id: Target })
export const Checkpoint = obj({ command: z.literal('board_checkpoint'), name: Id })

export const DraftCommand = z.discriminatedUnion('command', [Layout, Clear, Write, Draw, Step, Mark, Point, Zoom, Say, AskC, Variant, Cite, Checkpoint])
export const DraftBeat = obj({ name: BeatName, commands: z.array(DraftCommand).min(1).max(16) })
export const DraftScene = obj({ v: z.literal(1), skill_id: Id, title: Text, beats: z.array(DraftBeat).min(3).max(8) })

/* ── the wire: compiled additions ── */
const SceneFocus = obj({ target: z.string().max(96), action: z.enum(['point', 'circle', 'zoom', 'underline']), offset: z.number().int().min(0) })
/** A compose draw carries the server's layout: the box each block is drawn in. */
const laid = { layout: ComposeLayout.optional() }
const focus = { focus: z.array(SceneFocus).max(8).optional() }
export const WireCommand = z.discriminatedUnion('command', [
  Layout, Clear, Write.extend(focus), Draw.extend(laid), Step, Mark, Point, Zoom,
  Say.extend({ ...focus, say_seq: z.array(z.number().int()).max(8).optional() }),
  AskC.extend({ prompt: z.string().max(280).optional(), options: z.array(obj({ id: z.string().max(32), label: z.string().max(64) })).max(12).optional() }),
  Variant.extend(laid), Cite, Checkpoint
])
export type WireCommandT = z.infer<typeof WireCommand>

/** What the client keeps of a beat: the commands that parsed. Each one that didn't is dropped and reported. */
export interface Dropped { at: string; command: string; issue: string }
const dropped: Dropped[] = []
export const droppedLog = () => dropped as readonly Dropped[]

export function parseCommand(raw: unknown, at = 'command'): WireCommandT | null {
  const r = WireCommand.safeParse(raw)
  if (r.success) return r.data
  const name = typeof raw === 'object' && raw && 'command' in raw ? String((raw as { command: unknown }).command) : '?'
  const issue = r.error.issues.map((i) => `${i.path.join('.') || '(root)'}: ${i.message}`).slice(0, 3).join('; ')
  dropped.push({ at, command: name, issue })
  if (dropped.length > 100) dropped.shift()
  if (typeof console !== 'undefined') console.warn(`[board] dropped ${name} at ${at}: ${issue}`)
  return null
}

/** A beat as it arrives: its name must be known; its commands are parsed one by one and the bad ones dropped. */
export function parseBeat(raw: unknown, at = 'beat'): { name: z.infer<typeof BeatName>; commands: WireCommandT[] } | null {
  const b = raw as { name?: unknown; commands?: unknown }
  const name = BeatName.safeParse(b?.name)
  if (!name.success || !Array.isArray(b.commands)) {
    dropped.push({ at, command: 'beat', issue: 'a beat needs a known name and a command list' })
    return null
  }
  return { name: name.data, commands: b.commands.map((c, i) => parseCommand(c, `${at}.${i}`)).filter((c): c is WireCommandT => c !== null) }
}

/** An event as it arrives on the channel: a `beat` keeps only the commands that parse (its name must be known), a
 *  `command` preview that fails is dropped whole. Every other event passes through. */
export function checked(e: ServerEvent): ServerEvent | null {
  if (e.type === 'beat') {
    const b = parseBeat(e.beat, `beat ${e.index}`)
    return b ? { ...e, beat: b as unknown as LiveBeat } : null
  }
  if (e.type === 'command') {
    const c = parseCommand(e.command, `beat ${e.beat}.${e.index}`)
    return c ? { ...e, command: c as unknown as Command } : null
  }
  return e
}
