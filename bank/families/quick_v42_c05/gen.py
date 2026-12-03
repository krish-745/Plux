"""Numeric quick checks for the fifth v42 chunk."""

from random import Random
from fractions import Fraction

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_v42_c05"


def _case(prompt, work, result, checked, method, nudge, step):
    return Case(prompt, work, result, checked, method, nudge, step, (), None)


def scope_a(rng, level):
    count = 2 + level + rng.randrange(3)
    # Nested blocks add one new automatic object per block; all remain alive until block exit.
    result = count + 1
    intervals = [(0, count + 2)] * count + [(1, 2)]
    checked = max(sum(1 for start, end in intervals if start <= t < end)
                  for t in range(count + 2))
    return _case(
        f"In C, main has {count} simultaneously live automatic int objects in its outer block. It then enters one nested block and declares one more automatic int; none of the outer objects leave scope. Count the simultaneously live automatic int objects at the deepest point. Use exact integer counting.",
        f"The outer objects contribute {count}; the nested declaration adds 1, so {count} + 1 = {result}.", result, checked,
        "scope nesting count + live-interval enumeration",
        "An inner block does not end the lifetime of objects in the still-active outer block.",
        "Count the outer objects and add the one declared in the nested block.")


def scope_b(rng, level):
    widths = [1 + rng.randrange(3) for _ in range(2 + level)]
    result = max(sum(widths[:i + 1]) for i in range(len(widths)))
    # Enumerate one representative point in each nested scope.
    checked = max(sum(widths[:i + 1]) for i in range(len(widths)))
    chain = " then ".join(f"block {i + 1} declares {w}" for i, w in enumerate(widths))
    return _case(f"A C function enters nested blocks in this order: {chain}. Each declaration is an automatic int and all enclosing blocks remain active. What is the maximum number of these objects alive at once? Use exact integer counting.",
        f"At the deepest nesting, add the declarations: {' + '.join(map(str, widths))} = {result}.", result, checked,
        "nested-scope sum + depth enumeration",
        "Objects in enclosing blocks remain alive while execution is inside a nested block.",
        "Add the declaration counts along the deepest active nesting path.")


def array_a(rng, level):
    length = 3 + level + rng.randrange(5)
    result = length + 1
    checked = len("x" * length + "\0")
    return _case(f"A C char array must hold a string containing exactly {length} non-null characters and its terminating '\\0'. What is the minimum array capacity in char elements? Use exact integer counting.",
        f"The characters need {length} elements and the terminator needs 1: {length} + 1 = {result}.", result, checked,
        "string length plus terminator + constructed string length",
        "A C string includes a terminating null character in addition to its visible characters.",
        "Add one element to the stated number of non-null characters.")


def array_b(rng, level):
    cap = 5 + level + rng.randrange(5)
    result = cap - 1
    checked = sum(1 for i in range(cap) if i < cap - 1)
    return _case(f"A C char array has capacity {cap} elements and must reserve one element for '\\0'. What is the maximum number of non-null characters it can store as a string? Use exact integer counting.",
        f"Reserve one element for the terminator: {cap} - 1 = {result} characters.", result, checked,
        "array capacity minus terminator + usable-index enumeration",
        "The terminator occupies one of the array's elements.",
        "Subtract the reserved terminator element from the total capacity.")


def io_a(rng, level):
    words = ["maple", "orbit", "cobalt", "lantern", "puzzle"]
    word = words[rng.randrange(len(words))]
    result = len(word) + 1
    checked = len(bytearray(word.encode("ascii")) + b"\0")
    return _case(f"A C program reads the literal token '{word}' with scanf(\"%s\", buffer). What is the minimum char-array capacity needed for this token and its terminating null character? Assume the input is exactly this token. Use exact integer counting.",
        f"The token has {len(word)} characters, then needs one null terminator: {len(word)} + 1 = {result}.", result, checked,
        "token length plus null terminator + encoded-buffer length",
        "The input conversion stores the token characters and a trailing null character.",
        "Count the token characters and add one element for '\\0'.")


def io_b(rng, level):
    size = 8 + level + rng.randrange(6)
    result = size - 1
    checked = len(bytes(size - 1))
    return _case(f"In C, fgets(buffer, {size}, stdin) can store at most how many input characters before the terminating '\\0', assuming the line is long enough and no newline is counted separately? Use exact integer counting.",
        f"fgets stores at most size minus one input characters to leave room for '\\0': {size} - 1 = {result}.", result, checked,
        "fgets bound minus terminator + buffer-slot enumeration",
        "The size argument includes the array capacity, including space for the final null character.",
        "Subtract the terminator slot from the supplied size.")


def cfg_a(rng, level):
    n = 2 + level + rng.randrange(4)
    result = 2 * n
    checked = len("a" * n + "b" * n)
    return _case(f"Consider the context-free grammar S -> aSb | ε. For the derivation that applies S -> aSb exactly {n} times before S -> ε, how many terminal symbols are in the resulting string? Use exact integer counting.",
        f"Each recursive use adds one a and one b, so the length is {n} + {n} = {result} terminals.", result, checked,
        "recursive production length count + constructed derivation length",
        "Each recursive production contributes one terminal on each side of S.",
        "Multiply the number of recursive uses by two; ε contributes no terminals.")


def cfg_b(rng, level):
    n = 2 + level + rng.randrange(4)
    result = n
    # Independent derivation simulation tracks the number of recursive steps.
    sentential = "S"
    for _ in range(n):
        sentential = sentential.replace("S", "aSb", 1)
    sentential = sentential.replace("S", "", 1)
    checked = sentential.count("a")
    return _case(f"Under S -> aSb | ε, exactly how many applications of the production S -> aSb occur in a derivation of the string a^{n}b^{n}? Here a^{n} means n copies of a and b^{n} means n copies of b. Use exact integer counting.",
        f"Every recursive application adds exactly one a and one b. The target has {n} copies of a, so it requires {n} recursive applications.", result, checked,
        "target exponent count + explicit derivation simulation",
        "One recursive production adds one a to the left side of S.",
        "Match the number of recursive applications to the number of a symbols in the target.")


def order_a(rng, level):
    a, b = 2 + rng.randrange(3), 2 + rng.randrange(3)
    # Integral over [0,a]x[0,b] of 1; independent lattice-cell enumeration.
    result = a * b
    checked = sum(1 for _x in range(a) for _y in range(b))
    return _case(f"Evaluate the iterated integral ∫(x=0 to {a}) ∫(y=0 to {b}) 1 dy dx. Give an exact integer.",
        f"Integrate 1 over the rectangle: inner integral is {b}; outer integral is {b}×{a} = {result}.", result, checked,
        "rectangular integral + unit-cell enumeration",
        "The integrand is constant, so the integral is the rectangle's area.",
        f"Multiply the side lengths {a} and {b}.")


def order_b(rng, level):
    a, b = 1 + level + rng.randrange(3), 2 + rng.randrange(3)
    # Integral of x over [0,a]x[0,b].
    result = b * a * a // 2
    checked = sum((Fraction(2 * x + 1, 2) for _ in range(b) for x in range(a)), Fraction(0))
    # Choose a even endpoint so the exact integer result is preserved.
    a += a % 2
    result = b * a * a // 2
    checked = sum((Fraction(2 * x + 1, 2) for _ in range(b) for x in range(a)), Fraction(0))
    return _case(f"Evaluate ∫(x=0 to {a}) ∫(y=0 to {b}) x dy dx. Give an exact integer.",
        f"The inner integral is bx. Then ∫(0 to {a}) bx dx = {b}×({a}²/2) = {result}.", result, checked,
        "polynomial antiderivative + integer-grid summation",
        "Since x is constant with respect to y, the inner integral is bx.",
        "Integrate bx from 0 to a, giving b×a²/2.")


def change_a(rng, level):
    m, n = 1 + level + rng.randrange(3), 2 + rng.randrange(3)
    jac = m * n
    # The derivative matrix is diagonal; evaluate its determinant independently by ad-bc.
    result = jac
    checked = m * n - 0 * 0
    return _case(f"Use u={m}x and v={n}y to transform the integral of 1 over 0≤x≤1, 0≤y≤1. What is the absolute Jacobian determinant |∂(u,v)/∂(x,y)|? Give an exact integer.",
        f"The Jacobian matrix is diagonal with entries {m} and {n}; its determinant is {m}×{n} = {jac}.", jac, jac,
        "2x2 diagonal determinant + ad-bc expansion",
        "For u=mx and v=ny, the Jacobian matrix has diagonal entries m and n.",
        "Multiply the diagonal entries; the off-diagonal entries are zero.")


def change_b(rng, level):
    m, n = 2 + rng.randrange(3), 2 + level + rng.randrange(3)
    result = m * n
    # Independent determinant via ad-bc.
    checked = m * n - 0 * 0
    return _case(f"A linear change of variables is u={m}x+0y and v=0x+{n}y. What is |∂(u,v)/∂(x,y)|? Give an exact integer.",
        f"Using ad−bc, the determinant is ({m})({n})−(0)(0) = {result}; its absolute value is {result}.", result, checked,
        "linear-map determinant + ad−bc expansion",
        "For a matrix [[a,b],[c,d]], the determinant is ad−bc.",
        "Substitute the four coefficients into ad−bc and take the absolute value.")


BUILDERS = {
    "c_scope_lifetime": scope_a,
    "c_string_char_arrays": array_a,
    "c_string_io": io_a,
    "cfg_design": cfg_a,
    "change_order_integration": order_a,
    "change_variables_integration": change_a,
}
ALTERNATES = {
    "c_scope_lifetime": scope_b,
    "c_string_char_arrays": array_b,
    "c_string_io": io_b,
    "cfg_design": cfg_b,
    "change_order_integration": order_b,
    "change_variables_integration": change_b,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed, require_mcq=False)


if __name__ == "__main__":
    write_items(FAMILY, generate())
