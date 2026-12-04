"""Deterministic, code-keyed GATE-style CS questions."""
from fractions import Fraction as F
import math
import random
from bank.common import write_items

FAMILY = 'gate_numeric2'
SKILLS = ('cache_mapping', 'cache_replacement', 'disk_scheduling', 'disk_structure',
          'demand_paging', 'contiguous_allocation', 'data_hazards_forwarding', 'bubble_sort',
          'c_pointer_arithmetic', 'c_operator_precedence', 'c_switch', 'circular_queue',
          'dfa_minimization', 'cayley_hamilton', 'central_tendency_variability',
          'delay_throughput', 'distance_vector_routing')


def replace(refs, capacity, policy):
    frames = []
    faults = 0
    for i, page in enumerate(refs):
        if page in frames:
            if policy == 'LRU':
                frames.remove(page)
                frames.append(page)
            continue
        faults += 1
        if len(frames) == capacity:
            if policy == 'optimal':
                def next_use(p):
                    return refs.index(p, i + 1) if p in refs[i + 1:] else len(refs)
                frames.remove(max(frames, key=next_use))
            else:
                frames.pop(0)
        frames.append(page)
    return faults


def disk_path(start, requests, policy, end):
    remaining = list(requests)
    if policy in ('FCFS', 'SSTF'):
        path = [start]
        while remaining:
            nxt = remaining[0] if policy == 'FCFS' else min(remaining, key=lambda x: (abs(x-path[-1]), x))
            remaining.remove(nxt)
            path.append(nxt)
    else:
        above = sorted(x for x in remaining if x >= start)
        below = sorted((x for x in remaining if x < start), reverse=True)
        if policy == 'LOOK':
            path = [start] + above + below
        elif policy == 'SCAN':
            path = [start] + above + [end] + below
        else:
            path = [start] + above + [end, 0] + below[::-1]
    return sum(abs(b-a) for a, b in zip(path, path[1:])), path


def bubble(values, passes):
    a = values[:]
    swaps = 0
    for i in range(passes):
        for j in range(len(a)-1-i):
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
                swaps += 1
    return a, swaps


def minimal_cycle_states(transitions, accepting):
    """Mark distinguishable pairs for the reachable one-cycle DFAs."""
    n = len(transitions)
    marked = {(a,b) for a in range(n) for b in range(a+1,n) if (a in accepting) != (b in accepting)}
    while True:
        before = len(marked)
        for a in range(n):
            for b in range(a+1,n):
                x,y = transitions[a][1], transitions[b][1]
                if x != y and tuple(sorted((x,y))) in marked:
                    marked.add((a,b))
        if len(marked) == before:
            break
    representatives = []
    for state in range(n):
        if all(tuple(sorted((state,r))) in marked for r in representatives):
            representatives.append(state)
    return len(representatives)


def question(skill, level, variant):
    n = level * 2 + variant
    if skill == 'cache_mapping':
        block = 16 << level
        sets = 4 << variant
        address = block * (sets * (3 + n) + 2 + variant) + 3
        what = ('block number', 'set index', 'tag')[level]
        b = address // block
        values = (b, b % sets, b // sets)
        v = values[level]
        stem = f'A byte-addressed cache has {sets} sets, blocks of {block} bytes and 2 ways per set. For byte address {address}, find the {what} (zero-based).'
        why = f'The memory block is floor({address}/{block}) = {b}.\nDivide that block by {sets}: quotient is tag {b//sets}, remainder is set {b%sets}.'
    elif skill == 'cache_replacement':
        refs = [1,2,3,1,4,2,5,1,2,3,4,5][:8+level*2+variant]
        policy = 'LRU' if variant == 0 else 'FIFO'
        v = len(refs)-replace(refs, 3, policy)
        stem = f'An initially empty fully associative cache holds 3 blocks and uses {policy}. For block references {refs}, how many cache hits occur?'
        why = f'Trace the three resident blocks and update their {policy} order on each reference.\nThere are {len(refs)-v} misses, so the remaining {v} references are hits.'
    elif skill == 'disk_scheduling':
        policies = ('FCFS','SSTF','SCAN','C-SCAN','LOOK','SCAN')
        policy = policies[n]
        requests = [15+variant, 70+level, 25+level, 85-variant, 35]
        v, path = disk_path(50, requests, policy, 99)
        stem = f'A disk has cylinders 0 through 99; the head starts at 50 and requests are {requests}. Use {policy}, moving upward initially for directional policies; SCAN reaches 99 before reversing, C-SCAN wraps from 99 to 0 and counts the wrap, and LOOK reverses at the last request. SSTF breaks ties toward the smaller cylinder. Find total head movement.'
        why = f'The head visits {path}.\nAdd the absolute differences between consecutive cylinders to get {v}.'
    elif skill == 'disk_structure':
        if level == 0:
            rpm = 6000 + variant*6000; seek = 3+variant; transfer = 2+variant
            v = F(seek + transfer) + F(30000, rpm)
            stem = f'A disk seek takes {seek} ms, rotates at {rpm} rpm, and transfers a block in {transfer} ms. Assume an average half revolution of rotational wait. Find the average access time.'
            why = f'Average rotation wait is 30000/{rpm} ms.\nAdd seek, rotation wait and transfer time to obtain {v} ms.'
        else:
            cylinders = 100+10*n; tracks = 4+variant; sectors = 20+level; size = 512
            v = cylinders*tracks*sectors*size
            stem = f'A disk has {cylinders} cylinders, {tracks} tracks per cylinder, {sectors} sectors per track and {size} bytes per sector. Find its raw capacity.'
            why = f'Multiply cylinders, tracks per cylinder, sectors per track and bytes per sector.\nThe result is {v} bytes.'
    elif skill == 'demand_paging':
        if level < 2:
            refs = [1,2,3,1,4,2,5,1,2,3,4,5][:9+variant+level]
            policy = ('FIFO','LRU')[variant]
            frames = 3+level
            v = replace(refs, frames, policy)
            stem = f'An initially empty memory has {frames} page frames. With {policy} replacement and references {refs}, count the page faults.'
            why = f'Trace the resident set and replace the {"oldest loaded" if policy == "FIFO" else "least recently used"} page when full.\nThe trace has {v} faults.'
        else:
            refs = [1,2,3,4,1,2,5,1,2,3,4,5+variant]
            v = replace(refs, 3, 'optimal')
            stem = f'An initially empty memory has 3 page frames. Under optimal replacement, evict a page whose next reference is farthest in the future (or never occurs). Count the page faults for {refs}.'
            why = f'At each full-frame fault, compare the future references and evict the page used farthest ahead.\nThe trace has {v} faults.'
    elif skill == 'contiguous_allocation':
        holes = [120+10*variant, 300+10*level, 180+10*variant, 250+10*level]
        req = 130+10*level
        policy = ('first','best','worst')[level]
        eligible = [(i,h) for i,h in enumerate(holes) if h >= req]
        idx,h = eligible[0] if policy == 'first' else (min(eligible,key=lambda x:x[1]) if policy == 'best' else max(eligible,key=lambda x:x[1]))
        v = h-req
        stem = f'Free holes in address order have sizes {holes} KiB. A request of {req} KiB uses {policy} fit, choosing the first hole in address order on ties. How many KiB remain in the selected hole?'
        why = f'The {policy} eligible hole is number {idx+1}, of size {h} KiB.\nSubtract {req} KiB to leave {v} KiB.'
    elif skill == 'bubble_sort':
        a = [5+variant,1,4,2,3,6+level]
        passes = 1+level
        result, swaps = bubble(a, passes)
        v = swaps
        stem = f'Apply {passes} left-to-right passes of ascending bubble sort to {a}. Each pass compares adjacent elements and skips the suffix fixed by earlier passes. Count swaps in those passes.'
        why = f'After {passes} passes the array is {result}.\nCounting each adjacent exchange gives {swaps} swaps.'
    else:
        return later_question(skill, level, variant)
    unit = {'disk_scheduling':'cylinders', 'disk_structure':('milliseconds' if level == 0 else 'bytes'), 'contiguous_allocation':'KiB'}.get(skill, 'count')
    return stem, F(v), why, unit


def later_question(skill, level, variant):
    n = 2*level + variant
    if skill == 'data_hazards_forwarding':
        count = 3+level+variant
        forwarding = variant == 0
        stalls = 0 if forwarding else 2*(count-1)
        v = count+4+stalls
        instructions = ['ADD R1,R0,R0'] + ['ADD R1,R1,R0']*(count-1)
        stem = f'A 5-stage in-order pipeline uses IF, ID, EX, MEM, WB, one cycle each. Registers written in WB are readable in ID in the same cycle. Each ADD reads its source in ID and produces its result at the end of EX. {"Full EX-to-EX forwarding is available." if forwarding else "No forwarding is available."} There are no other hazards. For {instructions}, find the total cycles from the first IF through the last WB.'
        why = f'Each consecutive ADD depends on the previous one; {"forwarding removes these stalls" if forwarding else "each dependency stalls ID for two cycles"}.\nThe ideal {count}+4 cycles plus {stalls} stalls gives {v} cycles.'
        unit = 'cycles'
    elif skill == 'c_pointer_arithmetic':
        a = [2+n,5+n,8+n,11+n,14+n]
        i = 1+variant; step = 1+level%2
        v = a[i+step]-a[i-1]
        stem = f'In standard C, what integer is printed by `int a[] = {{{", ".join(map(str,a))}}}; int *p = a + {i}; printf("%d", *(p + {step}) - *(p - 1));`? Assume stdio.h is included.'
        why = f'The pointer p refers to a[{i}]; the two dereferences read a[{i+step}] and a[{i-1}].\nSubtract {a[i-1]} from {a[i+step]} to get {v}.'
        if level == 2:
            v = a[1] + a[4] - a[0]
            stem = f'In standard C, what integer is printed by `int a[] = {{{", ".join(map(str,a))}}}; int *p = a + 2; printf("%d", *(p - 1) + *(a + 4) - p[-2]);`? Assume stdio.h is included.'
            why = f'The three expressions read a[1], a[4] and a[0], respectively.\nTheir signed sum is {a[1]} + {a[4]} - {a[0]} = {v}.'
        unit = 'integer'
    elif skill == 'c_operator_precedence':
        a,b,c = 2+n, 3+variant, 2+level
        v = int(a+b*c > a*c and b < c+3)
        stem = f'In standard C, what integer is printed by `int a={a}, b={b}, c={c}; printf("%d", a + b * c > a * c && b < c + 3);`? Assume stdio.h is included.'
        why = f'Multiply and add before evaluating comparisons; combine the resulting truth values using &&.\nThe expression evaluates to {v}, the integer printed by printf.'
        if level == 2:
            v = int(((a & b) + (c << 1) == a) or (b % c == 0))
            stem = f'In standard C, what integer is printed by `int a={a}, b={b}, c={c}; printf("%d", (a & b) + (c << 1) == a || b % c == 0);`? Assume stdio.h is included.'
            why = f'The bitwise and is {a & b}, the shifted value is {c << 1}, and the remainder is {b % c}.\nEvaluate the two equality tests, then their logical OR, to get {v}.'
        unit = 'integer'
    elif skill == 'c_switch':
        x = 1+variant; a=2+level; b=3+variant; c=4+level
        v = (a if x==1 else 0)+b
        stem = f'In standard C, what integer is printed by `int x={x}, y=0; switch(x) {{ case 1: y += {a}; case 2: y += {b}; break; default: y += {c}; }} printf("%d", y);`? Assume stdio.h is included.'
        why = f'Execution enters case {x}; case 1 falls through to case 2, whose break exits the switch.\nThe accumulated value is {v}.'
        if level == 2:
            v = (2*a if x == 1 else 0) + b + c
            stem = f'In standard C, what integer is printed by `int x={x}, y=0; switch(x) {{ case 1: y += {a}; case 2: y = 2*y + {b}; case 3: y += {c}; break; default: y = -1; }} printf("%d", y);`? Assume stdio.h is included.'
            why = f'Enter case {x} and follow the fall-through through cases 2 and 3 before the break.\nThe resulting value of y is {v}.'
        unit = 'integer'
    elif skill == 'circular_queue':
        size = 5+level; enq1=3+variant; deq=1+variant; enq2=2+level
        # Start empty, represented by front = rear = -1; rear is last occupied slot.
        q=[]; front=rear=-1
        for op in ['E']*enq1+['D']*deq+['E']*enq2:
            if op=='E':
                if not q: front=0 if rear == -1 else (rear+1)%size
                rear=(rear+1)%size; q.append(1)
            else:
                q.pop(0); front=(front+1)%size
                if not q: front=rear=-1
        v = rear if variant else front
        which = 'rear' if variant else 'front'
        stem = f'A circular queue has {size} slots indexed 0 to {size-1}; front points to the oldest entry and rear to the newest. Initially both are -1. On first enqueue both become 0; later enqueue advances rear modulo {size}, and dequeue advances front modulo {size}. Perform {enq1} enqueues, {deq} dequeues, then {enq2} enqueues. No operation overflows or empties the queue. What is the final {which} index?'
        why = f'Advance the rear for each enqueue and the front for each dequeue, wrapping modulo {size}.\nThe final front is {front} and rear is {rear}.'
        unit = 'index'
    elif skill == 'dfa_minimization':
        mod = 2+level
        # All residues are reachable and distinguished by a suffix leading to residue 0.
        transitions = [(i, (i+1)%mod) for i in range(mod)]
        v = mod
        stem = f'A DFA over alphabet {{0,1}} has states 0 through {mod-1}, start state {variant%mod} and only accepting state {variant%mod}. On input 0 it stays in the same state; on input 1 it moves as follows: {transitions}. Treat each pair as (source, destination). How many states does its minimal complete DFA have?'
        why = f'All {mod} states are reachable by repeated 1s.\nEvery pair is distinguishable by a suitable number of 1s leading one state to acceptance, so none can merge.'
        if level == 2:
            accepting = [variant, variant + 2]
            v = minimal_cycle_states(transitions, accepting)
            stem = f'A DFA over alphabet {{0,1}} has states 0 through 3, start state {variant}, and accepting states {accepting}. On input 0 it stays in the same state; on input 1 it moves as follows: {transitions}. Treat each pair as (source, destination). How many states does its minimal complete DFA have?'
            why = f'All four states are reachable. States {accepting} behave alike, as do the other two.\nThe accepting and nonaccepting classes are distinguishable, so the minimal DFA has two states.'
        unit = 'states'
    elif skill == 'cayley_hamilton':
        a=1+level; d=2+variant; b=1+n; c=1
        trace=a+d; det=a*d-b*c
        v=trace*a-det
        stem = f'Let A = [[{a}, {b}], [{c}, {d}]]. Using its characteristic polynomial, find the entry in row 1, column 1 of A squared.'
        why = f'Cayley-Hamilton gives A² - {trace}A + ({det})I = 0.\nThe requested entry is {trace} times {a} minus {det}, namely {v}.'
        unit = 'integer'
    elif skill == 'central_tendency_variability':
        a=[1+n,2+n,2+n,3+n,7+n]
        if level==0: v=F(sum(a),len(a)); what='mean'
        elif level==1: v=sorted(a)[len(a)//2]; what='median'
        else:
            mean=F(sum(a),len(a)); v=sum((F(x)-mean)**2 for x in a)/len(a); what='population variance (divide by n)'
        stem=f'For the data {a}, calculate the {what}.'
        why=f'The sum is {sum(a)} and the sorted observations are {sorted(a)}.\nApplying the stated statistic gives {v}.'
        unit='units squared' if level==2 else 'units'
    elif skill == 'delay_throughput':
        if level==0:
            bits=8000+1000*variant; rate=1000000
            v=F(bits*1000,rate)
            stem=f'A {bits}-bit packet is sent on a link of {rate} bits/s. Find its transmission delay.'
            why=f'Transmission time is packet bits divided by link bits per second.\nConverting to milliseconds gives {v} ms.'
            unit='milliseconds'
        elif level==1:
            distance=600+100*variant; speed=200000
            v=F(distance*1000,speed)
            stem=f'A signal travels {distance} km at {speed} km/s. Find its one-way propagation delay.'
            why=f'Propagation time is distance divided by propagation speed.\nConvert seconds to milliseconds to get {v} ms.'
            unit='milliseconds'
        else:
            bits=8000+variant*8000; tx=8+8*variant; prop=6
            v=F(bits*1000,tx+2*prop)
            stem=f'A stop-and-wait sender transmits a {bits}-bit data frame in {tx} ms over a link with one-way propagation delay {prop} ms. ACK transmission and processing times are negligible. Find the long-run payload throughput.'
            why=f'One frame cycle takes {tx} + 2×{prop} ms.\nDivide {bits} bits by that cycle time in seconds to obtain {v} bits/s.'
            unit='bits per second'
    elif skill == 'distance_vector_routing':
        direct=8+n; link1=2+variant; adv1=4+level; link2=4+level; adv2=5+variant
        v=min(direct,link1+adv1,link2+adv2)
        stem=f'Router R has a direct route to destination T of cost {direct}. Its links to neighbors P and Q cost {link1} and {link2}; in one simultaneous distance-vector exchange P advertises cost {adv1} to T and Q advertises cost {adv2} to T. What cost does R select for T?'
        why=f'The candidate costs are {direct}, {link1}+{adv1}, and {link2}+{adv2}.\nThe Bellman-Ford update chooses their minimum, {v}.'
        unit='cost units'
    else:
        raise ValueError(skill)
    return stem,F(v),why,unit



def additional():
    """Additional forms that exercise operations beyond the core traces."""
    out=[]
    def add(skill, stem, value, unit, solution, level=1):
        out.append((skill, stem, F(value), unit, solution, level))
    for ways in (1, 4, 16):
        sets=16//ways
        offset=4; index=(sets.bit_length()-1); tag=16-offset-index
        mode='fully associative' if ways==16 else ('direct mapped' if ways==1 else '4-way set associative')
        add('cache_mapping', f'A 16-bit byte address selects a {mode} cache of 16 lines, each holding 16 bytes. How many tag bits are needed?', tag, 'bits', f'The offset uses {offset} bits and the {sets} sets use {index} index bits.\nThe other {tag} address bits form the tag.')
    for policy in ('FIFO', 'LRU'):
        refs=[1,2,3,1,4,2,1,5,2,3,1]
        misses=replace(refs,3,policy)
        add('cache_replacement', f'An initially empty fully associative cache holds 3 blocks and uses {policy}. For block references {refs}, how many cache misses occur?', misses, 'misses', f'Trace the resident blocks using {policy} to select a victim on a full-cache miss.\nThe trace contains {misses} misses.', 1)
    for size in (4000,8000):
        seek=4; rpm=6000; rate=1000000
        v=F(seek)+F(30000,rpm)+F(size*1000,rate)
        add('disk_structure', f'A disk seek takes {seek} ms and it rotates at {rpm} rpm. A {size}-byte block transfers at {rate} bytes/s. Assuming an average half revolution of rotational wait, find the average access time.', v, 'milliseconds', f'The average rotational wait is {F(30000,rpm)} ms and transfer takes {F(size*1000,rate)} ms.\nAdd these to the {seek} ms seek to get {v} ms.', 2)
    for fault in (F(1,1000), F(1,2000)):
        hit=100; service=1000100
        v=(1-fault)*hit+fault*service
        add('demand_paging',f'A memory access takes {hit} ns without a page fault and {service} ns when a fault occurs, including the restarted access. The fault probability is {fault}. Find effective access time.',v,'nanoseconds',f'Weight the two access times by their respective probabilities.\n(1 - {fault}) * {hit} + {fault} * {service} = {v} ns.',2)
    for v in (0,1):
        a=[4+v,3,2,1]; sorted_a,swaps=bubble(a,2)
        add('bubble_sort',f'Apply two complete left-to-right bubble-sort passes to {a}, skipping the sorted suffix on the second pass. What is the value at index 1 of the resulting array?',sorted_a[1],'integer',f'The two passes produce {sorted_a}.\nThe element at zero-based index 1 is {sorted_a[1]}.')
    for a in (2,3):
        det=a*2-1
        value=F(2,det)
        add('cayley_hamilton',f'For A = [[{a}, 1], [1, 2]], use the characteristic polynomial to find the entry in row 1, column 1 of A inverse.',value,'inverse-matrix entry',f'The trace is {a+2} and determinant is {det}; Cayley-Hamilton gives A inverse = (({a+2})I - A)/{det}.\nIts first diagonal entry is 2/{det}.',2)
    for shift in (0,1):
        data=[1+shift,2+shift,2+shift,3+shift,7+shift]
        add('central_tendency_variability',f'Find the unique mode of the observations {data}.',2+shift,'units',f'The value {2+shift} occurs twice and every other value occurs once.\nThe unique mode is {2+shift}.')
        data=[1+shift,1+shift,3+shift,3+shift]
        mean=2+shift
        var=F(sum((x-mean)**2 for x in data),len(data))
        sd = F(math.isqrt(var.numerator), math.isqrt(var.denominator))
        add('central_tendency_variability',f'Find the population standard deviation of the observations {data}, dividing the squared deviations by n.',sd,'units',f'The mean is {mean} and the population variance is {var}.\nThe square root is {sd}.')
    for hops in (2,3):
        bits=8000; rate=1000000; prop=3
        value=hops*(F(bits*1000,rate)+prop)
        add('delay_throughput',f'A {bits}-bit packet travels over {hops} identical store-and-forward links, each {rate} bits/s with {prop} ms propagation delay. Ignore all other delays. Find the end-to-end delay.',value,'milliseconds',f'Each link adds {bits}/{rate} seconds transmission and {prop} ms propagation.\nMultiply the per-link total by {hops} to obtain {value} ms.',2)
    for forwarding in (False, True):
        stalls = 1 if forwarding else 2
        mode = 'MEM-to-EX forwarding is available' if forwarding else 'no forwarding is available'
        add('data_hazards_forwarding', f'A 5-stage in-order pipeline has IF, ID, EX, MEM, WB, each one cycle. Register writes in WB are visible to ID in that cycle. A load produces its value at the end of MEM; {mode}. The instructions are `LW R1,0(R0); ADD R2,R1,R0; ADD R3,R0,R0`. Assume no other hazards. How many cycles elapse from the first IF through the last WB?', 7+stalls, 'cycles', f'The dependent ADD waits {stalls} cycle(s) for the load value.\nThree instructions normally take 7 cycles, so the total is {7+stalls}.', 2)
    return out


def generate(seed=0):
    rows=[]
    for skill in SKILLS:
        for level in range(3):
            for variant in range(2):
                stem,value,solution,unit=question(skill,level,variant)
                parts=dict(zip(('concepts','length','insight','calculation'), ((1,1,1,1),(2,2,2,2),(3,3,3,3))[level]))
                row=dict(id=f'g_{FAMILY}_{len(rows)+1:04d}',family=FAMILY,format='numeric',
                         question_text=stem+f' Give your answer in {unit}; use an exact integer or fraction, or round to 3 decimal places.',
                         answer=str(value),answer_value=float(value),tolerance=0 if value.denominator==1 else 0.0005,
                         solution=solution,tests=[dict(skill=skill,w=1)],difficulty_parts=parts,
                         difficulty_raw=sum(parts.values()),checked_by='independent test re-solves stem')
                if skill == 'cache_mapping' and level == 0:
                    block = 16
                    sets = 4 << variant
                    address = block * (sets * (3 + variant) + 2 + variant) + 3
                    entries = [(str(value), ''), (str(value+1), 'Rounds the block number up instead of down.'),
                               (str(address), 'Treats the byte address itself as the block number.'),
                               (str(value-1), 'Subtracts one from the zero-based block number.')]
                    random.Random(seed).shuffle(entries)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[x for x,_ in entries],
                               distractor_reasons=[r for _,r in entries],
                               answer='ABCD'[next(i for i,(_,reason) in enumerate(entries) if not reason)])
                    row['question_text'] = stem
                if skill == 'c_switch' and level == 0 and variant == 0:
                    entries=[(str(value),''), (str(2+level),'Stops after case 1 and misses fall-through.'),
                             (str(3+variant),'Starts at case 2 instead of case 1.'), (str(4+level),'Runs the default case instead of case 1.')]
                    random.Random(seed+1).shuffle(entries)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[x for x,_ in entries],
                               distractor_reasons=[r for _,r in entries],
                               answer='ABCD'[next(i for i,(_,reason) in enumerate(entries) if not reason)], question_text=stem)
                if skill == 'central_tendency_variability' and level == 0 and variant == 0:
                    total=sum([1,2,2,3,7]); count=5
                    entries=[(str(value),''), (str(total),'Reports the sum without dividing.'),
                             (str(F(total,count-1)),'Divides the sum by n-1 instead of n.'),
                             (str(F(total,count+1)),'Divides the sum by n+1 instead of n.')]
                    random.Random(seed+2).shuffle(entries)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[x for x,_ in entries],
                               distractor_reasons=[r for _,r in entries],
                               answer='ABCD'[next(i for i,(_,reason) in enumerate(entries) if not reason)], question_text=stem)
                if skill == 'disk_structure' and level > 0:
                    cylinders=100+10*(level*2+variant); tracks=4+variant; sectors=20+level; size=512
                    entries=[(str(value), ''), (str(cylinders*sectors*size), 'Omits the tracks per cylinder.'),
                             (str(cylinders*tracks*size), 'Omits the sectors per track.'),
                             (str(cylinders*tracks*sectors), 'Counts sectors instead of bytes.')]
                    random.Random(seed+level*3+variant).shuffle(entries)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[x for x,_ in entries],
                               distractor_reasons=[r for _,r in entries],
                               answer='ABCD'[next(i for i,(_,reason) in enumerate(entries) if not reason)], question_text=stem)
                if skill == 'data_hazards_forwarding' and variant == 1:
                    count=3+level+variant
                    entries=[(str(value), ''), (str(count+4), 'Ignores every dependency stall.'),
                             (str(count+4+count-1), 'Adds only one stall per dependency.'),
                             (str(count+4+3*(count-1)), 'Adds three stalls per dependency instead of two.')]
                    random.Random(seed+level+8).shuffle(entries)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[x for x,_ in entries],
                               distractor_reasons=[r for _,r in entries],
                               answer='ABCD'[next(i for i,(_,reason) in enumerate(entries) if not reason)], question_text=stem)
                rows.append(row)
    for skill, stem, value, unit, solution, level in additional():
        parts=dict(zip(('concepts','length','insight','calculation'), ((1,1,1,1),(2,2,2,2),(3,3,3,3))[level]))
        rows.append(dict(id=f'g_{FAMILY}_{len(rows)+1:04d}', family=FAMILY, format='numeric',
                         question_text=stem+f' Give your answer in {unit}; use an exact integer or fraction, or round to 3 decimal places.',
                         answer=str(value), answer_value=float(value), tolerance=0 if value.denominator==1 else 0.0005,
                         solution=solution, tests=[dict(skill=skill,w=1)], difficulty_parts=parts,
                         difficulty_raw=sum(parts.values()), checked_by='independent test re-solves stem'))
    for shift in (0, 1):
        values = [5+shift, 4, 3, 2, 1]
        correct = bubble(values, 2)[0]
        choices = [(correct, ''), (bubble(values, 1)[0], 'Stops after one pass.'),
                   (sorted(values), 'Continues until the array is completely sorted.'),
                   (values, 'Makes no passes.')]
        random.Random(seed+shift).shuffle(choices)
        rows.append(dict(id=f'g_{FAMILY}_{len(rows)+1:04d}', family=FAMILY, format='mcq',
                         question_text=f'Apply two left-to-right ascending bubble-sort passes to {values}, skipping the sorted suffix on the second pass. What array results?',
                         options=[str(a) for a,_ in choices], distractor_reasons=[r for _,r in choices],
                         answer='ABCD'[next(i for i,(_,reason) in enumerate(choices) if not reason)],
                         solution=f'Carry out adjacent comparisons left to right twice.\nThe resulting array is {correct}.',
                         tests=[dict(skill='bubble_sort',w=1)], difficulty_parts=dict(concepts=2,length=2,insight=2,calculation=2),
                         difficulty_raw=8, checked_by='independent test simulation'))
    for row in rows:
        if row['format'] == 'mcq' and row['tests'][0]['skill'] == 'cache_mapping':
            row['signals'] = ['cache_basics' if reason == 'Treats the byte address itself as the block number.' else None
                              for reason in row['distractor_reasons']]
    return rows


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
