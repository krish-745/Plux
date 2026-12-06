'use client'
/**
 * Plux's reply as light markdown: paragraphs, lists, bold, italics, code, links and tables (react-markdown with
 * remark-gfm, so no raw HTML ever renders), and maths between dollar signs drawn by the KaTeX we already bundle.
 * Maths keeps MathText's Pandoc rule ($30 stays money): each maths segment is swapped for an inline code span holding a
 * marker before parsing, so markdown never touches the TeX, and the code renderer turns the marker back into KaTeX.
 * Images are dropped: a model-written image URL would be an outbound request (PS section 5).
 */
import { useMemo, type ComponentProps, type ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import katex from 'katex'
import 'katex/dist/katex.min.css'
import { SEGMENT } from '@/base/MathText'
import { cx } from '@/base/cx'

const MARK = '⁣m' // invisible separator + m: never in a real reply

type Maths = { tex: string; display: boolean }[]

/** Code (fenced or inline) is left alone; in the rest, each maths segment becomes `⁣m<n>`. */
export function protectMaths(text: string): { md: string; maths: Maths } {
  const maths: Maths = []
  const md = text
    .split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/g)
    .map((part, i) =>
      i % 2
        ? part
        : part.replace(SEGMENT, (_, block?: string, inline?: string) => {
            maths.push({ tex: (block ?? inline)!, display: block !== undefined })
            return '`' + MARK + (maths.length - 1) + '`'
          })
    )
    .join('')
  return { md, maths }
}

/** While a reply streams, close a dangling code fence, inline code or ** so half a word never shows raw symbols. */
export function closeOpen(text: string): string {
  let s = text
  if ((s.match(/```/g)?.length ?? 0) % 2) return s + '\n```'
  const ticks = s.replace(/```/g, '').match(/`/g)?.length ?? 0
  if (ticks % 2) s += '`'
  if ((s.match(/\*\*/g)?.length ?? 0) % 2) s = /\*\*\s*$/.test(s) ? s.replace(/\*\*\s*$/, '') : s + '**'
  return s
}

function tex({ tex, display }: Maths[number]): string | null {
  try {
    return katex.renderToString(tex, { throwOnError: true, displayMode: display, trust: false, strict: 'ignore' })
  } catch {
    return null
  }
}

const text = (c: ReactNode): string => (typeof c === 'string' ? c : Array.isArray(c) ? c.map(text).join('') : '')

export default function ReplyMarkdown({ text: raw, live = false, className }: { text: string; live?: boolean; className?: string }) {
  const { md, maths } = useMemo(() => protectMaths(live ? closeOpen(raw) : raw), [raw, live])
  const components = useMemo<Components>(
    () => ({
      code({ children, className: cn, node: _n, ...rest }: ComponentProps<'code'> & { node?: unknown }) {
        const s = text(children)
        if (s.startsWith(MARK)) {
          const m = maths[Number(s.slice(MARK.length))]
          const html = m && tex(m)
          if (m && html) return <span className={m.display ? 'math-block' : 'math-inline'} dangerouslySetInnerHTML={{ __html: html }} />
          if (m) return <code>{m.tex}</code>
        }
        return <code className={cn} {...rest}>{children}</code>
      },
      a: ({ node: _n, ...p }) => <a {...p} target="_blank" rel="noreferrer" />,
      h1: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      h2: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      h3: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      h4: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      h5: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      h6: ({ node: _n, ...p }) => <p className="cht-md-h" {...p} />,
      table: ({ node: _n, ...p }) => (
        <div className="cht-md-table">
          <table {...p} />
        </div>
      )
    }),
    [maths]
  )
  return (
    <div className={cx('cht-text cht-md', className, { live })}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml disallowedElements={['img']} components={components}>
        {md}
      </ReactMarkdown>
    </div>
  )
}

/** Plain one-line text keeps the word-by-word stream; anything with markdown or maths goes through ReplyMarkdown. */
export const hasMarkdown = (t: string) => /[$*_`#>|~[\n]|^\s*\d+[.)]\s/m.test(t)
