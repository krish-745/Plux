// Onboarding by voice (2026-11-30): "say what you see". Every visible control answers to its own label, the
// pattern of Apple Voice Control and Windows Voice Access, and what WCAG 2.5.3 (label in name) promises. The page
// collects the step's controls (start/page.tsx voiceTargets); this decides what an utterance means. Pure: no DOM,
// no React. Tested in tests/onboard-voice.test.mjs.
//
// Deterministic on purpose, like api/voice/grammar.py: whole words only, no fuzzy matching. A label matches when
// every one of its words was said ("comfortable with data structures" picks "Data Structures: Comfortable"), or
// when the words said are a run inside a longer label ("build software" picks "Build software: data structures,
// algorithms…"). A tie asks which one; nothing matching says what you can say instead.

export type Kind = "button" | "option" | "check" | "input"
export type Role = "next" | "back" | "skip" | "dontknow" | "consent" | "name" | "hours" | "yes" | "change"
export type Target = {
  id: string
  label: string
  kind: Kind
  role?: Role
  checked?: boolean
  disabled?: boolean
}

export type Act =
  | { do: "click"; targets: Target[]; why: "picked" | "next" | "back" | "skip" | "dontknow" | "consent" | "yes" }
  | { do: "fill"; target: Target; value: string }
  | { do: "which"; targets: Target[] } // more than one label matched
  | { do: "repeat" }
  | { do: "stop" }
  | { do: "help" }
  | { do: "guide"; text: string } // free words on a step the guide can read (goals, sharpen, time)
  | { do: "none" }

const NUMBER_WORDS: Record<string, string> = {
  two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10",
  eleven: "11", twelve: "12", fifteen: "15", twenty: "20", thirty: "30", forty: "40",
  first: "1", second: "2", third: "3", fourth: "4", fifth: "5", sixth: "6", seventh: "7", eighth: "8",
  "1st": "1", "2nd": "2", "3rd": "3", "4th": "4", "5th": "5", "6th": "6", "7th": "7", "8th": "8",
  ek: "1", teen: "3", char: "4", chaar: "4", paanch: "5", panch: "5", chhe: "6", saat: "7", aath: "8",
  pehla: "1", pehli: "1", doosra: "2", dusra: "2", doosri: "2", teesra: "3", tisra: "3",
}
const UNITS: Record<string, string> = { h: "hours", hr: "hours", hrs: "hours", hour: "hours", ghante: "hours",
  ghanta: "hours", mins: "min", minute: "min", minutes: "min" }
// words that carry no choice: dropped before matching
const STOP = new Set(["the", "a", "an", "i", "i'm", "im", "want", "would", "like", "to", "please", "my", "is", "it",
  "of", "for", "with", "in", "on", "and", "um", "umm", "uh", "hmm", "okay", "ok", "so", "pick", "choose", "select",
  "go", "mujhe", "hai", "chahiye", "wala", "wali", "one", "option", "number", "per", "week", "each", "time", "about",
  "around", "know", "how", "well", "you", "your", "me", "that", "this"])

export function words(text: string): string[] {
  return text
    .toLowerCase()
    .replace(/[’]/g, "'")
    .replace(/(\d+)(h|hrs?|min|mins)\b/g, "$1 $2")
    .replace(/\b(option|number|semester|answer) one\b/g, "$1 1") // "one" alone stays a word: "the second one"
    .replace(/[^\p{L}\p{N}\s']/gu, " ")
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => NUMBER_WORDS[w] ?? UNITS[w] ?? w)
}
const content = (ws: string[]) => ws.filter((w) => !STOP.has(w))

const PHRASES: [RegExp, Act["do"] | "next" | "back" | "skip" | "dontknow" | "submit" | "consent" | "yes" | "change"][] = [
  [/^(next|continue|aage|aage chalo|go on|go ahead|start|carry on|done|that's it|thats it)$/, "next"],
  [/^(back|go back|previous|peeche|pichhe)$/, "back"],
  [/^(skip|skip it|skip this|skip for now|chhodo|later)$/, "skip"],
  [/^(i don't know|i dont know|don't know|dont know|no idea|pata nahi|pata nahin|nahi pata|not sure)$/, "dontknow"],
  [/^(submit|check|check it|check my answer|that's my answer|thats my answer|final answer|lock it)$/, "submit"],
  [/^(repeat|say that again|again|phir se bolo|pardon|come again)$/, "repeat"],
  [/^(stop|stop talking|quiet|chup|shh)$/, "stop"],
  [/^(help|what can i say|what do i say|options|what are the options)$/, "help"],
  [/^(yes i agree|i agree|agree|yes|yeah|haan|haan i agree|ha|sure|ok i agree|okay i agree)$/, "consent"],
  [/^(change|change it|no change it|that's wrong|thats wrong|galat)$/, "change"],
]

const NAME_LEAD = /^(my name is|my name's|i am|i'm|im|call me|it's|its|this is|mera naam|main|naam)\s+/i
const NAME_TAIL = /\s+(hai|hoon|hu|here)$/i

/** "my name is riya sharma" -> "Riya Sharma"; null if there's nothing name-like (digits, @, too long). */
export function nameFrom(utterance: string): string | null {
  let t = utterance.trim().replace(/[.!?,]+$/g, "")
  t = t.replace(NAME_LEAD, "").replace(NAME_TAIL, "").trim()
  if (!t || /[0-9@]/.test(t)) return null
  const ws = t.split(/\s+/).slice(0, 3)
  if (ws.length > 3) return null
  return ws.map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()).join(" ")
}

/** "six hours a week" -> 6, "half an hour" -> null (not hours a week), "10" -> 10. */
export function hoursFrom(utterance: string): number | null {
  const ws = words(utterance)
  const i = ws.findIndex((w) => /^\d+$/.test(w))
  if (i < 0) return null
  if (ws[i + 1] === "min") return null
  const n = Number(ws[i])
  return n >= 1 && n <= 40 ? n : null
}

function phrase(u: string) {
  const n = words(u).join(" ")
  for (const [re, what] of PHRASES) if (re.test(n)) return what
  return null
}

/** How well a label matches what was said: 2 every label word was said, 1 what was said is a run inside the
 *  label, 0 no match. Only content words count. */
export function score(label: string, said: string[]): number {
  const lw = content(words(label))
  const sw = content(said)
  if (!lw.length || !sw.length) return 0
  if (lw.every((w) => sw.includes(w))) return 2 + lw.length / 100 // more words matched wins a tie
  const joined = ` ${lw.join(" ")} `
  if (sw.length >= 1 && joined.includes(` ${sw.join(" ")} `)) return 1 + sw.length / 100
  return 0
}

const LETTER = /^(?:option |answer )?([a-h])$/

export function interpret(utterance: string, step: string, targets: Target[], guideSteps: string[] = []): Act {
  const live = targets.filter((t) => !t.disabled)
  const role = (r: Role) => live.find((t) => t.role === r)
  const said = words(utterance)
  if (!said.length) return { do: "none" }
  const p = phrase(utterance)
  if (p === "repeat" || p === "stop" || p === "help") return { do: p }
  if (p === "next" || p === "submit") {
    const t = role("next")
    return t ? { do: "click", targets: [t], why: "next" } : { do: "none" }
  }
  if (p === "back") {
    const t = role("back")
    return t ? { do: "click", targets: [t], why: "back" } : { do: "none" }
  }
  if (p === "skip") {
    const t = role("skip") ?? live.find((x) => /\bskip\b/i.test(x.label))
    if (t) return { do: "click", targets: [t], why: "skip" }
  }
  if (p === "dontknow") {
    const t = role("dontknow")
    if (t) return { do: "click", targets: [t], why: "dontknow" }
  }
  if (p === "consent" || p === "yes") {
    const boxes = live.filter((t) => t.role === "consent" && !t.checked)
    if (step === "meet" && boxes.length) return { do: "click", targets: boxes, why: "consent" }
    const y = role("yes") // the guide's read-back: "You said … Right?"
    if (y) return { do: "click", targets: [y], why: "yes" }
  }
  if (p === "change") {
    const c = role("change")
    if (c) return { do: "click", targets: [c], why: "picked" }
  }

  // a quiz letter: "B", "option c"
  const letter = said.join(" ").match(LETTER)
  if (letter) {
    const L = letter[1].toUpperCase()
    const t = live.find((x) => (x.kind === "option" || x.kind === "check") && x.label.trim().startsWith(`${L}.`))
    if (t) return { do: "click", targets: [t], why: "picked" }
  }

  // inputs: the name, the hours
  const nameBox = role("name")
  if (nameBox) {
    const n = nameFrom(utterance)
    if (n) return { do: "fill", target: nameBox, value: n }
  }
  const hoursBox = role("hours")
  if (hoursBox && said.includes("hours")) {
    const h = hoursFrom(utterance)
    if (h !== null) return { do: "fill", target: hoursBox, value: String(h) }
  }

  // an ordinal among the choices: "the second one", "number 3", "doosra"
  const choices = live.filter((t) => t.kind === "option" || t.kind === "check")
  const ord = said.join(" ").match(/^(?:the )?(\d)(?:st|nd|rd|th)?(?: one| option| wala| wali)?$/) ??
    said.join(" ").match(/^(?:option|number) (\d)$/)
  if (ord && choices.length) {
    const t = choices[Number(ord[1]) - 1]
    if (t) return { do: "click", targets: [t], why: "picked" }
  }

  // say what you see
  const scored = live
    .filter((t) => t.kind !== "input" && t.role !== "back")
    .map((t) => ({ t, s: score(t.label, said) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s)
  if (scored.length) {
    const best = scored[0].s
    const top = scored.filter((x) => Math.floor(x.s) === Math.floor(best) && Math.abs(x.s - best) < 0.005)
    if (top.length === 1) return { do: "click", targets: [top[0].t], why: top[0].t.role === "next" ? "next" : "picked" }
    return { do: "which", targets: top.slice(0, 3).map((x) => x.t) }
  }
  if (guideSteps.includes(step) && said.length >= 2) return { do: "guide", text: utterance.trim() }
  return { do: "none" }
}

/** Two or three things to say on this step, for the "Try saying" hint: the step's own words first. */
export function hints(step: string): string[] {
  const H: Record<string, string[]> = {
    meet: ["I agree", "next"],
    who: ["My name is Riya", "next"],
    background: ["semester 5", "next"],
    goals: ["build software", "the second one"],
    sharpen: ["the first one", "keep it open"],
    claims: ["comfortable with data structures", "next"],
    check: ["B", "I don't know", "check my answer"],
    time: ["6 hours", "25 minutes", "next"],
    voice: ["warm and encouraging", "build my plan"],
  }
  return H[step] ?? ["next", "back"]
}
