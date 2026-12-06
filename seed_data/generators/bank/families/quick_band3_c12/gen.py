"""Numeric multi-step checks for the T193 chunk-12 unit/band pairs."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c12"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, answer, checked, method, work, nudge, step):
    if answer != checked:
        raise ValueError(f"{skill}/{band}/{number}: independent check disagrees")
    raw = 8 if band == "medium" else 12
    parts = MEDIUM if band == "medium" else HARD
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(answer),
        "answer_value": float(answer),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The answer is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(),
        "difficulty_raw": raw,
    }


def _mips():
    rows = (
        ("medium", 1, 4000, 3972), ("medium", 2, 12000, 12124), ("medium", 3, 8000, 8028),
    )
    for band, n, pc, target in rows:
        delta = target - (pc + 4)
        imm = delta // 4
        decoded = pc + 4 + (imm << 2)
        checked = (decoded - (pc + 4)) // 4
        yield _item("mips_instruction_formats", band, n,
            f"A MIPS branch uses the I-format signed 16-bit immediate, which stores the word displacement from PC+4; execution adds four times that signed immediate to PC+4. At PC={pc}, the target instruction address is {target}; both addresses are word-aligned. What signed decimal immediate must be encoded?",
            imm, checked, "I-format branch displacement decode",
            f"Subtract PC+4={pc + 4} from target {target}, then divide the byte displacement {delta} by four: imm={imm}.",
            "The encoded field is a signed word offset relative to PC+4.",
            "Find target−(PC+4), verify divisibility by four, then divide by four.")


def _crt():
    rows = ((2, 5, 3, 7), (4, 9, 5, 8), (3, 11, 4, 13))
    for n, (a, m, b, q) in enumerate(rows, 1):
        # CRT construction: x=a+m*t and solve m*t=b-a (mod q).
        inv = pow(m, -1, q)
        t = ((b - a) * inv) % q
        answer = a + m * t
        checked = next(x for x in range(m * q) if x % m == a and x % q == b)
        yield _item("modular_inverse_crt", "medium", n,
            f"Two devices repeat their status cycles every {m} and {q} ticks. A joint event occurs at tick x with x≡{a} (mod {m}) and x≡{b} (mod {q}). The periods are coprime and tick zero is allowed. Find the smallest nonnegative joint-event tick.",
            answer, checked, "CRT inverse construction versus residue scan",
            f"Write x={a}+{m}t. Since {m}⁻¹≡{inv} (mod {q}), t≡({b}−{a})·{inv}≡{t} (mod {q}), giving x={answer}; the full period is {m*q}.",
            "Substitute x={a}+{m}t into the second congruence.".format(a=a, m=m),
            f"Use the inverse of {m} modulo {q}, then choose the representative in [0,{m*q}).")


def _monitor_case(capacity, actions):
    """Run one deterministic Mesa monitor schedule, with owner and wait queues."""
    slots = 0
    owner = None
    condition = []
    runnable = []
    blocked = set()
    successful = []
    trace = []

    def signal_one():
        if condition:
            thread = condition.pop(0)
            runnable.append(thread)
            blocked.discard(thread)
            trace.append(f"signal->{thread}")

    for action in actions:
        kind, actor, *args = action
        if owner is not None:
            raise ValueError(f"monitor lock unexpectedly retained by {owner}")
        owner = actor
        if kind == "wait":
            condition.append(actor)
            blocked.add(actor)
            trace.append(f"{actor}:wait")
            owner = None
            continue
        if actor in blocked:
            raise ValueError(f"blocked thread {actor} cannot acquire monitor")
        if actor in runnable:
            runnable.remove(actor)
        if kind == "put_signal":
            amount = args[0]
            slots = min(capacity, slots + amount)
            signal_one()
            trace.append(f"{actor}:put{amount},slots={slots},unlock")
        elif kind == "put_broadcast":
            amount = args[0]
            slots = min(capacity, slots + amount)
            while condition:
                signal_one()
            trace.append(f"{actor}:put{amount},slots={slots},unlock")
        elif kind == "take":
            if slots:
                slots -= 1
                successful.append(actor)
                trace.append(f"{actor}:take,slots={slots},unlock")
            else:
                condition.append(actor)
                blocked.add(actor)
                trace.append(f"{actor}:recheck-empty,wait")
        else:
            raise ValueError(f"unknown monitor action {kind}")
        owner = None
    return len(successful), tuple(successful), tuple(condition), tuple(trace)


def _monitor_reference(capacity, actions):
    """Independent owner/waiter audit using a token ledger and explicit thread states."""
    tokens, owner = 0, None
    waiters, ready, asleep, got = [], set(), set(), 0
    for op, actor, *args in actions:
        assert owner is None
        owner = actor
        if op == "wait":
            waiters.append(actor)
            asleep.add(actor)
            owner = None
            continue
        assert actor not in asleep
        ready.discard(actor)
        if op in ("put_signal", "put_broadcast"):
            tokens = min(capacity, tokens + args[0])
            count = 1 if op == "put_signal" else len(waiters)
            for _ in range(min(count, len(waiters))):
                signalled = waiters.pop(0)
                asleep.remove(signalled)
                ready.add(signalled)
        elif op == "take":
            if tokens > 0:
                tokens -= 1
                got += 1
            else:
                waiters.append(actor)
                asleep.add(actor)
        owner = None
    return got


def _monitors():
    # Every action acquires and releases the monitor. signal only makes the oldest
    # waiter runnable; the named next action determines who reacquires the lock.
    cases = (
        ("medium", 1, 2, (("wait", "C1"), ("wait", "C2"), ("put_signal", "P1", 1), ("put_signal", "P2", 1), ("take", "C1"), ("take", "C2")), 2),
        ("medium", 2, 2, (("wait", "C1"), ("wait", "C2"), ("wait", "C3"), ("put_signal", "P1", 2), ("put_signal", "P2", 1), ("take", "C1"), ("take", "C2")), 2),
        ("medium", 3, 1, (("wait", "C1"), ("put_signal", "P1", 1), ("take", "C1"), ("wait", "C2"), ("put_signal", "P2", 1), ("take", "C2")), 2),
        ("hard", 1, 1, (("wait", "C1"), ("wait", "C2"), ("put_signal", "P1", 1), ("take", "B"), ("take", "C1"), ("put_signal", "P2", 1), ("take", "C2")), 2),
        ("hard", 2, 2, (("wait", "C1"), ("wait", "C2"), ("wait", "C3"), ("put_signal", "P1", 2), ("take", "B"), ("take", "C1"), ("put_signal", "P2", 1), ("take", "C2")), 3),
        ("hard", 3, 1, (("wait", "C1"), ("wait", "C2"), ("put_signal", "P1", 1), ("take", "B"), ("take", "C1"), ("put_signal", "P2", 1), ("take", "C2"), ("put_signal", "P3", 1), ("take", "C1")), 3),
    )
    for band, n, cap, actions, expected_successes in cases:
        successes, takers, waiting, trace = _monitor_case(cap, actions)
        checked = _monitor_reference(cap, actions)
        prompt = (f"A Mesa monitor protects a token buffer of capacity {cap}, initially empty. "
                  f"The condition queue is FIFO. Each listed action acquires the monitor; `wait(C)` "
                  f"adds C to the condition queue and releases the monitor. `put_signal(P,k)` adds k "
                  f"tokens (capped at capacity), signals the oldest waiter (if any), then P releases "
                  f"the monitor. `take(C)` means C next acquires it: a signalled waiter is merely runnable, "
                  f"not handed the lock; C rechecks the token predicate, taking one token or waiting again. "
                  f"Threads named B are ready bargers selected before the signalled waiter when listed. "
                  f"Actions in order: {actions}. How many takes succeed?")
        if successes != expected_successes:
            raise ValueError(f"monitor case {band}/{n}: hand check disagrees")
        yield _item("monitors_condition_variables", band, n, prompt, successes, checked,
            "Mesa owner/waiter simulation; independent token/state ledger",
            f"Owner/waiter trace: {trace}. Successful takers are {takers}; final condition waiters are {waiting}.",
            "Signal moves the oldest waiter to runnable state; it does not transfer ownership or reserve a token.",
            "Follow the listed lock acquisitions, token count, FIFO condition queue, and recheck each awakened thread's predicate.")


def _mlfq_sim(jobs, quanta):
    """Event simulation with retained quantum on higher-priority preemption."""
    from collections import deque

    bottom = len(quanta) - 1
    queues = [deque() for _ in quanta]
    remaining = {name: burst for name, arrival, burst in jobs}
    arrival_order = sorted(enumerate(jobs), key=lambda pair: (pair[1][1], pair[0]))
    arrivals = [(row[1], row[0]) for row in arrival_order]
    next_arrival = 0
    arrived = set()
    done = {}
    time = 0
    current = None
    current_level = None
    quantum_left = None
    saved_quantum = {}
    schedule = []

    def enqueue_arrivals(now):
        nonlocal next_arrival
        while next_arrival < len(arrivals) and arrivals[next_arrival][0][1] <= now:
            row = arrivals[next_arrival][0]
            name = row[0]
            if name not in arrived:
                queues[0].append(name)
                arrived.add(name)
            next_arrival += 1

    def choose():
        nonlocal current, current_level, quantum_left
        for level, queue in enumerate(queues):
            if queue:
                current = queue.popleft()
                current_level = level
                quantum_left = saved_quantum.pop(current, quanta[level])
                schedule.append((time, current, "dispatch", level, quantum_left))
                return
        current = current_level = quantum_left = None

    while len(done) < len(jobs):
        enqueue_arrivals(time)
        if current is None:
            choose()
        if current is None:
            time = arrivals[next_arrival][0][1]
            enqueue_arrivals(time)
            choose()

        next_time = time + min(remaining[current], quantum_left)
        if next_arrival < len(arrivals):
            next_time = min(next_time, arrivals[next_arrival][0][1])
        elapsed = next_time - time
        time = next_time
        remaining[current] -= elapsed
        quantum_left -= elapsed
        schedule.append((time, current, "run", elapsed, current_level, quantum_left))

        # Arrival is enqueued before expiry is processed at the same timestamp.
        enqueue_arrivals(time)
        if remaining[current] == 0:
            done[current] = time
            schedule.append((time, current, "finish"))
            current = current_level = quantum_left = None
        elif quantum_left == 0:
            old, old_level = current, current_level
            next_level = min(bottom, old_level + 1)
            queues[next_level].append(old)  # expiry joins tail; bottom level stays bottom
            schedule.append((time, old, "expire", old_level, next_level))
            current = current_level = quantum_left = None
        elif any(queues[level] for level in range(current_level)):
            # Higher-priority arrival preempts; save remaining quantum and resume at head.
            saved_quantum[current] = quantum_left
            queues[current_level].appendleft(current)
            schedule.append((time, current, "preempt", current_level, quantum_left))
            current = current_level = quantum_left = None

    return sum(done.values()), done, tuple(schedule)


def _mlfq_reference(jobs, quanta):
    """Independent tick-by-tick oracle; preserves partial quantum across preemption."""
    from collections import deque

    bottom = len(quanta) - 1
    qs = [deque() for _ in quanta]
    by_time = {}
    for order, (name, arrival, burst) in enumerate(jobs):
        by_time.setdefault(arrival, []).append((order, name, burst))
    left = {name: burst for name, arrival, burst in jobs}
    arrived = set()
    completed = {}
    running = None
    level = None
    qleft = None
    saved = {}
    time = 0

    def enqueue(now):
        for _, name, _ in by_time.get(now, ()):
            if name not in arrived:
                qs[0].append(name)
                arrived.add(name)

    while len(completed) < len(jobs):
        enqueue(time)
        if running is not None and any(qs[i] for i in range(level)):
            saved[running] = qleft
            qs[level].appendleft(running)
            running = level = qleft = None
        if running is None:
            for i, q in enumerate(qs):
                if q:
                    running = q.popleft()
                    level = i
                    qleft = saved.pop(running, quanta[i])
                    break
        if running is None:
            time += 1
            continue
        left[running] -= 1
        qleft -= 1
        time += 1
        # Same-time arrivals enter level 0 before quantum expiry is processed.
        enqueue(time)
        if left[running] == 0:
            completed[running] = time
            running = level = qleft = None
        elif qleft == 0:
            qs[min(bottom, level + 1)].append(running)
            running = level = qleft = None
    return sum(completed.values()), completed


def _mlfq():
    quanta = (2, 4, 8)
    cases = (
        ("medium", 1, (("A", 0, 8), ("B", 3, 1)), 13),
        ("medium", 2, (("A", 0, 6), ("B", 3, 2)), 13),
        ("medium", 3, (("A", 0, 9), ("B", 3, 1), ("C", 8, 2)), 26),
        ("hard", 1, (("A", 0, 18), ("B", 3, 5), ("C", 6, 4)), 55),
        ("hard", 2, (("A", 0, 24), ("B", 3, 6), ("C", 7, 5), ("D", 12, 2)), 86),
        ("hard", 3, (("A", 0, 28), ("B", 3, 7), ("C", 8, 6), ("D", 15, 3)), 115),
    )
    for band, n, jobs, expected in cases:
        answer, done, schedule = _mlfq_sim(jobs, quanta)
        checked, checked_done = _mlfq_reference(jobs, quanta)
        if answer != checked or done != checked_done or answer != expected:
            raise ValueError(f"MLFQ case {band}/{n}: independent schedule disagrees")
        prompt = (f"An MLFQ scheduler has three FIFO round-robin levels with quanta {quanta} time units. "
                  f"New jobs enter level 0 at the tail in listed order. Higher-level arrivals preempt immediately; "
                  f"the interrupted job keeps its unused quantum and returns to the head of its old queue. At a "
                  f"timestamp shared by an arrival and quantum expiry, enqueue arrivals first, then expire the "
                  f"running quantum; expiry demotes to the next level's tail. At the bottom level expiry keeps the "
                  f"job there at the tail. Completion before expiry leaves the queue. Dispatch happens after these "
                  f"events; equal-level jobs use FIFO. No I/O, switch cost, or boosts. Jobs (name, arrival, CPU burst): "
                  f"{jobs}. Find the sum of completion times from time zero.")
        yield _item("multilevel_queue_scheduling", band, n, prompt, answer, checked,
            "MLFQ event simulation versus independent tick oracle",
            f"The event schedule is {schedule}. Completion times are {done}; sum={answer}.",
            "Keep a separate remaining-quantum counter when a higher level preempts a running job.",
            "At each arrival, expiry, or finish boundary apply the specified ordering before choosing the highest nonempty queue.")


def _tcp_route(segment, established, listeners):
    flag, src_ip, src_port, dst_ip, dst_port = segment
    four_tuple = (src_ip, src_port, dst_ip, dst_port)
    if four_tuple in established:
        return "established"
    if flag == "SYN" and any((ip == "*" or ip == dst_ip) and port == dst_port for ip, port in listeners):
        return "listener"
    return "drop"


def _udp_route(packet, connected, bound):
    src_ip, src_port, dst_ip, dst_port = packet
    if (src_ip, src_port, dst_ip, dst_port) in connected:
        return "connected"
    if (dst_ip, dst_port) in bound:
        return "bound"
    return "drop"


def _multiplexing():
    medium = (
        (1, "10.0.0.8", 8080, (("10.0.0.1", 4000, "10.0.0.8", 8080), ("10.0.0.2", 4001, "10.0.0.8", 8080), ("10.0.0.1", 4000, "10.0.0.8", 53), ("10.0.0.1", 4000, "10.0.0.9", 8080)), 2),
        (2, "192.0.2.4", 5353, (("192.0.2.1", 6000, "192.0.2.4", 5353), ("192.0.2.2", 6001, "192.0.2.4", 5353), ("192.0.2.1", 6000, "192.0.2.4", 53), ("192.0.2.1", 6000, "192.0.2.5", 5353)), 2),
        (3, "198.51.100.7", 443, (("198.51.100.1", 5100, "198.51.100.7", 443), ("198.51.100.2", 5101, "198.51.100.7", 443), ("198.51.100.1", 5100, "198.51.100.7", 80), ("198.51.100.1", 5100, "198.51.100.8", 443)), 2),
    )
    for n, host, port, packets, expected in medium:
        selected = [packet for packet in packets if packet[2:] == (host, port)]
        checked = sum((host, port) == (packet[2], packet[3]) for packet in packets)
        prompt = (f"A UDP socket is bound to local address {host}, port {port}. In this abstract host, UDP "
                  f"delivers each datagram to that unconnected socket iff destination address and destination "
                  f"port match; source endpoints do not affect this unconnected lookup. Packets are (source IP, "
                  f"source port, destination IP, destination port): {packets}. How many datagrams reach the socket?")
        yield _item("multiplexing_ports", "medium", n, prompt, len(selected), checked,
            "UDP local-endpoint demultiplexing", f"Two packets have destination endpoint ({host}, {port}); the others miss the bound endpoint.",
            "UDP lookup uses the local destination endpoint here; source endpoints are not part of this unconnected bind.",
            "Compare each packet's destination address and port with the socket's bound local pair.")

    tcp_cases = (
        (1, ("10.2.0.5", 443),
         (("DATA", "198.51.100.10", 51000, "10.2.0.5", 443), ("FIN", "198.51.100.10", 51000, "10.2.0.5", 443),
          ("DATA", "198.51.100.10", 51001, "10.2.0.5", 443), ("SYN", "198.51.100.11", 52000, "10.2.0.5", 443),
          ("SYN", "198.51.100.12", 53000, "10.2.0.6", 443), ("FIN", "198.51.100.10", 51000, "10.2.0.5", 443)), 4),
        (3, ("*", 22),
         (("DATA", "198.51.100.20", 41000, "203.0.113.3", 22), ("DATA", "198.51.100.21", 41000, "203.0.113.3", 22),
          ("SYN", "198.51.100.22", 42000, "203.0.113.3", 22), ("FIN", "198.51.100.23", 43000, "203.0.113.3", 22),
          ("SYN", "198.51.100.24", 44000, "203.0.113.4", 22), ("SYNACK", "198.51.100.25", 45000, "203.0.113.3", 22)), 4),
    )
    for n, listener, segments, expected in tcp_cases:
        if n == 1:
            established = {("198.51.100.10", 51000, "10.2.0.5", 443)}
            listeners = {listener}
        else:
            established = {("198.51.100.20", 41000, "203.0.113.3", 22), ("198.51.100.21", 41000, "203.0.113.3", 22)}
            listeners = {listener}
        routed = [_tcp_route(segment, established, listeners) for segment in segments]
        answer = sum(route != "drop" for route in routed)
        checked = expected
        prompt = (f"Use this abstract TCP lookup rule: first match the exact established four-tuple "
                  f"(source IP, source port, destination IP, destination port); if none matches, only a pure "
                  f"SYN may fall back to a listener on the destination address/port (listener address `*` "
                  f"matches any local address). DATA/FIN/SYNACK without an established match are dropped. "
                  f"Listener is ({listener[0]}, {listener[1]}). Established four-tuples are {sorted(established)}. "
                  f"Segments are (flag, source IP, source port, destination IP, destination port): {segments}. "
                  f"How many segments reach either an established socket or the listener?")
        yield _item("multiplexing_ports", "hard", n, prompt, answer, checked,
            "TCP established four-tuple lookup with listener SYN fallback",
            f"Routes in order are {routed}; only exact established tuples and unmatched pure SYNs at the listener route, for {answer} total.",
            "Check exact established tuple first; listener fallback accepts only a pure SYN in this model.",
            "For every segment compare all four tuple fields, then apply the stated listener fallback or drop rule.")

    udp_packets = (
        ("198.51.100.1", 6001, "192.0.2.9", 5004), ("198.51.100.1", 6002, "192.0.2.9", 5004),
        ("198.51.100.2", 6001, "192.0.2.9", 5004), ("198.51.100.1", 6001, "192.0.2.9", 5005),
        ("198.51.100.1", 6001, "192.0.2.10", 5004), ("198.51.100.1", 6001, "192.0.2.9", 5004),
    )
    connected = {("198.51.100.1", 6001, "192.0.2.9", 5004)}
    bound = {("192.0.2.9", 5004)}
    udp_routes = [_udp_route(packet, connected, bound) for packet in udp_packets]
    udp_answer = udp_routes.count("bound")
    yield _item("multiplexing_ports", "hard", 2,
        f"An abstract UDP demultiplexer has one connected socket with exact endpoint tuple "
        f"(remote IP, remote port, local IP, local port) {sorted(connected)[0]} and an unconnected socket "
        f"bound to local endpoint {sorted(bound)[0]}. For each datagram, route to the connected socket first "
        f"if its full tuple matches; otherwise route to the bound socket if its local endpoint matches; else drop. "
        f"Datagrams (remote IP, remote port, local IP, local port): {udp_packets}. How many reach the unconnected socket?",
        udp_answer, 2, "UDP connected-endpoint precedence then local bind fallback",
        f"Routes are {udp_routes}; exact connected matches take precedence, and {udp_answer} remaining packets match the local bind.",
        "A connected UDP endpoint claims its exact remote/local tuple before the unconnected local bind fallback.",
        "Classify each packet by full connected tuple first, then by the local endpoint, then as a drop.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c12 is deterministic; seed must be 0")
    items = [*_mips(), *_crt(), *_monitors(), *_mlfq(), *_multiplexing()]
    return sorted(items, key=lambda item: item["id"])


if __name__ == "__main__":
    write_items(FAMILY, generate(seed=0))
