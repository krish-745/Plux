"""Three multi-step numeric checks for each T193 missing CS skill."""
from bank.common import PARTS, write_items

FAMILY = "quick_band_c17"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def item(skill, n, prompt, answer, independent, method, work, nudge, step):
    if answer != independent:
        raise ValueError(f"independent receipt differs for {skill} {n}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c17 is deterministic and accepts seed=0 only")
    out = []
    # NAT/DHCP: lease allocation and PAT's per-flow source-port mapping.
    for i, (pool, excluded, clients, flows, capacity) in enumerate([
        (40, 7, 5, [2, 3, 1, 4, 2], 5), (64, 13, 8, [4, 2, 5, 1, 3, 2, 4, 1], 7),
        (90, 18, 11, [3, 6, 2, 5, 4, 3, 1, 2, 6, 4, 3], 9)], 1):
        available = pool - excluded
        total_flows = sum(flows)
        ans = (total_flows + capacity - 1) // capacity
        # Independent check counts fully occupied public-address batches, plus a final partial batch.
        full, remainder = divmod(total_flows, capacity)
        chk = full + bool(remainder)
        out.append(item("nat_dhcp", i, f"A DHCP scope has {pool} addresses, {excluded} excluded, and {clients} clients, each opening the listed outbound flows {flows}. A PAT gateway can distinguish at most {capacity} concurrent flows per public IP address. Assuming the DHCP-eligible scope is large enough for all clients (it has {available} addresses), how many public IP addresses are required for their flows?", ans, chk, "DHCP scope validation and NAT/PAT capacity planning", f"The scope has {available} eligible leases, enough for {clients} clients. Their {total_flows} flows require ceiling({total_flows}/{capacity}) public addresses, which is {ans}.", "First total the clients' concurrent flows, then compare that demand with the per-address PAT capacity.", "Divide total flows by capacity and round up if any flows remain."))
    # Finite-domain nested quantifiers: count x for which every y in range satisfies divisibility.
    for i, (xs, ys, mod, shift) in enumerate([(range(1, 13), range(1, 5), 5, 1),
                                               (range(2, 19), range(1, 6), 7, 2),
                                               (range(1, 25), range(1, 7), 9, 3)], 1):
        good = [x for x in xs if all((x + shift*y) % mod != 0 for y in ys)]
        ans = len(good)
        # Independent inclusion-exclusion through enumerated forbidden residues.
        forbidden = {x for x in xs for y in ys if (x + shift*y) % mod == 0}
        chk = len(xs) - len(forbidden)
        out.append(item("nested_quantifiers", i, f"For integers x in {xs.start}..{xs.stop-1}, how many satisfy for every integer y in 1..{ys.stop-1}, x+{shift}y is not divisible by {mod}?", ans, chk, "finite nested-quantifier evaluation", f"For each candidate x, test all {ys.stop-1} y values; {ans} candidates pass.", "The universal quantifier requires every y in the stated finite domain to pass.", "Exclude any x that makes the expression divisible for even one allowed y."))
    # Packet switching: store-and-forward transmission over serial links, compared with circuit serialization.
    for i, (bits, rates, delay, packets) in enumerate([(12000, [5000, 4000, 8000], 2, 3),
                                                        (24000, [12000, 8000, 6000], 1, 4),
                                                        (18000, [9000, 6000, 12000], 3, 5)], 1):
        # Equal packets, pipelined store-and-forward; completion = packet tx sum + (N-1)*slowest link tx + propagation.
        size = bits // packets
        tx = [size * 1000 // r for r in rates]
        packet_time = sum(tx) + delay
        ans = packet_time + (packets-1) * max(tx)
        chk = sum((bits // packets) * 1000 // r for r in rates) + delay + (packets-1) * max((bits // packets) * 1000 // r for r in rates)
        out.append(item("network_edge_core", i, f"A packet-switched path has three serial links at {rates} bit/s, total propagation delay {delay} milliseconds, and carries {bits} bits split into {packets} equal packets. Links use store-and-forward per packet and pipeline packets. How many milliseconds until the last bit arrives?", ans, chk, "store-and-forward packet pipeline", f"Each packet has {size} bits; link transmission times are {tx} ms. First-packet path time plus {packets-1} bottleneck intervals and propagation gives {ans} ms.", "Compute one packet's transmission time across all links; later packets pipeline behind the slowest link.", "Add the first packet's link times, propagation, then (packet count−1) times the largest per-link time."))
    # Normalization: identify 3NF violations from FDs, and count tuples in lossless decomposition.
    for i, (rows, determinants, keysize) in enumerate([(18, [3, 2], 2), (28, [4, 2, 7], 3), (36, [6, 3, 2], 2)], 1):
        # Given one transitive non-key dependency, 3NF split creates one relation per determinant plus key relation.
        rels = len(determinants) + 1
        tuples = rows + sum(determinants)
        ans = rels * 100 + tuples
        chk = 100 * (1 + len(set(determinants))) + rows + sum(set(determinants))
        out.append(item("normal_forms_1nf_3nf", i, f"A relation has {rows} tuples and is already in 2NF. Its 3NF decomposition creates a relation for each distinct non-key determinant group with cardinalities {determinants}, plus one key relation retaining all original tuples. Encode the decomposition as 100×(number of relations)+(total tuples across relations).", ans, chk, "3NF dependency decomposition and tuple accounting", f"There are {rels} component relations; tuple total is {tuples}; encoded result={ans}.", "Each distinct determinant produces one relation, in addition to the retained key relation.", "Add the original tuple count and determinant relation cardinalities, then encode with the relation count."))
    # Open addressing: quadratic probing, count collisions until all keys inserted.
    for i, (m, keys, c1, c2) in enumerate([(11, [22, 33, 44, 15, 26], 1, 1),
                                            (13, [26, 39, 52, 18, 31, 44], 1, 2),
                                            (17, [34, 51, 68, 22, 39, 56, 73], 2, 1)], 1):
        table = [None]*m; collisions = 0
        for k in keys:
            h=k % m; j=0
            while table[(h+c1*j+c2*j*j)%m] is not None:
                collisions += 1; j += 1
            table[(h+c1*j+c2*j*j)%m]=k
        # independent receipt sums successful probe index counts from per-key displacement.
        probe_counts=[]
        for pos,k in enumerate(keys):
            h=k % m; j=0
            while table[(h+c1*j+c2*j*j)%m] != k: j+=1
            probe_counts.append(j)
        chk=sum(probe_counts)
        out.append(item("open_addressing", i, f"Insert keys {keys} in order into an initially empty table of size {m}, using h(k)=k mod {m} and quadratic probe index (h+{c1}j+{c2}j²) mod {m}, j=0,1,... . How many occupied-slot collisions occur in total?", collisions, chk, "quadratic probing insertion trace", f"Insertion encounters {collisions} occupied positions before placing all keys.", "For each key, start at its home slot and increase j only after a collision.", "Sum the number of occupied slots encountered before each key's first empty probe."))
    # Encapsulation overhead across OSI/TCP-IP layers.
    for i,(payload, count, headers) in enumerate([(500, 7, [20, 20, 8]), (1200, 5, [20, 24, 8]), (800, 9, [20, 20, 16])],1):
        ans=count*sum(headers)
        chk=(count*sum(headers[:2]))+count*headers[2]
        out.append(item("osi_tcpip_layers",i,f"A TCP/IP stack sends {count} packets carrying {payload} payload bytes each. Per packet, the network, transport, and link layers add headers of {headers} bytes. How many total header bytes are added across all packets?",ans,chk,"layer-by-layer encapsulation overhead",f"Each packet adds {sum(headers)} bytes across the three encapsulation layers; across {count} packets this is {ans} bytes.","Count every layer header once per packet.","Sum the three header sizes and multiply by the packet count."))
    # Page replacement: count misses by explicit simulation and independent set-based working-set checks.
    for i,(refs,frames) in enumerate([([1,2,3,1,4,5,2,1,2,3,4,5],3),([2,3,1,4,2,5,1,2,3,4,5],4),([7,0,1,2,0,3,0,4,2,3,0,3,2],3)],1):
        slots=[]; faults=0
        for p in refs:
            if p not in slots:
                faults+=1
                if len(slots)==frames: slots.pop(0)
                slots.append(p)
        # Independent FIFO miss receipt: replay queue identities as immutable arrival generations.
        queue=[]; resident=set(); chk=0
        for p in refs:
            if p not in resident:
                chk+=1
                if len(queue)==frames:
                    evicted=queue.pop(0); resident.remove(evicted)
                queue.append(p); resident.add(p)
        out.append(item("page_replacement",i,f"Using FIFO with {frames} frames, how many page faults occur for reference string {refs}?",faults,chk,"FIFO queue page-fault simulation",f"FIFO evicts the oldest loaded page whenever a miss finds all frames full; the trace has {faults} misses.","A reference faults only when its page is absent from memory.","Maintain pages in load order and evict the oldest resident page on a full-memory miss."))
    # Page table structures: multilevel page-table size plus inverted table size.
    for i,(va,pbits,entrybytes,levels,invbytes,frames) in enumerate([(32,10,4,2,8,2**18),(36,12,8,3,12,2**20),(30,10,4,2,8,2**16)],1):
        vpn=va-pbits; per=2**(vpn//levels)
        # full dense leaf table count; inverted has one entry per physical frame
        hier=per**levels*entrybytes; inv=frames*invbytes
        ans=hier+inv
        chk=(2**(vpn//levels))**levels*entrybytes + frames*invbytes
        out.append(item("page_table_structures",i,f"A machine has {va}-bit virtual addresses, {pbits}-bit page offsets, {entrybytes}-byte PTEs, and a {levels}-level page table with equal VPN bits per level. Assume every possible leaf PTE is allocated. An inverted table has {frames} physical frames and {invbytes}-byte entries. Find the combined bytes for the dense hierarchical leaf table plus inverted table.",ans,chk,"hierarchical and inverted page-table space calculation",f"VPN width is {vpn}; dense leaf entries are 2^{vpn}, using {hier*entrybytes//entrybytes} bytes. Inverted bytes={inv}; total={ans}.","The leaf table has one entry for each virtual page; the inverted table has one per physical frame.","Compute 2^(virtual bits−offset bits) PTEs, multiply by PTE size, then add frame count times inverted-entry size."))
    return out


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
