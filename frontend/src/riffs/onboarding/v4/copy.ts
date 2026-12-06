/**
 * Every string riff v2 shows, as one deck, so `scripts/copy-lint.py` can check them all (copy.test.ts) and a
 * fresh-eyes pass can score them by moment (copy-voice skill). `{slots}` are filled by code, never by a model.
 * Voice: fact, rule, verb; at most two clauses; one wink per wait; no guilt; Plux says it's an AI (PLX-01).
 */
export type Moment = 'celebration' | 'teaching' | 'miss' | 'plan' | 'empty' | 'loading' | 'serious' | 'error' | 'button' | 'label' | 'plux'

export const DECK = {
  /* the hello, the name, and the AI disclosure in passDrop (PLX-01) (contract step: who) */
  hello: { moment: 'plux', text: 'Hi, I’m Plux. What should I call you?' },
  helloHint: { moment: 'label', text: 'First name or a nickname' },
  nameBad: { moment: 'error', text: 'A first name or a nickname works. No numbers or email.' },
  passDrop: { moment: 'plux', text: 'Nice to meet you, {name}. I’m an AI, and that’s your pass. It fills in as we talk.' },

  /* consent (contract step: consent) */
  consentAsk: { moment: 'plux', text: 'Two quick yeses before I keep anything.' },
  consentAdult: { moment: 'label', text: 'Aged 18 or over', fixed: ['18'] },
  consentKeep: { moment: 'label', text: 'Plux keeps these answers' },
  consentGo: { moment: 'button', text: 'Agree and continue' },

  /* background (contract step: background) */
  progAsk: { moment: 'plux', text: 'Now the degree it has to fit. Which programme, and which semester?' },
  progLabel: { moment: 'label', text: 'Programme' },
  semLabel: { moment: 'label', text: 'Semester' },
  progGo: { moment: 'button', text: 'Save programme' },
  progEcon: { moment: 'plux', text: 'Economics: the published courses are in. Specialisation rules aren’t yet.' },
  progOther: { moment: 'plux', text: 'Your branch gets the shared first year and a full goal plan.' },
  progUncovered: { moment: 'plux', text: '{programme}: your own courses aren’t in yet. I’ll plan from your goal.' },
  coresAsk: { moment: 'plux', text: 'I ticked {cores_n} earlier core courses as passed. Untick any you haven’t cleared.' },
  coresNone: { moment: 'plux', text: 'First semester, so nothing to tick yet.' },
  coresGo: { moment: 'button', text: 'Looks right' },

  /* grades: optional, and never on the pass (T205, T198, T132) */
  gradesAsk: { moment: 'plux', text: 'Want to add grades? They help me pace you, and they never go on your pass.' },
  gradesConsent: { moment: 'label', text: 'The AI model reads it once, nothing kept.' },
  gradesUpload: { moment: 'button', text: 'Upload transcript' },
  gradesType: { moment: 'button', text: 'Type CGPA' },
  gradesSkip: { moment: 'button', text: 'Skip for now' },
  cgpaAsk: { moment: 'plux', text: 'Your CGPA, out of {cgpa_max}. “Not sure” is fine.' },
  cgpaHint: { moment: 'label', text: 'Like {cgpa_eg}, or not sure' },
  cgpaKept: { moment: 'plux', text: 'Noted: {cgpa}. It stays off your pass. Your plan and I use it.' },
  cgpaSaveFailed: { moment: 'plux', text: 'I couldn’t save your CGPA. You can add it later on the Plan page.' },
  cgpaUnknown: { moment: 'plux', text: 'No CGPA for now. I’ll plan without it and ask later.' },
  readSaid: { moment: 'plux', text: 'Read {file_name}: {rows_n} rows. Check them, then confirm. Nothing is saved before that.' },
  readSample: { moment: 'label', text: 'Sample rows: this riff reads nothing' },
  readFix: { moment: 'label', text: 'Fix the marked rows to confirm.' },
  readType: { moment: 'button', text: 'Type CGPA instead' },
  readLater: { moment: 'plux', text: 'Got {file_name}. I’ll read it as soon as you’re set up, and you check every row.' },
  readFailed: { moment: 'plux', text: '{why} Type your CGPA instead, or skip.' },
  readEmpty: { moment: 'plux', text: 'I found no course rows in that file. Type your CGPA instead, or skip.' },
  readSaveFailed: { moment: 'plux', text: 'I couldn’t save those rows. You can add them later in You.' },
  readGo: { moment: 'button', text: 'Confirm rows' },
  readKept: { moment: 'plux', text: 'Saved {rows_n} rows. The file is gone.' },

  /* goals and sharpen (contract steps: goals, sharpen; after the proof, 03c §3.1) */
  goalAsk: { moment: 'plux', text: 'Now the plan. What do you want to be doing after college? Rough is fine.' },
  goalHint: { moment: 'label', text: 'One main, up to {also_max} more' },
  goalMain: { moment: 'label', text: 'Main' },
  goalAlso: { moment: 'label', text: 'Also' },
  goalNotSure: { moment: 'label', text: 'Not sure yet' },
  goalGo: { moment: 'button', text: 'That’s it' },
  goalGuide: { moment: 'plux', text: 'I can guide you on {goal}, but can’t plan it week by week yet.' },
  sharpenGuide: { moment: 'plux', text: 'Pick a goal to plan week by week, or keep {goal} as guidance.' },
  sharpenKeep: { moment: 'button', text: 'Keep this goal' },
  sharpenAsk: { moment: 'plux', text: '“Not sure” is a real answer. Which should your first plan lean on? Switch any time.' },

  /* a strength first, then its test-out (PRD v2 03c §3.1, LOOP-23, QOL-01) */
  teachAsk: { moment: 'plux', text: 'What’s one topic you could teach a junior right now?' },
  teachHint: { moment: 'label', text: 'Pick one, or type it' },
  teachNone: { moment: 'button', text: 'Nothing yet' },
  teachOffer: { moment: 'plux', text: '{n} questions on {topic}. Pass them and it’s proven on day one.' },
  teachGo: { moment: 'button', text: 'Prove it' },
  teachLater: { moment: 'button', text: 'Not now' },
  teachProven: { moment: 'celebration', text: '{topic}: proven. You hold a proof before telling me a single plan.' },
  teachClose: { moment: 'plux', text: '{right_n} of {n} on {topic}. It starts your trail as in progress.' },
  teachFresh: { moment: 'plux', text: '{topic} starts at the beginning, then. Good to know before planning.' },
  teachNoneSaid: { moment: 'plux', text: 'Fine. Your first lesson is a {lesson_mins}-minute one, with a check at the end.' },
  teachUnknown: { moment: 'plux', text: 'I can’t check that one yet. Pick the closest, or skip.' },

  /* the check (contract: check/next, check/answer, check/skip) */
  checkOffer: { moment: 'plux', text: '{rapid_secs} seconds, about {rapid_n} questions. I’m finding where to start, not grading you.' },
  checkGo: { moment: 'button', text: 'Start the check' },
  checkSkip: { moment: 'button', text: 'Not now' },
  checkSkipped: { moment: 'plux', text: 'Skipped. I’ll check as we go instead.' },
  checkFirst: { moment: 'plux', text: '“Don’t know” is a real answer. It saves us both time.' },
  checkWhere: { moment: 'label', text: '{subject} · {at} of {n}' },
  checkGuess: { moment: 'label', text: 'Just a guess' },
  checkRight: { moment: 'plux', text: 'Right.' },
  checkWrong: { moment: 'miss', text: 'Not this time. The answer: {answer}.' },
  checkDont: { moment: 'plux', text: 'Noted. Your plan will cover it.' },
  checkNext: { moment: 'button', text: 'Next' },
  checkDone: { moment: 'plux', text: 'Done. {right_n} of {asked_n} right. Week one starts on {gap}.' },
  checkClean: { moment: 'celebration', text: '{right_n} of {asked_n} right. I’ll start you a step further on.' },

  /* time and voice (contract steps: time, voice) */
  timeAsk: { moment: 'plux', text: 'How much time a week can you give this? A rough number works.' },
  timeHours: { moment: 'label', text: 'Hours a week' },
  timeSession: { moment: 'label', text: 'One sitting' },
  timeLearn: { moment: 'label', text: 'Learns best by' },
  timeGo: { moment: 'button', text: 'Set the week' },
  weekSet: { moment: 'plan', text: 'Week set: {hours} h, {session} min at a time' },
  voiceAsk: { moment: 'plux', text: 'Last setting. How should I sound when you get one right?' },
  voiceGo: { moment: 'button', text: 'Use this voice' },

  /* the pass's own words: optional, theirs */
  aboutAsk: { moment: 'plux', text: 'Anything for your pass? A hobby, a habit, a hill you’d defend.' },
  aboutHint: { moment: 'label', text: 'Optional. Only what you’d show a friend' },
  aboutSkip: { moment: 'button', text: 'Skip this' },
  aboutKept: { moment: 'plux', text: 'On your pass. Tap the line to try another.' },
  passAgain: { moment: 'button', text: 'Another line' },

  /* finish and the wait (contract: finish, then the reveal) */
  finishAsk: { moment: 'plux', text: 'That’s you, {name}. Ready for day one?' },
  finishGo: { moment: 'button', text: 'Build the plan' },
  finishFailed: { moment: 'plux', text: 'I couldn’t save your answers just now. Try again?' },
  finishRetry: { moment: 'button', text: 'Try again' },
  finishStuck: { moment: 'plux', text: 'Still not saving. Keep this page open, wait a few minutes, then try again.' },
  loadSave: { moment: 'loading', text: 'Saving your answers' },
  loadChecked: { moment: 'loading', text: 'Placing {subjects_n} checked subjects' },
  loadWeek: { moment: 'loading', text: 'Building week one around {subject}' },
  loadHours: { moment: 'loading', text: 'Fitting it into {hours} hours' },
  loadToday: { moment: 'loading', text: 'Laying out Today, easy one first' },

  /* the pass's captions: what just changed on it */

  /* composer and edges */
  typeHint: { moment: 'label', text: 'Type, or tap above' },
  typeTap: { moment: 'plux', text: 'Tap one of these, or say it another way.' },
  send: { moment: 'button', text: 'Send' },
  skipIntro: { moment: 'label', text: 'Tap to skip' }
} satisfies Record<string, { moment: Moment; text: string; fixed?: string[] }>

export type CopyId = keyof typeof DECK

/** `fixed`: numbers that are product rules (the contract's age floor), which the lint allows. */

/** Fills `{slots}`. A missing slot stays visible, so a gap shows up in review instead of reading as blank. */
export function t(id: CopyId, slots: Record<string, string | number> = {}) {
  return DECK[id].text.replace(/\{(\w+)\}/g, (m, k: string) => (k in slots ? String(slots[k]) : m))
}
