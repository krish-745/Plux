/** Where a link into the Board goes for a card: straight into its lesson when the backend or the stock set teaches it, the Board's picker otherwise. */
import { stockFor } from '@/scenes/stock'
import { SKILL_OF } from './adapter'

export const boardHref = (card: string | undefined) => (card && (SKILL_OF[card] || stockFor(card)) ? `#board/${card}` : '#board')
