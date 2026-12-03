"""Domain-grounded practice & holdout templates for the 5 added CSX07 skills."""

from __future__ import annotations

from .helpers import Item, choice, numeric, select


def adders_subtractors(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 5 + v * 2, 3 + v
    if split == "practice":
        return (
            [
                choice("p_as_ha", f"What are the Sum and Carry outputs of a Half Adder on inputs `A=1, B=1` (case {v+1})?", "Sum = 0, Carry = 1", ["Sum = 1, Carry = 1", "Sum = 1, Carry = 0", "Sum = 0, Carry = 0"], v, 1),
                numeric("p_as_fa_bits", f"In a Full Adder with `A=1, B={v%2}, Cin=1`, what is `2*Cout + Sum`?", 1 + (v % 2) + 1, 2),
                choice("p_as_fa_diff", f"How does a Full Adder differ from a Half Adder (variant {v+1})?", "A Full Adder accepts a `Carry-in` (`Cin`) third input bit", ["A Full Adder subtracts instead of adds", "A Half Adder has 3 outputs", "A Full Adder needs clock edges"], v, 3),
            ],
            [
                numeric("p_as_rca_gate", f"A `{4+v}`-bit ripple-carry adder built from Full Adders uses how many Full Adder stages?", 4 + v, 4),
                choice("p_as_sub", f"How does an `n`-bit 2's-complement Adder-Subtractor compute `A - B` using a control line `Sub = 1` (case {v+1})?", "XOR each `B_i` bit with `Sub=1` (giving `~B`) and feed `Cin = 1` into the LSB", ["AND each `B_i` with `Sub` and set `Cin = 0`", "Swap `A` and `B`", "Feed `Cin = 0` into MSB"], v, 5),
                numeric("p_as_rca_delay", f"If each Full Adder stage has carry propagation delay `{2+v} ns` and sum delay `{2+v} ns`, what is the worst-case carry ripple delay (in ns) for a `4`-bit ripple-carry adder?", 4 * (2 + v), 6),
            ],
            [
                numeric("p_as_cla_pg", f"For Full Adder inputs `A=1, B=1, Cin={v%2}`, compute `(Propagate P = A^B) * 10 + (Generate G = A&B)`.", 1, 8),
                select("p_as_props", f"Which statements on adders & subtractors (set {v+1}) are true?", [("A Full Adder can be constructed from two Half Adders plus one OR gate", True), ("Ripple-carry addition delay scales linearly `O(n)` with bit-width `n`", True), ("A Half Adder alone can chain multi-bit addition without modification", False), ("Carry-lookahead adders compute carry signals faster (`O(log n)` levels) using Generate `G_i` and Propagate `P_i`", True)], v, 9),
                numeric("p_as_4bit_out", f"Adding `A={a}` and `B={b}` in a 4-bit adder (`mod 16`) with `Cin=1`: what is the 4-bit sum output in decimal?", (a + b + 1) % 16, 10),
            ],
        )
    return (
        [
            choice("h_as_ha_gates", f"Which two basic 2-input gates implement a Half Adder's Sum and Carry (case {v+1})?", "XOR for Sum, AND for Carry", ["AND for Sum, OR for Carry", "XNOR for Sum, NAND for Carry", "OR for Sum, XOR for Carry"], v, 1),
            numeric("h_as_sum_111", f"For a Full Adder with `A=1, B=1, Cin=1`, what is the decimal value `2*Cout + Sum`?", 3, 2),
            choice("h_as_rca_lim", f"What limits the speed of a 32-bit Ripple-Carry Adder (variant {v+1})?", "Each stage must wait for the carry-out of the previous stage", ["Sum gates are too large", "Clock skew inside Half Adders", "XOR gates are slow"], v, 3),
        ],
        [
            numeric("h_as_xor_sub", f"In a 4-bit Adder-Subtractor computing `{9+v} - {4+v}` (`Sub=1`, `Cin=1`), what is the 4-bit unsigned result?", ((9 + v) - (4 + v)) % 16, 5),
            choice("h_as_ovf", f"In 2's complement addition of `n`-bit signed numbers, signed overflow occurs when (case {v+1}):", "`Cin_MSB != Cout_MSB` (carry into sign bit differs from carry out of sign bit)", ["`Cout_MSB == 1` always", "`Sum == 0`", "`Cin_LSB == 1`"], v, 6),
            numeric("h_as_ha_cnt", f"Building a `{4+v}`-bit ripple adder out of Half Adders (2 HA + 1 OR per Full Adder, or 1 HA for LSB): using 2 HA per bit for all `{4+v}` bits uses how many Half Adders?", 2 * (4 + v), 4),
        ],
        [
            numeric("h_as_cla_c1", f"In a 4-bit Carry-Lookahead Adder (`C0={v%2}`), bit 0 has `G0=0, P0=1`, bit 1 has `G1=1, P1=0`. What is `C2 = G1 | (P1 & (G0 | (P0 & C0)))`?", 1, 8),
            select("h_as_facts", f"Select true statements about binary adders & subtractors (variant {v+1}):", [("In a Full Adder, `Sum = A XOR B XOR Cin`", True), ("Two's complement subtraction reuses the adder hardware via `A + (~B) + 1`", True), ("Carry-out `Cout = 1` always indicates signed overflow in 2's complement", False), ("Using `(P_i, G_i)`, carry signals are computed in parallel without rippling bit-by-bit", True)], v, 9),
            numeric("h_as_delay_mix", f"If a 1-bit Full Adder takes `{3+v} ns` for `Cout` and `5 ns` for `Sum`, what is the total time (ns) before the MSB `Sum` of an 8-bit ripple-carry adder settles (`7 * t_carry + t_sum`)?", 7 * (3 + v) + 5, 10),
        ],
    )


def binary_arithmetic(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    a, b = 9 + v * 2, 5 + v
    if split == "practice":
        return (
            [
                numeric("p_ba_add", f"Compute binary addition `0b{a:05b} + 0b{b:05b}` and enter the result in decimal.", a + b, 1),
                numeric("p_ba_sub", f"Compute `{a + 10} - {b}` (in 8-bit unsigned binary) and enter the decimal result.", a + 10 - b, 2),
                choice("p_ba_uovf", f"In 4-bit UNSIGNED addition (`0..15`), what signals overflow (case {v+1})?", "Carry-out of the MSB (`Cout == 1`)", ["MSB of the sum is 1", "Sum equals 0 only", "Carry-out is 0"], v, 3),
            ],
            [
                numeric("p_ba_2c_add", f"In 4-bit signed 2's-complement (`-8..+7`), adding `0110` (+6) and `{3+v%3:04b}` (+{3+v%3}) yields what signed value (note wrap if >7)?", (lambda s: s - 16 if s >= 8 else s)(6 + (3 + v % 3)), 5),
                choice("p_ba_sovf", f"Which 4-bit signed 2's-complement addition produces signed overflow (variant {v+1})?", "`0101` (+5) + `0100` (+4)", ["`0101` (+5) + `1100` (-4)", "`1111` (-1) + `0001` (+1)", "`0011` (+3) + `0010` (+2)"], v, 4),
                numeric("p_ba_mul_shift", f"In binary, multiplying unsigned `{a}` by `4` shifts left by how many bits?", 2, 6),
            ],
            [
                numeric("p_ba_6bit_ovf", f"In 6-bit 2's complement (`-32..+31`), adding `-{18+v}` and `-{16+v}` wraps modulo 64. What signed decimal value is stored in the 6 bits?", (lambda x: x if x >= -32 else x + 64)(-(18 + v) - (16 + v)), 8),
                select("p_ba_props", f"Which statements on binary arithmetic & overflow (set {v+1}) are true?", [("Signed 2's complement overflow never occurs when adding two numbers of opposite signs", True), ("Unsigned overflow is detected by carry-out (`C` flag), whereas signed overflow is detected by `V = Cin_MSB XOR Cout_MSB`", True), ("Adding two positive 8-bit signed numbers can never wrap to a negative bit pattern", False), ("Borrowing in `A - B` corresponds to `Cout == 0` when computing `A + ~B + 1`", True)], v, 9),
                numeric("p_ba_booth_step", f"Multiplying `{a}` by `{b}` in binary (`{a} * {b}`) gives what decimal product?", a * b, 10),
            ],
        )
    return (
        [
            numeric("h_ba_add2", f"Add unsigned binary `{a+3:05b}` and `{b+2:05b}`: express the sum in decimal.", a + b + 5, 1),
            choice("h_ba_opp", f"Adding a positive and a negative 2's-complement integer (case {v+1}):", "Never causes signed overflow", ["Always causes signed overflow", "Causes overflow iff result is negative", "Requires floating point"], v, 2),
            numeric("h_ba_2c_neg", f"In 8-bit 2's complement, what unsigned decimal value represents `-{(10+v)}`?", 256 - (10 + v), 3),
        ],
        [
            numeric("h_ba_wrap5", f"In 5-bit unsigned arithmetic (`mod 32`), evaluate `{25+v} + {12+v}`.", (25 + v + 12 + v) % 32, 4),
            choice("h_ba_detect", f"In 4-bit 2's complement, `1010` (-6) + `1011` (-5) produces `0101` (+5) with Cout=1. Did signed overflow occur (variant {v+1})?", "Yes: two negative operands produced a non-negative result", ["No, because Cout=1", "No, because MSB is 0", "Only unsigned overflow occurred"], v, 5),
            numeric("h_ba_sub_2c", f"In 8-bit arithmetic, evaluate `0x{(20+v):02X} - 0x0A` in decimal.", (20 + v) - 10, 6),
        ],
        [
            numeric("h_ba_5bit_wrap", f"In 5-bit signed 2's complement (`-16..+15`), compute `(11 + {v+6})`: what signed value results after 5-bit wrap?", (lambda s: s - 32 if s >= 16 else s)((11 + v + 6) % 32), 8),
            select("h_ba_facts", f"Select true statements about binary arithmetic (variant {v+1}):", [("In 2's complement, `A - B` is identically `A + (~B) + 1`", True), ("Signed overflow occurs iff two same-sign operands yield a result of the opposite sign", True), ("In `n`-bit 2's complement, the representable range is symmetric around zero", False), ("Left-shifting an unsigned value by `k` multiplies by `2^k` modulo `2^n`", True)], v, 9),
            numeric("h_ba_flags", f"In 4-bit addition `1001 + {10+v%3:04b}` (treated as unsigned), compute `Carry_out * 100 + 4bit_sum`.", (1 if 9 + (10 + v % 3) >= 16 else 0) * 100 + ((9 + (10 + v % 3)) % 16), 10),
        ],
    )


def computer_registers(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_cr_pc", f"Which CPU register holds the memory address of the next instruction to fetch (case {v+1})?", "Program Counter (PC)", ["Instruction Register (IR)", "Memory Data Register (MDR)", "Accumulator (AC)"], v, 1),
                choice("p_cr_ir", f"Which register holds the binary opcode/instruction currently being decoded (variant {v+1})?", "Instruction Register (IR)", ["Program Counter (PC)", "Memory Address Register (MAR)", "Stack Pointer (SP)"], v, 2),
                numeric("p_cr_mar_bits", f"To address `2^{16 + v * 2}` bytes of byte-addressable RAM, how many bits wide must the MAR be?", 16 + v * 2, 3),
            ],
            [
                choice("p_cr_mdr", f"Which register buffers data traveling between CPU and main memory over the data bus (case {v+1})?", "Memory Data Register (MDR / MBR)", ["Program Counter (PC)", "Instruction Register (IR)", "Program Status Word (PSW)"], v, 4),
                numeric("p_cr_pc_inc", f"In a byte-addressed 32-bit ISA (4-byte instructions), PC starts at `0x1000`. After fetching `{3+v}` sequential non-branch instructions, what is `PC - 0x1000` in bytes?", 4 * (3 + v), 5),
                choice("p_cr_ac", f"In a 1-address accumulator machine, what is the role of `AC` in `ADD M[X]` (variant {v+1})?", "Holds one source operand before execution and receives the ALU result afterward", ["Holds the next instruction address", "Holds the memory address X only", "Tracks interrupt masks"], v, 6),
            ],
            [
                numeric("p_cr_word_mar", f"A system has `64` MB (`2^26` bytes) of memory with `4`-byte words, word-addressed (each address points to a 4-byte word). How many bits wide are `(MAR_bits + MDR_bits)`?", 24 + 32, 8),
                select("p_cr_props", f"Which statements on CPU registers (set {v+1}) are true?", [("MAR connects directly to the memory address bus", True), ("PC is updated on instruction fetch (incremented) and overwritten on taken branches/jumps", True), ("IR is visible to user-level assembly arithmetic instructions directly as a general register", False), ("MDR interfaces with the bidirectional data bus for memory reads and writes", True)], v, 9),
                numeric("p_cr_fetch_trace", f"During fetch, `MAR <- PC`, `MDR <- M[MAR]`, `IR <- MDR`, `PC <- PC + 4`. If `PC` begins at `{100 + v * 8}` and the 3rd fetched instruction is a `JUMP 400` that sets `PC = 400`, what was `PC` right AFTER fetching the 2nd instruction?", 100 + v * 8 + 8, 10),
            ],
        )
    return (
        [
            choice("h_cr_mar", f"Which register sends the target address to main memory during a load/store or fetch (case {v+1})?", "Memory Address Register (MAR)", ["Instruction Register (IR)", "Accumulator (AC)", "Program Counter (PC) directly without bus latch"], v, 1),
            choice("h_cr_mdr_ir", f"During the fetch cycle, the fetched machine instruction moves from `M[MAR]` -> `MDR` -> (variant {v+1}):", "Instruction Register (IR)", ["Accumulator (AC)", "MAR", "ALU flags"], v, 2),
            numeric("h_cr_addr_space", f"With a `{12+v}`-bit MAR and byte-addressable memory, how many kilobytes (`2^(MAR-10)` KB) can be addressed?", 2 ** (2 + v), 3),
        ],
        [
            choice("h_cr_sp", f"Besides PC, IR, MAR, MDR, and AC, which special-purpose register tracks the top of the call stack (case {v+1})?", "Stack Pointer (SP)", ["Status Flags Register", "Memory Buffer Register", "Base Index Zero"], v, 4),
            numeric("h_cr_pc_seq", f"With 2-byte instructions starting at `PC=200`, after `{5+v}` sequential instruction fetches, what is `PC`?", 200 + 2 * (5 + v), 5),
            choice("h_cr_flags", f"Where are Zero (`Z`), Carry (`C`), Negative (`N`), and Overflow (`V`) condition codes stored (variant {v+1})?", "Status / Flags Register (PSW)", ["Instruction Register (IR)", "MAR", "Instruction Cache only"], v, 6),
        ],
        [
            numeric("h_cr_bus_sum", f"A 32-bit CPU has `{32}`-bit registers, `{24+v}`-bit physical byte address space (MAR), and 32-bit data bus (MDR). Find `bits(PC) + bits(IR) + bits(MAR) + bits(MDR)`.", 32 + 32 + (24 + v) + 32, 8),
            select("h_cr_facts", f"Select true statements about CPU architectural registers (variant {v+1}):", [("Register access is faster (`<= 1` cycle) than main memory access", True), ("MAR width determines the maximum addressable memory locations", True), ("PC and IR hold identical values throughout instruction execution", False), ("A `LOAD addr` instruction writes `addr` into MAR to read memory into MDR", True)], v, 9),
            numeric("h_cr_step_count", f"Suppose `MAR<-PC` (1 cycle), `MemRead->MDR` (3 cycles), `IR<-MDR` (1 cycle), `Decode+Exec` ({2+v} cycles). How many total cycles for 2 sequential instructions?", 2 * (1 + 3 + 1 + 2 + v), 10),
        ],
    )


def fsm_design(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    n = 5 + v * 2
    if split == "practice":
        return (
            [
                numeric("p_fd_ff", f"What is the minimum number of D flip-flops needed to encode `{n}` distinct FSM states (`ceil(log2(n))`)?", (n - 1).bit_length(), 1),
                choice("p_fd_steps", f"In standard synchronous FSM design, what immediately follows deriving the state diagram and state transition table (case {v+1})?", "State reduction and state assignment (encoding)", ["Printing PCB copper traces", "Compiling C code", "Deleting reset lines"], v, 2),
                numeric("p_fd_onehot", f"How many flip-flops does a one-hot encoding use for a `{n}`-state FSM?", n, 3),
            ],
            [
                numeric("p_fd_unused", f"An FSM with `6` states uses minimal binary encoding (`k` flip-flops). How many unused (don't-care) state codes exist (`2^k - 6`)?", 2, 4),
                choice("p_fd_seq_det", f"How many states does a minimal Moore FSM need to detect overlapping sequence `'101'` on a serial bit stream (variant {v+1})?", "4 states (S_init, S_1, S_10, S_101)", ["3 states", "2 states", "8 states"], v, 6),
                choice("p_fd_enc", f"Why might one-hot state encoding be chosen on FPGAs despite using more flip-flops (case {v+1})?", "Simplifies next-state/output combinational logic (each flip-flop is abundant on FPGAs)", ["Halves clock frequency", "Eliminates clock signals", "Uses 0 flip-flops"], v, 5),
            ],
            [
                numeric("p_fd_mealy_det", f"How many states does a minimal Mealy FSM need to detect overlapping `'1011'` (4-bit sequence -> `4` states)? Add `{v}` if asked for `4 + v`?", 4, 8),
                select("p_fd_props", f"Which statements on FSM design (set {v+1}) are true?", [("Minimal binary encoding for `N` states uses `ceil(log2(N))` flip-flops", True), ("Unused state bit combinations can be treated as don't-cares in K-maps unless self-recovery from lockup is required", True), ("A Moore machine with `N` states always needs fewer states than a Mealy machine for the same task", False), ("Next-state equations are derived from the encoded transition table + flip-flop excitation table", True)], v, 9),
                numeric("p_fd_mod_cnt", f"Design a synchronous mod-`{10+v*2}` counter FSM. What is `min_binary_FFs * 10 + unused_states`?", (lambda m: (m - 1).bit_length() * 10 + (2 ** ((m - 1).bit_length()) - m))(10 + v * 2), 10),
            ],
        )
    return (
        [
            numeric("h_fd_ff2", f"What is the minimum number of flip-flops required for an FSM with `{2**(v+3)+1}` states?", v + 4, 2),
            choice("h_fd_table", f"What are the columns of a synchronous FSM state transition table (case {v+1})?", "Present state, inputs, next state, and outputs", ["Only clock frequency and voltage", "Instruction opcodes only", "Cache hit rates"], v, 1),
            numeric("h_fd_unused2", f"A `{9+v}`-state FSM encoded with 4 flip-flops has how many unused state encodings (`16 - states`)?", 16 - (9 + v), 3),
        ],
        [
            choice("h_fd_mealy_seq", f"How many states does a minimal Mealy sequence detector for non-overlapping `'110'` require (variant {v+1})?", "3 states", ["4 states", "2 states", "6 states"], v, 5),
            choice("h_fd_reset", f"Why should unused states in safety-critical binary-encoded FSMs transition back to `S0` rather than remain don't-cares (case {v+1})?", "To guarantee self-recovery if glitches push the register into an illegal state", ["To save flip-flops", "To convert Moore to Mealy", "To remove combinational gates"], v, 6),
            numeric("h_fd_jk_ex", f"In JK flip-flop FSM synthesis, if present state bit `Q=0` and next state `Q+=1`, what are `(J, K)` in excitation table (`1, X`) -> `J` value?", 1, 4),
        ],
        [
            numeric("h_fd_t_ex", f"For a T flip-flop FSM transition from binary state `010` to `111`, how many of the 3 T inputs must be `1` (`010 XOR 111`)?", 2, 8),
            select("h_fd_facts", f"Select true statements about FSM design (variant {v+1}):", [("State minimization merges equivalent states that produce identical outputs for all input sequences", True), ("With D flip-flops, the excitation input `D_i` equals `Q_i^+` directly", True), ("One-hot encoding always minimizes flip-flop count", False), ("Next-state combinational logic depends on present state and external inputs", True)], v, 9),
            numeric("h_fd_d_ex", f"In a 3-bit FSM using D flip-flops transitioning `101 -> {3+v%4:03b}`, what decimal value appears on `(D2, D1, D0)`?", 3 + (v % 4), 10),
        ],
    )


def instruction_cycle(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ic_order", f"What is the canonical sequence of phases in a basic instruction cycle (case {v+1})?", "Fetch -> Decode -> Execute (plus Writeback/Interrupt check)", ["Execute -> Fetch -> Decode", "Decode -> Interrupt -> Fetch", "Writeback -> Decode -> Fetch"], v, 1),
                choice("p_ic_fetch", f"What happens during the Fetch phase (variant {v+1})?", "Read instruction at memory address `PC` into `IR` and advance `PC`", ["Perform ALU addition", "Write ALU result to disk", "Clear all registers"], v, 2),
                numeric("p_ic_cycles", f"If Fetch takes `2` cycles, Decode `1` cycle, and Execute `{2+v}` cycles (no pipeline), how many cycles do `3` sequential instructions take?", 3 * (5 + v), 3),
            ],
            [
                choice("p_ic_ind", f"When an instruction uses indirect memory addressing, what extra sub-cycle occurs between Decode and Execute (case {v+1})?", "Indirect cycle: fetch effective operand address from memory (`MAR <- M[MAR]`)", ["Interrupt disable cycle", "Clock reset cycle", "Stack pop"], v, 5),
                choice("p_ic_int", f"When does the CPU normally check and service pending maskable interrupts in the instruction cycle (variant {v+1})?", "After completing the current instruction's execute/writeback phase (before next Fetch)", ["In the middle of ALU multiplication", "Only on CPU power-off", "During instruction opcode bit shifting"], v, 6),
                numeric("p_ic_mem_ops", f"In `ADD R1, [addr]` (direct memory operand), how many main-memory reads occur during the full cycle (1 fetch + 1 operand read)?", 2, 4),
            ],
            [
                numeric("p_ic_indirect_mem", f"An instruction `LOAD AC, @addr` (memory indirect) needs 1 fetch + 1 pointer read + 1 data read. If memory takes `{4+v}` cycles per access and ALU/decode takes `2` cycles total, how many cycles does the instruction take?", 3 * (4 + v) + 2, 8),
                select("p_ic_props", f"Which statements on the Fetch-Decode-Execute cycle (set {v+1}) are true?", [("The control unit decodes the opcode in `IR` to generate control signals", True), ("`PC` advances during fetch so branches only overwrite `PC` if taken", True), ("Interrupts are normally checked mid-fetch before `IR` finishes loading", False), ("On interrupt entry, the CPU saves `PC` and processor state before jumping to the ISR", True)], v, 9),
                numeric("p_ic_rtl_count", f"A non-pipelined multi-cycle CPU takes: Fetch=`3`, Decode=`1`, Execute(ALU)=`2`, Execute(Load)=`4`, Execute(Branch)=`1`. For `{2+v}` ALU + `2` Load + `1` Branch instructions, find total cycles.", (2 + v) * 6 + 2 * 8 + 1 * 5, 10),
            ],
        )
    return (
        [
            choice("h_ic_decode", f"What does the Decode phase accomplish (case {v+1})?", "Interprets the opcode in `IR`, identifies addressing mode/operands, and activates control signals", ["Fetches next PC", "Stores final result to disk", "Flushes TLB"], v, 1),
            choice("h_ic_pc", f"Why does `PC` increment during/after Fetch in sequential execution (variant {v+1})?", "So `PC` already points to the following instruction by default", ["To double memory bandwidth", "To clear `IR`", "To trigger an interrupt"], v, 2),
            numeric("h_ic_mem_store", f"How many memory accesses does `STORE [addr], R1` make across Fetch + Execute (direct addressing)?", 2, 3),
        ],
        [
            choice("h_ic_halt", f"Which instruction stops the Fetch-Decode-Execute loop cleanly until reset/interrupt (case {v+1})?", "HLT (Halt)", ["NOP", "JMP", "ADD"], v, 4),
            numeric("h_ic_branch_time", f"Fetch=`2` cycles, Decode=`1` cycle, Branch target update=`1` cycle. How many cycles for `{4+v}` taken branches (unpipelined)?", 4 * (4 + v), 5),
            choice("h_ic_int_save", f"Before transferring control to an interrupt handler at the end of an instruction cycle (variant {v+1}), the CPU must save:", "Current `PC` and flags/PSW (onto stack or link register)", ["Only the cache tags", "Only MAR", "Nothing"], v, 6),
        ],
        [
            numeric("h_ic_ind_store", f"`STORE @addr, R1` (indirect memory store) fetches instruction (1 mem read), reads effective address (1 mem read), and writes R1 (1 mem write). With `{3+v}` cycles per mem access and `2` internal cycles, find total cycles.", 3 * (3 + v) + 2, 8),
            select("h_ic_facts", f"Select true statements about the instruction cycle (variant {v+1}):", [("Every instruction begins with fetching the instruction pointed to by `PC` into `IR`", True), ("Not all instructions require a memory access during the Execute phase (e.g. register-register ADD)", True), ("`IR` holds the memory address of the next instruction after Execute", False), ("An interrupt phase saves `PC` and loads the interrupt vector address into `PC`", True)], v, 9),
            numeric("h_ic_mixed_lat", f"In a non-pipelined processor, Fetch+Decode=`3` cycles; Execute takes `1` cycle for ALU ops (`50%`), `4` for loads (`30%`), and `2` for branches (`20%`). Compute total clock cycles for `{100 + v * 50}` instructions.", int(round((100 + v * 50) * (3 + 0.5 * 1 + 0.3 * 4 + 0.2 * 2))), 10),
        ],
    )


def kmap_minimization(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                numeric("p_km_cells", f"How many cells does a `{3 + (v % 3)}`-variable Karnaugh map (`K-map`) contain (`2^n`)?", 2 ** (3 + (v % 3)), 1),
                choice("p_km_gray", f"Why are row and column labels in a Karnaugh map ordered in Gray code (`00, 01, 11, 10`, case {v+1})?", "Adjacent cells differ in strictly 1 variable bit so adjacent `1`s cancel one literal", ["To sort minterms numerically", "To avoid wrap-around", "To eliminate complemented literals"], v, 2),
                numeric("p_km_grp2", f"In a 4-variable K-map, grouping a quad (`4` adjacent `1`s) eliminates how many variables from the product term (`log2(4)`)?", 2, 3),
            ],
            [
                numeric("p_km_elim4", f"In a `{4+v%2}`-variable K-map, a maximal power-of-two group of `{8 if v%2==0 else 16}` adjacent `1`s cancels how many variables (`log2(size)`)?", 3 if v % 2 == 0 else 4, 4),
                choice("p_km_dontcare", f"How should don't-care conditions (`d` / `X`) be treated during K-map SOP minimization (variant {v+1})?", "Treat each `X` as `1` ONLY if it helps form a larger power-of-2 group covering required `1`s; otherwise treat as `0`", ["Always include all `X`s even in their own group", "Treat every `X` as `0` always", "Replace `X` with `A XOR B`"], v, 5),
                choice("p_km_prime", f"An Essential Prime Implicant (EPI) in a K-map is a prime implicant that (case {v+1}):", "Covers at least one minterm (`1`) not covered by ANY other prime implicant", ["Always has size 1", "Covers only don't-cares", "Has minimum literal count only"], v, 6),
            ],
            [
                numeric("p_km_corner", f"In a 4-variable K-map `F(A,B,C,D) = sum m(0, 2, 8, 10) + d({12 if v==0 else (14 if v==1 else 4)})`: the 4 corners `m(0,2,8,10)` wrap around top-bottom AND left-right into one octet/quad! How many literals stay in that minimal quad (`~B ~D`)?", 2, 8),
                select("p_km_props", f"Which statements on K-map minimization (set {v+1}) are true?", [("Valid K-map groupings must contain `2^k` (`1, 2, 4, 8, ...`) adjacent cells in a rectangle/torus wrap", True), ("Every cell on the top edge is logically adjacent to the corresponding cell on the bottom edge", True), ("K-map minimization always yields a unique minimal SOP expression", False), ("Essential prime implicants MUST appear in every minimal SOP cover", True)], v, 9),
                numeric("p_km_min_terms", f"Minimize 3-var `F(A,B,C) = sum m(0, 1, 2, 3{', 7' if v==0 else (', 5' if v==1 else '')})`: `m(0,1,2,3)` = `~A`. Minimum number of product terms in minimal SOP?", 2 if v < 2 else 1, 10),
            ],
        )
    return (
        [
            numeric("h_km_adj", f"In an `n`-variable K-map (`n={3+v}`), every single cell has how many orthogonal/wrap-around Hamming-distance-1 neighbors (`n`)?", 3 + v, 1),
            choice("h_km_wrap", f"In a 4-variable K-map (`AB` rows, `CD` columns, Gray ordered `00,01,11,10`), which pair of cells is logically adjacent via wrap-around (case {v+1})?", "Top-left `m(0)` and bottom-left `m(8)`", ["Opposite diagonal corners `m(0)` and `m(5)`", "`m(0)` and `m(15)`", "`m(1)` and `m(12)`"], v, 2),
            numeric("h_km_lits", f"In a `4`-variable K-map, a group of `2^k = {2**(1 + v%3)}` ones yields a product term with how many remaining literals (`4 - k`)?", 4 - (1 + v % 3), 3),
        ],
        [
            choice("h_km_pos", f"To extract a minimal Product of Sums (POS) directly from a K-map (variant {v+1}), you group:", "The `0` cells (maxterms) into maximal power-of-2 loops and complement each term", ["The `1` cells and AND them", "Only don't-care cells", "Diagonal `1`s"], v, 4),
            choice("h_km_cyclic", f"In a cyclic prime-implicant chart where NO prime implicant is essential (`0` EPIs, e.g. `sum m(0,1,3,4,6,7)` in 3 variables, case {v+1}), how do we proceed?", "Arbitrarily pick one candidate PI covering a remaining minterm and branch (Petrick's / branching) to find minimal cover", ["Declare `F = 0`", "Include all prime implicants", "Drop half the minterms"], v, 6),
            numeric("h_km_oct_lits", f"In a `5`-variable K-map, grouping `8` adjacent `1`s cancels 3 variables, leaving how many literals in that term (`5 - 3`)?", 2, 5),
        ],
        [
            numeric("h_km_cover", f"For 3-var `F(A,B,C) = sum m(0, 2, 4, 6)` (all `C=0` cells) plus `{v}` don't-care cell (`d(1)` if `v>0`), how many literals are in minimal SOP `~C`?", 1, 8),
            select("h_km_facts", f"Select true statements about K-maps & Quine-McCluskey (variant {v+1}):", [("Gray-code ordering ensures adjacent cells have Hamming distance 1", True), ("Quine-McCluskey generalizes K-map prime-implicant finding systematically to `> 4` variables", True), ("Grouping `6` ones in a K-map gives a valid single reduced product term", False), ("Don't-care `X`s can shrink prime-implicant literal counts when merged with `1`s", True)], v, 9),
            numeric("h_km_quads", f"Minimize 4-var `F(A,B,C,D) = sum m(0, 1, 4, 5, 10, 11, 14, 15)` (`~A~C` + `AC`, `{v+1}` checks). What is total literal count in minimal SOP (`2 + 2`)?", 4, 10),
        ],
    )


def mux_demux(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    k = 2 + v
    if split == "practice":
        return (
            [
                numeric("p_mx_sel", f"How many select lines does a `{2**k}:1` multiplexer require?", k, 1),
                choice("p_mx_role", f"What is the fundamental function of an `N:1` multiplexer (MUX, case {v+1})?", "Routes one of `N` data inputs to the single output based on `log2(N)` binary select lines", ["Adds two binary integers", "Counts clock pulses", "Splits 1 input to `N` outputs blindly without selects"], v, 2),
                numeric("p_mx_out", f"For a `4:1` MUX with inputs `I0=1, I1=0, I2=1, I3=0` and select `(S1, S0) = ({v%2}, {1 - v%2})`, what is the output bit `Y`?", 0 if v % 2 == 0 else 1, 3),
            ],
            [
                choice("p_mx_univ", f"Why is a multiplexer with an active/inverted input considered functionally universal for Boolean logic (variant {v+1})?", "An `2^n:1` MUX acts directly as a programmable truth-table lookup implementing ANY `n`-variable Boolean function", ["It contains internal flip-flops", "It stores RAM bits", "Only XOR can build MUXes"], v, 4),
                numeric("p_mx_4to1_var", f"How many Boolean input variables can a single `{2**(k+1)}:1` multiplexer realize using only constant `{{0, 1}}` data pins (`log2(N)` select variables)?", k + 1, 5),
                choice("p_mx_demux", f"How does a `1:N` Demultiplexer (DEMUX) with Enable act like an `n`-to-`2^n` Decoder (case {v+1})?", "Routing the single Data input as the active Enable signal into an `n`-to-`2^n` decoder drives the selected output line", ["A DEMUX performs multiplication", "A DEMUX always asserts all outputs simultaneously", "Decoders have no select lines"], v, 6),
            ],
            [
                numeric("p_mx_tree", f"Building a `{4**(1 + v%2)}:1` MUX purely out of `4:1` MUXes in a tree (variant {v+1}) requires how many `4:1` MUX units?", 5 if v % 2 == 0 else 21, 8),
                select("p_mx_props", f"Which statements on multiplexers & demultiplexers (set {v+1}) are true?", [("An `n`-to-`1` MUX selects 1 out of `2^s` inputs using `s` select lines", True), ("A `2^(n-1):1` MUX can implement ANY `n`-variable Boolean function by tying select lines to `n-1` inputs and feeding `{0, 1, X_n, ~X_n}` to data pins", True), ("Building an `8:1` MUX out of `2:1` MUXes requires 4 `2:1` MUXes total", False), ("DEMUX routes 1 data line onto 1 of `2^s` outputs determined by `s` select lines", True)], v, 9),
                numeric("p_mx_impl", f"Implement `F(A,B,C) = {'sum m(1, 2, 6, 7)' if v==0 else ('sum m(1, 3, 5, 6)' if v==1 else 'sum m(0, 3, 4, 7)')}` using a `4:1` MUX with selects `(A, B)` (`I0..I3 in {{0, 1, C, ~C}}`). How many of the 4 data pins `{{I0, I1, I2, I3}}` depend on `C` (neither constant `0` nor `1`)?", 2 if v == 0 else (1 if v == 1 else 4), 10),
            ],
        )
    return (
        [
            numeric("h_mx_2to1_num", f"Building an `{8*(2**v)}:1` MUX purely from `2:1` MUXes in a binary tree takes `N - 1` MUXes. Compute total `2:1` MUXes needed.", 8 * (2 ** v) - 1, 2),
            choice("h_mx_demux_def", f"What are the input/output counts of a `1:8` Demultiplexer (excluding select lines, case {v+1})?", "1 data input, 8 outputs (and 3 select lines)", ["8 inputs, 1 output", "3 inputs, 8 outputs", "1 input, 3 outputs"], v, 1),
            numeric("h_mx_sel_bits", f"A DEMUX has `{16*(2**(v%2))}` output lines. How many select bits does it need (`log2(M)`)?", 4 + (v % 2), 3),
        ],
        [
            choice("h_mx_shannon", f"Decomposing `F(A, B, C) = ~A * F(0, B, C) + A * F(1, B, C)` directly maps onto a `2:1` MUX via (variant {v+1}):", "Shannon expansion theorem", ["De Morgan's law", "Booth's algorithm", "Gray coding"], v, 4),
            numeric("h_mx_4to1_impl", f"Using a `4:1` MUX (`select = A, B`) to realize ANY `3`-variable function `F(A,B,C)` connects each of the 4 data pins to one of `0, 1, C, ~C`. With `(A,B)` on selects for `F(A,B,C) = sum m(0, 1, 5, 7)` (`I0=1, I1=0, I2=C, I3=C`), if `C=1` and `A={v%2}, B=1`, what is output `F`?", 0 if v % 2 == 0 else 1, 5),
            choice("h_mx_tristate", f"How can large multiplexers be built on shared microprocessor buses without cascading deep MUX trees (case {v+1})?", "Using a decoder enabling one of `N` tri-state buffers driving a common bus line", ["Concatenating ALUs", "Using D flip-flops in parallel", "Deleting select lines"], v, 6),
        ],
        [
            numeric("h_mx_16_with_4", f"How many `2:1` MUXes in a minimal binary tree build a `{16 if v==0 else (32 if v==1 else 64)}:1` multiplexer (`N - 1`)?", (16 if v == 0 else (32 if v == 1 else 64)) - 1, 8),
            select("h_mx_facts", f"Select true statements about MUX/DEMUX design (variant {v+1}):", [("Every `2^n:1` MUX tree built from `2:1` MUXes requires exactly `2^n - 1` `2:1` MUXes", True), ("A `2^n:1` MUX realizes any `n`-variable truth table with zero external gates", True), ("A DEMUX takes `N` data inputs and selects 1 output line", False), ("Adding an active Enable line lets two `4:1` MUXes combine cleanly into an `8:1` MUX", True)], v, 9),
            numeric("h_mx_delay", f"Suppose one `4:1` MUX has propagation delay `{3+v}` ns. In a 2-level tree building a `16:1` MUX (`4` first-level + `1` second-level MUX), what is worst-case input-to-output propagation delay (`2 * t_pd`) in ns?", 2 * (3 + v), 10),
        ],
    )


def sop_pos_forms(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sp_sop", f"What does SOP ('Sum of Products') form look like in Boolean algebra (case {v+1})?", "OR (`+`) of AND (`*`) terms (e.g., `A~B + ~BC`)", ["AND of OR terms", "XOR of NOR gates only", "Single inverted literal"], v, 1),
                numeric("p_sp_minterms", f"How many canonical minterms (rows with `F=1`) can an `n={3+v}`-variable Boolean function have at most (`2^n`)?", 2 ** (3 + v), 2),
                choice("p_sp_maxterm", f"In a 3-variable function `F(A,B,C)`, which maxterm corresponds to `M_2` (binary `010`, false ONLY when `A=0, B=1, C=0`, variant {v+1})?", "`(A + ~B + C)`", ["`(~A + B + ~C)`", "`~A B ~C`", "`(A ~B C)`"], v, 3),
            ],
            [
                numeric("p_sp_dual", f"If a 3-variable function `F` has `{3+v}` minterms where `F=1`, how many maxterms appear in its canonical POS expression (`8 - minterms`)?", 8 - (3 + v), 4),
                choice("p_sp_canon", f"What defines a *canonical* minterm (standard product term) in an `n`-variable SOP expression (case {v+1})?", "Every product term contains ALL `n` variables once each, either complemented or uncomplemented", ["Every term has at most 2 variables", "Terms are sorted alphabetically", "All terms are ORed flip-flops"], v, 5),
                choice("p_sp_nand", f"Which 2-level universal gate structure converts directly from any SOP expression without changing gate count topology (variant {v+1})?", "NAND-NAND (two-level NAND network)", ["NOR-NOR directly", "XOR-AND", "Single NOT gate"], v, 6),
            ],
            [
                numeric("p_sp_self_comp", f"A `4`-variable Boolean function `F(A,B,C,D)` evaluates to `1` on `{5+v}` rows (minterms). How many canonical maxterms appear in the canonical POS expression of `F`?", 16 - (5 + v), 8),
                select("p_sp_props", f"Which statements on SOP and POS canonical forms (set {v+1}) are true?", [("Every minterm `m_i` is the exact Boolean complement of maxterm `M_i` (`~m_i = M_i`)", True), ("AND-OR (SOP) maps directly to NAND-NAND, while OR-AND (POS) maps directly to NOR-NOR", True), ("Non-canonical minimal SOP always contains every variable in every term", False), ("The sum of all `2^n` minterms of `n` variables simplifies identically to `1`", True)], v, 9),
                numeric("p_sp_funcs", f"How many distinct Boolean functions exist over `n = {2 if v==0 else (3 if v==1 else 1)}` variables (`2^(2^n)`)?", 2 ** (2 ** (2 if v == 0 else (3 if v == 1 else 1))), 10),
            ],
        )
    return (
        [
            choice("h_sp_pos", f"What is POS ('Product of Sums') form in Boolean switching algebra (case {v+1})?", "AND of OR clauses, such as `(A + ~B)(B + C)`", ["OR of AND terms", "Complement of literals only", "Tree of MUXes"], v, 1),
            numeric("h_sp_min_idx", f"For variables `(A, B, C)` (`A` MSB), what decimal minterm index `m_k` corresponds to `A ~B C` (`101_2`)?", 5, 2),
            choice("h_sp_m_prod", f"If `m_i` and `m_j` are two distinct canonical minterms (`i != j`) of `F`, what is `m_i AND m_j` (variant {v+1})?", "0 identically", ["1 identically", "`m_i`", "`M_j`"], v, 3),
        ],
        [
            choice("h_sp_comp_convert", f"Given canonical `F = sum m(0, 2, 5, 7)`, how do you immediately write `F` in canonical POS (`prod M`) without building the truth table again (case {v+1})?", "Take the complementary indices `{0..7} \\ {0,2,5,7}` -> `prod M(1, 3, 4, 6)`", ["Invert to `sum m(1,3,4,6)`", "Use the exact same indices `prod M(0,2,5,7)`", "Take even indices only"], v, 5),
            choice("h_sp_nor", f"Which two-level gate topology implements any POS (OR-AND) Boolean formula directly (variant {v+1})?", "NOR-NOR", ["NAND-NAND", "XNOR-NAND", "Buffer-OR"], v, 4),
            numeric("h_sp_expand", f"Expanding a single `{2 - (v%2)}`-literal product term in `4` Boolean variables (`A, B, C, D`) produces how many canonical `4`-variable minterms (`2^{{4 - L}}`, case {v+1})?", 2 ** (4 - (2 - (v % 2))), 6),
        ],
        [
            numeric("h_sp_and_cnt", f"Over 3 variables, `F = sum m(1, 2, 3, 5, 6)` and `G = {'sum m(2, 4, 5, 7)' if v==0 else ('sum m(1, 2, 4, 5, 7)' if v==1 else 'sum m(1, 2, 3, 5, 7)')}`. How many canonical minterms remain in `F AND G`?", 2 + v, 8),
            select("h_sp_facts", f"Select true statements about SOP & POS forms (variant {v+1}):", [("Every Boolean function has a unique canonical SOP and unique canonical POS up to term ordering", True), ("By De Morgan's Law, inverting canonical SOP flips `+ <-> *` and minterms `m_i -> M_i`", True), ("Maxterms `M_i` evaluate to `1` on ONLY row `i` and `0` on all other rows", False), ("Expanding a `k`-literal product term in `n` variables adds `n - k` missing pairs `(X + ~X)`, generating `2^(n-k)` minterms", True)], v, 9),
            numeric("h_sp_max_or", f"Over 3 variables, `F = prod M(0, 1, 2, 3, 4)` and `G = {'prod M(2, 3, 5)' if v==0 else ('prod M(2, 3, 4, 5)' if v==1 else 'prod M(1, 2, 3, 4, 6)')}`. How many canonical maxterms appear in `F OR G` (i.e. indices present in both `F` and `G`)?", 2 + v, 10),
        ],
    )


SKILLS = {
    "adders_subtractors": adders_subtractors,
    "binary_arithmetic": binary_arithmetic,
    "computer_registers": computer_registers,
    "fsm_design": fsm_design,
    "instruction_cycle": instruction_cycle,
    "kmap_minimization": kmap_minimization,
    "mux_demux": mux_demux,
    "sop_pos_forms": sop_pos_forms,
}
