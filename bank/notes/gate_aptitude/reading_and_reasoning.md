---
id: note_gate_aptitude_reading_and_reasoning
title: Reading Comprehension and Verbal Reasoning
graph: cs
covers:
  - skill: reading_comprehension
    w: 0.5
  - skill: x_verbal_reasoning
    w: 0.5
sources:
  - title: Purdue Online Writing Lab — Argument and Logic
    url: https://owl.purdue.edu/owl/general_writing/academic_writing/logic_in_argumentative_writing/
    licence: "Purdue OWL: cited, not quoted"
  - title: GATE General Aptitude — Verbal Aptitude Reference
    url: https://gate2025.iitr.ac.in/
    licence: "Official syllabus: cited, not quoted"
---

Reading comprehension and verbal reasoning test whether you can separate what a short passage actually establishes from what merely sounds plausible in everyday life. Most wrong answers fail for one of two reasons: they stretch the scope beyond the text, or they confuse a necessary condition with a sufficient one.

## 1. Read the passage for structure, not isolated details

Before looking at the choices, identify three parts in any 100–200 word paragraph:

- **Main claim (conclusion):** What the author wants you to accept—often introduced by *therefore*, *thus*, *consequently*, or *this shows that*.
- **Evidence (premises):** The facts, measurements, or observations offered in support.
- **Qualifier or contrast:** Words such as *however*, *only if*, *except when*, or *rarely* that narrow the claim. Wrong options almost always drop these qualifiers.

## 2. Distinguish inference, assumption, and trap options

Aptitude questions use precise labels that mean different things:

- **Supported inference:** A statement that must be true if the passage is true. Avoid extremes like *always*, *never*, *all*, or *proves* unless the passage states them directly.
- **Necessary assumption:** An unstated premise the argument relies on. Test a candidate assumption by negating it: if negating it breaks the argument's conclusion, it is a required assumption.
- **Weakener vs. strengthener:** A weakener gives an alternative cause or counterexample that leaves the premises true while making the conclusion less likely. A strengthener rules out an alternative explanation.
- **Out-of-scope trap:** A statement that is true in the real world or repeats words from the passage, yet says nothing that follows from the given premises.

## 3. Watch conditional statements (`if` vs. `only if`)

Formal verbal reasoning often hinges on directionality:

- *"If A, then B"* (`A → B`) guarantees `B` whenever `A` holds. Its valid contrapositive is *"If not B, then not A"* (`¬B → ¬A`). It does **not** imply *"If B, then A"* (`B → A`) or *"If not A, then not B"*.
- *"A only if B"* means `B` is necessary for `A`—so `A → B`, **not** `B → A`.
- *"No X are Y"* is symmetric (`No Y are X`), whereas *"All X are Y"* is not (*All Y are X* is invalid).

## Worked example

**Passage:** *"Remote code reviews cut average defect rates in teams that already maintain automated test suites. However, in teams without automated tests, adding mandatory remote reviews increased turnaround time without lowering defect counts. Therefore, remote review alone is not enough to improve software quality across every team."*

**Question:** Which statement can be most reliably inferred from the passage?
(A) Automated test suites guarantee zero defects in any team.
(B) Adding mandatory remote reviews always lowers defect rates.
(C) Remote reviews can lengthen turnaround time without reducing defects when automated tests are absent.
(D) Teams without automated tests should abolish all code reviews immediately.

**Solution:**
- (A) exaggerates (*guarantee zero defects*) beyond anything in the passage.
- (B) contradicts the second sentence directly.
- (D) is an unsupported policy prescription (*should abolish*).
- **(C)** restates the exact conditional finding from the second sentence without overgeneralising, so **(C)** is correct.

## Check yourself

1. Given *"A deployment proceeds only if all unit tests pass"*, what can you validly conclude if a deployment proceeded?
2. Negation check: an argument states *"Usage rose after we shortened the signup form, so shortening the form caused the rise."* Name one alternative cause that weakens this conclusion.
3. Why is *"All caches are fast; some memory stores are fast; therefore some memory stores are caches"* invalid?

### Answers

1. **All unit tests passed.** (*proceeds → tests pass*; knowing the left side is true guarantees the right side.)
2. **A marketing campaign, seasonal spike, or pricing change occurred at the same time** — offering an alternative cause weakens the single-cause claim.
3. **Middle-term fallacy:** sharing the property *fast* does not force the *memory stores* group to overlap with *caches*.
