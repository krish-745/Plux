/**
 * A reply with structure: paragraphs, line breaks, "- " and "1." lists, **bold**, `code` and $maths$. Light markdown
 * only: nothing is read as HTML, so a reply can't inject markup. Plain one-line text stays with StreamingText.
 */
import { Fragment, useMemo, type ReactNode } from 'react'
import MathText from '@/base/MathText'
import { cx } from '@/base/cx'

export type Block = { k: 'p'; lines: string[] } | { k: 'ul' | 'ol'; items: string[] }

/* The live stream joins sentences with a space, so a list item or a "Label:" that followed a full stop can arrive as
   "… 2 hours. - A table …" or "… constraints. Template: Let x". These put the break back. */
const JOINED_ITEM = /([.:!?]) +- (?=\S)/g
const JOINED_LABEL = /([.!?]) +(?=[A-Z][\w-]*(?: [\w-]+){0,2}:\s)/g
const ITEM = /^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/

/** Whether `text` needs RichText: a line break, a list, bold or code. */
export const isRich = (text: string) => /\n|\*\*|`|[.:!?] +- \S/.test(text)

export function blocksOf(text: string): Block[] {
  let t = text.replace(/\r\n?/g, '\n')
  if (/(^|\n)\s*[-*•] |[.:!?] +- \S/.test(t)) t = t.replace(JOINED_ITEM, '$1\n- ')
  t = t.replace(JOINED_LABEL, '$1\n')
  const out: Block[] = []
  let cur: Block | null = null
  for (const raw of t.split('\n')) {
    const line = raw.trim()
    if (!line) {
      cur = null
      continue
    }
    const m = ITEM.exec(line)
    if (m) {
      const k = m[1] ? 'ol' : 'ul'
      if (!cur || cur.k !== k) out.push((cur = { k, items: [] }))
      cur.items.push(m[2]!)
    } else if (cur?.k === 'p') cur.lines.push(line)
    else out.push((cur = { k: 'p', lines: [line] }))
  }
  return out
}

/** One line's inline marks: `code` as code, the rest through MathText (maths and **bold**). */
function Inline({ s }: { s: string }) {
  const parts: ReactNode[] = []
  let last = 0
  let k = 0
  for (const m of s.matchAll(/`([^`\n]+)`/g)) {
    if (m.index! > last) parts.push(<MathText key={k++} text={s.slice(last, m.index)} />)
    parts.push(<code key={k++} className="cht-code">{m[1]}</code>)
    last = m.index! + m[0].length
  }
  if (last < s.length) parts.push(<MathText key={k++} text={s.slice(last)} />)
  return <>{parts}</>
}

export function RichText({ text, className, live = false }: { text: string; className?: string; live?: boolean }) {
  const blocks = useMemo(() => blocksOf(text), [text])
  return (
    <div className={cx('cht-text cht-said cht-rich', className, { live })}>
      {blocks.map((b, i) =>
        b.k === 'p' ? (
          <p key={i}>
            {b.lines.map((l, j) => (
              <Fragment key={j}>
                {j > 0 && <br />}
                <Inline s={l} />
              </Fragment>
            ))}
          </p>
        ) : b.k === 'ul' ? (
          <ul key={i}>{b.items.map((x, j) => <li key={j}><Inline s={x} /></li>)}</ul>
        ) : (
          <ol key={i}>{b.items.map((x, j) => <li key={j}><Inline s={x} /></li>)}</ol>
        )
      )}
    </div>
  )
}
