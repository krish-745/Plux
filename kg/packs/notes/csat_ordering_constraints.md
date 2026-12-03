---
id: note_csat_ordering_constraints
title: Solving Ordering Constraints
map_key: notes_csat
licence: CC BY 4.0
as_of: 2026-12-03
---

# Solving Ordering Constraints

Ordering problems ask which sequences satisfy a set of conditions. Start by listing the items and translating each condition into a relation: “A before B” is A < B, while “C immediately follows D” is the stronger condition D-C. Keep these meanings distinct; being somewhere earlier does not mean being adjacent.

Build one or more candidate orders, then prune them against every rule. A compact chain can combine relations: if A is before B and B is before C, then A is before C. When a rule is conditional, such as “if D is first, then E is last,” apply it only in a candidate where its trigger is true. To test whether a proposed order is possible, verify all rules; to determine what must be true, compare all surviving orders rather than relying on a single example.

## Worked example

Four displays—A, B, C, and D—are placed in a row. A must appear before C, and D must be immediately before B. Treat D-B as one block while building candidate orders. A-C-D-B works: A is before C, and D is next to B. D-B-A-C also works, with the pair at the beginning and A before C at the end. The pair can occupy either end, but its members must stay adjacent in that order. Check every relation explicitly before accepting an arrangement.

## Check yourself

Three tasks—P, Q, and R—are scheduled one per day from Monday through Wednesday. P must be earlier than R, and Q must be on Monday. Which order satisfies both rules?

A. Q, P, R
B. P, R, Q
C. R, Q, P
D. P, Q, R

### Answers

A. Q, P, R satisfies both rules: Q is on Monday, and P appears before R. B puts Q last; C puts R before P; D puts P on Monday instead of Q. Translate each condition into a check and evaluate every proposed sequence against both checks. This method catches answers that satisfy only the most noticeable rule.
