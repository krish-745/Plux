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

const IMAGE = /^!\[[^\]]*\]\([^)]*\)\s*$/
const MACHINE_CAPTION = /^(scientific illustration|network diagram|diagram|image)\s*:/i

export function parseNote(src: string): Node[] {
  const out: Node[] = []
  /* image links go wherever they sit (mid-line, or with an alt text that wraps): the files aren't served */
  const lines = src.replace(/\r\n?/g, '\n').replace(/!\[[^\]]*\]\([^)\s]*\)/g, '').split('\n')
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
      while (i < lines.length && lines[i]!.trim().startsWith('>')) {
        const l = lines[i]!.trim().replace(/^>\s?/, '').trim()
        if (l && !MACHINE_CAPTION.test(l)) fig.push(l)
        i++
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
          <MathText text={p} />
        </span>
      ))}
    </>
  )
}

function Display({ tex }: { tex: string }) {
  return <MathText className="note-math" text={`$$${tex.replace(/\$/g, '')}$$`} />
}

export function NoteBody({ text }: { text: string }) {
  const nodes = parseNote(text)
  const out: ReactNode[] = nodes.map((n, i) => {
    if (n.t === 'h') return <p key={i} className="note-h"><MathText text={n.text.replace(/\*\*/g, '')} /></p>
    if (n.t === 'math') return <Display key={i} tex={n.tex} />
    if (n.t === 'fig') return <p key={i} className="note-fig"><Run text={n.lines.join('\n').replace(/\*\*Figure:\*\*\s*/i, 'Figure: ')} /></p>
    if (n.t !== 'p') {
      const L = n.t
      return <L key={i} className="note-list">{n.items.map((it, k) => <li key={k}><Run text={it} /></li>)}</L>
    }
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
