/** PRD v2's four proof words (MOD-08, G3). A claim with no test yet reads "Not started"; a proof that slipped reads
 *  "Shaky". Fork A's own copy, so the places it owns don't depend on the dock's files. */
import type { Proof } from '@/base/journey'

export const PROOF4: Record<Proof, 'Not started' | 'In progress' | 'Shaky' | 'Proven'> = { new: 'Not started', claimed: 'Not started', practising: 'In progress', fading: 'Shaky', proven: 'Proven' }
