---
id: note_course_compiler_shift_reduce_parsing
title: Shift-reduce parsing and handles
graph: cs
course_code: CSX22
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: shift_reduce, w: 0.70}
  - {skill: parser_conflicts, w: 0.30}
sources:
  - title: GNU Bison Manual, The Bison Parser Algorithm
    url: https://www.gnu.org/software/bison/manual/html_node/Algorithm.html
    licence: GNU Free Documentation License (reference link)
  - title: GNU Bison Manual, Shift/Reduce Conflicts
    url: https://www.gnu.org/software/bison/manual/html_node/Shift_002fReduce.html
    licence: GNU Free Documentation License (reference link)
---

A bottom-up parser starts with the tokens it reads and builds larger grammar phrases until it recognizes the start symbol. A shift moves the next input token onto the stack. A reduction replaces symbols near the top of the stack that match a production's right side with the nonterminal on its left side. For example, reducing by `F → id` replaces an identifier token with the grammar symbol `F`. Shifting consumes input. Reducing can change the stack without reading another input token.

## Decide when to reduce

A handle is the occurrence of a production's right side that must be reduced to reverse the next step of a rightmost derivation. Matching the spelling of a production's right side is insufficient to identify a handle. The surrounding grammar context determines whether that occurrence can be reduced at this point. In an LR parser, the stack's current state and the next input token select an action from a table. A reduction pops the matching symbols and their states, then consults the goto table using the exposed state and the resulting nonterminal. Semantic actions can construct a syntax tree while these reductions happen.

A shift/reduce conflict occurs when the parsing strategy allows shifting the next token or reducing the current stack suffix. A reduce/reduce conflict occurs when more than one reduction is allowed. Operator precedences and associativities can resolve some conflicts. A grammar rewrite can make the intended structure explicit. Examine the state and lookahead that trigger the conflict before changing the grammar. A successful table build alone gives no assurance that a particular expression has the intended interpretation.

## Worked example

Take the grammar `S → id + id | id` and the input `id + id`. After shifting the first `id`, the stack suffix could match `S → id`. The `+` lookahead shows that this reduction would be premature. The parser shifts `+` and the second `id`, then reduces all three symbols to `S`. It can accept once it has recognized the start symbol and reached the end of the input. For the input `id` alone, an end-of-input lookahead after the first shift instead permits `S → id`.

Now consider `E → E + E | id` with repeated additions. After recognizing `E + E`, a lookahead of `+` can allow either grouping, causing a conflict. If addition should associate to the left, a grammar such as `E → E + id | id` expresses that grouping directly for this grammar's only operator.

## Check yourself

Why is `id +` invalid in the first grammar? The next symbol must be another `id` to complete the longer production. End of input cannot complete it, and the shorter production alone cannot account for the `+` already read.

Further reading [the parser algorithm](https://www.gnu.org/software/bison/manual/html_node/Algorithm.html) and [shift/reduce conflicts](https://www.gnu.org/software/bison/manual/html_node/Shift_002fReduce.html).
