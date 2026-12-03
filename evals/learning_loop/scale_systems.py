"""Original deterministic systems MCQs for thin first-week prerequisite pools."""

from __future__ import annotations

from hashlib import sha256

SKILLS = {
    "c_file_open_close": "common",
    "c_file_text_io": "common",
    "c_error_handling": "common",
    "c_string_char_arrays": "common",
    "computer_registers": "cs",
    "thread_synchronization": "cs",
}
FORMS = {
    "c_file_open_close": ("open_mode", "stream_lifecycle", "append_position", "close_effect"),
    "c_file_text_io": ("format_conversion", "line_reading", "write_semantics", "eof_boundary"),
    "c_error_handling": ("sentinel_check", "resource_cleanup", "partial_failure", "error_order"),
    "c_string_char_arrays": ("terminator_index", "capacity_check", "copy_boundary", "mutation_trace"),
    "computer_registers": ("fetch_trace", "register_transfer", "pc_update", "memory_operand"),
    "thread_synchronization": ("mutex_invariant", "condition_wait", "lost_wakeup", "lock_scope"),
}


def _case(skill: str, form: int, variant: int, seed: int):
    """Return a fresh stem, computed key, misconception choices, and derivation."""
    n = variant + 1 + seed * 3
    ready = f"ready_{n}"
    cases = {
        "c_file_open_close": [
            (
                f"Which mode opens existing report_{n}.txt with read-only access?",
                "r",
                ["w (truncate or create)", "a (write at end)", "r+ (read and write)"],
                "Mode r permits reading without writes; w truncates, a writes, and r+ permits writes.",
            ),
            (
                f"Which mode adds new entries at the end of log_{n}.txt while preserving its old contents?",
                "a",
                ["w (truncate first)", "r (read only)", "r+ (writes begin at the current position)"],
                "Mode a preserves contents and directs writes to the end; r+ does not guarantee append position.",
            ),
            (
                f"Which mode replaces all contents of output_{n}.txt?",
                "w",
                ["a (preserve and append)", "r (read only)", "r+ (preserve old contents)"],
                "Mode w creates or truncates the file, which replaces all contents.",
            ),
            (
                f"Stream {n} was opened successfully and its final I/O is complete. What next?",
                "Call fclose once and stop using the stream.",
                [
                    "Keep using it after fclose.",
                    "Call fclose only when opening failed.",
                    "Call fclose repeatedly until it returns nonzero.",
                ],
                "Release a successful stream with one fclose; do not use it afterward.",
            ),
        ],
        "c_file_text_io": [
            (
                f"For int count={n} and double value={n}.5, which fprintf format writes both with a newline?",
                '"%d %.1f\\n"',
                ['"%f %d\\n"', '"%d %d\\n"', '"%d %.1f"'],
                "The conversions match int then double, and the final \\n is a newline.",
            ),
            (
                f"An incoming line may have {n + 16} characters. Which call reads safely from fp into char buf[16]?",
                "fgets(buf, sizeof buf, fp)",
                ['fscanf(fp, "%s", buf)', "fputs(buf, fp)", "fgets(buf, 16, stdin)"],
                "fgets reads from fp and limits input to the buffer capacity, including terminator space; fscanf %s has no width limit.",
            ),
            (
                f"Which statement about fputs(text_{n}, fp) is correct?",
                "It writes text to fp and adds no newline.",
                [
                    "It reads a line from fp.",
                    "It always appends a newline.",
                    "It writes the address of text as digits.",
                ],
                "fputs outputs the string to the stream; it does not add a newline.",
            ),
            (
                f"A file has {n} whitespace-separated integers. Which loop stops when conversion fails?",
                'while (fscanf(fp, "%d", &x) == 1)',
                ["while (!feof(fp)) read_one();", 'if (fscanf(fp, "%d", x) == 1)', 'while (fscanf(fp, "%d", &x) != 0)'],
                "A successful %d conversion returns 1; EOF or malformed input stops the loop.",
            ),
        ],
        "c_error_handling": [
            (
                f'For input_{n}.txt, fopen(path, "r") returns NULL. What must happen before using the stream?',
                "Handle the failure and do not use the stream.",
                ["Pass NULL to fprintf.", "Assume an empty file was opened.", "Call fclose(NULL) and continue."],
                "NULL means opening failed; handle it before any stream operation.",
            ),
            (
                f"A function opens input_{n}.txt successfully, then detects malformed data. Which cleanup is correct?",
                "Close the opened stream, then return an error.",
                [
                    "Return immediately and leak the stream.",
                    "Use the stream after reporting failure.",
                    "Close an unrelated stream instead.",
                ],
                "Release acquired resources on every exit path before returning failure.",
            ),
            (
                f"A loop reads {n} records; conversion fails on the next one. What should it do?",
                "Stop and report malformed or incomplete input.",
                [
                    "Reuse the previous record as newly read.",
                    "Process uninitialized fields.",
                    "Retry forever without consuming input.",
                ],
                "A failed conversion produces no valid new record; do not process stale data.",
            ),
            (
                f"For output_{n}.txt, which order safely handles a possibly failed fopen before fprintf?",
                "Check fp != NULL, then write; otherwise handle the error.",
                [
                    "Write first, then check fp.",
                    "Check fp only after fclose.",
                    "Assume a non-NULL pointer guarantees every write.",
                ],
                "Check the open result before use; also inspect fprintf's return for write errors.",
            ),
        ],
        "c_string_char_arrays": [
            (
                f'char s[{n + 2}] = "{"x" * n}"; what is strlen(s)?',
                str(n),
                [str(n + 1), str(n + 2), "0"],
                f"The {n} visible characters precede the null byte; strlen counts only those characters.",
            ),
            (
                f"A destination has capacity {n + 2}, and the source has {n + 1} characters. Does the destination fit the full C string?",
                "Yes: source characters plus one terminator fit.",
                [
                    "No: a C string requires a separate length byte.",
                    "No: capacity must be twice the source length.",
                    "Yes: strcpy grows the destination automatically.",
                ],
                "A C string needs one extra byte for '\\0'; n+1 characters plus one byte fit in n+2.",
            ),
            (
                f"fgets(buf, {n + 2}, fp) uses a buffer of that size. What is the maximum payload before its terminator?",
                str(n + 1),
                [str(n + 2), str(n), "Unlimited"],
                "fgets reads at most size-1 payload characters so it can append '\\0'.",
            ),
            (
                f"Starting with char s[8] = \"cat\";, after s[1] = '\\0' in case {n}, what string is represented?",
                "c",
                ["cat", "ca", "an empty string"],
                "The new terminator at index 1 ends the string after its first character.",
            ),
        ],
        "computer_registers": [
            (
                f"Fetch starts at PC={100 + n}; memory holds LOAD 240; instruction size is 4 bytes. After fetch, what are IR and PC?",
                f"IR=LOAD 240; PC={104 + n}",
                [f"IR={100 + n}; PC={100 + n}", f"IR=LOAD 240; PC={100 + n}", f"IR=240; PC={104 + n}"],
                "Fetch copies the instruction into IR and advances PC by four bytes.",
            ),
            (
                f"LOAD address {200 + n}; memory there contains {7 + n}. What receives the loaded value?",
                f"MDR first receives {7 + n}; then AC receives {7 + n}.",
                [
                    f"MAR receives {7 + n}; AC is unchanged.",
                    f"PC receives {7 + n}; MDR is unchanged.",
                    f"IR becomes {7 + n}; AC is unchanged.",
                ],
                "MAR holds the address; MDR carries fetched data which LOAD transfers to AC.",
            ),
            (
                f"A byte-addressed PC is {300 + 4 * n}; an instruction is 4 bytes. What is PC after fetch increment?",
                str(304 + 4 * n),
                [str(300 + 4 * n), str(301 + 4 * n), "the value read from AC"],
                "The fetch step advances PC by one 4-byte instruction.",
            ),
            (
                f"STORE writes AC={9 + n} to address {400 + n}. Which pair carries address and data?",
                f"MAR={400 + n}; MDR={9 + n}.",
                [
                    f"MAR={9 + n}; MDR={400 + n}.",
                    "IR holds the address and performs the write.",
                    "PC is overwritten with the AC value.",
                ],
                "MAR carries the target address and MDR carries the data being written.",
            ),
        ],
        "thread_synchronization": [
            (
                f"Two threads increment shared x from {n}. Which section prevents a lost update?",
                "Lock mutex; read x; write x+1; unlock mutex.",
                [
                    "Read x; lock; write old x+1; unlock.",
                    "Lock; read x; unlock; write x+1.",
                    "Read and write x without a shared lock.",
                ],
                "Protect the entire read-modify-write with the same mutex.",
            ),
            (
                f"A consumer waits for ready_{n} while holding mutex m. Which condition-variable pattern is correct?",
                f"while (!{ready}) pthread_cond_wait(&cv, &m);",
                [
                    "if (!ready) sleep(1);",
                    "while (!ready) pthread_cond_signal(&cv);",
                    "Unlock m, test ready, then wait without reacquiring it.",
                ],
                "cond_wait atomically releases m while waiting and reacquires it; the predicate is rechecked in a loop.",
            ),
            (
                f"A producer updates ready_{n} and signals cv. What prevents a lost wakeup around the consumer's check and wait?",
                "Both predicate update and check-to-wait use the same mutex.",
                [
                    "Signal before updating ready and use no mutex.",
                    "Use if and assume signals are remembered.",
                    "Use a different mutex in producer and consumer.",
                ],
                "The shared mutex makes predicate testing and transition to waiting atomic against the producer update.",
            ),
            (
                f"A thread reads and modifies shared counter c_{n}. When should it unlock?",
                "After the complete read-modify-write operation.",
                [
                    "Immediately after reading, before writing.",
                    "Before reading the counter.",
                    "Only in another thread after it finishes.",
                ],
                "Hold the lock for the full protected operation so another thread cannot interleave.",
            ),
        ],
    }
    return cases[skill][form]


def _row(skill: str, slot: int, seed: int) -> dict:
    form, variant = divmod(slot, 3)
    stem, key, distractors, solution = _case(skill, form, variant, seed)
    choices = [key, *distractors]
    if len(set(choices)) != 4:
        raise ValueError(f"non-unique options: {skill} slot {slot}")
    shift = sha256(f"scale-systems-order-v1:{seed}:{skill}:{slot}".encode()).digest()[0] % 4
    options = choices[shift:] + choices[:shift]
    return {
        "id": f"g_scale_systems_{skill}_s{seed}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[options.index(key)],
        "solution": solution,
        "wrong_answer_explanations": {choice: f"{choice} is incorrect. {solution}" for choice in distractors},
        "reasoning_form": f"{skill}_{FORMS[skill][form]}",
        "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {
            "kind": "original",
            "reference": f"PRD v2 04f §§2-4; skill anchor seed_data/kg/{SKILLS[skill]}/kg_skills.json#{skill}",
            "quote": False,
        },
        "needs_figure": False,
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return 72 seeded MCQs grouped by exact KG graph values."""
    if not isinstance(seed, int) or seed < 0:
        raise TypeError("seed must be a nonnegative integer")
    groups = {"common": [], "cs": []}
    for skill, graph in SKILLS.items():
        groups[graph].extend(_row(skill, slot, seed) for slot in range(12))
    return groups


def generate_distinct_cases(seed: int = 0) -> dict[str, list[dict]]:
    """Keep one example when the variants change labels alone."""
    substantive_slots = {
        "c_string_char_arrays": (*range(9), 9),
        "computer_registers": tuple(range(12)),
    }
    return {
        graph: [
            _row(skill, slot, seed)
            for skill, owner in SKILLS.items()
            if graph == owner
            for slot in substantive_slots.get(skill, (0, 3, 6, 9))
        ]
        for graph in ("common", "cs")
    }
