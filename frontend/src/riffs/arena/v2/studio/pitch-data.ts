/**
 * Studio Talk: the seed pitch (M19, 03g §3). Pure and offline. The student pitches a venture drawn from their own goal
 * (the backend student's project chat app, the founder's canteen app, the quant's practice tool) to two investors Plux
 * plays. Code checks what code can (STU-02): the pitch runs under three minutes read aloud, names who it's for, puts a
 * number on the market, and makes an ask; every question got a real answer. The rest is a rubric, Practised only (M19).
 *
 * The investors' questions are built from the pitch itself: a number the student said comes back as "where's that
 * from?", a missing ask comes back as "what are you raising?". Same pitch, same questions.
 */
import type { GoalId } from '../data'

export type Seat = 'angel' | 'fund'
export interface Venture {
  name: string
  /** what it is, in a few words, for the brief */
  what: string
  /** why it's theirs: the line that ties it to the student */
  yours: string
  /** words that name the paying customer */
  cust: string[]
  /** the customer, in the investors' mouths */
  custWord: string
  /** what they'd switch from */
  rival: string
  /** the sample pitch the talk key says, and a sample answer per question */
  sample: string
  answers: string[]
}

export const VENTURES: Record<GoalId, Venture> = {
  backend: {
    name: 'Huddle',
    what: 'your project chat app, for college clubs',
    yours: 'The chat app from your project viva, as a company.',
    cust: ['club', 'clubs', 'secretary', 'secretaries', 'organiser', 'organisers'],
    custWord: 'club secretary',
    rival: 'a WhatsApp group',
    sample:
      'College clubs run on WhatsApp groups, and they lose everything in the scroll: who signed up, who paid, what was decided. I built Huddle in second year as a chat app for my own club. Now 6 clubs on campus use it, about 900 students, and nobody asked them to. It keeps a thread per event, the sign-up list and the dues in one place. There are about 40,000 colleges in India, most with 10 clubs or more. If one club in fifty pays ₹500 a month, that is ₹48 crore a year. We are raising ₹25 lakh to reach 100 clubs on 10 campuses in twelve months.',
    answers: [
      'From AISHE: about 43,000 colleges. Ten clubs each is what our campus has; I asked two other campuses and they had 12 and 9.',
      'Because the secretary is the one who loses the sign-ups. On WhatsApp they rebuild the list by hand every event. Huddle does it as people reply.',
      'Two campus reps for a year, a server bill of about ₹15,000 a month, and the payments feature, so clubs can collect dues inside Huddle.',
      'If clubs stay on it but nobody pays after six months, I would stop and open-source it.',
    ],
  },
  founder: {
    name: 'Queue',
    what: 'pre-orders for campus canteens',
    yours: 'The canteen you interviewed, as your first customer.',
    cust: ['canteen', 'canteens', 'owner', 'owners', 'vendor', 'vendors'],
    custWord: 'canteen owner',
    rival: 'the lunch rush',
    sample:
      'Every campus canteen loses its lunch hour to a queue. Students give up and leave, and the owner throws away what he guessed wrong. Queue lets students pre-order by 11 and pick up at a time slot. I ran it for three weeks with our canteen: 140 orders a day, waste down by a third. There are about 40,000 colleges in India with a canteen or more. At ₹1,500 a month per canteen, one in ten is ₹72 crore a year. We are raising ₹20 lakh to sign 150 canteens in two cities this year.',
    answers: [
      'AISHE lists about 43,000 colleges. One in ten is what our pilot owner thinks would pay, so I would test that with 20 owners first.',
      'Because he loses two hundred rupees of food a day guessing. Pre-orders tell him what to cook.',
      'Two people to sign canteens, a printer and a tablet per canteen, and six months of runway.',
      'If owners stop taking pre-orders once the novelty wears off, around month three.',
    ],
  },
  quant: {
    name: 'Tally',
    what: 'a daily mental maths duel for test prep',
    yours: 'Your sprint ghost, as a product.',
    cust: ['student', 'students', 'aspirant', 'aspirants', 'coaching'],
    custWord: 'test aspirant',
    rival: 'a book of drills',
    sample:
      'Every quant and CSAT aspirant drills mental maths, alone, from books. Tally is a daily 8-minute duel against your own best run, and against a friend. I built it for myself; my score went from 44 to 61 in three weeks. About 1.3 million students sit CAT and CSAT each year. If 2% pay ₹199 a month, that is ₹62 crore a year. We are raising ₹15 lakh to reach 50,000 daily players by the next CAT.',
    answers: [
      'CAT had about 3.3 lakh takers last year and UPSC prelims about 10 lakh. I counted only those two.',
      'Because a book can not race you. The duel is why people come back the next day.',
      'Content for six more item types, and ads in two coaching groups to test what a player costs.',
      'If daily players fall off after the first week, the duel is not enough.',
    ],
  },
}

/** the panel: who sits where, and how each talks */
export const PANEL: Record<Seat, { title: string; who: string; art: string; tint: 'paper' | 'blue'; icon: string }> = {
  angel: { title: 'The angel', who: '40 pitches this month', art: 'megaphone', tint: 'paper', icon: 'rocket' },
  fund: { title: 'The seed fund', who: 'Writes ₹25 lakh cheques', art: 'chart', tint: 'blue', icon: 'chart' },
}

/** words a minute, read aloud: a typed pitch is timed as if said */
export const WPM = 150
export const LIMIT_SECS = 180
export const words = (t: string) => t.trim().split(/\s+/).filter(Boolean).length
export const spoken = (t: string) => Math.round((words(t) / WPM) * 60)
export const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`

/** a found phrase: where in the pitch it is, for the pin on the report */
export interface Found { text: string; at: number }

const NUMBER = /(₹\s?[\d,.]+\s?(?:lakh|crore|k)?|\b[\d,.]+\s?(?:%|crore|lakh|million|colleges|clubs|campuses|canteens|students|aspirants|users|players|orders|takers)\b)/i
const ASK = /\b(raising|raise|looking for|asking for|we want|our ask)\b[^.]*/i

export function readPitch(text: string, v: Venture) {
  const low = text.toLowerCase()
  const custHit = v.cust.map((w) => ({ w, i: low.search(new RegExp(`\\b${w}\\b`)) })).filter((x) => x.i >= 0).sort((a, b) => a.i - b.i)[0]
  const cust: Found | null = custHit ? { text: text.slice(custHit.i, custHit.i + custHit.w.length), at: custHit.i } : null
  /* the market number: the first one past the customer count that reads as a size (crore, lakh, colleges, …) */
  const nums = [...text.matchAll(new RegExp(NUMBER, 'gi'))].map((m) => ({ text: m[0].trim(), at: m.index ?? 0 }))
  const market = nums.find((n) => /crore|lakh|million|colleges|campuses|aspirants|takers/i.test(n.text)) ?? nums[0] ?? null
  const a = ASK.exec(text)
  const ask: Found | null = a ? { text: a[0].trim(), at: a.index } : null
  const money = ask ? (/₹\s?[\d,.]+\s?(?:lakh|crore|k)?/i.exec(ask.text)?.[0] ?? null) : null
  return { secs: spoken(text), words: words(text), cust, market, ask, money }
}
export type PitchRead = ReturnType<typeof readPitch>

export interface Q { seat: Seat; say: string; about: 'market' | 'cust' | 'ask' | 'quit' }
/** The four questions, built from the pitch: what they said comes back at them; what they left out is asked for. */
export function questions(r: PitchRead, v: Venture): Q[] {
  return [
    r.market
      ? { seat: 'fund', about: 'market', say: `You said ${r.market.text}. Where does that number come from?` }
      : { seat: 'fund', about: 'market', say: `You didn’t size the market. How many of them are there, and how many would pay?` },
    r.cust
      ? { seat: 'angel', about: 'cust', say: `Why would a ${v.custWord} leave ${v.rival} for ${v.name}?` }
      : { seat: 'angel', about: 'cust', say: `Who pays you, exactly? I didn’t hear a customer.` },
    r.money
      ? { seat: 'fund', about: 'ask', say: `${r.money[0]!.toUpperCase()}${r.money.slice(1)} buys what, in the next twelve months?` }
      : { seat: 'fund', about: 'ask', say: `You didn’t say what you’re raising. What’s the ask, and what does it buy?` },
    { seat: 'angel', about: 'quit', say: `Last one. What would make you stop working on ${v.name} a year from now?` },
  ]
}

export const OPENER = 'Three minutes are yours. Tell us what it is, who pays, and what you need.'
export const CLOSER = 'Thank you. We’ll talk it over and come back to you.'

export interface PitchCheck { id: string; label: string; pass: boolean; note: string; tried: boolean }
/** what code checks (STU-02); `answers` are the student's replies to the four questions */
export function pitchChecks(pitch: string | null, answers: string[], v: Venture): PitchCheck[] {
  if (pitch == null) {
    return [
      { id: 'time', label: 'Under three minutes, said aloud', pass: false, note: '', tried: false },
      { id: 'cust', label: 'Names who pays', pass: false, note: '', tried: false },
      { id: 'market', label: 'A number for the market', pass: false, note: '', tried: false },
      { id: 'ask', label: 'Makes an ask', pass: false, note: '', tried: false },
      { id: 'answers', label: 'Answers every question', pass: false, note: '', tried: false },
    ]
  }
  const r = readPitch(pitch, v)
  const real = answers.filter((a) => words(a) >= 8).length
  return [
    { id: 'time', label: 'Under three minutes, said aloud', pass: r.secs <= LIMIT_SECS && r.words >= 40, note: r.words < 40 ? `${r.words} words is too short to pitch` : `${mmss(r.secs)} at ${WPM} words a minute`, tried: true },
    { id: 'cust', label: 'Names who pays', pass: !!r.cust, note: r.cust ? `“${r.cust.text}”` : 'No customer named', tried: true },
    { id: 'market', label: 'A number for the market', pass: !!r.market, note: r.market ? `“${r.market.text}”` : 'No number for the market', tried: true },
    { id: 'ask', label: 'Makes an ask', pass: !!r.money, note: r.money ? `“${r.money}”` : r.ask ? 'An ask with no amount' : 'No ask', tried: true },
    { id: 'answers', label: 'Answers every question', pass: answers.length >= 4 && real === 4, note: `${real} of 4 answered in a sentence or more`, tried: answers.length > 0 },
  ]
}
