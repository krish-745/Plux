"""Trace concrete state changes in SQL, runtimes, caches and service infrastructure."""

from collections import Counter, OrderedDict, defaultdict, deque
from contextlib import closing
from fractions import Fraction as F
from functools import partial
from itertools import combinations, groupby
from math import ceil
import sqlite3

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases
from bank.families.quick_systems.alternate import ALTERNATES

FAMILY = "quick_systems"


def sql(rng, level, mode):
    rows = [(rng.randrange(1, 5), rng.randrange(1, 12)) for _ in range(7 + 3 * level)]
    akey = rng.choice(rows)[0]
    limit = rng.randrange(4, 9)
    if mode == "join":
        ranked = [(i, k, units) for i, (k, units) in enumerate(rows)]
        by_key = {}
        for i, k, units in sorted(ranked, key=lambda row: (row[2], -row[0])):
            by_key[k] = i
        command = ("SELECT SUM(id) FROM (SELECT DISTINCT ON (k) id FROM events "
                   "ORDER BY k, units DESC, id ASC) AS chosen")
        reference = ("SELECT SUM(id) FROM (SELECT id, ROW_NUMBER() OVER "
                     "(PARTITION BY k ORDER BY units DESC, id ASC) AS r FROM events) WHERE r = 1")
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.execute("CREATE TABLE events (id INTEGER, k INTEGER, units INTEGER)")
            conn.executemany("INSERT INTO events VALUES (?, ?, ?)", ranked)
            b, = conn.execute(reference).fetchone()
        return Case(f"PostgreSQL table events has rows (id, k, units) {ranked}. What scalar does this query return?\n\n"
                    f"```sql\n{command}\n```", f"PostgreSQL keeps the first row for each k under the given order. Its "
                    f"chosen IDs by key are {dict(sorted(by_key.items()))}. Sum the IDs.", sum(by_key.values()), b,
                    "ordered overwrite model + equivalent SQLite window-function query",
                    "The first row for each k is determined by the complete ORDER BY.",
                    "Keep the row with the greatest units for each key, using the smaller ID to break ties.")
    elif mode == "group":
        ranks = []
        totals = {k: sum(cost for owner, cost in rows if owner == k) for k in {row[0] for row in rows}}
        a = sum(value >= limit for value in totals.values())
        command = f"SELECT COUNT(*) FROM (SELECT k FROM events GROUP BY k HAVING SUM(units) >= {limit}) AS selected"
        setup = ""
        steps = "Group by `k`, sum each group, apply `HAVING` to those sums and count the groups left."
        work = f"The grouped totals are {dict(sorted(totals.items()))}. Count only groups whose total reaches the threshold."
    else:
        ranks = []
        matched = [cost for owner, cost in rows if owner == akey and cost >= limit]
        a = sum(matched)
        command = f"SELECT COALESCE(SUM(units), 0) FROM events WHERE k = {akey} AND units >= {limit}"
        setup = ""
        steps = "Apply both comparisons to each row. The sum of zero matching rows becomes zero through `COALESCE`."
        work = f"Rows meeting both conditions have units {matched}. Add those units, using zero for an empty result."
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript("CREATE TABLE events (k INTEGER, units INTEGER); CREATE TABLE accounts (id INTEGER, weight INTEGER);")
        conn.executemany("INSERT INTO events VALUES (?, ?)", rows)
        conn.executemany("INSERT INTO accounts VALUES (?, ?)", ranks)
        b, = conn.execute(command).fetchone()
    dialect = {"join": "In PostgreSQL", "filter": "In MySQL", "group": "In a warehouse SQL query"}[mode]
    return Case(f"Events rows `(k, units)` are {rows}. {setup}{dialect}, what scalar does this query return?\n\n```sql\n"
                f"{command}\n```", work, a, b, "direct relational calculation + independent SQLite execution of portable SQL",
                "Read the query from its input and filtering clauses outward.", steps)


def spark(rng, level):
    pairs = [(rng.choice("abc"), rng.randrange(1, 14)) for _ in range(8 + 4 * level)]
    target = rng.choice(pairs)[0]
    a = sum(v for k, v in pairs if k == target)
    chunks = [pairs[i::level + 2] for i in range(level + 2)]
    combined = Counter()
    for chunk in chunks:
        local = Counter()
        for k, v in chunk:
            local[k] += v
        combined.update(local)
    return Case(f"A PySpark pair RDD contains {pairs}. After `reduceByKey(lambda x, y: x + y)`, "
                f"what value is associated with `{target}`?", f"The matching values are {[v for k, v in pairs if k == target]}. "
                "Add them. Partition-local sums can be combined in any order because addition is associative and commutative.",
                a, combined[target], "global key filter + partition-local combiners", "The reducer is applied independently per key.",
                "Keep only pairs with the requested key, or add its partial results across partitions.")


def round_robin(rng, level):
    n = rng.randrange(3, 7) + level
    jobs = rng.randrange(n + 3, 9 * n)
    start, server = rng.randrange(n), rng.randrange(n)
    offset = (server - start) % n
    a = len(range(offset, jobs, n))
    queue = deque(range(n))
    queue.rotate(-start)
    assigned = Counter()
    for _ in range(jobs):
        assigned[queue[0]] += 1
        queue.rotate(-1)
    return Case(f"A round-robin load balancer has servers 0 through {n - 1} in cyclic order. It sends the first request "
                f"to server {start}, then advances by one server each time. Out of {jobs} requests, how many go to server {server}?",
                f"The first zero-based request index for server {server} is {offset}. The other eligible indices are separated by {n}.",
                a, assigned[server], "arithmetic progression + deque rotation", "Each full cycle assigns one request to each server.",
                "Find the target server’s offset from the starting server, then count matching positions less than the request total.",
                ((len(range(server, jobs, n)), "This starts routing at server zero."),
                 (len(range(offset, jobs + 1, n)), "This includes a request at the exclusive upper bound."),
                 (len(range((-offset) % n, jobs, n)), "This steps through servers in decreasing order."),
                 (jobs, "This sends every request to the same server.")), range(jobs + 1))


def ring(rng, level):
    size = 30 + 10 * level
    original = sorted(rng.sample(range(size), 3 + level))
    new = rng.choice([i for i in range(size) if i not in original])
    keys = rng.sample(range(size), 7 + 4 * level)
    predecessor = max((s for s in original if s < new), default=original[-1])
    affected = [k for k in keys if 0 < (k - predecessor) % size <= (new - predecessor) % size]
    servers = sorted([*original, new])

    def owner(key, nodes):
        return next((s for s in nodes if s >= key), nodes[0])

    b = sum(owner(k, original) != owner(k, servers) for k in keys)
    return Case(f"A consistent-hashing ring has coordinates 0 through {size - 1}, growing clockwise. Existing server "
                f"locations are {original}. Stored keys hash to {keys}. A key belongs to the first clockwise server at or "
                f"after its coordinate, wrapping as needed. Add a server at {new}. How many listed keys change owner?",
                f"The new server receives keys on the clockwise interval immediately after {predecessor} through {new} "
                f"inclusive. The keys in that interval are {affected}.", len(affected), b,
                "affected predecessor interval + independent ownership replay", "Only the added server’s predecessor boundary matters.",
                "Mark the clockwise interval from the old predecessor (exclusive) to the new server (inclusive), accounting for wrapping.")


def cache(rng, level, mode):
    n = 2 + level
    requests = [rng.choice("abcde"[:n + 2]) for _ in range(8 + 4 * level)]
    if mode == "unbounded":
        a = len(set(requests))
        misses = []
        for i, key in enumerate(requests):
            if key not in requests[:i]:
                misses.append(i)
        setup = "It has unlimited space and never expires entries."
        step = "Under cache-aside, a miss reads the backing store and populates the cache; later reads of that key are hits."
        method = "distinct keys + first-touch trace"
    else:
        cached = OrderedDict()
        a = 0
        for key in requests:
            if key in cached:
                cached.move_to_end(key)
            else:
                a += 1
                cached[key] = None
                if len(cached) > n:
                    cached.popitem(last=False)
        misses, last = [], {}
        for i, key in enumerate(requests):
            prev = last.get(key)
            if prev is None or len(set(requests[prev + 1:i])) >= n:
                misses.append(i)
            last[key] = i
        setup = f"It can hold {n} keys and evicts the least recently used key when full. Entries never expire with time."
        step = "Each read makes its key most recent. A miss inserts the key, evicting the oldest key if space runs out."
        method = "ordered-cache simulation + reuse distance"
    return Case(f"An initially empty cache loads a missing key from storage on its first uncached read, then caches it. "
                f"{setup} Reads in order are {requests}. How many backing-store reads occur?",
                f"Trace reads from left to right. The cache misses at zero-based positions {misses}. Only misses read backing storage.",
                a, len(misses), method, "Start with no keys in the cache.", step)


def paging(rng, level):
    page = rng.randrange(4, 13) + 4 * level
    total = rng.randrange(page + 4, page * (6 + level))
    a = ceil(F(total, page))
    b = len({i // page for i in range(total)})
    return Case(f"A stable API collection contains {total} records. Each numbered page has at most {page} records, and "
                "all pages except the last are full. How many nonempty pages must the client fetch to read all records?",
                f"There are {total // page} full pages and {total % page} records left over. Add a page only if there is a remainder.",
                a, b, "ceiling division + record-to-page enumeration", "A partial final page still requires a request.",
                "Divide the total by the page size and add one if there is any remainder.",
                ((total // page, "This leaves out the partial page when records remain."),))


def partitions(rng, level, mode):
    slots = rng.randrange(3, 8)
    keys = rng.sample(range(1, 120), 9 + level * 6)
    target = rng.randrange(slots)
    groups = defaultdict(list)
    for k in keys:
        groups[k % slots].append(k)
    a = len(groups[target])
    b = sum(k in range(target, max(keys) + 1, slots) for k in keys)
    return Case(f"A store splits rows into {slots} {mode}, indexed from zero. Each integer ID maps to ID modulo {slots}. "
                f"IDs are {keys}. How many rows are assigned to index {target}?",
                f"Reduce every key modulo {slots}. The keys assigned to the requested index are {groups[target]}.",
                a, b, "bucket construction + progression membership", "Each key belongs to its remainder bucket.",
                "Count only IDs with the target remainder. Those IDs are spaced apart by the number of buckets.")


def replication(rng, level):
    nodes = rng.randrange(3, 9) + level
    unavailable = rng.sample(range(nodes), rng.randrange(1, nodes))
    needed = nodes // 2 + 1
    a = max(0, nodes - len(unavailable) - needed)
    remaining = set(range(nodes)) - set(unavailable)
    b = max((len(remaining) - size for size in range(len(remaining) + 1)
             if any(len(group) * 2 > nodes for group in combinations(remaining, size))), default=0)
    return Case(f"A replicated service has {nodes} replicas numbered from zero. A write needs responses from a strict "
                f"majority of the original replica set. Replicas {unavailable} are down. How many additional replicas can fail "
                "while writes remain possible? If writes are already impossible, enter 0.",
                f"A strict majority needs {needed} responses. There are {len(remaining)} replicas up. "
                "Only available replicas above the threshold can fail while maintaining the quorum.", a, b,
                "quorum arithmetic + exhaustive live acknowledgment sets", "The quorum is based on the original set size.",
                "Subtract the current outages from the original count, then compare it with the strict-majority threshold.")


def queue(rng, level, mode):
    groups = 2 + level
    events = [rng.randrange(groups) for _ in range(7 + 4 * level)]
    subscriptions = [rng.sample(range(groups), rng.randrange(1, groups + 1)) for _ in range(3 + level)]
    counts = Counter(events)
    a = sum(counts[k] for sub in subscriptions for k in sub)
    b = sum(event in sub for event in events for sub in subscriptions)
    if mode == "queues":
        setup = "In a RabbitMQ direct exchange, each listed queue is bound to its listed integer routing keys."
    else:
        setup = "In a publish-subscribe system, each subscriber listens to its listed integer topics."
    return Case(f"{setup} The routing lists, one per destination, are {subscriptions}. Publications have routing values "
                f"{events} in order. Each matching destination receives one copy. How many copies are received in total?",
                f"The publication counts by routing value are {dict(sorted(counts.items()))}. For each destination, "
                "sum the counts for the values it accepts. Add the destination totals.", a, b,
                "grouped destination sums + publication-by-destination replay", "One publication can reach more than one destination.",
                "For every publication, visit every destination and count one copy if its routing list contains the value.")


def channels(rng, level):
    capacity = 2 + level
    ops = ["R", *(["S"] * (capacity + 1)), *rng.choices("SR", k=8 + 3 * level)]
    size = a = 0
    for op in ops:
        if op == "R":
            size = max(0, size - 1)
        elif size == capacity:
            a += 1
        else:
            size += 1
    queue = deque()
    b = 0
    for i, op in enumerate(ops):
        if op == "R" and queue:
            queue.popleft()
        elif op == "S":
            if len(queue) < capacity:
                queue.append(i)
            else:
                b += 1
    return Case(f"A Go channel has buffer capacity {capacity} and starts empty. Execute these nonblocking select attempts "
                f"in order: {''.join(ops)} (S = send, R = receive). When the operation cannot proceed, its default branch "
                "runs and changes nothing. How many send attempts take the default branch?",
                "Only sends on a full channel take the send default. A successful receive frees one slot.",
                a, b, "occupancy recurrence + FIFO message replay", "A default branch never queues a pending operation.",
                "On each attempt check the current occupancy before changing the buffer.")


def streams(rng, level):
    xs = rng.sample(range(1, 41), 5 + 3 * level)
    limit = rng.randrange(8, 28)
    factor = rng.randrange(2, 5)
    accepted = [x for x in xs if x >= limit and x % 2 == 0]
    a = sum(x * factor for x in accepted)
    b = factor * sum(set(range(limit + limit % 2, max(xs) + 1, 2)).intersection(xs))
    return Case(f"A Java `IntStream` over {xs} applies `filter(x -> x >= {limit} && x % 2 == 0)`, then "
                f"`map(x -> x * {factor})`, then `sum()`. What integer does it return?",
                f"The filter keeps {accepted}. Multiply each retained value by {factor} and sum the products.",
                a, b, "filter-map-reduce trace + even integer intersection", "The filter runs before the multiplication.",
                "Keep only even values at or above the threshold. Apply the map to those results, then sum.")


def reducer(rng, level):
    values = [rng.randrange(1, 10) for _ in range(4 + level)]
    factor = rng.randrange(2, 6)
    offset = rng.randrange(-4, 8)
    a = sum(value * factor + offset for value in values)

    def scaled(fn):
        return lambda x: factor * fn(x)

    def shifted(fn):
        return lambda x: offset + fn(x)

    fun = shifted(scaled(lambda x: x))
    return Case(f"A Python function `identity(x)` returns `x`. Its inner decorator multiplies the wrapped result by "
                f"{factor}; its outer decorator adds {offset} to the wrapped result. Sum the decorated outputs for calls "
                f"with arguments {values}. What total do you get?",
                f"The inner decorator produces {factor} times each input; the outer one then adds {offset} on each call. "
                "Sum the resulting values.", a, sum(map(fun, values)), "composed expression + actual wrapper calls",
                "Track the return value as it passes out through the two wrappers.", "Evaluate the identity, then the multiplication in the inner wrapper, then the outer addition.")


def rate_limit(rng, level):
    period = rng.randrange(3, 8)
    limit = rng.randrange(1, 4)
    timestamps = sorted(rng.randrange(0, period * (3 + level)) for _ in range(10 + 6 * level))
    a = sum(min(len(list(group)), limit) for _, group in groupby(timestamps, key=lambda t: t // period))
    b = used = 0
    end = period
    for t in timestamps:
        while t >= end:
            end += period
            used = 0
        if used < limit:
            used += 1
            b += 1
    return Case(f"A fixed-window rate limiter accepts at most {limit} requests in each window of {period} seconds. Windows "
                "start at time zero and include their left endpoint, excluding the right. "
                f"Request times in seconds are {timestamps}; equal times preserve list order. How many requests pass?",
                f"Group timestamps by the quotient when divided by {period}. Each window contributes its request count capped at {limit}.",
                a, b, "window count clipping + event-by-event limiter simulation", "A request’s window is determined by its timestamp.",
                "Group requests by integer division of time by window size. Count only up to the quota per group.")


def circuit_breaker(rng, level):
    threshold = rng.randrange(2, 5)
    first = [rng.choice("SF") for _ in range(7 + 3 * level)]
    results = first + ["S"] + ["F"] * threshold
    fail = 0
    a = 0
    for result in results:
        a += 1
        fail = fail + 1 if result == "F" else 0
        if fail == threshold:
            break
    see = "".join(results)
    b = see.index("F" * threshold) + threshold
    return Case(f"A circuit breaker opens immediately after {threshold} consecutive failed attempts, then blocks all "
                "remaining calls in this run. With no breaker the sequential calls would yield these outcomes (S = success, "
                f"F = failure): `{see}`. How many calls does the breaker pass to the service before opening? Include the call that trips it.",
                f"Reset the failure streak on a success and increment it on a failure. The first run of {threshold} failures trips the breaker at its end.",
                a, b, "breaker state simulation + consecutive failure substring", "Only consecutive failures count toward opening.",
                "Scan until the failure run first reaches the threshold, counting the final attempted call.")


def lock(rng, level):
    duration = rng.randrange(6, 13) + level
    arrivals = sorted(rng.sample(range(1, duration), 2 + level))
    lengths = [duration, *[rng.randrange(2, 7) for _ in arrivals]]
    requests = list(zip([0, *arrivals], lengths, strict=True))
    a = sum(lengths[:-1]) - arrivals[-1]
    pending = deque(enumerate(requests))
    waiting = deque()
    occupied_until = 0
    for time in range(sum(lengths) + 1):
        while pending and pending[0][1][0] == time:
            waiting.append(pending.popleft())
        if time == occupied_until and waiting:
            i, (arrival, hold) = waiting.popleft()
            occupied_until = time + hold
            if i == len(requests) - 1:
                b = time - arrival
                break
    return Case(f"Transactions request the same exclusive row lock at times and for durations {requests}, as (request time, "
                "hold time after grant). They queue FIFO. At release, the first waiter acquires immediately. "
                "How many time units does the last requester wait before acquiring?",
                "Every later request arrives while the first lock is still held. Add the holding times of all earlier "
                "transactions to get the grant time, then subtract the last request time.", a, b,
                "FIFO consecutive holding intervals + independent tick-based lock queue",
                "The request time can precede the grant time by several other transactions.",
                "Do not start a queued transaction's hold clock until it owns the lock.")


def rate_capacity(rng, level, mode):
    n = rng.randrange(2, 8) + 2 * level
    rate = rng.randrange(5, 13)
    request = rng.randrange(n * rate // 2, (n + 3) * rate)
    if mode == "horizontal":
        a = max(0, ceil(F(request, rate)) - n)
        b = next(k for k in range(request + 1) if len(range(0, (n + k) * rate)) >= request)
        prompt = (f"There are {n} servers. Each can handle {rate} requests per second. How many identical servers must be "
                  f"added to handle {request} requests per second? Enter zero if current capacity is sufficient.")
        work = f"Each new server adds {rate} requests per second. Divide the target rate by the per-server rate, round up and subtract existing servers, flooring the result at zero."
        method = "ceiling-based capacity model + minimum deployment search"
    else:
        duration = rng.randrange(10, 60) + 10 * level
        a = n * rate * duration
        b = sum(1 for _ in range(duration) for _ in range(n * rate))
        prompt = (f"An ingestion service receives {n} independent streams at {rate} events per second each for {duration} seconds. "
                  "At the stated constant rate, how many events reach the service?")
        work = f"The combined arrival rate is {n * rate} per second. Multiply by the interval length."
        method = "rate-times-duration formula + time slot enumeration"
    return Case(prompt, work, a, b, method, "Combine identical per-source rates by addition.",
                "Translate the stated per-second rate to a combined rate and apply the required capacity or time limit.")


def batches(rng, level):
    times = [rng.randint(2, 10) for _ in range(6 + 2 * level)]
    batch = 2 + level
    chunks = [times[i:i + batch] for i in range(0, len(times), batch)]
    a = sum(max(chunk) for chunk in chunks)
    pending = deque(times)
    b = 0
    while pending:
        active = [pending.popleft() for _ in range(min(batch, len(pending)))]
        while active:
            b += 1
            active = [duration - 1 for duration in active if duration > 1]
    return Case(f"An inference server groups jobs {times} (each entry is milliseconds of work), in the listed order. "
                f"Each group takes the next {batch} jobs or all remaining jobs if fewer remain. Jobs in a group start together "
                "and run in parallel. Groups run sequentially "
                "with zero setup time. How many milliseconds until all jobs finish?", f"Batch durations are {[max(chunk) for chunk in chunks]}. "
                "Every batch takes its slowest job’s time, so sum the batch durations.", a, b,
                "maximum of consecutive chunks + tick-based parallel job replay", "Jobs overlap only within the same group.",
                "Find each group’s final completion time relative to its own start, then add these durations.",
                ((sum(times), "This runs every job serially."),
                 (max(times), "This starts every job together regardless of the batch size."),
                 (sum(min(chunk) for chunk in chunks), "This measures each batch by its fastest job."),
                 (sum(max(chunk) for chunk in chunks if len(chunk) == batch), "This ignores a partial final batch.")),
                range(max(times), sum(times) + 1))


def dns(rng, level):
    ttl = rng.randrange(3, 8)
    times = sorted(rng.sample(range(1, (7 + level) * ttl), 10 + 4 * level))
    a, expiry = 0, 0
    for time in times:
        if time >= expiry:
            a += 1
            expiry = time + ttl
    pending = deque(times)
    starts = []
    while pending:
        first = pending.popleft()
        starts.append(first)
        while pending and pending[0] - first < ttl:
            pending.popleft()
    inclusive = []
    for time in times:
        if not inclusive or time > inclusive[-1] + ttl:
            inclusive.append(time)
    return Case(f"An empty DNS resolver cache gets queries for the same name at seconds {times}. An upstream lookup "
                f"caches the reply for {ttl} seconds. Cache hits do not extend that TTL; at exact expiry the next query misses. "
                "How many upstream lookups occur?", f"Lookups start at times {starts}. For each lookup, subsequent queries "
                "strictly before its expiration are cache hits.", a, len(starts),
                "expiration timestamp updates + greedy query grouping", "The first query has no cached reply.",
                "Only misses reset the expiration time. A query at the expiration timestamp starts a new interval.",
                ((len(inclusive), "This counts an exact-expiry query as a hit."),
                 (1 + sum(curr - prev >= ttl for prev, curr in zip(times, times[1:])),
                  "This incorrectly renews the TTL on each hit."),
                 (len({t // ttl for t in times}), "This uses windows aligned to time zero instead of resetting the interval on a miss."),
                 (len(times) - a, "This reports cache hits rather than upstream lookups.")),
                range(1, len(times) + 1))


def redis(rng, level):
    keys = rng.choices("abcde", k=9 + 5 * level)
    increments = [rng.randrange(-4, 10) for _ in keys]
    target = rng.choice(keys)
    operations = list(zip(keys, increments))
    a = sum(value for key, value in operations if key == target)
    store = defaultdict(int)
    for key, value in operations:
        store[key] += value
    return Case(f"An empty Redis instance executes `INCRBY` commands with these `(key, increment)` arguments in order: "
                f"{operations}. What integer does `GET {target}` represent afterwards?",
                f"Redis starts an absent key at zero for increment. For `{target}`, the applied increments are "
                f"{[value for key, value in operations if key == target]}. Add them.", a, store[target],
                "per-key increments sum + command-by-command state replay", "An absent key starts from zero for increment.",
                "Add each increment to its own key’s previous value. The other keys do not change the target.")


def invalidation(rng, level):
    keys = rng.choices("abcde", k=9 + 4 * level)
    ops = list(zip(rng.choices("RW", k=len(keys)), keys))
    cached = set()
    a = 0
    for op, key in ops:
        if op == "W":
            cached.discard(key)
        else:
            a += key not in cached
            cached.add(key)
    b = 0
    for i, (op, key) in enumerate(ops):
        if op == "R":
            last = next((action for action, k in reversed(ops[:i]) if k == key), "W")
            b += last == "W"
    return Case(f"An empty cache receives operations {ops}. A read (`R`) loads and caches a missing key; a write (`W`) "
                "commits to the store and invalidates that key. It does not refill the cache. How many reads miss the cache?",
                "For every read, find the last operation on its key. A write, or no previous operation for that key, makes a miss.",
                a, b, "valid-entry state replay + previous operation search", "A write changes whether the cached entry is usable.",
                "Maintain the valid key set. An invalidating write removes a key, and the next read adds it back.")


def pipeline(rng, level, mode):
    if mode == "airflow":
        return airflow(rng, level)
    n = 5 + level
    predecessors = {i: sorted(rng.sample(range(i), rng.randrange(0, min(i, 2) + 1))) for i in range(n)}
    times = [rng.randrange(2, 13) for _ in range(n)]
    ends = []
    for i, duration in enumerate(times):
        ends.append(duration + max((ends[parent] for parent in predecessors[i]), default=0))

    def finishes(i, at):
        return at >= times[i] and all(finishes(parent, at - times[i]) for parent in predecessors[i])

    b = next(at for at in range(sum(times) + 1) if all(finishes(i, at) for i in range(n)))
    return Case(f"For a Jenkins pipeline of parallel build jobs, task durations are {times} minutes in task ID order, starting at ID zero. "
                f"Direct predecessors by task ID are {predecessors}. With unlimited workers, every task begins as soon as "
                "all its predecessors finish. What is the earliest minute all tasks have finished?",
                f"For each task, add its duration to its latest predecessor’s finish, or zero if it has none. "
                f"The task finish times are {ends}. Take their maximum.", max(ends), b,
                "DAG finish-time recurrence + feasible deadline search", "Parallel tasks need only wait on their declared prerequisites.",
                "Compute predecessors first. Add the task duration to the latest predecessor’s finish time.")


def airflow(rng, level):
    outcomes = rng.choices(("S", "F"), k=5 + level)
    outcomes[0] = "F"
    triggers = ["all_done", "all_success", "all_done", *rng.choices(("all_done", "all_success"), k=len(outcomes) - 3)]
    parents = [[], [0], [1], *[sorted(rng.sample(range(i), 2)) for i in range(3, len(outcomes))]]
    states = []
    for rule, own, deps in zip(triggers, outcomes, parents, strict=True):
        states.append(own if rule == "all_done" or all(states[i] == "S" for i in deps) else "-")
    runs = set(range(len(outcomes)))
    for i, (rule, deps) in enumerate(zip(triggers, parents, strict=True)):
        succeeded = {j for j in runs if outcomes[j] == "S"}
        if rule == "all_success" and set(deps) - succeeded:
            runs.remove(i)
    return Case(f"An Airflow DAG numbers tasks from zero. Their direct upstream IDs are {parents}, trigger rules are "
                f"{triggers}, and their own outcomes if run are {outcomes} (S = success, F = failure). Every task waits "
                "for all direct parents to finish or be skipped by its trigger rule. all_success requires every parent to "
                "succeed. all_done requires only terminal states. How many tasks actually start?",
                f"Task states in ID order are {states}, with '-' for tasks that never start. Count the remaining states.",
                sum(state != "-" for state in states), len(runs), "topological state propagation + eligible-run elimination",
                "An all_done task may start after a parent that never ran.",
                "Visit tasks in ID order and evaluate the trigger against their parents' final states.")


def http_queue(rng, level, mode):
    paths = ("/api", "/api/items", "/apis/items", "/assets/logo", "/docs")
    inputs = [(rng.choice(paths), rng.randrange(2)) for _ in range(7 + 3 * level)]
    inputs[:3] = [("/api", 0), ("/api/items", 1), ("/apis/items", 1)]
    def api(path):
        return path == "/api" or path.startswith("/api/")

    if mode == "l7":
        a = sum(not api(path) for path, _ in inputs)
        b = sum(count for (path, _), count in Counter(inputs).items() if path.split("/")[1] != "api")
        prompt = (f"All requests share a destination IP and port. Their paths are {[p for p, _ in inputs]}. "
                  "An L4 balancer sends this transport destination to A. An L7 balancer sends paths whose first "
                  "segment is exactly 'api' to A and all others to B. For how many requests would the two configurations disagree?")
        work = "L4 always chooses A for this destination. An HTTP path outside the api segment goes to B only under L7."
        hint = "L4 does not route by the path inside the HTTP request."
    else:
        a = sum(api(path) and allowed for path, allowed in inputs)
        b = sum(count for (path, allowed), count in Counter(inputs).items() if allowed and path.split("/")[1] == "api")
        prompt = (f"An API gateway receives {inputs} as (HTTP path, valid credential flag, 1 means valid). It forwards "
                  "only requests with a valid credential whose first path segment is exactly 'api'. It rejects other "
                  "requests without contacting the backend. How many calls reach the backend?")
        work = "The gateway enforces both conditions. It rejects invalid credentials and paths outside the named route."
        hint = "A prefix-like path can be a different segment and fail routing."
    return Case(prompt, work, a, b, "per-request predicates + grouped parsed-route tally",
                hint, "Split at slashes and compare the entire first segment before making the routing decision.")


BUILDERS = {
    "x_big_data_sql": partial(sql, mode="group"), "x_relational_dbs_mysql": partial(sql, mode="filter"),
    "x_relational_dbs_postgresql": partial(sql, mode="join"), "x_spark_pyspark": spark,
    "x_round_robin": round_robin, "x_consistent_hashing": ring,
    "x_cache_aside": partial(cache, mode="unbounded"), "x_ttl_and_eviction_lru": partial(cache, mode="lru"),
    "x_apis_pagination": paging, "x_data_distribution_partitioning": partial(partitions, mode="partitions"),
    "x_data_distribution_sharding": partial(partitions, mode="shards"), "x_data_distribution_replication": replication,
    "x_message_queues_rabbitmq": partial(queue, mode="queues"), "x_pub_sub": partial(queue, mode="subscribers"),
    "x_go_channels": channels, "x_java_streams": streams, "x_python_decorators": reducer,
    "x_rate_limiter": rate_limit, "x_circuit_breaker": circuit_breaker, "x_indexing_and_transactions_locking": lock,
    "x_horizontal_vs_vertical_scaling": partial(rate_capacity, mode="horizontal"),
    "x_capacity_estimation": partial(rate_capacity, mode="volume"), "x_inference_optimization_batching": batches,
    "x_computer_networks_dns": dns, "x_nosql_redis": redis, "x_cache_invalidation": invalidation,
    "x_data_pipelines_airflow": partial(pipeline, mode="airflow"), "x_ci_cd_jenkins": partial(pipeline, mode="jenkins"),
    "x_l4_vs_l7": partial(http_queue, mode="l7"), "x_api_gateway": partial(http_queue, mode="gateway"),
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
