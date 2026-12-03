"""Digital logic and computer organization items, with explicit machine conventions."""

from fractions import Fraction as F

from .items import choice as mcq
from .items import numeric as num
from .items import select as msq


def addressing_modes(i):
    address, offset, word = 40+8*i, 6+2*i, 2**(1+i)
    return (
        (mcq("classify-immediate", f"In a toy ISA, LOAD R1, #{offset} copies the literal {offset} into R1. What addressing mode supplies the operand?", "Immediate", ["Register indirect","Indexed","Direct memory"], i),
         num("register-indirect-effective-address", f"R2 contains {address}. In LOAD R1,[R2], what byte address is read?", address),
         num("absolute-memory-operand", f"On this ISA brackets denote a memory operand. In LOAD R1,[{address}], what byte address is read?", address)),
        (num("base-plus-displacement", f"In byte-addressed memory, R4={address}. LOAD R1,[R4+{offset}] reads from which byte address?", address+offset),
         num("scaled-index-effective-address", f"An array starts at byte address {address}; each element occupies {word} bytes. What is the byte address of element {offset}, counting from zero?", address+offset*word),
         num("pc-relative-negative-offset", f"A PC-relative target is computed using the next PC, {address}, plus displacement -{offset} bytes. What is the target byte address?", address-offset)),
        (num("predecrement-store-address", f"R5={address}. A predecrement store first subtracts {word} from R5, then stores at the resulting address. Two such stores execute. At what address does the second store write?", address-2*word),
         num("reconstruct-displacement", f"A byte-addressed instruction accesses byte {address+offset*word-3} using base {address}, scaled index {offset}×{word}, and a signed displacement. What is the displacement?", -3),
         num("double-indirection", f"R1={address}, M[{address}]={address+offset}, and M[{address+offset}]={word}. A toy instruction loads M[M[R1]]. What value is loaded?", word)),
    )


def assembly_basics(i):
    a,b = 4+i,7+i
    return (
        (mcq("move-immediate", f"A toy CPU executes MOV R1,#{a}. What integer is then in R1?", a, [0,a+1,2*a], i),
         num("register-add", f"R1={a}, R2={b}. ADD R3,R1,R2 computes R3=R1+R2. Find R3.", a+b),
         num("subtract-register-operand", f"SUB R0,R1,R2 means R0=R1−R2. If R1={b} and R2={a}, find R0.", b-a)),
        (num("arithmetic-dependency-trace", f"Initially R1={a}, R2={b}. Execute R1←R1+R2; R2←R1−R2. What is the final R2?", a),
         num("branch-on-zero", f"R1={a}. Subtract {a} from R1. If zero, set R2={b}; otherwise set R2=0. What is R2?", b),
         num("register-swap-with-temporary", f"Initially R1={a}, R2={b}. Execute MOV T,R1; MOV R1,R2; MOV R2,T, where MOV dst,src copies src to dst. Find final R1.", b)),
        (num("loop-accumulator", f"R1 starts at {a}, R2 at 0. While R1>0, do R2←R2+R1 then R1←R1−1. What is the final R2?", a*(a+1)//2),
         num("stack-call-trace", f"A toy CALL pushes the next PC onto a stack and RET pops it into PC. A CALL at address {4*a} is 4 bytes long. The callee balances any other stack operations. What PC does RET restore?", 4*a+4),
         num("nested-loop-count", f"A toy program sets R0=0. It repeats the following {a} times: set R1={b}; while R1>0, increment R0 and decrement R1. What is final R0?", a*b)),
    )


def base_conversion(i):
    n = 10+3*i
    return (
        (num("decode-binary-word", f"Convert binary {n:b} to decimal.", n),
         mcq("encode-decimal-in-binary", f"Write decimal {n+1} in binary.", f"{n+1:b}", [f"{k:b}" for k in (n,n+2,n+3)], i),
         num("decode-unit-hex-digit", f"Convert hexadecimal {10+i:X} to decimal.", 10+i)),
        (num("hex-to-decimal-two-digits", f"Convert hexadecimal {3*n:X} to decimal.", 3*n),
         num("octal-place-values", f"Convert octal {4*n+3:o} to decimal.", 4*n+3),
         mcq("binary-to-hex", f"Convert binary {7*n+1:b} to hexadecimal.", f"{7*n+1:X}", [f"{7*n+k:X}" for k in (0,2,8)], i)),
        (num("mixed-base-arithmetic", f"Add binary {n:b} and hexadecimal {2*n:X}. Give the result in decimal.", 3*n),
         num("least-bits-for-unsigned-bound", f"What minimum number of binary digits is needed to represent unsigned decimal {2**(n-3)+1}?", n-2),
         num("detect-invalid-radix", f"The numeral 1{2+i} in an unknown positive integer base equals decimal {10+i}. What is the base?", 8)),
    )


def boolean_algebra_laws(i):
    a,b,c = (("A","B","C"),("P","Q","R"),("X","Y","Z"))[i]
    return (
        (mcq("identity-with-one", f"Which expression equals {a} AND 1 for every Boolean value of {a}?", a, ["0","1",f"NOT {a}"], i),
         mcq("idempotence", f"Simplify {b} OR {b}.", b, ["0","1",f"NOT {b}"], i),
         mcq("annihilation-with-complement", f"Simplify {a} AND NOT {a}.", 0, [1,a,f"NOT {a}"], i)),
        (num("absorption-count", f"Across all four Boolean assignments for {a} and {b}, on how many rows is {a} OR ({a} AND {b}) true?", 2),
         mcq("distribution", f"Which expression equals {a} AND ({b} OR {c})?", f"({a} AND {b}) OR ({a} AND {c})", [f"{a} OR ({b} AND {c})",f"({a} OR {b}) AND {c}",f"{a} AND {b} AND {c}"], i),
         mcq("de-morgan-and", f"By De Morgan's law, which equals NOT({a} AND {b})?", f"NOT {a} OR NOT {b}", [f"NOT {a} AND NOT {b}",f"{a} OR {b}",f"NOT {a} OR {b}"], i)),
        (mcq("combine-complementary-products", f"Simplify ({a} AND {b}) OR ({a} AND NOT {b}) OR (NOT {a} AND {c}).", f"{a} OR {c}", [f"{a} AND {c}",f"{a} OR {b}",f"{b} OR {c}"], i),
         mcq("consensus-removal", f"Which term is redundant in ({a} AND {b}) OR (NOT {a} AND {c}) OR ({b} AND {c})?", f"{b} AND {c}", [f"{a} AND {b}",f"NOT {a} AND {c}","None"], i),
         mcq("dual-expression", f"Form the Boolean dual of {a} OR ({b} AND 0) by interchanging AND with OR and 0 with 1. What expression do you obtain before simplifying?", f"{a} AND ({b} OR 1)", [f"{a} AND ({b} OR 0)",f"{a} OR ({b} AND 1)",f"NOT {a} AND ({b} OR 1)"], i)),
    )


def byte_ordering_endianness(i):
    a,b,c,d = 0x12+i,0x34+i,0x56+i,0x78+i
    base = 100+4*i
    word = a<<24 | b<<16 | c<<8 | d
    return (
        (num("read-low-address-big-endian", f"A big-endian 32-bit store writes 0x{word:08X} starting at byte {base}. Give the byte at {base} in decimal.", a),
         num("read-low-address-little-endian", f"A little-endian 32-bit store writes 0x{word:08X} starting at byte {base}. Give the byte at {base} in decimal.", d),
         mcq("byte-size-invariant", f"How many byte addresses does storing the 32-bit word 0x{word:08X} occupy on an 8-bit-byte machine, regardless of byte order?", 4, [1,2,8], i)),
        (num("decode-little-endian-halfword", f"Two memory bytes in ascending address order are 0x{a:02X}, 0x{b:02X}. Read them as a little-endian unsigned 16-bit value and give it in decimal.", a+256*b),
         num("middle-byte-of-big-endian-word", f"A big-endian machine stores 0x{word:08X} starting at {base}. Give the third byte, at {base+2}, in decimal.", c),
         mcq("byte-swap-word", f"Reverse the four bytes of 0x{word:08X}. Which hexadecimal word results?", f"0x{d:02X}{c:02X}{b:02X}{a:02X}", [f"0x{word:08X}",f"0x{b:02X}{a:02X}{d:02X}{c:02X}",f"0x{c:02X}{d:02X}{a:02X}{b:02X}"], i)),
        (num("mixed-width-load", f"A little-endian system stores 0x{word:08X} at address {base}. It then reads an unsigned 16-bit little-endian value at {base+1}. Give the result in decimal.", c+256*b),
         num("network-order-decode", f"A packet carries bytes 0x{a:02X}, 0x{b:02X}, 0x{c:02X}, 0x{d:02X} in order. The final two bytes form a big-endian length. Give the length in decimal.", 256*c+d),
         num("partial-store-into-word", f"A little-endian word initially equals 0x{word:08X}. A one-byte store replaces the byte at offset 1 with decimal 7. Give the new 32-bit unsigned value in decimal.", a<<24 | b<<16 | 7<<8 | d)),
    )


def cache_memory(i):
    lines, size = 8<<i, 16<<i
    offset_bits = size.bit_length()-1
    index_bits = lines.bit_length()-1
    return (
        (mcq("byte-offset-bits", f"How many byte offset bits are needed for a cache block of {size} bytes?", offset_bits, [index_bits, offset_bits+1, size], i),
         num("direct-mapped-line-count", f"A direct-mapped cache has {lines*size} bytes of data and {size}-byte blocks. How many lines does it have?", lines),
         num("block-number-of-address", f"For {size}-byte blocks, what is the block number of byte address {3*size+5}?", 3)),
        (num("index-and-modulo", f"A direct-mapped cache has {lines} lines and {size}-byte blocks. Which line index maps byte address {(lines+3)*size+2}?", 3),
         num("tag-bit-count", f"For a {20+i}-bit address, a direct-mapped cache has {lines} lines of {size} bytes. How many tag bits remain?", 20+i-offset_bits-index_bits),
         num("sets-from-associativity", f"A {4*lines*size}-byte cache uses {size}-byte blocks and four ways per set. How many sets are there?", lines)),
        (num("direct-mapped-conflict-trace", f"Starting with an empty {lines}-line direct-mapped cache with {size}-byte blocks, access these byte addresses in order: 0, {lines*size}, 0, {size}, 0. How many hits occur?", 1),
         num("two-way-lru-trace", f"In a two-way LRU cache, blocks 0, {lines}, and {2*lines} map to the same set. From empty, access 0, {lines}, 0, {2*lines}, {lines}, {2*lines}. How many hits occur?", 2),
         num("write-allocate-traffic", f"A write-back, write-allocate cache with {size}-byte lines starts empty. A store to block 0 fetches the full line and dirties it. A store to a conflicting block evicts it and fetches the new line. How many data bytes cross the cache-memory link in total, counting reads and writes?", 3*size)),
    )


def codes_bcd_gray_parity(i):
    n = 5+i
    g = n^(n>>1)
    text = f"{n+8:04b}"
    count = (n+8).bit_count()
    return (
        (mcq("bcd-single-digit", f"What is the four-bit 8421 BCD code of decimal digit {n}?", f"{n:04b}", [f"{n+k:04b}" for k in (-1,1,2)], i),
         num("even-parity-bit", f"Append one even parity bit to data {text}. What parity bit is needed?", count%2),
         num("bcd-tens-digit-decode", f"Decode the 8421 BCD word {n:04b} {2+i:04b} as a decimal integer.", 10*n+2+i)),
        (mcq("binary-to-reflected-gray", f"Convert the four-bit binary word {n:04b} to standard reflected Gray code.", f"{g:04b}", [f"{g^k:04b}" for k in (1,2,4)], i),
         num("reflected-gray-to-decimal", f"Decode the standard four-bit reflected Gray word {g:04b}. Give its binary value in decimal.", n),
         num("error-detection-by-parity", f"Frame {text}{count%2} has even parity. Exactly {i+1} bits flip. Will the even-parity check detect an error? Use 1 for yes and 0 for no.", (i+1)%2)),
        (num("bcd-adjustment-addition", f"Decimal digits {n} and 9 are added in BCD. After correction the result has two BCD digits. If the result's eight bits are read as one unsigned binary integer, what decimal value do they encode?", 16+(n+9)%10),
         num("parity-with-unknown-position", f"An even-parity frame consists of payload {n:04b} followed by two bits: a known bit {i%2} and an unknown parity bit. What must the unknown bit be?", (n.bit_count()+i%2)%2),
         num("gray-wrap-bit-changes", f"A complete standard reflected Gray cycle on {3+i} bits counts through all words. How many bit positions change when the last Gray word wraps to the first?", 1)),
    )


def counters(i):
    n, start = 5+i, 2+i
    return (
        (num("one-tick-up-counter", f"A modulo-{n} up-counter is at {n-1}. What is its value after one tick?", 0),
         mcq("binary-counter-states", f"How many distinct states does a standard unsigned {3+i}-bit binary counter have?", 2**(3+i), [2**(3+i)-1, 2**(2+i), 3+i], i),
         num("one-tick-down-counter", f"A modulo-{n} down-counter is at zero. What value appears after one tick?", n-1)),
        (num("end-state-after-wraps", f"A modulo-{n} up-counter begins at {start} and receives {3*n+4} ticks. Find its final value.", (start+4)%n),
         num("flip-flops-for-modulus", f"What minimum number of flip-flops is required to encode {13+7*i} counter states in binary?", (12+7*i).bit_length()),
         num("divide-clock-frequency", f"An {n}-state counter generates one output pulse each time it wraps. An input clock of {24*n} Hz drives it. What is the output pulse frequency in Hz?", 24)),
        (num("count-carry-pulses", f"A modulo-{n} up-counter begins at state {start} and makes {25+i} transitions. It emits one pulse per wrap to zero. How many pulses occur?", (start+25+i)//n),
         num("cascaded-counter-period", f"A modulo-{n} counter increments a modulo-{n+2} counter on each wrap. Both start at 0. After how many input ticks do both first return to 0 together?", n*(n+2)),
         num("first-certain-state-after-enable", f"A modulo-{n} counter starts at {start}. It advances on every other rising edge, starting with the first. What state follows {3*n+1} rising edges?", (start+(3*n+2)//2)%n)),
    )


def cpu_performance_power(i):
    cycles, rate = 12+4*i, 2+i
    return (
        (num("seconds-from-cycles-rate", f"A CPU executes {cycles} billion cycles at {rate} GHz. How many seconds does that take?", F(cycles,rate)),
         mcq("cycles-from-instruction-count", f"A program runs {cycles} million instructions at exactly 2 cycles per instruction. How many million cycles does it need?", 2*cycles, [cycles,cycles//2,cycles+2], i),
         num("power-from-energy-and-time", f"A processor uses {cycles} joules in {rate} seconds. What is its average power in watts?", F(cycles,rate))),
        (num("weighted-average-cpi", f"A program executes {cycles} million instructions at 1 CPI and {cycles//2} million at 4 CPI. What is its average CPI?", 2),
         num("speedup-from-two-runtimes", f"A workload runs in {cycles} seconds on CPU A and {cycles//4} seconds on CPU B. What is the speedup of B over A?", 4),
         num("cycle-time-unit-conversion", f"A CPU clock runs at {rate} GHz. What is a single cycle's duration in nanoseconds?", F(1,rate))),
        (num("amdahl-fraction", f"A block accounting for {25+10*i}% of an original run becomes twice as fast; the remaining time is unchanged. What is the total speedup?", F(200,175-10*i)),
         num("dynamic-power-voltage-frequency", f"Dynamic power starts at {cycles} W. Voltage is halved and frequency doubles. With capacitance and activity unchanged, what is the new dynamic power in W?", cycles//2),
         num("compare-cpu-energy", f"CPU A finishes a task in {rate} seconds at {cycles} W. CPU B runs at {cycles//2} W for {3*rate} seconds. How many more joules does B use than A?", cycles*rate//2)),
    )


def instruction_codes_formats(i):
    op, reg = 4+i, 3+i
    width = 2**reg
    return (
        (mcq("opcode-capacity", f"An opcode field has {op} bits. How many distinct opcode patterns exist?", 2**op, [2**op-1,2**(op-1),op], i),
         num("register-field-capacity", f"How many registers can a {reg}-bit register field index?", width),
         num("total-instruction-width", f"An instruction contains a {op}-bit opcode and two {reg}-bit register fields. How wide is it in bits?", op+2*reg)),
        (num("remaining-immediate-bits", f"A {24+i}-bit instruction has a {op}-bit opcode and two {reg}-bit register fields. All other bits form an immediate. How many bits does it have?", 24+i-op-2*reg),
         num("signed-immediate-minimum", f"A {op}-bit signed immediate uses two's complement. What is its smallest representable integer?", -2**(op-1)),
         num("decode-register-field", f"A register number is the low {reg} bits of an instruction word whose unsigned value is {3*width+2+i}. What is the register number?", 2+i)),
        (num("branch-displacement-encoding", f"A branch immediate is signed {op}-bit two's complement in units of 4 bytes. What is the farthest positive byte displacement?", 4*(2**(op-1)-1)),
         num("multi-format-opcode-space", f"Instruction encodings start with a {op}-bit prefix. Two prefixes are reserved for an extended format with a further 3-bit opcode. All remaining prefixes encode one operation each. How many operations can be encoded total?", 2**op-2+16),
         num("derive-width-from-instruction-set", f"An ISA needs {2**op+1} opcodes, {width} registers, two independent register fields, and an 8-bit immediate. With a fixed-width opcode and no padding, what is the minimum instruction width?", op+1+2*reg+8)),
    )


def latches_flipflops(i):
    a,b = ((0,1),(1,0),(1,1))[i]
    return (
        (num("d-edge-capture", f"A positive-edge D flip-flop starts with Q={b} and sees D={a} at a rising edge. What is Q immediately afterwards?", a),
         msq("storage-hold-conditions", f"A storage element currently has Q={b}. Select every condition that holds Q for all of the next {i+1} clock edges or throughout the interval for a latch.", [("T flip-flop with T=0 on those edges",True),("JK flip-flop with J=K=0 on those edges",True),("T flip-flop with T=1 on those edges",False),("Enabled D latch with D opposite to the original Q throughout",False)], i),
         num("d-latch-transparent-while-enabled", f"An active-high D latch has enable 1. Its D input settles to {b}. What is its settled Q?", b)),
        (num("jk-toggle-at-edge", f"A JK flip-flop starts at Q={a}. At each of the next {i+1} active edges J=K=1. What is the final Q?", a^((i+1)%2)),
         num("synchronous-two-stage-shift", f"Two D flip-flops share a rising edge. Before that edge Q1={a}, Q2={b}, and D2=Q1. The input to D1 is {1-a}. What is Q2 after the edge?", a),
         num("sampling-at-rising-edge", f"A rising-edge D flip-flop samples {b}, then D changes to {1-b} before the falling edge. What is Q just after the falling edge?", b)),
        (num("toggle-pattern-with-holds", f"A T flip-flop starts at Q={a}. At three successive active edges T reads {b},1,0. What is the final Q?", a^b^1),
         num("jk-set-reset-sequence", f"Initially Q={a}. Three JK input pairs at consecutive clock edges are (1,0), (1,1), ({b},0). What is the final Q?", b),
         num("d-latch-enable-sequence", f"Q starts at {a} in an active-high D latch. With enable high, D settles to {b}. Enable then goes low, and D changes to {1-b} after that. What is final Q?", b)),
    )


def logic_gates(i):
    p,q = ((0,0),(0,1),(1,0))[i]
    return (
        (num("and-output", f"A hardware AND gate has inputs {p} and {q}. What is the output bit?", p&q),
         num("or-output", f"A hardware OR gate has inputs {p} and {q}. What is the output bit?", p|q),
         num("inverter-output", f"A hardware inverter sees input {p|q} from sensor port {i+1}. What is its output bit?", 1-(p|q))),
        (msq("gate-output-classification", f"For A={p} and B={q}, select every gate whose output is 1.", [("AND",bool(p&q)),("OR",bool(p|q)),("XOR",bool(p^q)),("NAND",not(p&q))], i),
         num("nor-output", f"A two-input NOR gate has pins A={p} and B={q}. What is the output bit?", 1-(p|q)),
         num("nand-output", f"A two-input NAND gate has pins A={p} and B={q}. What is the output bit?", 1-(p&q))),
        (num("cascade-two-gates", f"For A={p}, B={q}, C=1, compute OR(NAND(A,B), NOT C). What output bit is produced?", 1-(p&q)),
         num("xor-positive-row-count", f"An {3+i}-input parity circuit XORs every input. On how many input combinations is the output 1?", 2**(2+i)),
         msq("realize-inverter-with-tied-inputs", f"In a {i+2}-input gate, all inputs are tied to X. Select every gate that then implements NOT X.", [("NAND",True),("NOR",True),("AND",False),("OR",False)], i)),
    )


def memory_hierarchy(i):
    a,b = 2+i,10+2*i
    return (
        (mcq("near-cpu-hierarchy-level", f"Between L1 cache, main DRAM, and an SSD, which typically has the lowest access latency for a CPU running at {a} GHz?", "L1 cache", ["Main DRAM","SSD","All three have equal latency"], i),
         mcq("temporal-locality", f"A loop reads the same element {b} times in quick succession. Which locality concept does this illustrate?", "Temporal locality", ["Spatial locality only","No locality","Write-through"], i),
         mcq("spatial-locality", f"A loop reads {b} consecutive bytes once, in order. What locality does this show most directly?", "Spatial locality", ["Temporal locality only","No locality","Virtual addressing"], i)),
        (num("single-level-amat", f"A cache hit costs {a} ns. A miss costs a further {10*a} ns after the lookup. If 10% of requests miss, what is the average cost in ns?", 2*a),
         num("effective-lookup-with-two-levels", f"Every access takes {a} ns to look up in L1. One quarter also needs an L2 lookup of {4*b} ns. L2 never misses. What is the average access time in ns?", a+b),
         num("line-fetch-bytes", f"A miss fills a {16*a}-byte line from DRAM. If {b} independent misses each fetch a new line, how many bytes are transferred?", 16*a*b)),
        (num("local-and-global-miss", f"Of {100*a} memory requests, 20% miss L1. Of the L1 misses, 25% also miss L2. How many requests miss both caches?", 5*a),
         num("amat-with-two-miss-penalties", f"L1 costs {a} ns on every access. Half miss and pay a further {b} ns for L2. One fifth of those misses pay another 100 ns for DRAM. Give average access time in ns.", a+b//2+10),
         mcq("select-hierarchy-change-for-workload", f"A workload makes {b} passes over a small block that fits entirely in L1. Which change most directly helps exploit the reuse of those reads?", "Keep the block resident in L1 between passes", ["Clear L1 before each pass","Route every load directly to SSD","Store the block at a different location on every read"], i)),
    )


def moore_mealy(i):
    state, value = (("IDLE",0),("READ",1),("DONE",1))[i]
    return (
        (mcq("identify-moore-dependence", f"A state machine outputs a flag based only on its current state, including {state}. Is that output Moore or Mealy?", "Moore", ["Mealy","Both as defined","Neither"], i),
         mcq("identify-mealy-dependence", f"In state {state}, an output changes immediately when input X changes, even with no state transition. Which model is described?", "Mealy", ["Moore","A D flip-flop alone","A counter only"], i),
         num("state-labelled-output", f"A Moore machine labels state {state} with output {value}. While staying in that state, what is the output?", value)),
        (num("mealy-input-conditioned-output", f"A machine is in {state}, where the Mealy output is input XOR {value}. If input is {i%2}, what is the output?", value^(i%2)),
         num("moore-output-after-transition", f"A Moore machine has states S0 and S1 with outputs 0 and 1. It starts in S{i%2} and toggles state on each input 1. What is the output after {i+1} consecutive clocked inputs of 1?", (i%2)^((i+1)%2)),
         mcq("output-annotation-placement", f"In a graphical representation of a Mealy machine, where should an input/output label for the transition out of {state} be written?", "On the transition edge", ["Only inside the destination state","On the clock label only","On the reset pin only"], i)),
        (num("trace-moore-toggle", f"A Moore machine starts in S{i%2}. Its output equals the state number. A 1 toggles the state, a 0 holds it. For input sequence 1, then {i+1} zeros, then 1, how many post-transition outputs are 1?", i+2 if i%2==0 else 1),
         num("trace-mealy-edge-detection", f"A Mealy machine remembers the previous input, initially {i%2}. It outputs 1 on a transition from stored 0 to current 1, then stores the current input. For input consisting of 1 followed by {i+1} repetitions of 0,1, count the output ones.", i+2-i%2),
         mcq("why-moore-split-states", f"One Mealy state named {state} can be entered with output 0 or 1. In an equivalent construction where Moore outputs are attached to states, how can the construction remember which output to emit on entry?", "Use distinct states for the distinct incoming outputs", ["Erase the input labels","Use a single state with an output that changes with input at once","Always emit 0 on entry"], i)),
    )


def registers_shift_registers(i):
    width = 4+i
    mask = (1<<width)-1
    x = (1<<(width-1))+3
    return (
        (mcq("read-parallel-load", f"A {width}-bit register parallel-loads unsigned value {x}. What value is stored just after the load?", x, [x>>1, (x<<1)&mask, 0], i),
         num("single-logical-right-shift", f"A {width}-bit register holding {x} shifts right by one with zero fill. Give its new unsigned value.", x>>1),
         mcq("number-of-register-states", f"How many different bit patterns fit in a {width}-bit register?", 1<<width, [(1<<width)-1, 1<<(width-1), width], i)),
        (num("serial-input-after-right-shift", f"A {width}-bit register contains unsigned {x}. Shift it right once and insert serial input 1 at the most significant end. Give the new unsigned value.", x>>1 | 1<<(width-1)),
         num("logical-left-shift-and-truncate", f"A {width}-bit register contains {x}. Shift left twice, fill with zeros, and discard bits outside the register. Give the resulting unsigned value.", x<<2 & mask),
         num("rotate-instead-of-shift", f"Rotate the {width}-bit register containing {x} right by one: the old low bit enters the top. Give the resulting unsigned value.", x>>1 | (x&1)<<(width-1))),
        (num("serial-bit-sequence", f"A {width}-bit register starts at zero. For serial inputs 1,0,1 in that order, shift left once and insert the input at bit 0 on each edge. Then shift left once more with input 0. Give the final unsigned value.", 10),
         num("arithmetic-right-shift", f"Interpret the {width}-bit word with unsigned value {x} as two's complement. Perform an arithmetic right shift by 2 with sign extension. Give its signed decimal value.", (x-(1<<width))>>2),
         num("reconstruct-entering-bit", f"A {width}-bit register starts with unsigned {x}. After one right shift, it holds {(x>>1)+(1<<(width-1-i)) if i==0 else x>>1}. The shift drops bit 0 and inserts a serial bit at the top. What bit entered?", 1 if i==0 else 0)),
    )


def signed_number_representation(i):
    width = 4+i
    low = -(1<<(width-1))
    x = 3+i
    return (
        (num("twos-complement-minimum", f"What is the smallest number representable in {width}-bit two's complement?", low),
         num("twos-complement-maximum", f"What is the greatest number representable in {width}-bit two's complement?", -low-1),
         num("twos-complement-zero-pattern", f"In {width}-bit two's complement, how many bit patterns represent zero?", 1)),
        (num("decode-negative-twos-complement", f"Interpret {((1<<width)-x):0{width}b} as a {width}-bit two's-complement number. Give its decimal value.", -x),
         mcq("encode-negative-twos-complement", f"Which is the {width}-bit two's-complement encoding of −{x}?", f"{(1<<width)-x:0{width}b}", [f"{k:0{width}b}" for k in (x,(1<<width)-x-1,-low+x)], i),
         num("decode-sign-magnitude", f"Interpret {(-low+x):0{width}b} as {width}-bit sign magnitude. The first bit is the sign. Give its signed decimal value.", -x)),
        (num("signed-overflow-vs-wrap", f"Add {-low-1} and 2 in a {width}-bit two's-complement register, discarding the carry. Interpret the stored result as signed decimal.", low+1),
         num("sign-extend-and-read-as-unsigned", f"Sign-extend the {width}-bit two's-complement encoding of −{x} to {width+3} bits. Read those bits as unsigned decimal. What value results?", (1<<(width+3))-x),
         num("count-negative-nonzero-magnitudes", f"In {width}-bit sign magnitude, how many distinct strictly negative integers are representable?", -low-1)),
    )


def verilog_dataflow_behavioral(i):
    width = 4+i
    a = 7+i
    b = 3+i
    return (
        (num("continuous-wire-assignment", f"In Verilog, a is a {width}-bit input holding unsigned {a}. For assign y = a; what unsigned value drives y?", a),
         num("continuous-bitwise-and", f"Unsigned {width}-bit signals a and b contain {a} and {b}. In assign y = a & b; what decimal value does y have?", a&b),
         mcq("identify-continuous-form", f"Which Verilog statement continuously drives wire y{suffix(i)} with the value of signal a?", f"assign y{suffix(i)} = a;", [f"initial y{suffix(i)} = a;",f"parameter y{suffix(i)} = a;",f"wire y{suffix(i)};"], i)),
        (num("conditional-assignment-mux", f"In Verilog, assign y = sel ? {width}'d{a} : {width}'d{b};. What is y as an unsigned integer when sel={i%2}?", a if i%2 else b),
         num("concatenation-in-dataflow", f"In Verilog assign y = {{2'd{i+1}, 3'd{b}}};. Give y interpreted as unsigned decimal.", ((i+1)<<3)|b),
         num("blocking-combinational-ordering", f"In a combinational Verilog always block, a={a}, b={b}. It executes t=a; t=t+b; y=t−1; using blocking assignments and sufficiently wide variables. What is y?", a+b-1)),
        (num("truncation-in-assignment", f"In Verilog y is an unsigned {width}-bit wire and a is a {width+1}-bit input holding {(1<<width)+b}. For assign y = a;, what unsigned value is y?", b),
         mcq("missing-else-infers-storage", f"In an always @* Verilog block, the only assignment is if (en) q{suffix(i)} = d;. With a synthesis tool, what storage is inferred for q{suffix(i)}?", "A level-sensitive latch", ["An edge-triggered flip-flop","An always-driven combinational wire","A constant zero"], i),
         num("combine-bitwise-and-reduction", f"Verilog uses assign y = ^(a & b); with unsigned {width}-bit a={a} and b={b}. What is the one-bit reduction-XOR result?", (a&b).bit_count()%2)),
    )


def suffix(i):
    return ("_out", "_next", "_data")[i]


def verilog_modules_structural(i):
    a,b = ((0,1),(1,0),(1,1))[i]
    return (
        (num("instance-port-wiring", f"Verilog module buf1(input a, output y) drives y=a. Instance buf1 u(.a({a}), .y(z{suffix(i)})); connects the ports as shown. What bit drives z{suffix(i)}?", a),
         mcq("parallel-instance-count", f"A Verilog top module contains {i+2} separately named instances of one half-adder module. How many half-adder instances exist?", i+2, [1, i+3, 2*(i+2)], i),
         mcq("named-output-port", f"For a Verilog child declaration output done and an instance connection .done(flag{suffix(i)}), which signal in the parent receives the child output?", f"flag{suffix(i)}", ["done-child","clk","The instance name"], i)),
        (num("two-inverter-instance-chain", f"An inverter child drives y=NOT a. Two Verilog instances are connected in series from x to z. What bit is z when x={a} and an unrelated input holds {b}?", a),
         num("or-of-structural-and-gates", f"In a structural Verilog circuit, child U1 drives p={a} AND {b}, child U2 drives q={a} AND 1, and child U3 ORs p and q. Find U3's output bit.", a),
         num("two-step-port-permutation", f"Child module diff(input [3:0] a,b, output [3:0] y) computes y=a−b with wraparound. Instance diff u(.a(4'd{4+i}), .b(4'd{8+i}), .y(out));. Give out as unsigned decimal.", 12)),
        (num("generate-instance-count", f"A Verilog generate-for loop with i=0 through {i+2} instantiates two XOR modules per iteration. How many XOR instances are elaborated?", 2*(i+3)),
         num("hierarchical-width-truncation", f"A child Verilog module has a {3+i}-bit unsigned input. An instance connects a {5+i}-bit unsigned parent bus carrying {(1<<(3+i))+3}. Keeping the low bits on width truncation, what unsigned value does the child see?", 3),
         num("hierarchical-shared-wire-trace", f"A structural top has a general two-input XOR child U1 fed by {a} and {b}. Its output feeds both inputs of a second XOR child U2. What bit does U2 drive?", 0)),
    )


def verilog_sequential_fsm(i):
    width = 4+i
    n = 2+i
    return (
        (mcq("edge-in-sequential-always", f"Which event header describes a Verilog state register updated on the rising edge of clock clk{suffix(i)}?", f"always @(posedge clk{suffix(i)})", [f"always @(negedge clk{suffix(i)})","always @*","initial"], i),
         num("synchronous-reset-state", f"At a rising edge of a Verilog FSM, reset is high. The state-register block has priority rule if (reset) state <= {width}'d{n}; else state <= next_state;. What state is registered?", n),
         num("capture-next-state", f"A Verilog FSM's current state is 0 and next_state is {n} just before an enabled clock edge with no reset. On that edge state <= next_state. What state follows?", n)),
        (num("nonblocking-two-register-trace", f"In one Verilog clocked block, state <= next_state; next_state <= state;. Just before the edge state={n}, next_state={n+1}. What value is in next_state after the edge?", n),
         num("enabled-state-hold", f"On each rising clock edge, a Verilog block increments unsigned state only if en=1. It starts at {n}. Four input enable bits are 1,0,1,0. No overflow occurs. Find final state.", n+2),
         num("trace-one-hot-shift", f"A Verilog FSM has a {width}-bit one-hot state initially 1. It shifts left on each clock edge with enable high. It receives {i+1} enabled edges without resetting or wrapping. Give the final unsigned state.", 1<<(i+1))),
        (num("sequence-detector-overlap", f"A Verilog sequence detector emits 1 when the current bit completes pattern 101, allowing overlaps. Starting with no history, the input is {'10101' if i==0 else '110101' if i==1 else '1010101'}. How many pulses are emitted?", (2,2,3)[i]),
         num("state-path-with-asynchronous-reset", f"A Verilog FSM increments a {width}-bit unsigned state at rising edges, with an asynchronous reset to {n}. It begins at 0, sees two rising edges, is reset between edges, and then sees {i+1} rising edges with reset inactive. Give final state.", n+i+1),
         num("moore-output-after-full-cycle", f"A Verilog Moore FSM cycles S0→S1→S2→S0 at rising edges. Only S2 has output 1. Starting at S{i}, after how many rising edges (strictly positive) is the output 1 for the first time?", (2-i)%3 or 3)),
    )


def von_neumann_components(i):
    pc = 24+4*i
    return (
        (mcq("pc-role", f"When the program counter holds byte address {pc} before a fetch, what does it normally identify?", "The instruction address to fetch", ["The ALU's previous result","The current stack data","The size of main memory"], i),
         mcq("alu-role", f"A simple CPU evaluates {3+i}+{5+i} as an instruction. Which unit normally performs the addition?", "ALU", ["Program counter","Instruction register","Memory address bus"], i),
         mcq("instruction-register-role", f"After an instruction word is fetched from byte address {pc}, which CPU register holds that word while it is decoded?", "Instruction register", ["Memory address register","Program counter","Stack pointer"], i)),
        (num("fetch-address-then-pc", f"A byte-addressed CPU has PC={pc}. Its fixed instructions are {i+2} bytes wide, and non-branching fetch advances the PC by that width. What is the next PC after one fetch?", pc+i+2),
         mcq("shared-instruction-data-memory", f"A CPU fetches an instruction from address {pc} and later reads data from the same main memory through one shared bus. Which organization is described?", "Von Neumann", ["Separate instruction and data memories with separate buses","Register-only computer","Read-only memory with no instruction fetch"], i),
         mcq("place-address-on-memory-bus", f"CPU PC contains {pc}. The fetch logic copies this address into a dedicated register that drives the memory address bus. Which register receives it?", "Memory address register", ["Instruction register","ALU output latch","Flags register"], i)),
        (num("shared-bus-contention", f"A single shared memory bus can perform one transfer per cycle. A CPU needs {3+i} instruction fetches and {2+i} data reads with no caching. What is the minimum number of bus cycles?", 5+2*i),
         mcq("bottleneck-component-choice", f"A loop needs one instruction fetch and {i+2} data reads per iteration. All compete for one memory bus while the ALU is idle. Which change directly reduces that contention?", "Use separate instruction and data access paths", ["Increase the instruction register width only","Add extra ALU operators only","Rename the program counter"], i),
         num("unified-memory-self-modification", f"A toy machine uses unified memory and no caches. A store writes instruction word {41+i} to byte address {pc}. The next fetch uses PC={pc}. What instruction word is fetched?", 41+i)),
    )
