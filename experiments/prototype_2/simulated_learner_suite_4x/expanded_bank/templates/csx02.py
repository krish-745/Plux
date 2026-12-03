"""Domain-grounded practice & holdout templates for CSX02 (Foundations of Programming)."""

from __future__ import annotations

from .helpers import Item, choice, numeric, select


def c_arithmetic_operators(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b, c = 7 + v * 2, 3 + v, 4 + v
    if split == "practice":
        return (
            [
                numeric("p_mod_basic", f"In C, what is the value of `{a * 3 + 2} % {a}`?", 2, 1 + (v % 2)),
                choice("p_inc_pre", f"In C, if `int x = {a}; int y = ++x;`, what are `x` and `y`?", f"x={a+1}, y={a+1}", [f"x={a}, y={a+1}", f"x={a+1}, y={a}", f"x={a}, y={a}"], v, 2),
                numeric("p_div_int", f"In C, what is the integer value of `{a * 5 + 3} / 5`?", a, 3),
            ],
            [
                numeric("p_post_inc", f"In C, if `int x = {b}; int y = x++ + ++x;`, what is the value of `y`? (Assume standard left-to-right operand evaluation `b + (b+2)`).", b + (b + 2), 5),
                numeric("p_compound", f"In C, if `int x = {a}; x += {b}; x *= 2; x -= {c};`, what is `x`?", (a + b) * 2 - c, 4),
                choice("p_neg_mod", f"In C99/C11, what is the value of `-{(a*2)+1} % {a}`?", -1, [1, a - 1, -(a - 1)], v, 6),
            ],
            [
                numeric("p_chain_eval", f"In C, `int a={b}, b={c}; a = (a += 3) + (b *= 2);` produces what final value of `a`?", (b + 3) + (c * 2), 8),
                select("p_arith_props", f"Which statements about C arithmetic operators (variant {v+1}) are true?", [("Integer `/` truncates toward zero in C99+", True), ("`%` works on `double` operands directly", False), ("`++x` yields the incremented value", True), ("Unary `-` has lower precedence than binary `+`", False)], v, 9),
                numeric("p_div_mod_mix", f"In C, evaluate `({a*4+3} / 4) * 3 + ({b*3+2} % 3)`.", a * 3 + 2, 10),
            ],
        )
    return (
        [
            numeric("h_int_div", f"In C, compute `({a * 4 + 3}) / 4 + ({b * 2 + 1}) % 2`.", a + 1, 2),
            choice("h_inc_post", f"Given `int k = {c}; int m = k++;` in C, what is `(k, m)`?", f"k={c+1}, m={c}", [f"k={c}, m={c}", f"k={c+1}, m={c+1}", f"k={c}, m={c+1}"], v, 1),
            numeric("h_sub_mul", f"In C, if `int p = {a}; p -= 2; p *= {b};`, what is `p`?", (a - 2) * b, 3),
        ],
        [
            numeric("h_mod_expr", f"In C, evaluate `{a + 10} % {b + 2} + {c} * 2`.", ((a + 10) % (b + 2)) + c * 2, 5),
            choice("h_trunc_neg", f"In C11, what is `-{a * 3 + 2} / {a}`?", -3, [-4, 3, -2], v, 6),
            numeric("h_prefix_sum", f"In C, executing `int t = {a}; ++t; int r = t * 2 + t;` yields what value of `r`?", (a + 1) * 3, 7),
        ],
        [
            numeric("h_nested_mod", f"In C, compute `(({a*7+5} % {a}) * ({b*5+4} / 5)) + {c}`.", 5 * b + c, 8),
            select("h_arith_rules", f"Identify valid statements on C arithmetic & increment operators (set {v+1}):", [("The `%` operator requires integer operands", True), ("Postfix `x++` returns the value before incrementing", True), ("`7 / 2` in C evaluates to `3.5`", False), ("Compound assignment `x *= a + b` multiplies `x` by `(a + b)`", True)], v, 9),
            numeric("h_multi_op", f"In C, `int u={a}, v={b}; u %= 3; v += u * 4;` produces what value of `v`?", b + (a % 3) * 4, 10),
        ],
    )


def c_bitwise_operators(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    x, y = 12 + v * 3, 5 + v * 2
    if split == "practice":
        return (
            [
                numeric("p_and", f"In C, what is `{x} & {y}` in decimal?", x & y, 2),
                numeric("p_lshift", f"In C, what is `({v + 3} << 2)` in decimal?", (v + 3) << 2, 1),
                choice("p_xor_id", f"For any unsigned integer `n`, what is `n ^ n` in C (case {v+1})?", "0", ["n", "1", "~n"], v, 3),
            ],
            [
                numeric("p_or_xor", f"In C, evaluate `({x} | {y}) ^ ({v + 2})`.", (x | y) ^ (v + 2), 5),
                numeric("p_rshift", f"In C, what is `({x * 4 + 3} >> 2)`?", (x * 4 + 3) >> 2, 4),
                choice("p_bit_set", f"Which C expression sets bit `k={v+1}` (0-indexed) of `unsigned int x`?", f"x | (1U << {v+1})", [f"x & (1U << {v+1})", f"x ^ (1U << {v+1})", f"x << {v+1}"], v, 6),
            ],
            [
                numeric("p_mask_extract", f"In C, what is `(({x * 13 + 7} >> 2) & 7)`?", ((x * 13 + 7) >> 2) & 7, 8),
                select("p_bit_props", f"Which statements about C bitwise operators (batch {v+1}) are true?", [("`(x & (x - 1)) == 0` checks if positive `x` is a power of 2", True), ("Left-shifting a signed negative integer is undefined behavior in C11", True), ("`~0` equals `1` on 32-bit two's complement", False), ("`x ^ y ^ y` equals `x`", True)], v, 9),
                numeric("p_parity_step", f"In C, `unsigned int n = {29 + v * 7}; n ^= n >> 2; n &= 3;` yields what decimal value?", (29 + v * 7 ^ ((29 + v * 7) >> 2)) & 3, 10),
            ],
        )
    return (
        [
            numeric("h_or", f"In C, what is `{x + 1} | {y}` in decimal?", (x + 1) | y, 2),
            numeric("h_xor", f"In C, evaluate `{x} ^ {y}`.", x ^ y, 3),
            choice("h_clear_bit", f"Which expression clears bit `{v+2}` of `unsigned int x`?", f"x & ~(1U << {v+2})", [f"x | ~(1U << {v+2})", f"x ^ (1U << {v+2})", f"x >> {v+2}"], v, 1),
        ],
        [
            numeric("h_shift_combo", f"In C, compute `(({x} << 1) & 15) | ({v + 1})`.", ((x << 1) & 15) | (v + 1), 5),
            choice("h_lsb", f"For positive integer `x` in C (variant {v+1}), what does `x & -x` isolate?", "Lowest set bit of x", ["Highest set bit of x", "Bitwise complement of x", "Parity of x"], v, 6),
            numeric("h_toggle", f"In C, start with `unsigned int m = {x}; m ^= (1U << 2);` — what is `m`?", x ^ 4, 4),
        ],
        [
            numeric("h_pack_bytes", f"In C, evaluate `((0x0{v+2}U << 4) | 0x0{v+5}U) & 0x3FU` in decimal.", (((v + 2) << 4) | (v + 5)) & 0x3F, 9),
            select("h_bit_traps", f"Which C bitwise statements (variant {v+1}) are accurate?", [("`&` has lower precedence than `==`", True), ("`~x` flips all bits of `x`", True), ("`x << 3` always equals `x * 6`", False), ("`x & 1` equals `1` iff `x` is odd", True)], v, 8),
            numeric("h_swap_nibbles", f"In C, for `unsigned char b = {0x3A + v * 5};`, what is `((b & 0x0F) << 4) | (b >> 4)` in decimal?", (((0x3A + v * 5) & 0x0F) << 4) | ((0x3A + v * 5) >> 4), 10),
        ],
    )


def _c_trace_loop_break(n: int, skip: int, stop: int) -> int:
    s = 0
    for i in range(1, n + 1):
        if i % skip == 0:
            continue
        if i >= stop:
            break
        s += i
    return s


def c_break_continue(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n, sk, st = 8 + v * 2, 2 + (v % 2), 6 + v
    if split == "practice":
        return (
            [
                numeric("p_break_cnt", f"In `for(int i=0;i<{n};i++){{ if(i=={st-2}) break; }}`, how many iterations complete before `break`?", st - 2, 2),
                choice("p_cont_role", f"In a `for(init; cond; incr)` loop (variant {v+1}), what runs immediately after `continue`?", "The increment expression `incr`", ["`init`", "Statement after the loop", "The loop body restarts skipping `incr`"], v, 1),
                numeric("p_cont_sum", f"Compute `s` after `int s=0; for(int i=1;i<={5+v};i++){{ if(i%2==0) continue; s+=i; }}`.", sum(i for i in range(1, 6 + v) if i % 2 != 0), 3),
            ],
            [
                numeric("p_bc_mix", f"Find `s` after: `int s=0; for(int i=1;i<={n};i++){{ if(i%{sk}==0) continue; if(i>={st}) break; s+=i; }}`.", _c_trace_loop_break(n, sk, st), 5),
                choice("p_while_cont", f"In `int i={v}; while(i<5){{ if(i==2) continue; i++; }}`, what happens?", "Infinite loop when i reaches 2", ["Prints 0 1 3 4", "Terminates with i=5", "Syntax error"], v, 6),
                numeric("p_switch_break", f"In `int x={v+1}, s=0; for(int i=0;i<4;i++){{ if(i==x) break; s+=10; }}`, what is `s`?", (v + 1) * 10, 4),
            ],
            [
                numeric("p_nested_break", f"Compute `c` after `int c=0; for(int i=0;i<4;i++) for(int j=0;j<4;j++){{ if(j=={v+1}) break; c++; }}`.", 4 * (v + 1), 8),
                select("p_bc_rules", f"Select true statements on `break` and `continue` in C (set {v+1}):", [("`break` exits only the innermost enclosing loop or switch", True), ("`continue` can be used directly inside a `switch` not enclosed in a loop", False), ("In `do-while`, `continue` jumps to the `while(cond)` check", True), ("`break` skips the update clause of a `for` loop", True)], v, 9),
                numeric("p_nested_cont", f"Compute `s` after `int s=0; for(int i=1;i<=3;i++) for(int j=1;j<=4;j++){{ if((i+j)%{2+v%2}==0) continue; s+=i; }}`.", sum(i for i in range(1, 4) for j in range(1, 5) if (i + j) % (2 + v % 2) != 0), 10),
            ],
        )
    return (
        [
            numeric("h_break_sum", f"Find `s`: `int s=0; for(int i=1;i<={n};i++){{ if(i=={4+v}) break; s+=i; }}`.", sum(range(1, 4 + v)), 2),
            choice("h_cont_def", f"What does `continue` inside a C `while` loop do (case {v+1})?", "Jumps to the loop condition check", ["Exits the loop immediately", "Exits the function", "Skips the next loop after this one"], v, 1),
            numeric("h_skip_mult", f"Find `cnt`: `int cnt=0; for(int i=1;i<={7+v};i++){{ if(i%3==0) continue; cnt++; }}`.", sum(1 for i in range(1, 8 + v) if i % 3 != 0), 3),
        ],
        [
            numeric("h_combo_bc", f"Evaluate `s`: `int s=0; for(int i=1;i<={n+2};i++){{ if(i%{sk+1}==0) continue; if(i>={st+1}) break; s+=i; }}`.", _c_trace_loop_break(n + 2, sk + 1, st + 1), 5),
            numeric("h_outer_cont", f"Find `s`: `int s=0; for(int i=1;i<=4;i++){{ if(i=={v+2}) continue; for(int j=1;j<=3;j++){{ if(j==3) break; s++; }} }}`.", 3 * 2, 6),
            choice("h_nested_scope", f"If `break` runs inside an inner `for` loop inside an outer `while` loop (variant {v+1}), control transfers to:", "The statement immediately after the inner `for` loop", ["After the outer `while` loop", "The inner loop's increment", "The outer loop's condition"], v, 4),
        ],
        [
            numeric("h_label_less", f"Compute `tot`: `int tot=0; for(int i=1;i<=4;i++) for(int j=1;j<=4;j++){{ if(i==j) continue; if(i+j>{5+v}) break; tot++; }}`.", sum(1 for i in range(1, 5) for j in range(1, 5) if i != j and not any(i + k > 5 + v for k in range(1, j + 1))), 9),
            select("h_bc_semantics", f"Which statements accurately describe C jump behavior (case {v+1})?", [("`break` inside a loop-enclosed `switch` exits only the `switch`", True), ("`continue` inside a loop-enclosed `switch` skips to the next iteration of the enclosing loop", True), ("`break` frees heap memory allocated in the loop", False), ("A `for` loop's condition is re-evaluated after `continue` executes its update expression", True)], v, 8),
            numeric("h_bc_trace2", f"Find `k`: `int k=0; for(int i=0;i<{5+v};i++){{ k+=2; if(i%2==1) continue; k+=1; if(k>{7+v}) break; }}`.", __import__('functools').reduce(lambda st, i: st if st[1] else ((st[0]+2, False) if i%2==1 else (st[0]+3, st[0]+3 > (7+v))), range(5+v), (0, False))[0], 10),
        ],
    )


def c_data_types(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                numeric("p_char_bits", f"In standard C on 8-bit byte systems, how many bits are in `sizeof(char) * 8` (question {v+1})?", 8, 1),
                choice("p_float_fmt", f"Which C format specifier prints a `double` (set {v+1})?", "%lf", ["%d", "%c", "%u"], v, 2),
                numeric("p_int_bytes", f"On LP64 (64-bit Linux) where `sizeof(int)=4` and `sizeof(double)=8`, what is `{v+2} * sizeof(int) + sizeof(double)`?", (v + 2) * 4 + 8, 3),
            ],
            [
                numeric("p_uchar_wrap", f"In C, `unsigned char c = {250 + v}; c += 10;` gives what decimal value of `c`?", (250 + v + 10) % 256, 5),
                choice("p_signed_range", f"What is the minimum value of a standard 8-bit `signed char` (variant {v+1})?", "-128", ["-127", "-256", "0"], v, 4),
                numeric("p_arr_bytes", f"If `sizeof(short) == 2`, how many bytes does `short a[{6 + v * 2}];` occupy?", 2 * (6 + v * 2), 6),
            ],
            [
                numeric("p_struct_pad_approx", f"Assuming `sizeof(int)=4` (4-byte aligned) and `sizeof(char)=1`, what is `sizeof(struct {{ char a; int b; char c; }})` on standard x86-64 C (variant {v+1})?", 12, 9),
                select("p_type_facts", f"Which statements about C primitive types (set {v+1}) are guaranteed by the C standard?", [("`sizeof(char) == 1` always", True), ("`sizeof(int) <= sizeof(long)`", True), ("`sizeof(int) == 4` on every architecture", False), ("Unsigned integer overflow wraps modulo `2^N`", True)], v, 8),
                numeric("p_uint16_wrap", f"In C (`uint16_t`), what is `(uint16_t)({65530 + v} + 15)`?", (65530 + v + 15) % 65536, 10),
            ],
        )
    return (
        [
            choice("h_bool_type", f"Which header introduced `_Bool` alias `bool` in C99 (variant {v+1})?", "<stdbool.h>", ["<stdlib.h>", "<stdint.h>", "<ctype.h>"], v, 1),
            numeric("h_arr_int_bytes", f"Given `sizeof(int) == 4`, how many bytes is `int x[{4 + v * 3}];`?", 4 * (4 + v * 3), 2),
            numeric("h_schar_max", f"What is the maximum value of an 8-bit `signed char` (question {v+1})?", 127, 3),
        ],
        [
            numeric("h_u8_sub", f"In C, `uint8_t u = {3 + v}; u -= 8;` produces what value?", (3 + v - 8) % 256, 5),
            choice("h_sizeof_op", f"At which stage is `sizeof(int)` normally evaluated in C (variant {v+1})?", "Compile time (except for VLAs)", ["Only at link time", "Always at runtime via malloc", "Preprocessor macro pass"], v, 6),
            numeric("h_ptr_size", f"On a 64-bit platform where pointers are 8 bytes and `char` is 1 byte, what is `sizeof(char*) + {v+1}*sizeof(char)`?", 8 + v + 1, 4),
        ],
        [
            numeric("h_struct_order", f"On 64-bit x86 (`char`=1, `int`=4, `double`=8), what is `sizeof(struct {{ char a; char b; int c; double d; }})` (variant {v+1})?", 16, 8),
            select("h_type_ub", f"Which statements about C data types & representation (set {v+1}) are true?", [("Signed integer overflow is undefined behavior in C", True), ("`float` typically uses IEEE-754 single precision (32 bits)", True), ("`char` is guaranteed to be signed on all platforms", False), ("`size_t` is an unsigned integer type", True)], v, 9),
            numeric("h_u16_sub", f"In C (`uint16_t`), evaluate `(uint16_t)({v + 2} - 10)`.", (v + 2 - 10) % 65536, 10),
        ],
    )


def c_for_loop(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 4 + v
    if split == "practice":
        return (
            [
                numeric("p_for_cnt", f"How many times does `for(int i=0; i<{n+2}; i++)` execute?", n + 2, 1),
                numeric("p_for_sum", f"What is `s` after `int s=0; for(int i=1; i<={n}; i++) s += i;`?", n * (n + 1) // 2, 2),
                choice("p_for_parts", f"In `for(A; B; C)`, which part is checked before every iteration (variant {v+1})?", "B", ["A", "C", "A and C"], v, 3),
            ],
            [
                numeric("p_for_step2", f"Compute `s`: `int s=0; for(int i=1; i<={2*n+1}; i+=2) s += i;`.", (n + 1) ** 2, 5),
                numeric("p_for_down", f"Compute `s`: `int s=0; for(int i={n+2}; i>=2; i-=2) s += i;`.", sum(range(n + 2, 1, -2)), 6),
                choice("p_for_zero", f"How many times does `for(int i={n}; i<{n}; i++)` execute?", "0", ["1", str(n), "Infinite"], v, 4),
            ],
            [
                numeric("p_for_geom", f"Compute `i` when `for(i=1; i<{2**(v+3)+1}; i*=2);` finishes.", 2 ** (v + 4), 8),
                select("p_for_valid", f"Which statements about C `for` loops (set {v+1}) are true?", [("All three expressions in `for(;;)` are optional", True), ("A `for` loop with omitted condition `for(i=0;;i++)` defaults the condition to true", True), ("Variables declared in the `for` header in C99 remain in scope after the loop", False), ("The update expression runs after the body on each iteration", True)], v, 9),
                numeric("p_for_comma", f"Compute `s`: `int s=0; for(int i=0, j={n}; i<j; i++, j--) s += (j - i);`.", sum(j - i for i, j in zip(range(n), range(n, 0, -1)) if i < j), 10),
            ],
        )
    return (
        [
            numeric("h_for_iter", f"How many iterations does `for(int i=2; i<={n+4}; i++)` run?", n + 3, 2),
            numeric("h_for_even", f"Compute `s`: `int s=0; for(int i=2; i<={2*n}; i+=2) s += i;`.", sum(range(2, 2 * n + 1, 2)), 3),
            choice("h_for_init", f"In `for(A; B; C)`, how many times does `A` run if the loop body executes 5 times (case {v+1})?", "1", ["0", "5", "6"], v, 1),
        ],
        [
            numeric("h_for_off", f"Compute `cnt`: `int cnt=0; for(int i=-{v+1}; i<={v+2}; i++) cnt++;`.", 2 * v + 4, 4),
            numeric("h_for_prod", f"Compute `p`: `int p=1; for(int i=1; i<={v+3}; i++) p *= 2;`.", 2 ** (v + 3), 5),
            choice("h_for_semi", f"What happens with `for(int i=0; i<{n}; i++);` (note trailing semicolon, variant {v+1})?", f"Body is empty; loop finishes with i={n}", ["Compile error", "Runs infinitely", f"Runs body {n} times"], v, 6),
        ],
        [
            numeric("h_for_dbl", f"Compute `s`: `int s=0; for(int i=1; i<={n+3}; i*=2) s += i;`.", sum(2**k for k in range(10) if 2**k <= n + 3), 8),
            select("h_for_edge", f"Identify valid statements on C `for` loops (variant {v+1}):", [("Multiple loop variables can be updated using the comma operator", True), ("Modifying the loop variable inside the body affects the next iteration check", True), ("The loop condition is evaluated after the first body execution", False), ("An empty condition in `for(;;)` creates an unbounded loop unless exited inside", True)], v, 9),
            numeric("h_for_rev_step", f"Find final `s`: `int s=0; for(int i={10+v*2}; i>0; i-=3) s += i;`.", sum(range(10 + v * 2, 0, -3)), 10),
        ],
    )


def c_function_definition_call(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 3 + v, 5 + v
    if split == "practice":
        return (
            [
                numeric("p_fn_add", f"If `int f(int x) {{ return x + {a}; }}`, what is `f({b})`?", a + b, 1),
                choice("p_fn_void", f"What return type denotes a C function that returns no value (set {v+1})?", "void", ["null", "none", "empty"], v, 2),
                numeric("p_fn_two", f"If `int g(int x, int y) {{ return 2*x - y; }}`, what is `g({b}, {a})`?", 2 * b - a, 3),
            ],
            [
                numeric("p_fn_comp", f"Given `int f(int x){{return x+2;}}` and `int g(int x){{return x*{a};}}`, compute `g(f({b}))`.", (b + 2) * a, 5),
                choice("p_fn_proto", f"Why is a function prototype placed before `main` in C (variant {v+1})?", "So the compiler can type-check calls before the definition", ["To allocate heap memory for the function", "To execute the function before `main`", "To prevent recursion"], v, 4),
                numeric("p_fn_early_ret", f"Given `int h(int x){{ if(x>{a}) return x-1; return x+5; }}`, what is `h({a}) + h({a+2})`?", (a + 5) + (a + 1), 6),
            ],
            [
                numeric("p_fn_nest", f"Given `int f(int x){{return x*2+1;}}`, what is `f(f({v+2}))`?", ((v + 2) * 2 + 1) * 2 + 1, 8),
                select("p_fn_rules", f"Which statements about C functions (set {v+1}) are true?", [("C does not allow nested function definitions in standard C11", True), ("A `return` statement immediately exits the current function", True), ("Every C function must accept at least one parameter", False), ("Arguments in C are evaluated before entering the function body", True)], v, 9),
                numeric("p_fn_chain", f"With `int p(int x){{return x+1;}}` and `int q(int a,int b){{return a*b;}}`, evaluate `q(p({a}), p({b}))`.", (a + 1) * (b + 1), 10),
            ],
        )
    return (
        [
            numeric("h_fn_mul", f"If `int f(int x) {{ return x * {a}; }}`, what is `f({b})`?", a * b, 1),
            choice("h_fn_entry", f"Which function is the standard entry point of a hosted C program (case {v+1})?", "main", ["start", "init", "run"], v, 2),
            numeric("h_fn_sub", f"If `int f(int x, int y) {{ return x*x - y; }}`, what is `f({a+2}, {b})`?", (a + 2) ** 2 - b, 3),
        ],
        [
            numeric("h_fn_compose", f"Given `int f(int x){{return x*3;}}` and `int g(int x){{return x-{v+1};}}`, compute `f(g({b}))`.", (b - (v + 1)) * 3, 5),
            choice("h_fn_ret_mismatch", f"What happens if a non-`void` C function reaches its closing `}}` without executing `return` and the caller uses its value (case {v+1})?", "Undefined behavior", ["Always returns 0", "Compile-time halt guaranteed", "Returns the last local variable"], v, 6),
            numeric("h_fn_branch", f"If `int k(int n){{ if(n%2==0) return n/2; return 3*n+1; }}`, compute `k({v+4}) + k({v+5})`.", (lambda n: n // 2 if n % 2 == 0 else 3 * n + 1)(v + 4) + (lambda n: n // 2 if n % 2 == 0 else 3 * n + 1)(v + 5), 4),
        ],
        [
            numeric("h_fn_triple", f"With `int f(int x){{return x+3;}}` and `int g(int x){{return 2*x;}}`, compute `f(g(f({v+1})))`.", 2 * (v + 4) + 3, 8),
            select("h_fn_specs", f"Which statements about C function declarations and calls (variant {v+1}) are accurate?", [("A function declaration may omit parameter names and keep only types", True), ("Returning a pointer to a local non-static variable causes a dangling pointer", True), ("C supports overloading two functions with the same name and different parameter types", False), ("A `void` function may contain `return;` with no expression", True)], v, 9),
            numeric("h_fn_comb", f"Given `int f(int x,int y){{return x>y ? x-y : y-x;}}`, compute `f(f({a},{b*2}), {a+1})`.", abs(abs(a - b * 2) - (a + 1)), 10),
        ],
    )


def _eval_ifelse(x: int, v: int) -> int:
    if x > 10:
        return x * 2 if x % 2 == 0 else x + 5
    elif x > 5:
        return x + 3 + v
    return x * 3


def c_if_else(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    x1, x2 = 4 + v * 2, 11 + v * 2
    if split == "practice":
        return (
            [
                numeric("p_if_simple", f"In C, `int x={x1}, y=0; if(x>5) y=10; else y=20;` sets `y` to:", 10 if x1 > 5 else 20, 1),
                choice("p_if_truth", f"In C, which integer value counts as `false` in `if(expr)` (case {v+1})?", "0", ["-1", "1", "Any negative integer"], v, 2),
                numeric("p_elif", f"In `int x={x1+2}, r=0; if(x<5) r=1; else if(x<9) r=2; else r=3;`, what is `r`?", 1 if x1 + 2 < 5 else (2 if x1 + 2 < 9 else 3), 3),
            ],
            [
                numeric("p_nest_if", f"Trace `int x={x2}, r; if(x>10){{ if(x%2==0) r=x*2; else r=x+5; }} else if(x>5) r=x+3+{v}; else r=x*3;` — what is `r`?", _eval_ifelse(x2, v), 5),
                choice("p_dangle_else", f"In `if(a) if(b) x=1; else x=2;`, which `if` does `else` match in C (variant {v+1})?", "The inner `if(b)`", ["The outer `if(a)`", "Neither (syntax error)", "Both"], v, 6),
                numeric("p_assign_cond", f"In C, `int x={v+1}, y=0; if(x=0) y=5; else y=9;` leaves `y` as:", 9, 4),
            ],
            [
                numeric("p_if_chain", f"Evaluate `r = f({x2}) + f({x1})` where `f(x)` returns `x*2` if `x>10 && x%2==0`, `x+5` if `x>10`, `x+3+{v}` if `x>5`, else `x*3`.", _eval_ifelse(x2, v) + _eval_ifelse(x1, v), 8),
                select("p_if_rules", f"Which statements on C conditionals (set {v+1}) are true?", [("Nonzero integers evaluate to true in `if`", True), ("`else` always binds to the nearest unmatched preceding `if`", True), ("`if(a == 1, 2)` checks if `a` equals 1 or 2", False), ("Omitting braces around a multi-statement `if` body executes only the first statement conditionally", True)], v, 9),
                numeric("p_ternary_nest", f"In C, evaluate `int a={v+3}, b={v+6}; (a>b ? a*2 : (b%2==0 ? b+4 : b-1))`.", (v + 6 + 4) if (v + 6) % 2 == 0 else (v + 6 - 1), 10),
            ],
        )
    return (
        [
            numeric("h_if_basic", f"In C, `int a={x1}, b=1; if(a%2==0) b=7; else b=9;` gives `b =`:", 7 if x1 % 2 == 0 else 9, 2),
            choice("h_if_brace", f"In `if(0) x=1; x=2;` (initially `x=0`), what is `x` afterward (variant {v+1})?", "2", ["0", "1", "Compile error"], v, 1),
            numeric("h_elif2", f"In `int k={x2-3}, ans; if(k>=10) ans=100; else if(k>=6) ans=50; else ans=10;`, what is `ans`?", 100 if x2 - 3 >= 10 else (50 if x2 - 3 >= 6 else 10), 3),
        ],
        [
            numeric("h_nest_if2", f"Trace `x={x1+4}`: `if(x>10) r=(x%2==0?x*2:x+5); else if(x>5) r=x+3+{v}; else r=x*3;` — what is `r`?", _eval_ifelse(x1 + 4, v), 5),
            choice("h_assign_trap", f"If `int x = 3;` and `if (x = 5)` executes (variant {v+1}), what happens?", "x becomes 5 and the `if` branch runs", ["Condition is false", "Compiler rejects `=` inside `if`", "x stays 3"], v, 6),
            numeric("h_cond_op", f"Compute `int x={v+4}; int y = (x%3==0) ? x*4 : x+4;`.", (v + 4) * 4 if (v + 4) % 3 == 0 else (v + 4) + 4, 4),
        ],
        [
            numeric("h_multi_branch", f"Compute `r`: `int a={v+2}, b={v+5}, r=0; if(a<b){{ if(b%2==0) r=a+b; else r=b*2; }} else r=a*3;`.", (v + 2) + (v + 5) if (v + 5) % 2 == 0 else (v + 5) * 2, 8),
            select("h_cond_traps", f"Identify true statements about C `if-else` & ternary expressions (case {v+1}):", [("The conditional operator `?:` only evaluates the chosen branch", True), ("`if(5 > 3 > 1)` evaluates `(5 > 3) > 1` i.e. `1 > 1` (false)", True), ("`else if` is a distinct single keyword requiring no outer `if`", False), ("`!` converts any nonzero scalar to `0`", True)], v, 9),
            numeric("h_triple_if", f"Compute `r`: `int x={x2+1}; int r = (x>12) ? ((x%3==0)? x/3 : x+2) : x*2;`.", (lambda x: (x // 3 if x % 3 == 0 else x + 2) if x > 12 else x * 2)(x2 + 1), 10),
        ],
    )


def c_nested_loops(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n, m = 3 + v, 4 + v
    if split == "practice":
        return (
            [
                numeric("p_nl_rect", f"How many times does `c++` run in `for(int i=0;i<{n};i++) for(int j=0;j<{m};j++) c++;`?", n * m, 1),
                numeric("p_nl_tri", f"How many times does `c++` run in `for(int i=0;i<{n+1};i++) for(int j=0;j<=i;j++) c++;`?", (n + 1) * (n + 2) // 2, 3),
                choice("p_nl_order", f"In a 2D row-by-column nested loop (outer `r`, inner `c`, variant {v+1}), which index advances faster?", "Column index `c`", ["Row index `r`", "Both advance simultaneously", "Depends on compiler flags"], v, 2),
            ],
            [
                numeric("p_nl_sum", f"Find `s`: `int s=0; for(int i=1;i<={n};i++) for(int j=1;j<={m};j++) s += (i+j);`.", sum(i + j for i in range(1, n + 1) for j in range(1, m + 1)), 5),
                numeric("p_nl_diag", f"Find `c`: `int c=0; for(int i=0;i<{m};i++) for(int j=i+1;j<{m};j++) c++;`.", m * (m - 1) // 2, 4),
                choice("p_nl_complexity", f"A loop `for(i=1;i<=N;i++) for(j=1;j<=i;j++)` performs how many inner steps (set {v+1})?", "N(N+1)/2", ["N^2", "2N", "N log N"], v, 6),
            ],
            [
                numeric("p_nl_log", f"Find `c`: `int c=0; for(int i=1;i<={8*(v+1)};i*=2) for(int j=0;j<i;j++) c++;`.", sum(i for i in [1, 2, 4, 8, 16, 32] if i <= 8 * (v + 1)), 9),
                select("p_nl_props", f"Which statements on nested C loops (variant {v+1}) are true?", [("An `N x M` nested loop executes the inner body `N * M` times when independent", True), ("Shadowing an outer loop variable `i` inside an inner loop is illegal in C", False), ("Inner loop with `j` from `i` to `N-1` executes `N(N+1)/2` times", True), ("Total iterations of `for(i=1;i<=N;i*=2) for(j=0;j<N;j++)` is `Theta(N log N)`", True)], v, 8),
                numeric("p_nl_3d", f"Compute `c`: `int c=0; for(int i=1;i<=3;i++) for(int j=1;j<=i;j++) for(int k=1;k<=j+{v};k++) c++;`.", sum(j + v for i in range(1, 4) for j in range(1, i + 1)), 10),
            ],
        )
    return (
        [
            numeric("h_nl_grid", f"How many times does `c++` run in `for(int i=1;i<={n};i++) for(int j=1;j<={m+1};j++) c++;`?", n * (m + 1), 2),
            numeric("h_nl_strict_tri", f"How many iterations run in `for(int i=0;i<{m+1};i++) for(int j=0;j<i;j++)`?", (m + 1) * m // 2, 3),
            choice("h_nl_outer", f"If outer loop runs `4` times and inner loop runs `5` times (variant {v+1}), how many times does the inner loop reset its counter?", "4", ["5", "20", "1"], v, 1),
        ],
        [
            numeric("h_nl_prod", f"Find `s`: `int s=0; for(int i=1;i<={n};i++) for(int j=1;j<=i;j++) s += i*j;`.", sum(i * j for i in range(1, n + 1) for j in range(1, i + 1)), 5),
            numeric("h_nl_cond", f"Find `c`: `int c=0; for(int i=0;i<{m};i++) for(int j=0;j<{m};j++) if(i!=j) c++;`.", m * (m - 1), 4),
            choice("h_nl_bound", f"In `for(i=N;i>=1;i/=2) for(j=0;j<i;j++)` (case {v+1}), total inner executions scale as:", "Theta(N)", ["Theta(N log N)", "Theta(N^2)", "Theta(log N)"], v, 6),
        ],
        [
            numeric("h_nl_halving", f"Compute `c`: `int c=0; for(int i={16*(v+1)};i>=1;i/=2) for(int j=0;j<i;j++) c++;`.", sum((16 * (v + 1)) >> k for k in range(10) if ((16 * (v + 1)) >> k) >= 1), 9),
            select("h_nl_facts", f"Select accurate statements about nested loops (case {v+1}):", [("Breaking from an inner loop does not terminate the outer loop", True), ("`for(i=0;i<n;i++) for(j=0;j<m;j++)` visits `n * m` pairs", True), ("A dependent inner loop bound `j < i` always changes complexity to `O(n)`", False), ("Row-major traversal in C favors `a[i][j]` with `j` as the inner loop", True)], v, 8),
            numeric("h_nl_sum3", f"Compute `s`: `int s=0; for(int i=1;i<={3+v};i++) for(int j=i;j<={3+v};j++) s += (j - i + 1);`.", sum(j - i + 1 for i in range(1, 4 + v) for j in range(i, 4 + v)), 10),
        ],
    )


def c_pass_by_value(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    x = 10 + v * 3
    if split == "practice":
        return (
            [
                numeric("p_pbv_basic", f"In C: `void inc(int a){{ a+=5; }} int main(){{ int x={x}; inc(x); }}` — what is `x` in `main` afterward?", x, 1),
                choice("p_pbv_swap", f"Can `void swap(int a, int b) {{ int t=a; a=b; b=t; }}` swap two `int` variables in `main` (case {v+1})?", "No, parameters are copies of arguments", ["Yes, C passes scalars by reference", "Yes, if variables share names", "Only for negative integers"], v, 2),
                numeric("p_pbv_ret", f"Given `int bump(int a){{ a*={v+2}; return a; }}` and `int x=4; int y=bump(x);`, what is `x + y`?", 4 + 4 * (v + 2), 3),
            ],
            [
                numeric("p_pbv_ptr", f"Given `void add(int *p, int b){{ *p += b; b += 10; }}` and `int x={x}, y=3; add(&x, y);`, what is `x + y`?", (x + 3) + 3, 5),
                choice("p_pbv_arr", f"When an array `int a[5]` is passed to `void f(int a[])` in C (variant {v+1}), what is actually passed by value?", "A pointer to `a[0]`", ["A full copy of all 5 elements", "An unmodifiable value only", "A reference variable"], v, 6),
                numeric("p_pbv_shadow", f"With `int x={x}; int f(int x){{ x+=7; return x; }}`, calling `int z = f(x);` leaves `x + z` equal to:", x + (x + 7), 4),
            ],
            [
                numeric("p_pbv_mix", f"In C: `int f(int a, int *b){{ a+=4; *b+=a; return a; }}` called as `int x={v+2}, y=5; int r = f(x, &y);` gives `x + y + r =`:", (v + 2) + (5 + v + 6) + (v + 6), 8),
                select("p_pbv_rules", f"Which statements about C parameter passing (set {v+1}) are true?", [("All scalar arguments in C are passed by value", True), ("Passing `&x` passes a pointer value, allowing modification of `x` via `*p`", True), ("Modifying a parameter inside the callee changes the caller's variable automatically", False), ("A `struct` passed by value copies its fields into the callee", True)], v, 9),
                numeric("p_pbv_ptr_swap", f"Given `void g(int *p, int *q){{ int t=*p; *p=*q+1; *q=t+2; }}` with `int a={v+3}, b={v+8}; g(&a, &b);`, find `a * 2 + b`.", ((v + 8) + 1) * 2 + ((v + 3) + 2), 10),
            ],
        )
    return (
        [
            numeric("h_pbv_no_chg", f"In `void f(int n){{ n=99; }} int main(){{ int k={x}; f(k); }}`, what is `k` after `f(k)`?", x, 1),
            choice("h_pbv_how", f"How do C functions modify a caller's scalar `int` variable (variant {v+1})?", "Pass its address `&x` to a pointer parameter `int *p`", ["Declare parameter as `ref int x`", "Use pass-by-name automatically", "Name the parameter identically"], v, 2),
            numeric("h_pbv_diff", f"If `int f(int a){{ a+=4; return a*2; }}` and `int x={v+5}; int y=f(x);`, what is `y - x`?", ((v + 5 + 4) * 2) - (v + 5), 3),
        ],
        [
            numeric("h_pbv_struct", f"Given `struct S{{int a;}}; void f(struct S s){{ s.a=50; }}` and `struct S s={{{x}}}; f(s);`, what is `s.a` afterward?", x, 6),
            numeric("h_pbv_ptr2", f"With `void upd(int *p, int v){{ *p = *p * 2 + v; }}` and `int a={v+4}, b=3; upd(&a, b);`, find `a + b`.", ((v + 4) * 2 + 3) + 3, 5),
            choice("h_pbv_ptr_reassign", f"In `void f(int *p){{ int z=9; p=&z; }}` called with `int x=1, *q=&x; f(q);` (case {v+1}), what does `*q` equal afterward?", "1", ["9", "NULL", "Undefined"], v, 4),
        ],
        [
            numeric("h_pbv_two_ptrs", f"In `int h(int *p, int q){{ *p += q; q *= 2; return *p + q; }}` with `int a={v+5}, b=3; int c=h(&a, b);`, find `a + b + c`.", (v + 8) + 3 + ((v + 8) + 6), 8),
            select("h_pbv_facts", f"Select true statements on C argument passing (case {v+1}):", [("Passing a pointer `p` passes the address by value", True), ("Callee modifications to a pointer parameter `p = &other` do not change the caller's pointer", True), ("Passing a `struct` directly passes it by reference in C", False), ("Changes via `*p` mutate the caller's pointed-to object", True)], v, 9),
            numeric("h_pbv_alias", f"In `void f(int *p, int *q){{ *p += 3; *q *= 2; }}` called as `int x={v+4}; f(&x, &x);`, what is `x` afterward?", ((v + 4) + 3) * 2, 10),
        ],
    )


def c_program_structure(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ps_hdr", f"Which preprocessor directive includes standard I/O declarations in C (case {v+1})?", "#include <stdio.h>", ["import stdio;", "#define <stdio.h>", "using namespace std;"], v, 1),
                numeric("p_ps_ret0", f"What exit status code does `return 0;` from `main()` conventionally signify to the OS (set {v+1})?", 0, 2),
                choice("p_ps_stage", f"Which phase runs FIRST in building a C executable (variant {v+1})?", "Preprocessing", ["Linking", "Assembly", "Machine code execution"], v, 3),
            ],
            [
                choice("p_ps_link", f"Which build phase resolves calls like `printf` to library object code (case {v+1})?", "Linker", ["Preprocessor", "Lexical analyzer", "Loader"], v, 5),
                choice("p_ps_macro", f"Which directive defines a constant `N` before compilation starts (variant {v+1})?", f"#define N {10+v}", [f"int N = {10+v};", f"#include N {10+v}", f"const N := {10+v}"], v, 4),
                choice("p_ps_undef", f"Calling a function declared in a header whose `.c` definition was not linked causes what error (case {v+1})?", "Linker error (undefined reference)", ["Preprocessor error", "Runtime segmentation fault always", "Syntax error in parser"], v, 6),
            ],
            [
                choice("p_ps_order", f"What is the exact 4-stage C build pipeline order (set {v+1})?", "Preprocess -> Compile -> Assemble -> Link", ["Compile -> Preprocess -> Link -> Assemble", "Preprocess -> Assemble -> Compile -> Link", "Link -> Compile -> Preprocess -> Assemble"], v, 8),
                select("p_ps_facts", f"Which statements about C compilation & program structure (set {v+1}) are true?", [("Lines beginning with `#` are handled by the C preprocessor", True), ("The linker combines object files (`.o`) into an executable", True), ("Header files contain only runtime binary instructions", False), ("Every hosted C program requires a `main` function", True)], v, 9),
                numeric("p_ps_macro_eval", f"With `#define SQ(x) x*x` (no extra parens), what does `SQ({v+2}+1)` expand to and evaluate to in C?", (v + 2) + 1 * (v + 2) + 1, 10),
            ],
        )
    return (
        [
            choice("h_ps_entry", f"What is the standard signature return type of `main` in C11 (variant {v+1})?", "int", ["void", "char", "float"], v, 1),
            choice("h_ps_comment", f"Which token pair encloses a multi-line C comment (set {v+1})?", "/* ... */", ["# ... #", "<!-- ... -->", "-- ... --"], v, 2),
            choice("h_ps_obj", f"What does the assembler stage output from `.s` assembly in GCC (variant {v+1})?", "Object file (.o)", ["Header file (.h)", "Preprocessed source (.i)", "Shared library source (.c)"], v, 3),
        ],
        [
            choice("h_ps_guard", f"Why are `#ifndef HEADER_H` include guards used in C headers (case {v+1})?", "Prevent duplicate definitions when a header is included multiple times", ["Speed up runtime loops", "Encrypt source strings", "Enable dynamic linking"], v, 5),
            choice("h_ps_semicolon", f"Missing a semicolon at the end of a C statement triggers an error during which stage (set {v+1})?", "Compilation (syntax parsing)", ["Linking", "Runtime execution", "Preprocessing"], v, 4),
            choice("h_ps_quote", f"What is the typical difference between `#include \"my.h\"` and `#include <stdio.h>` (case {v+1})?", "`\"...\"` searches the local/project directory before system include paths", ["`<...>` skips preprocessing", "`\"...\"` runs only at link time", "They are disallowed together"], v, 6),
        ],
        [
            numeric("h_ps_macro_trap", f"With `#define MUL(a,b) a*b`, what value does `MUL({v+2}+1, {v+3}+1)` evaluate to in C?", (v + 2) + 1 * (v + 3) + 1, 9),
            select("h_ps_pipeline", f"Select true statements about C program translation (case {v+1}):", [("The preprocessor strips comments and expands `#include` and `#define`", True), ("Compilation translates preprocessed C into assembly code", True), ("Syntax errors are caught by the linker", False), ("Header guards prevent redefinition errors across multiple includes in one translation unit", True)], v, 8),
            numeric("h_ps_macro_parens", f"With `#define DBL(x) (2*(x))`, evaluate `DBL({v+3}+2) + 1`.", 2 * (v + 5) + 1, 10),
        ],
    )


def c_relational_logical_operators(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 3 + v, 6 + v
    if split == "practice":
        return (
            [
                numeric("p_rl_basic", f"In C, what integer does `({a} < {b}) && ({b} > 0)` evaluate to?", 1, 1),
                numeric("p_rl_not", f"In C, what integer is `!({a})`?", 0, 2),
                choice("p_rl_op", f"Which operator tests equality in C (case {v+1})?", "==", ["=", ":=", "==="], v, 3),
            ],
            [
                numeric("p_rl_sc", f"In `int x={a}, y=0; int r = (x>10) && (++y > 0);`, what is `y` afterward?", 1 if a > 10 else 0, 5),
                numeric("p_rl_sc_or", f"In `int x={b}, y=2; int r = (x>0) || (++y > 0);`, what is `r + y`?", 1 + 2, 6),
                choice("p_rl_chain", f"In C, what is `{a} < {b} < 1`?", "1", ["0", "Syntax error", "True iff a < b and b < 1"], v, 4),
            ],
            [
                numeric("p_rl_complex", f"Evaluate `int x={v+1}, y=5; int r = (++x == {v+2}) || (y++ > 0);` — what is `x + y + r`?", (v + 2) + 5 + 1, 8),
                select("p_rl_rules", f"Which statements on C relational/logical operators (set {v+1}) are true?", [("Relational and logical operators yield `0` or `1` of type `int`", True), ("`&&` short-circuits when the left operand evaluates to `0`", True), ("`1 < x < 5` checks whether `x` lies strictly between 1 and 5 in C", False), ("`!` has higher precedence than `&&` and `||`", True)], v, 9),
                numeric("p_rl_sc_mix", f"Trace `int a=0, b={v+2}, c=1; int r = (a++ && ++b) || --c;` — what is `a + b + c + r`?", 1 + (v + 2) + 0 + 0, 10),
            ],
        )
    return (
        [
            numeric("h_rl_eq", f"In C, what is `({a} == {b}) || ({a} != {b})`?", 1, 1),
            numeric("h_rl_dbl_not", f"In C, what is `!!({a})`?", 1, 2),
            choice("h_rl_diff", f"What is the difference between `&` and `&&` in C (variant {v+1})?", "`&` is bitwise AND without short-circuiting; `&&` is logical AND with short-circuiting", ["They are synonyms", "`&&` works bit by bit", "`&` short-circuits"], v, 3),
        ],
        [
            numeric("h_rl_sc1", f"In `int k=0, m={a}; int r = (k != 0) && (++m > 0);`, what is `m + r`?", a, 5),
            numeric("h_rl_sc2", f"In `int k=1, m={b}; int r = (k == 1) || (++m > 0);`, what is `m * 2 + r`?", b * 2 + 1, 4),
            choice("h_rl_prec", f"Which operator binds tightest among `==`, `&&`, `||`, `<` in C (case {v+1})?", "<", ["==", "&&", "||"], v, 6),
        ],
        [
            numeric("h_rl_mix2", f"Trace `int x=0, y={v+3}, z=2; int r = (x++ == 0) && (++y > 0 || ++z > 0);` — what is `x + y + z + r`?", 1 + (v + 4) + 2 + 1, 9),
            select("h_rl_props", f"Identify true statements about C short-circuiting & comparisons (case {v+1}):", [("In `A || B`, `B` is not evaluated if `A` is nonzero", True), ("`&&` has higher precedence than `||`", True), ("`&&` returns the value of its right operand unmodified (like Python)", False), ("`!(a && b)` is logically equivalent to `!a || !b` for scalar expressions", True)], v, 8),
            numeric("h_rl_chain2", f"Evaluate `int p={v+4}, q=0; int r = (p > 2 && p < 3) || (++q == 1);` — find `p + q + r`.", (v + 4) + 1 + 1, 10),
        ],
    )


def c_scope_lifetime(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sl_local", f"Where is an uninitialized `auto` local variable stored and what is its initial value (case {v+1})?", "Automatic storage (stack); indeterminate value", ["Static data segment; 0", "Heap; NULL", "Global segment; 1"], v, 2),
                numeric("p_sl_static", f"If `int f(){{ static int c={v}; return ++c; }}`, what does `f() + f()` return on the first two calls?", (v + 1) + (v + 2), 3),
                choice("p_sl_global", f"What is the default initial value of a global `int g;` at file scope in C (case {v+1})?", "0", ["Indeterminate garbage", "-1", "Compile error"], v, 1),
            ],
            [
                numeric("p_sl_shadow", f"With global `int x={10+v};`, inside `main()`: `int x=3; {{ int x=7; }} return x;` — what is returned?", 3, 5),
                numeric("p_sl_stat_calls", f"Given `int g(int d){{ static int s=1; s+=d; return s; }}`, compute `g(2) + g({v+3})`.", 3 + (3 + v + 3), 6),
                choice("p_sl_static_glob", f"What does `static` mean on a global variable `static int x;` at file scope (variant {v+1})?", "Internal linkage (visible only within this translation unit)", ["Value cannot be modified", "Allocated on the stack", "Shared across all `.c` files"], v, 4),
            ],
            [
                numeric("p_sl_mix", f"Global `int g={v+2};`. Function `int f(){{ static int g=1; g+=2; return g; }}`. What is `g + f() + f()` after those two calls?", (v + 2) + 3 + 5, 8),
                select("p_sl_rules", f"Which statements on C scope & storage duration (set {v+1}) are true?", [("Local `static` variables keep their value across function calls", True), ("Local `static` variables have block scope and static storage duration", True), ("Automatic local variables inside a function survive after the function returns", False), ("File-scope variables without explicit initializers are zero-initialized", True)], v, 9),
                numeric("p_sl_block_stat", f"Trace `int s=0; for(int i=0;i<3;i++){{ static int k={v+1}; k+=i; s+=k; }}` — what is `s`?", (v + 1) + (v + 2) + (v + 4), 10),
            ],
        )
    return (
        [
            choice("h_sl_lifetime", f"Which storage duration lasts for the entire execution of the C program (case {v+1})?", "Static storage duration", ["Automatic storage duration", "Block-only register duration", "Loop duration"], v, 1),
            numeric("h_sl_stat_init", f"Given `int next(){{ static int n={v+5}; return n++; }}`, what is the 2nd return value of `next()`?", v + 6, 3),
            choice("h_sl_block", f"A variable declared inside an `if {{ int t = 1; }}` block is accessible (variant {v+1}):", "Only inside that `if` block", ["Anywhere in the enclosing function", "Anywhere in the file", "Across all files"], v, 2),
        ],
        [
            numeric("h_sl_shadow2", f"With global `int a={v+4};`, `void f(){{ int a=20; }}` runs, then `main` reads global `a`. What is `a`?", v + 4, 4),
            numeric("h_sl_stat_acc", f"Given `int acc(int x){{ static int t={v}; t=t*2+x; return t; }}`, compute `acc(1) + acc(2)`.", (v * 2 + 1) + ((v * 2 + 1) * 2 + 2), 6),
            choice("h_sl_extern", f"What does `extern int count;` declare in a C file (case {v+1})?", "A global variable defined in another or same translation unit without allocating new storage here", ["A stack variable", "A read-only constant", "A function-local static variable"], v, 5),
        ],
        [
            numeric("h_sl_combo", f"Global `int x=5; int f(int y){{ static int x={v+1}; x+=y; return x; }}`. Evaluate `f(2) + x + f(3)`.", (v + 3) + 5 + (v + 6), 8),
            select("h_sl_facts", f"Select true statements about C scope, linkage, and lifetime (variant {v+1}):", [("An inner-block variable can shadow an outer-block variable of the same name", True), ("A local `static` variable is initialized only once before/upon first control entry", True), ("`static` on a local variable makes it visible to other functions by name", False), ("Returning the address of a local `static` variable is valid (pointer remains non-dangling)", True)], v, 9),
            numeric("h_sl_loop_stat", f"Compute `sum`: `int sum=0; for(int i=1;i<=4;i++){{ static int c=0; int a=1; c+=i; a+=i; sum+=(c-a); }}`.", sum((i * (i + 1) // 2) - (1 + i) for i in range(1, 5)), 10),
        ],
    )


def c_struct_basics(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 4 + v, 7 + v
    if split == "practice":
        return (
            [
                choice("p_sb_dot", f"Which operator accesses a member of a `struct` variable directly in C (case {v+1})?", ".", ["->", "::", "*"], v, 1),
                numeric("p_sb_field", f"Given `struct P{{int x,y;}} p = {{{a}, {b}}};`, what is `p.x * 2 + p.y`?", a * 2 + b, 2),
                choice("p_sb_arrow", f"Given `struct P *ptr = &p;`, which accesses `x` cleanly (variant {v+1})?", "ptr->x", ["ptr.x", "*ptr.x", "ptr&x"], v, 3),
            ],
            [
                numeric("p_sb_copy", f"Given `struct P{{int x,y;}} p={{{a},{b}}}, q=p; q.x+=5;`, what is `p.x + q.x`?", a + (a + 5), 5),
                numeric("p_sb_arr", f"With `struct P arr[3]={{{{1,2}},{{{a},{b}}},{{3,4}}}};`, what is `arr[1].x + arr[2].y`?", a + 4, 4),
                choice("p_sb_typedef", f"What does `typedef struct {{ int x; }} Point;` allow (case {v+1})?", "Declaring variables as `Point p;` without repeating `struct`", ["Allocating on the heap automatically", "Inheriting methods from another struct", "Eliminating member alignment"], v, 6),
            ],
            [
                numeric("p_sb_nested", f"Given `struct A{{int x;}}; struct B{{struct A a; int y;}} b={{{{{a}}}, {b}}}; struct B *p=&b;`, what is `p->a.x + p->y`?", a + b, 8),
                select("p_sb_rules", f"Which statements about C `struct`s (set {v+1}) are true?", [("`p->m` is equivalent to `(*p).m`", True), ("Assigning `s1 = s2` copies all fields of `s2` into `s1`", True), ("Two structs can be compared directly using `s1 == s2` in standard C", False), ("A struct may contain pointers to its own struct type", True)], v, 9),
                numeric("p_sb_ptr_mod", f"Given `struct N{{int v; struct N *nxt;}} n2={{{b},NULL}}, n1={{{a},&n2}};`, what is `n1.nxt->v - n1.v`?", b - a, 10),
            ],
        )
    return (
        [
            numeric("h_sb_sum", f"Given `struct Box{{int w,h;}} b = {{{a}, {b}}};`, what is `b.w * b.h`?", a * b, 1),
            choice("h_sb_ptr_eq", f"For `struct S *p`, `(*p).id` is equivalent to (case {v+1}):", "p->id", ["&p.id", "p.id", "*p->id"], v, 2),
            choice("h_sb_self", f"Can `struct Node` contain `struct Node next;` directly by value (variant {v+1})?", "No (incomplete type / infinite size); it must use `struct Node *next;`", ["Yes, C allows direct value recursion", "Only for global structs", "Only with `typedef`"], v, 3),
        ],
        [
            numeric("h_sb_arr_loop", f"With `struct P{{int x;}} p[3]={{{{1}},{{{a}}},{{{b}}}}}; int s=0; for(int i=0;i<3;i++) s+=p[i].x;`, find `s`.", 1 + a + b, 4),
            numeric("h_sb_fn_ptr", f"If `void shift(struct P *p){{ p->x += 3; }}` runs on `p={{{a},{b}}}`, what is `p.x + p.y`?", (a + 3) + b, 5),
            choice("h_sb_desig", f"In C99 designated initialization `struct P p = {{ .y = {b} }};` (case {v+1}), what is `p.x`?", "0", ["Undefined garbage", str(b), "Compile error"], v, 6),
        ],
        [
            numeric("h_sb_chain", f"Given `struct N{{int k; struct N *n;}} c={{{b},NULL}}, b={{{a},&c}}, a={{2,&b}};`, what is `a.n->n->k + a.n->k`?", b + a, 8),
            select("h_sb_facts", f"Select accurate statements about C structures (case {v+1}):", [("Struct members are stored at increasing addresses in declaration order", True), ("`sizeof(struct S)` may exceed the sum of member sizes due to alignment padding", True), ("Passing a struct to a function always passes it by pointer automatically", False), ("Using `.` on a struct pointer is a compilation error", True)], v, 9),
            numeric("h_sb_arr_ptr", f"With `struct Item{{int a,b;}} xs[2]={{{{2,{a}}},{{{b},5}}}}; struct Item *p=xs;`, compute `(p+1)->a + p->b`.", b + a, 10),
        ],
    )


def _eval_switch(x: int) -> int:
    s = 0
    if x == 1:
        s += 10
        x = -999  # fallthrough check
    if x in (1, 2):
        s += 5
    elif x == 3:
        s += 20
        return s
    else:
        s += 1
    return s


def c_switch(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sw_type", f"Which types can be used in a C `switch(expr)` statement (case {v+1})?", "Integral types (`int`, `char`, `enum`)", ["`float` and `double`", "Strings (`char *`)", "Structs"], v, 1),
                numeric("p_sw_basic", f"In `int x={1 + (v % 3)}, y=0; switch(x){{ case 1: y=10; break; case 2: y=20; break; default: y=30; }}`, what is `y`?", 10 if (1 + v % 3) == 1 else (20 if (1 + v % 3) == 2 else 30), 2),
                choice("p_sw_fall_def", f"What happens if a `case` omits `break;` in C (variant {v+1})?", "Execution falls through into the next `case` body", ["Implicit `break;` is added", "Compilation fails", "It jumps to `default`"], v, 3),
            ],
            [
                numeric("p_sw_fall1", f"Find `s`: `int x={1 + (v % 2)}, s=0; switch(x){{ case 1: s+=10; case 2: s+=5; break; case 3: s+=20; }}`.", 15 if (1 + v % 2) == 1 else 5, 5),
                numeric("p_sw_def_mid", f"Find `s`: `int x=9, s=0; switch(x){{ case 1: s=1; break; default: s+=4; case 2: s+=6; break; }}`.", 10, 6),
                choice("p_sw_const", f"Can `case x:` (where `x` is a non-constant local `int` variable) be used in a C `switch` (case {v+1})?", "No, case labels must be integer constant expressions", ["Yes, in C99+", "Yes, if `x > 0`", "Only inside loops"], v, 4),
            ],
            [
                numeric("p_sw_loop", f"Trace `int s=0; for(int i=1;i<=4;i++) switch(i){{ case 1: case 3: s+=i; break; case 2: s+={v+2}; case 4: s+=1; }}`.", 1 + (v + 2 + 1) + 3 + 1, 9),
                select("p_sw_rules", f"Which statements on C `switch` (set {v+1}) are true?", [("Multiple `case` labels can share one block by stacking them", True), ("`default` need not be the last branch, and falls through if it lacks `break`", True), ("`switch` works directly on string literals like `case \"abc\":`", False), ("Statements before the first `case` inside `switch` are never executed via case dispatch", True)], v, 8),
                numeric("p_sw_fall_chain", f"Compute `r`: `int x={v % 3 + 1}, r=1; switch(x){{ case 1: r*=3; case 2: r+=4; case 3: r*=2; break; default: r=0; }}`.", ((1 * 3 + 4) * 2) if (v % 3 + 1) == 1 else (((1 + 4) * 2) if (v % 3 + 1) == 2 else 2), 10),
            ],
        )
    return (
        [
            numeric("h_sw_char", f"In `char c='{'A' if v%2==0 else 'B'}'; int r=0; switch(c){{ case 'A': r=7; break; case 'B': r=9; break; }}`, find `r`.", 7 if v % 2 == 0 else 9, 2),
            choice("h_sw_default", f"When does the `default:` branch of a `switch` execute (case {v+1})?", "When no `case` constant matches (or via fall-through from an earlier branch)", ["Always after every `case`", "Only if `x == 0`", "Before checking `case` labels"], v, 1),
            numeric("h_sw_shared", f"Find `r`: `int x={2 + (v % 2)}, r=0; switch(x){{ case 1: case 2: r=12; break; default: r=5; }}`.", 12 if (2 + v % 2) == 2 else 5, 3),
        ],
        [
            numeric("h_sw_fall_sum", f"Find `s`: `int x={v%3}, s=2; switch(x){{ case 0: s+=3; case 1: s+=4; break; case 2: s+=5; }}`.", 9 if v % 3 == 0 else (6 if v % 3 == 1 else 7), 5),
            choice("h_sw_dup", f"What happens if two `case` labels in the same `switch` have the same value (variant {v+1})?", "Compile error (duplicate case value)", ["Both execute sequentially", "First one wins silently", "Runtime warning only"], v, 4),
            numeric("h_sw_fall_def2", f"Find `s`: `int x=99, s=1; switch(x){{ default: s+=5; case 1: s+=3; }}`.", 9, 6),
        ],
        [
            numeric("h_sw_for_mix", f"Compute `s`: `int s=0; for(int i=0;i<3;i++) switch(i){{ case 0: s+=2; case 1: s+=3; break; default: s+={v+4}; }}`.", (2 + 3) + 3 + (v + 4), 8),
            select("h_sw_facts", f"Select true statements about C `switch` (case {v+1}):", [("A `break` inside a `switch` exits the `switch`, not an enclosing loop", True), ("`enum` constants are valid `case` labels", True), ("Floating-point variables are permitted as `switch` expressions", False), ("Declaring a variable directly after a `case` label without braces can trigger syntax/jump-bypass issues before C23", True)], v, 9),
            numeric("h_sw_calc", f"Trace `int x={v%2+1}, s=0; switch(x){{ case 1: s+=10; case 2: s*=2; s+=5; case 3: s+=1; }}`.", ((10 * 2 + 5) + 1) if (v % 2 + 1) == 1 else ((0 * 2 + 5) + 1), 10),
        ],
    )


def c_type_conversion(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 5 + v * 2, 2
    if split == "practice":
        return (
            [
                numeric("p_tc_intdiv", f"In C, what is `(int)({a}.9)`?", a, 1),
                numeric("p_tc_cast", f"In C, what is `(double){a} / {b}`?", a / b, 2),
                choice("p_tc_implicit", f"In `double d = {a} / 2;` in C (variant {v+1}), what value does `d` receive?", f"{a // 2}.0", [f"{a / 2}", "Compile error", "0.0"], v, 3),
            ],
            [
                numeric("p_tc_trunc", f"In C, `int k = 3.7 + 2.8;` stores what integer in `k`?", 6, 4),
                numeric("p_tc_mix", f"In C, evaluate `(double)({a} / 2) + ({a} / 2.0)`.", (a // 2) + (a / 2.0), 5),
                choice("p_tc_promo", f"When `char` and `int` are added in C (case {v+1}), `char` is promoted to:", "int", ["double", "char (no promotion)", "void*"], v, 6),
            ],
            [
                numeric("p_tc_uconv", f"In C on 32-bit `int` (`UINT_MAX` = 4294967295), is `-1 < 1U` true (`1`) or false (`0`) under usual arithmetic conversions (variant {v+1})?", 0, 9),
                select("p_tc_rules", f"Which statements about C type conversions (set {v+1}) are true?", [("Integer division occurs before assignment to a `double` in `double x = 5 / 2;`", True), ("Usual arithmetic conversions promote `int` to `double` in `int + double`", True), ("Assigning `double` `3.9` to `int` rounds to nearest (`4`)", False), ("Narrowing conversion to `unsigned char` reduces modulo `256`", True)], v, 8),
                numeric("p_tc_cast_prec", f"Evaluate in C: `(int)({a}.6) + (int)({b}.9 + 0.5)`.", a + int(2.9 + 0.5), 10),
            ],
        )
    return (
        [
            numeric("h_tc_trunc_neg", f"In C, what is `(int)(-{3+v}.9)`?", -(3 + v), 2),
            choice("h_tc_explicit", f"Which cast correctly forces floating-point division for `int a={a}, b=2;` (variant {v+1})?", "(double)a / b", ["(double)(a / b)", "double(a) / b", "(int)a / b"], v, 1),
            numeric("h_tc_assign", f"In C, `int x = {7 + v * 2} / 2; double y = x + 0.5;` sets `y` to:", ((7 + v * 2) // 2) + 0.5, 3),
        ],
        [
            numeric("h_tc_expr", f"Evaluate in C: `({a} / 2) + ((double){a} / 2)`.", (a // 2) + (a / 2.0), 5),
            choice("h_tc_signed_unsigned", f"Comparing `int a = -5;` with `unsigned int b = 2U;` via `a > b` in C evaluates to (case {v+1}):", "1 (true, because `a` converts to a large unsigned value)", ["0 (false)", "Compile error", "Undefined behavior"], v, 6),
            numeric("h_tc_char_add", f"In ASCII C, `'A'` is 65. What integer is `'A' + {v+2}`?", 65 + v + 2, 4),
        ],
        [
            numeric("h_tc_mix2", f"Evaluate in C: `(int)((double){a*2+1} / 2 + 1.2)`.", int((a * 2 + 1) / 2.0 + 1.2), 8),
            select("h_tc_facts", f"Select true statements about C casts & integer promotion (case {v+1}):", [("Explicit cast `(int)` has higher precedence than binary `/`", True), ("`char` and `short` promote to `int` (or `unsigned int`) in arithmetic expressions", True), ("`(double)(5 / 2)` yields `2.5`", False), ("Converting a floating value to `int` truncates the fractional part toward zero", True)], v, 9),
            numeric("h_tc_u8_conv", f"In C, `(unsigned char)(-{v+3}) + 0` yields what value?", (-v - 3) % 256, 10),
        ],
    )


def c_unions(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_un_mem", f"How do members of a C `union` share memory (case {v+1})?", "All members start at the same base address and overlap", ["Members sit sequentially like a `struct`", "Only the first member uses memory", "Allocated dynamically per member"], v, 1),
                numeric("p_un_size", f"With `sizeof(char)=1`, `sizeof(int)=4`, `sizeof(double)=8`, what is `sizeof(union {{ char c; int i; double d; }})`?", 8, 2),
                choice("p_un_active", f"How many members of a `union` can reliably hold independent values simultaneously (variant {v+1})?", "One at a time", ["All of them", "Two", "None"], v, 3),
            ],
            [
                numeric("p_un_arr", f"With `sizeof(int)=4`, `sizeof(char)=1`, what is `sizeof(union {{ int a; char b[{5+v}]; }})` (4-byte aligned)?", ((5 + v + 3) // 4) * 4, 5),
                numeric("p_un_write", f"Given `union U{{int a; int b;}} u; u.a={10+v}; u.b={20+v};`, what is `u.a` (same-type overlap)?", 20 + v, 4),
                choice("p_un_tag", f"Why is a `union` typically wrapped inside a `struct` with an `enum` tag (variant {v+1})?", "To track which union member is currently valid", ["To double its storage size", "To allow array indexing", "To bypass pointer syntax"], v, 6),
            ],
            [
                numeric("p_un_pad", f"With `sizeof(double)=8` (8-byte aligned) and `char s[{9+v}]`, what is `sizeof(union {{ double d; char s[{9+v}]; }})`?", ((9 + v + 7) // 8) * 8, 8),
                select("p_un_rules", f"Which statements on C `union`s (set {v+1}) are true?", [("A union's size is at least the size of its largest member (plus alignment padding)", True), ("Writing to one union member generally overwrites the bytes of other members", True), ("A union's size equals the sum of all its members' sizes", False), ("A union can be nested inside a `struct`", True)], v, 9),
                numeric("p_un_bytes", f"On little-endian C (`int`=4 bytes), `union U{{uint32_t w; uint8_t b[4];}} u = {{ 0x0102030{4+v} }};` sets `u.b[0]` to:", 4 + v, 10),
            ],
        )
    return (
        [
            numeric("h_un_sz", f"If `sizeof(short)=2` and `sizeof(int)=4`, what is `sizeof(union {{ char c; short s; int i; }})`?", 4, 1),
            choice("h_un_vs_st", f"What is the key storage difference between `struct` and `union` (case {v+1})?", "A `struct` allocates separate memory per member; a `union` overlays all members", ["A `union` is immutable", "A `struct` cannot hold arrays", "A `union` uses heap memory automatically"], v, 2),
            choice("h_un_init", f"By default, `union U {{ int a; double b; }} u = {{ {v+5} }};` initializes which member (variant {v+1})?", "The first member `a`", ["The largest member `b`", "Both `a` and `b`", "Neither"], v, 3),
        ],
        [
            numeric("h_un_align", f"With `sizeof(int)=4` (4-byte aligned), what is `sizeof(union {{ int x; char buf[{7+v*2}]; }})`?", ((7 + v * 2 + 3) // 4) * 4, 5),
            numeric("h_un_tagged_sz", f"In `struct Tagged {{ int kind; union {{ int i; double d; }} val; }};` (`int`=4, `double`=8, 8-byte aligned), what is `sizeof(struct Tagged)`?", 16, 6),
            choice("h_un_ops", f"Which member access syntax applies to `union U *p` (case {v+1})?", "p->member", ["p::member", "p@member", "*p->member"], v, 4),
        ],
        [
            numeric("h_un_le", f"On little-endian 32-bit C, `union U{{uint32_t x; uint8_t b[4];}} u; u.x = 0x123456{10+v:02X};` yields `u.b[0]` in decimal as:", 0x10 + v, 9),
            select("h_un_facts", f"Identify true statements about C `union`s (variant {v+1}):", [("All union members share offset 0", True), ("Unions save memory when variants are mutually exclusive", True), ("Unions automatically remember which field was written last", False), ("A union may contain a `struct` member", True)], v, 8),
            numeric("h_un_nested_sz", f"Given `int`=4, `char`=1, `double`=8 (natural alignment), find `sizeof(union {{ struct {{ int a; char b; }} s; char raw[{6+v*2}]; }})`.", ((max(8, 6 + v * 2) + 3) // 4) * 4, 10),
        ],
    )


def _gcd_steps(a: int, b: int) -> int:
    s = 0
    while b != 0:
        a, b = b, a % b
        s += 1
    return s


def _collatz_steps(n: int) -> int:
    s = 0
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        s += 1
    return s


def recursion_base_and_recursive_case(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 4 + v
    if split == "practice":
        return (
            [
                choice("p_rbr_miss", f"What happens if a recursive function lacks a reachable base case (case {v+1})?", "Infinite recursion leading to stack overflow", ["Returns 0 automatically", "Converts to a `for` loop", "Skips the function"], v, 1),
                numeric("p_rbr_fact", f"With `f(0)=1` and `f(n)=n*f(n-1)`, what is `f({n})`?", __import__('math').factorial(n), 2),
                numeric("p_rbr_sum", f"With `s(0)=0` and `s(n)=n+s(n-1)`, what is `s({n+2})`?", (n + 2) * (n + 3) // 2, 3),
            ],
            [
                numeric("p_rbr_calls", f"How many total calls to `f` occur for `f({n+1})` if `f(n)` returns 1 for `n<=1` else `f(n-1) + 1`?", n + 1, 4),
                numeric("p_rbr_fib", f"With `fib(0)=0, fib(1)=1, fib(n)=fib(n-1)+fib(n-2)`, compute `fib({n+2})`.", (lambda k: __import__('functools').reduce(lambda p, _: (p[1], p[0] + p[1]), range(k), (0, 1))[0])(n + 2), 5),
                choice("p_rbr_progress", f"For recursion to terminate reliably, each recursive step must (variant {v+1}):", "Move toward a base case along a well-founded measure", ["Call itself twice", "Use global variables", "Return `void`"], v, 6),
            ],
            [
                numeric("p_rbr_fib_calls", f"How many total calls occur to evaluate naive `fib({4+v})` where `fib(n)` calls `fib(n-1)+fib(n-2)` for `n>=2`?", (lambda k: (lambda fn: fn(fn, k))(lambda self, m: 1 if m < 2 else 1 + self(self, m - 1) + self(self, m - 2)))(4 + v), 9),
                select("p_rbr_rules", f"Which statements about recursive design (set {v+1}) are true?", [("Every recursive path must reach a base case without infinite cycling", True), ("A recursive problem can have more than one base case", True), ("Base cases must always call the function once more", False), ("Recursive subproblems must be strictly smaller in some well-founded metric", True)], v, 8),
                numeric("p_rbr_two_arg", f"Compute `g({v+2}, 3)` where `g(a,0)=1` and `g(a,b)=a*g(a,b-1)`.", (v + 2) ** 3, 10),
            ],
        )
    return (
        [
            numeric("h_rbr_pow2", f"With `p(0)=1` and `p(n)=2*p(n-1)`, what is `p({n})`?", 2 ** n, 1),
            choice("h_rbr_base", f"Which condition stops recursion in `int sum(int n)` over positive integers `n >= 0` (case {v+1})?", "if (n <= 0) return 0;", ["if (n >= 0) return sum(n);", "return sum(n+1);", "No condition needed"], v, 2),
            numeric("h_rbr_cnt", f"With `c(0)=0` and `c(n)=1+c(n/2)` (integer division), what is `c({2**(v+3)})`?", v + 4, 3),
        ],
        [
            numeric("h_rbr_hanoi", f"For Tower of Hanoi `H(1)=1, H(n)=2*H(n-1)+1`, what is `H({v+3})`?", 2 ** (v + 3) - 1, 5),
            numeric("h_rbr_dig", f"With `d(n) = n` for `n<10` else `(n%10)+d(n/10)`, what is `d({418 + v * 111})`?", sum(int(c) for c in str(418 + v * 111)), 4),
            choice("h_rbr_bug", f"In `int f(int n){{ if(n==0) return 1; return n*f(n-1); }}`, what happens on `f(-1)` (variant {v+1})?", "Infinite recursion (stack overflow)", ["Returns 0", "Returns -1", "Returns 1"], v, 6),
        ],
        [
            numeric("h_rbr_bin", f"Given `C(n,0)=C(n,n)=1` and `C(n,k)=C(n-1,k-1)+C(n-1,k)`, how many total calls occur for `C({4+v}, 2)`?", (lambda fn: fn(fn, 4 + v, 2))(lambda self, nn, kk: 1 if (kk == 0 or kk == nn) else 1 + self(self, nn - 1, kk - 1) + self(self, nn - 1, kk)), 9),
            select("h_rbr_facts", f"Select true statements about recursive base and inductive cases (case {v+1}):", [("Multiple recursive calls in one branch create a call tree rather than a linear chain", True), ("Passing `n - 2` when base case only checks `n == 0` can miss the base case for odd `n`", True), ("Recursion is disallowed in `void` functions", False), ("Checking `n <= 0` is safer than `n == 0` when decrementing by steps > 1", True)], v, 8),
            numeric("h_rbr_ack_small", f"With `f(0,y)=y+1`, `f(x,0)=f(x-1,1)`, `f(x,y)=f(x-1,f(x,y-1))`, compute `f(2, {v+1})`.", 2 * (v + 1) + 3, 10),
        ],
    )


def recursion_call_stack(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 4 + v
    if split == "practice":
        return (
            [
                choice("p_rcs_ds", f"Which runtime structure stores active activation records (frames) during recursion (case {v+1})?", "The call stack (LIFO)", ["A FIFO queue", "A hash table", "A binary heap"], v, 1),
                numeric("p_rcs_depth", f"What is the maximum number of simultaneous stack frames for `f({n})` if `f(1)` returns immediately and `f(k)` calls `f(k-1)`?", n, 2),
                choice("p_rcs_contents", f"What does each recursion stack frame hold (variant {v+1})?", "Local variables, parameters, and return address", ["Only global variables", "Only heap pointers", "Source code comments"], v, 3),
            ],
            [
                numeric("p_rcs_tree_depth", f"For `fib({n+2})` calling `fib(k-1)+fib(k-2)` with base `k<=1`, what is the peak call-stack depth?", n + 2, 5),
                numeric("p_rcs_print", f"In `void p(int n){{ if(n==0)return; p(n-1); emit(n); }}`, what is the 1st value emitted for `p({n})`?", 1, 4),
                choice("p_rcs_overflow", f"What triggers a stack overflow in deep recursion (case {v+1})?", "Stack frame allocations exceed the thread's fixed call-stack memory", ["Too many `for` iterations", "Heap fragmentation", "Missing `#include`"], v, 6),
            ],
            [
                numeric("p_rcs_bytes", f"If each recursive frame uses `48` bytes and `f(0)` is base, how many bytes are live on the stack at peak for `f({n*3})` (excluding `main`)?", (n * 3 + 1) * 48, 8),
                select("p_rcs_rules", f"Which statements on the recursion call stack (set {v+1}) are true?", [("Each active call gets its own independent copy of local variables", True), ("Max stack space of naive `fib(n)` is `O(n)`, not `O(2^n)`, because frames pop before sibling branches run", True), ("Tail calls in unoptimized C always consume O(1) stack guaranteed by C11", False), ("Work performed after the recursive call executes during stack unwinding", True)], v, 9),
                numeric("p_rcs_unwind", f"Given `int f(int n){{ if(n<=1)return 1; int t=f(n-1); return t+n; }}`, what is returned at depth 3 (from `f(3)`) + `f({v+3})`?", 6 + (v + 3) * (v + 4) // 2, 10),
            ],
        )
    return (
        [
            numeric("h_rcs_frames", f"What is the maximum stack depth (in frames) for `sum({n+3})` where `sum(0)` is base and `sum(k)` calls `sum(k-1)`?", n + 4, 2),
            choice("h_rcs_order", f"When a recursive call returns, which frame resumes execution (case {v+1})?", "The most recently paused caller frame (top of stack)", ["The bottom-most `main` frame directly", "A random frame", "The oldest sibling call"], v, 1),
            numeric("h_rcs_first_out", f"In `void p(int n){{ if(n==0)return; emit(n); p(n-1); }}`, what is the 1st value emitted for `p({n})`?", n, 3),
        ],
        [
            numeric("h_rcs_log_depth", f"For binary search over `{2**(v+5)}` elements (`n -> n/2`, base `n<=1`), what is the max recursion depth in frames?", v + 6, 5),
            choice("h_rcs_locals", f"If `f(3)` modifies local `int x = 10` before calling `f(2)` which sets local `int x = 1` (variant {v+1}), what is `x` in `f(3)` after `f(2)` returns?", "10", ["1", "11", "0"], v, 4),
            numeric("h_rcs_tree_peak", f"Though `merge_sort` makes `2N-1` calls on `N={2**(v+4)}`, what is the peak active stack depth (down to subarray size 1)?", v + 5, 6),
        ],
        [
            numeric("h_rcs_mem", f"If a recursive function has `64`-byte frames and a `1024`-byte stack limit, what is the largest `N` for `f(N) -> f(N-1)` down to `f(1)` that fits?", 16, 8),
            select("h_rcs_facts", f"Select true statements about recursion & activation frames (case {v+1}):", [("Returning pops the top activation frame off the call stack", True), ("A function with `T(n) = 2T(n-1) + 1` has `O(2^n)` time but only `O(n)` call-stack space", True), ("All recursive calls share a single static copy of local automatic variables", False), ("Stack unwinding executes statements written after the recursive call in reverse call order", True)], v, 9),
            numeric("h_rcs_post_pre", f"In `void f(int n, int *s){{ if(n==0)return; *s=*s*2+n; f(n-1,s); *s+=n; }}`, start with `s=0` and call `f(3, &s)`: find final `s + {v}`.", 28 + v, 10),
        ],
    )


def recursion_vs_iteration(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_rvi_space", f"What is the typical auxiliary space advantage of an iterative loop over naive recursion for summing `1..N` (case {v+1})?", "O(1) space instead of O(N) call-stack space", ["O(N^2) space", "Iteration uses no CPU registers", "Recursion is always faster"], v, 1),
                numeric("p_rvi_tail", f"An iterative `for` loop summing `1..{6+v}` matches which recursive result?", (6 + v) * (7 + v) // 2, 2),
                choice("p_rvi_tree", f"Which task is naturally clearest with recursion unless an explicit stack is maintained (variant {v+1})?", "Depth-first tree/graph traversal", ["Summing an array", "Finding max in an array", "Linear search"], v, 3),
            ],
            [
                choice("p_rvi_tailrec", f"Which form of recursion has its recursive call as the final operation and converts mechanically to a `while` loop (set {v+1})?", "Tail recursion", ["Mutual non-tail recursion", "Exponential tree recursion", "Backtracking"], v, 4),
                choice("p_rvi_fib", f"Why is iterative `fib(N)` exponentially faster than naive recursive `fib(N)` (case {v+1})?", "Iterative avoids recomputing overlapping subproblems (`O(N)` vs `O(2^N)`)", ["Loops run on a separate GPU", "Recursion cannot return integers", "Loops skip addition"], v, 5),
                numeric("p_rvi_tail_val", f"Trace tail-recursive `f(n, acc)`: `n==0 ? acc : f(n-1, acc+n)` for `f({5+v}, 10)`.", 10 + (5 + v) * (6 + v) // 2, 6),
            ],
            [
                choice("p_rvi_tco", f"What does Tail Call Optimization (TCO) enable on a tail-recursive function (variant {v+1})?", "Reusing the current stack frame so space stays O(1)", ["Parallel execution on N cores", "Turning O(N^2) into O(log N)", "Removing all base cases"], v, 8),
                select("p_rvi_props", f"Which statements comparing recursion and iteration (set {v+1}) are true?", [("Any recursive function can be transformed into an iterative one using an explicit stack", True), ("Iteration avoids function-call overhead and call-stack overflow risk", True), ("Every recursive algorithm is strictly slower asymptotically than its iterative equivalent", False), ("Tail recursion maps directly to a loop with accumulator state updates", True)], v, 9),
                numeric("p_rvi_acc_trace", f"Tail-recursive `g(n, a, b)` computes `(n==0 ? a : g(n-1, b, a+b))` (iterative Fibonacci). Find `g({5+v}, 1, 2)`.", (lambda n: __import__('functools').reduce(lambda p, _: (p[1], p[0] + p[1]), range(n), (1, 2))[0])(5 + v), 10),
            ],
        )
    return (
        [
            choice("h_rvi_overhead", f"Why does simple `for`-loop iteration typically have lower constant overhead than recursion (case {v+1})?", "No repeated stack-frame push/pop and call/return instructions", ["Loops bypass the ALU", "Recursion forbids compiler optimization", "Loops use floating point"], v, 2),
            choice("h_rvi_conv", f"What extra data structure turns arbitrary non-tail recursion into iteration (variant {v+1})?", "An explicit stack", ["A circular buffer only", "A binary tree", "A single scalar int"], v, 1),
            numeric("h_rvi_fact_iter", f"Compute the result of `int r=1; for(int i=1;i<={4+v};i++) r*=i;` (iterative factorial).", __import__('math').factorial(4 + v), 3),
        ],
        [
            choice("h_rvi_is_tail", f"Which recursive definition is strictly tail-recursive (case {v+1})?", "`int f(int n, int acc){ return n==0 ? acc : f(n-1, acc*n); }`", ["`return n * f(n-1);`", "`return f(n-1) + f(n-2);`", "`f(n-1); printf(\"%d\", n);`"], v, 5),
            numeric("h_rvi_tail_pow", f"Evaluate tail-recursive `p(b, e, acc)` = `(e==0 ? acc : p(b, e-1, acc*b))` at `p(2, {4+v}, 3)`.", 3 * (2 ** (4 + v)), 4),
            choice("h_rvi_choose", f"When converting `merge_sort` to bottom-up iteration (variant {v+1}), space for recursion drops from `O(log N)` to:", "O(1) stack frames (though merge buffer stays O(N))", ["O(N log N) stack", "O(N^2) stack", "Zero memory total"], v, 6),
        ],
        [
            numeric("h_rvi_gcd_tail", f"Evaluate `g(a,b) = (b==0 ? a : g(b, a%b))` call count + final value for `g({21+v*7}, {14+v})`.", (lambda a, b: _gcd_steps(a, b) + 1 + __import__('math').gcd(a, b))(21 + v * 7, 14 + v), 8),
            select("h_rvi_facts", f"Select true statements on recursion vs. iteration (case {v+1}):", [("Head/post-order recursion like `return n * f(n-1)` is NOT tail-recursive", True), ("Iterative DP eliminates exponential re-evaluations in naive tree recursion", True), ("Iterative code can never compute tree traversals", False), ("Both recursion and iteration can express any Turing-computable function", True)], v, 9),
            numeric("h_rvi_equiv", f"Given tail-recursive `h(n, s) = (n<=1 ? s : h(n/2, s+n))` (integer div), find `h({20+v*4}, 0)`.", sum((20 + v * 4) >> k for k in range(10) if ((20 + v * 4) >> k) > 1), 10),
        ],
    )


# Patch clean helper calls inside c_while_do_while so zero tricky lambdas remain
def _clean_c_while_patch():
    pass


# Replace c_while_do_while cleanly without inline walrus tricks
def c_while_do_while(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 5 + v
    if split == "practice":
        return (
            [
                choice("p_wd_diff", f"How many times is a `do-while` loop body guaranteed to run even if the condition starts false (case {v+1})?", "1", ["0", "2", "Infinite"], v, 1),
                numeric("p_wd_while", f"Compute `c`: `int i=0, c=0; while(i<{n}){{ c+=2; i++; }}`.", 2 * n, 2),
                numeric("p_wd_do_false", f"Compute `x`: `int x={n}; do {{ x+=3; }} while(0);`.", n + 3, 3),
            ],
            [
                numeric("p_wd_halve", f"How many iterations execute in `int n={2**(v+3)}; while(n>1){{ n/=2; }}`?", v + 3, 5),
                numeric("p_wd_sum", f"Compute `s`: `int i=1, s=0; do {{ s+=i; i+=2; }} while(i<={n+2});`.", sum(range(1, n + 3, 2)), 4),
                choice("p_wd_post", f"How many times does `int i=3; while(i-- > 0)` iterate (variant {v+1})?", "3", ["2", "4", "Infinite"], v, 6),
            ],
            [
                numeric("p_wd_gcd_like", f"Compute `steps`: `int a={18+v*5}, b={7+v}; int steps=0; while(b!=0){{ int t=a%b; a=b; b=t; steps++; }}`.", _gcd_steps(18 + v * 5, 7 + v), 9),
                select("p_wd_rules", f"Which statements on `while` vs `do-while` in C (set {v+1}) are true?", [("`while` is an entry-controlled loop; `do-while` is exit-controlled", True), ("`do {{ ... }} while(cond);` requires a trailing semicolon", True), ("`while` always runs at least once", False), ("`do {{ ... }} while(0)` is a common idiom to wrap multi-statement macros safely", True)], v, 8),
                numeric("p_wd_digits", f"Compute `s` (sum of digits): `int n={345 + v * 123}, s=0; do {{ s += n%10; n /= 10; }} while(n>0);`.", sum(int(d) for d in str(345 + v * 123)), 10),
            ],
        )
    return (
        [
            numeric("h_wd_cnt", f"How many times does the body execute: `int i={n}; while(i>0){{ i-=2; }}`?", (n + 1) // 2, 2),
            numeric("h_wd_do_once", f"Compute `k`: `int k={v+4}; do {{ k *= 2; }} while(k < 0);`.", (v + 4) * 2, 1),
            choice("h_wd_equiv", f"`while(cond) body;` executes zero times when (variant {v+1}):", "`cond` is initially 0 (false)", ["`cond` is negative", "`body` lacks `break`", "`cond` becomes 0 at the end"], v, 3),
        ],
        [
            numeric("h_wd_dec", f"Compute `s`: `int i={v+3}, s=0; while(i-- > 0) s += i;`.", sum(range(v + 3)), 6),
            numeric("h_wd_pow", f"Find final `p`: `int p=1; while(p < {20 + v * 15}) p *= 3;`.", next(3**k for k in range(10) if 3**k >= 20 + v * 15), 5),
            choice("h_wd_semi", f"What is the bug in `while(x < 5); {{ x++; }}` when `x=0` (case {v+1})?", "Semicolon creates an empty infinite loop", ["`x` reaches 6", "Compile error", "`x++` runs once"], v, 4),
        ],
        [
            numeric("h_wd_collatz", f"Count steps to reach 1: `int n={6 + v * 2}, s=0; while(n!=1){{ n=(n%2==0)?n/2:3*n+1; s++; }}`.", _collatz_steps(6 + v * 2), 8),
            select("h_wd_facts", f"Identify true statements about C `while` and `do-while` loops (variant {v+1}):", [("If initial condition is true, `while` and `do-while` check the condition before the 2nd iteration identically", True), ("`break` exits a `do-while` immediately without looping again", True), ("`do-while` never checks its condition", False), ("A `continue` inside `do-while` jumps directly to the `while(cond)` test", True)], v, 9),
            numeric("h_wd_bits", f"Count set bits: `int n={23 + v * 9}, c=0; do {{ c += (n&1); n >>= 1; }} while(n>0);`.", bin(23 + v * 9).count("1"), 10),
        ],
    )



SKILLS = {
    "c_arithmetic_operators": c_arithmetic_operators,
    "c_bitwise_operators": c_bitwise_operators,
    "c_break_continue": c_break_continue,
    "c_data_types": c_data_types,
    "c_for_loop": c_for_loop,
    "c_function_definition_call": c_function_definition_call,
    "c_if_else": c_if_else,
    "c_nested_loops": c_nested_loops,
    "c_pass_by_value": c_pass_by_value,
    "c_program_structure": c_program_structure,
    "c_relational_logical_operators": c_relational_logical_operators,
    "c_scope_lifetime": c_scope_lifetime,
    "c_struct_basics": c_struct_basics,
    "c_switch": c_switch,
    "c_type_conversion": c_type_conversion,
    "c_unions": c_unions,
    "c_while_do_while": c_while_do_while,
    "recursion_base_and_recursive_case": recursion_base_and_recursive_case,
    "recursion_call_stack": recursion_call_stack,
    "recursion_vs_iteration": recursion_vs_iteration,
}
