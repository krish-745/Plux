/* The sample persona's lines that must never show for a live student (strict.test.tsx). */
import { DECK, stepFor } from './data'
export const STEP_TITLES = [stepFor(10).title, ...DECK.slice(0, 3).map((c) => c.title)]
