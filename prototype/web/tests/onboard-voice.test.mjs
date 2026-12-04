// Onboarding by voice (2026-11-30): every visible control answers to its label. Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { hoursFrom, interpret, nameFrom } from "../lib/speech/onboard-voice.ts"

const next = { id: "next", label: "Continue", kind: "button", role: "next" }
const back = { id: "back", label: "Back", kind: "button", role: "back" }

test("global words find their buttons", () => {
  assert.deepEqual(interpret("Next.", "who", [next, back]), { do: "click", targets: [next], why: "next" })
  assert.equal(interpret("aage chalo", "who", [next]).targets[0], next)
  assert.equal(interpret("go back", "who", [next, back]).targets[0], back)
  assert.equal(interpret("phir se bolo", "who", [next]).do, "repeat")
  assert.equal(interpret("what can I say?", "who", [next]).do, "help")
  assert.equal(interpret("next", "who", [{ ...next, disabled: true }]).do, "none") // a disabled Continue isn't pressed
})

test("consent: 'I agree' ticks both boxes, it doesn't move on", () => {
  const a = { id: "adult", label: "I'm 18 or over", kind: "check", role: "consent", checked: false }
  const k = { id: "keep", label: "Keep my answers so my plan can use them", kind: "check", role: "consent", checked: false }
  const out = interpret("Yes, I agree.", "meet", [a, k, { ...next, label: "Start" }])
  assert.equal(out.do, "click")
  assert.deepEqual(out.targets.map((t) => t.id), ["adult", "keep"])
})

test("the name step takes a name, not a sentence", () => {
  assert.equal(nameFrom("My name is riya."), "Riya")
  assert.equal(nameFrom("mera naam Arjun hai"), "Arjun")
  assert.equal(nameFrom("I'm asha k"), "Asha K")
  assert.equal(nameFrom("riya123"), null)
  const box = { id: "name", label: "First name or nickname", kind: "input", role: "name" }
  assert.deepEqual(interpret("My name is Riya", "who", [box, next]), { do: "fill", target: box, value: "Riya" })
})

test("say what you see: a label, a run inside a long label, an ordinal", () => {
  const sde = { id: "g1", label: "Software Engineer Build software: data structures, algorithms, systems", kind: "option" }
  const ai = { id: "g2", label: "AI Engineer Build with AI: the maths, machine learning and the models", kind: "option" }
  assert.equal(interpret("build software", "goals", [sde, ai, next]).targets[0], sde)
  assert.equal(interpret("I want machine learning", "goals", [sde, ai, next]).targets[0], ai)
  assert.equal(interpret("the second one", "goals", [sde, ai, next]).targets[0], ai)
  assert.equal(interpret("doosra wala", "goals", [sde, ai, next]).targets[0], ai)
})

test("numbers: semesters and hours", () => {
  const sems = [1, 2, 3, 4, 5, 6].map((n) => ({ id: `s${n}`, label: `Semester ${n}`, kind: "option" }))
  assert.equal(interpret("fifth semester", "background", [...sems, next]).targets[0].id, "s5")
  assert.equal(interpret("semester one", "background", [...sems, next]).targets[0].id, "s1")
  const hours = { id: "hours", label: "Hours a week", kind: "input", role: "hours" }
  assert.deepEqual(interpret("six hours a week", "time", [hours, next]), { do: "fill", target: hours, value: "6" })
  assert.equal(hoursFrom("25 minutes"), null)
  const s25 = { id: "s25", label: "25 min, one focused block", kind: "option" }
  const s15 = { id: "s15", label: "15 min, a bus ride", kind: "option" }
  assert.equal(interpret("25 minutes", "time", [hours, s15, s25, next]).targets[0], s25)
})

test("claims: the subject and the level together pick one toggle", () => {
  const t = (subj, lv) => ({ id: `${subj}-${lv}`, label: `${subj} ${lv}`, kind: "option" })
  const all = [t("Data Structures", "A little"), t("Data Structures", "Comfortable"), t("Operating Systems", "A little"),
               t("Operating Systems", "Comfortable")]
  assert.equal(interpret("comfortable with data structures", "claims", [...all, next]).targets[0].id, "Data Structures-Comfortable")
  const which = interpret("comfortable", "claims", [...all, next])
  assert.equal(which.do, "which") // two subjects: ask which, never guess
  assert.equal(which.targets.length, 2)
})

test("the quiz: letters, don't know, check my answer", () => {
  const opts = ["A. O(n)", "B. O(log n)", "C. O(1)"].map((l, i) => ({ id: `o${i}`, label: l, kind: "option" }))
  const dk = { id: "dk", label: "Don't know", kind: "button", role: "dontknow" }
  const check = { id: "go", label: "Check my answer", kind: "button", role: "next" }
  assert.equal(interpret("B", "check", [...opts, dk, check]).targets[0].id, "o1")
  assert.equal(interpret("option c", "check", [...opts, dk, check]).targets[0].id, "o2")
  assert.equal(interpret("pata nahi", "check", [...opts, dk, check]).targets[0], dk)
  assert.equal(interpret("that's my answer", "check", [...opts, dk, check]).targets[0], check)
})

test("the guide's read-back takes a spoken yes", () => {
  const yes = { id: "y", label: "Yes", kind: "button", role: "yes" }
  assert.equal(interpret("haan", "time", [yes, next]).targets[0], yes)
})

test("nothing matching: the guide reads free words on its steps, elsewhere it's a no-match", () => {
  assert.deepEqual(interpret("I can do maybe an hour on weekdays", "time", [next], ["time"]),
                   { do: "guide", text: "I can do maybe an hour on weekdays" })
  assert.equal(interpret("purple elephants", "background", [next], ["time"]).do, "none")
})
