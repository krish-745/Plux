"""Numeric quick checks for bank v41 retry chunk 33 (Software and AI units)."""

import bisect
import fnmatch
import math
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from itertools import product

from bank.common import write_items


FAMILY = "quick_v41_c33"


# Each builder returns (stem, key, independent_check, work, places).

def u_rebase(base, m, f, op):
    stem = (
        f"A repository has {base} commits on main. A feature branch forks from main's tip, then main gains {m} more commits "
        f"and the feature branch gains {f} commits. "
    )
    if op == "merge":
        stem += "The feature branch is merged into main with a merge commit (no fast-forward). "
        key = base + m + f + 1
    else:
        stem += "The feature branch is rebased onto main's tip, then main is fast-forwarded to it (no merge commit). "
        key = base + m + f
    stem += "How many commits are reachable from main afterwards?"
    # Independent: build the commit graph with parent lists and walk it.
    parents = {}
    for i in range(base):
        parents[f"b{i}"] = [f"b{i-1}"] if i else []
    fork = f"b{base-1}"
    main_tip = fork
    for i in range(m):
        parents[f"m{i}"] = [main_tip]
        main_tip = f"m{i}"
    feat = fork if op == "merge" else main_tip
    for i in range(f):
        parents[f"f{i}"] = [feat]
        feat = f"f{i}"
    if op == "merge":
        parents["M"] = [main_tip, feat]
        head = "M"
    else:
        head = feat
    seen, stack = set(), [head]
    while stack:
        c = stack.pop()
        if c not in seen:
            seen.add(c)
            stack.extend(parents[c])
    work = f"{base} + {m} + {f}" + (" + 1 merge commit" if op == "merge" else "") + f" = {key}"
    return stem, key, len(seen), work, 0


def u_attention(scores, j):
    stem = (
        f"A query's scaled attention scores against {len(scores)} keys are {scores}. After softmax, "
        f"what weight does key number {j + 1} (counting from 1) receive? Round to 3 decimal places."
    )
    exps = [math.exp(s) for s in scores]
    key = exps[j] / sum(exps)
    check = 1 / sum(math.exp(s - scores[j]) for s in scores)
    return stem, key, check, f"exp(s_j)/sum exp(s) = {key:.5f}", 3


def u_mlflow(grid, seeds, banned):
    names = list(grid)
    desc = "; ".join(f"{k} in {v}" for k, v in grid.items())
    stem = f"A sweep logs one MLflow run for every combination of hyperparameters: {desc}. Each combination is repeated with {seeds} random seeds. "
    if banned:
        (a, av), (b, bv) = banned
        stem += f"Combinations with {a}={av} and {b}={bv} together are skipped. "
    stem += "How many runs are logged?"
    total = math.prod(len(v) for v in grid.values())
    skipped = 0
    if banned:
        skipped = math.prod(len(v) for k, v in grid.items() if k not in (banned[0][0], banned[1][0]))
    key = (total - skipped) * seeds
    check = 0
    for combo in product(*grid.values()):
        d = dict(zip(names, combo))
        if banned and d[banned[0][0]] == banned[0][1] and d[banned[1][0]] == banned[1][1]:
            continue
        check += sum(1 for _ in range(seeds))
    return stem, key, check, f"({total} − {skipped}) × {seeds} = {key}", 0


def u_event(partitions, consumers, rate, per_consumer, secs):
    stem = (
        f"A topic has {partitions} partitions and one consumer group with {consumers} consumers; each partition is read by at most one consumer "
        f"and a consumer with no partition is idle. Producers write {rate} messages per second and each active consumer processes {per_consumer} messages per second. "
        f"The group starts with zero lag. How many messages of lag exist after {secs} seconds?"
    )
    active = min(partitions, consumers)
    key = max(0, rate - active * per_consumer) * secs
    lag = 0
    for _ in range(secs):
        lag += rate
        lag -= min(lag, active * per_consumer)
    return stem, key, lag, f"active = min({partitions},{consumers}) = {active}; lag = max(0, {rate} − {active}×{per_consumer}) × {secs} = {key}", 0


def u_e2e(dau, req, peak, bytes_each, days, ask):
    if ask == "qps":
        stem = (
            f"A recommender has {dau} daily active users, each making {req} requests per day. Peak traffic is {peak} times the daily average rate. "
            "What is the peak load in requests per second? Use 86,400 seconds per day."
        )
        key = Fraction(dau * req * peak, 86400)
        check = Fraction(dau * req, 86400) * peak
        assert key.denominator == 1
        return stem, int(key), int(check), f"{dau}×{req}/86400 × {peak} = {int(key)}", 0
    stem = (
        f"A model logs one {bytes_each}-byte prediction record per request. There are {dau} daily active users with {req} requests each per day, "
        f"and logs are kept for {days} days. How many gigabytes (1 GB = 1,000,000,000 bytes) are stored?"
    )
    key = Fraction(dau * req * bytes_each * days, 10**9)
    check = sum(Fraction(dau * req * bytes_each, 10**9) for _ in range(days))
    assert key.denominator == 1
    return stem, int(key), int(check), f"{dau}×{req}×{bytes_each}×{days}/10^9 = {int(key)} GB", 0


def u_sso(life, session):
    stem = (
        f"After SSO login at time 0 a client holds an access token valid for {life} seconds. It refreshes whenever 80% of the current token's lifetime has elapsed, "
        f"and each refresh issues a new token with the same lifetime. The user's SSO session ends at {session} seconds, and a refresh due at that instant or later does not happen. "
        "How many refreshes occur?"
    )
    interval = life * 4 // 5
    key = -(-session // interval) - 1
    t, n = 0, 0
    while t + interval < session:
        t += interval
        n += 1
    return stem, key, n, f"refresh every {interval} s; refreshes at multiples of {interval} below {session}: {key}", 0


def u_memory(system, msgs, budget):
    stem = (
        f"An agent keeps a {system}-token system prompt permanently, then keeps the most recent whole conversation messages that fit within a total budget of {budget} tokens "
        f"(system prompt included). Messages arrived oldest to newest with sizes {msgs} tokens. How many conversation messages are retained?"
    )
    room, kept = budget - system, 0
    for size in reversed(msgs):
        if size > room:
            break
        room -= size
        kept += 1
    best = max(k for k in range(len(msgs) + 1) if system + sum(msgs[len(msgs) - k:]) <= budget)
    return stem, kept, best, f"walk back from the newest message with {budget - system} tokens of room: {kept} fit", 0


def u_cdn(ttl, times):
    stem = (
        f"A CDN edge starts empty. An object fetched from origin at time t is cached and is fresh for requests at times strictly less than t + {ttl}; "
        f"a request at t + {ttl} or later is a miss that refetches it and restarts the TTL. Requests for the object arrive at times {times} seconds. How many requests are cache hits?"
    )
    fresh_until, hits = None, 0
    for t in times:
        if fresh_until is not None and t < fresh_until:
            hits += 1
        else:
            fresh_until = t + ttl
    misses, i = 0, 0
    while i < len(times):
        misses += 1
        i = bisect.bisect_left(times, times[i] + ttl)
    return stem, hits, len(times) - misses, f"misses at refetch instants; hits = {len(times)} − {misses} = {hits}", 0


def u_cot(votes, truths):
    stem = (
        f"Self-consistency samples several chain-of-thought answers per problem and returns the most common final answer. The sampled answers are {votes} "
        f"and the true answers are {truths}, in the same order. For how many problems is the majority-vote answer correct?"
    )
    key = 0
    for sample, truth in zip(votes, truths, strict=True):
        counts = Counter(sample).most_common()
        assert len(counts) == 1 or counts[0][1] > counts[1][1]
        key += counts[0][0] == truth
    check = 0
    for sample, truth in zip(votes, truths, strict=True):
        top = max(sample.count(a) for a in set(sample))
        winners = [a for a in set(sample) if sample.count(a) == top]
        assert len(winners) == 1
        check += 1 if winners[0] == truth else 0
    return stem, key, check, f"majority answers matched against truths: {key}", 0


def u_chat(groups, msgs):
    stem = (
        "A chat service delivers each group message to every member except its sender. "
        f"Groups have these member counts: {groups}. In the same order, they received these message counts: {msgs}. How many deliveries are made in total?"
    )
    key = sum(m * (g - 1) for g, m in zip(groups, msgs, strict=True))
    check = 0
    for g, m in zip(groups, msgs, strict=True):
        for _ in range(m):
            for member in range(g):
                if member != 0:
                    check += 1
    return stem, key, check, f"sum of messages × (members − 1) = {key}", 0


def _fmt_stages(stages):
    return "; ".join(f"{n} ({d} min" + (f", after {' and '.join(dep)})" if dep else ", no prerequisites)") for n, (d, dep) in stages.items())


def u_cicd(stages):
    stem = (
        f"A CI/CD pipeline for an ML model has stages: {_fmt_stages(stages)}. A stage starts when all of its prerequisites finish, and any number of stages can run in parallel. "
        "How many minutes until the whole pipeline finishes?"
    )
    memo = {}

    def fin(n):
        if n not in memo:
            d, dep = stages[n]
            memo[n] = d + max((fin(x) for x in dep), default=0)
        return memo[n]

    key = max(fin(n) for n in stages)
    done = {n: 0 for n in stages}
    for _ in range(len(stages)):
        for n, (d, dep) in stages.items():
            done[n] = d + max((done[x] for x in dep), default=0)
    return stem, key, max(done.values()), f"longest dependency chain by duration = {key} min", 0


def u_class_design(classes, target):
    desc = "; ".join(f"{n} {'extends ' + p if p else 'has no parent'} and defines {m}" for n, (p, m) in classes.items())
    stem = (
        f"In a class hierarchy, {desc}. A method redefined in a subclass overrides the inherited one and still counts as one method. "
        f"How many distinct method names can be called on an instance of {target}?"
    )
    names, chain, c = set(), [], target
    while c:
        names |= set(classes[c][1])
        chain.append(c)
        c = classes[c][0]
    seen, total = [], 0
    for cls in reversed(chain):
        for m in classes[cls][1]:
            if m not in seen:
                seen.append(m)
                total += 1
    return stem, len(names), total, f"union of method names along {' → '.join(chain)}: {len(names)}", 0


def u_class_diagram(edges, ask):
    text = ", ".join(f"{a} → {b}" for a, b in edges)
    q = {"classes": "How many distinct classes appear in the model?",
         "roots": "How many classes have no incoming arrow?",
         "sinks": "How many classes have no outgoing arrow?"}[ask]
    stem = f"A UML class model has these directed associations (each arrow is one association line): {text}. {q}"
    nodes = {x for e in edges for x in e}
    key = {"classes": len(nodes), "roots": len(nodes - {b for _, b in edges}), "sinks": len(nodes - {a for a, _ in edges})}[ask]
    order = sorted(nodes)
    mat = [[0] * len(order) for _ in order]
    for a, b in edges:
        mat[order.index(a)][order.index(b)] = 1
    n = len(order)
    check = {"classes": n,
             "roots": sum(1 for j in range(n) if not any(mat[i][j] for i in range(n))),
             "sinks": sum(1 for i in range(n) if not any(mat[i][j] for j in range(n)))}[ask]
    return stem, key, check, f"{ask} computed from the edge list = {key}", 0


def u_rel(comp, agg, root):
    c = ", ".join(f"{a} is composed of {b}" for a, b in comp)
    g = ", ".join(f"{a} aggregates {b}" for a, b in agg)
    stem = (
        f"A UML object model has composition links ({c}) and aggregation links ({g}). Deleting an object also deletes everything it composes, transitively; "
        f"aggregated parts survive on their own. If {root} is deleted, how many objects (including {root}) are deleted?"
    )
    out, stack = {root}, [root]
    while stack:
        x = stack.pop()
        for a, b in comp:
            if a == x and b not in out:
                out.add(b)
                stack.append(b)
    dead, changed = {root}, True
    while changed:
        changed = False
        for a, b in comp:
            if a in dead and b not in dead:
                dead.add(b)
                changed = True
    return stem, len(out), len(dead), f"objects reachable via composition from {root}: {len(out)}", 0


def _match(pat, s):
    return s.startswith(pat[:-1]) if pat.endswith("*") else s == pat


def u_iam(statements, requests):
    lines = "; ".join(f"{e} {a} on {r}" for e, a, r in statements)
    reqs = ", ".join(f"({a}, {r})" for a, r in requests)
    stem = (
        f"An IAM policy has statements: {lines}. A trailing * matches any remainder. A request is allowed only if some Allow matches and no Deny matches "
        f"(an explicit deny always wins; with no matching Allow the request is denied). "
        f"Requests as (action, resource): {reqs}. How many requests are allowed?"
    )
    key = 0
    for a, r in requests:
        hit = [e for e, sa, sr in statements if fnmatch.fnmatchcase(a, sa) and fnmatch.fnmatchcase(r, sr)]
        key += "Deny" not in hit and "Allow" in hit
    check = 0
    for a, r in requests:
        verdict = False
        for e, sa, sr in statements:
            if _match(sa, a) and _match(sr, r):
                if e == "Deny":
                    verdict = None
                    break
                verdict = True
        check += verdict is True
    return stem, key, check, f"evaluated each request with deny precedence: {key} allowed", 0


CASES = {
    "x_rebase_vs_merge": (u_rebase, [(5, 2, 3, "merge"), (8, 4, 2, "rebase"), (12, 3, 6, "merge")],
        ("Count the commits on each side of the fork.", "A merge adds one new commit with two parents; a rebase followed by fast-forward adds none.")),
    "x_attention_visualization": (u_attention, [([2, 1, 0], 0), ([1, 3, 2, 0], 1), ([4, 4, 2, 1, 0], 2)],
        ("Softmax exponentiates each score.", "Weight = exp(score_j) divided by the sum of exp over all scores.")),
    "x_experiment_tracking_mlflow": (u_mlflow, [
        ({"lr": [0.1, 0.01, 0.001], "depth": [3, 5]}, 4, None),
        ({"lr": [0.1, 0.01, 0.001], "batch": [32, 64], "dropout": [0.0, 0.3]}, 2, None),
        ({"lr": [0.1, 0.01, 0.001], "batch": [32, 64, 128], "depth": [3, 5]}, 3, (("lr", 0.1), ("batch", 128)))],
        ("A grid has one combination per choice of every parameter.", "Multiply the value counts, subtract skipped combinations, then multiply by the seeds.")),
    "x_event_driven_design": (u_event, [(4, 6, 900, 200, 10), (8, 3, 1000, 250, 20), (6, 6, 1200, 150, 5)],
        ("Only as many consumers as partitions can work.", "Net growth per second is the producer rate minus active consumers × per-consumer rate, never below zero.")),
    "x_end_to_end_ml_design": (u_e2e, [(2_000_000, 36, 3, 0, 0, "qps"), (4_320_000, 10, 4, 0, 0, "qps"), (3_000_000, 8, 0, 250, 30, "storage")],
        ("Compute total daily requests first.", "Divide by 86,400 for the average rate and multiply by the peak factor; for storage, multiply records by bytes and days.")),
    "x_auth_sso": (u_sso, [(600, 3600), (900, 7200), (300, 1200)],
        ("The refresh interval is 80% of the token lifetime.", "Count refresh instants k × interval that are strictly less than the session end.")),
    "x_agents_memory": (u_memory, [(300, [500, 400, 200, 300, 600], 1500), (200, [100, 900, 250, 250, 300], 1000), (500, [800, 120, 120, 120], 900)],
        ("Subtract the system prompt from the budget first.", "Add messages from the newest backward until the next one would not fit, then stop.")),
    "x_cdn_edge_caching": (u_cdn, [(10, [0, 3, 9, 10, 12, 20, 25, 31]), (60, [5, 20, 64, 65, 120, 124, 200]), (30, [0, 29, 30, 59, 60, 61, 90, 100])],
        ("Each miss starts a new freshness window.", "A request is a hit only if it arrives strictly before the last fetch time plus the TTL.")),
    "x_chain_of_thought": (u_cot, [
        ([["12", "12", "15", "12", "9"], ["7", "8", "8", "8", "7"], ["3", "4", "5", "4", "4"]], ["12", "7", "4"]),
        ([["A", "B", "B"], ["C", "C", "D"], ["E", "F", "F"], ["G", "G", "G"]], ["B", "D", "E", "G"]),
        ([["10", "11", "10", "10", "12", "11", "10"], ["4", "4", "6", "6", "6"]], ["11", "6"])],
        ("Find the most frequent answer within each problem.", "Compare each majority answer with the truth and count the matches.")),
    "x_chat_app": (u_chat, [([5, 12, 3], [10, 4, 20]), ([100, 8], [3, 50]), ([2, 6, 9, 30], [7, 5, 2, 1])],
        ("A sender does not receive their own message.", "Each message reaches members − 1 recipients; sum over groups.")),
    "x_ci_cd_for_ml": (u_cicd, [
        ({"lint": (3, []), "unit tests": (6, ["lint"]), "train": (25, ["lint"]), "eval": (8, ["train"]), "package": (4, ["unit tests", "eval"])},),
        ({"fetch data": (5, []), "validate data": (4, ["fetch data"]), "train": (30, ["validate data"]), "bias check": (10, ["validate data"]), "deploy": (3, ["train", "bias check"])},),
        ({"build": (7, []), "unit": (5, ["build"]), "integration": (12, ["build"]), "train": (20, ["unit"]), "eval": (6, ["train", "integration"])},)],
        ("Stages without a dependency between them overlap.", "Total time is the longest path of durations through the prerequisites.")),
    "x_class_design": (u_class_design, [
        ({"Shape": (None, ["area", "draw"]), "Circle": ("Shape", ["draw", "radius"]), "Sphere": ("Circle", ["volume"])}, "Sphere"),
        ({"Account": (None, ["deposit", "withdraw", "balance"]), "Savings": ("Account", ["addInterest", "withdraw"])}, "Savings"),
        ({"Vehicle": (None, ["start", "stop"]), "Car": ("Vehicle", ["start", "honk", "park"]), "Taxi": ("Car", ["meter", "park"])}, "Taxi")],
        ("Walk up the inheritance chain from the target class.", "Take the union of method names along the chain; overridden names are counted once.")),
    "x_class_diagrams": (u_class_diagram, [
        ([("Order", "Customer"), ("Order", "Item"), ("Item", "Product"), ("Customer", "Address")], "classes"),
        ([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("D", "E")], "roots"),
        ([("Teacher", "Course"), ("Student", "Course"), ("Course", "Room"), ("Student", "Teacher")], "sinks")],
        ("List each class once, however many lines touch it.", "For roots count classes never at an arrow head; for sinks count classes never at a tail.")),
    "x_class_uml_design_relationships": (u_rel, [
        ([("House", "Room"), ("Room", "Window")], [("House", "Garden")], "House"),
        ([("Car", "Engine"), ("Engine", "Piston"), ("Car", "Dashboard")], [("Car", "Driver"), ("Engine", "Supplier")], "Car"),
        ([("Library", "Shelf"), ("Shelf", "Book")], [("Library", "Member"), ("Member", "Book")], "Shelf")],
        ("Composition deletes parts with the whole; aggregation does not.", "Follow only composition links, transitively, from the deleted object.")),
    "x_cloud_iam": (u_iam, [
        ([("Allow", "s3:*", "bucket/*"), ("Deny", "s3:Delete*", "bucket/prod/*")],
         [("s3:Get", "bucket/a"), ("s3:Delete", "bucket/a"), ("s3:Delete", "bucket/prod/x"), ("s3:Get", "bucket/prod/x"), ("ec2:Stop", "bucket/a")]),
        ([("Allow", "db:Read", "table/*"), ("Allow", "db:Write", "table/logs"), ("Deny", "db:*", "table/secret")],
         [("db:Read", "table/users"), ("db:Write", "table/logs"), ("db:Write", "table/users"), ("db:Read", "table/secret"), ("db:Read", "table/logs")]),
        ([("Allow", "*", "*"), ("Deny", "iam:*", "*")],
         [("iam:Create", "role/x"), ("s3:Get", "b/x"), ("ec2:Start", "i/1"), ("iam:Delete", "role/y")])],
        ("Test each request against every statement.", "A matching Deny rejects the request even when an Allow matches; no matching Allow also rejects it.")),
}


def _q(value, places):
    return format(Decimal(repr(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), f".{places}f")


def generate():
    items = []
    for skill, (fn, cases, (nudge, step)) in CASES.items():
        for index, args in enumerate(cases, start=1):
            stem, key, check, work, places = fn(*args)
            if places:
                frac = (Decimal(repr(key)) * 10**places) % 1
                assert abs(frac - Decimal("0.5")) > Decimal("0.001"), (skill, index, "near tie")
                answer, check_answer = _q(key, places), _q(check, places)
                tolerance = 0.5 * 10 ** -places
            else:
                answer, check_answer, tolerance = str(int(key)), str(int(check)), 0
            if answer != check_answer:
                raise ValueError(f"{skill} case {index}: independent check disagrees")
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "format": "numeric",
                "question_text": stem,
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": tolerance,
                "solution": f"{work}. The result is {answer}.",
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
                "difficulty_raw": 8,
                "checked_by": f"{fn.__name__} + independent check",
                "key_receipt": {"method": f"{fn.__name__} + independent check", "value": check_answer},
                "source_kind": "generated",
                "needs_figure": False,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
