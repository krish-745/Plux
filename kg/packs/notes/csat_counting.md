---
id: note_csat_counting
title: Small arrangement counts
map_key: notes_csat
licence: CC BY 4.0
as_of: 2026-12-03
---

For a small arrangement question, decide whether order matters and whether an item can be reused. If order matters and items cannot repeat, count the available choices for each position and multiply them. This is the multiplication principle: every choice in one position pairs with every valid choice in the next. If order does not matter, arrangements that differ only in order represent the same selection and must not be counted repeatedly.

Enumeration is useful for small cases and for checking a formula. Make a list with a consistent structure, ensure every valid outcome appears once, and check that no invalid repeat is included. For larger selections where order does not matter, combinations may be used, but only after confirming that distinct positions are irrelevant. Label objects distinctly even if their descriptions seem similar. A sanity check compares the count with an upper bound: allowing reuse cannot produce fewer outcomes than forbidding it under the same ordered setup.

## Worked example

An invented interview-setting scenario asks how many ways to place three different books into three ordered display positions when five books are available and each book can be used once. There are five choices for the first position, four remaining choices for the second, and three for the last. Thus there are 5 × 4 × 3 = 60 arrangements. One can verify this by listing each first book with all ordered pairs from the four remaining books; each block has 4 × 3 outcomes, and there are five blocks. The example is original practice.

## Check yourself

Six different volunteers are available for two distinct roles, coordinator and recorder. Each person can take at most one role. How many assignments are possible? Explain why switching the two people changes an assignment.

### Answers

There are six choices for coordinator and five remaining choices for recorder, giving 6 × 5 = 30 assignments. The roles are distinct, so swapping who coordinates and who records gives a different assignment. These invented names describe roles only; no person or organization is referenced.
