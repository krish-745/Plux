"""Deterministic medium and hard checks for T193 missing CS bands."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c10"
PARTS_BY_BAND = {
    "medium": dict(zip(PARTS, (2, 2, 2, 2), strict=True)),
    "hard": dict(zip(PARTS, (3, 3, 3, 3), strict=True)),
}


def _item(skill, band, n, prompt, answer, independent, method, solution, nudge, step):
    if answer != independent:
        raise ValueError(f"{skill}/{band}/{n}: independent computation disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{n:02d}",
        "family": FAMILY,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "question_text": prompt,
        "answer": str(answer),
        "answer_value": float(answer),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
        "solution": f"{solution} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": PARTS_BY_BAND[band].copy(),
        "difficulty_raw": 8 if band == "medium" else 12,
    }


def _cases(skill, band, rows):
    for n, (prompt, answer, independent, method, solution, nudge, step) in enumerate(rows, 1):
        yield _item(skill, band, n, prompt, answer, independent, method, solution, nudge, step)


def linear_bounded_automata():
    # Configurations: control state × head position × tape contents; the tape bound is linear in input length.
    medium = [
        ("An LBA has 3 control states, a tape alphabet of 2 symbols, and exactly 4 usable tape cells for this input. Count all syntactically possible configurations (every head position and tape string is allowed).", 3 * 4 * 2**4, 3 * 2**4 * 4, "LBA configuration product", "There are 2^4 tape strings, 4 head positions, and 3 control states.", "Count tape contents, head positions, and control states separately.", "Multiply the three independent choices."),
        ("A linear bounded automaton uses at most n+2 cells including end markers. For input length n=5, alphabet size 3, and 2 states, how many configurations are in the full bounded configuration space?", 2 * 7 * 3**7, 7 * (3**7 + 3**7), "bounded configuration space", "The length bound is 5+2=7; there are 3^7 tapes, 7 head positions, and 2 states.", "Include the two end-marker cells in the stated bound.", "Multiply 3^7 tape choices by seven head positions and two states."),
        ("For an LBA with n+1 tape cells, 2 states and alphabet size 2, the input length is n=3. Count the configurations, allowing the head on either end-marker cell.", 2 * 4 * 2**4, 4 * (2**4 + 2**4), "linear-space configuration count", "The tape bound is four cells, so there are 16 contents, four head positions, and two states.", "The question explicitly allows every bounded cell as a head position.", "Use q × tape-length × alphabet^(tape-length)."),
    ]
    hard = [
        ("An LBA uses at most n+2 cells, with q=3 states and alphabet size 2. Input length is 6. A configuration is (state, head position, tape contents). Count them, then divide by 2 because every accepted instance stores only configurations whose first tape cell is 0.", 3 * 8 * 2**7 // 2, (2**6 * 8 * 3), "restricted LBA configuration count", "There are 2^7 tape strings, eight head positions and three states; fixing the first bit halves the tape strings.", "First compute the bounded tape length, then apply the fixed-symbol restriction.", "Of the 2^7 tapes, 2^6 begin with 0; multiply by positions and states."),
        ("A machine has input length 4, tape bound 2n+1, alphabet size 3, and 2 states. Only configurations with the head in one of the n input cells are admissible; count those configurations.", 2 * 4 * 3**9, 8 * 3**9, "LBA bounded-head configuration count", "The bound is nine tape cells, yielding 3^9 tapes; the head is restricted to four input cells and there are two states.", "The tape contents use all nine bounded cells, but head positions have a separate restriction.", "Multiply 3^9 by four allowed head cells and two states."),
        ("An LBA on input length 5 has n+2=7 tape cells, alphabet size 2, and 4 states. The initial tape is fixed, but after a step any of the 2^7 tape strings is possible. Count configurations reachable after the first step if exactly 3 of the 7 head positions are permitted by the transition relation.", 4 * 3 * 2**7, 12 * 128, "one-step LBA configuration envelope", "After the transition, tape contents range over 2^7 strings; multiply by four states and the three permitted head positions.", "The fixed initial tape no longer constrains the post-step tape contents.", "Use the reachable head-position count, not the full tape length."),
    ]
    return list(_cases("linear_bounded_automata", "medium", medium))


def linear_map_definition():
    medium = [
        ("A linear map T:R^2→R^2 is defined by T(e1)=(2,1), T(e2)=(-1,3). Find the second coordinate of T(3e1+2e2).", 3 + 6, 3 * 1 + 2 * 3, "basis-image linear combination", "Linearity gives 3T(e1)+2T(e2)=(4,9), whose second coordinate is 9.", "Expand the input in the given basis before applying T.", "Scale each basis image by its input coefficient and add coordinates."),
        ("For linear T:R^2→R^2 with T(e1)=(1,4) and T(e2)=(3,-2), find the first coordinate of T(-2e1+5e2).", -2 + 15, -2 * 1 + 5 * 3, "linearity on basis vectors", "T(-2e1+5e2)=-2(1,4)+5(3,-2)=(13,-18).", "A linear map preserves scalar multiples and sums.", "Compute the requested coordinate from the two scaled basis images."),
        ("A linear map T:R^3→R has T(e1)=2, T(e2)=-3, T(e3)=5. Evaluate T(4e1-2e2+3e3).", 8 + 6 + 15, 4 * 2 + (-2) * (-3) + 3 * 5, "basis decomposition of a linear map", "By additivity and homogeneity, T(v)=4·2−2·(−3)+3·5=29.", "Apply T to each basis component separately.", "Sum coefficient times image for all three basis vectors."),
    ]
    hard = [
        ("A linear map T:R^3→R^2 satisfies T(e1)=(2,-1), T(e2)=(0,3), T(e3)=(-4,2). For u=2e1-e2+3e3 and v=-e1+4e2+e3, find the second coordinate of T(2u-3v).", 2 * (-2 - 3 + 6) - 3 * (1 + 12 + 2), 2 * (-2 - 3 + 6) - 3 * (1 + 12 + 2), "linearity through nested vector combinations", "First 2u−3v has coefficients 7,−14,3; its image's second coordinate is 7(−1)−14(3)+3(2)=−43.", "Combine the coefficients of u and v before applying T.", "Use T(au+bv)=aT(u)+bT(v), then take the requested coordinate."),
        ("A linear map T:R^2→R^2 sends e1↦(3,-2), e2↦(1,5). Given x=(4,-1), y=(-2,3), find the first coordinate of T(3x+2y).", 3 * (12 - 1) + 2 * (-6 + 3), 3 * (3 * 4 + 1 * -1) + 2 * (3 * -2 + 1 * 3), "linearity and coordinate reconstruction", "3x+2y=(8,3), so T(8,3)=8(3,-2)+3(1,5)=(27,-1).", "Find the combined input coordinates, then express them in the basis.", "Apply T to each coordinate of the combined vector and extract the first output coordinate."),
        ("Let T:R^3→R be linear with T(1,1,0)=1, T(0,1,1)=-2, T(1,0,1)=5. Find T(2,-1,3). Solve for the three standard-basis images first.", 8, 2 * 4 + (-1) * (-3) + 3 * 1, "recovering a linear functional from spanning vectors", "Writing the three given equations for a=T(e1), b=T(e2), c=T(e3) gives a=4,b=−3,c=1; therefore T(2,−1,3)=8.", "Translate each provided vector image into a linear equation in a,b,c.", "Solve the three equations for T(e1), T(e2), T(e3), then evaluate the target vector."),
    ]
    return list(_cases("linear_map_definition", "medium", medium))


def linear_time_selection():
    rows = [
        ("Median-of-medians divides 15 distinct keys into groups [1,2,3,4,5], [6,7,8,9,10], [11,12,13,14,15]. Sort each group, take its median, then select the median of those three medians as pivot. To select global rank 12, what is the local rank passed to the right recursive call?", 12 - (7 + 1), 12 - 8, "median-of-medians grouping and rank recursion", "The group medians are 3, 8, 13, so pivot=8. Seven keys are below it; after removing those and the pivot, global rank 12 becomes local rank 4.", "Find each group median before selecting the pivot among the medians.", "Partition around that pivot, then subtract the seven smaller keys and the pivot from k."),
        ("Median-of-medians groups these 25 distinct keys in the listed rows of five: [2,5,8,11,14], [4,7,10,13,16], [12,15,18,21,24], [1,6,9,17,22], [3,19,20,23,25]. Use each row median, recursively select the median of those medians, then partition the full set. When selecting global rank 20, what is the right-subproblem rank?", 20 - 10, 20 - (sorted([2, 5, 8, 11, 14, 4, 7, 10, 13, 16, 12, 15, 18, 21, 24, 1, 6, 9, 17, 22, 3, 19, 20, 23, 25]).index(10) + 1), "group medians, full partition, and recursive rank", "The row medians are 8,10,18,9,20; their median is 10. Nine input keys are below 10, so rank 20 recurses right as rank 10.", "First choose the pivot from the medians, then count all input keys below that pivot.", "The pivot's global rank is one plus the number of smaller keys; subtract that rank from 20."),
        ("For 35 distinct keys, median-of-medians forms seven groups of five and chooses the fourth group median as pivot. Each group median at or below that pivot certifies three keys at or below the pivot. How many keys are guaranteed to be at or below it?", 4 * 3, 3 + 3 + 3 + 3, "median-of-medians grouping guarantee", "The pivot median and the three lower group medians give four groups; each certifies three keys, for twelve keys at or below the pivot.", "Count qualifying groups, including the pivot's group, before multiplying by three.", "Four certified groups times three keys per group."),
    ]
    return list(_cases("linear_time_selection", "medium", rows))


def loop_invariant_code_motion():
    medium = [
        ("A 6-iteration loop evaluates pure, unchanged 2*p once and sin(c) at two sites each iteration. `x+i` changes with i, and `read_sensor()` has an observable side effect. Hoist every legal invariant site. How many dynamic evaluations are eliminated?", (6 - 1) + 2 * (6 - 1), (6 + 12) - (1 + 2), "LICM legality and site multiplicity", "2*p saves five evaluations; each of the two sin(c) sites saves five, totaling fifteen. x+i varies and read_sensor() is not safe to hoist.", "Check dependencies and effects first, then count each eligible site separately.", "Compare 18 original invariant-site evaluations with three hoisted evaluations."),
        ("A 4-iteration loop has pure `u*v` once and pure `m+n` twice per iteration; u,v,m,n are unchanged. `arr[k]` uses a changing k, the loop writes arr[k], and `clock()` is side-effecting. If only u*v and both m+n sites are hoisted, how many evaluations are saved?", (4 - 1) + 2 * (4 - 1), (4 + 8) - 3, "LICM alias, effect, and multiplicity analysis", "u*v saves three and two m+n sites save six. arr[k] depends on k and a loop write; clock() cannot move because of its effect. Total saved is nine.", "Use the writes and side effects to rule out candidates before counting.", "The eligible sites fall from twelve evaluations to three."),
        ("An 8-iteration loop contains invariant pure `cache_value` once and invariant pure `base*scale` twice; those values do not change. `counter++` is observable and `buffer[i]` depends on changing i. Hoist all legal candidates. How many dynamic evaluations are removed?", (8 - 1) + 2 * (8 - 1), (8 + 16) - 3, "LICM candidate classification and dynamic counts", "cache_value saves seven evaluations; the two base*scale sites save fourteen. counter++ has a side effect and buffer[i] varies, so the total removed is twenty-one.", "Separate pure invariant expressions from a side effect and an induction-dependent load.", "Subtract one pre-loop evaluation per eligible site from the original site counts."),
    ]
    hard = [
        ("A 10-iteration loop computes pure c*d once per iteration and pure a+b twice per iteration. a and b are immutable for the loop; store[i] is a read with an index that changes each iteration, and x+i also changes. Hoisting only c*d and both a+b sites, how many evaluations are eliminated?", (10 - 1) + (20 - 2), (10 + 20) - (1 + 2), "LICM with repeated invariant sites", "The two sites of a+b account for twenty evaluations reduced to two; c*d drops from ten to one. store[i] and x+i stay in the loop because their indices/operands change.", "Count each invariant expression site separately and keep indexed or induction-dependent reads in place.", "Subtract one evaluation per moved site from each site's total."),
        ("A loop runs 7 iterations. Pure invariant u*v appears once, pure invariant m+n appears three times each iteration, and z[i] is volatile. A legal LICM pass hoists only pure invariants. How many evaluations are saved?", (7 - 1) + 3 * (7 - 1), (7 + 21) - (1 + 3), "LICM purity and multiplicity accounting", "u*v saves six; the three m+n sites save eighteen; volatile z[i] is not moved.", "Volatile reads are observable and cannot be hoisted.", "For each pure invariant site, multiply occurrences by iterations minus one."),
        ("A loop executes 9 times. The body evaluates invariant pure f(a) once, invariant pure g(b) twice, and h(i) once; i changes each iteration. If f(a) and both g(b) sites are hoisted, what is the reduction in dynamic evaluations?", (9 - 1) + 2 * (9 - 1), (9 + 18) - 3, "LICM dynamic instruction reduction", "f(a) saves eight evaluations and two g(b) sites save sixteen; h(i) remains loop-dependent.", "The number of hoisted sites matters in addition to iteration count.", "Compare 27 original invariant evaluations with three after hoisting."),
    ]
    return list(_cases("loop_invariant_code_motion", "medium", medium))


def loop_invariants():
    medium = [
        ("A loop initializes y₀=1 and applies yᵢ₊₁=3yᵢ+2 exactly four times. The recurrence-preserved invariant is yᵢ=2·3ⁱ−1. Recover the final y₄.", 2 * 3**4 - 1, 1 * 3**4 + 2 * sum(3**j for j in range(4)), "recurrence-preserved affine invariant", "The invariant is true at i=0 and the recurrence maps 2·3ⁱ−1 to 2·3ⁱ⁺¹−1. At i=4 it gives 161.", "Check how one recurrence step transforms the invariant, then substitute the iteration count.", "Apply the invariant at i=4, or unroll the recurrence from y₀."),
        ("A loop starts s₀=0 and for i=0,...,5 updates sᵢ₊₁=sᵢ+(2i+1). The loop invariant is sᵢ=i², preserved because (i+1)²−i²=2i+1. Recover s₆.", 6**2, sum(2 * i + 1 for i in range(6)), "inductive sum recurrence", "The recurrence adds the difference between consecutive squares, preserving sᵢ=i²; after six steps s₆=36.", "Use the preservation equation to confirm the invariant, then evaluate at the exit index.", "Substitute i=6 into sᵢ=i²."),
        ("A loop initializes x₀=4 and performs five updates xᵢ₊₁=xᵢ+2i+3 for i=0,...,4. Its invariant is xᵢ=4+i(i+2), preserved by the update. Recover x₅.", 4 + 5 * (5 + 2), 4 + sum(2 * i + 3 for i in range(5)), "recurrence invariant for an arithmetic increment sequence", "The change in 4+i(i+2) from i to i+1 is 2i+3, so the relation is preserved; x₅=39.", "Verify the invariant's difference equals the loop update.", "Evaluate the preserved relation at the five-step exit."),
    ]
    hard = [
        ("A loop computes the sum of squares with invariant s=Σ(j=1..i)j² and i increases by one while i<n. Initialization is i=0,s=0; termination occurs at i=n=8. What is s?", 8 * 9 * 17 // 6, sum(j * j for j in range(1, 9)), "sum-of-squares loop invariant", "At exit substitute n=8 into n(n+1)(2n+1)/6, obtaining 204.", "The invariant covers the completed prefix through i.", "Use the closed form at the exit value i=8."),
        ("An invariant for a division loop is a=bq+r with 0≤r<b. Each iteration replaces (q,r) by (q+1,r−b) only when r≥b; this instance instead uses repeated subtraction r←r−b and q←q+1 from a=137,b=12. At termination r<b. What is q?", 137 // 12, (137 - 5 * 12) // 12 + 5, "quotient-remainder invariant", "The invariant preserves a=bq+r; termination requires the largest q with 12q≤137, namely eleven.", "Use the invariant and the exit bound on the remainder.", "Find the quotient q for which 0≤137−12q<12."),
        ("A loop invariant says the array prefix A[0:i] is sorted and contains exactly the i smallest values. Selection sort extends the prefix by one minimum each pass; it terminates after n=9 passes. How many array positions are guaranteed sorted at exit?", 9, 4 + 5, "selection-sort prefix invariant", "Each of nine passes adds one position to the sorted prefix; the invariant then covers all nine positions.", "Track the invariant's prefix length across passes.", "The loop's exit value i equals the processed prefix length."),
    ]
    return list(_cases("loop_invariants", "medium", medium))


def lr0_slr():
    medium = [
        ("For grammar S'→S, S→CC, C→cC|d, the LR(0) item set contains C→d·. FOLLOW(C)={c,d,$}. In SLR, on how many terminal lookaheads does this item reduce?", 3, len({"c", "d", "$"}), "SLR FOLLOW-set reduction", "SLR places the completed production's reduction on exactly FOLLOW(C), which has three terminals.", "A completed item reduces only on the nonterminals' FOLLOW set in SLR.", "Count the listed distinct lookaheads."),
        ("In a larger grammar containing A→aA|b, the item A→b· is complete in this LR(0) state; FOLLOW(A)={$,a}. How many SLR reduce entries does that item contribute?", 2, 1 + 1, "SLR completed-item actions", "The completed A→b item reduces on both terminals in the stated FOLLOW(A).", "Do not reduce on every grammar terminal unless it is in FOLLOW(A).", "Count the two distinct FOLLOW terminals."),
        ("A completed LR(0) item B→c· has FOLLOW(B)={$,),;}. How many SLR table cells receive this reduction?", 3, len(("$", ")", ";")), "FOLLOW-driven SLR placement", "SLR adds a reduction for each terminal in FOLLOW(B), so there are three cells.", "The completed production is the reduce item; the set controls its columns.", "Count each distinct terminal in FOLLOW(B)."),
    ]
    hard = [
        ("Grammar G₂: S'→S; S→xB|z; B→aA; A→c|dA. Construct closure(I₀), follow GOTO on x, close again, then follow GOTO on a and close again. Add SLR reductions using FOLLOW(A). How many distinct (state,terminal) ACTION cells are occupied in that reached state?", 2, 2, "multi-step canonical LR(0) closure/GOTO and SLR table", "After GOTO(x), closure adds B→·aA; after GOTO(a), closure adds A→·c and A→·dA. It shifts on c,d; no item is complete, so there are two distinct ACTION cells, two actions, and no conflicts.", "Close after each GOTO before taking the next transition.", "List shifts after the second closure, then check completed items for FOLLOW reductions."),
        ("Grammar G₃: S'→S; S→xaA|z; A→c|cB; B→d|e. Build the canonical collection and follow GOTO(I₀,x), then GOTO(that state,a), then GOTO(that state,c), taking closure after each step. Add SLR reductions on FOLLOW(A). How many distinct (state,terminal) ACTION cells are occupied there?", 3, 3, "three-step canonical GOTO and SLR reductions", "After the three GOTOs and final closure, items A→c·, A→c·B, B→·d, B→·e are present. It shifts on d,e and reduces A→c on FOLLOW(A)={$}; the union has three cells, three actions, no conflicts.", "The final GOTO is followed by closure because the dot now precedes B.", "Find terminal shifts from final closure and the completed item's FOLLOW reduction."),
        ("Grammar G₁: S'→S; S→aCC|b; C→cC|c|d. Build the canonical collection, follow GOTO(I₀,a), close, then follow GOTO(that state,c) and close again. Use FOLLOW(C) for completed C→c·. How many distinct (state,terminal) ACTION cells are occupied? Report each cell once even where actions conflict.", 3, 3, "multi-step canonical closure/GOTO and SLR conflict-cell count", "After the two GOTOs, closure has shifts on c,d and completed C→c·. FOLLOW(C)={c,d,$}, so there are three distinct cells, five actions total, and conflicts in c and d.", "Close after the first GOTO; the second closure adds the recursive C productions.", "Union shifts from the final closure with the completed item's FOLLOW set; count cells, not actions."),
    ]
    def closure(grammar, items):
        nonterminals = {lhs for lhs, _ in grammar}
        result = set(items)
        changed = True
        while changed:
            changed = False
            for production_index, dot in tuple(result):
                lhs, rhs = grammar[production_index]
                if dot < len(rhs) and rhs[dot] in nonterminals:
                    symbol = rhs[dot]
                    for j, (other_lhs, _) in enumerate(grammar):
                        item = (j, 0)
                        if other_lhs == symbol and item not in result:
                            result.add(item)
                            changed = True
        return frozenset(result)

    def canonical(grammar):
        nonterminals = {lhs for lhs, _ in grammar}
        terminals = {symbol for _, rhs in grammar for symbol in rhs if symbol not in nonterminals}
        states = [closure(grammar, {(0, 0)})]
        transitions = {}
        cursor = 0
        while cursor < len(states):
            state = states[cursor]
            symbols = {grammar[p][1][dot] for p, dot in state if dot < len(grammar[p][1])}
            for symbol in sorted(symbols):
                moved = {(p, dot + 1) for p, dot in state
                         if dot < len(grammar[p][1]) and grammar[p][1][dot] == symbol}
                target = closure(grammar, moved)
                if target not in states:
                    states.append(target)
                transitions[(cursor, symbol)] = states.index(target)
            cursor += 1

        first = {symbol: set() for symbol in nonterminals}
        changed = True
        while changed:
            changed = False
            for lhs, rhs in grammar:
                if rhs:
                    symbol = rhs[0]
                    additions = {symbol} if symbol in terminals else first[symbol]
                    old = len(first[lhs])
                    first[lhs].update(additions)
                    changed |= len(first[lhs]) != old
        follow = {symbol: set() for symbol in nonterminals}
        follow[grammar[0][1][0]].add("$")
        changed = True
        while changed:
            changed = False
            for lhs, rhs in grammar:
                for i, symbol in enumerate(rhs):
                    if symbol not in nonterminals:
                        continue
                    if i + 1 < len(rhs):
                        suffix_first = {rhs[i + 1]} if rhs[i + 1] in terminals else first[rhs[i + 1]]
                        old = len(follow[symbol])
                        follow[symbol].update(suffix_first)
                        changed |= len(follow[symbol]) != old
                    else:
                        old = len(follow[symbol])
                        follow[symbol].update(follow[lhs])
                        changed |= len(follow[symbol]) != old
        return states, transitions, follow, terminals

    def table_summary(grammar, path):
        states, transitions, follow, terminals = canonical(grammar)
        target = 0
        for symbol in path:
            target = transitions[(target, symbol)]
        actions = {}
        for p, dot in states[target]:
            lhs, rhs = grammar[p]
            if dot < len(rhs) and rhs[dot] in terminals:
                actions.setdefault(rhs[dot], set()).add(("shift", transitions[(target, rhs[dot])]))
            elif dot == len(rhs):
                if p == 0:
                    actions.setdefault("$", set()).add(("accept",))
                else:
                    for lookahead in follow[lhs]:
                        actions.setdefault(lookahead, set()).add(("reduce", p))
        return (len(actions), sum(map(len, actions.values())),
                sum(len(entries) > 1 for entries in actions.values()))

    grammars = [
        ([ ("S'", ("S",)), ("S", ("x", "B")), ("S", ("z",)),
           ("B", ("a", "A")), ("A", ("c",)), ("A", ("d", "A")) ],
         ("x", "a"), ({"c", "d"}, set()), (2, 2, 0)),
        ([ ("S'", ("S",)), ("S", ("x", "a", "A")), ("S", ("z",)),
           ("A", ("c",)), ("A", ("c", "B")), ("B", ("d",)), ("B", ("e",)) ],
         ("x", "a", "c"), ({"d", "e"}, {"$"}), (3, 3, 0)),
        ([ ("S'", ("S",)), ("S", ("a", "C", "C")), ("S", ("b",)),
           ("C", ("c", "C")), ("C", ("c",)), ("C", ("d",)) ],
         ("a", "c"), ({"c", "d"}, {"c", "d", "$"}), (3, 5, 2)),
    ]
    for grammar, path, (independent_shifts, independent_reductions), expected in grammars:
        computed = table_summary(grammar, path)
        independent = (len(independent_shifts | independent_reductions),
                       len(independent_shifts) + len(independent_reductions),
                       len(independent_shifts & independent_reductions))
        if computed != expected or independent != expected:
            raise ValueError(f"LR(0)/SLR state mismatch: computed={computed}, independent={independent}, expected={expected}")
    return [*_cases("lr0_slr", "medium", medium), *_cases("lr0_slr", "hard", hard)]


def m_way_search_trees():
    medium = [
        ("Search a 3-way search tree. The root has keys [20,40] and three non-null children; child 2 exists and has keys [27,31]. Search for 31, counting visited nodes and never counting null links. How many nodes are visited?", 2, 1 + 1, "m-way separator routing", "31 routes from the root to existing child 2, where the key is found. Exactly two non-null nodes are visited.", "At each node compare against ordered separators to choose one child interval.", "Visit the root and the selected existing child; do not count null links."),
        ("A 4-way node has sorted keys [10,20,30]. Which child interval is followed by a search for key 26? Give the 1-based child number, where child 1 is below the first key.", 3, 1 + 2, "multiway search interval selection", "26 is greater than 20 and less than 30, so it follows child 3.", "There are one more child intervals than separator keys.", "Count separators less than the search key, then add one."),
        ("An m-way search tree node has keys [12,24,36,48]. Search for 51. Which child number is chosen, counting from 1?", 5, 4 + 1, "rightmost m-way child routing", "51 exceeds all four keys, so the rightmost, fifth child is selected.", "Every separator greater than the key would route left; none is greater here.", "Count keys less than the search key and add one."),
    ]
    hard = [
        ("In a 4-way search tree, root keys [30,60,90] route to children 1..4. Child 2 has keys [42,51,57], and its child 3 has keys [53,55]. Search for 55. How many key comparisons are made before finding the key? Count comparisons with each key inspected.", 3 + 3 + 2, 8, "multi-level m-way search trace", "At the root compare 55 with 30,60,90; in child 2 compare with 42,51,57; in child 3 compare with 53,55.", "Search each node's ordered separators until its interval is determined.", "Add the number of inspected separators at each visited node."),
        ("An order-5 search tree node may hold at most four keys. A full root [10,20,30,40] sends key 35 to child 4, whose keys are [31,33,36,38]. If searching for 37, how many key comparisons occur across these two nodes?", 4 + 4, 8, "order-m multiway search cost", "The root inspects four separators to choose child 4; the child compares 37 with all four separators, including 38, before determining it lies in the interval before 38.", "Stop comparisons once the ordered interval containing the key is found.", "Count inspected separators at the root and then at child 4."),
        ("A 3-way search tree has root keys [40,80], with existing child 1 [15,25]; that node's existing child 3 is [29,34]. Search for 32, which is absent. Count key comparisons at each visited node; all named nodes exist, and a null link is never counted as a node.", 2 + 2 + 2, 6, "m-way search traversal", "32 selects child 1 at the root, then child 3 of [15,25], where it falls between 29 and 34. Two separators are inspected at each of three existing nodes.", "Follow the separator interval at each node, then stop at the specified existing leaf interval.", "Add the keys inspected in the root, child 1, and its child 3."),
    ]
    return list(_cases("m_way_search_trees", "medium", medium))


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c10 is deterministic and accepts seed=0 only")
    builders = (linear_bounded_automata, linear_map_definition, linear_time_selection,
                loop_invariant_code_motion, loop_invariants, lr0_slr, m_way_search_trees)
    items = [item for builder in builders for item in builder()]
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
