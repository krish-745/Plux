"""Deterministic introductory OS process questions for QB-01.

``generate(seed)`` returns twelve original MCQs: four each on shared-program
identity, event-driven process states, and per-process saved progress. For
example, ``generate(0)`` includes a process-pair question, a scheduler event
trace, and a two-process instruction-progress trace.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Iterable

FAMILY = "process_concept"
VERSION = 1
GRAPH = "cs"
SKILL = "process_concept"
SOURCE_PATH = "bank/notes/course_foundations/os_scheduling.md"
SOURCE_TITLE = "Process scheduling and response time"
FORMS = (
    "shared_program_identity",
    "event_state_classification",
    "per_process_progress",
)
EXPORT_OFFSETS = (0, 1, 2, 3)
_LETTERS = "ABCD"

_STATES = ("READY", "RUNNING", "BLOCKED", "TERMINATED")
_STATE_DESCRIPTIONS = {
    "READY": "waiting for CPU time",
    "RUNNING": "currently using the CPU",
    "BLOCKED": "waiting for a requested event",
    "TERMINATED": "finished execution",
}
_EVENT_LABELS = {
    "create": "created",
    "dispatch": "dispatched to the CPU",
    "quantum_expired": "time slice expired",
    "io_request": "requested I/O",
    "io_complete": "I/O completed",
    "exit": "finished execution",
}
_TRANSITIONS = {
    "NEW": {"create": "READY"},
    "READY": {"dispatch": "RUNNING"},
    "RUNNING": {
        "quantum_expired": "READY",
        "io_request": "BLOCKED",
        "exit": "TERMINATED",
    },
    "BLOCKED": {"io_complete": "READY"},
    "TERMINATED": {},
}


def _rng(form: str, seed: int, stream: str) -> random.Random:
    tag = f"{FAMILY}.{form}@{VERSION}#{seed}/{stream}".encode("utf-8")
    return random.Random(int.from_bytes(hashlib.sha256(tag).digest(), "big"))


def _program_case(seed: int) -> dict:
    rng = _rng(FORMS[0], seed, "data")
    pid_a, pid_b = rng.sample(("P14", "P27", "P53", "P81", "P96"), 2)
    program = rng.choice(("editor", "worker", "reporter", "indexer"))
    pc_a = rng.randint(2, 17)
    pc_b = rng.randint(2, 17)
    while pc_b == pc_a:
        pc_b = (pc_b % 16) + 2
    state_a = rng.choice(("RUNNING", "READY", "BLOCKED"))
    state_b = rng.choice(("READY", "BLOCKED")) if state_a == "RUNNING" else "RUNNING"
    return {
        "pid_a": pid_a,
        "pid_b": pid_b,
        "program_a": program,
        "program_b": program,
        "pc_a": pc_a,
        "pc_b": pc_b,
        "state_a": state_a,
        "state_b": state_b,
    }


def _solve_program_case(case: dict) -> str:
    """Return the identity conclusion from the process record fields."""
    if (
        case["pid_a"] != case["pid_b"]
        and case["program_a"] == case["program_b"]
        and (case["pc_a"], case["state_a"]) != (case["pc_b"], case["state_b"])
    ):
        return "distinct_processes_same_program"
    return "invalid_case"


def _check_program_case(case: dict, conclusion: str) -> bool:
    """Independently check process identity and per-process state distinction."""
    records_are_distinct = case["pid_a"] != case["pid_b"]
    code_is_shared = case["program_a"] == case["program_b"]
    execution_records_differ = (
        case["pc_a"] != case["pc_b"] or case["state_a"] != case["state_b"]
    )
    return (
        conclusion == "distinct_processes_same_program"
        and records_are_distinct
        and code_is_shared
        and execution_records_differ
    )


def _event_case(seed: int) -> dict:
    rng = _rng(FORMS[1], seed, "data")
    pid = rng.choice(("P12", "P34", "P56", "P78", "P90"))
    target = rng.choice(_STATES)
    events = ["create"]
    if rng.choice((False, True)):
        events.extend(("dispatch", "io_request", "io_complete"))
    for _ in range(rng.randint(1, 3)):
        events.extend(("dispatch", "quantum_expired"))
    if target == "RUNNING":
        events.append("dispatch")
    elif target == "BLOCKED":
        events.extend(("dispatch", "io_request"))
    elif target == "TERMINATED":
        events.extend(("dispatch", "exit"))
    return {"pid": pid, "events": tuple(events)}


def _simulate_event_trace(events: Iterable[str]) -> tuple[str, tuple[str, ...]]:
    """Solve with the versioned transition table and return the state trace."""
    state = "NEW"
    trace = []
    for event in events:
        next_state = _TRANSITIONS.get(state, {}).get(event)
        if next_state is None:
            raise ValueError(f"Invalid process event {event!r} while {state}")
        state = next_state
        trace.append(state)
    return state, tuple(trace)


def _check_event_trace(events: Iterable[str], claimed_state: str) -> bool:
    """Verify a trace with a separate explicit simulator, not the solve table."""
    state = "NEW"
    for event in events:
        if event == "create" and state == "NEW":
            state = "READY"
        elif event == "dispatch" and state == "READY":
            state = "RUNNING"
        elif event == "quantum_expired" and state == "RUNNING":
            state = "READY"
        elif event == "io_request" and state == "RUNNING":
            state = "BLOCKED"
        elif event == "io_complete" and state == "BLOCKED":
            state = "READY"
        elif event == "exit" and state == "RUNNING":
            state = "TERMINATED"
        else:
            return False
    return state == claimed_state


def _progress_case(seed: int) -> dict:
    rng = _rng(FORMS[2], seed, "data")
    pid_a, pid_b = rng.sample(("P21", "P43", "P65", "P87", "P98"), 2)
    first_run = rng.randint(1, 6)
    second_run = rng.randint(1, 6)
    resumed_run = rng.randint(1, 6)
    second_next = second_run
    if second_next == first_run + resumed_run:
        second_next = (second_next % 6) + 1
    second_run = second_next
    events = (
        ("dispatch", pid_a),
        ("execute", pid_a, first_run),
        ("quantum_expired", pid_a),
        ("dispatch", pid_b),
        ("execute", pid_b, second_run),
        ("quantum_expired", pid_b),
        ("dispatch", pid_a),
        ("execute", pid_a, resumed_run),
    )
    return {
        "pid_a": pid_a,
        "pid_b": pid_b,
        "program": rng.choice(("worker", "editor", "indexer")),
        "first_run": first_run,
        "second_run": second_run,
        "resumed_run": resumed_run,
        "events": events,
    }


def _simulate_progress(case: dict) -> tuple[int, str, int, str]:
    """Replay the toy CPU event stream, maintaining a separate PC per PID."""
    pids = (case["pid_a"], case["pid_b"])
    positions = {pid: 0 for pid in pids}
    states = {pid: "READY" for pid in pids}
    running = None
    for event in case["events"]:
        kind, pid, *payload = event
        if kind == "dispatch":
            if running is not None or states[pid] != "READY":
                raise ValueError("Toy scheduler dispatched a process that was not ready")
            running = pid
            states[pid] = "RUNNING"
        elif kind == "execute":
            amount = payload[0]
            if running != pid or amount < 1:
                raise ValueError("Only the running process can advance its instruction position")
            positions[pid] += amount
        elif kind == "quantum_expired":
            if running != pid:
                raise ValueError("Only the running process can be preempted")
            states[pid] = "READY"
            running = None
        else:
            raise ValueError(f"Unknown toy scheduler event: {kind}")
    return (
        positions[case["pid_a"]],
        states[case["pid_a"]],
        positions[case["pid_b"]],
        states[case["pid_b"]],
    )


def _check_progress(case: dict, claimed: tuple[int, str, int, str]) -> bool:
    """Rebuild PCs by counting execute records and states from the event ledger."""
    pids = (case["pid_a"], case["pid_b"])
    completed = {pid: 0 for pid in pids}
    states = {pid: "READY" for pid in pids}
    cpu_owner = None
    for event in case["events"]:
        kind, pid, *payload = event
        if kind == "dispatch":
            if cpu_owner is not None or states[pid] != "READY":
                return False
            cpu_owner = pid
            states[pid] = "RUNNING"
        elif kind == "execute":
            if cpu_owner != pid or not payload or payload[0] < 1:
                return False
            completed[pid] += payload[0]
        elif kind == "quantum_expired":
            if cpu_owner != pid:
                return False
            cpu_owner = None
            states[pid] = "READY"
        else:
            return False
    rebuilt = (
        completed[case["pid_a"]],
        states[case["pid_a"]],
        completed[case["pid_b"]],
        states[case["pid_b"]],
    )
    return rebuilt == claimed and cpu_owner == case["pid_a"]


def _snapshot_text(pid_a: str, pid_b: str, snapshot: tuple[int, str, int, str]) -> str:
    pc_a, state_a, pc_b, state_b = snapshot
    return (
        f"{pid_a}: next instruction {pc_a}, {state_a}; "
        f"{pid_b}: next instruction {pc_b}, {state_b}."
    )


def _render_options(form: str, seed: int, options: list[tuple[str, str, str]], key: str) -> dict:
    """Shuffle keyed option records on a versioned independent RNG stream."""
    ordered = list(options)
    _rng(form, seed, "options").shuffle(ordered)
    if len(ordered) != 4 or len({text for _, text, _ in ordered}) != 4:
        raise ValueError(f"{form} seed {seed} must have four distinct options")
    labels = [option_key for option_key, _, _ in ordered]
    if labels.count(key) != 1:
        raise ValueError(f"{form} seed {seed} does not have exactly one keyed option")
    return {
        "options": [text for _, text, _ in ordered],
        "answer": _LETTERS[labels.index(key)],
        "distractor_reasons": [reason for _, _, reason in ordered],
    }


def _base_item(form: str, seed: int, *, question_text: str, solution: str, checked_by: str) -> dict:
    variant_id = f"fam:{FAMILY}.{form}@{VERSION}#{seed}"
    return {
        "id": f"g_{FAMILY}_{form}_v{VERSION}_{seed:04d}",
        "family": FAMILY,
        "graph": GRAPH,
        "reasoning_form": form,
        "form_id": f"{FAMILY}.{form}@v{VERSION}#{seed}",
        "format": "mcq",
        "question_text": question_text,
        "solution": solution,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "source": {
            "title": SOURCE_TITLE,
            "path": SOURCE_PATH,
            "section": "process states and saved execution state",
            "authorship": "project",
            "variant_id": variant_id,
            "version": VERSION,
            "seed": seed,
            "reasoning_form": form,
        },
        "checked_by": checked_by,
        "needs_figure": False,
    }


def _shared_program_item(seed: int) -> dict:
    form = FORMS[0]
    case = _program_case(seed)
    key = _solve_program_case(case)
    if not _check_program_case(case, key):
        raise ValueError(f"{form} seed {seed} failed its independent identity check")
    pid_a, pid_b = case["pid_a"], case["pid_b"]
    question = (
        f"The OS has records for {pid_a} and {pid_b}; both were started from the same "
        f"program, {case['program_a']}. {pid_a} is {case['state_a']} with next instruction "
        f"{case['pc_a']}, while {pid_b} is {case['state_b']} with next instruction "
        f"{case['pc_b']}. Which statement best describes these records?"
    )
    correct = (
        "They are distinct process instances running the same program; each has its own "
        "process ID, state, and saved instruction position."
    )
    solution = (
        f"{pid_a} and {pid_b} have different process IDs and different execution records, "
        f"even though both use {case['program_a']}. The program is the shared code; each "
        "process is an execution with its own state and saved progress."
    )
    options = [
        (key, correct, ""),
        (
            "one_process",
            "They are one process because a program can have only one active execution.",
            "A program can be loaded by more than one process; process identity is tracked separately.",
        ),
        (
            "different_programs",
            "They must be different programs because their saved instruction positions differ.",
            "Different execution state does not turn one shared program into different program code.",
        ),
        (
            "shared_progress",
            "The OS stores one shared instruction position for every execution of this program.",
            "Each process keeps its own execution progress even when the program code is shared.",
        ),
    ]
    item = _base_item(
        form,
        seed,
        question_text=question,
        solution=solution,
        checked_by="process_identity_and_record_invariants",
    )
    item.update(_render_options(form, seed, options, key))
    return item


def _event_state_item(seed: int) -> dict:
    form = FORMS[1]
    case = _event_case(seed)
    state, trace = _simulate_event_trace(case["events"])
    if not _check_event_trace(case["events"], state):
        raise ValueError(f"{form} seed {seed} failed its independent event replay")
    log = " → ".join(_EVENT_LABELS[event] for event in case["events"])
    definitions = "; ".join(f"{name} = {_STATE_DESCRIPTIONS[name]}" for name in _STATES)
    question = (
        f"A toy OS records this event log for process {case['pid']}: {log}. "
        f"Use these state meanings: {definitions}. What state is the process in after the last event?"
    )
    solution_steps = ["NEW"]
    solution_steps.extend(trace)
    solution = (
        f"Starting at NEW, replaying the events gives {' → '.join(solution_steps)}. "
        f"The final state is {state}: {_STATE_DESCRIPTIONS[state]}."
    )
    options = [
        (
            name,
            f"{name} — {_STATE_DESCRIPTIONS[name]}.",
            "" if name == state else f"The event sequence does not leave the process in {name}.",
        )
        for name in _STATES
    ]
    item = _base_item(
        form,
        seed,
        question_text=question,
        solution=solution,
        checked_by="transition_table_vs_independent_event_replay",
    )
    item.update(_render_options(form, seed, options, state))
    return item


def _progress_item(seed: int) -> dict:
    form = FORMS[2]
    case = _progress_case(seed)
    snapshot = _simulate_progress(case)
    if not _check_progress(case, snapshot):
        raise ValueError(f"{form} seed {seed} failed its independent event-ledger check")
    pid_a, pid_b = case["pid_a"], case["pid_b"]
    first, second, resumed = case["first_run"], case["second_run"], case["resumed_run"]
    rendered_events = (
        f"dispatch {pid_a}; {pid_a} executes {first}; its time slice expires; "
        f"dispatch {pid_b}; {pid_b} executes {second}; its time slice expires; "
        f"dispatch {pid_a}; {pid_a} executes {resumed}"
    )
    question = (
        f"Two process instances run the same {case['program']} program. Each starts READY at "
        f"instruction 0. In this one-CPU toy trace, {rendered_events}. Each execute event "
        "advances only that process's instruction position, and an expired time slice saves "
        "the process's position before it returns to READY. What should the OS record now, "
        f"for {pid_a} followed by {pid_b}?"
    )
    solution = (
        f"{pid_a} executed {first} instructions, was preempted, then executed {resumed} more, "
        f"so its next instruction is {first} + {resumed} = {snapshot[0]} and it is RUNNING. "
        f"{pid_b} advanced its own position by {second}, so it remains at instruction "
        f"{snapshot[2]} and is READY after its time slice expired."
    )
    wrongs = [
        ("lost_progress", (first, "RUNNING", second, "READY"), "This forgets the saved progress from the first run."),
        (
            "shared_instruction_pointer",
            (snapshot[0], "RUNNING", snapshot[0], "READY"),
            "Processes share program code, not one shared instruction pointer.",
        ),
        (
            "swapped_states",
            (snapshot[0], "READY", second, "RUNNING"),
            "The last dispatch and execute events leave the first process running.",
        ),
    ]
    options = [("saved_snapshot", snapshot, "")]
    options.extend(wrongs)
    rendered = [
        (key, _snapshot_text(pid_a, pid_b, value), reason)
        for key, value, reason in options
    ]
    item = _base_item(
        form,
        seed,
        question_text=question,
        solution=solution,
        checked_by="scheduler_replay_vs_independent_process_ledger",
    )
    item.update(_render_options(form, seed, rendered, "saved_snapshot"))
    return item


_BUILDERS = {
    FORMS[0]: _shared_program_item,
    FORMS[1]: _event_state_item,
    FORMS[2]: _progress_item,
}


def candidate(form: str, seed: int) -> dict:
    """Build one versioned candidate for ``form`` and ``seed``."""
    if form not in _BUILDERS:
        raise ValueError(f"Unknown process reasoning form: {form}")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be an integer")
    return _BUILDERS[form](seed)


def generate(seed: int = 0) -> list[dict]:
    """Return twelve deterministic candidates, four per reasoning form."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be an integer")
    return sorted(
        (
            candidate(form, seed + offset)
            for form in FORMS
            for offset in EXPORT_OFFSETS
        ),
        key=lambda item: item["id"],
    )


def jsonl_bytes(seed: int = 0) -> bytes:
    """Serialize a generated form with stable UTF-8 JSONL bytes."""
    return b"".join(
        (json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        for item in generate(seed)
    )
