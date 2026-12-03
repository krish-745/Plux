"""Focused contract checks for quick_band3_c13."""

import json
from collections import Counter
from collections import deque
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c13.gen import CASES, FAMILY, generate

ROOT = Path(__file__).resolve().parent


def test_generated_rows_match_stored_rows_and_contract():
    generated = generate(0)
    stored = [json.loads(line) for line in (ROOT / "out" / f"{FAMILY}.jsonl").read_text().splitlines()]
    assert sorted(generated, key=lambda row: row["id"]) == stored
    assert len(generated) == 24
    assert len({row["id"] for row in generated}) == len(generated)
    assert len({row["question_text"] for row in generated}) == len(generated)
    assert all(not check_item(row) for row in generated)
    counts = Counter((row["tests"][0]["skill"], "hard" if row["difficulty_raw"] == 12 else "medium") for row in generated)
    assert counts == Counter({pair: 3 for pair in CASES})
    for row in generated:
        hard = row["difficulty_raw"] == 12
        assert row["difficulty_parts"] == ({"concepts": 3, "length": 3, "insight": 3, "calculation": 3} if hard else
                                            {"concepts": 2, "length": 2, "insight": 2, "calculation": 2})
        assert row["tolerance"] == 0
        assert row["answer"] == row["key_receipt"]["value"]
        assert row["answer_value"] == float(row["answer"])
        assert "independent:" in row["key_receipt"]["method"]
        assert set(row["hint"]) == {"nudge", "step"}


def test_independent_hand_checks_cover_all_targeted_computations():
    items = generate(0)
    for (skill, band), cases in CASES.items():
        rows = [row for row in items if row["tests"][0]["skill"] == skill and
                ("hard" if row["difficulty_raw"] == 12 else "medium") == band]
        recomputed = [_recompute(skill, band, i, case[1]) for i, case in enumerate(cases, 1)]
        assert [float(row["answer"]) for row in rows] == [float(value) for value in recomputed]


def _distances(vertex_count, edges, start):
    graph = [[] for _ in range(vertex_count)]
    for left, right in edges:
        graph[left].append(right)
        graph[right].append(left)
    distance = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbor in graph[current]:
            if neighbor not in distance:
                distance[neighbor] = distance[current] + 1
                queue.append(neighbor)
    return distance


def _reachable(objects, edges, roots):
    graph = {name: [] for name in objects}
    for source, target in edges:
        graph[source].append(target)
    found = set(roots)
    stack = list(roots)
    while stack:
        for child in graph[stack.pop()]:
            if child not in found:
                found.add(child)
                stack.append(child)
    return found


def _recompute(skill, band, number, inputs):
    if skill == "mux_demux" and band == "hard":
        if number == 1:
            source, first_stage, final = inputs
            return max(max(source[:2]) + first_stage[0], max(source[2:]) + first_stage[1]) + final
        if number == 2:
            index, delays, wire = inputs
            bits = f"{index:03b}"
            return wire + sum(stage[int(bit)] for stage, bit in zip(delays, bits, strict=True))
        bank, local, bank_delays, local_delays, wire_in, wire_out = inputs
        return wire_in + bank_delays[bank] + local_delays[local] + wire_out
    if skill == "os_objectives":
        if number == 1:
            a, b = inputs
            return abs((2*a[0] + a[1] - a[2]/10) - (2*b[0] + b[1] - b[2]/10))
        if number == 2:
            a, b = inputs
            return abs((3*a[0] + 2*a[1] - a[2]) - (3*b[0] + 2*b[1] - b[2]))
        a, b = inputs
        return abs((4*a[0] + 3*a[1] - a[2]/5) - (4*b[0] + 3*b[1] - b[2]/5))
    if skill == "os_types":
        if number == 1:
            users, quantum, switch, _deadline = inputs
            return users * (quantum + switch)
        if number == 2:
            _cpu_a, _cpu_b, switch, jobs = inputs
            return switch * jobs
        return int(sum(execution / period for execution, period in inputs) <= 1)
    if skill == "parallel_performance_metrics":
        if number == 1:
            serial, parallel = inputs
            return serial / parallel
        if number == 2:
            serial_percent, processors = inputs
            # Normalize to processor_count × 100 work units so slices are integral.
            sequential_time = serial_percent * processors
            parallel_time = 100 - serial_percent
            return Fraction(processors * 100, sequential_time + parallel_time)
        jobs, seconds, processors = inputs
        return jobs / seconds / processors
    if skill == "paths_components":
        if number == 1:
            vertices, edges = inputs
            unseen = set(range(vertices))
            components = 0
            while unseen:
                components += 1
                unseen -= set(_distances(vertices, edges, min(unseen)))
            return components
        if number == 2:
            vertices, edges = inputs
        else:
            vertices, edges_a, edges_b = inputs
            return max(max(_distances(vertices, edges_a, v).values()) for v in range(vertices)) - max(
                max(_distances(vertices, edges_b, v).values()) for v in range(vertices))
        return max(max(_distances(vertices, edges, v).values()) for v in range(vertices))
    if skill == "pl_memory_management":
        if number == 1:
            depth, slots = inputs
            return depth * slots
        objects, edges, roots = inputs
        if isinstance(roots, str):
            roots = (roots,)
        reachable = _reachable(objects, edges, roots)
        # Independent fixed-point closure, rather than the worklist traversal above.
        closure = set(roots)
        while True:
            expanded = closure | {target for source, target in edges if source in closure}
            if expanded == closure:
                break
            closure = expanded
        assert closure == reachable
        if number == 2:
            return sum(objects[name] for name in closure)
        return sum(objects.values()) - sum(objects[name] for name in closure)
    if skill == "primitive_recursive_functions":
        if number == 1:
            value, multiplier, addend, count = inputs
            for _ in range(count):
                value = multiplier * value + addend
            return value
        if number == 2:
            value, increment, count = inputs
            total = 0
            for _ in range(count):
                value += increment
                total += value
            return total
        p0, q0, count = inputs
        p, q = p0, q0
        for index in range(count):
            p += index + 1
            q += p
        return q
    if skill == "mux_demux":
        if number == 1:
            outputs, = inputs
            return ((outputs - 1).bit_length()) * 10 + outputs - 1
        if number == 2:
            devices, outputs = inputs
            return devices * (outputs - 1)
        leaves, = inputs
        return leaves - 1
    raise AssertionError(f"No independent checker for {skill}/{band}/{number}")
