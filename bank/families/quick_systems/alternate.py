"""Second task structures for service and runtime quick checks."""

from collections import Counter, deque
from contextlib import closing
from functools import partial
from itertools import combinations
import sqlite3

from bank.families.quick_check import Case


def sql(rng, level, dialect):
    rows = [(i, rng.randrange(3), rng.randrange(4, 10)) for i in range(7 + 2 * level)]
    threshold = rng.randrange(8, 18)
    groups = {k: [(i, units) for i, owner, units in rows if owner == k] for k in {row[1] for row in rows}}
    if dialect == "PostgreSQL":
        a = sum(max(units for _, units in group) for group in groups.values())
        query = "SELECT SUM(units) FROM (SELECT DISTINCT ON (k) units FROM events ORDER BY k, units DESC, id ASC) AS chosen"
        portable = "SELECT SUM(units) FROM (SELECT MAX(units) AS units FROM events GROUP BY k)"
        work = "Pick the highest-unit event per key with DISTINCT ON, then sum the chosen units."
    elif dialect == "MySQL":
        a = len({units for _, _, units in rows if units >= threshold // 2})
        query = f"SELECT COUNT(DISTINCT units) FROM events WHERE units >= {threshold // 2}"
        portable = query
        work = "Filter rows, then remove repeated units values before counting."
    else:
        a = sum(sum(units for _, units in group) for group in groups.values() if sum(units for _, units in group) < threshold)
        query = f"SELECT COALESCE(SUM(total),0) FROM (SELECT SUM(units) AS total FROM events GROUP BY k HAVING SUM(units) < {threshold}) AS chosen"
        portable = query
        work = "Aggregate per key, keep groups strictly below the threshold and sum their totals."
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute("CREATE TABLE events (id INT, k INT, units INT)")
        conn.executemany("INSERT INTO events VALUES (?, ?, ?)", rows)
        b, = conn.execute(portable).fetchone()
    return Case(f"In {dialect}, events rows (id, k, units) are {rows}. What scalar does this query return?\n\n"
                f"```sql\n{query}\n```", work, a, b, "manual relational grouping + equivalent SQLite execution",
                "Apply the clauses to the provided rows in order of evaluation.", "Track what each nested query produces before the outer aggregation.")


def spark(rng, level):
    parts = [[(rng.choice("abc"), rng.randrange(1, 9)) for _ in range(4 + level)] for _ in range(3)]
    removed = rng.randrange(len(parts))
    target = rng.choice("abc")
    totals = [sum(v for k, v in part if k == target) for part in parts]
    a = sum(totals) - totals[removed]
    checked = Counter()
    for i, part in enumerate(parts):
        if i != removed:
            for k, value in part:
                checked[k] += value
    return Case(f"A pair RDD has partitions {parts}. Drop zero-based partition {removed}, then execute "
                f"`reduceByKey` with addition. What result is stored for '{target}'? Enter 0 for an absent key.",
                f"The partition-local totals for this key are {totals}. Exclude the removed partition.",
                a, checked[target], "local combiner subtraction + retained partition replay",
                "Drop the partition before reducing values.", "Combine only pairs with the target key.")


def round_robin(rng, level):
    n = 4 + level
    start, jobs = rng.randrange(n), rng.randrange(n, 10 * n)
    queue = deque(range(n))
    queue.rotate(-start)
    for _ in range(jobs):
        queue.append(queue.popleft())
    return Case(f"Round-robin routing cycles through server IDs 0 to {n - 1}, starting with server {start}. "
                f"After {jobs} requests, which server gets the next request?",
                "Advance once per completed routing decision and wrap after the last server.",
                (start + jobs) % n, queue[0], "cyclic index + deque replay",
                "The starting server receives the first request.", "Advance exactly once per already routed request.")


def ring(rng, level):
    size = 28 + 6 * level
    servers = sorted(rng.sample(range(size), 4 + level))
    keys = rng.sample(range(size), 8 + level)
    removed = rng.choice(servers)
    pred = servers[servers.index(removed) - 1]
    a = sum(0 < (k - pred) % size <= (removed - pred) % size for k in keys)
    b = sum(min(servers, key=lambda server: (server - k) % size) == removed for k in keys)
    return Case(f"A clockwise hash ring of size {size} has servers at {servers} and keys at {keys}. Keys go to the first "
                f"server at or clockwise after their position, wrapping when needed. Remove server {removed}. "
                "How many keys must change owners?",
                "Removing a server reassigns its interval from just after the old predecessor through that server.",
                a, b, "removed interval size + full original owner assignment",
                "All and only the removed owner's keys move.", "Use clockwise modular distances and include keys exactly at a server.")


def cache(rng, level, lru):
    requests = rng.choices("abcde", k=10 + level)
    cutoff = rng.randrange(2, 6)
    capacity = 2 + level if lru else 5
    recent = []
    a = 0
    for i, key in enumerate(requests):
        if key in recent:
            a += i >= cutoff
            recent.remove(key)
        recent = [key, *recent][:capacity]
    b = 0
    for i, key in enumerate(requests[cutoff:], cutoff):
        prior = [j for j in range(i) if requests[j] == key]
        b += bool(prior) and len(set(requests[prior[-1] + 1:i])) < capacity
    cap = f"It holds {capacity} keys and evicts the least recently read key on insertion if already full." if lru else "It has unlimited capacity."
    return Case(f"A cache starts empty and fills on a read miss. {cap} Reads are {requests}. How many hits "
                f"occur from zero-based request {cutoff} onward, including that request?",
                "Replay every read so the warmup changes state. Begin counting hits only at the cutoff.",
                a, b, "recent-key list + prior-use distance across trace",
                "An earlier read can change whether a later read hits.", "Remember all earlier accesses when classifying counted hits.")


def paging(rng, level):
    size, total = rng.randrange(4, 10), rng.randrange(30, 50 + level)
    target = rng.randrange(1, total + 1)
    a = (target - 1) // size + 1
    b = next(i for i, start in enumerate(range(1, total + 1, size), 1) if start <= target < start + size)
    return Case(f"A collection has {total} ordered records. Pages contain {size} records each except the partial "
                f"last page. Pages and records are both numbered starting at one. Which page contains record {target}?",
                "Convert the record number to a zero-based offset, divide by page size, and add one.",
                a, b, "record offset division + independent scan of page intervals",
                "The first record is on page one.", "Use page boundaries inclusive at the first record and exclusive at the next page.")


def partition(rng, level, kind):
    n = 3 + level
    ids = rng.sample(range(1, 100), 10 + level)
    a = sum(key % n != key % (n + 1) for key in ids)
    unchanged = sum(key in range(i, 100, n * (n + 1)) for key in ids for i in range(n))
    return Case(f"IDs {ids} initially go to zero-based {kind} using ID modulo {n}. The count increases to {n + 1} "
                "and all IDs are remapped using that new modulus. How many change their bucket index?",
                "Compare both remainders per ID and count disagreements.",
                a, len(ids) - unchanged, "paired remainder comparisons + common-residue progression",
                "A key can move even if both bucket indexes already existed.", "Keep only IDs with different old and new remainders.")


def replication(rng, level):
    n = rng.randrange(4, 9) + level
    down = rng.sample(range(n), rng.randrange(1, n))
    live = set(range(n)) - set(down)
    b = min(len(set(group) - live) for size in range(n + 1) if size * 2 > n for group in combinations(range(n), size))
    return Case(f"Replicas at IDs 0 through {n - 1} require strictly more than half the original replicas "
                f"to acknowledge a write. Replicas {down} are down. How many must recover to restore the ability to write?",
                "Compare the live replica count to the original quorum threshold.",
                max(0, n // 2 + 1 - len(live)), b, "majority deficit + full quorum-set enumeration",
                "If writes are already possible the recovery count is zero.", "The threshold does not shrink when replicas go down.")


def routing(rng, level, kind):
    subscriptions = [rng.sample(range(4), rng.randrange(1, 4)) for _ in range(3 + level)]
    events = rng.choices(range(4), k=9 + level)
    gone = rng.randrange(len(subscriptions))
    before = [sum(key in sub for sub in subscriptions) for key in events]
    after = [sum(key in sub for i, sub in enumerate(subscriptions) if i != gone) for key in events]
    b = sum(count for key, count in Counter(events).items()
            if [i for i, sub in enumerate(subscriptions) if key in sub] == [gone])
    return Case(f"In {kind}, destination binding lists in zero-based order are {subscriptions}; publication keys "
                f"are {events}. Remove destination {gone}. How many formerly delivered publications now reach no destination?",
                "Count events that originally matched the removed destination and no other destination.",
                sum(x > 0 and y == 0 for x, y in zip(before, after)), b,
                "full before-and-after delivery matrix + count by unique matching binding",
                "Deliveries to retained destinations still happen.", "Identify routing keys exclusively bound to the removed destination.")


def channels(rng, level):
    capacity = 2 + level
    ops = "R" + "S" * (capacity + 1) + "".join(rng.choices("SR", k=14))
    active = received = 0
    sent, taken = deque(), []
    for i, action in enumerate(ops):
        if action == "S":
            active = min(capacity, active + 1)
            if len(sent) != capacity:
                sent.append(i)
        elif active:
            active -= 1
            received += 1
            taken.append(sent.popleft())
    return Case(f"A Go channel starts empty with capacity {capacity}. Execute nonblocking operations {ops} "
                "(S = send, R = receive). When one cannot proceed, its select default changes nothing. "
                "How many receives complete successfully?",
                "A receive succeeds only when a message is already buffered.",
                received, len(taken), "buffer occupancy count + message-by-message trace",
                "A blocked send never leaves a queued message.", "Receive exactly one message on each nonempty receive attempt.")


def stream(rng, level):
    xs = rng.sample(range(1, 35), 8 + level)
    k = rng.randrange(2, 5)
    a = sum(x * k >= 30 for x in xs if x % 2 == 0)
    b = sum(x in set(range(2 * ((30 + 2 * k - 1) // (2 * k)), 35, 2)) for x in xs)
    return Case(f"A Java IntStream over {xs} filters to even values, maps each remaining value to {k} times itself, "
                "then counts mapped values at least 30. What does count() return?",
                "Apply the first filter and multiplication before the final threshold filter.",
                a, b, "stream-stage replay + qualifying input progression",
                "The threshold applies after mapping.", "For an even input, find the first even value whose mapped value reaches the threshold.")


def decorator(rng, level):
    x = rng.randrange(3, 10)
    k = rng.randrange(2, 7)
    offset = rng.randrange(1, 8 + level)
    def mul(func):
        return lambda x: k * func(x)
    def add(func):
        return lambda x: offset + func(x)
    identity = lambda x: x
    return Case(f"Two Python decorators wrap identity(x). multiply multiplies the wrapped result by {k}; "
                f"plus adds {offset} to it. For x={x}, by how much does the output with multiply on the outside "
                "exceed the output with plus on the outside?",
                "An outer multiply also multiplies the inner offset. An outer plus adds its offset after multiplying.",
                (k - 1) * offset, mul(add(identity))(x) - add(mul(identity))(x),
                "composed-expression difference + actual wrapped calls",
                "Composition order affects whether the offset is multiplied.", "Compute each order from inside to outside.")


def limiter(rng, level):
    width, quota = rng.randrange(3, 7), 2 + level
    times = sorted(rng.choices(range(4 * width), k=14 + level))
    start = end = 0
    used = a = 0
    for t in times:
        if t >= end:
            while t >= end:
                end += width
            start = end - width
            used = 0
        used += 1
        if used == quota + 1:
            a = start
            break
    saturated = [start for start in range(0, 4 * width, width)
                 if sum(start <= t < start + width for t in times) > quota]
    return Case(f"A limiter allows the first {quota} requests per fixed {width}-second window starting from "
                f"time zero. Windows include their left endpoint only. Request times are {times}. What is the "
                "one-based index of the first window that rejects a request? Enter 0 if none rejects.",
                "A window first rejects at its first request beyond quota.",
                a // width + 1 if used == quota + 1 else 0, saturated[0] // width + 1 if saturated else 0,
                "event replay with moving boundaries + independent interval population",
                "A request at the right edge belongs to the next window.", "Find the first interval with more arrivals than available quota.")


def breaker(rng, level):
    threshold = 2 + level
    outcomes = "".join(rng.choices("SF", k=11)) + "S" + "F" * threshold + "FSS"
    opened = outcomes.index("F" * threshold) + threshold
    b = stuck = 0
    for ch in outcomes:
        if stuck == threshold:
            b += 1
        else:
            stuck = stuck + 1 if ch == "F" else 0
    return Case(f"A circuit breaker opens upon {threshold} consecutive failures and stays open. Potential sequential "
                f"outcomes are {outcomes} (S success, F failure). How many calls are blocked without reaching the backend?",
                "Find the failure that trips the breaker and count only later calls as blocked.",
                len(outcomes) - opened, b, "first failure-substring boundary + breaker state machine",
                "The call that trips the breaker does reach the backend.", "The success reset applies only when a call is actually attempted.")


def lock(rng, level):
    first = rng.randrange(5, 10)
    second = rng.randrange(2, 6)
    late = first + rng.randrange(1, second)
    arrivals = [(0, first), (1, second), (late, 3 + level)]
    b = end = 0
    for t, duration in arrivals:
        b += max(0, end - t)
        end = max(end, t) + duration
    return Case(f"Exclusive row-lock requests (arrival time, hold duration after grant) are {arrivals}. FIFO grants "
                "the next holder immediately on release. What is the sum of the wait times of all requesters?",
                "Grant each lock after the preceding lock releases and measure delay from its own arrival.",
                first - 1 + first + second - late, b, "explicit waiting intervals + queued completion recurrence",
                "The final request arrives after the first lock releases, but can still encounter the second holder.",
                "For every holder, distinguish its request time, its grant time and its release time.")


def capacity(rng, level, horizontal):
    count, rate = rng.randrange(3, 7 + level), rng.randrange(5, 10)
    if horizontal:
        spare = rng.randrange(1, count - 1)
        target = rng.randrange(1, (count - spare) * rate + 1)
        a = count - (target + rate - 1) // rate
        b = max(i for i in range(count + 1) if (count - i) * rate >= target)
        return Case(f"A service uses {count} identical servers at {rate} requests per second each. Demand drops to "
                    f"{target} requests per second. What is the largest number of servers it can turn off while keeping up?",
                    "Keep the smallest whole-server count meeting the new rate and remove the rest.",
                    a, b, "minimum capacity ceiling + enumeration of feasible removals",
                    "Capacity exactly equal to demand is sufficient.", "Apply the rate limit to the number of servers that stay online.")
    interval = rng.randrange(4, 8)
    extra = rng.randrange(3, 9)
    throughput = count * rate - extra
    a = extra * interval
    backlog = 0
    for _ in range(interval):
        backlog += count * rate
        backlog -= min(backlog, throughput)
    return Case(f"For {interval} whole seconds, each second brings {rate} events from each of {count} streams. "
                f"The initially empty service processes up to {throughput} events after each second's arrival. "
                "How many events are still queued after the last processing step?",
                "The per-second arrival excess remains queued. Add that excess across all seconds.",
                a, backlog, "rate deficit times duration + queue evolution",
                "Service runs after arrivals each second.", "Track unprocessed arrivals rather than total throughput.")


def batches(rng, level):
    times = rng.choices(range(2, 13), k=8 + level)
    size = 3 + level
    target = rng.randrange(size, len(times))
    a = sum(max(times[i:i + size]) for i in range(0, target - target % size, size)) + times[target]
    pending = deque(enumerate(times))
    elapsed = 0
    while pending:
        active = dict(pending.popleft() for _ in range(min(size, len(pending))))
        for i, duration in active.items():
            if i == target:
                b = elapsed + duration
        elapsed += max(active.values())
    return Case(f"Jobs in order take {times} ms. Each batch takes the next {size} jobs, or every remaining job "
                f"if fewer remain. Jobs start together within a batch; the next batch starts after all finish. "
                f"When does the individual job at zero-based index {target} finish, in ms from time zero?",
                "Accumulate durations of complete earlier batches, then add only the target job's duration to its batch's start.",
                a, b, "preceding chunk maxima + pending-queue schedule",
                "A job may finish before the rest of its batch.", "Find the start of its batch, then count from that start.")


def dns(rng, level):
    ttl = rng.randrange(4, 9)
    days = sorted(rng.sample(range(1, 40), 10 + level))
    target = rng.randrange(1, len(days))
    expiry = 0
    for t in days[:target]:
        if t >= expiry:
            expiry = t + ttl
    a = max(0, expiry - days[target])
    misses = []
    for t in days[:target]:
        if not misses or misses[-1] + ttl <= t:
            misses.append(t)
    b = sum(t >= days[target] for t in range(misses[-1], misses[-1] + ttl))
    return Case(f"DNS request times in seconds are {days}. A miss caches the reply for {ttl} seconds; hits do "
                f"not renew it. A query at exact expiry misses. Immediately before zero-based query {target}, "
                "how many seconds of validity are left on the cached reply? Enter 0 if expired.",
                "Find the most recent upstream lookup and compare its expiry to this request time.",
                a, b, "expiry timestamp trace + valid-second interval enumeration",
                "Measure before the target query can refresh the cache.", "A hit inside the interval never shifts the expiration time.")


def redis(rng, level):
    ops = [(rng.choice("ab"), rng.randrange(-5, 10)) for _ in range(9 + level)]
    cut = rng.randrange(2, 6)
    a = sum(value for k, value in ops[cut:] if k == "a")
    store = Counter()
    for i, (key, value) in enumerate(ops):
        if i == cut:
            store.pop("a", None)
        store[key] += value
    return Case(f"An empty Redis receives these INCRBY (key, amount) commands {ops}. Just before zero-based "
                f"command {cut}, DEL a runs. What integer is stored for a after all commands? Enter 0 if absent.",
                "Deleting a resets its accumulated history. Sum its increments after the deletion.",
                a, store["a"], "post-delete per-key sum + command interpretation",
                "The deletion affects only key a.", "A subsequent increment treats the missing key as zero.")


def invalidation(rng, level):
    ops = [(rng.choice("RW"), rng.choice("abc")) for _ in range(12 + level)]
    valid = set()
    for op, key in ops:
        if op == "R":
            valid.add(key)
        else:
            valid.discard(key)
    b = sum(next((op for op, k in reversed(ops) if k == key), "W") == "R" for key in "abc")
    return Case(f"An empty cache sees operations {ops} (R reads and fills on a miss; W writes and invalidates the key "
                "without refilling). After the trace, how many distinct keys remain cached?",
                "A key is cached exactly when its most recent operation was a read.",
                len(valid), b, "cache membership replay + last-operation classification",
                "Multiple reads of one key leave only one entry.", "A later write removes all cached state for that key.")


def pipeline(rng, level, airflow):
    n = 5 + level
    length = [rng.randrange(2, 8) for _ in range(n)]
    parents = [[], [], [0, 1], *[sorted(rng.sample(range(i), 2)) for i in range(3, n)]]
    target = rng.randrange(2, n)
    if airflow:
        skipped = {0}
        for i, deps in enumerate(parents):
            if any(parent in skipped for parent in deps):
                skipped.add(i)
        target = rng.choice(sorted(skipped))
        descendants = {target}
        for i in range(target + 1, n):
            if descendants.intersection(parents[i]):
                descendants.add(i)
        def depends(i):
            return i == target or any(depends(j) for j in parents[i])
        return Case(f"An Airflow DAG uses all_success on every task, with zero-based direct upstream lists {parents}. "
                    f"Task {target} is marked skipped before it starts, and all other tasks succeed if allowed to run. "
                    "How many other tasks are prevented from starting?",
                    "A skipped task prevents every downstream all_success task reached by following dependency links.",
                    len(descendants) - 1, sum(depends(i) for i in range(n) if i != target),
                    "forward skipped-descendant propagation + recursive dependence query",
                    "The skipped task itself is excluded.", "Follow upstream links to determine whether a task depends on the skip.")
    finish = []
    for i in range(n):
        finish.append(length[i] + max((finish[j] for j in parents[i]), default=0))
    done = {}
    for minute in range(sum(length) + 1):
        for i in range(n):
            if i not in done and all(j in done and done[j] <= minute for j in parents[i]):
                done[i] = minute + length[i]
    return Case(f"A Jenkins pipeline has task durations {length} in minutes and direct dependency lists {parents}, "
                f"indexed from zero. With unlimited workers and immediate starts, when does job {target} start?",
                "Only this job's direct predecessors constrain its start. Take the latest finish among them.",
                finish[target] - length[target], done[target] - length[target],
                "DAG finish-time recurrence + minute-by-minute dispatch",
                "Independent jobs may still be running after this one starts.", "Find the time when its last prerequisite finishes.")


def gateway(rng, level, l7):
    data = [(rng.choice(("api", "docs")), rng.choice(("GET", "POST")), rng.randrange(2)) for _ in range(9 + level)]
    data[:3] = [("api", "GET", 0), ("api", "POST", 1), ("docs", "GET", 1)]
    if l7:
        traces = [[rng.choice(("GET", "POST")) for _ in range(2 + i)] for i in range(3 + level)]
        traces[0][:2] = ["POST", "GET"]
        mixed = [i for i, trace in enumerate(traces) if "POST" in trace and "GET" in trace]
        targets = {"GET": "A", "POST": "B"}
        b = sum(len({targets[method] for method in trace}) > 1 for trace in traces)
        return Case(f"At one shared destination IP and port, the HTTP methods in each persistent TCP connection "
                    f"are {traces}. An L4 balancer must send each whole connection to a single backend, even if it "
                    "may select a backend per connection. An L7 proxy would send each GET to backend A and each "
                    "POST to B. For how many connections is it impossible to reproduce the L7 proxy's decisions with L4?",
                    f"Connections at zero-based positions {mixed} mix methods. Their requests cannot all use the same backend.",
                    len(mixed), b, "mixed-method classification + explicit set of L7 backend decisions",
                    "L4 cannot route individual HTTP requests within a single connection.",
                    "A connection is impossible to reproduce exactly if its L7 backend assignments are not all the same.")
    a = sum(route == "api" and method == "POST" and valid for route, method, valid in data)
    b = len([row for row in data if row == ("api", "POST", 1)])
    return Case(f"Gateway requests are {data}, as (route, HTTP method, valid-token flag where 1 is valid). "
                "Only authenticated POST requests to 'api' pass its write policy. How many calls are forwarded "
                "to the write backend?",
                "An admitted request satisfies all three checks in the gateway's write policy.",
                a, b, "composed routing-policy predicates + exact request-shape lookup",
                "A valid token alone does not grant access to a method or route.", "Match the complete required field combination.")


ALTERNATES = {
    "x_big_data_sql": partial(sql, dialect="warehouse SQL"), "x_relational_dbs_mysql": partial(sql, dialect="MySQL"),
    "x_relational_dbs_postgresql": partial(sql, dialect="PostgreSQL"), "x_spark_pyspark": spark,
    "x_round_robin": round_robin, "x_consistent_hashing": ring, "x_cache_aside": partial(cache, lru=False),
    "x_ttl_and_eviction_lru": partial(cache, lru=True), "x_apis_pagination": paging,
    "x_data_distribution_partitioning": partial(partition, kind="partitions"),
    "x_data_distribution_sharding": partial(partition, kind="shards"), "x_data_distribution_replication": replication,
    "x_message_queues_rabbitmq": partial(routing, kind="a RabbitMQ direct exchange"),
    "x_pub_sub": partial(routing, kind="a pub-sub broker"), "x_go_channels": channels, "x_java_streams": stream,
    "x_python_decorators": decorator, "x_rate_limiter": limiter, "x_circuit_breaker": breaker,
    "x_indexing_and_transactions_locking": lock, "x_horizontal_vs_vertical_scaling": partial(capacity, horizontal=True),
    "x_capacity_estimation": partial(capacity, horizontal=False), "x_inference_optimization_batching": batches,
    "x_computer_networks_dns": dns, "x_nosql_redis": redis, "x_cache_invalidation": invalidation,
    "x_data_pipelines_airflow": partial(pipeline, airflow=True), "x_ci_cd_jenkins": partial(pipeline, airflow=False),
    "x_l4_vs_l7": partial(gateway, l7=True), "x_api_gateway": partial(gateway, l7=False),
}
