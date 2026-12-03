"""Two additional independent families per Digital Logic difficulty band."""

from fractions import Fraction as F

from .items import choice as mcq
from .items import numeric as num


def addressing_modes(i):
    a = 24+8*i
    return (
        (mcq("distinguish-register-operand", f"R3 contains {a}. An instruction copies R3 into R5 without consulting data memory. Which addressing mode supplies its source?", "Register direct", ["Memory indirect","Immediate","PC relative"], i),
         num("absolute-effective-not-value", f"Instruction LOAD R1,[{a}] reads M[{a}]={a+7}. What number is the effective address?", a)),
        (num("post-increment-base-value", f"R4 starts at {a}. Each LOAD [R4]+ reads at the old byte address and then increments R4 by 4. What is R4 after three loads?", a+12),
         mcq("distinguish-literal-and-effective-address", f"An instruction contains signed displacement 8 and takes the effective address from base R1={a} plus that displacement. Which expression gives the address?", f"{a}+8", [f"{a}−8","8","The contents of memory at address 8"], i)),
        (num("pc-relative-word-displacement", f"The next PC is {4*a}. A signed branch field denotes −3 instructions of 4 bytes each relative to that next PC. What byte address is reached?", 4*a-12),
         mcq("compare-indexed-and-auto-increment", f"R2 is initially {a}. Which addressing mode reads the word at {a} and also leaves R2 holding {a+4} after the read?", "Post-increment by 4", ["Indexed with index 4","Pre-increment by 4","Register direct"], i)),
    )


def assembly_basics(i):
    a = 5+i
    return (
        (mcq("identify-register-destination", f"On a toy ISA, SUB dst,src1,src2 means dst=src1−src2. SUB R3,R1,R2 executes when R1 holds {a}. Which register is written?", "R3", ["R1","R2","All registers"], i),
         num("read-memory-load", f"R1 is {a}, and M[{a}] is {2*a}. On a toy ISA, LOAD R2,[R1] reads memory through R1. What goes into R2?", 2*a)),
        (num("taken-branch-skips-write", f"R0 begins at {a}. A program decrements it once, branches over a write of 0 if R0 is nonzero, then stops. What is the final value?", a-1),
         mcq("follow-branch-decision-with-flags", f"A toy ISA sets Z=1 exactly when the result is zero. After computing {a}−{a}, which branch would be taken if tested immediately?", "Branch if Z is set", ["Branch if Z is clear","Neither conditional branch","Both conditional branches"], i)),
        (num("trace-balanced-push-pop-order", f"Stack top starts empty. Push {a}, push {a+3}, then pop into R1 and pop into R2. What is R1−R2?", 3),
         mcq("execute-bitmask-branch", f"R0 contains {2*a+1}. The code tests R0 AND 1 and jumps to EVEN only if the result is zero. Which path executes?", "The fall-through path", ["EVEN","Both paths","Neither path"], i)),
    )


def base_conversion(i):
    n = 19+3*i
    return (
        (mcq("binary-leading-zero-value", f"What decimal value is represented by binary 000{n:b}?", n, [n+1,2*n,n-1], i),
         mcq("identify-valid-digit-set", f"Which of these is a valid unsigned numeral in base {4+i}?", f"12{3+i}", [f"1{4+i}0",f"0{5+i}1",f"2{6+i}1"], i)),
        (num("binary-fraction-place-values", f"Convert binary {i+1:b}.101 to decimal.", F(i+1)+F(5,8)),
         mcq("encode-in-ternary", f"Which base-three numeral represents decimal {10+3*i}?", f"1{i}1", [f"1{i}0",f"2{i}1",f"1{i}2"], i)),
        (num("decode-hexadecimal-fraction", f"Convert hexadecimal {i+1}.A8 to decimal.", F(i+1)+F(21,32)),
         mcq("octal-representation-cross-check", f"A magnitude is binary {n:b}. Which octal value is equal to it?", f"{n:o}", [f"{n+1:o}",f"{2*n:o}",f"{n-1:o}"], i)),
    )


def boolean_algebra_laws(i):
    a,b = (("A","B"),("X","Y"))[i]
    return (
        (mcq("boolean-zero-under-or", f"Simplify {a} OR 0 using a Boolean identity.", a, ["0","1",f"NOT {a}"], i),
         mcq("boolean-complement-total", f"Simplify {a} OR NOT {a}.", 1, [0,a,b], i)),
        (num("distributed-form-truth-rows", f"Across the four Boolean input pairs for {a} and {b}, how many satisfy ({a} OR {b}) AND ({a} OR NOT {b})?", 2),
         mcq("fold-implication-to-gates", f"Which Boolean expression implements the implication {a} → {b}?", f"NOT {a} OR {b}", [f"{a} OR NOT {b}",f"{a} AND {b}",f"NOT {a} AND {b}"], i)),
        (num("simplify-exclusive-or-complement", f"For {a}={i} and {b}={i}, evaluate ({a} OR {b}) AND (NOT {a} OR NOT {b}). Give 0 or 1.", 0),
         mcq("canonical-expression-from-false-row", f"A Boolean function of {a} and {b} is false only when {a}=0 and {b}=1. Which expression implements it?", f"{a} OR NOT {b}", [f"NOT {a} OR {b}",f"{a} AND NOT {b}",f"{a} OR {b}"], i)),
    )


def byte_ordering_endianness(i):
    a,b,c = 0x1A+i,0x27+i,0x38+i
    return (
        (mcq("recognize-largest-byte-offset", f"An 8-bit-byte machine stores a 16-bit word starting at address {40+i}. Which address holds its second byte?", 41+i, [39+i,40+i,42+i], i),
         num("single-byte-store-invariant", f"A byte store writes decimal {a} at address {60+i}. On a big-endian machine, what decimal value is read by a one-byte load at that address?", a)),
        (num("big-endian-middle-address", f"Three consecutive byte registers contain hexadecimal {a:02X}, {b:02X}, {c:02X} in increasing address order. Read the first two as one big-endian 16-bit value and report decimal.", (a<<8)|b),
         mcq("recognize-opposite-load-value", f"A big-endian 16-bit store writes hexadecimal {a:02X}{b:02X}. How would a little-endian 16-bit load of the same two bytes read the word, in hexadecimal?", f"{b:02X}{a:02X}", [f"{a:02X}{b:02X}",f"{b:02X}00",f"00{a:02X}"], i)),
        (num("combine-disjoint-byte-writes", f"A big-endian 16-bit register occupies two consecutive addresses. The low address receives byte 0x{a:02X}, then the high address receives 0x{c:02X}. Give its unsigned decimal value.", (a<<8)|c),
         mcq("three-byte-wire-format", f"A sensor transmits the high, middle, and low bytes of 0x{a:02X}{b:02X}{c:02X} in that order. A reader interprets those bytes as a little-endian three-byte integer. What is its hexadecimal value?", f"0x{c:02X}{b:02X}{a:02X}", [f"0x{a:02X}{b:02X}{c:02X}",f"0x{b:02X}{a:02X}{c:02X}",f"0x{c:02X}{a:02X}{b:02X}"], i)),
    )


def cache_memory(i):
    size, lines = 8<<i, 16<<i
    return (
        (mcq("recognize-byte-positions-in-line", f"A cache line begins at byte address {size*4} and contains {size} bytes. What is the largest address in that line?", size*5-1, [size*4-1,size*5,size*6-1], i),
         num("cache-data-capacity-in-bytes", f"A cache holds {lines} data blocks, each of {size} bytes. Give the total data capacity in bytes.", lines*size)),
        (num("count-sets-from-total-lines", f"A cache has {lines} lines total with four lines per set. How many sets does it have?", lines//4),
         mcq("identify-same-cache-block", f"With aligned {size}-byte blocks, which address is in the same block as byte address {3*size+2}?", 4*size-1, [4*size,3*size-1,5*size], i)),
        (num("direct-mapped-tag-extraction", f"A byte address is {((3*lines+5)*size)+2}. A direct-mapped cache has {lines} lines and {size} bytes per line. Give the numeric tag after discarding index and byte offset.", 3),
         mcq("fully-associative-no-index", f"For fully associative placement with {lines} cache lines of {size} bytes each, which fields in a byte address are used for lookup and byte selection?", "Tag and byte offset", ["Set index only","Set index and byte offset only","Tag and a mandatory set index"], i)),
    )


def codes_bcd_gray_parity(i):
    n = 3+i
    return (
        (mcq("disallow-bcd-nondigit", f"Single-digit 8421 BCD uses 0000 through 1001. Which proposed pattern is invalid for digit {n} because it encodes no decimal digit at all?", "1010", ["0001","1001",f"{n:04b}"], i),
         num("odd-parity-bit-from-count", f"A four-bit payload has exactly {n-1} ones. Append one parity bit so the total number of ones is odd. What bit is appended?", 1-(n-1)%2)),
        (num("decode-three-bcd-digits", f"Decode the BCD digits {n:04b} 0000 {n+2:04b} as one decimal integer.", 100*n+n+2),
         mcq("verify-one-bit-adjacency", f"The current Gray word is {n:04b}. Which next word differs in exactly one bit?", f"{n^4:04b}", [f"{n^3:04b}",f"{n^7:04b}",f"{n^15:04b}"], i)),
        (num("parity-undetected-error-count", f"A parity-protected frame has length {2*n} bits. Exactly two distinct positions flip. How many distinct pairs of positions escape a single parity check?", n*(2*n-1)),
         mcq("reflected-gray-next-by-index", f"Use standard reflected Gray encoding g(b)=b XOR (b shifted right once). Which 4-bit Gray word corresponds to decimal index {n+6}?", f"{(n+6)^((n+6)>>1):04b}", [f"{((n+6)^((n+6)>>1))^m:04b}" for m in (1,2,4)], i)),
    )


def counters(i):
    n = 6+i
    return (
        (mcq("wrap-max-binary", f"An unsigned {n}-bit counter increments its maximum value by one, dropping carry. What value appears?", 0, [1,2**n-1,2**n], i),
         num("increment-on-specified-edges", f"A counter begins at 0 and increments once per active edge. How many counts have elapsed after a clock supplies {n} rising edges and the circuit ignores falling edges?", n)),
        (num("parallel-up-down-ticks", f"A modulo-{n} counter starts at 2, counts up 3 times, then down 5 times. What is its final state?", 0),
         mcq("number-of-unused-encodings", f"A modulo-{n} counter is encoded with 3 flip-flops. How many possible encodings are outside its normal cycle?", 8-n, [n,8,8-n+1], i)),
        (num("gated-counter-reset-trace", f"A modulo-{n} up-counter starts at 1. Four enabled ticks occur, then a reset to zero, then {2*n+3} enabled ticks. What is its final value?", 3),
         mcq("parallel-counter-return-lcm", f"Two counters of modulus {n} and 4 independently increment on every tick and both start at zero. After how many ticks do both first simultaneously return to zero?", 12 if i==0 else 28, [n,2*n+1,4*n] if i==0 else [n,2*n,4*n+1], i)),
    )


def cpu_performance_power(i):
    rate = 3+i
    return (
        (mcq("cycles-per-instruction-unit", f"A CPU completes {rate} instructions using {2*rate} cycles. What is the CPI?", 2, [0.5,rate,2*rate], i),
         num("energy-from-watts-duration", f"A processor draws {2*rate} W for five seconds. How much energy does it use in joules?", 10*rate)),
        (num("instruction-count-from-time-and-cpi", f"A CPU runs for {rate} seconds at 2 GHz with average CPI 4. How many billion instructions complete?", F(rate,2)),
         mcq("compare-runtimes-clock-cpi", f"CPU X has CPI 2 and clock {rate} GHz. CPU Y has CPI 4 and clock {2*rate} GHz. For the same instruction count, how do their run times compare?", "They are equal", ["X takes half as long","Y takes half as long","X takes four times as long"], i)),
        (num("energy-higher-power-shorter-runtime", f"CPU A needs {rate} seconds at 12 W. CPU B needs twice the time at 5 W. How many fewer joules does B consume?", 2*rate),
         mcq("compute-instruction-per-second", f"A workload has a clock of {2*rate} GHz and 25% of its instructions take five cycles while the rest take one. What throughput is achieved in billions of instructions per second?", rate, [2*rate,rate/2,4*rate], i)),
    )


def instruction_codes_formats(i):
    n = 5+i
    return (
        (mcq("opcode-vs-operand-field", f"A fixed-width instruction begins with {n} bits used to decide whether to add or subtract. What are those bits called?", "Opcode field", ["Register data","Branch target address","Instruction count"], i),
         num("spare-register-encodings", f"A 3-bit register field represents {n} implemented registers. How many field values remain unused?", 8-n)),
        (num("larger-register-encoding-width", f"An ISA expands from 16 to {16+n} registers. Give the new minimum number of bits for a register field.", 5),
         mcq("unsigned-immediate-range", f"An immediate field has {n} bits and is unsigned. Which value is representable?", 2**n-1, [-1,2**n,2**n+1], i)),
        (num("operand-bit-budget-fixed-width", f"An instruction has 32 bits, including a {n}-bit opcode and three 5-bit registers. How many bits remain for flags and an immediate combined?", 17-n),
         mcq("design-signed-offset-for-span", f"A branch immediate in bytes must cover all displacements −{2**n} through {2**n-1}. What is the minimum two's-complement width?", n+1, [n-1,n,n+2], i)),
    )


def latches_flipflops(i):
    return (
        (mcq("recognize-edge-vs-level-element", f"On a trace, storage changes only at rising edges of clock C{i}. Which device description fits?", "A rising-edge flip-flop", ["A transparent latch held enabled","A combinational inverter","A wire"], i),
         num("hold-when-gate-disabled", f"An active-high D latch starts with Q={i}. Enable stays low while D changes to {1-i}. What is the final Q?", i)),
        (num("asynchronous-clear-without-edge", f"A flip-flop starts with Q=1 and its active-high asynchronous clear becomes 1. D={i} and no clock edge occurs. What is Q while clear is active?", 0),
         mcq("choose-toggle-input", f"A T flip-flop currently stores {i}. Which condition makes it store the opposite value just after its next edge?", "T=1 at the edge", ["T=0 at the edge","D changes without an edge","The clock is held constant"], i)),
        (num("d-chain-three-stages-two-edges", f"Three D flip-flops share a clock. Their Q values in upstream-to-downstream order are {i}, {1-i}, 0. Each samples the prior stage's previous Q; the first samples 1. What is the third Q after two edges?", i),
         mcq("sampled-vs-transparent-between-edges", f"A rising-edge D flip-flop and an enabled D latch see D={i} at a rising edge. D flips before the next edge. What values do their outputs have before that next edge?", f"Flip-flop {i}; latch {1-i}", [f"Flip-flop {1-i}; latch {i}",f"Both {i}",f"Both {1-i}"], i)),
    )


def logic_gates(i):
    return (
        (mcq("all-inputs-required-gate", f"For a {i+2}-input digital gate, the output is 1 only when all inputs are 1. Which gate?", "AND", ["OR","XOR","NAND"], i),
         num("complement-nor-tied-low", f"A two-input NOR gate has a constant 0 on the first input and {i} on the other. Give the output.", 1-i)),
        (num("xnor-equality-output", f"An XNOR gate compares inputs {i} and 0. Give the output bit.", 1-i),
         mcq("select-zero-for-odd-parity", f"A {3+i}-input circuit must output 0 for odd numbers of 1s and 1 for even numbers. What circuit should it use?", "An XOR reduction followed by NOT", ["An OR reduction","An AND reduction","An XOR reduction alone"], i)),
        (num("nand-network-two-level-trace", f"Inputs are A=1, B={i}, C=1. P=NAND(A,B), Q=NAND(B,C), Y=NAND(P,Q). Give Y.", i),
         mcq("construct-or-using-inverted-inputs", f"Signals A{i} and B{i} have each already been inverted. Which gate applied to the two inverted signals yields the OR of the original inputs?", "NAND", ["AND","OR","XOR"], i)),
    )


def memory_hierarchy(i):
    a,b = 3+i,12+2*i
    return (
        (mcq("identify-volatile-storage-level", f"A machine has {b} GB of DRAM and an SSD. Which level normally loses its contents on power loss?", "Main DRAM", ["SSD","Both always retain their contents","Neither requires electricity to retain data"], i),
         num("temporal-reuse-load-count", f"A loop reads one scalar in {b} iterations. How many accesses to that address occur after the first one?", b-1)),
        (num("locality-lines-spanned-by-scan", f"A scan reads {64*a} bytes from a 64-byte-aligned address, exactly once in increasing order. How many 64-byte cache blocks does it touch?", a),
         mcq("inclusive-local-v-global-rate", f"Exactly {b} requests miss L1. Of those, half also miss L2. How many reached DRAM because both cache levels missed?", b//2, [b,2*b,0], i)),
        (num("amat-calculate-hit-rate", f"Each lookup takes {a} ns and a miss adds 20 ns. The measured average is {a+5} ns. What percentage of lookups hit?", 75),
         mcq("choose-spatial-fetch-for-scan", f"A program reads every byte of an aligned 128-byte region in order with no repeats. Moving from {16*(i+1)}-byte lines to 64-byte lines changes how many lines are fetched from cold cache?", f"{8//(i+1)} to 2", [f"2 to {8//(i+1)}","1 to 1","128 to 128"], i)),
    )


def moore_mealy(i):
    n = i+2
    return (
        (mcq("identify-output-without-clock-transition", f"While a machine stays in state IDLE for {n} input changes, its output can change whenever its input changes. Which type permits that?", "Mealy", ["Moore with output solely from state","A binary counter with no input","A register with fixed outputs"], i),
         num("state-output-independent-of-x", f"A Moore state has output {i}. The machine remains in that state when input changes to {1-i}. What output remains?", i)),
        (num("compare-mealy-to-moore-on-toggle", f"A two-state Mealy machine outputs 1 exactly when it changes state. With {n} toggle inputs and two hold inputs, how many output pulses occur?", n),
         mcq("count-output-labels-moore-table", f"A Moore machine has {n} states and a one-bit input. How many state entries need an output label if the label belongs to the state?", n, [2*n,3*n,1], i)),
        (num("trace-mealy-output-depends-on-prior-state", f"A two-state Mealy machine starts with S={i}. On each input X it emits S XOR X, then stores S=X. For input 0,1,1,0, how many output ones are emitted?", i+2),
         mcq("state-count-after-output-splitting", f"A Mealy transition enters state T with either output bit, and enters another state U with fixed output {i}. In the direct Moore construction that splits destinations for distinct incoming output labels, how many states represent T and U combined?", 3, [1,2,4], i)),
    )


def registers_shift_registers(i):
    width = 5+i
    return (
        (mcq("recognize-parallel-v-serial", f"A {width}-bit register loads all {width} inputs in one clock edge. What is this loading method?", "Parallel load", ["Serial load one bit per edge","Arithmetic right shift","Clock division"], i),
         num("shift-zero-byte", f"An all-zero {width}-bit register shifts left once with zero entering at the bottom. Give the unsigned result.", 0)),
        (num("left-shift-with-input-bit", f"A {width}-bit register holds decimal {3+i}. It shifts left one bit and shifts in a 1 at the least significant position. Give its unsigned result.", 2*(3+i)+1),
         mcq("number-of-serial-clocks-for-word", f"One serial input bit enters a {width}-bit shift register per edge. How many edges fill it with an entirely new word?", width, [width-1,width+1,2*width], i)),
        (num("rotate-left-and-wrap-old-msb", f"Rotate unsigned {2**(width-1)+2} left once in a fixed {width}-bit word. Give the unsigned resulting word.", 5),
         mcq("trace-mixed-parallel-and-serial", f"A {width}-bit register parallel-loads 7, then shifts right by two positions with zero fill. Which unsigned value remains?", 1, [0,3,7], i)),
    )


def signed_number_representation(i):
    width = 5+i
    b = 2**(width-1)
    return (
        (mcq("identify-sign-from-most-significant-bit", f"In a {width}-bit two's-complement word, the most significant bit is 1. Which description of the stored value is always true?", "It is negative", ["It is zero or positive","It must be −1","It is positive and odd"], i),
         num("decode-all-ones-signed", f"Interpret a {width}-bit word of all ones as a signed two's-complement value. Give the number in decimal.", -1)),
        (num("count-positive-signed-values", f"How many strictly positive integers are representable in {width}-bit two's complement?", b-1),
         mcq("unsigned-v-signed-same-word", f"The unsigned value of a {width}-bit pattern is {b+3}. What is the signed two's-complement value of that same pattern?", 3-b, [b+3,-3,-b], i)),
        (num("wrap-negative-below-range", f"Start with the smallest {width}-bit signed integer. Subtract 1 in the same width, discarding any carry. Give the signed resulting value.", b-1),
         mcq("detect-signed-overflow-without-carry-rule", f"Add signed {b-2} and 3 in {width}-bit two's complement. Which description is correct?", "Overflow, because the true positive sum exceeds the signed maximum", ["It fits because both inputs fit","Negative underflow","It fits because no decimal digits were lost"], i)),
    )


def verilog_dataflow_behavioral(i):
    n = 3+i
    return (
        (mcq("distinguish-continuous-v-initial", f"Input a changes from {n} to {n+1} after time zero. What happens to y under Verilog assign y = a;", f"y follows a to {n+1}", [f"y stays at {n}","y only changes on a clock edge","y becomes a parameter"], i),
         num("reduction-or-on-vector", f"In Verilog, assign y = |a; and unsigned a holds {n}. Give the resulting single bit y.", 1)),
        (num("calculate-combinational-shift", f"In unsigned four-bit arithmetic, a contains {n}. A Verilog continuous assignment is assign y = a << 1; with y a four-bit wire. Give y in decimal.", 2*n),
         mcq("recognize-complete-combinational-assignment", f"In a combinational always @* block, if (en) y={n}; else y=0;. What happens when en becomes low?", "y is driven to 0", [f"y retains {n}","y becomes high impedance","y waits for a rising clock edge"], i)),
        (num("evaluate-priority-conditional", f"In Verilog assign y = a ? {n+1} : b ? {n+2} : 0;. What is y when a=1 and b=1?", n+1),
         mcq("model-zero-extension", f"An unsigned 3-bit Verilog input carries {n}. It is assigned to an unsigned {6+i}-bit output y. What is y's unsigned decimal value?", n, [n+8,2*n,2**(6+i)-1], i)),
    )


def verilog_modules_structural(i):
    n = 2+i
    return (
        (mcq("recognize-instance-name", f"In Verilog, gate child{n}(.x(a), .y(z)); is instantiated inside top. What is the instance name?", f"child{n}", ["gate","top","z"], i),
         num("implicit-bus-slice-width", f"A Verilog child input connects to parent bus d[{n+3}:{n}] with inclusive endpoints. How many bits reach the child?", 4)),
        (num("wire-instances-parallel-output-or", f"One Verilog child passes x={i} to p; another always drives q=1. A third child outputs p XOR q. What is the final bit?", 1-i),
         mcq("module-definition-reused-with-distinct-state", f"Two separately named Verilog instances, u{n} and v{n}, use the same register module and have distinct output connections. How many independent copies of the register does this instantiate?", 2, [0,1,4], i)),
        (num("cascade-through-shared-bus", f"Two structural Verilog children form a cascade. The first increments unsigned {n} by 1 and the second doubles its received value. Arithmetic is wide enough. Give the final unsigned value.", 2*(n+1)),
         mcq("connect-named-ports-out-of-order", f"A Verilog child declares input p, input q, output y, with y=p−q. Its instance connections are .q({n}), .y(z), .p({n+3}). What output is at z with sufficient signed width?", 3, [-3,0,2*n+3], i)),
    )


def verilog_sequential_fsm(i):
    n = 3+i
    return (
        (mcq("distinguish-async-reset-header", f"A Verilog FSM register must respond to a rising clock clk{i} and to an active-high asynchronous reset rst{i}. Which block header does that?", f"always @(posedge clk{i} or posedge rst{i})", [f"always @(posedge clk{i})",f"always @(negedge clk{i})","always @*"], i),
         num("inactive-enable-retains-state", f"A Verilog state register is {n}. The next clock edge has enable=0 and reset inactive, and the block holds state when disabled. What is the next state?", n)),
        (num("two-ticks-with-different-input", f"A Verilog FSM starts at state {i}. On input 1 it increments state; on input 0 it resets to zero. For clocked inputs 1,1,0,1, give the final state.", 1),
         mcq("nonblocking-reads-old-value", f"A Verilog clocked block executes x <= x+1; y <= x; with prior x={n}. What is y immediately after the edge?", n, [0,n+1,n+2], i)),
        (num("trace-enabled-down-counter-fsm", f"A Verilog FSM uses states 0,1,2,3. On an enabled edge it counts down modulo 4, otherwise it holds. Starting at {n-1}, what state follows enables 1,1,0,1,0,1,1?", (n-6)%4),
         mcq("choose-default-for-recovery-state", f"An FSM has valid states 0,1,2 in a {n}-bit register. The specification says every illegal state goes to 0 on the next edge. What should the next-state case's default assign?", "0", ["Keep the illegal state","Leave next_state unassigned","Always assign the largest register value"], i)),
    )


def von_neumann_components(i):
    a = 40+4*i
    return (
        (mcq("instruction-decode-component", f"An instruction fetched from address {a} tells the CPU to add. Which unit interprets its opcode to select the operation?", "Control unit", ["Arithmetic storage cell alone","Memory data bus","Program counter register alone"], i),
         num("pc-address-with-no-branch", f"The program counter starts at byte address {a}. It advances by 4 after each fetch without branching. Give its value after two fetches.", a+8)),
        (num("measure-shared-memory-transfers", f"On a stored-program machine, one instruction fetch uses one transfer and its memory operand needs {i+2} additional reads. With no cache, how many transfers serve that instruction?", i+3),
         mcq("data-register-v-address-register", f"In a toy CPU, MAR holds address {a} and the word read from that address is latched while the bus is released. Which register normally receives the word?", "Memory data register", ["Memory address register","Program counter","Condition flags"], i)),
        (num("single-bus-runtime-bound", f"A loop has {i+3} iterations. Each fetches 3 instructions and writes 2 data words over one shared memory bus that admits one transfer per cycle. What minimum number of bus cycles serve the loop?", 5*(i+3)),
         mcq("shared-code-data-address-space", f"What feature permits a store to change the instruction word that a stored-program CPU later fetches from byte address {a}, assuming writable memory and no stale cache?", "Instructions and data share the same writable address space", ["Instructions are held only in a separate read-only ROM","The program counter cannot address data memory","The ALU treats all stores as jumps"], i)),
    )
