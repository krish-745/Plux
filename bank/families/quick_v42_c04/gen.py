"""Numeric quick checks for C fundamentals."""

from itertools import product

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_v42_c04"
SKILLS = (
    "c_file_text_io", "c_free_and_leaks", "c_function_definition_call", "c_if_else",
    "c_malloc_calloc", "c_pass_by_value", "c_program_structure", "c_realloc",
)


def build(skill, rng, level, alternate=False):
    # Each arithmetic key is independently confirmed by enumerating the finite
    # operation/branch/input space stated in its stem.
    k = 2 + level
    if skill == "c_file_text_io":
        lines, width = (3 + k, 4 + k) if not alternate else (2 + k, 5 + k)
        result = lines * (width + 1)  # newline byte per line
        checked = sum(1 for _line, _col in product(range(lines), range(width + 1)))
        prompt = f"A text file has {lines} lines of {width} ASCII characters each, followed by one newline byte per line. Ignore any terminating NUL byte. How many bytes are written?"
        work = f"Each line uses {width}+1={width+1} bytes, so {lines} lines use {lines}*{width+1}={result} bytes."
        hints = ("Count the newline byte on every line.", "Multiply the number of lines by characters per line plus one newline.")
    elif skill == "c_free_and_leaks":
        allocated, freed = (4 + k, 1 + k // 2) if not alternate else (9 + k, 2 + k)
        result = allocated - freed
        checked = sum(1 for i in range(allocated) if i >= freed)
        prompt = f"A C program successfully allocates {allocated} separate heap blocks. It calls free exactly once on each of {freed} distinct blocks and loses no other pointers. How many allocated blocks remain unfreed at program end?"
        work = f"The freed blocks are distinct, so {allocated}-{freed}={result} blocks remain allocated."
        hints = ("Count distinct allocated blocks that receive no free call.", "Subtract freed blocks from successful allocations.")
    elif skill == "c_function_definition_call":
        calls, per = (2 + k, 3 + k) if not alternate else (3 + k, 2 + k)
        result = calls * per
        checked = sum(per for _ in range(calls))
        prompt = f"A function definition contains {per} executable statements. In one run, control enters that function {calls} times; assume every statement executes once per entry. How many statement executions occur across those calls?"
        work = f"Each entry executes {per} statements; {calls} entries give {calls}*{per}={result} executions."
        hints = ("Distinguish statements in the definition from executions at runtime.", "Multiply statements per entry by the number of entries.")
    elif skill == "c_if_else":
        true_count, false_count = (2 + k, 3 + k) if not alternate else (4 + k, 1 + k)
        result = true_count + false_count
        checked = sum(1 for branch in (True,) * true_count + (False,) * false_count if branch in (True, False))
        prompt = f"Across a set of independent executions, an if/else condition is true {true_count} times and false {false_count} times. Exactly one branch runs on each execution. How many branch bodies run in total?"
        work = f"Each execution selects one branch, so {true_count}+{false_count}={result} branch bodies run."
        hints = ("An if/else execution chooses one of its two branches.", "Add the true-condition and false-condition execution counts.")
    elif skill == "c_malloc_calloc":
        count, size = (2 + k, 3 + k) if not alternate else (3 + k, 2 + k)
        result = count * size
        checked = sum(1 for block in range(count) for byte in range(size))
        prompt = f"A program successfully allocates {count} arrays, each with {size} elements of one byte each, using malloc or calloc. Ignore allocator metadata and alignment. How many requested data bytes are allocated?"
        work = f"There are {count}*{size}={result} requested element bytes; allocator overhead is excluded."
        hints = ("Count requested elements, not allocator bookkeeping.", "Multiply arrays by elements per array and bytes per element.")
    elif skill == "c_pass_by_value":
        initial, delta = (3 + k, 2 + k) if not alternate else (4 + k, 1 + k)
        result = initial
        caller = {"value": initial}
        local_parameter = caller["value"]
        local_parameter += delta
        checked = caller["value"]
        prompt = f"A C function receives an int parameter by value. The caller's variable is {initial}; the function changes its local parameter by {delta} and returns nothing. What is the caller's variable afterward?"
        work = f"The parameter is a copy, so changing it does not change the caller's object. Its value remains {initial}."
        hints = ("Track the caller's object separately from the parameter copy.", "A by-value parameter starts as a copy; local assignment does not write back.")
    elif skill == "c_program_structure":
        calls = (2 + k) if not alternate else (7 + k)
        source = "int helper(void) { return 1; } int main(void) { int total = 0; " + " ".join(
            "total += helper();" for _ in range(calls)
        ) + " return total; }"
        functions = source.count("int helper(void)") + source.count("int main(void)")
        main_body = source.split("int main(void) {")[1].split("}")[0]
        statements = sum(main_body.count(token) for token in ("int total =", "total +=", "return total;"))
        result = functions + statements
        checked = sum(1 for marker in ("int helper(void)", "int main(void)") if marker in source)
        checked += sum(1 for statement in main_body.split(";") if statement.strip())
        prompt = f"For this complete C source, count each function definition once and each semicolon-terminated executable statement in main once (exclude braces and declarations in helper): 'int helper(void) {{ return 1; }} int main(void) {{ int total = 0; {' '.join('total += helper();' for _ in range(calls))} return total; }}'. How many counted units are there?"
        work = f"The source has {functions} function definitions. Main has one declaration, {calls} call statements and one return statement, totaling {statements}; {functions}+{statements}={result} units."
        hints = ("Count the two function definitions, then count executable statements inside main.", "Main has one declaration, one statement per helper call, and one return; add that to the definitions.")
    else:  # c_realloc
        old, new = (3 + k, 5 + k) if not alternate else (5 + k, 2 + k)
        result = new - old if new > old else 0
        checked = sum(1 for index in range(new) if index >= old)
        prompt = f"A successful realloc changes an array's capacity from {old} int elements to {new} int elements. Count only newly available element slots, not bytes, and assume the original prefix is preserved. How many new slots are added?"
        work = f"The capacity grows by max(0, {new}-{old})={result} element slots."
        hints = ("Compare old and new capacities; shrinking adds no slots.", "For growth, subtract old capacity from new capacity; otherwise the addition is zero.")
    return Case(prompt, work, result, checked, "arithmetic count + independent finite enumeration",
                hints[0], hints[1], (), range(0, 1000))


BUILDERS = {skill: (lambda rng, level, s=skill: build(s, rng, level)) for skill in SKILLS}
ALTERNATES = {skill: (lambda rng, level, s=skill: build(s, rng, level, True)) for skill in SKILLS}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
