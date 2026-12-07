"""Deterministic T193 numeric checks for the missing band-28 units."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c28"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, number, prompt, result, checked, method, independent, work, nudge, step, raw):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent computation disagrees")
    parts = HARD if raw == 12 else MEDIUM
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(result), "answer_value": float(result),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {independent}", "value": str(checked)},
        "solution": f"{work} Independent check: {independent} gives {checked}. The result is {result}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(), "difficulty_raw": raw,
    }


def locks_and_mutexes():
    for i, targets in enumerate(("BABE", "BCAAF", "BCDFG"), 1):
        requests = dict(zip("ABCDE"[:len(targets)], targets, strict=True))
        pending = requests.copy()
        released = []
        while runnable := sorted(mutex for mutex, wanted in pending.items() if wanted not in pending):
            released.append(runnable)
            for mutex in runnable:
                del pending[mutex]

        def eventually_finishes(mutex):
            visited = set()
            while mutex in requests:
                if mutex in visited:
                    return False
                visited.add(mutex)
                mutex = requests[mutex]
            return True

        checked = sum(not eventually_finishes(mutex) for mutex in requests)
        yield _item('x_locks_and_mutexes', i,
            f"Each thread is named after the mutex it already holds. The held→requested mutex pairs are {list(requests.items())}. "
            "Each thread next performs one blocking acquire for its requested mutex, then releases both mutexes and exits. "
            "Unlisted mutexes start free, acquisitions and releases are atomic, and runnable threads eventually run. "
            "How many threads can never exit?",
            len(pending), checked, 'completion simulation by mutex releases', 'wait-for successor walks and cycle detection',
            f"Threads that finish in successive waves, named by their initial mutex, are {released}. "
            f"No remaining request can be granted; those threads start out holding {sorted(pending)}.",
            "A blocked thread retains its original mutex until its second acquire succeeds.",
            "Remove a thread after it can acquire and release both mutexes. Recheck the remaining requests.", 12)


def os_scheduling():
    cases = [([6,4,5],2), ([7,3,6,2],3), ([5,8,4],4)]
    out=[]
    for i,(bursts,q) in enumerate(cases,1):
        rem=bursts[:]; t=0; completion=[0]*len(rem); rounds=[]
        while any(rem):
            row=[]
            for p in range(len(rem)):
                if rem[p]:
                    run=min(q,rem[p]); t+=run; rem[p]-=run; row.append((p+1,run))
                    if rem[p]==0: completion[p]=t
            rounds.append(row)
        result=sum(completion)
        # Independent closed-form completion: sum service through the process's final slice.
        turns=[(b+q-1)//q for b in bursts]
        checked=0
        for p,b in enumerate(bursts):
            completion_p=sum(min(bursts[j], turns[p]*q) for j in range(p))
            completion_p += sum(min(bursts[j], (turns[p]-1)*q) for j in range(p+1,len(bursts)))
            completion_p += b
            checked += completion_p
        # The closed form is easy to audit; fail if unexpected arrival-order edge behavior differs.
        prompt=f"Three or four processes arrive together in the listed order and run round-robin with quantum {q}, no context-switch cost. CPU bursts (ms) are {bursts}. What is the sum of all process turnaround times in ms?"
        out.append(_item('x_operating_systems_scheduling',i,prompt,result,checked,'round-robin ready-queue simulation','per-process final-turn service sum',
            f"The queue completes one slice at a time; completion times are {completion}, whose sum is {result} ms.",
            'Give each ready process at most one quantum per pass, re-enqueuing unfinished processes at the tail.',
            'Track each process completion time; with all arrivals at zero, turnaround equals completion time.',12))
    return out


def osi_model():
    # Each link carries at most 1500 IP bytes; IPv4 fragments carry a 20-byte header.
    cases=[(4010,1500,14,4),(3001,1200,14,4),(2381,1000,14,4)]
    out=[]
    for i,(app,mtu,eth,fcs) in enumerate(cases,1):
        tcp=20; ip=20; ip_payload=app+tcp; cap=((mtu-ip)//8)*8
        chunks=[]; rem=ip_payload
        while rem > mtu - ip:
            chunks.append(cap)
            rem -= cap
        chunks.append(rem)
        result=sum(eth+fcs+ip+n for n in chunks)
        overflow = max(0, ip_payload - (mtu - ip))
        frames = 1 + (overflow + cap - 1) // cap
        checked = ip_payload + frames * (eth + fcs + ip)
        out.append(_item('x_osi_model',i,
            f"An application places {app} payload bytes in one TCP segment in an IPv4 datagram. TCP and IPv4 headers are each 20 bytes. The outgoing link MTU is {mtu} IP bytes. IPv4 fragmentation is allowed; fill each nonfinal fragment with the largest payload divisible by 8 that fits. Each fragment becomes one Ethernet frame with {eth} header bytes and {fcs} trailer bytes. How many total Ethernet frame bytes are transmitted, excluding preamble and inter-frame gap?",
            result,checked,'walk through the IPv4 fragment payloads','closed-form frame count from overflow beyond the final fragment',
            f"TCP makes the IP payload {ip_payload} bytes. Fragment payload capacity is {cap} bytes; fragment payloads are {chunks}. Add each IP header and each Ethernet header/trailer: {result} bytes.",
            'Add the transport header before fragmenting the IP packet; each fragment needs its own network and link headers.',
            'Use the largest multiple of 8 that fits after the IPv4 header for nonfinal fragments, then sum every frame.',12))
    return out


def spatial_reasoning():
    cases=[((2,-3,4), [('z',1),('x',-1),('y',1)], (5,-2,2)),
           ((-4,1,3), [('y',-1),('z',1),('x',1)], (2,4,-1)),
           ((3,2,-5), [('x',1),('z',-1),('y',-1)], (-4,5,2))]
    # Sign +1 is +90 degrees: right-handed active rotation; -1 is -90 degrees.
    out=[]
    for i,(start,turns,offset) in enumerate(cases,1):
        xyz=list(start)
        for axis,sign in turns:
            x,y,z=xyz
            xyz={'x':[x,-sign*z,sign*y], 'y':[sign*z,y,-sign*x], 'z':[-sign*y,sign*x,z]}[axis]
        final=tuple(xyz[j]+offset[j] for j in range(3)); result=sum(abs(v) for v in final)
        vector = start
        for axis, sign in turns:
            unit_axis = tuple(sign if coordinate == axis else 0 for coordinate in "xyz")
            a, b, c = unit_axis
            x, y, z = vector
            dot = a * x + b * y + c * z
            cross = (b * z - c * y, c * x - a * z, a * y - b * x)
            vector = tuple(component + dot * direction for component, direction in zip(cross, unit_axis, strict=True))
        assembled = tuple(value + delta for value, delta in zip(vector, offset, strict=True))
        checked=sum(abs(v) for v in assembled)
        out.append(_item('x_spatial_reasoning',i,
            f"A point starts at {start} in a right-handed 3D grid. Apply active quarter-turns in order: {turns}, where sign +1 means +90 degrees about the named positive axis and -1 means -90 degrees. Then translate by {offset}. What is the point’s Manhattan distance from the origin?",
            result,checked,'3D coordinate rotation trace','quarter-turn projection and cross products',
            f"Applying the rotations gives {tuple(xyz)}; after translation the point is {final}. Its Manhattan distance is {result}.",
            'Apply each active rotation to the current coordinates in the stated order, then translate.',
            'For a quarter-turn, two coordinates swap and one changes sign; finish with the sum of absolute coordinates.',12))
    return out


def adt_interface():
    cases = (
        (("add", 2), ("add", 2), ("contains", 2), ("remove", 2), ("contains", 2), ("size", None)),
        (("add", 4), ("add", 7), ("size", None), ("add", 4), ("size", None), ("contains", 4), ("remove", 4), ("size", None)),
        (("add", 4), ("add", 4), ("add", 8), ("remove", 4), ("add", 8), ("size", None), ("contains", 4), ("size", None)),
    )
    for i, operations in enumerate(cases, 1):
        abstract, implementation = set(), []
        differences = []
        for index, (operation, value) in enumerate(operations, 1):
            if operation == "add":
                abstract.add(value)
                implementation.append(value)
            elif operation == "remove":
                abstract.discard(value)
                if value in implementation:
                    implementation.remove(value)
            elif operation == "contains":
                if (value in abstract) != (value in implementation):
                    differences.append(index)
            elif len(abstract) != len(implementation):
                differences.append(index)

        def observations(prefix, query, value):
            values = {item for operation, item in prefix if operation == "add"}
            if query == "contains":
                values &= {value}
            logical_size = stored_size = 0
            for item in values:
                history = [op for op, arg in prefix if arg == item and op != "contains"]
                logical_size += history[-1] == "add"
                # Cancel a removal with the earliest surviving insert, if any.
                outstanding = 0
                for op in history:
                    outstanding = outstanding + 1 if op == "add" else max(0, outstanding - 1)
                stored_size += int(outstanding > 0) if query == "contains" else outstanding
            return logical_size, stored_size

        checked = sum(
            expected != actual
            for index, (operation, value) in enumerate(operations)
            if operation in ("contains", "size")
            for expected, actual in (observations(operations[:index], operation, value),)
        )
        yield _item('adt_interface_vs_implementation', i,
            "A set ADT ignores duplicate adds and removes the value entirely. The candidate list implementation "
            "appends on every add and removes only one copy, if present. Both begin empty. "
            "The contains query reports membership; size counts entries in the candidate and distinct elements in the ADT. "
            f"Run these calls in order: {list(operations)}. How many queries expose a violation of the set interface?",
            len(differences), checked, 'paired set and list trace', 'independent per-value histories at query boundaries',
            f"The public query responses differ at one-based calls {differences}. Mutation calls have no return value to compare.",
            "An internal duplicate does not necessarily change a membership response.",
            "Compare the two externally visible responses only at contains and size calls.", 8)


def algorithm_specification():
    cases = (
        ((4, 1, 7, 1, 3), (4, 2, 4), (5,), (8, 2, 4)),
        ((8, -2, 5, 0, 5), (-1, 7, -1, 6), (1,), (7, 7), (2, 3)),
        ((6, 6, 2, 9, 1, 2), (3, 2, 3, 2), (0, 5, 0, 2), (4, 3, 2)),
    )
    for i, arrays in enumerate(cases, 1):
        faulty = []
        for index, values in enumerate(arrays, 1):
            candidate = 0
            for position in range(1, len(values)):
                if values[position] <= values[candidate]:
                    candidate = position
            if candidate != values.index(min(values)):
                faulty.append(index)
        checked = sum(values.count(min(values)) > 1 for values in arrays)
        yield _item('algorithm_specification', i,
            "Input precondition: a nonempty integer array. Required output: the first zero-based index of its minimum. "
            "Candidate pseudocode sets k=0, then scans i=1 through len(array)-1, setting k=i whenever array[i] <= array[k]; "
            f"it returns k. Here are legal inputs: {list(arrays)}. How many violate the required postcondition?",
            len(faulty), checked, 'pseudocode trace against specified first index', 'minimum-multiplicity criterion',
            f"The scan replaces the index even on equal values. It returns the last minimum, which violates the specification "
            f"on one-based inputs {faulty}.",
            "A correct minimum value is insufficient when the output is an index.",
            "Trace what the comparison does when two positions carry the same minimum.", 8)


def assembly_line_scheduling():
    cases=[([[7,9,3],[8,5,6]],[[2,3],[2,1]],[4,3],[2,3]),
           ([[4,6,5,7],[5,3,8,4]],[[1,2,2],[2,1,3]],[3,4],[2,1]),
           ([[8,4,6,3],[5,7,2,9]],[[2,3,1],[1,2,2]],[2,3],[4,1])]
    out=[]
    for i,(a,t,e,x) in enumerate(cases,1):
        f1=[e[0]+a[0][0]]; f2=[e[1]+a[1][0]]
        for j in range(1,len(a[0])):
            f1.append(min(f1[-1]+a[0][j],f2[-1]+t[1][j-1]+a[0][j]))
            f2.append(min(f2[-1]+a[1][j],f1[-2]+t[0][j-1]+a[1][j]))
        result=min(f1[-1]+x[0],f2[-1]+x[1])
        # Independently enumerate every line choice and sum its station and transfer costs.
        costs=[]
        from itertools import product
        for route in product((0,1),repeat=len(a[0])):
            cost=e[route[0]]+a[route[0]][0]
            for j in range(1,len(route)):
                prev,cur=route[j-1],route[j]
                cost+=a[cur][j]+(t[prev][j-1] if prev!=cur else 0)
            costs.append(cost+x[route[-1]])
        checked=min(costs)
        out.append(_item('assembly_line_scheduling',i,
            f"Two assembly lines have station times A={a[0]} and B={a[1]}; transfer times after each station are A→B={t[0]} and B→A={t[1]}. Entry times are {e} and exit times are {x}. A worker may switch lines only by paying that station’s transfer time. What is the minimum total time?",
            result,checked,'assembly-line dynamic programming','enumeration of all line routes',
            f"The best cumulative times by station are line A {f1} and line B {f2}; adding exit costs gives minimum {result}.",
            'At each station, compare staying on the current line with switching from the other line and paying its transfer cost.',
            'Keep the best arrival time on each line at every station, then add the matching exit time.',8))
    return out


def bcd_adder_multiplier():
    for i, (a, b) in enumerate(((58, 67), (286, 479), (37, 26)), 1):
        carry = 0
        raw_sums = []
        for left, right in zip(reversed(str(a)), reversed(str(b)), strict=True):
            raw = int(left) + int(right) + carry
            raw_sums.append(raw)
            carry = int(raw > 9)
        result = sum(raw > 9 for raw in raw_sums)
        checked = sum(a % modulus + b % modulus >= modulus for modulus in (10**k for k in range(1, len(str(a)) + 1)))
        yield _item('bcd_adder_multiplier', i,
            f"Add unsigned decimals {a} and {b} with a packed BCD ripple adder. Each input digit pair is added in binary "
            "with the carry from the previous digit (initially zero). If its raw sum exceeds 9, the adder applies "
            "a +6 correction and passes one decimal carry. How many input digit positions need +6 correction? "
            "Do not count the separate final carry output as an input position.",
            result, checked, 'digit-wise BCD carry trace', 'decimal suffix overflow per input position',
            f"The raw digit sums from right to left, including carries, are {raw_sums}. Only those above 9 need correction.",
            "A carry from one nibble affects the next raw sum.",
            "Start at the units position. Record each raw sum before correcting it.", 8)


def generate(seed=0):
    if seed != 0:
        raise ValueError('quick_band_c28 is deterministic and accepts seed=0 only')
    builders=(locks_and_mutexes,os_scheduling,osi_model,spatial_reasoning,adt_interface,
              algorithm_specification,assembly_line_scheduling,bcd_adder_multiplier)
    return [item for builder in builders for item in builder()]


if __name__ == '__main__':
    print(write_items(FAMILY,generate(seed=0)))
