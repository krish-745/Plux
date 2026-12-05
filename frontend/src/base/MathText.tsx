'use client'
import { useMemo, type ReactNode } from 'react'
import katex from 'katex'
import 'katex/dist/katex.min.css'

/* Bank questions write maths between dollar signs ($T(n) = 2T(n/2) + n$), and a dollar sign is also money ("A (5 kg,
   $30)"). Pandoc's rule tells them apart: an opening $ has no space after it, a closing $ has no space before it and
   no digit after it. Ported from prototype/web's MathText, which was checked on every question, option, answer and
   solution text. KaTeX is bundled (no CDN, PS section 5) and runs with trust off; bad TeX stays as written. */

export const SEGMENT = /\$\$([^$]+)\$\$|\$(?![\s$])([^$\n]*?[^\s$\\])\$(?!\d)/g

function render(tex: string, display: boolean) {
  try {
    return katex.renderToString(tex, { throwOnError: true, displayMode: display, trust: false, strict: 'ignore' })
  } catch {
    return null
  }
}

/* Bank text is light markdown: **bold** shows bold, never as stray asterisks. */
function bold(s: string, key: number): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  let i = 0
  for (const m of s.matchAll(/\*\*([^*\n]+?)\*\*/g)) {
    if (m.index! > last) out.push(s.slice(last, m.index))
    out.push(<strong key={`${key}b${i++}`}>{m[1]}</strong>)
    last = m.index! + m[0].length
  }
  if (last < s.length) out.push(s.slice(last))
  return out
}

/** Text with $…$ / $$…$$ maths drawn by KaTeX and **bold** as bold. Plain text passes through unchanged. */
export default function MathText({ text, className }: { text: string | null | undefined; className?: string }) {
  const parts = useMemo(() => {
    const out: ReactNode[] = []
    const s = text ?? ''
    let last = 0
    let k = 0
    for (const m of s.matchAll(SEGMENT)) {
      const display = m[1] !== undefined
      const html = render((m[1] ?? m[2])!, display)
      if (html === null) continue
      if (m.index! > last) out.push(...bold(s.slice(last, m.index), k++))
      out.push(<span key={k++} className={display ? 'math-block' : 'math-inline'} dangerouslySetInnerHTML={{ __html: html }} />)
      last = m.index! + m[0].length
    }
    if (last < s.length) out.push(...bold(s.slice(last), k++))
    return out
  }, [text])
  return <span className={className}>{parts}</span>
}
