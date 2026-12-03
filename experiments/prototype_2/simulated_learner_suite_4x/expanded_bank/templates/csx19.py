"""Domain-grounded practice & holdout templates for CSX19 (Operating Systems)."""

from __future__ import annotations

from .helpers import Item, choice, numeric, select


def contiguous_allocation(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    holes = [100, 500, 200, 300, 600]
    req = 212 + v * 15
    if split == "practice":
        return (
            [
                choice("p_ca_frag", f"Which fragmentation type plagues variable-sized contiguous memory partitioning (`First Fit, Best Fit`, case {v+1})?", "External fragmentation", ["Internal fragmentation only", "Page fault thrashing", "TLB miss"], v, 1),
                numeric("p_ca_ff", f"Free memory holes in order: `{holes}` KB. Using First Fit for a `{req}` KB process, what size hole is chosen?", next(h for h in holes if h >= req), 2),
                numeric("p_ca_bf", f"Free memory holes: `{holes}` KB. Using Best Fit for a `{req}` KB process, what size hole is chosen?", min(h for h in holes if h >= req), 3),
            ],
            [
                numeric("p_ca_wf", f"Free memory holes: `{holes}` KB. Using Worst Fit for a `{req}` KB process, what size hole is chosen?", max(holes), 4),
                choice("p_ca_comp", f"How does memory compaction resolve external fragmentation (case {v+1})?", "Relocates allocated partitions together to merge scattered free holes into one large contiguous block", ["Sorts processes by PID", "Disables dynamic memory", "Splits frames into 4 bytes"], v, 5),
                choice("p_ca_int_vs_ext", f"How does internal fragmentation differ from external fragmentation (variant {v+1})?", "Internal fragmentation is wasted unused space INSIDE an allocated fixed block; external is unusable free gaps BETWEEN allocated blocks", ["External is inside blocks", "Internal happens only with compaction", "They are identical"], v, 6),
            ],
            [
                numeric("p_ca_seq", f"Holes `[100, 500, 200, 300, 600]` KB. Allocate `212, 417, 112` KB in order using FIRST FIT: `212->500(rem 288)`, `417->600(rem 183)`, `112->288(rem 176)`. Sum of remaining holes after those 3 allocations?", 100 + 176 + 200 + 300 + 183, 8),
                select("p_ca_props", f"Which statements on contiguous memory allocation (set {v+1}) are true?", [("First Fit is typically fast while leaving large holes mostly untouched near the end", True), ("50-percent rule (Knuth) states that under First Fit, roughly 1/3 of all memory can be unusable external fragmentation in equilibrium", True), ("Paging suffers from high external fragmentation between frames", False), ("Compaction requires dynamic execution-time address relocation (`base/limit` register)", True)], v, 9),
                numeric("p_ca_bf_fail", f"Holes `[300, 600]` KB. Using Best Fit vs First Fit for requests `[250, 350]` (`BF: 250->300, 350->600` fits both! `FF: 250->300, 350->600` fits both!). Now holes `[400, 350]`, requests `[320, 380]`: Best Fit puts `320->350` leaving `400` for `380` (`0` failure!). Wait for holes `[350, 400]` and First Fit on `[320, 380]`: `320->350`, `380->400` (`both fit`). What is remaining free space total (`(350-320) + (400-380) + {v}`)?", 50 + v, 10),
            ],
        )
    return (
        [
            choice("h_ca_fixed", f"Fixed-size partition allocation suffers primarily from (case {v+1}):", "Internal fragmentation (unused space inside a partition larger than the process)", ["External fragmentation", "Zero fragmentation", "Stack overflow"], v, 1),
            numeric("h_ca_bf2", f"Holes `[250, 420, 180, 600]` KB. Best Fit for `{200+v*10}` KB chooses which hole?", 250, 2),
            choice("h_ca_reloc", f"Hardware support required for contiguous partition protection and runtime relocation uses (variant {v+1}):", "Base (relocation) and Limit registers", ["Page table + TLB", "Segment selector only", "Dirty bits"], v, 3),
        ],
        [
            numeric("h_ca_limit", f"If `Base = 14000` and `Limit = {2500 + v*100}`, what is the highest valid logical address (`Limit - 1`)?", 2499 + v * 100, 4),
            numeric("h_ca_wf2", f"Holes `[150, 400, 280, {520+v*20}]` KB. Worst Fit for `200` KB leaves what remaining hole size in that chosen slot?", 320 + v * 20, 5),
            choice("h_ca_next", f"How does Next Fit differ from First Fit (case {v+1})?", "Next Fit resumes searching from the location of the previous allocation rather than always restarting from the beginning", ["Next Fit picks the smallest hole", "Next Fit picks the largest hole", "Next Fit compacts every allocation"], v, 6),
        ],
        [
            numeric("h_ca_bf_seq", f"Holes `[100, 500, 200, 300, 600]` KB. Allocate `212, 417, 112, {250+v}` using BEST FIT: `212->300(88)`, `417->500(83)`, `112->200(88)`, `{250+v}->600({350-v})`. Total remaining free KB across all 5 slots?", 100 + 83 + 88 + 88 + (350 - v), 8),
            select("h_ca_facts", f"Select true statements about contiguous allocation (variant {v+1}):", [("Logical address `L` is valid iff `0 <= L < Limit`, translating to physical `Base + L`", True), ("Worst Fit tries to avoid leaving tiny sliver holes, though often fragments large holes needed by big jobs", True), ("First Fit guarantees zero external fragmentation", False), ("Buddy system reduces external fragmentation using power-of-2 splits/coalescing at the cost of some internal fragmentation", True)], v, 9),
            numeric("h_ca_buddy", f"In a 1024 KB Buddy System, a `{140+v*10}` KB request is allocated the smallest power-of-2 block (`256` KB). How many KB of internal fragmentation result (`256 - req`)?", 256 - (140 + v * 10), 10),
        ],
    )


def demand_paging(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_dp_def", f"What is the core idea of demand paging (case {v+1})?", "Pages are loaded from disk into RAM lazily only when referenced (on a page fault)", ["Load every page of the executable before starting", "Never swap pages", "Store pages in CPU cache"], v, 1),
                choice("p_dp_bit", f"Which page-table bit triggers a page-fault trap if a referenced page is currently on disk (variant {v+1})?", "Valid-invalid (present) bit = `0` (`invalid / not present`)", ["Dirty bit = 1", "Reference bit = 1", "Read-only bit"], v, 2),
                numeric("p_dp_eat", f"Memory access time = `100` ns, Page fault service time = `10,000,000` ns (`10` ms), Page fault rate `p = 0.0001` (`10^{-4}`). Compute EAT (`(1-p)*100 + p*10_000_000`) in ns.", round((1 - 0.0001) * 100 + 0.0001 * 10_000_000, 4), 3),
            ],
            [
                choice("p_dp_dirty", f"Why does a page-table entry maintain a 'modified' (`dirty`) bit in demand paging (case {v+1})?", "Clean evicted pages need NOT be written back to disk, cutting page-fault I/O in half when clean", ["To detect invalid addresses", "To compress pages", "To lock TLB entries"], v, 5),
                choice("p_dp_steps", f"When a page fault occurs, what does the OS do right after finding a free frame and reading the page from disk (variant {v+1})?", "Update page table (`valid=1, frame=...`) and restart the exact instruction that faulted", ["Terminate the process", "Skip the faulting instruction", "Clear all registers"], v, 4),
                numeric("p_dp_clean", f"Page fault service takes `8` ms if victim is clean, `20` ms if dirty (`50%` dirty). Average page fault time in ms (`0.5*8 + 0.5*20`)?", 14, 6),
            ],
            [
                numeric("p_dp_rate_lim", f"RAM access takes `100` ns and average page fault service takes `10,000,000` ns (`10` ms). Ignoring the `-100` term (`p * 10^7 <= {100+v*100}` ns penalty), compute `1,000,000 * p_max`.", 10 * (v + 1), 8),
                select("p_dp_props", f"Which statements on demand paging (set {v+1}) are true?", [("Pure demand paging starts a process with 0 pages in RAM and faults in pages as needed", True), ("Copy-on-Write (`fork`) shares read-only pages between parent and child until either writes", True), ("A page fault is a fatal hardware error requiring process kill", False), ("Restarting an instruction after a page fault requires saving enough CPU state before the fault", True)], v, 9),
                numeric("p_dp_cow", f"A process has `20` pages (`4` KB each). After `fork()`, child modifies only `{3+v}` pages via Copy-on-Write (plus 0 by parent). How many KB of NEW data frames are copied for the child?", 4 * (3 + v), 10),
            ],
        )
    return (
        [
            choice("h_dp_trap", f"A page fault is handled primarily by which system component (case {v+1})?", "Operating system kernel trap handler", ["ALU combinational gates", "Compiler linker", "L1 cache hardware without OS"], v, 1),
            choice("h_dp_cow_role", f"What happens when a forked child writes to a shared Copy-on-Write page (variant {v+1})?", "Protection trap triggers allocating a private copy of just that page for the writer", ["All pages copy immediately", "Parent is killed", "Write goes to disk only"], v, 2),
            numeric("h_dp_mem", f"With `200` ns RAM and `8,000,000` ns page-fault time at `p = 0.001`, compute EAT in ns (`0.999*200 + 0.001*8000000`).", round(0.999 * 200 + 0.001 * 8_000_000, 4), 3),
        ],
        [
            choice("h_dp_dirty_save", f"If `70%` of evicted pages are clean (`4` ms swap-in only) and `30%` are dirty (`10` ms write-out + swap-in), average fault service time is (case {v+1}):", "5.8 ms", ["7.0 ms", "4.0 ms", "10.0 ms"], v, 5),
            choice("h_dp_zero", f"When a program requests fresh heap memory via `mmap` / `sbrk`, why does OS demand-zero-fill on first touch instead of zeroing upfront (variant {v+1})?", "Avoids wasting CPU/frames on huge allocated arrays whose pages may never actually be read or written", ["RAM cannot store zeros", "Prevents TLB misses", "Doubles page size"], v, 6),
            numeric("h_dp_faults_init", f"A process touches `{6+v}` distinct virtual pages sequentially starting with 0 pages loaded under pure demand paging. How many page faults occur?", 6 + v, 4),
        ],
        [
            numeric("h_dp_degrad", f"RAM time = `100` ns; page-fault time = `20,000,000` ns (`20` ms). At `p = 0.0001`, slowdown ratio `EAT / RAM_time` (`(99.99 + 2000) / 100`) rounded to 2 decimals?", round((0.9999 * 100 + 0.0001 * 20_000_000) / 100, 2), 8),
            select("h_dp_facts", f"Select true statements about demand paging (variant {v+1}):", [("Locality of reference makes demand paging practical despite orders-of-magnitude disk-vs-RAM gap", True), ("Swap space / backing store holds modified anonymous pages and file pages map to the filesystem", True), ("Clean read-only code pages must always be written back to swap space upon eviction", False), ("Memory-mapped files (`mmap`) unify file I/O with virtual memory demand paging", True)], v, 9),
            numeric("h_dp_inst_fault", f"An instruction spans 2 pages for its opcode and reads `{1+v}` memory operands located on distinct cold pages (none resident in RAM). What is the max page faults this SINGLE instruction can trigger?", 3 + v, 10),
        ],
    )


def _disk_seek(algo: str, start: int, reqs: list[int], max_cyl: int = 199) -> int:
    if algo == "FCFS":
        seq = [start] + reqs
        return sum(abs(seq[i + 1] - seq[i]) for i in range(len(reqs)))
    if algo == "SSTF":
        cur, rem, tot = start, list(reqs), 0
        while rem:
            nxt = min(rem, key=lambda x: (abs(x - cur), x))
            tot += abs(nxt - cur)
            cur = nxt
            rem.remove(nxt)
        return tot
    if algo == "SCAN_UP":
        up = sorted(r for r in reqs if r >= start)
        down = sorted((r for r in reqs if r < start), reverse=True)
        path = [start] + up + ([max_cyl] if down else []) + down
        return sum(abs(path[i + 1] - path[i]) for i in range(len(path) - 1))
    if algo == "CSCAN_UP":
        up = sorted(r for r in reqs if r >= start)
        down = sorted(r for r in reqs if r < start)
        if not down:
            path = [start] + up
            return sum(abs(path[i + 1] - path[i]) for i in range(len(path) - 1))
        path = [start] + up + [max_cyl, 0] + down
        return sum(abs(path[i + 1] - path[i]) for i in range(len(path) - 1))
    # LOOK_UP
    up = sorted(r for r in reqs if r >= start)
    down = sorted((r for r in reqs if r < start), reverse=True)
    path = [start] + up + down
    return sum(abs(path[i + 1] - path[i]) for i in range(len(path) - 1))


def disk_scheduling(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    reqs = [98, 183, 37, 122, 14, 124, 65, 67]
    st = 53 + v * 2
    if split == "practice":
        return (
            [
                numeric("p_ds_fcfs", f"Disk cylinders `0..199`, head starts at `{st}`. FCFS queue `{[98, 183, 37, 122]}`. Total head movement (cylinders)?", _disk_seek("FCFS", st, [98, 183, 37, 122]), 1),
                choice("p_ds_sstf_risk", f"Which scheduling anomaly can SSTF (Shortest Seek Time First) cause under heavy steady request streams (case {v+1})?", "Starvation of distant outer/inner cylinder requests", ["Infinite seek time on 1 request", "FIFO inversion", "Zero rotational latency"], v, 2),
                numeric("p_ds_sstf", f"Head at `{st}`. SSTF queue `{[98, 37, 14, 122]}`. Total head movement?", _disk_seek("SSTF", st, [98, 37, 14, 122]), 3),
            ],
            [
                numeric("p_ds_scan", f"Cylinders `0..199`, head starts at `{st}` moving UP (toward `199`). Requests `{[98, 183, 37, 122, 14]}`. Total head movement under SCAN (elevator goes all the way to `199` before reversing)?", _disk_seek("SCAN_UP", st, [98, 183, 37, 122, 14], 199), 5),
                numeric("p_ds_look", f"Same requests `{[98, 183, 37, 122, 14]}` from `{st}` moving UP under LOOK (stops at highest request `183`, does NOT hit `199`). Total head movement?", _disk_seek("LOOK_UP", st, [98, 183, 37, 122, 14], 199), 6),
                choice("p_ds_cscan", f"Why does C-SCAN offer more uniform wait times than bidirectional SCAN (variant {v+1})?", "C-SCAN sweeps in one service direction (`0->199`) and jumps back without serving on the return sweep, treating cylinders circularly", ["C-SCAN never seeks past cylinder 100", "SCAN starves center cylinders permanently", "C-SCAN uses 0 seek distance"], v, 4),
            ],
            [
                numeric("p_ds_cscan_val", f"Cylinders `0..199`, head at `{st}` moving UP. Queue `{[98, 183, 37, 14]}`. Total head movement under C-SCAN (counting return sweep `199 -> 0` as `199` cylinders)?", _disk_seek("CSCAN_UP", st, [98, 183, 37, 14], 199), 8),
                select("p_ds_props", f"Which statements on disk scheduling (set {v+1}) are true?", [("FCFS is fair (no starvation) but ignores spatial seek locality", True), ("LOOK avoids unnecessary seeks to empty ends (`0` and `max_cyl`) compared to SCAN", True), ("SSTF is always globally optimal across an offline batch AND starvation-free online", False), ("For modern SSDs (no mechanical arm), seek scheduling is replaced by flash FTL/parallelism scheduling (e.g. NVMe queues)", True)], v, 9),
                numeric("p_ds_full_sstf", f"Head starts at `{st}`. Compute SSTF total head movement on full queue `{reqs}`.", _disk_seek("SSTF", st, reqs), 10),
            ],
        )
    return (
        [
            choice("h_ds_elev", f"Which disk scheduling algorithm is famously called the 'elevator algorithm' (case {v+1})?", "SCAN", ["FCFS", "SSTF", "LIFO"], v, 1),
            numeric("h_ds_fcfs2", f"Head starts at `{50+v}`, FCFS requests `[20, 80, 10, 60]`. Total cylinders traversed?", _disk_seek("FCFS", 50 + v, [20, 80, 10, 60]), 2),
            choice("h_ds_look_diff", f"What is the exact difference between SCAN and LOOK (variant {v+1})?", "LOOK reverses at the last pending request in that direction instead of moving all the way to cylinder 0 or max", ["LOOK serves randomly", "SCAN skips intermediate requests", "LOOK ignores direction"], v, 3),
        ],
        [
            numeric("h_ds_sstf2", f"Head at `{60+v}`. SSTF requests `[45, 75, 10, 90, 62]`. Total head movement?", _disk_seek("SSTF", 60 + v, [45, 75, 10, 90, 62]), 5),
            numeric("h_ds_scan2", f"Cylinders `0..199`, head at `{60+v}` moving UP. Requests `[45, 75, 10, 150]`. Total SCAN movement?", _disk_seek("SCAN_UP", 60 + v, [45, 75, 10, 150], 199), 6),
            choice("h_ds_clook", f"In C-LOOK (moving UP from `{60+v}` on `[45, 75, 10, 150]`), after serving `150`, where does the head jump next (case {v+1})?", "Directly to `10` (the lowest pending request), bypassing cylinder `0` and `199`", ["To `199` then `0`", "To `45` (closest descending)", "Stays at `150`"], v, 4),
        ],
        [
            numeric("h_ds_cscan_diff", f"Cylinders `0..199`, head at `{50+v}` moving UP. Queue `[30, 120, 180]`. Compute `C-SCAN_movement - LOOK_movement`.", _disk_seek("CSCAN_UP", 50 + v, [30, 120, 180], 199) - _disk_seek("LOOK_UP", 50 + v, [30, 120, 180], 199), 8),
            select("h_ds_facts", f"Select true statements about disk scheduling (variant {v+1}):", [("SCAN and C-SCAN eliminate starvation present in SSTF", True), ("LOOK saves head travel at both ends relative to SCAN", True), ("FCFS always produces less head movement than SSTF", False), ("C-LOOK moves in one service direction from lowest to highest request, jumping back directly", True)], v, 9),
            numeric("h_ds_scan_full", f"Cylinders `0..199`, head at `{st}` moving UP. Compute SCAN total head movement on full queue `{reqs}`.", _disk_seek("SCAN_UP", st, reqs, 199), 10),
        ],
    )


def disk_structure(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    rpm = [6000, 7200, 10000, 15000][v % 4]
    rot_full_ms = 60_000 / rpm
    avg_rot_ms = rot_full_ms / 2.0
    if split == "practice":
        return (
            [
                choice("p_dst_parts", f"What are the three components of mechanical HDD access time for a sector (case {v+1})?", "Seek time + Rotational latency + Transfer time", ["TLB miss + Cache hit + Page fault", "Context switch + Dispatch", "Compile + Link + Load"], v, 1),
                numeric("p_dst_rot", f"A disk spins at `6000` RPM (`100` rev/sec => `10` ms per full rotation). What is average rotational latency in ms (`half rotation`)?", 5.0, 2),
                choice("p_dst_dom", f"Which latency component is typically LARGEST for random 4 KB HDD accesses (variant {v+1})?", "Mechanical seek + rotational latency (milliseconds vs microseconds for transfer)", ["Transfer time", "Bus arbitration", "Register read"], v, 3),
            ],
            [
                numeric("p_dst_avg_rot", f"A hard drive rotates at `{rpm}` RPM. What is its average rotational latency in milliseconds (`0.5 * 60000 / RPM`, rounded to 3 decimals)?", round(avg_rot_ms, 3), 5),
                numeric("p_dst_cap", f"A disk has `4` double-sided platters (`8` surfaces), `1000` tracks/surface, `50` sectors/track, `512` B/sector. Total capacity in MB (`1 MB = 10^6` B? Or MiB: `8*1000*50*512 / 1024 / 1024`)? Wait exact KiB: `8 * 1000 * 50 * 0.5 = 200,000` KiB. Let's compute exact total KB (`1 KB = 1024 B`): `8 * 100 * 64 * 512 / 1024 = 25,600` KB (`+{v}` surfaces? Let `{2+v%3}` surfaces, `100` tracks, `64` sectors/track, `512` B/sector -> KB!).", (2 + v % 3) * 100 * 64 * 512 // 1024, 4),
                choice("p_dst_zbr", f"How does Zone Bit Recording (ZBR) increase modern HDD capacity (case {v+1})?", "Outer tracks have larger circumference and pack more sectors per track than inner tracks", ["Inner tracks spin faster", "Removes platters", "Doubles seek speed"], v, 6),
            ],
            [
                numeric("p_dst_tot_ms", f"Seek time = `4.0` ms, RPM = `12000` (`avg rot = 2.5` ms), transfer rate = `100` MB/s (`100 KB/ms`). Total time (ms) to read a `50` KB contiguous chunk (`4.0 + 2.5 + 0.5`)?", 7.0, 8),
                select("p_dst_props", f"Which statements on HDD physical geometry & timing (set {v+1}) are true?", [("Average rotational latency equals half the time of one full platter revolution", True), ("Contiguous sequential sector layout eliminates repeated seeks and rotational delays between blocks", True), ("Seek time is independent of the radial distance between tracks", False), ("OS uses Logical Block Addressing (`LBA 0..N-1`) abstracted over physical `(Cylinder, Head, Sector)`", True)], v, 9),
                numeric("p_dst_rand_vs_seq", f"Reading `{10+v*5}` `4` KB disk blocks (`seek+rot = 8` ms/block, transfer `0.04` ms/block): how many milliseconds slower is random access (`N` seeks) than sequential access (`1` seek)?", (9 + v * 5) * 8, 10),
            ],
        )
    return (
        [
            choice("h_dst_seek_def", f"What is 'seek time' in an HDD (case {v+1})?", "Time for the read/write head arm to move radially to the target track/cylinder", ["Time for the desired sector to rotate under the head", "Time to transfer bytes over SATA", "Time to format sectors"], v, 1),
            numeric("h_dst_rot12", f"A `12,000` RPM disk completes one revolution in `5` ms. What is its average rotational latency in ms?", 2.5, 2),
            choice("h_dst_cyl", f"What is a 'cylinder' in multi-platter disk geometry (variant {v+1})?", "The set of all tracks at the exact same radial position across every platter surface (accessible without moving the arm)", ["A single sector", "The disk spindle motor", "A RAM buffer"], v, 3),
        ],
        [
            numeric("h_dst_read_ms", f"Disk spins at `15,000` RPM (`avg rot = 2.0` ms), seek time = `3.5` ms, transfer rate = `200` KB/ms. Total time (ms) to read `{100+v*50}` KB sequentially?", round(3.5 + 2.0 + (100 + v * 50) / 200, 3), 5),
            choice("h_dst_skew", f"Why do disk tracks apply 'sector skewing' across adjacent tracks/surfaces (case {v+1})?", "Prevents missing the first sector of the next track due to head-switch / track-to-track seek settling time", ["Increases platter RPM", "Hides bad sectors only", "Compresses data"], v, 6),
            numeric("h_dst_surf", f"A disk has `4` double-sided platters (`8` surfaces), `{500+v*100}` cylinders, `100` sectors/track, `512` B/sector. How many sectors per cylinder (`surfaces * sectors/track`)?", 800, 4),
        ],
        [
            numeric("h_dst_iops", f"If each random 4 KB read takes `8.0` ms total (`seek + rot + xfer`), approximately how many random IOPS (`1000 / 8.0`) can that HDD sustain?", 125, 8),
            select("h_dst_facts", f"Select true statements about disk structure & performance (variant {v+1}):", [("Tracks on all surfaces at the same radius form a cylinder and require zero seek movement between heads", True), ("Higher RPM directly lowers rotational latency and raises sequential transfer bandwidth", True), ("Average rotational latency equals 1 full revolution time", False), ("Track-to-track seek is faster than full-stroke seek across the platter", True)], v, 9),
            numeric("h_dst_bad_time", f"Transferring `1` MB (`1000` KB) across `250` `4`-KB blocks takes `10` ms transfer + `{6+v*2}` ms per seek+rot. Compute `random_ms / seq_ms` (`(250 * S + 10) / (S + 10)`) rounded to 2 decimals.", round((250 * (6 + v * 2) + 10) / ((6 + v * 2) + 10), 2), 10),
        ],
    )


def frame_allocation_thrashing(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ft_thrash", f"What is 'thrashing' in a paged virtual memory system (case {v+1})?", "A process spends far more time paging (swapping pages in/out) than executing instructions because its allocated frames < active working set", ["CPU running at 100% cache hit", "Disk spinning faster", "Deadlock between 2 mutexes"], v, 1),
                choice("p_ft_ws", f"What does Denning's Working Set `WS(t, Delta)` capture (variant {v+1})?", "The set of distinct pages referenced by a process during the most recent `Delta` memory references", ["All pages in the binary on disk", "Total free frames in RAM", "Page table size"], v, 2),
                numeric("p_ft_ws_calc", f"Trace page references `1, 2, 3, 2, 4, {1+v%2}, 2` with window `Delta = 4` (last 4 refs). What is the working set size `|WS|` at the end (`|{2, 4, 1+v%2, 2}|` -> `{2,4,1}`=3 or `{2,4}`=2)? Let trace `[1, 2, 3, 4, 2, 1, 5]` last 4 (`4,2,1,5`) = 4; `[1, 2, 3, 3, 2, 2, {4+v%2}]` last 4 (`3,2,2,4+v%2`) = `3`!", 3, 3),
            ],
            [
                choice("p_ft_fix", f"How does the OS halt thrashing when total sum of working sets `D = sum WSS_i > m` (total physical frames, case {v+1})?", "Suspend / swap out one or more processes so remaining active processes receive enough frames to hold their working sets", ["Admit MORE processes to raise CPU utilization", "Shrink page size to 4 bytes", "Switch from LRU to FIFO"], v, 4),
                choice("p_ft_loc_vs_glob", f"Under local vs. global frame replacement, why can global replacement trigger cascading thrashing (variant {v+1})?", "A memory-hungry process steals frames from innocent neighbor processes, pushing neighbors below their working sets too", ["Global replacement freezes CPU", "Local replacement shares frames across processes", "Global replacement never swaps"], v, 5),
                numeric("p_ft_prop", f"Proportional frame allocation: `64` available frames shared by Process A (`size = 20` pages) and Process B (`size = 60` pages). How many frames does Process B receive (`64 * 60 / 80`)?", 48, 6),
            ],
            [
                numeric("p_ft_wss_sum", f"Three processes have working set sizes `WSS = [18, 24, {22+v*4}]` frames. System has `56` user frames. By how many frames does total demand `D` exceed `56` (`D - 56`)?", (18 + 24 + 22 + v * 4) - 56, 8),
                select("p_ft_props", f"Which statements on frame allocation & thrashing (set {v+1}) are true?", [("If allocated frames drop below a process's working set size, page fault rate spikes sharply", True), ("Page-Fault Frequency (PFF) monitors upper/lower fault-rate thresholds to add or reclaim frames dynamically", True), ("Increasing degree of multiprogramming monotonically increases CPU utilization forever", False), ("Minimum frames per process is constrained by the max distinct pages a single machine instruction can reference", True)], v, 9),
                numeric("p_ft_prop2", f"Three processes with sizes `[10, 30, 60]` share `{100+v*10}` frames via proportional allocation (`10%, 30%, 60%`). How many frames does the largest process get?", int(0.6 * (100 + v * 10)), 10),
            ],
        )
    return (
        [
            choice("h_ft_symptom", f"What classic observable symptom signals thrashing in OS monitoring (case {v+1})?", "Plummeting CPU utilization coupled with saturated disk/swap paging I/O", ["100% useful CPU utilization", "Zero page faults", "Free RAM increasing"], v, 1),
            choice("h_ft_pff", f"In Page-Fault Frequency (PFF) control, if a process's fault rate exceeds the upper bound (variant {v+1}), the OS:", "Allocates another free frame to the process (or suspends a process if none are free)", ["Takes frames away from it", "Kills the idle thread", "Halves clock rate"], v, 2),
            numeric("h_ft_eq", f"Equal frame allocation divides `{120+v*8}` frames evenly across `4` processes. How many frames per process?", (120 + v * 8) // 4, 3),
        ],
        [
            numeric("h_ft_ws2", f"Reference string `[2, 6, 1, 5, 7, 7, 7, 7]` with window `Delta = 5`: at the end (last 5 refs: `5, 7, 7, 7, 7`), what is `WSS`?", 2, 4),
            choice("h_ft_local_pro", f"What is the primary advantage of LOCAL page replacement over GLOBAL page replacement (case {v+1})?", "Isolates a process's paging behavior so one misbehaving process cannot force others into thrashing", ["Uses fewer total bits", "Higher global frame reuse", "Zero page faults"], v, 5),
            choice("h_ft_min_f", f"Why can't an OS allocate only `1` frame to a process on an architecture whose `MOV [A], [B]` instruction crosses 2-page code + 2-page source + 2-page dest (variant {v+1})?", "The single instruction would page-fault infinitely trying to keep all referenced pages resident simultaneously", ["Processes need at least 100 frames", "`PC` requires 2 frames alone", "ALU rejects 1 frame"], v, 6),
        ],
        [
            numeric("h_ft_ws_sum_diff", f"Active working sets: `P1=15`, `P2=20`, `P3=18`, `P4={14+v*2}`. Available frames = `50`. Suspending ONE process must bring `D <= 50`: which single suspended size leaves the remaining sum `<= 50`? If `v=0` (`sum=67`), suspending `P2(20)` leaves `47 <= 50`! What is the minimum number of processes to suspend (`1` if max >= `D-50` else `2`)?", 1 if (67 + v * 2 - 50) <= max(20, 14 + v * 2) else 2, 8),
            select("h_ft_facts", f"Select true statements about working sets & thrashing (variant {v+1}):", [("Temporal and spatial locality explain why working set size stays much smaller than full virtual address space", True), ("PFF shrinks frames when fault rate falls below the lower threshold, freeing frames for others", True), ("Global page replacement guarantees a process's fault rate depends solely on its own reference string", False), ("Suspending excess processes during high memory pressure breaks thrashing feedback loops", True)], v, 9),
            numeric("h_ft_wss_delta", f"Ref string `[1, 2, 3, 2, 1, 4, 5, 4]`: compute `WSS(Delta=3)` at end (`4,5,4 -> 2`) + `WSS(Delta=5)` at end (`2,1,4,5,4 -> 4`). Sum?", 6, 10),
        ],
    )


def logical_physical_addresses(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_lp_who", f"Which hardware unit translates logical (virtual) addresses generated by the CPU into physical RAM addresses at runtime (case {v+1})?", "Memory Management Unit (MMU)", ["ALU", "DMA Controller", "Assembler"], v, 1),
                numeric("p_lp_reloc", f"Under simple dynamic relocation (`Base = {20000+v*1000}`), what physical address corresponds to logical address `346`?", 20346 + v * 1000, 2),
                choice("p_lp_bind", f"What are the three classic times when symbolic addresses can be bound to physical memory addresses (variant {v+1})?", "Compile time, Load time, and Execution time", ["Link time only", "Boot time and shutdown time", "Parse time and lex time"], v, 3),
            ],
            [
                choice("p_lp_exec", f"Why must modern OSes with paging or process swapping bind addresses at EXECUTION time (case {v+1})?", "A process can be moved across physical frames/segments during execution without recompiling or reloading", ["Compile-time code cannot run", "Loaders do not exist", "CPUs lack `PC`"], v, 4),
                choice("p_lp_sep", f"In compile-time or load-time binding, how do logical and physical addresses compare (variant {v+1})?", "They are identical (`logical == physical`)", ["They differ by a dynamic base register", "Logical exceeds physical always", "Physical is negative"], v, 5),
                numeric("p_lp_vas", f"A 32-bit virtual address space addresses `4` GB (`2^32` B), while physical RAM has only `512` MB (`2^{29}` B). Physical addresses are how many bits wide?", 29, 6),
            ],
            [
                numeric("p_lp_trap_check", f"`Base = 50000`, `Limit = {8000 + v * 500}`. Logical addresses `[4500, 8200, 7999]` are accessed: how many succeed (`L < Limit`) vs trap (`1` traps!)? Compute physical address of the highest valid address in that list (`7999` -> `57999`).", 57999, 8),
                select("p_lp_props", f"Which statements on logical vs. physical addressing (set {v+1}) are true?", [("The CPU core emits logical/virtual addresses; the RAM bus sees physical addresses after MMU translation", True), ("Two processes can use the exact same logical address `0x400000` simultaneously mapped to disjoint physical frames", True), ("Compile-time absolute code can be moved to another physical address at runtime without hardware MMU translation", False), ("Dynamic linking defers resolving library stubs until execution time", True)], v, 9),
                numeric("p_lp_bits_diff", f"Virtual space = `2^{36}` bytes (`36` bits), Physical RAM = `2^{31}` bytes (`2` GB), Page size = `4` KB (`2^{12}` B). How many MORE bits does a Virtual Page Number have than a Physical Frame Number (`24 - 19`)?", 5, 10),
            ],
        )
    return (
        [
            choice("h_lp_cpu", f"Addresses produced directly by program pointers (`&x`) and `PC` in user space are (case {v+1}):", "Logical (virtual) addresses", ["Physical DRAM row addresses", "Disk LBA addresses", "Cache tag indices only"], v, 1),
            numeric("h_lp_trans", f"With relocation register `R = {12000 + v * 500}` and logical address `1024`, what is the physical address?", 13024 + v * 500, 2),
            choice("h_lp_comp", f"If you know at compile time exactly where a bare-metal firmware program will sit in ROM (`0x08000000`), which binding time applies (variant {v+1})?", "Compile-time binding (absolute code)", ["Execution-time binding", "Dynamic loading only", "Demand paging"], v, 3),
        ],
        [
            choice("h_lp_dynload", f"How does dynamic loading save RAM for rarely executed error-handling routines (case {v+1})?", "A routine is not loaded into memory until it is actually called at runtime", ["It compresses code inside CPU cache", "It deletes the routine from disk", "It binds all routines at compile time"], v, 4),
            choice("h_lp_prot", f"How does execution-time MMU mapping enforce memory isolation between processes (variant {v+1})?", "Process A's page table only maps A's physical frames (not Process B's), trapping any illegal access", ["Processes share one flat address space voluntarily", "Compilers verify all pointers", "RAM is encrypted per clock cycle"], v, 5),
            numeric("h_lp_range", f"With `Base = 10000` and `Limit = {4096 + v*1024}`, what is the physical address range upper bound exclusive (`Base + Limit`)?", 14096 + v * 1024, 6),
        ],
        [
            numeric("h_lp_valid_cnt", f"Dynamic relocation `Base=30000, Limit=5000`: test logical accesses `[0, 4999, 5000, 5001, -1]` (note unsigned check `0 <= L < Limit`). How many accesses trigger a hardware trap (`3`: `5000, 5001, -1`)?", 3, 8),
            select("h_lp_facts", f"Select true statements about address binding & translation (variant {v+1}):", [("Load-time binding produces relocatable code adjusted once when loaded into memory", True), ("Execution-time binding allows virtual memory size to exceed physical RAM size", True), ("Dynamic linking copies the entire shared library into every executable binary on disk", False), ("MMU translation happens transparently on every instruction fetch and memory load/store", True)], v, 9),
            numeric("h_lp_seg_base", f"Segmented addressing: `Seg 0` (`Base=1000, Lim=600`), `Seg 1` (`Base=4000, Lim=900`). Physical address of logical `(Seg=1, Offset={250+v*25})`?", 4250 + v * 25, 10),
        ],
    )


def multilevel_queue_scheduling(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_mq_diff", f"How does Multilevel Feedback Queue (MLFQ) improve on fixed Multilevel Queue (MLQ, case {v+1})?", "MLFQ allows processes to move dynamically between priority queues based on observed CPU burst behavior", ["MLFQ uses only 1 FIFO queue", "MLFQ forbids preemption", "MLFQ assigns priorities statically forever"], v, 1),
                choice("p_mq_starve", f"What mechanism in MLFQ prevents long CPU-bound jobs in the lowest queue from starving forever (variant {v+1})?", "Priority boost (periodically promoting all jobs back up to the highest queue, or aging)", ["Killing interactive jobs", "Disabling interrupts", "Increasing quantum to infinity in top queue"], v, 2),
                numeric("p_mq_quanta", f"MLFQ has 3 queues with time quanta `q0 = 8` ms, `q1 = 16` ms, `q2 = FCFS`. A CPU-bound job needing `40` ms enters `q0`. How many ms remain when it reaches `q2` (`40 - 8 - 16`)?", 16, 3),
            ],
            [
                choice("p_mq_io", f"Why do interactive/I-O-bound processes stay near the top of an MLFQ (case {v+1})?", "They block for I/O before exhausting their short time quantum, so they keep high priority and fast response time", ["They ask the scheduler politely", "They have smaller PIDs", "They run only at night"], v, 5),
                choice("p_mq_game", f"How did early naive MLFQ designs let a clever job 'game' the scheduler to stay at top priority (variant {v+1})?", "Issuing a dummy 1-byte I/O just before its quantum expired to reset priority at the top queue; fixed by accounting total CPU time spent at a level", ["Running in kernel mode", "Forking threads", "Using page faults"], v, 6),
                numeric("p_mq_q_idx", f"MLFQ quanta: `q0=4`, `q1=8`, `q2=16`, `q3=32`. A process runs `{15+v*3}` ms continuously without blocking (`4+8=12 < 15+v*3 <= 28`). Which queue index (`0..3`) is it executing in at the end?", 2, 4),
            ],
            [
                numeric("p_mq_wait", f"MLQ (no feedback): High queue `P1 (burst=4)` runs Round-Robin/FCFS strictly before Low queue `P2 (burst={6+v})`, both arriving at `t=0`. What is `P2`'s waiting time?", 4, 8),
                select("p_mq_props", f"Which statements on MLQ & MLFQ scheduling (set {v+1}) are true?", [("MLFQ approximates Shortest Job First without knowing future burst lengths upfront by demoting long CPU bursts", True), ("Lower queues in MLFQ generally receive larger time quanta (reducing context-switch overhead for batch jobs)", True), ("In strict priority MLQ without aging/time-slicing, low-priority queues can never starve", False), ("Accounting cumulative CPU allotment per queue prevents I/O gaming", True)], v, 9),
                numeric("p_mq_demote", f"MLFQ `q0=5` ms, `q1=10` ms, `q2=20` ms. Job arrives at `t=0` needing `{18+v*2}` ms total CPU (plus 0 interruptions). How many context switches/demotions happen (`q0->q1` at `t=5`, `q1->q2` at `t=15` -> `2` demotions, finishes in `q2`)? Compute `2 * 10 + (18+v*2 - 15)`.", 20 + (3 + v * 2), 10),
            ],
        )
    return (
        [
            choice("h_mq_static", f"In a strict fixed-priority Multilevel Queue (MLQ), can a foreground interactive process migrate permanently into the batch queue (case {v+1})?", "No: process queue assignment is static in basic MLQ", ["Yes, every quantum", "Only after I/O", "Yes, via aging"], v, 1),
            choice("h_mq_qsize", f"In MLFQ, as priority decreases from top queue to bottom queue, quantum length typically (variant {v+1}):", "Increases (short bursts get low latency at top; long batch jobs switch rarely at bottom)", ["Decreases to 1 ms", "Stays 0", "Becomes random"], v, 2),
            numeric("h_mq_rem", f"MLFQ `q0=10, q1=20, q2=FCFS`. Job needs `{35+v*5}` ms continuously: how many ms run inside `q2`?", 5 + v * 5, 3),
        ],
        [
            choice("h_mq_aging", f"What is 'priority boost / aging' in MLFQ designed to prevent (case {v+1})?", "Starvation of long-running lower-queue processes and stale priority if a batch job turns interactive", ["Deadlocks", "Cache thrashing", "Short bursts finishing fast"], v, 4),
            choice("h_mq_slice", f"An alternative to strict priority between MLQ queues (`80%` foreground, `20%` background) is (variant {v+1}):", "Proportional time-slicing between queues", ["FCFS across all queues merged", "Random killing", "SJF only"], v, 5),
            numeric("h_mq_turn", f"MLFQ `q0=4` ms, `q1=8` ms. Job A (`burst=3`, arr `0`) and Job B (`burst={7+v}`, arr `0`): A finishes at `t=3` in `q0`, B runs `4` ms in `q0` (`t=3..7`), demotes to `q1`, finishes remaining `{3+v}` ms (`t=10+v`). B's turnaround time?", 10 + v, 6),
        ],
        [
            numeric("h_mq_boost", f"MLFQ `q0=10` ms, priority boost resets ALL jobs to `q0` every `50` ms. A `120`-ms solo CPU job enters `q0` at `t=0`, drops to `q1` at `t=10`, runs `40` ms in `q1`, gets boosted back to `q0` at `t=50`! How many times total does it run in `q0` (`t=0`, `t=50`, `t=100` -> `3` times)?", 3, 8),
            select("h_mq_facts", f"Select true statements about MLFQ scheduling (variant {v+1}):", [("MLFQ learns process behavior from past execution rather than requiring oracle burst predictions", True), ("Jobs that repeatedly block for I/O before using their quantum stay in high-priority queues", True), ("MLFQ guarantees identical worst-case completion time for every job", False), ("Tuning boost period `S`, queue count, and quanta balances interactivity vs throughput", True)], v, 9),
            numeric("h_mq_2job", f"MLFQ has `q0=6` ms, `q1=12` ms. `J1` (`burst={4+v}`, arr `0`) and `J2` (`burst=10`, arr `0`). `J1` runs first in `q0` (`0..{4+v}`); `J2` waits `{4+v}` ms total across queues. Compute average waiting time (`(0 + {4+v}) / 2`).", (4 + v) / 2, 10),
        ],
    )


def os_objectives(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_oo_two", f"What are the two fundamental overarching objectives of an Operating System (case {v+1})?", "Convenience (hardware abstraction for users/apps) and Efficiency (fair/high-utilization resource management)", ["Compiling C code and editing images", "Routing internet BGP and printing", "Encryption only"], v, 1),
                choice("p_oo_mgr", f"As a 'resource manager', what does the OS arbitrate among competing programs (variant {v+1})?", "CPU time, physical RAM, I/O devices, and file storage", ["Source code variable names", "User passwords only", "HTML rendering"], v, 2),
                numeric("p_oo_modes", f"Dual-mode CPU protection provides how many hardware privilege modes at minimum (`User mode` + `Kernel/Supervisor mode`, case {v+1})?", 2, 3),
            ],
            [
                choice("p_oo_syscall", f"How does a user program safely request a privileged OS service like opening a file (case {v+1})?", "By executing a system call trap instruction (`syscall`/`int`) switching to kernel mode", ["By flipping the mode bit directly from user code", "By writing directly to disk controller ports", "By modifying kernel page tables directly"], v, 4),
                choice("p_oo_priv", f"Why must instructions like `HLT`, `CLI` (disable interrupts), and modifying page-table base registers be privileged (variant {v+1})?", "So a buggy or malicious user program cannot hang the machine or bypass memory/CPU protection", ["To make user apps compile faster", "Because they run slower in user mode", "To double disk space"], v, 5),
                choice("p_oo_timer", f"Which hardware device prevents a user `while(1);` loop from monopolizing the CPU indefinitely (case {v+1})?", "A hardware programmable interval timer generating periodic interrupts", ["The L1 instruction cache", "The MMU page offset", "The DMA channel"], v, 6),
            ],
            [
                choice("p_oo_kernel", f"How do monolithic kernels (e.g. Linux) differ from microkernels (e.g. Mach/L4) in OS architecture (set {v+1})?", "Monolithic runs VFS, drivers, networking, and scheduler in kernel space (fast syscalls); microkernels keep only minimal IPC/scheduling/VM in kernel and run services in user space (isolation)", ["Microkernels run everything in hardware", "Monolithic kernels have no user mode", "Microkernels cannot schedule threads"], v, 8),
                select("p_oo_props", f"Which statements on OS objectives & protection (set {v+1}) are true?", [("Dual-mode hardware (`mode bit = 0 kernel / 1 user`) isolates applications from kernel structures", True), ("System calls are the controlled API boundary between user processes and OS services", True), ("User processes can legally disable timer interrupts whenever they want", False), ("OS virtualization abstracts physical resources into clean interfaces (`processes, virtual memory, files`)", True)], v, 9),
                numeric("p_oo_overhead", f"A syscall trap + return costs `{200+v*50}` ns, whereas a normal function call costs `5` ns. How many times slower is the syscall (`ratio`)?", (200 + v * 50) // 5, 10),
            ],
        )
    return (
        [
            choice("h_oo_abs", f"Why is the OS called an 'extended machine' or abstraction layer (case {v+1})?", "It hides messy hardware details behind clean abstractions (`files, processes, sockets, virtual memory`)", ["It adds physical RAM chips", "It boosts CPU voltage", "It compiles Python to x86"], v, 1),
            choice("h_oo_trap", f"Attempting to execute a privileged instruction while in User Mode causes (variant {v+1}):", "A hardware trap to the OS kernel (general protection / illegal instruction fault)", ["Silent execution", "Automatic elevation to kernel mode", "Reboot without trap"], v, 2),
            numeric("h_oo_mode_bits", f"What value is the mode bit typically set to when user application code runs (if 0=Kernel, 1=User, case {v+1})?", 1, 3),
        ],
        [
            choice("h_oo_prot_mem", f"To protect OS and peer processes, what pair of protections stops runaway loops AND illegal memory writes (case {v+1})?", "Timer interrupts (CPU protection) + MMU base/limit/page tables (memory protection)", ["Compaction + FIFO", "L1 cache + pipelining", "Assembler + linker"], v, 5),
            choice("h_oo_micro_pro", f"What is the chief advantage of a microkernel design over a monolithic kernel (variant {v+1})?", "Smaller trusted computing base and fault isolation (a crashed driver restarts in user space without panicking the kernel)", ["Zero IPC overhead", "Fewer context switches", "Eliminates system calls"], v, 6),
            choice("h_oo_bios", f"What small firmware program runs at power-on to load the OS kernel from boot storage (case {v+1})?", "Bootstrap loader (BIOS / UEFI -> bootloader)", ["Dynamic linker", "Page fault handler", "Cron daemon"], v, 4),
        ],
        [
            choice("h_oo_exo", f"How do hybrid kernels (like Windows NT / macOS XNU) balance monolithic speed vs microkernel modularity (variant {v+1})?", "Keep performance-critical subsystems in kernel mode while retaining modular message/object abstractions", ["Run zero code in kernel mode", "Eliminate device drivers", "Use 1 single global stack"], v, 8),
            select("h_oo_facts", f"Select true statements about OS objectives & design (variant {v+1}):", [("OS design balances user convenience, hardware utilization, fairness, and security isolation", True), ("Hardware support (dual mode, timer, MMU, interrupts) is essential for multi-user OS protection", True), ("A syscall executes inside user mode without any privilege transition", False), ("Microkernels trade extra IPC/context-switch overhead for stronger modularity and isolation", True)], v, 9),
            numeric("h_oo_ctx_cost", f"A user-space microkernel FS read requires `2` IPC context-switch messages (`4` mode switches) at `300` ns per switch vs `1` monolithic syscall (`2` mode switches). Extra mode switches in microkernel?", 2, 10),
        ],
    )


def os_types(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_ot_batch", f"How does a classic batch OS maximize throughput (case {v+1})?", "Groups non-interactive jobs with similar needs and executes them sequentially with zero user think-time stalls", ["Preempts every 1 ms for interactive GUI", "Requires network RPCs", "Guarantees hard real-time deadlines"], v, 1),
                choice("p_ot_ts", f"Which OS type shares the CPU across multiple interactive users via rapid time-slicing (`quantum ~ 10-50 ms`, variant {v+1})?", "Time-sharing (multitasking) OS", ["Uniprogramming batch OS", "Hard real-time firmware only", "Offline punch-card loader"], v, 2),
                choice("p_ot_rt", f"What defines a HARD real-time OS (like an airbag or flight controller, case {v+1})?", "Missing a strict timing deadline constitutes total system failure", ["High average throughput matters more than worst-case latency", "Interactive fairness is top priority", "Uses swap memory aggressively"], v, 3),
            ],
            [
                choice("p_ot_soft_rt", f"How does a SOFT real-time system (e.g., streaming audio/video) differ from a HARD real-time system (variant {v+1})?", "Soft real-time prioritizes critical tasks yet tolerates occasional missed deadlines without catastrophe", ["Soft real-time has no scheduler", "Hard real-time ignores deadlines", "Soft real-time uses punch cards"], v, 4),
                choice("p_ot_dist", f"What distinguishes a distributed OS from a simple networked collection of independent OSes (case {v+1})?", "Provides a single-system image across autonomous networked nodes sharing files, processes, and IPC transparently", ["Requires shared physical motherboard RAM (SMP)", "Has no network stack", "Only runs on 1 CPU"], v, 5),
                choice("p_ot_multi", f"Why was multiprogramming introduced into batch systems (variant {v+1})?", "To keep the CPU busy switching to another resident job whenever the current job blocks for slow I/O", ["To decrease response time for GUI clicks", "To allow distributed RPC", "To reduce disk capacity"], v, 6),
            ],
            [
                numeric("p_ot_util", f"A job uses CPU `20%` of the time (`80%` waiting on independent I/O). With `2` independent jobs in memory, CPU utilization `1 - 0.8^2` (`0.36`). With `3` jobs (`1 - 0.8^3`), what is CPU utilization percentage (`0..100`, rounded to 1 decimal)?", round(100 * (1 - 0.8 ** 3), 1), 8),
                select("p_ot_props", f"Which statements on OS types (set {v+1}) are true?", [("Multiprogramming boosts CPU utilization by overlapping CPU bursts with I/O waits across jobs", True), ("Time-sharing extends multiprogramming with frequent timer-preemptive scheduling for low interactive response time", True), ("Hard real-time OSes rely heavily on unpredictable demand-paged swap disk space", False), ("Symmetric Multiprocessing (SMP) runs one OS across multiple tightly coupled cores sharing physical RAM", True)], v, 9),
                numeric("p_ot_resp", f"A time-sharing OS has `{10+v*5}` interactive users and uses quantum `q = 20` ms (`1` ms context switch). Worst-case time before a user's next turn (`(N - 1) * 21`) in ms?", (9 + v * 5) * 21, 10),
            ],
        )
    return (
        [
            choice("h_ot_resp_goal", f"What is the primary optimization metric of a time-sharing OS vs. a batch OS (case {v+1})?", "Time-sharing optimizes interactive response time; batch optimizes throughput/utilization", ["Batch optimizes mouse cursor latency", "Time-sharing ignores fairness", "Both ignore CPU utilization"], v, 1),
            choice("h_ot_hard_ex", f"Which application strictly requires a HARD real-time OS (variant {v+1})?", "Anti-lock braking controller (ABS) / pacemaker", ["Batch payroll report generator", "Video streaming buffer", "Web file server"], v, 2),
            numeric("h_ot_cpu_idle", f"If 1 job spends `70%` of its time waiting for I/O (`p = 0.7`), with `2` jobs multiprogrammed, what percentage of time are BOTH idle (`100 * 0.7^2`)?", 49, 3),
        ],
        [
            choice("h_ot_smp_vs_dist", f"How do tightly coupled (SMP) systems differ from loosely coupled (distributed) systems (case {v+1})?", "SMP shares common physical memory and system clock across cores; distributed nodes have private memory and communicate via network messages", ["SMP nodes communicate only over Ethernet", "Distributed nodes share one physical L1 cache", "SMP cannot run multi-threaded code"], v, 5),
            choice("h_ot_rt_swap", f"Why do hard real-time OSes avoid virtual memory demand paging to disk (variant {v+1})?", "Unbounded disk page-fault delays make worst-case execution time unpredictable and break deadline guarantees", ["Real-time CPUs lack registers", "Disks cannot store code", "Paging saves too much RAM"], v, 6),
            choice("h_ot_spool", f"In batch systems, what is SPOOLing (`Simultaneous Peripheral Operation On-Line`, case {v+1})?", "Buffering slow card/printer I/O onto fast disk so the CPU can overlap computation with reading/printing", ["Deleting old jobs", "Network packet routing", "Stack pointer spilling"], v, 4),
        ],
        [
            numeric("h_ot_rms_bound", f"In hard real-time Rate Monotonic Scheduling for `n=2` periodic tasks, Liu-Layland sufficient schedulability utilization bound is `2*(2^{1/2} - 1) ~ 0.828` (`82.8%`). For `n=1`, it is `100%`. What is total CPU utilization `%` of `(C1=1, P1=4)` + `(C2=2, P2=5)` (`25% + 40%`)?", 65, 8),
            select("h_ot_facts", f"Select true statements about OS classifications (variant {v+1}):", [("Interactive time-sharing relies on preemptive scheduling", True), ("Multiprogramming keeps multiple jobs in RAM simultaneously", True), ("Batch processing guarantees sub-millisecond interactive response", False), ("Cluster/distributed systems provide scalability and fault-tolerance across separate machines", True)], v, 9),
            numeric("h_ot_util3", f"If single-job I/O wait fraction is `p = 0.5`, what minimum integer number of concurrent jobs `n` pushes CPU utilization `1 - 0.5^n` strictly above `{85 if v==0 else (93 if v==1 else 96)}%`?", 3 + v, 10),
        ],
    )


def _page_faults(algo: str, frames: int, refs: list[int]) -> int:
    if algo == "FIFO":
        mem, q, faults = set(), [], 0
        for p in refs:
            if p not in mem:
                faults += 1
                if len(mem) == frames:
                    mem.remove(q.pop(0))
                mem.add(p)
                q.append(p)
        return faults
    if algo == "LRU":
        mem, order, faults = set(), [], 0
        for p in refs:
            if p in mem:
                order.remove(p)
                order.append(p)
            else:
                faults += 1
                if len(mem) == frames:
                    mem.remove(order.pop(0))
                mem.add(p)
                order.append(p)
        return faults
    # OPT
    mem, faults = set(), 0
    for i, p in enumerate(refs):
        if p not in mem:
            faults += 1
            if len(mem) == frames:
                vic = max(mem, key=lambda x: next((j for j in range(i + 1, len(refs)) if refs[j] == x), 10**9))
                mem.remove(vic)
            mem.add(p)
    return faults


def page_replacement(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    r1 = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1 + (v % 2)]
    r2 = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]  # classic Belady anomaly string!
    if split == "practice":
        return (
            [
                numeric("p_prp_fifo", f"`3` frames, FIFO on `[1, 2, 3, 4, 1, 2, {5+v}]`: count page faults.", _page_faults("FIFO", 3, [1, 2, 3, 4, 1, 2, 5 + v]), 1),
                choice("p_prp_opt_def", f"Which page replacement algorithm provably achieves the minimum possible number of page faults (case {v+1})?", "Belady's Optimal (OPT: replace page used farthest in the future)", ["FIFO", "LRU", "Clock"], v, 2),
                numeric("p_prp_lru", f"`3` frames, LRU on `[1, 2, 3, 1, 4, {2+v%2}]`: count page faults.", _page_faults("LRU", 3, [1, 2, 3, 1, 4, 2 + v % 2]), 3),
            ],
            [
                choice("p_prp_belady", f"What is Belady's anomaly in page replacement (case {v+1})?", "Giving a process MORE physical frames can paradoxically INCREASE page faults under non-stack policies like FIFO", ["LRU uses more RAM than OPT", "Optimal policy fails on loops", "Reference bits clear slowly"], v, 5),
                numeric("p_prp_opt", f"`3` frames, OPTIMAL on `{r1[:10]}`: count total page faults.", _page_faults("OPT", 3, r1[:10]), 6),
                choice("p_prp_clock", f"Why do real OSes implement Clock (Second-Chance) instead of exact timestamped LRU (variant {v+1})?", "Hardware MMU sets a single `reference` bit cheaply without updating a counter/list on every single memory reference", ["Exact LRU causes Belady's anomaly", "Clock achieves fewer faults than OPT", "Clock needs 0 page table bits"], v, 4),
            ],
            [
                numeric("p_prp_anom", f"Belady string `{r2}` under FIFO: compute `faults(4 frames) - faults(3 frames)` (`10 - 9 = 1`).", _page_faults("FIFO", 4, r2) - _page_faults("FIFO", 3, r2), 8),
                select("p_prp_props", f"Which statements on page replacement (set {v+1}) are true?", [("LRU and OPT are 'stack algorithms' satisfying the inclusion property (`resident_set(k) <= resident_set(k+1)`), so they NEVER suffer Belady's anomaly", True), ("FIFO can suffer Belady's anomaly", True), ("Second-chance / Clock clears reference bit `1 -> 0` and advances the hand until finding a `0`", True), ("Optimal replacement is implementable online without knowing future page accesses", False)], v, 9),
                numeric("p_prp_diff_fl", f"Trace full `{r1}` with `3` frames: compute `FIFO_faults - LRU_faults`.", _page_faults("FIFO", 3, r1) - _page_faults("LRU", 3, r1), 10),
            ],
        )
    return (
        [
            numeric("h_prp_fifo2", f"`3` frames, FIFO on `[2, 3, 2, 1, 5, 2, 4, {5+v%2}]`: count page faults.", _page_faults("FIFO", 3, [2, 3, 2, 1, 5, 2, 4, 5 + v % 2]), 2),
            choice("h_prp_stack", f"Which algorithms are immune to Belady's anomaly (stack algorithms, case {v+1})?", "LRU and Optimal (OPT)", ["FIFO and Random", "FIFO only", "None"], v, 1),
            numeric("h_prp_min_faults", f"In a reference string of length `12` visiting `{5+v}` distinct pages, what is the absolute minimum number of compulsory page faults (starting empty)?", 5 + v, 3),
        ],
        [
            numeric("h_prp_lru2", f"`3` frames, LRU on `[7, 0, 1, 2, 0, 3, 0, 4, {2+v%2}]`: count page faults.", _page_faults("LRU", 3, [7, 0, 1, 2, 0, 3, 0, 4, 2 + v % 2]), 5),
            numeric("h_prp_opt2", f"`3` frames, OPT on `[1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]`: count page faults.", _page_faults("OPT", 3, r2), 6),
            choice("h_prp_enh_clk", f"Enhanced Second-Chance (Clock) inspects `(reference_bit, dirty_bit)` pairs. Which `(R, D)` class is the BEST eviction candidate (variant {v+1})?", "`(0, 0)`: neither recently used nor dirty (needs no disk writeback)", ["`(1, 1)`", "`(0, 1)`", "`(1, 0)`"], v, 4),
        ],
        [
            numeric("h_prp_4f_lru", f"`4` frames, LRU on `{r2}`: count total page faults.", _page_faults("LRU", 4, r2), 8),
            select("h_prp_facts", f"Select true statements about page replacement policies (variant {v+1}):", [("In Second-Chance Clock, if all pages have `R=1`, the hand clears all `R` bits on a full sweep and evicts the starting entry", True), ("Counting-based LFU approximates frequency, though aging is needed so once-hot old pages don't linger forever", True), ("FIFO always beats LRU when loops exceed frame count by 1", False), ("OPT is guaranteed `<= LRU_faults` on every reference string and frame count", True)], v, 9),
            numeric("h_prp_opt_vs_lru", f"`3` frames on `[1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, {7+v%2}]`: compute `LRU_faults - OPT_faults`.", _page_faults("LRU", 3, [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7 + v % 2]) - _page_faults("OPT", 3, [1, 2, 3, 4, 2, 1, 5, 6, 2, 1, 2, 3, 7 + v % 2]), 10),
        ],
    )


def paging(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    pg_kb = 4 * (2 ** (v % 2))  # 4 KB or 8 KB
    pg_b = pg_kb * 1024
    if split == "practice":
        return (
            [
                numeric("p_pg_off", f"A paging system uses `{pg_kb}` KB (`{pg_b}`-byte) pages. How many offset bits `d` are in every address (`log2(page_size)`)?", pg_b.bit_length() - 1, 1),
                choice("p_pg_frag", f"Which fragmentation does pure fixed-size paging suffer from (case {v+1})?", "Internal fragmentation (only on the last page of a region, averaging `0.5 * page_size`)", ["External fragmentation between frames", "Both equally", "Neither"], v, 2),
                numeric("p_pg_trans", f"Page size = `1024` bytes. Page table maps `Page 0->Frame 5, Page 1->Frame 2, Page 2->Frame 7`. Logical address `{2050 + v}` (`Page 2, off {2+v}`) translates to what physical address?", 7 * 1024 + (2 + v), 3),
            ],
            [
                numeric("p_pg_pte_cnt", f"32-bit virtual address space (`2^{32}` B), `{4}` KB (`2^{12}` B) pages, `4`-byte PTE. How many MB (`1 MB = 2^{20}` B) does a flat single-level page table take per process (`2^{20} * 4 B`)?", 4, 5),
                choice("p_pg_2lvl", f"Why do 32-bit and 64-bit OSes use multi-level (hierarchical) page tables instead of flat contiguous page tables (variant {v+1})?", "To avoid allocating page-table memory for huge unused/unmapped regions of the virtual address space", ["To eliminate the TLB", "To shrink page offset bits", "To cause external fragmentation"], v, 6),
                numeric("p_pg_frames", f"Physical RAM is `{64*(2**v)}` MB (`2^{{26+{v}}}` B) with `4` KB (`2^{{12}}` B) pages. How many physical frame-number bits are needed in a PTE?", 14 + v, 4),
            ],
            [
                numeric("p_pg_split", f"36-bit virtual address, `8` KB (`2^{13}` B) page size, 2-level page table where `12` bits index outer table and remaining VPN bits index inner table. Compute inner-table index bit count (`36 - 13 - 12`).", 11, 8),
                select("p_pg_props", f"Which statements on paging (set {v+1}) are true?", [("Paging separates logical contiguity from physical contiguity, eliminating external fragmentation", True), ("Page offset bits stay identical between virtual and physical addresses", True), ("Larger page sizes always reduce internal fragmentation", False), ("Inverted page tables keep `O(physical_frames)` entries globally instead of per-process virtual entries", True)], v, 9),
                numeric("p_pg_4lvl", f"48-bit virtual address (`x86-64`), `4` KB pages, 4-level paging (`9+9+9+9+12 = 48`). Mapping `1` leaf data page across `{1+v}` independent processes (each with its own single `1`-page path across all 4 levels) allocates how many total page-table pages?", 4 * (1 + v), 10),
            ],
        )
    return (
        [
            numeric("h_pg_vpn_bits", f"In a 32-bit virtual address with `{4}` KB (`2^{12}` B) pages, how many bits belong to the Virtual Page Number (VPN)?", 20, 1),
            choice("h_pg_ext", f"Can a contiguous 16 KB virtual buffer span 4 non-adjacent physical RAM frames under paging (case {v+1})?", "Yes: the page table maps consecutive virtual pages to any 4 free physical frames", ["No, physical frames must also be contiguous", "Only in kernel space", "Only for read-only segments"], v, 2),
            numeric("h_pg_addr2", f"Page size = `4096` bytes. `Page 0->Frame 3, Page 1->Frame 8`. Logical address `{4100 + v * 4}` translates to physical address:", 8 * 4096 + (4 + v * 4), 3),
        ],
        [
            numeric("h_pg_ent_per_pg", f"A `4` KB (`4096`-byte) page holds `4`-byte page-table entries (`PTEs`). How many PTEs fit in one page-table page?", 1024, 4),
            choice("h_pg_inv", f"Why are inverted page tables (`1` entry per physical frame) attractive for 64-bit address spaces, and what is their lookup cost (case {v+1})?", "Dramatically shrinks page-table memory to `O(RAM)`, though requires hashing + chain traversal (assisted by TLB) instead of direct indexing", ["Requires `O(2^{52})` memory", "Eliminates offset bits", "Speeds up direct indexing"], v, 6),
            numeric("h_pg_3lvl_bits", f"32-bit address with `4` KB pages uses 2-level paging `[10 | 10 | 12]`. If only `1` outer page directory and `{2+v}` inner page tables are resident, how many KB of page-table memory are allocated (`4` KB per table)?", (3 + v) * 4, 5),
        ],
        [
            numeric("h_pg_avg_frag", f"For `{10+v}` independent segments/processes, each wasting on average half of a `4` KB page (`2` KB) in internal fragmentation, total expected internal fragmentation in KB?", 2 * (10 + v), 8),
            select("h_pg_facts", f"Select true statements about paging & page tables (variant {v+1}):", [("Page-table protection bits (`R/W/X/U`) enforce permissions per page", True), ("Valid bit in PTE detects unmapped virtual pages (segfault) or swapped-out pages (page fault)", True), ("A single-level page table requires fewer bytes when processes only map 1% of a 64-bit space", False), ("Larger page sizes shrink page-table size and boost TLB reach at the cost of higher internal fragmentation", True)], v, 9),
            numeric("h_pg_walk_time", f"A 3-level page table takes `1` RAM access per level + `1` final data access (`4` RAM accesses on TLB miss). With `100` ns RAM, how many ns does a TLB-miss memory access take (assuming TLB lookup negligible)?", 400, 10),
        ],
    )


def _sim_rr(bursts: list[int], q: int) -> tuple[float, float]:
    rem = list(bursts)
    n = len(rem)
    t = 0
    ct = [0] * n
    while any(r > 0 for r in rem):
        for i in range(n):
            if rem[i] > 0:
                run = min(q, rem[i])
                t += run
                rem[i] -= run
                if rem[i] == 0:
                    ct[i] = t
    tat = sum(ct) / n
    wt = sum(ct[i] - bursts[i] for i in range(n)) / n
    return tat, wt


def priority_round_robin(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_prr_starve", f"What is the major problem of strict static Priority Scheduling, and its standard fix (case {v+1})?", "Starvation of low-priority jobs; fixed by aging (gradually raising priority over wait time)", ["High throughput; fixed by dropping priorities", "Convoy effect only", "Deadlock"], v, 1),
                numeric("p_prr_rr_turn", f"Three jobs arrive at `t=0` with bursts `[6, 4, {2+v}]` under Round Robin (`q = 4`). What is the completion time of Job 1 (`burst 6`)?", 4 + 4 + min(4, 2 + v) + 2, 2),
                choice("p_prr_q", f"In Round Robin scheduling, as time quantum `q -> infinity`, Round Robin degenerates into (variant {v+1}):", "FCFS (First-Come, First-Served)", ["SJF", "LIFO", "Priority scheduling"], v, 3),
            ],
            [
                numeric("p_prr_rr_wt", f"Jobs `P1=5, P2=3, P3={4+v}` arrive at `t=0` (`q=3`): `P1(0..3), P2(3..6 done), P3(6..9), P1(9..11 done), P3(11..{11+1+v} done)`. Compute average waiting time rounded to 2 decimals.", round(_sim_rr([5, 3, 4 + v], 3)[1], 2), 5),
                choice("p_prr_q_small", f"Why should Round Robin quantum `q` not be made tiny (e.g. `0.1` ms when context switch takes `0.05` ms, case {v+1})?", "Context-switch overhead consumes a massive fraction of CPU time without proportional benefit", ["Jobs stop preempting", "Priority inversion occurs", "FIFO breaks"], v, 4),
                numeric("p_prr_prio", f"Priority scheduling (lower number = higher priority, non-preemptive, all arrive `t=0`): `(P1: burst=6, prio=3), (P2: burst=4, prio=1), (P3: burst={2+v}, prio=2)`. Average waiting time (`(0 + 4 + (4+2+v)) / 3`) rounded to 2 decimals?", round((0 + 4 + (4 + 2 + v)) / 3, 2), 6),
            ],
            [
                numeric("p_prr_ctx", f"Jobs `A` (`10` ms), `B` (`6` ms), and `C` (`{4+v}` ms) arrive at `t=0` under Round Robin (`q = 4` ms). How many total burst slices/dispatches run across all three jobs?", (10 + 3) // 4 + (6 + 3) // 4 + (4 + v + 3) // 4, 8),
                select("p_prr_props", f"Which statements on Priority & Round Robin scheduling (set {v+1}) are true?", [("Round Robin provides good interactive response time and prevents starvation", True), ("Priority inversion occurs when a high-priority thread waits on a lock held by a low-priority thread preempted by medium-priority threads (fixed via priority inheritance)", True), ("Preemptive priority scheduling can never experience starvation", False), ("Rule of thumb: roughly 80% of CPU bursts should finish within 1 Round Robin time quantum", True)], v, 9),
                numeric("p_prr_rr_exact", f"Jobs `[8, 4, {6+v}]` arrive at `t=0`, Round Robin `q = 4`. Compute exact average turnaround time rounded to 2 decimals.", round(_sim_rr([8, 4, 6 + v], 4)[0], 2), 10),
            ],
        )
    return (
        [
            choice("h_prr_preempt", f"Is Round Robin scheduling inherently preemptive or non-preemptive (case {v+1})?", "Preemptive (uses timer interrupt at quantum expiry)", ["Non-preemptive", "Always cooperative", "Offline only"], v, 1),
            numeric("h_prr_prio_wt", f"Non-preemptive priority (higher number = higher priority, all arrive `t=0`): `P1(burst=5, prio=2)`, `P2(burst={3+v}, prio=5)`, `P3(burst=4, prio=1)`. What is `P3`'s waiting time?", (3 + v) + 5, 2),
            choice("h_prr_aging", f"How does aging fix starvation in static priority scheduling (variant {v+1})?", "Gradually increases the priority of processes waiting in the ready queue for a long time", ["Deletes low-priority processes", "Halves time quantum", "Makes scheduling non-preemptive"], v, 3),
        ],
        [
            numeric("h_prr_rr_turn2", f"Jobs `[5, 5, {5+v}]` arrive at `t=0` under Round Robin `q=5`: compute average turnaround time rounded to 2 decimals.", round(_sim_rr([5, 5, 5 + v], 5)[0], 2), 4),
            choice("h_prr_inv", f"What fixes classic Priority Inversion (Mars Pathfinder bug, case {v+1})?", "Priority Inheritance Protocol (lock holder temporarily inherits waiting high-priority thread's priority)", ["Switching to FCFS globally", "Increasing quantum", "Removing locks"], v, 6),
            numeric("h_prr_ctx_pct", f"Round Robin quantum `q = 19` ms and context switch takes `1` ms (`20` ms total per turn). What percentage of CPU time is overhead (`100 * 1 / 20`)?", 5, 5),
        ],
        [
            numeric("h_prr_preempt_prio", f"Preemptive Priority (lower number = higher prio): `P1(arr=0, burst=6, prio=3)`, `P2(arr=2, burst={3+v}, prio=1)`, `P3(arr=4, burst=2, prio=2)`. `P1` runs `0..2` (`rem=4`), `P2` runs `2..5+v`, `P3` runs `5+v..7+v`, `P1` finishes `7+v..11+v`. What is `P1`'s waiting time (`completion - burst`)?", (11 + v) - 6, 8),
            select("h_prr_facts", f"Select true statements about Priority & Round Robin (variant {v+1}):", [("In Round Robin with `n` ready jobs and quantum `q`, each job waits at most `(n-1)*q` CPU time between turns", True), ("Preemptive Priority immediately switches away from a running job when a higher-priority job becomes ready", True), ("Making Round Robin quantum smaller always reduces total turnaround time", False), ("Context-switch time adds directly to effective turnaround without doing useful user work", True)], v, 9),
            numeric("h_prr_rr_avg", f"Jobs `[7, 4, {5+v}]` arrive at `t=0` with `q = 3`. Compute exact average waiting time rounded to 2 decimals.", round(_sim_rr([7, 4, 5 + v], 3)[1], 2), 10),
        ],
    )


def process_concept(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_pc_prog", f"How does a 'process' differ from a 'program' (case {v+1})?", "A program is a passive executable file on disk; a process is an active running instance with `PC`, registers, stack, heap, and OS state", ["They are identical", "A process lives only on disk", "A program has a PID"], v, 1),
                choice("p_pc_states", f"In the 5-state process model, what state does a process enter when it calls blocking `read()` on a disk/socket (variant {v+1})?", "Waiting / Blocked", ["Ready", "Terminated", "New"], v, 2),
                choice("p_pc_pcb", f"Which OS data structure stores a process's PID, saved registers, `PC`, open files, and memory map across context switches (case {v+1})?", "Process Control Block (PCB)", ["Translation Lookaside Buffer (TLB)", "ALU Control ROM", "MBR"], v, 3),
            ],
            [
                choice("p_pc_trans", f"When a timer interrupt preempts a running process (without I/O blocking, case {v+1}), its state transitions directly from:", "Running -> Ready", ["Running -> Blocked", "Ready -> Blocked", "Blocked -> Running"], v, 4),
                choice("p_pc_io_done", f"When disk I/O finishes for a blocked process, its state moves from Blocked/Waiting to (variant {v+1}):", "Ready (NOT directly to Running, until scheduler dispatches it)", ["Running immediately bypassing Ready", "New", "Terminated"], v, 5),
                numeric("p_pc_fork", f"A program executes `fork(); fork(); fork();` sequentially (ignoring `if` failures). Including the original parent, how many total processes exist at the end (`2^3`)?", 8, 6),
            ],
            [
                numeric("p_pc_fork_var", f"A process runs `for(int i=0; i<{3 + v%2}; i++) fork();`. How many TOTAL processes (parent + descendants) are created (`2^n`)?", 2 ** (3 + v % 2), 8),
                select("p_pc_props", f"Which statements on processes & PCBs (set {v+1}) are true?", [("A process memory image comprises text, initialized/uninitialized data, heap (grows up), and stack (grows down)", True), ("Context switching saves the outgoing process's CPU state into its PCB and restores the incoming process's PCB", True), ("A blocked process jumps directly to `Running` the moment I/O completes even if another process holds the CPU", False), ("Zombie processes retain their exit status in the process table until reaped by parent's `wait()`", True)], v, 9),
                numeric("p_pc_fork_and", f"Evaluate `fork(); if (fork() == 0) fork();` (case {v+1}). Including the original parent, how many total processes execute?", 6, 10),
            ],
        )
    return (
        [
            choice("h_pc_heap_stk", f"In a standard process virtual memory layout, which two segments grow toward each other dynamically (case {v+1})?", "Heap (upward) and Stack (downward)", ["Text and Data", "PCB and Text", "BSS and Stack"], v, 1),
            choice("h_pc_sched", f"When a process moves from `Ready` to `Running`, which OS action happened (variant {v+1})?", "CPU scheduler dispatched it (context switch)", ["I/O completed", "Process exited", "`fork()` called"], v, 2),
            numeric("h_pc_fork2", f"Executing `fork(); fork();` (2 sequential calls) produces how many NEW child processes (excluding the original parent, `4 - 1`)?", 3, 3),
        ],
        [
            choice("h_pc_zomb", f"What is the difference between a Zombie process and an Orphan process in UNIX (case {v+1})?", "A Zombie has terminated while parent hasn't called `wait()`; an Orphan is still running after its parent exited (adopted by `init`/`PID 1`)", ["Orphans have finished executing", "Zombies consume 100% CPU", "They are identical"], v, 5),
            choice("h_pc_ctx", f"Why is context-switching between two threads of the SAME process generally faster than between two separate processes (variant {v+1})?", "Threads share the same virtual address space (no CR3/page-table switch or TLB flush needed)", ["Threads have no registers or stack", "Threads bypass kernel mode always", "Processes have no PCB"], v, 6),
            numeric("h_pc_fork_if", f"`if (fork() > 0) fork();`: parent spawns C1, parent enters `if` and spawns C2; C1 skips `if`. Total processes including parent?", 3, 4),
        ],
        [
            numeric("h_pc_ctx_ovh", f"With `{10+v*5}` context switches in `100` ms where each switch takes `0.2` ms, what percentage of CPU time remains for useful user work?", 100 - 0.2 * (10 + v * 5), 8),
            select("h_pc_facts", f"Select true statements about processes & state transitions (variant {v+1}):", [("Every process has its own private address space (unless explicitly shared via `mmap`/IPC)", True), ("`exec()` replaces the current process's code/data image without changing its PID", True), ("A single-core CPU can have multiple processes in the `Running` state simultaneously", False), ("Context switch time is pure system overhead performing no user work", True)], v, 9),
            numeric("h_pc_tree", f"Parent `p0` runs `fork(); fork(); if (getpid() != p0) fork();` (variant {v+1}). Including `p0`, how many total processes are running at the end?", 7, 10),
        ],
    )


def protection_access_matrix(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_pa_axes", f"In Lampson's Access Matrix protection model, what do the rows and columns represent (case {v+1})?", "Rows = protection domains (subjects); Columns = protected objects (files, devices, domains)", ["Rows = CPU cores; Columns = cache lines", "Rows = page numbers; Columns = offsets", "Rows = PIDs; Columns = instructions"], v, 1),
                choice("p_pa_acl_cap", f"How do Access Control Lists (ACLs) vs. Capability Lists decompose the Access Matrix (variant {v+1})?", "ACL decomposes by column (attached to each object); Capability list decomposes by row (held by each domain)", ["ACL decomposes by row; Capability by column", "Both decompose by row", "Neither stores rights"], v, 2),
                numeric("p_pa_cell", f"A protection Access Matrix has `5` domains and `{6+v}` objects. How many cells exist in the matrix?", 5 * (6 + v), 3),
            ],
            [
                choice("p_pa_least", f"What is the Principle of Least Privilege in OS protection (case {v+1})?", "Programs and users should operate using only the minimum set of rights required to accomplish their task", ["Give every process root rights for speed", "Share one password globally", "Switch domains every instruction"], v, 4),
                choice("p_pa_revok", f"Why is revoking a single user's access right generally easier with ACLs than with decentralized Capabilities (variant {v+1})?", "An ACL stores all permissions centrally on the object itself, whereas capabilities may have been copied and scattered across subjects", ["ACLs cannot copy rights", "Capabilities live on disk only", "ACLs encrypt RAM"], v, 5),
                choice("p_pa_switch", f"How is domain switching modeled cleanly inside the Access Matrix (case {v+1})?", "Domains themselves appear as columns (objects) carrying the `switch` right", ["Only via reboot", "Using `R/W/X` bits on stacks", "By deleting rows"], v, 6),
            ],
            [
                choice("p_pa_conf", f"What does the `copy` flag (`*`) on an access right (e.g. `read*`) allow in an Access Matrix (set {v+1})?", "The holding domain may copy that right (`read`) into another domain's cell for the same object", ["The object is duplicated on disk", "The right auto-deletes after use", "Grants kernel mode"], v, 8),
                select("p_pa_props", f"Which statements on protection domains & the Access Matrix (set {v+1}) are true?", [("ACL checks who can access an object by scanning that object's column entry", True), ("A capability acts like an unforgeable ticket granting access to whoever possesses it", True), ("Capabilities automatically check global matrix columns on every presentation without OS/crypto protection", False), ("UNIX `setuid` temporarily switches a process's effective protection domain during execution of a binary", True)], v, 9),
                numeric("p_pa_sparsity", f"An Access Matrix has `100` domains and `{50+v*10}` objects (`100 * N` cells), of which only `300` cells are non-empty. How many empty cells are wasted in a naive dense 2D array (`100*N - 300`)?", 100 * (50 + v * 10) - 300, 10),
            ],
        )
    return (
        [
            choice("h_pa_acl", f"Storing `(user/domain, rights)` pairs directly inside a file's metadata inode implements which decomposition of the Access Matrix (case {v+1})?", "Access Control List (ACL — per-object column)", ["Capability list (per-domain row)", "Lock-key scheme", "Global dense matrix"], v, 1),
            choice("h_pa_cap_forge", f"Why can't ordinary user processes construct arbitrary Capability tokens in memory (variant {v+1})?", "Capabilities must be unforgeable (protected inside kernel space, tagged memory, or cryptographic MACs)", ["They are 1 bit wide", "Users have no memory", "ACLs prevent reading"], v, 2),
            numeric("h_pa_unix", f"Classic UNIX file permissions (`rwx` for `owner, group, others`) compress ACL entries into how many permission bits (`3 * 3`)?", 9, 3),
        ],
        [
            choice("h_pa_owner", f"In Access Matrix semantics, what does the `owner` right on an object allow (case {v+1})?", "Adding or removing any access rights in that object's column", ["Switching CPU cores", "Formatting RAM", "Bypassing user mode"], v, 4),
            choice("h_pa_lockkey", f"How does the Lock-Key hybrid protection mechanism work (variant {v+1})?", "Each object holds bit-pattern locks; each domain holds matching keys checked on access (combining easy revocation with capability speed)", ["Uses physical padlocks", "Sorts matrices", "Deletes capabilities on read"], v, 5),
            choice("h_pa_confused", f"Which security vulnerability arises when a privileged service uses its own higher authority to act on a caller-supplied path without checking the caller's right (case {v+1})?", "The Confused Deputy problem (better prevented by passing explicit capabilities than ambient ACL identity)", ["Belady's anomaly", "Thrashing", "Priority inversion"], v, 6),
        ],
        [
            choice("h_pa_ctrl", f"In Lampson's matrix, `control` right on Domain `D_j` inside `D_i`'s cell allows `D_i` to (variant {v+1}):", "Remove or modify access rights anywhere in row `D_j`", ["Read disk sectors directly", "Disable interrupts", "Bypass `owner` rights on external domains"], v, 8),
            select("h_pa_facts", f"Select true statements about Access Matrix protection (variant {v+1}):", [("Access Matrix separates protection *policy* (what rights exist) from *mechanism* (how enforcement works)", True), ("Capability systems naturally avoid the Confused Deputy problem by pairing object reference with authority", True), ("Naive dense Access Matrices are memory-efficient for sparse real-world OSes with millions of files", False), ("Domain switching (`switch`) allows controlled privilege transitions across procedure calls", True)], v, 9),
            numeric("h_pa_rights", f"Suppose `owner` has `r,w,x`, `group` has `r,x`, `others` has `r` (`0754` in octal? Wait `rwx=7, r-x=5, r--=4` -> `754`!). What 3-digit decimal octal-mode (`chmod` style) represents `rwxr-x--{'x' if v%2==1 else '-'}` (`751` vs `750`)?", 751 if v % 2 == 1 else 750, 10),
        ],
    )


def raid(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    d = 4 + (v % 3)  # 4, 5, 6 disks
    if split == "practice":
        return (
            [
                choice("p_rd_r0", f"What does RAID 0 provide and what is its fault tolerance (case {v+1})?", "Block-level striping for maximum performance/capacity, with ZERO redundancy (`0` disk failures tolerated)", ["Full mirroring, tolerates 1 failure", "Parity striping, tolerates 1 failure", "Double parity, tolerates 2 failures"], v, 1),
                numeric("p_rd_r1_cap", f"A RAID 1 (mirrored) array uses `2` disks of `4` TB each (`+{v}` TB each). Usable storage capacity in TB?", 4 + v, 2),
                numeric("p_rd_r5_cap", f"A RAID 5 (single distributed parity) array has `{d+1}` disks of `2` TB each. Usable capacity in TB (`(N - 1) * 2`)?", 2 * d, 3),
            ],
            [
                choice("p_rd_r5_vs_r4", f"Why does RAID 5 outperform RAID 4 on concurrent small random writes (case {v+1})?", "RAID 5 distributes parity blocks across ALL disks instead of bottlenecking every write on one dedicated parity disk", ["RAID 5 uses no parity", "RAID 4 uses mirroring", "RAID 5 tolerates 2 disk failures"], v, 5),
                numeric("p_rd_r6_cap", f"A RAID 6 (dual parity) array uses `{d+2}` disks of `3` TB each (`tolerates 2 disk failures`). Usable storage capacity in TB (`(N - 2) * 3`)?", 3 * d, 4),
                choice("p_rd_small_wr", f"In RAID 5, updating a single small block without rewriting the whole stripe requires how many disk I/Os (`read-modify-write`, variant {v+1})?", "4 I/Os: read old data, read old parity, write new data, write new parity", ["1 I/O", "2 I/Os", "8 I/Os"], v, 6),
            ],
            [
                numeric("p_rd_r10_cap", f"A RAID 10 (stripe of mirrors) uses `{8}` disks (`4` mirrored pairs) of `{2+v}` TB each. Usable capacity in TB?", 4 * (2 + v), 8),
                select("p_rd_props", f"Which statements on RAID levels (set {v+1}) are true?", [("RAID 5 tolerates any 1 disk failure; RAID 6 tolerates any 2 simultaneous disk failures", True), ("RAID 10 combines mirroring and striping for fast random writes and `50%` capacity overhead", True), ("RAID 5 can recover data after 2 simultaneous disk failures", False), ("Parity in RAID 5 is computed via bitwise XOR across corresponding data blocks", True)], v, 9),
                numeric("p_rd_xor", f"RAID 5 4-disk stripe holds `D0=0x12 (18)`, `D1=0x25 (37)`, `D2={10+v}`. What decimal byte must parity `P = D0 ^ D1 ^ D2` store?", 18 ^ 37 ^ (10 + v), 10),
            ],
        )
    return (
        [
            choice("h_rd_r1_fail", f"In a 2-disk RAID 1 mirror, how many disk failures can the array survive without data loss (case {v+1})?", "1 disk failure", ["0 disk failures", "2 disk failures", "Unlimited"], v, 1),
            numeric("h_rd_r0_cap", f"A RAID 0 array stripes across `{d}` disks of `3` TB each. Total usable capacity in TB?", 3 * d, 2),
            choice("h_rd_min5", f"What is the minimum number of disks required for a standard RAID 5 array (variant {v+1})?", "3 disks", ["2 disks", "4 disks", "5 disks"], v, 3),
        ],
        [
            numeric("h_rd_r5_eff", f"A RAID 5 array has `5` identical disks (`N=5`). What percentage of raw disk capacity is usable (`(5-1)/5 * 100`)?", 80, 4),
            choice("h_rd_r6_min", f"What is the minimum number of disks needed for RAID 6 (`2` parity blocks + at least `2` data blocks, case {v+1})?", "4 disks", ["2 disks", "3 disks", "6 disks"], v, 5),
            choice("h_rd_hole", f"What is the 'RAID 5 write hole' on sudden power loss (variant {v+1})?", "Data and parity updates occur non-atomically, leaving a stripe's parity inconsistent with data on reboot if a second failure occurs", ["Disk sectors shrink", "Mirrors desync in RAID 0", "BIOS cannot boot"], v, 6),
        ],
        [
            numeric("h_rd_r10_surv", f"RAID 10 with `4` mirrored pairs (`8` disks): `1` disk fails in Mirror Pair A, and `1` disk fails in Mirror Pair B (`2` total failures, different pairs!). Does data remain 100% intact (`1`=yes, `0`=no)?", 1, 8),
            select("h_rd_facts", f"Select true statements about RAID (variant {v+1}):", [("Rebuilding a failed large multi-TB disk in RAID 5 stresses remaining drives and risks an unrecoverable read error (`URE`), motivating RAID 6", True), ("RAID 0 improves throughput with zero fault tolerance (reliability is worse than a single disk)", True), ("RAID 1+0 (`RAID 10`) suffers the 4-I/O read-modify-write parity penalty on small writes", False), ("If `D1` fails in RAID 5, `D1` is reconstructed by XORing `D0 ^ D2 ^ ... ^ P`", True)], v, 9),
            numeric("h_rd_recover", f"In a 4-disk RAID 5 stripe (`D0, D1, D2, P`), `D0={15+v}`, `D2=42`, `P=55`, and `D1` disk failed! Reconstruct decimal value of `D1` (`D0 ^ D2 ^ P`).", (15 + v) ^ 42 ^ 55, 10),
        ],
    )


def _fcfs_avg(bursts: list[int], arrs: list[int]) -> tuple[float, float]:
    t = 0
    tat, wt = [], []
    for a, b in sorted(zip(arrs, bursts)):
        if t < a:
            t = a
        wt.append(t - a)
        t += b
        tat.append(t - a)
    return sum(wt) / len(wt), sum(tat) / len(tat)


def scheduling_criteria(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sc_tat", f"How is a process's Turnaround Time defined (case {v+1})?", "`Completion_Time - Arrival_Time` (total time from submission to completion)", ["Time spent waiting in ready queue only", "Time to first output", "CPU burst length only"], v, 1),
                choice("p_sc_resp", f"What distinguishes Response Time from Waiting Time (variant {v+1})?", "Response time is `First_Run_Time - Arrival_Time` (time until first response); Waiting time is total time spent sitting in the ready queue", ["They are always identical", "Response time includes completion", "Waiting time excludes preemption delays"], v, 2),
                numeric("p_sc_calc_wt", f"A job arrives at `t=2`, completes at `t={15+v}`, and had total CPU burst `5` (0 I/O). What is `Turnaround_Time + Waiting_Time`?", (13 + v) + (8 + v), 3),
            ],
            [
                numeric("p_sc_fcfs", f"Three jobs arrive at `t=0`: `P1=6, P2=4, P3={2+v}` under FCFS. Average waiting time (`(0 + 6 + 10) / 3`) rounded to 2 decimals?", round((0 + 6 + 10) / 3, 2), 4),
                choice("p_sc_sjf", f"Which scheduling algorithm provably minimizes average waiting time for a static batch arriving together (case {v+1})?", "SJF (Shortest Job First / SRTF when preemptive with arrivals)", ["FCFS", "Round Robin", "LIFO"], v, 5),
                choice("p_sc_convoy", f"What is the 'convoy effect' under FCFS scheduling (variant {v+1})?", "Many short CPU/I/O-bound jobs pile up waiting behind one long CPU-bound job, hurting average waiting time and device utilization", ["Threads starve under SJF", "Quantum becomes too small", "TLB misses increase"], v, 6),
            ],
            [
                numeric("p_sc_srtf", f"Preemptive SJF (SRTF): `P1(arr=0, burst=8)`, `P2(arr=1, burst=4)`, `P3(arr=2, burst={2+v%2})`. `P1(0..1, rem=7)`, `P2(1..2, rem=3)`, `P3` (`2+v%2 <= 3` -> runs `2..4+v%2`!), `P2` finishes `3` (`4+v%2..7+v%2`), `P1` finishes `7` (`7+v%2..14+v%2`). Compute `P1` waiting time (`completion - 0 - 8`)!", (7 + v % 2) - 1, 8),
                select("p_sc_props", f"Which statements on CPU scheduling criteria (set {v+1}) are true?", [("Turnaround time = Waiting time + Execution/Service time (for pure CPU jobs)", True), ("Interactive systems prioritize minimizing Response Time variance and tail latency", True), ("Maximizing throughput and minimizing response time are identical goals requiring no trade-off", False), ("SRTF (preemptive SJF) minimizes average waiting time across arbitrary arrival times", True)], v, 9),
                numeric("p_sc_arr_fcfs", f"FCFS with staggered arrivals: `P1(arr=0, b=5)`, `P2(arr=2, b=3)`, `P3(arr=4, b={4+v})`. Compute exact average turnaround time rounded to 2 decimals.", round(_fcfs_avg([5, 3, 4 + v], [0, 2, 4])[1], 2), 10),
            ],
        )
    return (
        [
            choice("h_sc_min_max", f"In CPU scheduler design, which criteria do we seek to MINIMIZE (case {v+1})?", "Turnaround time, waiting time, and response time", ["CPU utilization and throughput", "Fairness", "Throughput only"], v, 1),
            numeric("h_sc_tat_ex", f"Process arrives at `t=3`, starts running at `t=5`, blocks once for 0 ms, completes at `t={14+v}`. What is its turnaround time?", 11 + v, 2),
            choice("h_sc_thru", f"What does 'throughput' measure in CPU scheduling (variant {v+1})?", "Number of processes completed per unit time", ["Time to finish one process", "Percentage of idle cycles", "Size of ready queue"], v, 3),
        ],
        [
            numeric("h_sc_sjf_avg", f"Static jobs arriving at `t=0`: `[8, 3, {5+v}, 2]`. Optimal non-preemptive SJF average waiting time (`sum waits / 4`) rounded to 2 decimals?", (lambda bs: round(sum(sum(bs[:i]) for i in range(len(bs))) / len(bs), 2))(sorted([8, 3, 5 + v, 2])), 5),
            choice("h_sc_pre_vs_non", f"Under non-preemptive scheduling, when can a running process yield the CPU (case {v+1})?", "Only when it terminates or voluntarily blocks (e.g. I/O or `yield`)", ["Whenever a timer tick arrives", "Whenever a higher-priority job enters ready queue", "Every 10 ms"], v, 4),
            choice("h_sc_pred", f"Since OS schedulers cannot see future CPU burst length `t_n`, SJF estimates `tau_{{n+1}}` using (variant {v+1}):", "Exponential moving average `alpha * t_n + (1 - alpha) * tau_n`", ["Worst-case upper bound only", "Page table size", "Random number"], v, 6),
        ],
        [
            numeric("h_sc_ema", f"Exponential averaging `tau_{{n+1}} = 0.5 * t_n + 0.5 * tau_n`: start `tau_0 = 10`, observed `t_0 = 6`, `t_1 = {8+v*4}`. Compute `tau_2`.", 0.5 * (8 + v * 4) + 0.5 * (0.5 * 6 + 0.5 * 10), 8),
            select("h_sc_facts", f"Select true statements about scheduling criteria (variant {v+1}):", [("Context switching too frequently lowers throughput (overhead) while lowering response time up to a point", True), ("In non-preemptive batch execution (`arr=0`), Response Time equals Waiting Time", True), ("FCFS achieves optimal minimum average waiting time on arbitrary workloads", False), ("Fairness ensures every ready process gets an equitable share without starvation", True)], v, 9),
            numeric("h_sc_sjf_stagger", f"Non-preemptive SJF: `P1(arr=0, b=7)`, `P2(arr=2, b=4)`, `P3(arr=4, b=1)`. `P1` finishes at `7`, then `P3` (`7..8`) runs before `P2` (`8..12`)! Compute total waiting time across all 3 (`0 + (8-2) + (7-4) = 9`, `+{v}`? Exact `9`!).", 9, 10),
        ],
    )


def segmentation(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_sg_view", f"How does segmentation match the programmer's logical view of memory (case {v+1})?", "Divides a program into variable-sized logical regions (`code, stack, heap, data`) rather than arbitrary uniform pages", ["Splits code blindly every 4 KB", "Uses 1 flat block", "Eliminates all addresses"], v, 1),
                numeric("p_sg_trans", f"Segment table: `Seg 0(Base=1000, Lim=400)`, `Seg 1(Base=3500, Lim=800)`, `Seg 2(Base=6000, Lim=500)`. Logical address `(Seg=1, Offset={220+v*20})` translates to what physical address?", 3720 + v * 20, 2),
                choice("p_sg_fault", f"If `Offset >= Limit` in a segment reference `(s, d)`, the MMU raises (variant {v+1}):", "A hardware trap (segmentation fault / addressing error)", ["A page replacement", "Silent modulo wrapping", "External compaction"], v, 3),
            ],
            [
                choice("p_sg_frag", f"Pure segmentation (without paging) eliminates internal fragmentation inside segments, yet suffers from (case {v+1}):", "External fragmentation (variable-sized segments leave holes between allocations)", ["Internal fragmentation of 4 KB pages", "Fixed 1-byte segments", "No protection bits"], v, 5),
                choice("p_sg_share", f"How can two processes share a read-only code library cleanly under segmentation (variant {v+1})?", "Both processes point a segment-table entry to the same `(Base, Limit)` physical segment with `Read+Exec` protection", ["Copy code into every stack", "Use `Limit = 0`", "Disable MMU"], v, 4),
                numeric("p_sg_bits", f"A 32-bit segmented system supports up to `256` (`2^8`) segments per process (`s=8` bits). How many bits remain for the intra-segment offset (`max segment size = 2^{24}` B)?", 24, 6),
            ],
            [
                numeric("p_sg_check_many", f"Table: `S0(Base=1200, Lim=400)`, `S1(Base=4000, Lim=200)`, `S2(Base=8000, Lim=700)`. Evaluate `(S0, 399)`, `(S1, 200)`, `(S2, {100+v*50})`: how many trap (`1`), and what is the physical address of `(S2, {100+v*50})`?", 8100 + v * 50, 8),
                select("p_sg_props", f"Which statements on segmentation & segmented paging (set {v+1}) are true?", [("Each Segment Table Entry holds `(Base, Limit)` plus protection bits (`R/W/X`)", True), ("Paged segmentation (e.g. Multics, x86-32) pages each logical segment to eliminate external fragmentation", True), ("Pure segmentation suffers from zero fragmentation of any kind", False), ("Checking `offset < limit` provides per-segment bounds safety", True)], v, 9),
                numeric("p_sg_paged_seg", f"In paged segmentation (`Multics`), virtual address is `(seg s, page p, offset d)`: `s` indexes segment table -> points to page table for segment `s` -> `p` indexes page table -> frame `f` + `d`. If `page_size = 4096`, `Seg 1`'s page 2 is at `Frame 12`. Physical address of `(Seg 1, Page 2, Offset {80+v})`?", 12 * 4096 + 80 + v, 10),
            ],
        )
    return (
        [
            choice("h_sg_two_part", f"What two components form a logical address under pure segmentation (case {v+1})?", "`(segment_number, offset)`", ["`(frame_number, valid_bit)`", ["`(PID, priority)`"][0], "`(cylinder, sector)`"], v, 1),
            numeric("h_sg_phys", f"`Seg 3` has `Base = 24000, Limit = 1500`. What physical address corresponds to `(3, {450+v*30})`?", 24450 + v * 30, 2),
            choice("h_sg_trap_cond", f"Hardware trap occurs in segment translation when (variant {v+1}):", "`offset >= limit` (or invalid/protection mismatch)", ["`offset < limit`", "`base > offset`", "`limit > 4096`"], v, 3),
        ],
        [
            choice("h_sg_grow", f"Why is separating Stack and Heap into distinct segments beneficial (case {v+1})?", "Each can grow/shrink independently with distinct `Limit` checks and permissions (e.g. non-executable stack/heap)", ["Reduces segment table to 1 entry", "Removes MMU", "Avoids stack frames"], v, 5),
            choice("h_sg_x86_64", f"How did 64-bit `x86-64` treat classic segmentation relative to 32-bit `x86` (variant {v+1})?", "Flattened most segment bases (`CS/DS/ES/SS`) to 0 in 64-bit long mode, relying primarily on 4/5-level paging (keeping `FS/GS` for TLS)", ["Expanded segmentation to 1000 levels", "Dropped paging completely", "Made segments 1 KB max"], v, 6),
            numeric("h_sg_max_sz", f"If a logical address splits as `4`-bit segment selector + `20`-bit offset (`24`-bit address), what is the maximum number of segments per process (`2^4`)?", 16, 4),
        ],
        [
            numeric("h_sg_bounds", f"Segment table: `S0(1000, 300)`, `S1(5000, 600)`, `S2(9000, 400)`. Sum of physical addresses of valid accesses `(S0, 100)` and `(S2, {50+v*10})` (`(1100) + (9050+v*10)`)?", 10150 + v * 10, 8),
            select("h_sg_facts", f"Select true statements about segmentation (variant {v+1}):", [("Segmentation supports logical unit-level protection (`code` read+exec, `data` read+write)", True), ("Unlike paging, segments have variable lengths stored explicitly via `Limit`", True), ("In pure segmentation, `offset` bits simply concatenate onto `base` without addition", False), ("Combining segmentation with paging keeps logical modularity while using fixed physical frames", True)], v, 9),
            numeric("h_sg_tlb_cost", f"With STBR/STLR in memory (no TLB), a pure segmented memory read takes `1` access for the segment table entry + `1` access for the target byte = `2` RAM accesses. At `80 + v*5` ns per RAM access, how many ns total?", 2 * (80 + v * 5), 10),
        ],
    )


def tlb(v: int, split: str) -> tuple[list[Item], list[Item], list[Item]]:
    if split == "practice":
        return (
            [
                choice("p_tlb_what", f"What is a Translation Lookaside Buffer (TLB, case {v+1})?", "A small, fast associative hardware cache storing recent `(VPN -> PFN)` page-table translations", ["A disk swap buffer", "The L1 data cache", "An ALU branch predictor"], v, 1),
                numeric("p_tlb_eat", f"TLB lookup = `1` ns, RAM access = `100` ns, TLB hit ratio `alpha = 0.90` (`90%`). Single-level page table (so TLB miss = 1 PT read + 1 data read = `200` ns). Compute EAT (`0.9*(1+100) + 0.1*(1+200)`) in ns?", 111.0, 2),
                choice("p_tlb_search", f"How is a TLB searched on every memory reference (variant {v+1})?", "In parallel across entries (fully or set-associative CAM lookup by VPN)", ["Linearly in software", "Via binary tree in DRAM", "Only on page faults"], v, 3),
            ],
            [
                numeric("p_tlb_eat2", f"TLB lookup = `0` ns (overlapped with L1), RAM = `{80+v*10}` ns, `alpha = 0.95`. 1-level PT. Compute EAT (`0.95 * RAM + 0.05 * 2 * RAM`) in ns?", round(1.05 * (80 + v * 10), 2), 4),
                choice("p_tlb_ctx", f"What happens to TLB entries on a process context switch WITHOUT Address-Space Identifiers (`ASIDs`, case {v+1})?", "The TLB must be flushed (invalidated) because different processes map identical VPNs to different physical frames", ["TLB automatically expands", "Nothing needs flushing", "Kernel deletes RAM"], v, 5),
                numeric("p_tlb_reach", f"A TLB has `64` entries and `4` KB (`4096` B) pages. What is the TLB reach (maximum RAM directly covered without TLB misses) in KB (`64 * 4`)?", 256, 6),
            ],
            [
                numeric("p_tlb_2lvl_eat", f"TLB lookup = `2` ns, RAM = `100` ns, `2`-level page table (`TLB miss` requires `2` PT reads + `1` data read = `300` ns), TLB hit rate `alpha = 0.98`. Compute EAT (`0.98*102 + 0.02*302`) in ns?", round(0.98 * 102 + 0.02 * 302, 2), 8),
                select("p_tlb_props", f"Which statements on TLBs (set {v+1}) are true?", [("ASID (Address Space ID) tags allow TLB entries from multiple processes to coexist across context switches without flushing", True), ("Huge pages (`2 MB` or `1 GB`) dramatically expand TLB reach for large-memory workloads", True), ("A TLB miss always implies a page fault (page not in RAM)", False), ("TLB shootdown invalidates stale TLB entries across other CPU cores when shared page mappings change", True)], v, 9),
                numeric("p_tlb_huge", f"A `{64*(2**v)}`-entry TLB maps `2` MB (`2048` KB) huge pages. What is the TLB reach in MB?", 64 * (2 ** v) * 2, 10),
            ],
        )
    return (
        [
            choice("h_tlb_miss_vs_pf", f"Does a TLB miss mean the requested page is swapped out on disk (case {v+1})?", "No: most TLB misses find the valid PTE right in main-memory page tables (hardware or OS walk, NO disk I/O)", ["Yes, every TLB miss is a page fault", "Only for read-only pages", "Only on multi-core CPUs"], v, 1),
            numeric("h_tlb_eat_simple", f"TLB lookup = `5` ns, RAM = `100` ns, `alpha = 0.80` (`80%` hit), 1-level page table. Compute EAT in ns (`0.8*(5+100) + 0.2*(5+200)`).", 125.0, 2),
            choice("h_tlb_asid", f"What is the benefit of storing an ASID / PCID tag in each TLB entry (variant {v+1})?", "Avoids flushing the entire TLB on every process context switch", ["Increases page size", "Replaces L2 cache", "Eliminates valid bits"], v, 3),
        ],
        [
            numeric("h_tlb_reach2", f"A `128`-entry TLB with `{8 * (1 + v%2)}` KB pages has what TLB reach in KB (`128 * page_KB`)?", 128 * (8 * (1 + v % 2)), 4),
            choice("h_tlb_vipt", f"Why do many L1 caches use Virtually Indexed, Physically Tagged (`VIPT`) lookup alongside the TLB (case {v+1})?", "Allows indexing the L1 cache sets using page-offset bits IN PARALLEL with TLB translation, hiding TLB latency", ["Skips tag checking", "Eliminates physical addresses", "Allows L1 misses to bypass RAM"], v, 6),
            numeric("h_tlb_3lvl", f"TLB lookup = `1` ns, RAM = `100` ns, `3`-level page table (`3` PT reads + `1` data read = `400` ns on miss), `alpha = 0.90`. Compute EAT in ns (`0.9*101 + 0.1*401`).", 131.0, 5),
        ],
        [
            numeric("h_tlb_gain", f"With `0` ns overlapped TLB, `100` ns RAM, `2`-level PT (`300` ns miss): raising TLB hit rate from `90%` to `99%` reduces EAT from `120` ns to `102` ns. How many ns saved per memory access (`18`)?", 18, 8),
            select("h_tlb_facts", f"Select true statements about the TLB (variant {v+1}):", [("Every TLB entry caches a `(VPN -> PFN)` mapping along with protection/dirty/ASID bits", True), ("Without a TLB, every instruction fetch and data read/write would require `1 + levels` extra RAM accesses", True), ("TLBs typically hold millions of entries like main DRAM page tables", False), ("On a page permission change or unmap, the OS must invalidate the matching TLB entry (`invlpg`)", True)], v, 9),
            numeric("h_tlb_shoot", f"Suppose a 2D array loop strides by `4096` bytes (`1` page per step) for `{40+v*5}` steps on a `32`-entry cold TLB (no prefetch). How many compulsory TLB misses occur?", 40 + v * 5, 10),
        ],
    )


SKILLS = {
    "contiguous_allocation": contiguous_allocation,
    "demand_paging": demand_paging,
    "disk_scheduling": disk_scheduling,
    "disk_structure": disk_structure,
    "frame_allocation_thrashing": frame_allocation_thrashing,
    "logical_physical_addresses": logical_physical_addresses,
    "multilevel_queue_scheduling": multilevel_queue_scheduling,
    "os_objectives": os_objectives,
    "os_types": os_types,
    "page_replacement": page_replacement,
    "paging": paging,
    "priority_round_robin": priority_round_robin,
    "process_concept": process_concept,
    "protection_access_matrix": protection_access_matrix,
    "raid": raid,
    "scheduling_criteria": scheduling_criteria,
    "segmentation": segmentation,
    "tlb": tlb,
}
