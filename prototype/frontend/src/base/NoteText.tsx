'use client'
import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import MathText from './MathText'

/* A class-notes passage, word for word, drawn readably. The passages come out of the notes pipeline as light markdown
   (### headings, - and 1. lists, **bold**, $…$ and $$…$$ maths, ![…](file.jpg) image links, "> **Figure:**" captions)
   or as plain text pulled out of a PDF (one question per line). Nothing is reworded: headings, lists and maths are
   drawn, image links to files we can't show are left out (the figure caption next to them says what they showed), and
   the second, machine-written "Scientific illustration:" caption that repeats the first is dropped. No HTML from the
   text itself: KaTeX (trust off, in MathText) is the only markup. */

type Node =
  | { t: 'h'; text: string }
  | { t: 'p'; lines: string[] }
  | { t: 'ul' | 'ol'; items: string[] }
  | { t: 'math'; tex: string }
  | { t: 'fig'; lines: string[] }
  | { t: 'table'; rows: string[][] }
  | { t: 'code'; text: string }

const IMAGE = /^!\[[^\]]*\]\([^)]*\)\s*$/
/* an image link anywhere: its alt text may hold [brackets] and wrap lines; its file name may hold spaces */
/* the notes pipeline's own images end in a file name: from ![ to that name's ), whatever the alt text holds */
const IMAGE_FILE = /!\[[\s\S]{0,600}?\.(?:jpe?g|png|gif|webp|svg)\)/gi
const IMAGE_ANY = /!\[(?:[^\[\]]|\[[^\]]*\])*\]\([^)]*\)/g
const MACHINE_CAPTION = /^(scientific illustration|network diagram|diagram|image)\s*:/i

/** The notes service hands over the first 1200 characters of a passage, so one can stop inside a formula or a code
    block. The unfinished tail is cut back to where it opened and the passage ends with an ellipsis, rather than show
    half a formula as raw TeX. A passage that ends whole is returned as it is. */
export function cutTail(src: string) {
  let t = src.replace(/\s+$/, '')
  const cut = (at: number) => t.slice(0, at).replace(/\s+$/, '') + ' …'
  if ((t.match(/^```/gm)?.length ?? 0) % 2 === 1) t = cut(t.lastIndexOf('```'))
  /* an image link cut before its ) closed */
  const img = t.lastIndexOf('![')
  if (img >= 0 && !/^!\[[\s\S]*?\]\([^)]*\)/.test(t.slice(img))) t = cut(img)
  /* dollars in code (a MIPS register) and escaped ones are not maths: same length, so the indexes still hold */
  const bare = t.replace(/^```[\s\S]*?^```/gm, (m) => ' '.repeat(m.length)).replace(/`[^`\n]*`/g, (m) => ' '.repeat(m.length)).replace(/\\\$/g, '  ')
  if ((bare.match(/\$\$/g)?.length ?? 0) % 2 === 1) return cut(bare.lastIndexOf('$$'))
  /* bold cut before its closing ** */
  if ((bare.match(/\*\*/g)?.length ?? 0) % 2 === 1) return cut(bare.lastIndexOf('**'))
  const single = bare.replace(/\$\$/g, '  ')
  if ((single.match(/\$/g)?.length ?? 0) % 2 === 1) return cut(single.lastIndexOf('$'))
  return t
}

const cells = (row: string) => row.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim())

export function parseNote(src: string): Node[] {
  const out: Node[] = []
  /* image links go wherever they sit (mid-line, or with an alt text that wraps): the files aren't served */
  const lines = cutTail(src.replace(/\r\n?/g, '\n')).replace(IMAGE_FILE, '').replace(IMAGE_ANY, '').replace(/!\[[^\n]*$/gm, (m) => (m.includes('](') ? m : '')).split('\n')
  let para: string[] = []
  const flush = () => {
    if (para.length) out.push({ t: 'p', lines: para })
    para = []
  }
  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i]!
    const line = raw.trim()
    if (!line) { flush(); continue }
    if (IMAGE.test(line)) { flush(); continue }
    /* a fenced block: code shows as code; a mermaid diagram's source is left out (the prose beside it describes it) */
    if (line.startsWith('```')) {
      flush()
      const lang = line.slice(3).trim().toLowerCase()
      const body: string[] = []
      let j = i + 1
      while (j < lines.length && !lines[j]!.trim().startsWith('```')) body.push(lines[j++]!)
      i = j
      if (lang !== 'mermaid' && !/^graph\s|^flowchart\s/.test(body[0]?.trim() ?? '') && body.some((b) => b.trim())) out.push({ t: 'code', text: body.join('\n') })
      continue
    }
    /* a markdown table: its rows, without the |---| rule under the header */
    if (line.startsWith('|')) {
      flush()
      const rows: string[][] = []
      while (i < lines.length && lines[i]!.trim().startsWith('|')) {
        const r = lines[i]!.trim()
        if (!/^\|[\s:|-]+\|?$/.test(r)) rows.push(cells(r))
        i++
      }
      i--
      if (rows.length) out.push({ t: 'table', rows })
      continue
    }
    /* display maths: $$ … $$ on one line or across several */
    if (line.startsWith('$$')) {
      flush()
      let tex = line.slice(2)
      let j = i
      while (!tex.includes('$$') && j + 1 < lines.length) tex += '\n' + lines[++j]
      const end = tex.indexOf('$$')
      if (end >= 0) {
        out.push({ t: 'math', tex: tex.slice(0, end).trim() })
        const rest = tex.slice(end + 2).trim()
        if (rest) para.push(rest)
        i = j
        continue
      }
      /* no closing $$: leave it as written */
      para.push(line)
      continue
    }
    const h = /^#{1,6}\s+(.*)$/.exec(line)
    if (h) { flush(); out.push({ t: 'h', text: h[1]!.replace(/\.{3}$/, '') }); continue }
    if (line.startsWith('>')) {
      flush()
      const fig: string[] = []
      let fence = false
      while (i < lines.length && lines[i]!.trim().startsWith('>')) {
        let l = lines[i]!.trim().replace(/^>\s?/, '').trim()
        i++
        /* a diagram's source fenced inside the caption (often mermaid) is left out; the caption's words stay */
        const f = l.indexOf('```')
        if (fence) { if (f >= 0) fence = false; continue }
        if (f >= 0) { fence = true; l = l.slice(0, f).replace(/\*\*Figure:\*\*\s*$/i, '').trim() }
        if (l && !MACHINE_CAPTION.test(l)) fig.push(l)
      }
      i--
      if (fig.length) out.push({ t: 'fig', lines: fig })
      continue
    }
    const ul = /^[-*•]\s+(.*)$/.exec(line)
    const ol = /^\d+[.)]\s+(.*)$/.exec(line)
    /* a markdown list; a PDF's numbered questions also read best as a list */
    if (ul || ol) {
      flush()
      const kind = ul ? 'ul' : 'ol'
      const last = out.at(-1)
      const text = (ul ?? ol)![1]!
      if (last && last.t === kind) last.items.push(text)
      else out.push({ t: kind, items: [text] })
      continue
    }
    /* a line that carries on the list item above it (a PDF wraps long questions) */
    const last = out.at(-1)
    if (!para.length && last && (last.t === 'ol' || last.t === 'ul') && lines[i - 1]?.trim()) {
      last.items[last.items.length - 1] += '\n' + line
      continue
    }
    para.push(line)
  }
  flush()
  return out
}

/** One run of text: maths and **bold** drawn, its own line breaks kept (a PDF's lines are its layout). */
export function runLines(text: string) {
  /* an inline $…$ that opens on one line and closes on a later one is one formula: those lines join */
  const out: string[] = []
  const open = (l: string) => (l.replace(/\$\$/g, '').replace(/\\\$/g, '').match(/\$/g)?.length ?? 0) % 2 === 1
  for (const l of text.split('\n')) {
    const last = out.length - 1
    if (last >= 0 && open(out[last]!)) out[last] += ' ' + l
    else out.push(l)
  }
  return out
}

function Run({ text }: { text: string }) {
  const parts = runLines(text)
  return (
    <>
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 && <br />}
          {/* \$ is a dollar sign (money, a MIPS register), never maths */}
          {/* `inline code` is code, never maths (a MIPS line's $t0 is a register) */}
          {p.split(/(`[^`\n]+`)/).map((seg, c) =>
            /^`[^`]+`$/.test(seg) ? (
              <code key={c} className="note-ic">{seg.slice(1, -1).replace(/\\\$/g, '$')}</code>
            ) : (
              seg.split('\\$').map((x, k) => (
                <span key={`${c}.${k}`}>
                  {k > 0 && '$'}
                  <MathText text={x} />
                </span>
              ))
            ),
          )}
        </span>
      ))}
    </>
  )
}

function Display({ tex }: { tex: string }) {
  return <MathText className="note-math" text={`$$${tex.replace(/\$/g, '')}$$`} />
}

/** Four or more lines in a row, each a few words at most: labels off a diagram, not sentences */
export const labels = (lines: string[]) => lines.length >= 4 && lines.every((l) => l.replace(/\$[^$]*\$/g, 'x').trim().length <= 18 && !/[.?!:]$/.test(l.trim()))

export function NoteBody({ text }: { text: string }) {
  const nodes = parseNote(text)
  const out: ReactNode[] = nodes.map((n, i) => {
    if (n.t === 'h') return <p key={i} className="note-h"><MathText text={n.text.replace(/\*\*/g, '')} /></p>
    if (n.t === 'math') return <Display key={i} tex={n.tex} />
    if (n.t === 'fig') return <p key={i} className="note-fig"><Run text={n.lines.join('\n').replace(/\*\*Figure:\*\*\s*/i, 'Figure: ')} /></p>
    if (n.t === 'code') return <pre key={i} className="note-code"><code>{n.text}</code></pre>
    if (n.t === 'table')
      return (
        <div key={i} className="note-table-wrap">
          <table className="note-table">
            <tbody>
              {n.rows.map((r, k) => (
                <tr key={k}>
                  {r.map((c, m) => (k === 0 ? <th key={m}><Run text={c} /></th> : <td key={m}><Run text={c} /></td>))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )
    if (n.t !== 'p') {
      const L = n.t
      return <L key={i} className="note-list">{n.items.map((it, k) => <li key={k}><Run text={it} /></li>)}</L>
    }
    /* a diagram's labels, read off the picture one per line (Boiler, 3, 2, Turbine): one quiet line, same words */
    if (labels(n.lines)) return <p key={i} className="note-labels"><Run text={n.lines.join('  ·  ')} /></p>
    return <p key={i}><Run text={n.lines.join('\n')} /></p>
  })
  return <>{out}</>
}

/** A passage, folded to about a dozen lines when it runs long, with "Show all" to open it. */
export default function NoteText({ text, fold = 260, className }: { text: string; fold?: number; className?: string }) {
  const box = useRef<HTMLDivElement>(null)
  const [long, setLong] = useState(false)
  const [open, setOpen] = useState(false)
  useLayoutEffect(() => {
    const el = box.current
    if (el) setLong(el.scrollHeight > fold + 40)
  }, [text, fold])
  return (
    <div className={className}>
      <div ref={box} className={long && !open ? 'note note-folded' : 'note'} style={long && !open ? { maxHeight: fold } : undefined}>
        <NoteBody text={text} />
      </div>
      {long && (
        <button type="button" className="note-more" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
          {open ? 'Show less' : 'Show all'}
        </button>
      )}
    </div>
  )
}
