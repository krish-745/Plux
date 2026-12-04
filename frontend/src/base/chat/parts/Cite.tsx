'use client'
/* One inline citation: a small number inside Plux's words. Hover or focus it and a matte card opens with the source's
 * title, the line Plux leaned on and where it lives. Its own file so StreamingText (Chat.tsx) can draw it. */
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@ui-sdk/react/hover-card'
import Icon from '@/base/Icon'
import { KIND } from './words'
import type { Source } from './types'

export function Cite({ source, n }: { source?: Source; n: number }) {
  if (!source)
    return (
      <span className="cht-cite is-missing" aria-label={`Source ${n} is missing`}>
        {n}
      </span>
    )
  return (
    <HoverCard delay={250} closeDelay={120}>
      <HoverCardTrigger render={<button type="button" />} className="cht-cite" aria-label={`Source ${n}: ${source.title}`}>
        {n}
      </HoverCardTrigger>
      <HoverCardContent className="ui-pop cht-pt cht-cite-pop" side="top" sideOffset={8}>
        <p className="cht-cite-title">{source.title}</p>
        <blockquote className="cht-cite-snip">{source.snippet}</blockquote>
        <p className="cht-cite-from">
          <Icon name={KIND[source.kind].icon} size={13} />
          {source.where}
        </p>
      </HoverCardContent>
    </HoverCard>
  )
}
