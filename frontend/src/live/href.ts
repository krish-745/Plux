/** Where a link into the Board goes for a card: straight into its lesson when the backend or the stock set teaches it, the Board's picker otherwise. */
import { stockFor } from '@/scenes/stock'
import { CARD_OF, SKILL_OF } from './adapter'

export const boardHref = (card: string | undefined) => (card && (SKILL_OF[card] || stockFor(card)) ? `#board/${card}` : '#board')

/** The drawn Board lesson a topic or card opens (a stock card, or the card a backend skill is drawn as), or null when
 *  the Board has none: Today and Plan send only these to the Board (6 Dec, product lead). */
export const boardCard = (t?: string | null): string | null => (!t ? null : CARD_OF[t] ?? (stockFor(t) ? t : null))
/** Where Today's or Plan's Start goes: the topic's drawn lesson on the Board; a topic the Board has no lesson for
 *  practises in the Arena instead; no topic opens the Board's own list. */
export const boardPlace = (t?: string | null) => (!t ? '/mvp#board' : boardCard(t) ? `/mvp#board/${encodeURIComponent(boardCard(t)!)}` : '/mvp#arena')
