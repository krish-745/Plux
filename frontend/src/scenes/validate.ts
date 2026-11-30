/**
 * Every scene passes here before anything is drawn (BRD-11, BRD-12). Schema first, then the facts, in code:
 * the component checks its data, works out each answer, and a scene whose stated answer disagrees is rejected.
 */
import { lintFocus } from './focus'
import { componentOf } from './components'
import { KINDS, type Ask, type Kind, type Scene } from './types'

export type Checked = { ok: true; scene: Scene } | { ok: false; errors: string[] }

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const str = (v: unknown, max: number) => typeof v === 'string' && v.trim().length > 0 && v.length <= max

function checkAsk(kind: Kind, data: unknown, ask: unknown, where: string): string[] {
  if (!isObj(ask) || !str(ask.q, 20) || !str(ask.prompt, 160)) return [`${where}: an ask needs a question and a prompt`]
  const c = componentOf<unknown>(kind)
  const a = ask as unknown as Ask
  if (!c.questions.includes(a.q)) return [`${where}: a ${c.name.toLowerCase()} can’t answer "${a.q}"`]
  const errs = c.askErrors(data as never, a).map((e) => `${where}: ${e}`)
  if (errs.length) return errs
  const options = c.options(data as never, a)
  const right = c.answer(data as never, a)
  if (options.length < 2) return [`${where}: fewer than two choices`]
  if (!options.some((o) => o.id === right)) return [`${where}: the right answer isn’t among the choices`]
  const points = c.points?.(data as never, a)
  if (points) {
    const ids = new Set(c.parts(data as never).filter((p) => !p.secret).map((p) => p.id))
    if (options.some((o) => !points[o.id]?.length || !points[o.id]!.every((id) => ids.has(id)))) return [`${where}: every choice needs a place on the drawing`]
  }
  if (a.claimed !== undefined && a.claimed !== right) return [`${where}: the scene says the answer is ${a.claimed}, but it works out to ${right}`]
  return []
}

export function validateScene(raw: unknown): Checked {
  if (!isObj(raw)) return { ok: false, errors: ['A scene is an object'] }
  const errors: string[] = []
  if (raw.v !== 1) errors.push('Unknown scene version')
  if (!KINDS.includes(raw.kind as Kind)) return { ok: false, errors: [...errors, `No component called "${String(raw.kind)}"`] }
  const kind = raw.kind as Kind
  const c = componentOf<unknown>(kind)
  if (!str(raw.card, 30) || !str(raw.title, 80) || !str(raw.rule, 200)) errors.push('A scene needs a card, a title and a rule')
  else if (String(raw.rule).replace(/\*/g, '').trim().split(/\s+/).length > 9) errors.push('The rule is one short chalk line: 9 words at most')
  else if (!/\*[^*]+\*/.test(String(raw.rule))) errors.push('The rule underlines its key terms: put them in *stars*')

  const dataErrs = c.check(raw.data)
  if (dataErrs.length) return { ok: false, errors: [...errors, ...dataErrs] }
  const all = c.parts(raw.data as never)
  const ids = new Set(all.map((p) => p.id))
  /* L6: an answer spot (a slot) gives the answer away as surely as a secret part. */
  const secret = new Set(all.filter((p) => p.secret || p.t === 'slot').map((p) => p.id))

  const beats = raw.beats
  if (!Array.isArray(beats) || beats.length < 3 || beats.length > 12) errors.push('A scene needs 3 to 12 beats')
  else {
    let asks = 0
    beats.forEach((b, i) => {
      if (!isObj(b) || !str(b.say, 240)) return errors.push(`Beat ${i + 1}: needs one line to say, under 240 characters`)
      /* BRD-22: focus tags point at parts that exist, sparingly, and never at an answer (04b §A.4, L2, L4, L6). */
      errors.push(...lintFocus(String(b.say), ids, secret).map((e) => `Beat ${i + 1}: ${e}`))
      for (const key of ['draw', 'mark'] as const) {
        const list = b[key]
        if (list === undefined) continue
        if (!Array.isArray(list)) errors.push(`Beat ${i + 1}: ${key} is a list of part ids`)
        else for (const id of list) if (!ids.has(String(id))) errors.push(`Beat ${i + 1}: there is no part "${String(id)}" to ${key}`)
      }
      if (b.ask !== undefined) {
        asks++
        errors.push(...checkAsk(kind, raw.data, b.ask, `Beat ${i + 1}`))
      }
    })
    if (asks !== 1) errors.push('A scene asks exactly once before the variant')
    if (isObj(beats.at(-1)) && !(beats.at(-1) as Record<string, unknown>).ask) errors.push('The last beat is the student’s turn')
  }

  const v = raw.variant
  if (!isObj(v) || !str(v.say, 240)) errors.push('A scene needs an unseen variant')
  else {
    if (v.title !== undefined && !str(v.title, 80)) errors.push('A variant title is a short question')
    const vErrs = c.check(v.data)
    if (vErrs.length) errors.push(...vErrs.map((e) => `Variant: ${e}`))
    else {
      errors.push(...checkAsk(kind, v.data, v.ask, 'Variant'))
      if (JSON.stringify(v.data) === JSON.stringify(raw.data)) errors.push('The variant must use new values, or it isn’t unseen')
    }
  }

  const sb = raw.sayBack
  if (!isObj(sb) || !str(sb.prompt, 160) || !Array.isArray(sb.checklist) || sb.checklist.length < 2 || sb.checklist.length > 5) errors.push('Say it back needs a prompt and 2 to 5 checklist items')
  else if (!sb.checklist.every((it) => isObj(it) && str(it.id, 20) && str(it.label, 80) && Array.isArray(it.any) && it.any.length > 0 && it.any.every((w) => str(w, 30)))) errors.push('Each checklist item needs words that show it')

  return errors.length ? { ok: false, errors } : { ok: true, scene: raw as unknown as Scene }
}

/**
 * BRD-13, the frontend's half: a say-back answer checked against the scene's checklist. The backend grades the same
 * checklist several times with a model and counts it only when the gradings agree; this is the cheap first pass.
 */
export function gradeSayBack(scene: Scene, text: string) {
  const t = ` ${text.toLowerCase().replace(/[^a-z0-9%.\s]/g, ' ').replace(/\s+/g, ' ')} `
  const hit = scene.sayBack.checklist.map((it) => ({ ...it, met: it.any.some((w) => t.includes(` ${w.toLowerCase()}`)) }))
  return { items: hit, met: hit.filter((h) => h.met).length, of: hit.length }
}
