/*
 * NB-10 "Download my notebook": every block as one Markdown file, built here and saved to the student's machine.
 * Nothing leaves the browser. Each block appears once, under the first book it shows in (course → unit → skill).
 */
import { fileBook, noteById, type Blk, type Book } from './data'
import { unitsOf } from './units'

const cites = (b: Blk) => (b.cites?.length ? b.cites : b.cite ? [b.cite] : []).map((id) => noteById(id)?.label ?? id)
const byWho = (b: Blk) => (b.by === 'you' ? ' (yours)' : b.by === 'plux' ? ' (Plux wrote this)' : '')
const quote = (t: string) => t.split('\n').map((l) => `> ${l}`).join('\n')

export function blockMarkdown(b: Blk): string {
  const c = cites(b)
  const from = c.length ? ` Source: ${c.join(', ')}.` : ''
  if (b.kind === 'question') return `- Mistake: ${b.text}\n  - You said: ${b.yours ?? ''}\n  - Right answer: ${b.right ?? ''}\n  - From: ${b.from}`
  if (b.kind === 'scene') return `- Scene: ${b.text} (${b.from})`
  if (b.kind === 'citation') return `${quote(b.text)}\n>\n> ${b.from}.${from}`
  return `- ${b.text}${byWho(b)}${from}`
}

export function notebookMarkdown(blocks: Blk[], books: Book[], when = new Date()): string {
  const live = blocks.filter((b) => !b.removed)
  const out: string[] = ['# My notebook', '', `${live.length} ${live.length === 1 ? 'block' : 'blocks'}. Downloaded ${when.toISOString().slice(0, 10)}.`]
  const placed = new Set<string>()
  for (const book of books.filter((k) => k.kind !== 'mix')) {
    const f = fileBook(book, live.filter((b) => !placed.has(b.id)), books)
    if (!f.count) continue
    out.push('', `## ${book.title}`)
    for (const g of unitsOf(book, f.sections.filter((s) => s.blocks.length))) {
      if (g.unit) out.push('', `### ${g.unit}`)
      for (const s of g.sections) {
        out.push('', `#### ${s.skill}`, '')
        for (const b of s.blocks) {
          placed.add(b.id)
          out.push(blockMarkdown(b))
        }
      }
    }
    if (f.loose.length) {
      out.push('', '#### Loose', '')
      for (const b of f.loose) {
        placed.add(b.id)
        out.push(blockMarkdown(b))
      }
    }
  }
  const rest = live.filter((b) => !placed.has(b.id))
  if (rest.length) out.push('', '## Loose', '', ...rest.map(blockMarkdown))
  return out.join('\n') + '\n'
}

/** Saves the file on the student's own machine: a local blob, no request. */
export function downloadMarkdown(name: string, md: string) {
  const url = URL.createObjectURL(new Blob([md], { type: 'text/markdown' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
