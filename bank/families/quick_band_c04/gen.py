"""Deterministic numeric hard checks for T193 missing-band units."""
from itertools import product
from math import comb
from bank.common import PARTS, write_items

FAMILY = "quick_band_c04"


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} variant {number}: independent computations disagree")
    parts = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(result), "answer_value": float(result),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": method, "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
    }


def bnf_syntax():
    for number, leaves in enumerate((5, 6, 7), 1):
        # S -> SS | a has Catalan(leaves-1) parse trees.
        catalan = [1]
        for n in range(1, leaves):
            catalan.append(sum(catalan[k] * catalan[n - 1 - k] for k in range(n)))
        result = catalan[-1]
        checked = comb(2 * leaves - 2, leaves - 1) // leaves
        yield _item("bnf_syntax", number,
            f"Under the ambiguous grammar S -> SS | a, how many parse trees derive a string of {leaves} a tokens?",
            result, checked, "Catalan parse-tree recurrence and closed form",
            f"Split the root into two nonempty subtrees and sum products of smaller tree counts; for {leaves} leaves the recurrence gives {result}.",
            "Each parse tree has a root split into nonempty left and right subtrees.",
            "Use C(1)=1 and sum C(k)C(n-k) over all root splits.")


def boolean_algebra_laws():
    formulas = (
        ("NOT ((A AND B) OR C)", lambda a,b,c: not ((a and b) or c)),
        ("NOT ((A OR B) AND (B OR C))", lambda a,b,c: not ((a or b) and (b or c))),
        ("(NOT A OR B) AND (NOT B OR C)", lambda a,b,c: ((not a) or b) and ((not b) or c)),
    )
    assignments = list(product((False, True), repeat=3))
    for number, (formula, evaluate) in enumerate(formulas, 1):
        result = sum(evaluate(*row) for row in assignments)
        # Independent pass counts true values from a materialized output column.
        column = [evaluate(*bits) for bits in assignments]
        checked = len([value for value in column if value])
        yield _item("boolean_algebra_laws", number,
            f"For Boolean variables A, B, C, how many of the 8 assignments make {formula} true?",
            result, checked, "Boolean truth-table evaluation",
            f"Evaluate the expression on all 8 triples; {result} rows produce true.",
            "Apply the negation to the full parenthesized expression before counting.",
            "Enumerate all triples in {0,1}^3 and count true outputs.")


def c_1d_arrays():
    cases = (([4,7,2,9,5,3,8],1,6), ([11,3,8,6,14,5,9,2],2,7),
             ([5,12,4,10,7,3,16,8,6],1,8))
    for number, (values, first, stop) in enumerate(cases, 1):
        result = sum(values[i] for i in range(first, stop))
        checked = sum(values[first:stop])
        yield _item("c_1d_arrays", number,
            f"A C array is int a[] = {values}. A loop uses for (i={first}; i<{stop}; ++i) total += a[i]. What is total?",
            result, checked, "C half-open index traversal and slice sum",
            f"The loop visits indices {first} through {stop-1}; those elements sum to {result}.",
            "The upper index is excluded because the condition is i < stop.",
            "List the included indices, then add those elements once each.")


def c_2d_array_pointer_indexing():
    cases = ((3,4,2,1), (4,3,3,1), (5,4,2,3))
    for number, (rows, cols, row, col) in enumerate(cases, 1):
        offset = row * cols + col
        result = 10 * row + col
        checked = 10 * (offset // cols) + offset % cols
        yield _item("c_2d_array_pointer_indexing", number,
            f"A row-major int M[{rows}][{cols}] is initialized by M[r][c]=10*r+c. What value does *(&M[0][0]+{row}*{cols}+{col}) read?",
            result, checked, "row-major pointer offset and quotient-remainder recovery",
            f"The flat offset is {row}*{cols}+{col}={offset}, which addresses M[{row}][{col}] and has value {result}.",
            f"Each row occupies {cols} consecutive integers.",
            "Convert the flat offset to row and column using division and remainder by the column count.")


def c_2d_arrays():
    matrices = (
        [[2,5,1,4],[3,7,6,2],[8,1,5,9]],
        [[4,2,7],[1,8,3],[6,5,9],[2,4,1]],
        [[3,6,2,8,1],[5,4,9,2,7],[1,8,3,6,4]],
    )
    for number, matrix in enumerate(matrices, 1):
        rows, cols = len(matrix), len(matrix[0])
        result = sum(matrix[r][c] for r in range(rows) for c in range(cols) if (r+c)%2==0)
        checked = sum(v for r, row in enumerate(matrix) for c, v in enumerate(row) if (r+c)%2==0)
        yield _item("c_2d_arrays", number,
            f"A C array is initialized as int a[{rows}][{cols}]={matrix}. A nested loop adds a[r][c] when (r+c)%2==0. What is the final sum?",
            result, checked, "nested row-column traversal with parity filter",
            f"Traverse all {rows} rows and {cols} columns; even row-plus-column indices contribute {result}.",
            "Check the parity of the zero-based indices, not the cell value.",
            "Mark the even-parity coordinates in each row and sum those entries.")


def c_arrays_in_functions():
    cases = (([3,5,2,8,4,7],2,5), ([9,1,6,4,3,8,2],1,6), ([4,7,5,2,9,3,6,1],3,7))
    for number, (values, lo, hi) in enumerate(cases, 1):
        result = sum(v + (v % 2 == 0) for v in values[lo:hi])
        updated = values[:]
        for i in range(lo, hi):
            if updated[i] % 2 == 0:
                updated[i] += 1
        checked = sum(updated[lo:hi])
        yield _item("c_arrays_in_functions", number,
            f"adjust(int a[],int n,int lo,int hi) increments even a[i] for lo<=i<hi; caller sums that range. Given a={values}, lo={lo}, hi={hi}, what sum is returned?",
            result, checked, "array parameter mutation with bounded traversal",
            f"Only even values at indices {lo} through {hi-1} change; the updated range sums to {result}.",
            "The upper bound is excluded and elements outside the range are untouched.",
            "Copy the selected slice, increment its even entries, then add the updated values.")


def carry_lookahead_adder():
    for number, (a,b,cin) in enumerate(((45,29,0),(53,46,1),(91,37,0)), 1):
        xbits = [(a >> i) & 1 for i in range(8)]
        ybits = [(b >> i) & 1 for i in range(8)]
        propagate = [x ^ y for x, y in zip(xbits, ybits, strict=True)]
        generate = [x & y for x, y in zip(xbits, ybits, strict=True)]
        carries = [cin]
        for i in range(8):
            carry_out = generate[i]
            product = 1
            for k in range(i - 1, -1, -1):
                product &= propagate[k + 1]
                carry_out |= product & generate[k]
            product = 1
            for bit in propagate[:i + 1]:
                product &= bit
            carry_out |= product & cin
            carries.append(carry_out)
        result = sum((propagate[i] ^ carries[i]) << i for i in range(8)) + (carries[8] << 8)
        checked = a + b + cin
        yield _item("carry_lookahead_adder", number,
            f"An 8-bit carry-lookahead adder receives A={a}, B={b}, and carry-in c0={cin}. What 9-bit unsigned integer is represented by the sum bits and final carry-out?",
            result, checked, "parallel carry expansion and integer addition",
            f"Expand each carry into generate terms and products of propagate bits; the sum bits plus carry-out represent {a}+{b}+{cin}={result}.",
            "For each bit, combine its generate term with all lower generate terms propagated through intervening bits.",
            "Compute p=x XOR y and g=x AND y, expand c1 through c8, then form each sum bit.")


def central_tendency_variability():
    samples = ([1, 3, 5, 7, 9], [2, 4, 6, 8], [1, 3, 5, 7, 9, 11, 13])
    for number, values in enumerate(samples, 1):
        n, total = len(values), sum(values)
        mean = total / n
        # Deviation formula and computational formula use distinct integer paths.
        result = sum((n * x - total) ** 2 for x in values) // (n ** 3)
        checked = (n * sum(x * x for x in values) - total * total) // (n * n)
        yield _item("central_tendency_variability", number,
            f"For data {values}, calculate population variance (divide by n, not n-1).",
            result, checked, "deviation-squared and computational variance formulas",
            f"The mean is {mean:g}; population variance is {result}.",
            "Find the mean first, then average the squared deviations.",
            "Check with variance = sum(x²)/n - mean².")


def generate(seed=0):
    # Fixed fixtures make output independent of the seed while satisfying generate(seed=...).
    del seed
    builders = (bnf_syntax, boolean_algebra_laws, c_1d_arrays, c_2d_array_pointer_indexing,
                c_2d_arrays, c_arrays_in_functions, carry_lookahead_adder, central_tendency_variability)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
