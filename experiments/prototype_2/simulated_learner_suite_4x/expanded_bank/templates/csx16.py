"""Domain-grounded practice & holdout templates for CSX16 (Computer Architecture)."""

from __future__ import annotations

from .helpers import Item, choice, numeric, select


def alu_design(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_alu_ops", f"Which operations are standard in a 32-bit MIPS-style ALU (case {v+1})?", "AND, OR, ADD, SUB, and SLT (Set on Less Than)", ["Disk seek, TCP ack, Page swap", "Compile C, Link, Load", "Matrix inverse only"], v, 1),
                numeric("p_alu_mux", f"A 1-bit ALU bit-slice chooses among 4 results (`AND, OR, ADD, SLT`) using a 4-to-1 MUX. How many select bits does the 4-to-1 MUX need?", 2, 2),
                choice("p_alu_zero", f"How does a 32-bit ALU produce the `Zero` flag used by `BEQ` (variant {v+1})?", "NOR across all 32 result bits (`1` iff result == 0)", ["AND across all 32 result bits", "Check MSB bit only", "Check `CarryOut`"], v, 3),
            ],
            [
                choice("p_alu_slt", f"How does the `SLT` (`a < b`) output bit get computed in a 2's-complement ALU (case {v+1})?", "Compute `a - b`, take `Sign XOR Overflow` at bit 31, and route it to bit 0 of the result (`Set -> Less`)", ["Return `a & b`", "Check `Zero` flag", "Compare LSB bits only"], v, 5),
                choice("p_alu_inv", f"To turn `ADD` hardware into `SUB` and `NOR` (`~A & ~B`), what control signals are added per 1-bit slice (variant {v+1})?", "`Ainvert` and `Binvert` (plus `CarryIn = 1` for subtraction)", ["Clock gating", "Branch predictor", "Cache tag comparator"], v, 4),
                numeric("p_alu_ctrl", f"If 4-bit ALU control maps `0000`=AND, `0001`=OR, `0010`=ADD, `0110`=SUB, `0111`=SLT, what decimal control code selects `SUB`?", 6, 6),
            ],
            [
                numeric("p_alu_slices", f"In a `{16*(1+v%2)}`-bit ripple-carry ALU, how many 1-bit ALU slices are chained via `CarryOut -> CarryIn`?", 16 * (1 + v % 2), 8),
                select("p_alu_props", f"Which statements on ALU design (set {v+1}) are true?", [("`Ainvert=1, Binvert=1, Op=AND` computes `(~A) & (~B) = ~(A | B)` (NOR) by De Morgan's law", True), ("Signed overflow detection in the MSB slice uses `CarryIn XOR CarryOut`", True), ("`SLT` outputs the full 32-bit difference `a - b`", False), ("Using carry-lookahead inside the 32-bit ALU cuts addition latency from `O(n)` to `O(log n)`", True)], v, 9),
                numeric("p_alu_zero_out", f"Compute `Zero * 10 + Overflow` when a 4-bit ALU runs `SUB` on `A = {5+v}` and `B = {5+v}` (`A - B = 0`, no signed overflow).", 10, 10),
            ],
        )
    return (
        [
            choice("h_alu_nor", f"Which single-slice control configuration computes `A NOR B` in a standard MIPS ALU (case {v+1})?", "`Ainvert=1, Binvert=1, Op=AND`", ["`Ainvert=0, Binvert=0, Op=OR`", "`Binvert=1, Op=ADD`", "`Ainvert=1, Op=OR`"], v, 2),
            numeric("h_alu_bits", f"How many 1-bit ALU slices compose a 64-bit RISC-V/MIPS ALU (`+{0}`)?", 64, 1),
            choice("h_alu_sub_cin", f"To compute `A - B` using `Binvert = 1`, what must `CarryIn` to the LSB slice be (variant {v+1})?", "1", ["0", "Sign bit of A", "Overflow flag"], v, 3),
        ],
        [
            choice("h_alu_ovf_slt", f"Why must `SLT` use `Sign XOR Overflow` rather than raw `Sign` bit of `A - B` (case {v+1})?", "When `A - B` overflows in 2's complement (e.g. `-8 - (+5)` wraps positive), raw Sign flips wrong; `Sign XOR Overflow` recovers the true `<` comparison", ["Sign bit is always 0", "Overflow never happens in subtraction", "Only unsigned uses Sign"], v, 6),
            numeric("h_alu_carry_delay", f"If each 1-bit slice's carry gate takes `2 ns`, worst-case carry ripple across a `{8*(v+1)}`-bit ripple ALU is how many ns?", 16 * (v + 1), 4),
            choice("h_alu_zero_use", f"Which MIPS instruction relies directly on the ALU's `Zero` output line (variant {v+1})?", "`BEQ` / `BNE`", ["`LW`", "`JR`", "`SLL`"], v, 5),
        ],
        [
            numeric("h_alu_4bit_ovf", f"In 4-bit signed 2's-complement ALU (`-8..+7`), running `ADD` on `+6` (`0110`) and `+{3+v%3}`: compute `Overflow_flag * 10 + Zero_flag`.", 10, 8),
            select("h_alu_facts", f"Select true statements about ALU architecture (variant {v+1}):", [("Reusing the adder for `ADD`, `SUB`, `BEQ` (via `Zero` of `A - B`), and `SLT` avoids duplicate adders", True), ("`CarryIn` to the MSB slice equals `CarryOut` from bit `n-2`", True), ("Unsigned `SLTU` uses the signed overflow flag `V`", False), ("Barrel shifters implement multi-bit shifts in `O(log N)` gate stages (`1` cycle) rather than 1 bit per cycle", True)], v, 9),
            numeric("h_alu_cla_levels", f"A 16-bit two-level Carry-Lookahead ALU groups 4-bit blocks (`G*, P*`). How many 4-bit CLA blocks compose the 16-bit ALU (`16 / 4`)?", 4, 10),
        ],
    )


def amat(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    ht = 1 + (v % 2)
    mp = 20 + v * 10
    if split == "practice":
        return (
            [
                numeric("p_am_basic", f"Hit time = `{ht}` ns, Miss rate = `0.05` (5%), Miss penalty = `{mp}` ns. What is AMAT (`Hit + MissRate * MissPenalty`) in ns?", ht + 0.05 * mp, 1),
                choice("p_am_eq", f"What is the standard formula for Average Memory Access Time (AMAT, case {v+1})?", "`Hit_Time + Miss_Rate * Miss_Penalty`", ["`Hit_Rate * Miss_Penalty`", "`Miss_Rate / Hit_Time`", "`Hit_Time * Miss_Penalty`"], v, 2),
                numeric("p_am_hr", f"If a cache gets `{92+v}` hits out of `100` accesses, what is the Miss Rate (as decimal, e.g. `0.08`)?", (8 - v) / 100, 3),
            ],
            [
                numeric("p_am_2lvl", f"L1 hit time = `1` cycle, L1 miss rate = `0.10`, L2 hit time = `10` cycles, L2 miss rate (local) = `0.20`, L2 miss penalty = `{100+v*50}` cycles. Compute L1 AMAT (`1 + 0.10 * (10 + 0.20 * L2_pen)`).", 1 + 0.10 * (10 + 0.20 * (100 + v * 50)), 5),
                choice("p_am_trade", f"Increasing cache block size often lowers compulsory miss rate (`spatial locality`), yet can HURT AMAT if (variant {v+1}):", "Increased miss penalty and conflict misses outweigh the miss-rate drop", ["Hit time always becomes 0", "Miss rate becomes negative", "Disk spins faster"], v, 4),
                numeric("p_am_global", f"If L1 local miss rate is `0.10` and L2 local miss rate is `0.30` (global L2 miss rate = `L1_mr * L2_mr`), what is the global L2 miss rate?", 0.03, 6),
            ],
            [
                numeric("p_am_cpi", f"Base CPI (perfect cache) = `1.5`. `40%` of instructions are loads/stores (`0.4` mem accesses/inst), L1 miss rate = `0.05`, miss penalty = `{40+v*10}` cycles. Effective CPI (`1.5 + 0.4 * 0.05 * pen`)?", round(1.5 + 0.4 * 0.05 * (40 + v * 10), 4), 8),
                select("p_am_props", f"Which statements on AMAT (set {v+1}) are true?", [("Improving hit time, miss rate, or miss penalty each reduces AMAT", True), ("In a 2-level cache, `AMAT = HT_L1 + MR_L1 * (HT_L2 + MR_L2_local * MP_L2)`", True), ("Higher associativity always decreases L1 hit time", False), ("Victim caches and hardware prefetching reduce miss rate without lengthening L1 hit path", True)], v, 9),
                numeric("p_am_compare", f"Cache A: `HT=1`, `MR=0.06`, `MP={50}`. Cache B: `HT=1.5`, `MR=0.02`, `MP=50`. What is `AMAT(A) - AMAT(B)` (`+{v}`? Wait exact `AMAT(A) - AMAT(B)` = `4.0 - 2.5 = 1.5`)?", 1.5, 10),
            ],
        )
    return (
        [
            numeric("h_am_calc", f"L1 hit time = `{ht}` cycles, Miss rate = `0.10`, Miss penalty = `{mp}` cycles. Compute AMAT in cycles.", ht + 0.10 * mp, 1),
            choice("h_am_l2_role", f"Adding a larger L2 cache primarily reduces which term in L1's AMAT equation (case {v+1})?", "L1 miss penalty (since most L1 misses hit in fast L2 instead of slow DRAM)", ["L1 hit time", "L1 capacity", "Instruction count"], v, 2),
            numeric("h_am_mp", f"If `AMAT = 4.5` ns, `Hit_Time = 1.5` ns, and `Miss_Rate = 0.05`, what is `Miss_Penalty` in ns?", 60, 3),
        ],
        [
            numeric("h_am_3way", f"L1: `HT=2`, `MR=0.08`; L2: `HT=12`, `MR_local=0.25`, DRAM penalty = `{100+v*20}` cycles. Compute overall AMAT.", 2 + 0.08 * (12 + 0.25 * (100 + v * 20)), 5),
            choice("h_am_assoc", f"Increasing associativity from direct-mapped to 4-way decreases conflict misses (`Miss_Rate`), while potentially slightly increasing (variant {v+1}):", "Hit Time (tag comparison MUX delay)", ["DRAM latency", "Compulsory misses", "Page fault rate"], v, 6),
            numeric("h_am_inst_data", f"Split L1 caches (`I-cache`: 1 access/inst, `MR=0.02`; `D-cache`: `0.35` accesses/inst, `MR=0.08`; `MP=50`). Base CPI=1. Compute effective CPI (`1 + (0.02 + 0.35*0.08)*50`).", round(1 + (0.02 + 0.35 * 0.08) * 50, 4), 4),
        ],
        [
            numeric("h_am_critical", f"With non-blocking caches + Critical Word First, effective miss penalty drops from `60` to `{36+v*4}` cycles. With `HT=1, MR=0.05`, how much AMAT (in cycles) is saved (`0.05 * (60 - new_mp)`)?", round(0.05 * (60 - (36 + v * 4)), 4), 8),
            select("h_am_facts", f"Select true statements about AMAT (variant {v+1}):", [("Global miss rate of L2 equals `L1_miss_rate * L2_local_miss_rate` (assuming inclusive/serial lookup)", True), ("Lowering miss rate to 0 leaves `AMAT = Hit_Time`", True), ("Reducing `Miss_Rate` by 1% always beats reducing `Hit_Time` by 1 cycle", False), ("Stall cycles per memory access = `Miss_Rate * Miss_Penalty`", True)], v, 9),
            numeric("h_am_solve_mr", f"Target `AMAT <= 3.0` cycles with `HT=1.2`, `MP={60}`. What is the maximum tolerable `Miss_Rate` (`(3.0 - 1.2) / 60`)?", 0.03, 10),
        ],
    )


def cache_basics(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    blk = 16 * (2 ** (v % 3))
    if split == "practice":
        return (
            [
                choice("p_cb_loc", f"Caching relies on which two locality principles (case {v+1})?", "Temporal locality and spatial locality", ["FIFO and LIFO locality", "Random and sequential hashing", "Virtual and physical paging"], v, 1),
                numeric("p_cb_off", f"A cache has block (line) size `{blk}` bytes. How many byte-offset bits are in a memory address (`log2(block_size)`)?", blk.bit_length() - 1, 2),
                numeric("p_cb_blocks", f"A `{4}` KB (`4096`-byte) cache with `{blk}`-byte blocks holds how many cache blocks (`4096 // blk`)?", 4096 // blk, 3),
            ],
            [
                choice("p_cb_3c", f"What are the 'Three Cs' classifying cache misses (variant {v+1})?", "Compulsory (cold), Capacity, and Conflict misses", ["Cache, Control, and Core misses", "Clean, Corrupt, and Coherent misses", "Count, Compare, and Copy misses"], v, 4),
                choice("p_cb_spatial", f"Fetching a multi-word cache line (`e.g. 64 B` instead of `4 B`) directly exploits (case {v+1}):", "Spatial locality", ["Temporal locality only", "Interrupt priority", "Branch prediction"], v, 5),
                numeric("p_cb_ratio", f"In a loop accessing `int a[64]` (`4` bytes each = `256` bytes) sequentially with `{32}`-byte cold cache blocks, how many compulsory misses occur (`256 // 32`)?", 8, 6),
            ],
            [
                numeric("p_cb_tag_sz", f"A 32-bit byte-addressable CPU has a `16` KB (`2^14` B) direct-mapped cache with `64`-byte (`2^6` B) blocks -> `256` (`2^8`) sets/blocks. How many tag bits per line (`32 - 8 - 6`)?", 18, 8),
                select("p_cb_props", f"Which statements on cache basics (set {v+1}) are true?", [("Compulsory misses occur on the very first access to a memory block", True), ("Temporal locality means recently accessed locations are likely accessed again soon", True), ("Making cache blocks infinitely large always reduces total miss rate", False), ("A cache hit means the requested address's block is present with `Valid == 1` and matching `Tag`", True)], v, 9),
                numeric("p_cb_sram", f"A direct-mapped cache has `1024` lines, `32`-byte (`256`-bit) data block, `1` valid bit, and `{17+v}`-bit tag per line. How many total SRAM bits per cache line?", 256 + 1 + 17 + v, 10),
            ],
        )
    return (
        [
            choice("h_cb_temp", f"Reusing the same loop counter or accumulator variable repeatedly exemplifies (case {v+1}):", "Temporal locality", ["Spatial locality", "Conflict miss", "Thrashing"], v, 1),
            numeric("h_cb_off_bits", f"If a cache line holds `{64}` bytes (`2^6`), how many address bits select the byte within the line?", 6, 2),
            numeric("h_cb_tot_lines", f"An `8` KB (`8192` B) cache using `{blk}`-byte blocks contains how many cache lines?", 8192 // blk, 3),
        ],
        [
            choice("h_cb_conflict", f"Two addresses that map to the same cache set evict each other even though the cache has free space elsewhere. This miss is a (variant {v+1}):", "Conflict miss", ["Compulsory miss", "Capacity miss", "Coherence miss"], v, 5),
            choice("h_cb_cold_fix", f"Which cache miss type CANNOT be eliminated simply by increasing total cache size or associativity (case {v+1})?", "Compulsory (cold) miss (unless prefetching or larger blocks are used)", ["Capacity miss", "Conflict miss", "Associative miss"], v, 6),
            numeric("h_cb_words", f"With `4`-byte words and a `{blk}`-byte cache block, how many `4`-byte words are loaded together on every cache miss?", blk // 4, 4),
        ],
        [
            numeric("h_cb_miss_seq", f"Sequential byte array `0..255` accessed once (`byte[0], byte[1], ..., byte[255]`) on an empty cache with `{blk}`-byte blocks: how many cache hits occur (`256 - misses`)?", 256 - (256 // blk), 8),
            select("h_cb_facts", f"Select true statements about cache memory basics (variant {v+1}):", [("Capacity misses happen because the working set exceeds the finite cache size", True), ("A fully associative cache eliminates conflict misses completely", True), ("Valid bit = 0 still allows a tag match to produce a cache hit", False), ("Increasing block size reduces compulsory misses up to a point, then can increase conflict misses and miss penalty", True)], v, 9),
            numeric("h_cb_32_32", f"A `32` KB (`2^{15}` B) direct-mapped cache has `32`-byte (`2^5` B) blocks on a 32-bit address space (`10` index bits, `5` offset bits). How many tag bits per block (`32 - 10 - 5`)?", 17, 10),
        ],
    )


def cache_mapping(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_cm_dm", f"In a direct-mapped cache with `S` blocks, block address `B` maps to index (case {v+1}):", "`B mod S`", ["Any free slot in the cache", "`B / S`", "`(B * 2) mod S`"], v, 1),
                numeric("p_cm_sets", f"A `64`-block cache is `4`-way set-associative. How many sets does it have (`64 / 4`)?", 16, 2),
                choice("p_cm_fa", f"How many sets does a `64`-block FULLY associative cache have (variant {v+1})?", "1 set (all 64 blocks searched in parallel)", ["64 sets", "8 sets", "32 sets"], v, 3),
            ],
            [
                numeric("p_cm_idx_bits", f"A `32` KB (`2^{15}` B) `4`-way set-associative cache has `64`-byte (`2^6` B) blocks -> `512` blocks -> `128` sets (`2^7`). On a 32-bit address, how many TAG bits (`32 - 7 - 6`)?", 19, 5),
                numeric("p_cm_dm_trace", f"Empty 4-block direct-mapped cache (`idx = addr mod 4`). Trace hits for block sequence `[0, 1, 0, 1, {4 + (v % 2)}, {0 if v < 2 else 1}]`: how many cache HITS occur?", 2 + (1 if v == 2 else 0), 4),
                choice("p_cm_cmp_hw", f"What is the hardware cost of an `8`-way set-associative cache compared to direct-mapped (case {v+1})?", "8 parallel tag comparators and an 8-to-1 MUX (higher hit energy/delay, fewer conflict misses)", ["Only 1 comparator needed", "Zero tag bits needed", "Eliminates offset bits"], v, 6),
            ],
            [
                numeric("p_cm_2way_hits", f"Empty `2`-set `2`-way set-associative cache with LRU (`set = addr mod 2`). Access block sequence `[0, 2, 0, 4, 0]` (plus extra access `[4]` if `{v%2}==1`). How many cache HITS occur?", 2 + (v % 2), 8),
                select("p_cm_props", f"Which statements on cache mapping (set {v+1}) are true?", [("Direct-mapped is `1`-way set-associative; fully associative is `N_blocks`-way (`1` set)", True), ("Increasing associativity decreases index bits and increases tag bits by the same amount (`+1` way factor = `-1` index bit, `+1` tag bit)", True), ("In a set-associative cache, a block can move across different sets on re-load", False), ("Offset bits depend ONLY on block size, not on associativity or total cache size", True)], v, 9),
                numeric("p_cm_tag_64", f"A 40-bit physical address CPU uses a `64` KB (`2^{16}` B) `8`-way set-associative cache with `64`-byte (`2^6` B) blocks. Compute `Index_bits * 100 + Tag_bits`.", 7 * 100 + (40 - 7 - 6), 10),
            ],
        )
    return (
        [
            numeric("h_cm_ways", f"A `32`-block cache organized into `8` sets has associativity (`blocks / sets`) = ?", 4, 1),
            choice("h_cm_offset", f"Which address field stays completely UNCHANGED if a `16` KB direct-mapped cache becomes `16` KB `4`-way set-associative with the same `32`-byte block size (case {v+1})?", "Byte offset bits (5 bits)", ["Index bits", "Tag bits", "Both tag and index stay identical"], v, 2),
            numeric("h_cm_comp", f"How many parallel tag comparators are required to search a `{4 * (1 + v % 2)}`-way set-associative cache set on a lookup?", 4 * (1 + v % 2), 3),
        ],
        [
            numeric("h_cm_bits_split", f"32-bit address, `16` KB (`2^{14}` B) `2`-way cache, `32`-byte (`2^5` B) blocks (`512` blocks -> `256 = 2^8` sets). How many TAG bits (`32 - 8 - 5`)?", 19, 5),
            numeric("h_cm_dm_pingpong", f"Empty `{8*(2**v)}`-block direct-mapped cache (`idx = B mod {8*(2**v)}`). Access sequence `[0, {8*(2**v)}, 0, {8*(2**v)}, 1, {8*(2**v)+1}]` causes ping-pong thrashing! How many hits occur?", 0, 4),
            choice("h_cm_pingpong_fix", f"What is the simplest mapping change that eliminates thrashing between two conflicting addresses `[0, 8, 0, 8]` in a small cache (variant {v+1})?", "Use at least 2-way set associativity", ["Halve block size", "Make cache direct-mapped with fewer sets", "Drop valid bits"], v, 6),
        ],
        [
            numeric("h_cm_fa_tag", f"A 32-bit address CPU has a fully associative cache with `128` blocks of `{32}` bytes (`2^5` B). How many TAG bits per block (`32 - 0 - 5`)?", 27, 8),
            select("h_cm_facts", f"Select true statements about cache mapping schemes (variant {v+1}):", [("Address splits left-to-right as `[ Tag | Set Index | Block Offset ]`", True), ("2-way set associativity eliminates 2-address conflict ping-pong inside one set", True), ("A direct-mapped cache requires a replacement policy like LRU inside a set", False), ("For a fixed cache capacity and block size, doubling associativity halves the number of sets and adds 1 bit to the tag", True)], v, 9),
            numeric("h_cm_2way_trace", f"Empty `2`-set `2`-way set-associative cache (`set = B mod 2`, LRU). Count total cache hits for sequence `{ '[1, 3, 1, 5, 1]' if v==0 else ('[1, 3, 1, 5, 1, 5]' if v==1 else '[1, 3, 1, 5, 1, 5, 1]') }`.", 2 + v, 10),
        ],
    )


def cache_replacement(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_crp_lru", f"What does LRU (Least Recently Used) replacement evict from a full cache set (case {v+1})?", "The block in the set that has gone untouched for the longest time", ["The block loaded earliest regardless of hits", "A random block", "The most frequently used block"], v, 1),
                choice("p_crp_dm", f"Which cache organization needs NO replacement policy choice at all (variant {v+1})?", "Direct-mapped (each set has only 1 way)", ["2-way set-associative", "4-way set-associative", "Fully associative"], v, 2),
                numeric("p_crp_lru_trace", f"A 3-block fully associative cache (empty) uses LRU on `[1, 2, 3, 1, 4, 2]`: `[1,2,3]` miss, `1` HIT (order `2,3,1`), `4` evicts `2` (order `3,1,4`), `2` misses! How many hits occur (`1`)?", 1, 3),
            ],
            [
                numeric("p_crp_fifo_vs_lru", f"3-block fully associative cache on `[A, B, C, A, D, A]`: FIFO evicts `A` on `D` (since `A` entered 1st), yielding `1` hit (`A` #1). How many hits does LRU get on `[A, B, C, A, D, A]` (`A` #1 HIT -> `A` refreshed, `D` evicts `B`, `A` #2 HIT -> `2` hits)?", 2, 5),
                choice("p_crp_plru", f"Why do wide `8`-way or `16`-way L1/L2 caches often implement Pseudo-LRU (tree-PLRU) instead of true LRU (case {v+1})?", "Tracking exact `N!` recency order for `N>=8` takes too many state bits/gates; binary tree PLRU needs only `N-1` bits", ["True LRU causes more misses on loops", "FIFO is illegal for 8-way", "PLRU uses zero state bits"], v, 6),
                numeric("p_crp_bits", f"For a `{128*(2**v)}`-set `2`-way set-associative cache (`1` LRU bit per set), how many total LRU bits are needed across all sets?", 128 * (2 ** v), 4),
            ],
            [
                numeric("p_crp_belady_check", f"Trace FIFO vs LRU hits on `2`-block FA cache with `[1, 2, 1, 3, 1]`: LRU hits (`2`), FIFO hits (`1` -> `[1,2]` hit1, `3` evicts `1`, `1` misses!). Compute `(LRU_hits * 10 + FIFO_hits)`.", 21, 8),
                select("p_crp_props", f"Which statements on cache replacement policies (set {v+1}) are true?", [("LRU exploits temporal locality by preserving recently hit blocks", True), ("True LRU is stack-based (inclusion property holds, no Belady's anomaly)", True), ("FIFO obeys the inclusion property and can never suffer Belady's anomaly", False), ("Random replacement avoids worst-case cyclic loop thrashing (`N+1` array on `N`-way LRU)", True)], v, 9),
                numeric("p_crp_4way_lru", f"An initially empty 4-block fully-associative cache using LRU runs on `{ '[1, 2, 3, 4, 1, 2, 5, 1]' if v==0 else ('[1, 2, 3, 4, 1, 2, 5, 1, 2]' if v==1 else '[1, 2, 3, 4, 1, 2, 5, 1, 2, 5]') }`. Count total cache hits.", 3 + v, 10),
            ],
        )
    return (
        [
            choice("h_crp_fifo", f"What does FIFO replacement evict when a set is full (case {v+1})?", "The block loaded earliest, regardless of subsequent cache hits", ["The least recently accessed block", "The block with lowest address", "A random block"], v, 1),
            numeric("h_crp_plru_bits", f"Tree-based Pseudo-LRU for an `8`-way set uses how many bits per set (`N - 1`)?", 7, 3),
            choice("h_crp_loop", f"Accessing a `5`-block array sequentially in a loop on a `4`-block FA cache causes 100% misses under LRU (`0%` hit rate), whereas MRU or Random achieves (variant {v+1}):", "Non-zero hits (e.g. ~20–60% hits)", ["Also 0% hits strictly", "100% hits", "Stack overflow"], v, 2),
        ],
        [
            numeric("h_crp_lru_vs_fifo", f"On `3`-block FA cache with `[1, 2, 3, 1, 4, 1]`, how many hits does FIFO get (`1` hit at step 4; `4` evicts `1`, step 6 misses)?", 1, 4),
            numeric("h_crp_lru_same", f"On a `3`-block fully-associative cache with LRU, how many hits occur on `{ '[1, 2, 3, 1, 4, 1]' if v==0 else ('[1, 2, 3, 1, 4, 1, 4]' if v==1 else '[1, 2, 3, 1, 4, 1, 4, 1]') }`?", 2 + v, 5),
            choice("h_crp_opt", f"Which theoretical policy minimizes cache misses by evicting the block used farthest in the future (case {v+1})?", "Belady's MIN (Optimal) algorithm", ["LRU", "FIFO", "Random"], v, 6),
        ],
        [
            numeric("h_crp_opt_cnt", f"3-block FA cache runs Belady's OPTIMAL policy on `[1, 2, 3, 4, 1, 2, 3, 4]`: on `4`, `1` & `2` are needed sooner than `3`, so OPT evicts `3`; `1` HIT, `2` HIT, `3` misses (evict `1`), `4` HIT -> total hits = `3`! Enter OPT hits on `[1, 2, 3, 4, 1, 2, 3]` (`2` hits: `1` and `2`, wait on `4` OPT evicts `3` -> `1` HIT, `2` HIT, `3` misses -> `2` hits).", 2, 8),
            select("h_crp_facts", f"Select true statements about cache replacement (variant {v+1}):", [("LRU uses recency while LFU uses access frequency", True), ("Exact LRU for `W` ways requires `O(W log W)` bits (`ceil(log2(W!))`)", True), ("Direct-mapped caches require hardware LRU counters per block", False), ("OPT is offline (requires future knowledge) and serves as an upper bound for online policies", True)], v, 9),
            numeric("h_crp_exact_bits", f"What is `ceil(log2({3+v}!))` (minimum bits required to encode all exact LRU orderings of a `{3+v}`-way set)?", 3 + v * 2, 10),
        ],
    )


def _pipe_cycles(n_inst: int, k_stages: int, stalls: int = 0) -> int:
    return k_stages + (n_inst - 1) + stalls


def control_hazards_branch_prediction(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ch_def", f"What causes a control (branch) hazard in a pipelined CPU (case {v+1})?", "Fetching the next instruction before knowing whether a branch is taken and its target address", ["Two instructions needing the ALU at once", "Write-after-read register reuse", "Cache line eviction"], v, 1),
                numeric("p_ch_flush", f"If branch outcome is resolved in Stage 3 (EX) and assumed not-taken, how many wrong-path instructions must be flushed on a mispredicted taken branch (`Stage_resolve - 1`)?", 2, 2),
                choice("p_ch_static", f"What is the simplest static branch prediction rule for backward branches in loops (variant {v+1})?", "Predict backward branches taken (loop back-edge) and forward branches not taken", ["Predict all branches not taken", "Always stall 5 cycles", "Flip coin"], v, 3),
            ],
            [
                numeric("p_ch_2bit", f"A 2-bit saturating counter has states `00` (SNT), `01` (WNT), `10` (WT), `11` (ST). Starting at `11` (Strongly Taken), after two consecutive Not-Taken outcomes, which state (`0`..`3`) is it in (`11 -> 10 -> 01`)?", 1, 5),
                choice("p_ch_btb", f"What does a Branch Target Buffer (BTB) store during the IF stage (case {v+1})?", "Predicted target PC (and sometimes target instruction) indexed by branch PC", ["Data cache tags", "TLB page permissions", "Stack frames"], v, 4),
                numeric("p_ch_cpi", f"In a 5-stage pipeline (`base CPI = 1`), `20%` of instructions are branches, prediction accuracy is `90%`, and misprediction penalty is `{2+v%2}` cycles. Effective CPI (`1 + 0.20 * 0.10 * pen`)?", round(1 + 0.20 * 0.10 * (2 + v % 2), 4), 6),
            ],
            [
                numeric("p_ch_1bit_vs_2bit", f"Alternating loop pattern `T, T, T, N, T, T, T, N` (repeating): a 1-bit predictor mispredicts TWICE on each `N` (at `N` and on the next `T`), whereas a 2-bit predictor starting in `11` mispredicts ONLY ONCE (`N`). For 2 loop iterations (`8` branches total), how many fewer mispredictions does 2-bit have (`4 - 2`)?", 2, 8),
                select("p_ch_props", f"Which statements on control hazards & branch prediction (set {v+1}) are true?", [("Resolving branches earlier (e.g. moving comparator to ID stage) reduces misprediction flush penalty", True), ("A 2-bit saturating counter requires two consecutive mispredictions to flip prediction from strongly taken to not taken", True), ("A 1-bit branch predictor never mispredicts on inner loop exit+reentry", False), ("Return Address Stack (RAS) predicts indirect return addresses from procedure calls", True)], v, 9),
                numeric("p_ch_deep_pipe", f"A deep 14-stage pipeline resolves branches at stage 12 (`11`-cycle flush). If `{10+v*5}%` of instructions are branches and accuracy improves from `85%` to `95%`, how much CPI is saved?", round((0.10 + v * 0.05) * 0.10 * 11, 4), 10),
            ],
        )
    return (
        [
            choice("h_ch_not_taken", f"If a pipeline predicts 'always not-taken' and the branch is actually NOT taken, how many stall cycles occur (case {v+1})?", "0 stall cycles", ["1", "2", "3"], v, 1),
            numeric("h_ch_id_pen", f"Moving branch resolution from EX (stage 3) to ID (stage 2) in a 5-stage pipeline cuts the misprediction flush penalty from 2 cycles down to:", 1, 2),
            choice("h_ch_delay", f"What is a 'branch delay slot' in classic MIPS (variant {v+1})?", "One instruction immediately after the branch that always executes regardless of whether the branch is taken", ["A cache miss stall", "An extra decode stage", "A 0-cycle no-op"], v, 3),
        ],
        [
            numeric("h_ch_2bit_state", f"In a 2-bit predictor (`0=SNT, 1=WNT, 2=WT, 3=ST`) starting at `1 (WNT)`, outcomes `T, T, N, T` leave it in state:", 2, 5),
            choice("h_ch_corr", f"What do correlating (2-level / gshare) branch predictors exploit beyond a branch's own history (case {v+1})?", "Global history of recently executed neighboring branches (often XORed with PC)", ["Only static opcodes", "DRAM refresh intervals", "Virtual page IDs"], v, 6),
            numeric("h_ch_stall_pct", f"If `25%` of instructions are branches with `80%` accuracy and a `{2+v}`-cycle misprediction penalty, what is the branch-stall CPI contribution?", round(0.25 * 0.20 * (2 + v), 4), 4),
        ],
        [
            numeric("h_ch_1bit_loop", f"An inner loop executes `T, T, T, N` (`3` taken + `1` exit not-taken) repeated `4` times (`16` branches). Starting 1-bit predictor at `N`, how many mispredictions occur (`2` per loop pass = `8`, wait pass 1: `N->pred N` vs `T` miss, `T` hit, `T` hit, `N` miss -> `2` per pass = `8`)?", 8, 8),
            select("h_ch_facts", f"Select true statements about control hazards (variant {v+1}):", [("Control hazards occur on conditional branches, jumps, and indirect calls", True), ("Speculative execution beyond branches must flush uncommitted instructions on misprediction before WB/commit", True), ("BTB eliminates the need for a direction predictor", False), ("Tournament predictors dynamically choose between local and global branch predictors", True)], v, 9),
            numeric("h_ch_speedup", f"Ideal `CPI = 1.0`. Branch frequency is `{10+v*10}%` with a `10`-cycle misprediction penalty. Compute `CPI(acc=0.80) - CPI(acc=0.95)`.", round((0.10 + v * 0.10) * 0.15 * 10, 4), 10),
        ],
    )


def data_hazards_forwarding(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dh_raw", f"Which data hazard occurs when instruction `i+1` tries to read a register before instruction `i` writes it back (case {v+1})?", "RAW (Read After Write — true dependency)", ["WAR (Write After Read)", "WAW (Write After Write)", "RAR"], v, 1),
                choice("p_dh_fwd", f"How does forwarding (bypassing) fix most ALU->ALU RAW hazards in a 5-stage pipeline (variant {v+1})?", "Routes the ALU output directly from EX/MEM or MEM/WB pipeline registers back to EX ALU inputs without waiting for WB", ["Reorders instructions on disk", "Stalls 3 cycles always", "Duplicates register file"], v, 2),
                numeric("p_dh_load_use", f"Even WITH full forwarding (`EX/MEM` and `MEM/WB -> EX`), how many stall bubbles must a 5-stage MIPS pipeline insert for a `LW R1, 0(R2)` immediately followed by `ADD R3, R1, R4` (load-use hazard)?", 1, 3),
            ],
            [
                numeric("p_dh_no_fwd", f"In a 5-stage pipeline (`IF, ID, EX, MEM, WB`, reg write in first half of WB, read in second half of ID) WITHOUT forwarding, how many stall cycles occur between `ADD R1, R2, R3` and `SUB R4, R1, R5`?", 2, 5),
                choice("p_dh_false", f"Why are WAR and WAW called 'false' (name) dependencies that never occur in an in-order 5-stage MIPS pipeline (case {v+1})?", "They arise from reusing register names and can be removed by register renaming (only occur in out-of-order or multi-writeback pipelines)", ["They never occur in any CPU", "They only apply to memory", "They require cache flushing"], v, 6),
                choice("p_dh_sched", f"How can a compiler eliminate the 1-cycle load-use stall after `LW R1, 0(R2)` without changing hardware (variant {v+1})?", "Instruction scheduling: move an independent instruction between `LW` and the consumer", ["Insert `NOP` (still stalls 1 cycle!)", "Turn `LW` into `SW`", "Disable forwarding"], v, 4),
            ],
            [
                numeric("p_dh_trace_stalls", f"5-stage MIPS WITH full forwarding: `LW R1, 0(R2)`, `ADD R3, R1, R4`, `SUB R5, R3, R6`, `LW R7, 0(R5)`, `ADD R8, R7, R9`. How many total stall cycles occur (`1` after 1st `LW` + `1` after 2nd `LW`)?", 2, 8),
                select("p_dh_props", f"Which statements on data hazards & forwarding (set {v+1}) are true?", [("RAW is a true data dependency; WAR and WAW are anti/output name dependencies", True), ("`EX/MEM -> EX` forwarding resolves back-to-back ALU dependencies with 0 stall cycles", True), ("Forwarding eliminates ALL 1-cycle load-use stalls in a standard `IF-ID-EX-MEM-WB` pipeline", False), ("Register renaming eliminates WAR and WAW hazards in out-of-order CPUs", True)], v, 9),
                numeric("p_dh_cycles_seq", f"With full forwarding in a 5-stage pipeline on `LW R1,0(R2); ADD R3,R1,R4; LW R5,4(R2); ADD R6,R3,R5` followed by `{v}` independent ALU ops (`1` load-use stall per LW->ADD), compute total clock cycles (`5 + ({4+v} - 1) + 2`).", 10 + v, 10),
            ],
        )
    return (
        [
            choice("h_dh_types", f"Which dependency is a TRUE data dependency rather than a name dependency (case {v+1})?", "RAW (Read After Write)", ["WAR (Write After Read)", "WAW (Write After Write)", "RAR (Read After Read)"], v, 1),
            numeric("h_dh_alu_fwd", f"With full forwarding, how many stall cycles are needed between `ADD R1, R2, R3` and immediately following `OR R4, R1, R5`?", 0, 2),
            choice("h_dh_detect", f"Which pipeline unit checks `ID/EX.MemRead && (ID/EX.Rt == IF/ID.Rs || ID/EX.Rt == IF/ID.Rt)` to inject a bubble (variant {v+1})?", "Hazard detection unit (for load-use stalls)", ["Branch target buffer", "Page table walker", "Carry-lookahead unit"], v, 3),
        ],
        [
            numeric("h_dh_no_fwd_2", f"In a 5-stage pipeline WITHOUT forwarding (write-first/read-second WB-ID), `ADD R1, R2, R3` followed 1 instruction later by `NOP` then `SUB R4, R1, R5` needs how many additional stall cycles?", 1, 5),
            choice("h_dh_mem_fwd", f"Can a `LW` result in `MEM/WB` be forwarded directly to an immediately following `SW` data input (`MEM -> MEM` store forwarding, case {v+1})?", "Yes: `SW` only needs the value to store when it enters `MEM`, after `LW` already produced it in `MEM/WB`", ["No, requires 2 stalls", "Only via disk", "Only if registers match `R0`"], v, 6),
            numeric("h_dh_cpi_lu", f"Base `CPI = 1.0`. `{20+v*5}%` of instructions are loads, and `40%` of loads are immediately followed by a dependent consumer (`1`-cycle stall). What is the effective CPI?", round(1.0 + (0.20 + v * 0.05) * 0.40, 4), 4),
        ],
        [
            numeric("h_dh_tot_cyc", f"Execute `5` instructions in a 5-stage pipeline with forwarding where `{2 + v%2}` instructions have an immediate load-use dependency (`1` stall each). Total cycles (`5 + 4 + stalls`)?", 9 + (2 + v % 2), 8),
            select("h_dh_facts", f"Select true statements about data hazards and forwarding (variant {v+1}):", [("In an `EX/MEM` + `MEM/WB` forwarding mux, `EX/MEM` takes priority when BOTH stages write the same needed register (most recent writer wins)", True), ("`R0` (hardwired 0 in MIPS/RISC-V) must NEVER be forwarded (`RegWrite && Rd != 0`)", True), ("WAR hazards occur frequently in standard 5-stage in-order MIPS pipelines", False), ("Stalling inserts a bubble by zeroing control signals in `ID/EX` and freezing `PC` + `IF/ID`", True)], v, 9),
            numeric("h_dh_nofwd_tot", f"Without forwarding (`WB` write in first half of cycle, `ID` read in second half -> 2-cycle gap needed), run `ADD R1,R2,R3; ADD R4,R1,R5; ADD R6,R4,R7` (`2` stalls + `2` stalls = `4` stalls). Total cycles (`5 + 2 + 4`)?", 11, 10),
        ],
    )


def hardwired_control(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_hc_def", f"How does a hardwired control unit generate CPU control signals (case {v+1})?", "Combinational logic gates (PLA / finite-state decoders) mapping opcode, function bits, and step state directly to control lines", ["Microinstructions fetched from a control store ROM", "Software interpreter loop", "Disk microcode blocks"], v, 1),
                choice("p_hc_speed", f"Compared to microprogrammed control, hardwired control is typically (variant {v+1}):", "Faster in clock speed, less flexible to modify post-fabrication, and well-suited to RISC ISAs", ["Slower and more flexible", "Used only for CISC floating point", "Unable to control an ALU"], v, 2),
                numeric("p_hc_aluop", f"In classic MIPS 2-bit `ALUOp` + 6-bit `funct` two-level control: how many input bits feed the secondary `ALU Control` combinational logic (`2 + 6`)?", 8, 3),
            ],
            [
                choice("p_hc_2lvl", f"Why does MIPS use a two-level decoder (`Main Control` -> `ALUOp`, then `ALU Control`) instead of one giant decoder (case {v+1})?", "Keeps each combinational block small and fast (`opcode` only sets `ALUOp`, and `funct` only runs for R-type)", ["Forces multi-cycle execution", "Saves registers", "Required for cache hits"], v, 4),
                choice("p_hc_fsm", f"In a multi-cycle hardwired control unit, what replaces the single-cycle purely combinational control (variant {v+1})?", "A finite state machine (FSM) sequencing control assertions cycle-by-cycle", ["A control-store ROM holding microprograms", "An L2 cache", "A virtual page table"], v, 5),
                numeric("p_hc_minterms", f"If a hardwired control signal `RegWrite` is asserted for `{3}` of the `6` main opcode classes (`R-type`, `LW`, `ADDI`), how many opcode minterms OR together?", 3, 6),
            ],
            [
                choice("p_hc_risc", f"Why did RISC architectures (MIPS, RISC-V, ARM) adopt hardwired control over microprogrammed control (set {v+1})?", "Fixed-length, regular instructions decode with tiny fast combinational logic directly in 1 cycle per stage", ["RISC has hundreds of variable-length string instructions", "Hardwired control needs zero silicon gates", "Microcode cannot drive pipelines"], v, 8),
                select("p_hc_props", f"Which statements on hardwired control units (set {v+1}) are true?", [("Signals are generated directly by combinational gates (plus an FSM state register for multi-cycle designs)", True), ("Changing or fixing an instruction bug post-tapeout is difficult without redesigning logic gates", True), ("Hardwired control requires fetching microinstructions from a control ROM every cycle", False), ("In single-cycle MIPS, control signals depend purely on the 6-bit opcode (plus `funct` for ALU)", True)], v, 9),
                numeric("p_hc_signals", f"Single-cycle MIPS has `9` primary control bits (`RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, ALUOp1, ALUOp0`). For `SW` (`MemWrite=1, ALUSrc=1`, others `0`), how many of those 9 control bits are `1`?", 2, 10),
            ],
        )
    return (
        [
            choice("h_hc_hw", f"Which hardware elements implement a multi-cycle hardwired control unit (case {v+1})?", "State flip-flops (step counter/FSM) + combinational logic gates (AND/OR/PLA)", ["Control store ROM + micro-PC only", "DRAM + disk", "Stack pointer"], v, 1),
            choice("h_hc_adv", f"What is the chief advantage of hardwired control over microprogrammed control (variant {v+1})?", "Minimal propagation delay (highest speed) for regular instruction sets", ["Easy post-silicon bug patching", "Better for huge CISC micro-sequences", "Zero combinational gates"], v, 2),
            numeric("h_hc_op_bits", f"If a hardwired main decoder reads a `6`-bit opcode (`2^6` possible patterns), how many distinct opcode bit patterns exist?", 64, 3),
        ],
        [
            choice("h_hc_patch", f"Why is hardwired control rarely used by itself for complex x86 CISC string/system instructions (case {v+1})?", "Complex multi-step variable-length instructions yield huge, irregular combinational PLAs that are hard to verify or patch", ["Hardwired logic cannot add 32 bits", "CISC lacks registers", "Hardwired units cannot talk to memory"], v, 5),
            choice("h_hc_sig_lw", f"In single-cycle MIPS, for `LW`, which control bits among `RegWrite, MemRead, MemtoReg, ALUSrc, MemWrite, Branch` are `1` (variant {v+1})?", "`RegWrite, MemRead, MemtoReg, ALUSrc` (all 4 = 1)", ["`MemWrite, Branch`", "`RegWrite` only", "All 6"], v, 6),
            numeric("h_hc_fsm_bits", f"A multi-cycle hardwired CPU has `10` control states (`IF, ID, EX_mem, ...`). Minimum state flip-flops needed (`ceil(log2(10))`)?", 4, 4),
        ],
        [
            choice("h_hc_onehot", f"Using a ring-counter / one-hot step generator for a `5`-step hardwired multi-cycle controller uses `5` flip-flops instead of 3, in exchange for (case {v+1}):", "Simpler, faster next-state and output decoding gates (`1` state wire per step)", ["Slower clock", "More microinstructions", "Zero outputs"], v, 8),
            select("h_hc_facts", f"Select true statements about hardwired control (variant {v+1}):", [("Single-cycle hardwired control is purely combinational (driven by `IR` opcode/funct)", True), ("Multi-cycle hardwired control uses an FSM driven by opcode + current state + status flags", True), ("Hardwired control stores microcode routines inside an instruction cache", False), ("Control signal values are invariant across cycles within a single-cycle CPU instruction", True)], v, 9),
            numeric("h_hc_r_type_1s", f"Among the 9 single-cycle MIPS control lines `(RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, ALUOp1, ALUOp0)`, R-type sets `RegDst=1, RegWrite=1, ALUOp1=1` (others 0). How many bits are `1` (`3`)?", 3, 10),
        ],
    )


def microprogrammed_control(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_mc_store", f"Where are microinstructions stored in a microprogrammed control unit (case {v+1})?", "Control Store (fast internal ROM / writable microcode memory)", ["Main DRAM", "Instruction Cache only", "Register File"], v, 1),
                choice("p_mc_vs_hw", f"What is the key benefit of microprogrammed control over hardwired control (variant {v+1})?", "Flexibility and maintainability: complex CISC instructions can be updated or patched via microcode", ["Higher single-cycle raw speed", "Zero ROM needed", "Eliminates ALU"], v, 2),
                numeric("p_mc_horiz", f"A purely horizontal microinstruction assigns 1 bit directly per control line. For `{28+v*4}` distinct control signals (plus 0 encoding bits), how many control-field bits are needed?", 28 + v * 4, 3),
            ],
            [
                choice("p_mc_h_vs_v", f"How do horizontal and vertical microprogramming trade off width vs. decoding speed (case {v+1})?", "Horizontal uses wide unencoded control fields (fast, parallel, high ROM size); vertical encodes mutually exclusive fields (narrower ROM, needs decoder delay)", ["Vertical is wider and faster", "Horizontal uses binary encoding", "Both have identical bit widths"], v, 5),
                numeric("p_mc_vert_bits", f"In vertical microcoding, `{16}` mutually exclusive ALU/bus signals can be encoded into how many bits (`log2(16)`)?", 4, 4),
                choice("p_mc_seq", f"What register sequences microinstructions inside the control store (variant {v+1})?", "Microprogram Counter (`uPC` / Control Address Register `CAR`) + sequencer", ["User `PC` directly", "TLB", "Stack pointer"], v, 6),
            ],
            [
                numeric("p_mc_rom_size", f"A control store has `256` microinstructions, each `40 + {v*4}` bits wide (horizontal). Total ROM size in bits (`256 * width`)?", 256 * (40 + v * 4), 8),
                select("p_mc_props", f"Which statements on microprogrammed control (set {v+1}) are true?", [("Each machine instruction triggers a sequence of microinstructions (a microroutine) starting via dispatch ROM", True), ("Field-encoded (hybrid) microinstructions pack mutually exclusive control lines into small encoded subfields", True), ("Microprogrammed control is always faster than pure hardwired combinational logic", False), ("Writable control stores allow CPU vendors to patch errata via microcode updates", True)], v, 9),
                numeric("p_mc_encode", f"A `32`-signal control path is partitioned into 4 mutually exclusive groups of `{8}` signals each (each encoded in `3` bits, + 1 bit for `none` -> or `log2(8+1)=4` bits; exact `8` options including idle takes `3` bits each -> `4 * 3 = 12` bits!). How many bits if 4 groups each encode 8 mutually exclusive choices (`4 * 3`)?", 12, 10),
            ],
        )
    return (
        [
            choice("h_mc_car", f"Which register holds the address of the NEXT microinstruction in control memory (case {v+1})?", "Control Address Register (`CAR` / `uPC`)", ["Memory Data Register (`MDR`)", "Instruction Register (`IR`)", "Accumulator"], v, 1),
            choice("h_mc_cisc", f"Which ISA style historically relied heavily on microprogramming to execute complex multi-step instructions (variant {v+1})?", "CISC (e.g. x86, VAX, IBM System/360)", ["Pure single-cycle RISC", "Zero-register stack only", "DFA hardware"], v, 2),
            numeric("h_mc_enc", f"Encoding `31` mutually exclusive control signals + `1` no-op (`32` total choices) vertically takes how many bits?", 5, 3),
        ],
        [
            choice("h_mc_disp", f"After fetching a machine instruction into `IR`, how does the microsequencer jump to that opcode's microroutine (case {v+1})?", "Via a mapping / dispatch ROM (lookup table indexed by `IR.opcode`)", ["Sequential linear search through ROM", "Main memory page walk", "Random hash"], v, 5),
            numeric("h_mc_savings", f"Horizontal microinstruction takes `48` bits. Field-encoded vertical shrinks it to `18` bits across `{512}` words. How many bits of ROM are saved (`512 * (48 - 18)`)?", 512 * 30, 4),
            choice("h_mc_nano", f"What is 'nanoprogramming' (two-level microcode, variant {v+1})?", "Vertical microinstructions point to unique horizontal wide nanoinstructions in a smaller nano-ROM to avoid storing duplicate wide control vectors", ["Executing code on a 1nm chip", "Removing the control store", "Hardwiring only 1 instruction"], v, 6),
        ],
        [
            numeric("h_mc_field_enc", f"A `1024`-word control store uses 3 encoded fields (`7` signals + no-op = `3` bits, `15` signals + no-op = `4` bits, `3` signals + no-op = `2` bits) plus `10`-bit `next_uPC` + `2`-bit branch condition. Total microinstruction width (`3+4+2+10+2`)?", 21, 8),
            select("h_mc_facts", f"Select true statements about microprogrammed control (variant {v+1}):", [("Horizontal microcode has minimal decoding latency and maximal parallelism per cycle", True), ("Vertical microcode shrinks control memory width at the expense of decoder gate delay and fewer simultaneous ops", True), ("Microprograms cannot implement conditional branching inside a microroutine", False), ("Modern x86 CPUs often blend hardwired decode for simple ops with a microcode ROM for complex/rare ops", True)], v, 9),
            numeric("h_mc_u_time", f"A microroutine runs `Fetch` (`2` micro-ops), `Decode/Dispatch` (`1`), and `Execute` (`{3+v}` micro-ops) at `1` cycle per micro-op. Total clock cycles for the instruction?", 6 + v, 10),
        ],
    )


def mips_arithmetic_memory(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ma_ls", f"In MIPS load/store architecture, which instructions are permitted to access main memory directly (case {v+1})?", "Only Load (`LW, LB, ...`) and Store (`SW, SB, ...`) instructions", ["`ADD` and `SUB` directly on memory", "Every instruction", "Only branches"], v, 1),
                numeric("p_ma_off", f"In `LW $t0, {12 + v*4}($s0)`, if `$s0 = 0x1000` (4096 decimal), what decimal byte address is loaded?", 4096 + 12 + v * 4, 2),
                choice("p_ma_zero", f"What is always the value read from MIPS register `$zero` (`$0`, variant {v+1})?", "0 (hardwired zero; writes to `$0` are ignored)", ["1", "Last ALU result", "Return address"], v, 3),
            ],
            [
                numeric("p_ma_idx", f"Base address of `int A[10]` (4 bytes/int) is in `$s1 = 2000`. What byte offset `k` in `LW $t0, k($s1)` accesses `A[{4+v}]`?", 4 * (4 + v), 4),
                choice("p_ma_addi_ovf", f"How do MIPS `ADD`/`ADDI` differ from `ADDU`/`ADDIU` (case {v+1})?", "`ADD`/`ADDI` trap on signed overflow; `ADDU`/`ADDIU` ignore overflow (note `ADDIU` still sign-extends its immediate!)", ["`ADDIU` zero-extends immediate", "`ADDU` only works on `$0`", "`ADD` skips carry"], v, 6),
                numeric("p_ma_trace", f"Trace: `ADDI $t0, $0, {5+v}`; `ADDI $t1, $t0, 4`; `SUB $t2, $t1, $t0`; `SLL $t2, $t2, 2`. What decimal value is in `$t2`?", 4 * 4, 5),
            ],
            [
                numeric("p_ma_mem_trace", f"Memory word `M[1000] = {10+v}`, `M[1004] = 25`. `$s0 = 1000`. Run `LW $t0, 0($s0); ADDI $t0, $t0, 6; SW $t0, 4($s0); LW $t1, 4($s0)`. What is `$t1`?", 16 + v, 8),
                select("p_ma_props", f"Which statements on MIPS arithmetic & memory ops (set {v+1}) are true?", [("MIPS has 32 general-purpose 32-bit registers (`$0..$31`)", True), ("`LW`/`SW` require 4-byte aligned addresses (`addr % 4 == 0`) in strict MIPS", True), ("`ADD $t0, $t1, 4($t2)` is a valid single MIPS instruction", False), ("`ADDIU` sign-extends the 16-bit immediate to 32 bits before unsigned modular addition", True)], v, 9),
                numeric("p_ma_endian", f"On Big-Endian MIPS, 32-bit word `0x12345678` sits at `0x2000`. What decimal value does `LBU $t0, 0($s0)` (`$s0=0x2000`) load (`0x12`)?", 0x12, 10),
            ],
        )
    return (
        [
            numeric("h_ma_arr4", f"In `int A[]` (`4`-byte words) starting at `$s3 = 4000`, `A[{3+v}]` is located at what decimal address?", 4000 + 4 * (3 + v), 1),
            choice("h_ma_sw_order", f"In `SW $t0, 8($s1)`, which register holds the data WRITTEN to memory and which holds the base address (case {v+1})?", "`$t0` holds data to write; `$s1` holds base address", ["`$s1` data, `$t0` address", "Both hold addresses", "`$0` holds base"], v, 2),
            choice("h_ma_3op", f"How many register/immediate operands does standard MIPS `ADD rd, rs, rt` use (variant {v+1})?", "3 operands (two source, one destination)", ["2 operands", "1 accumulator", "4 operands"], v, 3),
        ],
        [
            numeric("h_ma_trace2", f"Run `ADDI $t0, $0, {6+v}`; `SLL $t1, $t0, 1`; `ADD $t2, $t1, $t0`. What is `$t2` (`3 * (6+v)`)?", 3 * (6 + v), 4),
            choice("h_ma_lb_lbu", f"How does `LB` differ from `LBU` when loading byte `0xF0` into a 32-bit register (case {v+1})?", "`LB` sign-extends to `0xFFFFFFF0`; `LBU` zero-extends to `0x000000F0`", ["`LBU` sign-extends", "Both zero-extend", "`LB` loads 4 bytes"], v, 5),
            choice("h_ma_lui", f"Why does MIPS pair `LUI` (Load Upper Immediate) with `ORI` to load a full 32-bit constant (variant {v+1})?", "A 32-bit I-type instruction only fits a 16-bit immediate field, so 32-bit constants take two instructions", ["Because `ADDI` cannot add positive numbers", "Because `$t0` is 16 bits", "For cache alignment"], v, 6),
        ],
        [
            numeric("h_ma_slt", f"Run `ADDI $t0, $0, -5`; `ADDI $t1, $0, 2`; `SLT $t2, $t0, $t1`; `SLTU $t3, $t0, $t1`. Compute `$t2 * 10 + $t3` (`-5 < 2` signed is 1; `0xFFFFFFFB < 2` unsigned is 0!).", 10, 9),
            select("h_ma_facts", f"Select true statements about MIPS arithmetic & memory instructions (variant {v+1}):", [("Register-to-register ALU instructions avoid slow memory traffic (load-store design)", True), ("`SUB $t0, $t1, $t1` always sets `$t0` to `0` (and traps never fire)", True), ("`ADDI` zero-extends its 16-bit immediate", False), ("Using `$s0..$s7` for values surviving across procedure calls relies on callee-saved convention", True)], v, 8),
            numeric("h_ma_sw_lw", f"Run `ADDI $t0, $0, {20+v}`; `SW $t0, 0($sp)`; `ADDI $t0, $0, 99`; `LW $t1, 0($sp)`; `SUB $t2, $t1, $t0`. What is `$t2`?", (20 + v) - 99, 10),
        ],
    )


def mips_branches_procedures(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_mbp_jal", f"What does `JAL proc` do in MIPS beyond jumping to `proc` (case {v+1})?", "Saves return address `PC + 4` into `$ra` (`$31`)", ["Pushes all 32 registers to stack", "Clears `$sp`", "Zeroes `$v0`"], v, 1),
                choice("p_mbp_jr", f"Which instruction returns from a MIPS procedure back to its caller (variant {v+1})?", "`JR $ra`", ["`RET`", "`J $ra`", "`JAL $0`"], v, 2),
                numeric("p_mbp_sp", f"In MIPS, the stack grows toward LOWER addresses. To allocate space for `{3+v}` 4-byte words on the stack, `$sp` changes by `ADDI $sp, $sp, ?` (enter negative byte delta!).", -4 * (3 + v), 3),
            ],
            [
                choice("p_mbp_save", f"Which registers are callee-saved in MIPS calling convention (preserved across `JAL` by the callee if modified, case {v+1})?", "`$s0..$s7` (and `$sp`, `$ra` if calling nested)", ["`$t0..$t9`", "`$a0..$a3`", "`$v0..$v1`"], v, 4),
                choice("p_mbp_rel", f"How is the branch target address computed for I-type `BEQ` with 16-bit signed `imm` (variant {v+1})?", "`(PC + 4) + (SignExt(imm) << 2)` (word-relative to `PC + 4`)", ["`PC + imm` in bytes", "`SignExt(imm)` absolute", "`PC * 4 + imm`"], v, 6),
                numeric("p_mbp_loop", f"Loop: `$t0 = {4+v}, $s0 = 0`. `L: ADD $s0, $s0, $t0; ADDI $t0, $t0, -1; BNE $t0, $0, L`. Final `$s0`?", (4 + v) * (5 + v) // 2, 5),
            ],
            [
                numeric("p_mbp_offset", f"`BEQ $t0, $t1, Target` sits at `0x4000`, and `Target` sits at `0x4020`. Remember branch uses `(PC + 4) + offset*4`. What signed `imm` goes into the `BEQ` instruction (`(0x4020 - 0x4004) / 4`)?", 7, 8),
                select("p_mbp_props", f"Which statements on MIPS branches & procedures (set {v+1}) are true?", [("`JAL` writes `PC + 4` into `$ra` (or `PC + 8` if branch delay slot convention)", True), ("A non-leaf procedure that executes `JAL` must save and restore its own `$ra` on the stack", True), ("`BNE` can jump anywhere in the entire 32-bit address space via 16-bit offset", False), ("Up to 4 arguments pass in `$a0..$a3`, and return values pass in `$v0..$v1`", True)], v, 9),
                numeric("p_mbp_rec_sp", f"A recursive function `f(n)` pushes `$ra` and `$a0` (`8` bytes) per call when `n > 0`, returning at `n == 0` without pushing. Peak stack bytes allocated for `f({4+v})`?", 8 * (4 + v), 10),
            ],
        )
    return (
        [
            choice("h_mbp_dir", f"In MIPS, does pushing onto the stack increase or decrease `$sp` (case {v+1})?", "Decreases `$sp` (stack grows downward toward lower addresses)", ["Increases `$sp`", "Leaves `$sp` fixed", "Doubles `$sp`"], v, 1),
            choice("h_mbp_caller", f"Which temporary registers are caller-saved (callee may freely overwrite without restoring, variant {v+1})?", "`$t0..$t9`", ["`$s0..$s7`", "`$sp`", "`$gp`"], v, 2),
            numeric("h_mbp_words", f"`ADDI $sp, $sp, -{4*(2+v)}` reserves space for how many 32-bit words?", 2 + v, 3),
        ],
        [
            numeric("h_mbp_btarget", f"`BEQ` sits at `0x1000` with `imm = 5` (word offset relative to `PC + 4`). In decimal (`0x1000 = 4096`), what is the target byte address (`4096 + 4 + 5*4`)?", 4120, 5),
            choice("h_mbp_leaf", f"When does a leaf procedure NOT need to save `$ra` onto the stack (case {v+1})?", "When it never calls any other procedure (`JAL`) and doesn't overwrite `$ra`", ["Never — all functions must save `$ra`", "Only when it has > 4 arguments", "Only if `$s0` is unused"], v, 4),
            choice("h_mbp_far", f"If a conditional branch target is farther away than `+/- 128 KB` (`+/- 2^15` words), how does the assembler handle it (variant {v+1})?", "Invert the branch over an unconditional `J` (or `JR`) jump", ["Use a 32-bit `BEQ` format", "Crash", "Shift PC left by 4"], v, 6),
        ],
        [
            numeric("h_mbp_back_off", f"`BNE` sits at `0x401C` (`16412`) jumping back to `0x4004` (`16388`). With base `PC + 4 = 0x4020`, what signed 16-bit `imm` (`(target - (PC+4))/4`) is encoded?", -7, 8),
            select("h_mbp_facts", f"Select true statements about MIPS branches & procedures (variant {v+1}):", [("Multiplying the 16-bit `BEQ` offset by 4 leverages 4-byte instruction alignment to quadruple branch range", True), ("`JALR $t0` enables calling function pointers (`$ra = PC + 4`, `PC = $t0`)", True), ("Callee is required to save `$t0..$t9` before using them", False), ("Before returning, the callee must restore `$sp` to its entry value", True)], v, 9),
            numeric("h_mbp_fact_trace", f"Recursive `fact(n)` checks `n < 1`; if `n={3+v}`, how many times does `JAL fact` execute (excluding initial call from `main`)?", 3 + v, 10),
        ],
    )


def mips_instruction_formats(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                numeric("p_mf_len", f"How many bits wide is EVERY standard MIPS instruction (`R`, `I`, and `J`, case {v+1})?", 32, 1),
                choice("p_mf_3types", f"What are the three MIPS instruction formats (variant {v+1})?", "R-type (register), I-type (immediate), J-type (jump)", ["A-type, B-type, C-type", "1-byte, 2-byte, 4-byte", "Stack, Heap, Register"], v, 2),
                numeric("p_mf_op", f"How many bits wide is the `opcode` field in ALL three MIPS formats?", 6, 3),
            ],
            [
                numeric("p_mf_r_bits", f"In MIPS R-type `[opcode(6) | rs(5) | rt(5) | rd(5) | shamt(5) | funct(6)]`, why are register fields `5` bits wide (for `2^k = 32` registers)? Enter `5` (`+ 0`).", 5, 4),
                choice("p_mf_i_fmt", f"Which instructions use MIPS I-type format `[op(6)|rs(5)|rt(5)|imm(16)]` (case {v+1})?", "`LW`, `SW`, `ADDI`, and `BEQ`", ["`ADD`, `SUB`, `SLT`", "`J`, `JAL`", "`JR` only"], v, 5),
                numeric("p_mf_j_target", f"A MIPS-like 32-bit ISA jump instruction has `[{4+v}-bit opcode | {28-v}-bit word target]` (shifted left 2 bits for a `{30-v}`-bit byte offset). How many high bits come from `PC + 4` (`32 - ({28-v} + 2)`)?", 2 + v, 6),
            ],
            [
                numeric("p_mf_j_addr", f"A MIPS `J` instruction has upper 4 bits of `PC+4` equal to `0x0` and 26-bit word target field `{100+v}`. What is its byte target address in decimal (`4 * target_field`)?", 4 * (100 + v), 8),
                select("p_mf_props", f"Which statements on MIPS formats (set {v+1}) are true?", [("All R-type instructions share `opcode = 0` and distinguish operations via the 6-bit `funct` field", True), ("`shamt` (5 bits) encodes shift amounts `0..31` for `SLL`/`SRL`", True), ("I-type encodes 3 distinct register numbers plus a 16-bit immediate", False), ("Fixed 32-bit width makes `PC += 4` and instruction decode trivial compared to variable-length x86", True)], v, 9),
                numeric("p_mf_r_hex", f"In a MIPS R-type instruction (`op=0`), compute the packed 10-bit register value `(rs << 5) | rt` for `rs={2+v}` and `rt={5+v}`.", ((2 + v) << 5) + (5 + v), 10),
            ],
        )
    return (
        [
            choice("h_mf_r_op", f"What is the 6-bit `opcode` field value for ALL standard MIPS R-type arithmetic/logic instructions (case {v+1})?", "0 (`000000`)", ["1", "35", "63"], v, 1),
            numeric("h_mf_imm_bits", f"How many bits wide is the immediate field in a MIPS I-type instruction?", 16, 2),
            choice("h_mf_j_op", f"Which MIPS format allocates `26` bits to the target address field (variant {v+1})?", "J-type", ["R-type", "I-type", "F-type"], v, 3),
        ],
        [
            choice("h_mf_jr", f"Which format does `JR $ra` use in MIPS (note it uses `rs` and `funct=8`, case {v+1})?", "R-type", ["J-type", "I-type", "Special 64-bit"], v, 5),
            numeric("h_mf_max_reg", f"If a future MIPS variant expanded register count from 32 to `64` while keeping 3 register fields in R-type, how many extra bits (`3 * (6 - 5)`) would the 3 register fields need?", 3, 4),
            choice("h_mf_design", f"Why does MIPS keep `rs` and `rt` in the exact same bit positions (`[25:21]` and `[20:16]`) in both R-type and I-type (variant {v+1})?", "Hardware can read the register file during Decode before knowing whether the opcode is R-type or I-type", ["To compress instructions to 16 bits", "Because `funct` is in I-type too", "For floating-point rounding"], v, 6),
        ],
        [
            numeric("h_mf_range_i", f"What is the maximum positive signed 16-bit immediate in MIPS `ADDI` (`2^{15} - 1`)?", 32767, 8),
            select("h_mf_facts", f"Select true statements about MIPS instruction formats (variant {v+1}):", [("Regularity of `opcode` at bits `[31:26]` simplifies instruction decoding", True), ("`J` and `JAL` cannot jump across a `256 MB` (`2^28`-byte) segment boundary directly", True), ("`LW` uses R-type format", False), ("In I-type, `rt` serves as destination for `LW`/`ADDI` and source for `SW`/`BEQ`", True)], v, 9),
            numeric("h_mf_i_enc", f"In `ADDI $t0($8), $s0($16), {5+v}`, what are `(rs + rt + imm)` (`16 + 8 + 5 + v`)?", 29 + v, 10),
        ],
    )


def multi_cycle_datapath(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_mc_diff", f"How does a multi-cycle MIPS datapath cut hardware cost compared to a single-cycle datapath (case {v+1})?", "Shares a single unified Memory and single ALU across multiple clock cycles using intermediate pipeline/state registers (`IR, MDR, A, B, ALUOut`)", ["Uses 5 separate ALUs", "Eliminates clock", "Removes registers"], v, 1),
                numeric("p_mc_steps", f"In classic 5-step multi-cycle MIPS (`IF=1, ID=1, EX=1, MEM=1, WB=1`), how many clock cycles does `LW` take (all 5 steps)?", 5, 2),
                numeric("p_mc_beq", f"In classic multi-cycle MIPS (`BEQ` takes `3` cycles: `IF, ID, EX`), how many clock cycles do `{2+v}` sequential `BEQ` instructions take?", 3 * (2 + v), 3),
            ],
            [
                choice("p_mc_clk", f"Why can a multi-cycle CPU run at a much higher clock frequency than single-cycle CPU (case {v+1})?", "Clock period only needs to fit the single slowest functional step (`~1` memory or ALU step) rather than the sum of all 5 steps for `LW`", ["Multi-cycle instructions do less total work", "Multi-cycle uses no memory", "Registers become combinatorial"], v, 4),
                numeric("p_mc_cpi", f"Multi-cycle CPI: `50%` R-type (`4` cycles), `20%` LW (`5`), `10%` SW (`4`), `20%` Branch/Jump (`3`). Compute average CPI (`0.5*4 + 0.2*5 + 0.1*4 + 0.2*3`)!", 4.0, 5),
                choice("p_mc_regs", f"Why must `IR`, `MDR`, `A`, `B`, and `ALUOut` exist as clocked registers in multi-cycle MIPS (variant {v+1})?", "To hold intermediate results across clock cycle boundaries within one instruction", ["To enlarge the ISA to 64 registers", "To cache disk blocks", "For branch prediction only"], v, 6),
            ],
            [
                numeric("p_mc_exec_t", f"Workload of `100` instructions (`40%` 4-cyc, `30%` 5-cyc, `30%` 3-cyc) on a `{2}` GHz (`0.5` ns/cyc) multi-cycle CPU: total time in ns (`total_cycles * 0.5`)?", int((0.4 * 4 + 0.3 * 5 + 0.3 * 3) * 100 * 0.5), 8),
                select("p_mc_props", f"Which statements on multi-cycle datapaths (set {v+1}) are true?", [("Instructions take variable numbers of clock cycles (e.g. `J`=3, `R-type`=4, `LW`=5)", True), ("One shared memory serves both instruction fetch (via `PC`) and data read/write (via `ALUOut`) controlled by `IorD` mux", True), ("Multi-cycle CPUs achieve `CPI = 1.0` on all programs", False), ("Computing `PC + 4` and branch target `PC + 4 + offset<<2` speculatively during `IF` and `ID` uses the shared ALU while idle", True)], v, 9),
                numeric("p_mc_vs_sc", f"Single-cycle CPU has clock period `{10 + v * 2}` ns (`CPI = 1`). Multi-cycle CPU has clock `{2}` ns (`CPI = 4.0`). How many ns faster per instruction on average is the multi-cycle CPU?", (10 + v * 2) - 8, 10),
            ],
        )
    return (
        [
            numeric("h_mc_r_cyc", f"In standard multi-cycle MIPS (`IF, ID, EX, WB`), how many clock cycles does an R-type `ADD` take?", 4, 1),
            choice("h_mc_shared", f"Which single-cycle duplicate units are merged into ONE shared unit in multi-cycle MIPS (case {v+1})?", "Instruction + Data Memories -> 1 unified Memory; PC+4 adder + Branch adder + ALU -> 1 ALU", ["Register file merged into RAM", "All 32 registers merged into AC", "PC merged into IR"], v, 2),
            numeric("h_mc_sw_cyc", f"In classic multi-cycle MIPS (`SW` takes `4` cycles: `IF, ID, EX, MEM`), how many clock cycles do `{2+v}` sequential `SW` instructions take?", 4 * (2 + v), 3),
        ],
        [
            choice("h_mc_iord", f"What does the `IorD` multiplexor select in multi-cycle MIPS (variant {v+1})?", "Whether the unified memory address comes from `PC` (instruction fetch) or `ALUOut` (load/store data address)", ["Whether `IR` writes `$rt` or `$rd`", "Whether clock runs fast or slow", "Interrupt vector"], v, 4),
            numeric("h_mc_avg_cpi", f"Mix: `60%` 4-cycle ops, `25%` 5-cycle ops, `15%` 3-cycle ops (`+ 0`). Compute average CPI (`0.6*4 + 0.25*5 + 0.15*3`)?", 4.1, 5),
            choice("h_mc_ir_en", f"Why does `IR` need an explicit `IRWrite` write-enable signal in multi-cycle MIPS unlike `A`, `B`, `MDR`, and `ALUOut` (case {v+1})?", "`IR` must hold the fetched instruction constant through cycles 2–5 while memory is later read for data (`LW`)", ["`IR` is 64 bits wide", "`IR` is read-only", "`IR` shifts every cycle"], v, 6),
        ],
        [
            numeric("h_mc_time_tot", f"Execute `{100+v*20}` instructions (`avg CPI = 4.0`) at `2.5` ns clock period. Total execution time in ns?", (100 + v * 20) * 4 * 2.5, 8),
            select("h_mc_facts", f"Select true statements about multi-cycle datapaths (variant {v+1}):", [("Control requires an FSM (or microsequencer) because control signals vary across cycles of one instruction", True), ("`LW` is the longest 5-cycle instruction, while `J` and `BEQ` finish in 3 cycles", True), ("Multi-cycle MIPS overlaps multiple instructions in parallel like a pipeline", False), ("`PCWriteCond` combined with `Zero` enables conditional branch update of `PC`", True)], v, 9),
            numeric("h_mc_mux_alu", f"During `ID`, `ALUOut` precomputes `PC + 4 + (SignExt(imm)<<2)` by setting `ALUSrcA = 0` (`PC`) and `ALUSrcB = 3` (`imm<<2`). How many input choices (`PC, A` -> 2; `B, 4, imm, imm<<2` -> 4) are on `ALUSrcB` (`4`)?", 4, 10),
        ],
    )


def performance_metrics(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_pm_iron", f"What is the CPU Execution Time ('Iron Law') formula (case {v+1})?", "`Instruction_Count * CPI * Clock_Cycle_Time` (or `/ Clock_Rate`)", ["`Clock_Rate / CPI`", "`Instruction_Count / Clock_Rate`", "`CPI + Clock_Cycle_Time`"], v, 1),
                numeric("p_pm_time", f"A program runs `2 x 10^9` instructions with `CPI = 1.5` on a `3` GHz (`3 x 10^9` Hz) CPU. Execution time in seconds?", 1.0, 2),
                numeric("p_pm_cpi", f"Execution time is `10` s on a `{2+v}` GHz CPU (`{(2+v)*10} x 10^9` cycles) for `10 x 10^9` instructions. What is the CPI?", float(2 + v), 3),
            ],
            [
                numeric("p_pm_amdahl", f"By Amdahl's Law, if `{75 if v%2 else 80}%` of execution time is sped up by `{3 if v%2 else 4}x`, what is the overall speedup?", 2.5 if v % 2 == 0 else 2.0, 5),
                numeric("p_pm_mips", f"A `{2+v}` GHz (`(2+v)*1000` MHz) processor achieves `CPI = 2.0`. What is its MIPS (`Millions of Instructions Per Second` = `Clock_MHz / CPI`)?", (2 + v) * 500, 4),
                choice("p_pm_trap", f"Why can higher MIPS alone be a misleading performance metric across two different ISAs (case {v+1})?", "Different ISAs execute different instruction counts for the exact same task (e.g. RISC vs CISC)", ["MIPS cannot measure clock frequency", "Higher CPI gives higher MIPS", "MIPS ignores memory entirely"], v, 6),
            ],
            [
                numeric("p_pm_amdahl_lim", f"If `60%` of a program is infinitely sped up (`S -> inf`) while `40%` stays sequential (`+ 0`), what is the theoretical maximum speedup (`1 / 0.4`)?", 2.5, 8),
                select("p_pm_props", f"Which statements on CPU performance metrics (set {v+1}) are true?", [("Speedup of X over Y is `ExecTime_Y / ExecTime_X`", True), ("Reducing `CPI` by 20% while keeping `IC` and clock rate fixed improves performance by 25% (`1 / 0.8 = 1.25`)", True), ("Doubling clock frequency always doubles execution speedup regardless of memory stalls", False), ("Geometric mean is appropriate for averaging normalized execution-time ratios across benchmarks (SPEC)", True)], v, 9),
                numeric("p_pm_mix_cpi", f"CPU A: `IC=100`, `CPI=2.0`, clock `1` ns. Compiler B cuts `IC` by `20%` (`80`), changes `CPI` to `{round(2.0 + v*0.2, 1)}`, clock unchanged. Speedup `Time_A / Time_B` rounded to 4 decimals?", round(200 / (80 * (2.0 + v * 0.2)), 4), 10),
            ],
        )
    return (
        [
            numeric("h_pm_cycles", f"A program executes `{400+v*50}` million instructions with `CPI = 1.5`. How many millions of clock cycles does it take?", (400 + v * 50) * 1.5, 1),
            choice("h_pm_speedup", f"If Machine A runs a benchmark in `10` s and Machine B runs it in `15` s (case {v+1}), how many times faster is A than B?", "1.5x faster", ["0.67x faster", "5x faster", "2.5x faster"], v, 2),
            numeric("h_pm_clk_ns", f"What is the clock period in nanoseconds of a `2.5` GHz processor (`1 / 2.5`)?", 0.4, 3),
        ],
        [
            numeric("h_pm_amd", f"By Amdahl's Law, if `{60 if v%2 else 75}%` of execution time is accelerated by `{6 if v%2 else 5}x`, compute overall speedup.", 2.5 if v % 2 == 0 else 2.0, 5),
            choice("h_pm_bench", f"When comparing two machines across a suite of benchmarks, why is arithmetic mean of raw execution times valid while arithmetic mean of speedups is flawed (variant {v+1})?", "Raw times sum proportionally to total workload time; averaging speedups depends arbitrarily on which baseline machine is normalized to", ["Speedups cannot be added", "Arithmetic mean is always 0", "Execution time is dimensionless"], v, 6),
            numeric("h_pm_weighted_cpi", f"`50%` ALU (1 cyc), `30%` Mem (3 cyc), `20%` Branch (2 cyc): compute weighted CPI.", 0.5 * 1 + 0.3 * 3 + 0.2 * 2, 4),
        ],
        [
            numeric("h_pm_cmp_two", f"P1 runs at `{3+v}` GHz with `CPI = 1.2`; P2 runs at `4` GHz with `CPI = 2.0` (equal instruction counts). Compute throughput ratio `Perf(P1) / Perf(P2)`.", round(((3 + v) / 1.2) / (4 / 2.0), 4), 8),
            select("h_pm_facts", f"Select true statements about performance metrics & Amdahl's Law (variant {v+1}):", [("Performance is `1 / Execution_Time`", True), ("Amdahl's Law shows that optimizing a small fraction yields tiny global speedup even with infinite local acceleration", True), ("Reducing instruction count always reduces execution time even if CPI triples", False), ("Weighted CPI = `sum (IC_i / IC_total) * CPI_i`", True)], v, 9),
            numeric("h_pm_solve_s", f"To achieve an overall `2.0x` speedup when only `60%` of the execution time can be enhanced (`0.4 + 0.6/S = 0.5`), what enhancement factor `S` is needed (`0.6 / 0.1`)?", 6, 10),
        ],
    )


def pipeline_basics(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    k = 5 + (v % 3)
    if split == "practice":
        return (
            [
                choice("p_pb_goal", f"Does pipelining reduce the latency of a SINGLE instruction or increase instruction throughput (case {v+1})?", "Increases instruction throughput (latency per single instruction stays same or increases slightly due to latch overhead)", ["Reduces single-instruction latency to `1/k`", "Reduces both by `k`", "Reduces clock frequency"], v, 1),
                numeric("p_pb_ideal", f"In an ideal `{k}`-stage pipeline (no hazards, uniform stage time), how many cycles does it take to complete `100` instructions (`k + 100 - 1`)?", k + 99, 2),
                numeric("p_pb_speedup_lim", f"What is the theoretical maximum speedup of a balanced `{k}`-stage pipeline over an unpipelined CPU (`N -> inf`, ignoring latch overhead)?", k, 3),
            ],
            [
                numeric("p_pb_clk", f"An unpipelined CPU has 5 combinational phases taking `[200, 150, 250, 300, 100]` ps (`total = 1000` ps). Split into a 5-stage pipeline with `20` ps register setup/overhead per stage. What is the new pipeline clock period in ps (`max(stages) + 20`)?", 320, 5),
                choice("p_pb_reg", f"What sits between adjacent pipeline stages (`IF/ID, ID/EX, ...`) to isolate signals per cycle (case {v+1})?", "Pipeline latches / registers", ["L2 cache lines", "Branch predictors", "ROM microcode"], v, 4),
                numeric("p_pb_5st", f"How many cycles does a `5`-stage pipeline take to complete `{10+v}` hazard-free instructions (`5 + N - 1`)?", 14 + v, 6),
            ],
            [
                numeric("p_pb_exact_sp", f"Unpipelined latency = `5 * 10 = 50` ns (`1` inst/50 ns). A 5-stage balanced pipeline with `2` ns latch overhead per stage has clock period `12` ns. For `N -> inf`, what is `Speedup = 50 / 12` rounded to 4 decimals?", round(50 / 12, 4), 8),
                select("p_pb_props", f"Which statements on pipeline basics (set {v+1}) are true?", [("Pipeline clock period is bounded below by the slowest stage plus pipeline register delay", True), ("Balanced stage latencies maximize pipeline throughput and minimize wasted idle stage slack", True), ("Adding pipeline registers eliminates the need for instruction fetch", False), ("Ideally one instruction finishes every clock cycle once the pipeline is full (`CPI -> 1`)", True)], v, 9),
                numeric("p_pb_fill", f"In a `6`-stage pipeline executing `{12+v}` independent instructions, compute `speedup = (unpipelined_cycles) / (pipelined_cycles)` if unpipelined takes `6` cycles/inst (`6*N / (6 + N - 1)`), rounded to 4 decimals.", round(6 * (12 + v) / (17 + v), 4), 10),
            ],
        )
    return (
        [
            numeric("h_pb_stages", f"How many stages are in the classic RISC pipeline (`IF, ID, EX, MEM, WB`, case {v+1})?", 5, 1),
            numeric("h_pb_cyc", f"A `4`-stage hazard-free pipeline completes `{8+v}` instructions in how many cycles (`4 + N - 1`)?", 11 + v, 2),
            choice("h_pb_unbal", f"If stage delays are `100, 200, 400, 150` ps (ignoring latch delay), what limits the pipelined clock period (variant {v+1})?", "400 ps (the slowest stage)", ["100 ps", "212.5 ps (average)", "850 ps"], v, 3),
        ],
        [
            numeric("h_pb_lat_inc", f"Unpipelined total combinational delay is `800` ps. Splitting evenly into `4` stages with `30` ps pipeline latch overhead gives single-instruction latency `4 * (200 + 30)` = ? ps.", 920, 5),
            choice("h_pb_fill_drain", f"In `Time(N insts) = (k + N - 1) * T_clk`, what does the `(k - 1)` term represent (case {v+1})?", "Pipeline fill / drain overhead before steady-state 1-inst/cycle output begins", ["Branch mispredictions", "Cache misses", "ALU carry ripple"], v, 4),
            numeric("h_pb_cpi_stall", f"If `CPI_ideal = 1` and hazards add `{round(0.25*(v+1), 2)}` stall cycles per instruction, what is the actual speedup of a `5`-stage pipeline over unpipelined (`5 / (1 + stalls)`) assuming equal clock cycles?", round(5.0 / (1.0 + 0.25 * (v + 1)), 4), 6),
        ],
        [
            numeric("h_pb_1000", f"Unpipelined takes `5` ns (`1` inst). 5-stage pipeline has stage times `[1.0, 0.8, 1.2, 1.1, 0.9]` ns + `0.3` ns latch overhead (`T_clk = 1.5` ns). Actual speedup for very large `N` (`5.0 / 1.5`) rounded to 4 decimals?", round(5.0 / 1.5, 4), 8),
            select("h_pb_facts", f"Select true statements about instruction pipelining (variant {v+1}):", [("Structural, data, and control hazards prevent achieving ideal `CPI = 1` without hardware/compiler support", True), ("Single-instruction latency increases slightly under pipelining because of stage balancing and latch overhead", True), ("Pipelining makes each individual instruction travel through stages faster", False), ("Pipeline registers store both data values and control signals belonging to the instruction in that stage", True)], v, 9),
            numeric("h_pb_speedup_n", f"For a `{k}`-stage pipeline running `N = {k}` instructions (short burst!), what is the actual speedup `k*N / (k + N - 1)` rounded to 4 decimals?", round((k * k) / (2 * k - 1), 4), 10),
        ],
    )


def risc_vs_cisc(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_rc_arch", f"Which design philosophy characterizes RISC (`MIPS, RISC-V, ARM`, case {v+1})?", "Fixed-length instructions, load-store memory access, many registers, hardwired control", ["Variable-length memory-to-memory ops, microcode ROM", "Zero registers, stack only", "Single instruction `SUBLEQ`"], v, 1),
                choice("p_rc_mem", f"In a load-store (RISC) ISA, can `ADD` take a memory address directly as an operand (variant {v+1})?", "No: operands must first be loaded into registers via `LW`/`LD`", ["Yes, memory-to-memory is standard", "Yes, up to 3 memory operands", "Only for constants"], v, 2),
                numeric("p_rc_regs", f"How many general-purpose integer registers do classic RISC ISAs like MIPS and RISC-V RV32I provide (vs 8 in early 32-bit x86)?", 32, 3),
            ],
            [
                choice("p_rc_trade", f"Comparing RISC vs. CISC on the Iron Law `Time = IC * CPI * T_clk` (case {v+1}):", "CISC aims for smaller `IC` (dense complex instructions); RISC aims for smaller `CPI` (~1 via simple pipelining) and faster `T_clk`", ["RISC minimizes `IC` while CISC minimizes `CPI`", "Both minimize `IC` equally", "CISC forbids caches"], v, 4),
                choice("p_rc_modern", f"How do modern high-performance x86 (CISC) processors achieve RISC-like pipelined throughput internally (variant {v+1})?", "Hardware decoders translate complex variable-length x86 instructions into fixed internal RISC-like micro-ops (`uops`)", ["They eliminate caches", "They run single-cycle unpipelined", "They drop virtual memory"], v, 5),
                numeric("p_rc_code_sz", f"If a CISC task takes `100` instructions averaging `3` bytes (`300` B) and RISC takes `{140+v*10}` fixed `4`-byte instructions, how many MORE bytes does the RISC code take?", 4 * (140 + v * 10) - 300, 6),
            ],
            [
                numeric("p_rc_speed_cmp", f"CISC runs `100` insts at `CPI = 4.0`, `clock = 2.0` ns (`800` ns). RISC runs `{140+v*10}` insts at `CPI = 1.2`, `clock = 1.0` ns. How many ns faster is RISC (`800 - time_RISC`)?", int(round(800 - (140 + v * 10) * 1.2)), 8),
                select("p_rc_props", f"Which statements comparing RISC and CISC (set {v+1}) are true?", [("RISC favors simple uniform instruction formats for easy pipelining and decoding", True), ("CISC historically targeted compact code size when RAM was tiny and compilers were weak", True), ("RISC ISAs typically rely on microcoded multi-step string-copy instructions", False), ("Complex addressing modes in CISC allow direct memory-to-memory operations in 1 instruction", True)], v, 9),
                numeric("p_rc_uop_ratio", f"Suppose 1 CISC `REP MOVSB` instruction cracks into `12` internal RISC micro-ops, plus `8` simple CISC ops (`1` uop each). Total micro-ops for `9` CISC instructions (`12 + 8`)?", 20, 10),
            ],
        )
    return (
        [
            choice("h_rc_cisc_ex", f"Which feature is characteristic of CISC (`x86`, `VAX`) rather than pure RISC (case {v+1})?", "Variable-length instructions (`1–15` bytes) and complex memory-operand addressing modes", ["Fixed 32-bit instructions", "Load-store only memory access", "32 uniform registers always"], v, 1),
            choice("h_rc_hard", f"Why is RISC easier to pipeline than CISC (variant {v+1})?", "Uniform instruction length, regular register fields, and predictable load/store separation", ["Fewer registers needed", "No hazards exist in RISC", "Variable cycle length per stage"], v, 2),
            numeric("h_rc_bytes", f"A block of `{25+v*5}` fixed-width MIPS/RISC-V instructions (`4` bytes each) occupies how many bytes of instruction cache?", 4 * (25 + v * 5), 3),
        ],
        [
            choice("h_rc_uop_cache", f"Why do modern Intel/AMD x86 CPUs include a decoded micro-op (`uop`) cache (case {v+1})?", "Decoding variable-length x86 instructions consumes significant power/stages; caching decoded RISC-like `uops` skips re-decoding hot loops", ["To store DRAM pages", "To eliminate registers", "To replace L1 data cache"], v, 5),
            choice("h_rc_density", f"Why did RISC ISAs later introduce compressed 16-bit extensions (like ARM Thumb / RISC-V `C`) (variant {v+1})?", "To reduce code footprint and instruction-cache misses in embedded and mobile systems", ["To enable CISC string instructions", "To add microcode", "To halve register width to 16 bits"], v, 6),
            numeric("h_rc_ic_ratio", f"If CISC takes `80` instructions (`CPI = 3.5`, `1` ns/cyc) and RISC takes `120` instructions (`CPI = 1.4`, `1` ns/cyc), compute `Time_CISC - Time_RISC` in ns.", int(round(80 * 3.5 - 120 * 1.4)), 4),
        ],
        [
            numeric("h_rc_xover", f"CISC runs `100` insts (`CPI=3.0`, `T=1` ns => `300` ns). RISC takes `150` insts at `T=1` ns. Below what RISC `CPI` (`300 / 150`) is RISC strictly faster?", 2.0, 8),
            select("h_rc_facts", f"Select true statements about RISC vs. CISC (variant {v+1}):", [("RISC shifts complexity from hardware decoders onto the optimizing compiler", True), ("Load-store architectures separate memory access from arithmetic execution", True), ("Modern x86 CPUs execute complex instructions without any internal translation or pipelining", False), ("RISC's large register file (`32+`) reduces memory loads/stores by keeping more variables in registers", True)], v, 9),
            numeric("h_rc_save_ic", f"If CISC executes `1` memory-add `ADD [mem], reg` instead of RISC `LW + ADD + SW` (`3` ops) across `{20+v*5}` occurrences (with 40 other ops fixed), find `IC_RISC - IC_CISC`.", (20 + v * 5) * 2, 10),
        ],
    )


def single_cycle_datapath(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sc_cpi", f"What is the exact CPI of a single-cycle MIPS CPU (case {v+1})?", "1.0 (every instruction completes in 1 long clock cycle)", ["4.0", "0.5", "5.0"], v, 1),
                choice("p_sc_crit", f"Which instruction determines the minimum clock period (critical path) of single-cycle MIPS (variant {v+1})?", "`LW` (Instruction Mem + Reg Read + ALU + Data Mem + Reg Write)", ["`ADD`", "`BEQ`", "`J`"], v, 2),
                numeric("p_sc_clk_sum", f"Delays: `IM=200`, `RegRead=100`, `ALU=150`, `DM=200`, `RegWrite=100` ps (muxes negligible). What is the single-cycle clock period in ps (`LW` path)?", 750, 3),
            ],
            [
                choice("p_sc_two_mem", f"Why must single-cycle MIPS have SEPARATE Instruction Memory and Data Memory (`Harvard` split at datapath, case {v+1})?", "Both an instruction fetch and a data load/store (`LW`/`SW`) happen within the SAME single clock cycle", ["To run at 10 GHz", "Because addresses are 16-bit", "To save gates"], v, 4),
                choice("p_sc_adders", f"Why does single-cycle MIPS have 3 separate add-capable units (PC+4 adder, Branch adder, main ALU, variant {v+1})?", "A single shared ALU cannot compute `PC+4`, branch target, AND instruction ALU op simultaneously in 1 cycle", ["Each adder handles 8 bits", "For floating-point", "To store instructions"], v, 5),
                numeric("p_sc_crit_custom", f"Latencies (ps): `IM=250`, `RegFile=120` (read or write), `ALU=180`, `DM=250`, `Mux=20`. Critical path for `LW` = `IM + RegRead + Mux + ALU + DM + Mux + RegWrite` = ?", 250 + 120 + 20 + 180 + 250 + 20 + 120, 6),
            ],
            [
                numeric("p_sc_add_lat", f"Using `IM=200, Reg=100, ALU=150, DM=200, Mux=20` ps, how much idle slack (in ps) does `ADD` (`IM + Reg + Mux + ALU + Mux + Reg = 690`) have inside a `LW`-limited `890` ps clock?", 200, 8),
                select("p_sc_props", f"Which statements on single-cycle datapaths (set {v+1}) are true?", [("Every instruction takes 1 clock cycle (`CPI = 1`), regardless of instruction complexity", True), ("No instruction can write to the same architectural state element twice in one cycle; writes happen on the rising clock edge", True), ("Single-cycle MIPS can share one unified single-port memory for both `IF` and `MEM` in the same cycle", False), ("Control lines can be generated purely combinationally from the instruction word", True)], v, 9),
                numeric("p_sc_waste", f"`R-type` needs `400` ps and `LW` needs `700` ps, forcing single-cycle clock = `700` ps. Over `{100*(v+1)}` instructions (`60%` R-type, `40%` LW), how many ns (`1000` ps = `1` ns) faster is an ideal variable-duration datapath?", 18 * (v + 1), 10),
            ],
        )
    return (
        [
            choice("h_sc_why_slow", f"Why is single-cycle CPU design impractical for modern processors (case {v+1})?", "Every fast instruction (like `ADD` or `J`) must wait for the slowest possible instruction (`LW`) clock period", ["CPI exceeds 5", "Cannot run loops", "Needs 2-bit opcodes"], v, 1),
            numeric("h_sc_lw_steps", f"In single-cycle MIPS, `LW` traverses: `IM -> RegFile -> ALU -> DM -> RegFile`. With unit delays `[2, 1, 2, 2, 1]` ns, what is the clock period?", 8, 2),
            choice("h_sc_regdst", f"Which multiplexor selects between `rt` (`[20:16]`) and `rd` (`[15:11]`) as the write register in single-cycle MIPS (variant {v+1})?", "`RegDst`", ["`ALUSrc`", "`MemtoReg`", "`PCSrc`"], v, 3),
        ],
        [
            choice("h_sc_memtoreg", f"What does the `MemtoReg` multiplexor control (case {v+1})?", "Whether register write-data comes from the `ALU` result or `Data Memory` (`LW`)", ["Whether memory is read or written", "Whether `PC` branches", "Whether immediate is sign-extended"], v, 4),
            choice("h_sc_alusrc", f"For `ADDI` and `LW`, `ALUSrc = 1` feeds what second input into the ALU (variant {v+1})?", "The 32-bit sign-extended immediate", ["Register `$rt`", "`PC + 4`", "Zero"], v, 5),
            numeric("h_sc_branch_lat", f"Using `IM=200, Reg=100, ALU=180, DM=220, SignExt=20, Shift=0, Add=150` ps: `BEQ` path (`IM + Reg + ALU + Mux_PC`) is `480+` ps vs `LW` (`IM+Reg+ALU+DM+Reg = 800` ps). Clock period?", 800, 6),
        ],
        [
            numeric("h_sc_mux_cnt", f"In classic single-cycle MIPS supporting `R-type, LW, SW, BEQ, J`, count the 5 datapath muxes (`RegDst, ALUSrc, MemtoReg, PCSrc, Jump`): enter `5` (`+ 0`).", 5, 8),
            select("h_sc_facts", f"Select true statements about the single-cycle MIPS datapath (variant {v+1}):", [("Separate Instruction and Data memories are required because both are read/accessed in the same cycle", True), ("`PCSrc` equals `Branch & Zero` for `BEQ`", True), ("Changing `LW` latency does NOT affect the single-cycle clock period", False), ("Control signals are strictly combinational functions of the opcode and funct fields", True)], v, 9),
            numeric("h_sc_exec_100", f"Critical path `LW = 850` ps. How many nanoseconds does a `{200+v*50}`-instruction program take (`N * 0.85` ns)?", round((200 + v * 50) * 0.85, 4), 10),
        ],
    )


def sparc_arm(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sa_sparc_win", f"Which distinctive hardware feature did SPARC introduce to accelerate procedure calls without memory spills (case {v+1})?", "Overlapping register windows (`in`, `local`, `out` registers)", ["Zero general-purpose registers", "Variable 1–15 byte CISC opcodes", "Stack-only addressing"], v, 1),
                choice("p_sa_arm_cond", f"In classic 32-bit ARM (`ARMv7`), how does conditional execution avoid short forward branches (variant {v+1})?", "A 4-bit condition-code field on most instructions (`ADDEQ`, `SUBGT`, ...), making execution predicated on NZCV flags", ["Branch delay slots only", "Hardware microcode loops", "2-bit predictors only"], v, 2),
                numeric("p_sa_sparc_vis", f"In SPARC, each active register window exposes `8` global + `8` in + `8` local + `8` out = how many visible registers (`%g0..%g7, %i0..%i7, %l0..%l7, %o0..%o7`)?", 32, 3),
            ],
            [
                choice("p_sa_win_share", f"How do SPARC register windows pass arguments and return values between caller and callee without copying (case {v+1})?", "The caller's `out` registers (`%o0..%o7`) physically overlap with the callee's `in` registers (`%i0..%i7`)", ["Via main DRAM only", "By copying all 32 globals", "Using `x86` stack frames"], v, 5),
                choice("p_sa_arm_shift", f"Classic ARM allows its second ALU operand (`Operand2`) to pass through a barrel shifter inside the SAME ALU instruction (variant {v+1}), enabling:", "Free shifted arithmetic (`ADD R0, R1, R2, LSL #2`) in one instruction without a separate `SLL`", ["Automatic heap allocation", "Virtual page translation", "Out-of-order register renaming"], v, 6),
                numeric("p_sa_win_cnt", f"A SPARC CPU has `8` register globals + `{4+v}` overlapping windows (`16` new regs per window: 8 local + 8 out/next-in). Total physical registers (`8 + 16 * windows`)?", 8 + 16 * (4 + v), 4),
            ],
            [
                numeric("p_sa_spill", f"If a SPARC CPU has `6` physical windows (1 window reserved for traps -> `5` usable before spill), a call chain of depth `{8+v}` triggers how many window spill traps before max depth (`depth - 5`)?", 3 + v, 8),
                select("p_sa_props", f"Which statements on SPARC and ARM RISC designs (set {v+1}) are true?", [("Both SPARC and ARM follow load-store RISC principles with 32-bit fixed base encoding (plus Thumb-2 compressed option in ARM)", True), ("SPARC's `SAVE`/`RESTORE` shifts the Current Window Pointer (`CWP`) across overlapping windows", True), ("ARMv8 (AArch64) kept 32-bit predicated execution on every instruction and 16 registers", False), ("ARM's barrel shifter reduces instruction count on array indexing (`base + index << 2`)", True)], v, 9),
                numeric("p_sa_arm_thumb", f"A 100-instruction ARM routine takes `400` bytes in 32-bit ARM mode; compiled in 16-bit Thumb (`100` 2-byte ops + `10` 4-byte Thumb-2 ops if `110` total? Better: `80` 2-byte + `20` 4-byte = `240` bytes). How many bytes are saved (`400 - 240`)?", 160, 10),
            ],
        )
    return (
        [
            choice("h_sa_load_store", f"Do both SPARC and ARM belong to the RISC load-store architecture family (case {v+1})?", "Yes", ["No, both are CISC memory-memory", "Only SPARC is RISC", "Only ARM is RISC"], v, 1),
            choice("h_sa_cwp", f"What happens when a SPARC procedure executes `SAVE` past the last available physical register window (variant {v+1})?", "A window-overflow trap spills the oldest window's registers to the memory stack", ["Registers overwrite `%g0..%g7` silently", "CPU halts permanently", "Window merges with cache"], v, 2),
            numeric("h_sa_arm_regs", f"In 32-bit ARM (`ARMv7` user mode), how many core architectural registers `R0..R15` (`R13=SP, R14=LR, R15=PC`) are visible?", 16, 3),
        ],
        [
            choice("h_sa_pred_benefit", f"Why did conditional execution in 32-bit ARM reduce pipeline flushes on small `if-else` diamonds (case {v+1})?", "It converts short control dependencies into data/flag-predicated instructions with zero branches", ["It caches branch targets in ROM", "It doubles register file size", "It eliminates all ALU stalls"], v, 5),
            choice("h_sa_a64", f"How did 64-bit ARMv8 (`AArch64`) evolve relative to 32-bit ARMv7 (variant {v+1})?", "Expanded to 31 general-purpose 64-bit registers (`X0..X30`) and dropped general per-instruction predication in favor of `CSEL` (conditional select)", ["Dropped down to 8 registers", "Switched to register windows", "Removed `LR` link register"], v, 6),
            numeric("h_sa_sparc_globals", f"In SPARC, out of 32 visible registers `%g0..%g7, %o0..%o7, %l0..%l7, %i0..%i7`, how many are shared globally across ALL windows (`%g0..%g7`)?", 8, 4),
        ],
        [
            numeric("h_sa_phys_regs", f"A SPARC implementation has `8` globals and `8` register windows (`16` physical registers per window). Total physical registers (`8 + 8*16`)?", 136, 8),
            select("h_sa_facts", f"Select true statements about SPARC and ARM architectures (variant {v+1}):", [("SPARC's `SAVE` decrements/rotates `CWP` so caller `%o0..%o7` becomes callee `%i0..%i7`", True), ("ARMv7 allows auto-indexing (`LDR R0, [R1, #4]!`) and multi-register load/store (`LDM`/`STM`)", True), ("SPARC's `%g0` can hold arbitrary non-zero caller constants", False), ("Context switches on large register-window machines must flush dirty active windows to memory", True)], v, 9),
            numeric("h_sa_barrel_save", f"On MIPS, `a[i]` (`int` = 4 bytes) needs `SLL` + `ADD` + `LW` (`3` instructions). On ARM, `LDR R0, [R1, R2, LSL #2]` takes `1` instruction. Over `{30+v*10}` loop iterations, how many dynamic instructions are saved (`2 * iters`)?", 2 * (30 + v * 10), 10),
        ],
    )


def structural_hazards(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sh_def", f"What causes a structural hazard in a pipelined processor (case {v+1})?", "Two or more instructions in different pipeline stages simultaneously require the same single hardware resource", ["A branch outcome is unknown", "An instruction reads a register before a prior write finishes", "A cache miss occurs"], v, 1),
                choice("p_sh_mem", f"Why does a single-port unified memory cause a structural hazard in a 5-stage pipeline (variant {v+1})?", "Stage `IF` fetches the next instruction in the exact same cycle Stage `MEM` executes a `LW`/`SW` data access", ["Register file cannot read 2 ports", "ALU is busy during `WB`", "`PC` cannot increment"], v, 2),
                numeric("p_sh_stall_unif", f"If `30%` of instructions are `LW/SW` on a unified single-port memory pipeline causing `1` stall cycle each whenever `IF` collides with `MEM`, what is the resulting CPI (`1 + 0.30 * 1`)?", 1.3, 3),
            ],
            [
                choice("p_sh_fix", f"How does standard 5-stage MIPS eliminate structural hazards in `IF`/`MEM` and `ID`/`WB` (case {v+1})?", "Split L1 Instruction & Data caches (separate read/write paths) plus a multi-ported register file (2 read ports + 1 separate write port)", ["Stall 2 cycles on every instruction", "Merge `IF` and `MEM`", "Use 1-bit registers"], v, 4),
                choice("p_sh_regfile", f"In a 5-stage pipeline, how could a Register File structural hazard arise if the register file only had 1 combined port (variant {v+1})?", "An instruction in `WB` writes a register in the same cycle an instruction in `ID` reads two source registers", ["`ALU` needs 3 inputs", "`PC` writes `IR`", "`LW` reads `DM`"], v, 5),
                numeric("p_sh_div", f"An unpipelined floating-point divider unit takes `{6+v}` cycles and cannot accept a new `FDIV` while busy. If two `FDIV` instructions arrive back-to-back, how many stall cycles does the 2nd `FDIV` suffer waiting for the divider (`latency - 1`)?", 5 + v, 6),
            ],
            [
                numeric("p_sh_cpi_unif", f"Base `CPI = 1.0`. Unified memory stalls `IF` for `1` cycle on every `LW/SW` (`25%` of insts) + unpipelined multiplier stalls `2` cycles on back-to-back `MUL` pairs (`5%` of insts occur back-to-back). Effective CPI (`1 + 0.25*1 + 0.05*2`)?", 1.35, 8),
                select("p_sh_props", f"Which statements on structural hazards (set {v+1}) are true?", [("Splitting L1 into `I-cache` and `D-cache` resolves the `IF` vs `MEM` structural hazard", True), ("Pipelining a multi-cycle functional unit (e.g. multiplier) removes structural hazards for back-to-back operations of that type", True), ("Compiler instruction scheduling alone can fix a missing second register-file port without stalls if every cycle reads and writes", False), ("Structural hazards always stem from finite hardware resource limits rather than program data dependencies", True)], v, 9),
                numeric("p_sh_ports", f"If a superscalar `{2+v}`-wide CPU must read up to 2 source registers and write 1 destination register for EACH instruction per cycle, how many total Register File read + write ports are needed?", 3 * (2 + v), 10),
            ],
        )
    return (
        [
            choice("h_sh_ex", f"Which scenario is a structural hazard rather than a data or control hazard (case {v+1})?", "Instruction 1 in `MEM` and Instruction 4 in `IF` fight for one shared single-port memory bus", ["`ADD R1` followed by `SUB R2, R1`", "`BEQ` target unknown", "L1 miss latency"], v, 1),
            choice("h_sh_resolve", f"What are the two general hardware/schedule ways to handle a structural hazard (variant {v+1})?", "Duplicate/pipeline the contended hardware resource, OR stall the younger instruction until the resource is free", ["Increase clock frequency", "Flush the branch predictor", "Disable interrupts"], v, 2),
            numeric("h_sh_reg_ports", f"To avoid any register-file structural hazard between `ID` (2 reads) and `WB` (1 write) in the same cycle of a 1-wide scalar pipeline, how many minimum ports (`read + write`) are needed (`2 + 1`)?", 3, 3),
        ],
        [
            numeric("h_sh_unif_cyc", f"Execute `10` instructions in a 5-stage pipeline with unified single-port memory (`IF` stalls 1 cycle whenever an earlier `LW/SW` is in `MEM`). If `{3}` of those instructions are `LW/SW` (spaced apart), total cycles (`5 + 9 + 3`)?", 17, 5),
            choice("h_sh_half", f"How does standard MIPS let `ID` read and `WB` write the SAME register in the same cycle without conflict or stalling (case {v+1})?", "Write in the first half of the clock cycle (falling/rising split) and read in the second half (internal write-before-read bypass)", ["Never allow reading and writing in the same cycle", "Add 2 stall cycles", "Use unified RAM"], v, 6),
            numeric("h_sh_bus_stall", f"A non-pipelined 4-cycle FPU (`latency = 4`) receives `{3+v}` consecutive `FMUL` instructions (`inst 1` starts cycle 1, each subsequent `FMUL` stalls `3` cycles). How many total structural stall cycles occur?", 3 * (2 + v), 4),
        ],
        [
            numeric("h_sh_throughput", f"With unified memory (`{30+v*10}%` loads/stores each causing `1` structural stall cycle), `CPI` increases from `1.0` to `1.{3+v}`. Compute `100 * (CPI - 1.0)`.", 30 + v * 10, 8),
            select("h_sh_facts", f"Select true statements about structural hazards (variant {v+1}):", [("A completely hazard-free `IF/ID/EX/MEM/WB` pipeline requires separate `I-cache` and `D-cache` interfaces", True), ("Multi-issue superscalar pipelines require duplicating execution units or ports to prevent structural bottlenecks", True), ("Data hazards and structural hazards are identical concepts", False), ("Stalling is always legal to maintain correctness when a hardware resource is oversubscribed", True)], v, 9),
            numeric("h_sh_2wide", f"A `2`-issue pipeline has only `1` memory port (`LW/SW` structural limit). In a block of `6` instructions (`4` loads + `2` ALUs), even with zero data hazards, the `4` loads alone require at least how many separate cycles to pass through the 1 memory port?", 4, 10),
        ],
    )


SKILLS = {
    "alu_design": alu_design,
    "amat": amat,
    "cache_basics": cache_basics,
    "cache_mapping": cache_mapping,
    "cache_replacement": cache_replacement,
    "control_hazards_branch_prediction": control_hazards_branch_prediction,
    "data_hazards_forwarding": data_hazards_forwarding,
    "hardwired_control": hardwired_control,
    "microprogrammed_control": microprogrammed_control,
    "mips_arithmetic_memory": mips_arithmetic_memory,
    "mips_branches_procedures": mips_branches_procedures,
    "mips_instruction_formats": mips_instruction_formats,
    "multi_cycle_datapath": multi_cycle_datapath,
    "performance_metrics": performance_metrics,
    "pipeline_basics": pipeline_basics,
    "risc_vs_cisc": risc_vs_cisc,
    "single_cycle_datapath": single_cycle_datapath,
    "sparc_arm": sparc_arm,
    "structural_hazards": structural_hazards,
}
