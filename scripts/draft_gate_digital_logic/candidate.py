"""Nine original GATE Digital Logic practice items for scratch verification."""
from decimal import Decimal
from fractions import Fraction
from itertools import product

FAMILY = "cs_gate_digital_logic_candidate"


def agree(first, second):
    """A disagreeing computation invalidates the draft."""
    if first != second:
        raise ValueError(f"Independent methods disagree: {first!r} vs {second!r}")
    return first


def boolean_count():
    assignments = list(product((0, 1), repeat=3))
    evaluated = {i for i, (a, b, c) in enumerate(assignments) if (a & b) | (a ^ c)}
    xor_rows = {1, 3, 4, 6}
    and_rows = {6, 7}
    return len(agree(evaluated, xor_rows | and_rows))


def mux_count():
    assignments = list(product((0, 1), repeat=3))
    selected = {i for i, (a, b, d) in enumerate(assignments) if (d, 0, 1 - d, 1)[2 * a + b]}
    minterms = {1, 4, 6, 7}  # explicit truth table with A, B, D as bits
    return len(agree(selected, minterms))


def shift_register():
    incoming = (0, 1, 1)
    value = 9
    for bit in incoming:
        value = ((value << 1) | bit) & 15
    cells = (1, 0, 0, 1)
    for bit in incoming:
        cells = (*cells[1:], bit)
    return agree(value, sum(cell * 2**place for place, cell in enumerate(reversed(cells))))


def t_flip_flop():
    inputs = (1, 0, 1, 1, 0, 1, 1)
    q = 1
    for t in inputs:
        q = (q, 1 - q)[t]
    return agree(q, (1 + sum(inputs)) % 2)


def wrapped_sum():
    a, b, width = 11, 9, 5
    signs = (1 << (width - 1))
    wrap = (a + b + signs) % (2 * signs) - signs
    carry = 0
    bits = []
    for shift in range(width):
        left, right = (a >> shift) & 1, (b >> shift) & 1
        bits.append(left ^ right ^ carry)
        carry = (left & right) | ((left ^ right) & carry)
    return agree(wrap, sum(bit * 2**shift for shift, bit in enumerate(bits[:-1])) - bits[-1] * signs)


def fixed_point():
    raw = "110101"
    signed = Fraction(int(raw, 2) - 64, 8)
    powers = (-4, 2, 1, Fraction(1, 2), Fraction(1, 4), Fraction(1, 8))
    return agree(signed, sum(int(bit) * power for bit, power in zip(raw, powers)))


def minimized_expression():
    # In choice order. Exhaustively evaluate each expression on all inputs.
    evaluations = (
        lambda a, b, c: c or (a and not b),
        lambda a, b, c: c or (a and b),
        lambda a, b, c: (a and not b) or (b and c),
        lambda a, b, c: (a or c) and (not b or c),
    )
    target = {1, 3, 4, 5, 7}
    found = [letter for letter, f in zip("ABCD", evaluations)
             if {4 * a + 2 * b + c for a, b, c in product((0, 1), repeat=3) if f(a, b, c)} == target]
    # Group as C plus the pair of minterms 4/5, then distribute to POS.
    grouped = set(range(1, 8, 2)) | {4, 5}
    expected = ["A", "D"] if grouped == target else []
    return agree(found, expected)


def state_sequence():
    inputs = (1, 0, 1, 1)
    q1, q0 = 1, 0
    states = []
    for x in inputs:
        q1, q0 = q0, q1 ^ x
        states.append(f"{q1}{q0}")
    transitions = {
        "00": {0: "00", 1: "01"}, "01": {0: "10", 1: "11"},
        "10": {0: "01", 1: "00"}, "11": {0: "11", 1: "10"},
    }
    state, lookup_states = "10", []
    for x in inputs:
        state = transitions[state][x]
        lookup_states.append(state)
    tests = ((0, "01"), (1, "00"), (2, "10"), (3, "11"))
    verified = agree(states, lookup_states)
    return [letter for letter, (index, observed) in zip("ABCD", tests) if verified[index] == observed]


def signed_overflow():
    pairs = ((6, 3), (-5, -3), (-7, -2), (2, -7))
    outside = [letter for letter, (a, b) in zip("ABCD", pairs) if not -8 <= a + b <= 7]

    def sign_overflow(a, b):
        left, right = a & 15, b & 15
        stored = (left + right) & 15
        return (left & 8) == (right & 8) and (right & 8) != (stored & 8)

    return agree(outside, [letter for letter, pair in zip("ABCD", pairs) if sign_overflow(*pair)])


def generate():
    # One mark uses the easy band and two marks use the medium band.
    cases = [
        (
            "combinational_analysis_procedure", 1, boolean_count,
            'For Boolean inputs A, B, C, let F = (A AND B) OR (A XOR C). For how many of the '
            'eight input assignments is F = 1?',
            'OR takes the union of the four XOR rows and the two AND rows. They share one row.',
        ),
        (
            "mux_demux", 1, mux_count,
            'A 4-to-1 multiplexer uses select bits A and B, with A most significant. Inputs I0, '
            'I1, I2, I3 are D, 0, NOT D, 1 respectively. For how many of the eight assignments to '
            'A, B, D is the output 1?',
            'The four select settings contribute 1, 0, 1 and 2 satisfying assignments '
            'respectively.',
        ),
        (
            "registers_shift_registers", 1, shift_register,
            'A four-bit register starts at 1001. Each clock shifts left, drops the most '
            'significant bit and inserts a new bit at the right. The successive input bits are 0, '
            '1, 1. What unsigned decimal value remains?',
            'The successive words are 0010, 0101 and 1011.',
        ),
        (
            "latches_flipflops", 1, t_flip_flop,
            'A T flip-flop starts with Q = 1. It toggles on a clock edge when T = 1 and holds '
            'when T = 0. The sampled T values are 1, 0, 1, 1, 0, 1, 1. What is Q after the last '
            'edge?',
            'The five ones toggle the bit an odd number of times.',
        ),
        (
            "binary_arithmetic", 1, wrapped_sum,
            "A five-bit two's-complement adder adds decimal 11 and decimal 9. It discards any "
            'bits beyond the five output bits. What signed decimal value does the stored word '
            'represent?',
            'The low five bits are 10100, whose signed value is 20 minus 32.',
        ),
        (
            "signed_number_representation", 1, fixed_point,
            "The six-bit word 110101 stores a two's-complement signed integer scaled by 1/8. "
            'Enter its exact value to three decimal places.',
            "The six-bit unsigned value 53 becomes -11 in two's complement. Divide by eight.",
        ),
        (
            "kmap_minimization", 2, minimized_expression,
            'F(A, B, C) is 1 exactly at minterms 1, 3, 4, 5 and 7, with A the most significant '
            'bit. Select every expression equivalent to F.',
            'C covers the odd minterms. A AND NOT B covers 4 and 5. Distributing OR over AND '
            'gives the equivalent product of sums.',
            (
                "C OR (A AND NOT B)",
                "C OR (A AND B)",
                "(A AND NOT B) OR (B AND C)",
                "(A OR C) AND (NOT B OR C)",
            ),
        ),
        (
            "fsm_design", 2, state_sequence,
            'A synchronous two-bit circuit updates (Q1, Q0) to (Q0, Q1 XOR X) at each clock edge. '
            'Starting from (1, 0), inputs X are sampled in order as 1, 0, 1, 1. Select every '
            'statement that is true.',
            'The post-edge states are 00, 00, 01 and 11. Both updates on each edge use the '
            'previous state.',
            (
                "The first edge leaves state 01.",
                "The second edge leaves state 00.",
                "The third edge leaves state 10.",
                "The fourth edge leaves state 11.",
            ),
        ),
        (
            "signed_number_representation", 2, signed_overflow,
            "A four-bit two's-complement fixed-point adder represents each raw signed integer "
            'divided by four. Select every sum that overflows this signed format.',
            'The exact representable range is -2 to 1.75. The first sum is 2.25 and the third is '
            '-2.25. The second and fourth are in range.',
            (
                "1.50 + 0.75",
                "-1.25 + (-0.75)",
                "-1.75 + (-0.50)",
                "0.50 + (-1.75)",
            ),
        ),
    ]
    rows = []
    for index, (skill, marks, compute, stem, worked, *choices) in enumerate(cases, 1):
        answer = compute()
        parts = (2, 1, 1, 2) if marks == 1 else (3, 3, 2, 2)
        item = {
            "id": f"g_{FAMILY}_{index:04d}", "family": FAMILY, "question_text": stem,
            "format": "msq" if choices else "numeric", "solution": worked,
            "tests": [{"skill": skill, "w": 1}], "difficulty_raw": sum(parts),
            "difficulty_parts": dict(zip(("concepts", "length", "insight", "calculation"), parts)),
            "checked_by": "two_independent_exact_methods", "proposal_marks": marks,
        }
        if choices:
            item.update(answer=answer, options=list(choices[0]))
        else:
            decimal = Decimal(answer.numerator) / Decimal(answer.denominator)
            agree(Fraction(decimal), answer)
            item.update(answer=format(decimal, "f"), answer_value=float(answer), tolerance=0)
        rows.append(item)
    return rows
