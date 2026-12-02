"""Trace concrete state changes in SQL, runtimes, caches and service infrastructure."""

from collections import Counter, OrderedDict, defaultdict, deque
from contextlib import closing
from fractions import Fraction as F
from functools import partial
from itertools import accumulate, groupby
from math import ceil
import sqlite3

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_systems"


def sql(rng, level, mode):
    rows = [(rng.randrange(1, 5), rng.randrange(1, 12)) for _ in range(7 + 3 * level)]
    akey = rng.choice(rows)[0]
    limit = rng.randrange(4, 9)
    if mode == "join":
        ranks = [(i, rng.randrange(1, 5)) for i in range(1, 5)]
        a = sum(r for owner, cost in rows for i, r in ranks if owner == i and cost >= limit)
        command = f"SELECT COALESCE(SUM(weight), 0) FROM events JOIN accounts ON events.k = accounts.id WHERE units >= {limit}"
        setup = f"Accounts rows `(id, weight)` are {ranks}. "
        steps = "Look up an account for each event that survives the filter. The same account may match several rows."
        weights = dict(ranks)
        work = (f"Filter to events with units at least {limit}. The corresponding event weights are "
                f"{[weights[k] for k, units in rows if units >= limit]}. Sum them.")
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
                "Find the target server’s offset from the starting server, then count the matching positions less than the request total.")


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
    b = sum(i > needed for i in range(1, len(remaining) + 1))
    return Case(f"A replicated service has {nodes} replicas numbered from zero. A write needs responses from a strict "
                f"majority of the original replica set. Replicas {unavailable} are down. How many additional replicas can fail "
                "while writes remain possible? If writes are already impossible, enter 0.",
                f"A strict majority needs {needed} responses. There are {len(remaining)} replicas up. "
                "Only available replicas above the threshold can fail while maintaining the quorum.", a, b,
                "quorum arithmetic + counting live replicas above threshold", "The quorum is based on the original set size.",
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
    n = rng.randrange(5, 11) + level * 2
    capacity = rng.randrange(2, 5) + level
    values = rng.sample(range(1, 70), n)
    known = rng.randrange(1, capacity)
    a = sum(values[:known])
    pipeline = deque(maxlen=capacity)
    for value in values[:capacity]:
        pipeline.append(value)
    consumed = []
    for value in [*values[capacity:], *([None] * known)][:known]:
        consumed.append(pipeline.popleft())
        if value is not None:
            pipeline.append(value)
    return Case(f"A single Go sender sends {values} in order on an initially empty buffered channel of capacity {capacity}. "
                f"A single receiver starts only after the buffer first fills, reads {known} values, and sums them. What is the sum?",
                f"A single sender’s values are received in order. The first receives give {values[:known]} regardless of whether later sends fill freed slots.",
                a, sum(consumed), "FIFO order property + bounded-buffer replay", "The receive order follows the send order.",
                "Each receive removes the oldest buffered value. Appending later values cannot change the current front.")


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
    seen = Counter()
    b = 0
    for t in timestamps:
        window = t // period
        if seen[window] < limit:
            seen[window] += 1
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
    begin, duration = rng.randrange(1, 7), rng.randrange(3, 14) + level
    arrive = rng.randrange(begin, begin + duration + 3)
    a = max(0, begin + duration - arrive)
    b = len(set(range(begin, begin + duration)).intersection(range(arrive, begin + duration + 1)))
    return Case(f"Writer A holds an exclusive lock on a row from time {begin} until release at time {begin + duration}. "
                f"Writer B asks for a conflicting lock at time {arrive}, after A acquires if they arrive at the same time. "
                "Locks are granted immediately when available, and there are no other writers. How many time units must B wait?",
                f"If B arrives before release, it waits from {arrive} to {begin + duration}; otherwise the lock is immediately available.",
                a, b, "timestamp subtraction + occupied time-slot enumeration", "A conflicting request waits while the earlier lock is held.",
                "Find the overlap of B’s wait interval with A’s holding interval, ending at release.")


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
    round_ends = defaultdict(int)
    for i, time in enumerate(times):
        round_ends[i // batch] = max(round_ends[i // batch], time)
    b = list(accumulate(round_ends.values()))[-1]
    return Case(f"An inference server groups jobs {times} (each entry is milliseconds of work) into successive groups of "
                f"up to {batch}, preserving order. Jobs in a group start together and run in parallel. Groups run sequentially "
                "with zero setup time. How many milliseconds until all jobs finish?", f"Batch durations are {[max(chunk) for chunk in chunks]}. "
                "Every batch takes its slowest job’s time, so sum the batch durations.", a, b,
                "maximum of consecutive chunks + per-job batch index schedule", "Jobs overlap only within the same group.",
                "Find each group’s final completion time relative to its own start, then add these durations.")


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
    return Case(f"An empty DNS resolver cache gets queries for the same name at seconds {times}. An upstream lookup "
                f"caches the reply for {ttl} seconds. Cache hits do not extend that TTL; at exact expiry the next query misses. "
                "How many upstream lookups occur?", f"Lookups start at times {starts}. For each lookup, subsequent queries "
                "strictly before its expiration are cache hits.", a, len(starts),
                "expiration timestamp updates + greedy query grouping", "The first query has no cached reply.",
                "Only misses reset the expiration time. A query at the expiration timestamp starts a new interval.")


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
    n = 5 + level
    predecessors = {i: sorted(rng.sample(range(i), rng.randrange(0, min(i, 2) + 1))) for i in range(n)}
    times = [rng.randrange(2, 13) for _ in range(n)]
    ends = []
    for i, duration in enumerate(times):
        ends.append(duration + max((ends[parent] for parent in predecessors[i]), default=0))

    def finishes(i, at):
        return at >= times[i] and all(finishes(parent, at - times[i]) for parent in predecessors[i])

    b = next(at for at in range(sum(times) + 1) if all(finishes(i, at) for i in range(n)))
    system = "an Airflow DAG run" if mode == "airflow" else "a Jenkins pipeline of parallel build jobs"
    return Case(f"For {system}, task durations are {times} minutes in task ID order, starting at ID zero. "
                f"Direct predecessors by task ID are {predecessors}. With unlimited workers, every task begins as soon as "
                "all its predecessors finish. What is the earliest minute all tasks have finished?",
                f"For each task, add its duration to its latest predecessor’s finish, or zero if it has none. "
                f"The task finish times are {ends}. Take their maximum.", max(ends), b,
                "DAG finish-time recurrence + feasible deadline search", "Parallel tasks need only wait on their declared prerequisites.",
                "Compute predecessors first. Add the task duration to the latest predecessor’s finish time.")


def http_queue(rng, level, mode):
    requests = rng.choices(("/api/items", "/api/users", "/assets/a", "/assets/b", "/docs"), k=9 + 4 * level)
    prefix = rng.choice(("/api/", "/assets/"))
    a = sum(path.startswith(prefix) for path in requests)
    b = sum(count for path, count in Counter(requests).items() if path.split("/")[1] == prefix.split("/")[1])
    subject = "A layer-7 HTTP load balancer" if mode == "l7" else "An API gateway"
    return Case(f"{subject} routes requests whose URL path starts with `{prefix}` to service A and other requests to "
                f"service B. Each request has the same destination IP and port. Paths are {requests}. How many requests reach service A?",
                f"Inspect the HTTP path for each request. Those starting with `{prefix}` go to A, even though the transport destinations match.",
                a, b, "direct path-prefix test + path component count by route", "Look at the HTTP request path used by the routing rule.",
                "Group requests by the first path segment and count entries in the requested route group.")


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
    return generate_cases(FAMILY, BUILDERS, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
