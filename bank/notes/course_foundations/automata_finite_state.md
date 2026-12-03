---
id: note_course_automata_finite_state
title: Designing a DFA and converting an NFA
graph: cs
course_code: CSX11
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: strings_languages, w: 0.10}
  - {skill: dfa, w: 0.45}
  - {skill: nfa_to_dfa, w: 0.35}
  - {skill: dfa_minimization, w: 0.10}
sources:
  - title: Deterministic finite automaton, formal definition
    url: https://en.wikipedia.org/wiki/Deterministic_finite_automaton
    licence: CC BY-SA 4.0
  - title: Powerset construction, epsilon transitions and reachable subsets
    url: https://en.wikipedia.org/wiki/Powerset_construction
    licence: CC BY-SA 4.0
---

A language is a set of finite strings over a specified alphabet. The empty string has length zero and can be a member of a language. A deterministic finite automaton, or DFA, reads one symbol at a time and has exactly one next state for each combination of state and alphabet symbol. Acceptance depends on the state after the entire string has been read. If acceptance requires more input, mark the state as nonaccepting even when it can later reach an accepting state.

## Explain what each state means

Choose the minimum information you need to remember about the prefix already read. State a rule describing that information for every state. Then check the start state, the update for every symbol, and whether each state should accept. This turns an informal state diagram into an induction proof about all input strings. Include a dead state when a prefix can never be repaired and the transition function must remain total.

A nondeterministic automaton can have several outgoing transitions for one symbol. An epsilon transition consumes no symbol. The automaton accepts whenever some run reaches an accepting state after all input has been read. Start the conversion to a DFA with the epsilon closure of the nondeterministic start state. For each reachable subset and each symbol, collect the destinations of all matching transitions, then take their epsilon closure. That subset becomes the deterministic destination. A subset accepts if it contains any accepting state. The empty subset makes a self-loop on every input when no nondeterministic run remains.

## Worked example

Build a DFA over `{0,1}` for strings ending in `01`. Use state A when the longest suffix that is a prefix of `01` has length zero. Use B when that suffix is `0` and C when it is `01`. Start at A and accept only C.

| State | Read 0 | Read 1 |
| --- | --- | --- |
| A | B | A |
| B | B | C |
| C | B | A |

The string `1001` moves through A, A, B, B, C, so it is accepted. After `010`, the state is B and the string is rejected, although it had reached C earlier. This illustrates why you must read the entire string. State C differs from the other two because the empty continuation already distinguishes it. Appending `1` distinguishes A from B, so the three states cannot be merged.

## Check yourself

An NFA starts in $s$, can move from $s$ to $t$ on epsilon, and from $t$ to the accepting state $u$ on `1`. There are no other transitions. The deterministic start state is `{s,t}`, input `1` reaches `{u}`, and a further `1` reaches the empty subset.

Further reading [the DFA definition](https://en.wikipedia.org/wiki/Deterministic_finite_automaton) and [the powerset construction](https://en.wikipedia.org/wiki/Powerset_construction).
