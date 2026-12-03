---
id: I001
type: insight
date: 2026-11-12
owner: tech-pm
written_for: tech-pm
stream: 2
links: [docs/product/scope.md, docs/product/students.md, docs/product/measures-risks-decisions.md, docs/PS.md]
status: proposal, not yet agreed
---

# How to build the 60 synthetic profiles, informed by the first 9 interviews

**Source:** 9 interview personas from 9–10 Nov (IDs P001–P009). The persona file stays outside the repo because it has names. Every field in it is self-declared, and none is assessed. Small sample: treat the patterns below as directions, not proportions.

**Where the 60 stand now:** only a plan. `docs/product/scope.md:27` sets the number, `:34` lists the edge cases and `docs/product/measures-risks-decisions.md:18` sets the eval target (plans valid for all 60, every run). PS section 4 (`docs/PS.md:156-190`) defines the format. No profile, seed or evals folder exists yet, and no method for making them is written down.

## Findings

1. **Goals go beyond our 4 journeys.** Of the 9: 4 tech/AI, 3 finance/consulting, 2 civil services. None aimed at higher studies or a startup (gaps in the interviews, not evidence of absence). Product.md's journeys cover only tech, product and design.
2. **Branches go beyond the MVP programmes.** Interviewees came from EE, Engineering Physics, Civil and Economics; the MVP covers CS and Mechanical.
3. **Evidence is weak by default.** All 9 profiles are self-declared, and 4 of 9 didn't give a CPI.
4. **Consistency is the common pain**, more than difficulty: stop-start, dormant, or restarting courses (5 of 9).

## Proposal

### Dimensions to vary (on top of the PS list: year, branch, CGPA, courses, goals, time, preferences)

| Dimension | Values | Seen in |
| --- | --- | --- |
| Evidence strength | all self-declared / some assessed / CPI not given | all; P005, P007, P008, P009 |
| Budget | free only / small paid / no limit | P001, P004, P008 |
| Consistency | steady / stop-start / serial restarter / dormant | P001, P004, P005, P007, P009 |
| Schedule disruptor | none / leadership-role meetings / exam season / heavy class hours | P001, P003, P007 |
| Goal certainty | clear / dual with fallback / undecided | P001, P005, P008 |
| Resource style | text-first / video-only / maths-first / code-first / AI-generated practice | P002, P008, P009, P004 |
| AI tool use | none / study aid / writes assignments | P006, P008 |
| Motivation | intrinsic / wants rewards | P007 |
| Goal type | the 4 journeys / finance-consulting / civil services / higher studies / startup | all |
| Programme | in MVP (CS, Mech) / outside MVP | all |

### Edge cases to add (on top of `docs/product/scope.md:34`)

1. Dual goal with a fallback
2. Strong skill abandoned
3. Serial course restarter; drops long content
4. Schedule must adapt to leadership-role meetings and deadlines
5. Missing data (undisclosed CPI): the plan works with nulls and never invents values
6. Strong tool skill while core courses are neglected
7. Academic-integrity risk: AI writes assignments
8. Burnout risk: heavy coursework, short on time and money
9. Language or accent barrier with video content
10. Needs mixed resources (maths plus implementation)
11. Goal outside the supported journeys

P002 is a real case of the PS edge case "interest that conflicts with evidence".

### Making the 60

| Group | Count | How |
| --- | --- | --- |
| Anchors | 12 | One anonymised profile per interview persona (nulls kept), plus the 3 named students in `docs/product/students.md` |
| Coverage | ~24 | Pairwise covering design over the dimensions above (e.g. `allpairs`), not the full product (hundreds of combinations) |
| Edge cases | ~18 | 2 per edge case, combined where it makes sense; spread across goal types |
| Interview gaps | ~6 | Higher studies and startup, until interviews cover them |

Every profile follows the PS section 4 format, marks each field `self_declared` or `assessed` (PS line 60), and carries `synthetic: true` and `derived_from: P00x` (`docs/product.md`: synthetic data is labelled as synthetic).

### Eval additions for tech-pm to consider

- **Plans valid for all 60:** this target already exists (`docs/product/measures-risks-decisions.md:18`).
- **Honesty on unsupported goals:** goals outside the journeys get an honest statement of what isn't supported, never a forced tech plan.
- **No made-up data:** profiles with null data get no invented numbers.
- **Adapts to schedule disruptors:** plans for disruptor profiles leave room around the blocked periods.

## Open for tech-pm and the tech lead

- Agree the dimensions and counts, then write `evals/` specs that use them.
- Product lead: whether finance, civil services, higher studies and startup become journeys, or stay "honestly unsupported". This affects `docs/product/scope.md`.
- More interviews targeting the gaps (higher studies, startup, Year 1, Year 4).
