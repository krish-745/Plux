/** What the student told Funda about how they want it to be: the Professor's voice (YOU-05, ONB-09) and the other
 *  journeys they're exploring besides the one they lead with (ONB-04). Sample data, in memory. */
import { proxy } from 'valtio/vanilla'

export type Voice = 'Warm' | 'Crisp' | 'Strict'
export const VOICES: { id: Voice; line: string }[] = [
  { id: 'Warm', line: 'Encouraging, says why' },
  { id: 'Crisp', line: 'Short and to the point' },
  { id: 'Strict', line: 'Holds you to the bar' }
]
/** The four journeys of SCP-02. Only two have sample plans; the others are recorded as interests until the catalogue lands. */
export const JOURNEYS = [
  { id: 'sde', t: 'Software engineer', planned: true },
  { id: 'pm', t: 'Product or founder', planned: true },
  { id: 'ai', t: 'AI engineer', planned: false },
  { id: 'design', t: 'Designer', planned: false }
] as const
export type JourneyId = (typeof JOURNEYS)[number]['id']

/** Riya, the sample student, leads with software and is also exploring the founder journey (the Fork's two). */
export const prefs = proxy({ voice: 'Warm' as Voice, also: ['pm'] as JourneyId[], notSure: false, seenLesson: false })
