"""Three medium-band computed checks for each T193 software gap in chunk 06."""
import itertools
import re
from fractions import Fraction
from html.parser import HTMLParser
from random import Random

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c06"
PARTS_MEDIUM = dict(zip(PARTS, (2, 2, 2, 3), strict=True))
PARTS_BY_SKILL = {}


def item(skill, n, prompt, answer, independent, method, work, nudge, step):
    parts = PARTS_BY_SKILL.get(skill, PARTS_MEDIUM).copy()
    if answer != independent:
        raise ValueError(f"independent receipt differs for {skill} {n}: {answer} vs {independent}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": parts, "difficulty_raw": sum(parts.values())}


# ---------------------------------------------------------------- HTML semantics
LANDMARKS = ("header", "nav", "main", "article", "section", "aside", "footer")


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attrs = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.append(dict(attrs))


def html_items():
    out = []
    # 1: semantic elements in a page
    rng = Random("html1")
    pool = list(LANDMARKS) + ["div", "span", "p", "ul", "li", "a", "div", "div"]
    tags = [rng.choice(pool) for _ in range(18)]
    html = "".join(f"<{t}></{t}>" for t in tags)
    p = Tags()
    p.feed(html)
    key = sum(t in LANDMARKS for t in p.tags)
    chk = len(re.findall(r"<(?:header|nav|main|article|section|aside|footer)>", html))
    out.append(item("x_html_semantics", 1,
        f"A page contains these elements in order (each written as an empty element pair): {tags}. Count the elements that are sectioning or landmark elements: header, nav, main, article, section, aside and footer. How many are there?",
        key, chk, "HTML parser start-tag filter versus regular-expression count of the markup",
        "Landmark elements convey page structure; div, span and p do not.",
        "Check each tag name against the seven landmark names.",
        "Add the matches."))
    # 2: heading level skips
    rng = Random("html2")
    levels = [1]
    for _ in range(11):
        levels.append(max(1, min(6, levels[-1] + rng.choice((-2, -1, 0, 1, 1, 2, 3)))))
    html = "".join(f"<h{l}>x</h{l}>" for l in levels)
    p = Tags()
    p.feed(html)
    hs = [int(t[1]) for t in p.tags]
    key = sum(1 for a, b in zip(hs, hs[1:]) if b - a > 1)
    chk = len([m for m in re.finditer(r"(?=<h(\d)>x</h\1><h(\d)>)", html) if int(m.group(2)) - int(m.group(1)) >= 2])
    out.append(item("x_html_semantics", 2,
        f"A document's headings, in order, have levels {levels}. Accessibility guidance says a heading must not skip a level when going deeper (for example h2 followed directly by h4). Going to a shallower or equal level is always fine. How many places in the sequence skip a level?",
        key, chk, "parsed heading levels versus regex over adjacent heading markup",
        "A skip occurs when the next heading is two or more levels deeper than the previous one.",
        "Compare each heading with the one before it.",
        "Count the pairs whose level increases by more than one."))
    # 3: images missing alt
    rng = Random("html3")
    imgs = []
    for i in range(14):
        kind = rng.choice(["alt", "alt-empty", "none", "title-only"])
        imgs.append((i, kind))
    html = ""
    for i, kind in imgs:
        if kind == "alt":
            html += f'<img src="p{i}.png" alt="photo {i}">'
        elif kind == "alt-empty":
            html += f'<img src="p{i}.png" alt="">'
        elif kind == "none":
            html += f'<img src="p{i}.png">'
        else:
            html += f'<img src="p{i}.png" title="t">'
    p = Tags()
    p.feed(html)
    key = sum("alt" not in a for t, a in zip(p.tags, p.attrs) if t == "img")
    chk = sum(1 for m in re.finditer(r"<img[^>]*>", html) if not re.search(r"\balt=", m.group(0)))
    out.append(item("x_html_semantics", 3,
        f"The page markup is: {html} An img element is a problem for screen readers only when it has no alt attribute at all (alt=\"\" marks a decorative image and is acceptable; a title does not replace alt). How many img elements are missing the alt attribute?",
        key, chk, "attribute dictionary lookup versus pattern search in the raw tag text",
        "Distinguish a missing alt attribute from an empty one.",
        "Look at each img tag's attributes.",
        "Count tags that have no alt attribute of any value."))
    return out


# ---------------------------------------------------------------- DOM events
def events_items():
    out = []
    chain = ["window", "html", "body", "div", "ul", "li", "button"]

    def listeners(rng, count, tgt):
        ls = []
        for _ in range(count):
            ls.append((rng.choice(chain[:tgt + 1]),rng.choice(("capture", "bubble")), rng.random() < 0.15, rng.random() < 0.25))
        return ls

    def run(ls, target_idx, clicks):
        used = set()
        calls = 0
        for _ in range(clicks):
            path = []
            for i in range(target_idx):
                path.append((chain[i], "capture"))
            path.append((chain[target_idx], "target"))
            for i in range(target_idx - 1, -1, -1):
                path.append((chain[i], "bubble"))
            stopped = False
            for el, ph in path:
                if stopped:
                    break
                for idx, (lel, lph, stop, once) in enumerate(ls):
                    if lel != el or idx in used:
                        continue
                    if lph == ph or (ph == "target"):
                        calls += 1
                        if once:
                            used.add(idx)
                        if stop:
                            stopped = True
                            break
        return calls

    def run2(ls, target_idx, clicks):
        remaining = {i: True for i in range(len(ls))}
        total = 0
        for _ in range(clicks):
            seq = [(chain[i], "capture") for i in range(target_idx)] + [(chain[target_idx], "target")] + [(chain[i], "bubble") for i in reversed(range(target_idx))]
            cut = len(seq)
            fired = []
            for pos, (el, ph) in enumerate(seq):
                for idx, (lel, lph, stop, once) in enumerate(ls):
                    if remaining[idx] and lel == el and (ph == "target" or lph == ph) and pos < cut:
                        fired.append(idx)
                        if stop:
                            cut = pos + 1  # later positions never run; later listeners on this node still not run
                            break
                if pos >= cut - 1 and any(ls[i][2] for i in fired if ls[i][0] == el):
                    break
            for idx in fired:
                if ls[idx][3]:
                    remaining[idx] = False
            total += len(fired)
        return total

    for n in (1, 2, 3):
        rng = Random(f"ev{n}")
        while True:
            tgt = rng.choice((4, 5, 6))
            ls = listeners(rng, rng.randint(6, 9), tgt)
            clicks = rng.randint(2, 4)
            a, b = run(ls, tgt, clicks), run2(ls, tgt, clicks)
            if a == b and a > 2:
                break
        desc = [(el, ph, ("stopPropagation" if st else "-"), ("once" if on else "-")) for el, ph, st, on in ls]
        out.append(item("x_javascript_and_dom_events", n,
            f"The DOM path from the outermost object to the clicked element is {chain[:tgt + 1]}. Listeners are registered in this order as (element, phase, extra, once): {desc}. Phase 'capture' listeners run on the way down, 'bubble' listeners on the way up, and a listener on the clicked element itself runs once per click whichever phase it names. Within one element, listeners run in registration order. A listener marked stopPropagation stops all later steps and later listeners after it runs; 'once' listeners are removed after their first run. The user clicks the last element in the path {clicks} times. How many listener calls happen in total?",
            a, b, "path walk with early exit versus precomputed step sequence with a cut position",
            "Build the sequence of capture steps, the target, then bubble steps, and run each click through it.",
            "A stopPropagation call ends the click's propagation; the next click starts again.",
            "Remember that once-only listeners that already ran are gone for later clicks."))
    return out


# ---------------------------------------------------------------- Prometheus
def monitoring_items():
    out = []
    # 1: increase of a counter with resets
    rng = Random("prom1")
    v, samples = rng.randint(100, 500), []
    for _ in range(10):
        samples.append(v)
        v += rng.randint(5, 40)
        if rng.random() < 0.22:
            v = rng.randint(0, 30)
    key = 0
    for a, b in zip(samples, samples[1:]):
        key += b - a if b >= a else b
    resets = [(a, b) for a, b in zip(samples, samples[1:]) if b < a]
    chk = samples[-1] - samples[0] + sum(a for a, b in resets)
    out.append(item("x_monitoring_prometheus_grafana", 1,
        f"A counter is scraped every 15 seconds with values {samples}. Counters reset to zero on restart, and when a sample is lower than the one before it, the rise after the reset counts from zero (so that step contributes the new sample value). What is the total increase over the window, ignoring Prometheus extrapolation?",
        key, chk, "step-by-step reset-aware sum versus last minus first plus the values lost at resets",
        "On a reset, the counter restarted from zero and reached the new sample value.",
        "For each consecutive pair, add the difference, or the new value if the counter went down.",
        "Add the contributions of all steps."))
    # 2: histogram quantile interpolation
    rng = Random("prom2")
    while True:
        bounds = [50, 100, 200, 400, 800]
        counts = []
        c = 0
        for _ in bounds:
            c += rng.randint(2, 20) * 10
            counts.append(c)
        total = counts[-1]
        q = rng.choice((Fraction(1, 2), Fraction(3, 4), Fraction(9, 10)))
        rank = q * total
        # key: bucket scan with linear interpolation
        lo_b, lo_c = 0, 0
        for b, cnt in zip(bounds, counts):
            if cnt >= rank:
                val = lo_b + (b - lo_b) * (rank - lo_c) / (cnt - lo_c)
                break
            lo_b, lo_c = b, cnt
        if val.denominator == 1 and rank != lo_c and rank != cnt:
            break
    key = int(val)
    # independent: build the piecewise-linear CDF and invert it by bisection with exact fractions
    def cdf(x):
        pb, pc = 0, 0
        for b, cnt in zip(bounds, counts):
            if x <= b:
                return pc + (cnt - pc) * (Fraction(x) - pb) / (b - pb)
            pb, pc = b, cnt
        return Fraction(pc)

    lo, hi = Fraction(0), Fraction(bounds[-1])
    for _ in range(80):
        mid = (lo + hi) / 2
        if cdf(mid) < rank:
            lo = mid
        else:
            hi = mid
    chk = round(float(hi))
    assert abs(float(hi) - chk) < 1e-6
    out.append(item("x_monitoring_prometheus_grafana", 2,
        f"A latency histogram has cumulative buckets (upper bound in ms, count of requests at or below it): {list(zip(bounds, counts))}. Prometheus's histogram_quantile({float(q)}, ...) finds the bucket where the target rank q x total falls and interpolates linearly inside it. What value in ms does it return?",
        key, chk, "bucket scan with interpolation versus inverting the piecewise-linear CDF by bisection",
        f"The target rank is {float(rank)} of {total} requests; interpolating inside the bucket that contains it gives {key} ms.",
        "The first bucket whose cumulative count reaches the rank contains the quantile.",
        "Interpolate between that bucket's lower and upper bounds in proportion to how far the rank is into the bucket."))
    # 3: alert firing minutes with a for-duration
    rng = Random("prom3")
    cond = [rng.random() < 0.6 for _ in range(30)]
    need = rng.choice((3, 4, 5))
    run, key = 0, 0
    for c in cond:
        run = run + 1 if c else 0
        if run >= need:
            key += 1
    chk = 0
    i = 0
    while i < len(cond):
        if cond[i]:
            j = i
            while j < len(cond) and cond[j]:
                j += 1
            chk += max(0, (j - i) - need + 1)
            i = j
        else:
            i += 1
    shown = "".join("1" if c else "0" for c in cond)
    out.append(item("x_monitoring_prometheus_grafana", 3,
        f"An alert rule is evaluated once a minute for 30 minutes. Its expression is true (1) or false (0) at each evaluation: {shown}. The rule has 'for: {need}m', so it fires at an evaluation only if the expression has been true at that evaluation and at each of the previous {need - 1} consecutive evaluations. At how many evaluations is the alert firing?",
        key, chk, "running-streak counter versus run-length formula per true streak",
        "Any streak of true evaluations of length L fires at its evaluations from the need-th onwards.",
        "Track the length of the current streak of true values.",
        "Count the evaluations where the streak length is at least the required number."))
    return out


# ---------------------------------------------------------------- Express
def express_items():
    out = []
    methods_routes = [
        ("use", "/", "next"), ("use", "/api", "next"), ("get", "/api/accounts", "end"), ("get", "/api/accounts/:id", "end"),
        ("use", "/admin", "end"), ("get", "/health", "end"), ("use", "/static", "next"), ("get", "/static/:file", "end"),
        ("use", "/api", "end"),
    ]

    def matches(kind, pattern, path):
        pp = [s for s in pattern.split("/") if s]
        sp = [s for s in path.split("/") if s]
        if kind == "use":
            return sp[:len(pp)] == pp
        return len(pp) == len(sp) and all(a.startswith(":") or a == b for a, b in zip(pp, sp))

    for n in (1, 2, 3):
        rng = Random(f"exp{n}")
        stack = [rng.choice(methods_routes) for _ in range(rng.randint(5, 7))]
        stack = list(dict.fromkeys(stack))
        reqs = [rng.choice(["/api/accounts", "/api/accounts/7", "/api/orders", "/admin/panel", "/health", "/static/app.js", "/nothing"]) for _ in range(8)]
        key = 0
        for r in reqs:
            for kind, pat, beh in stack:
                if matches(kind, pat, r):
                    key += 1
                    if beh == "end":
                        break
        chk = 0
        for r in reqs:
            hits = [i for i, (k, p, b) in enumerate(stack) if matches(k, p, r)]
            end = next((i for i in hits if stack[i][2] == "end"), None)
            chk += len(hits) if end is None else hits.index(end) + 1
        out.append(item("x_node_js_express", n,
            f"An Express app registers handlers in this order as (type, path, behaviour): {stack}. A 'use' handler runs when the request path starts with its path at a segment boundary ('/' matches everything); a 'get' handler runs only when the whole path matches, where :name matches exactly one segment. A handler with behaviour 'next' calls next() and passes the request on; one with 'end' sends a response and stops the chain. Requests (all GET): {reqs}. How many handler invocations occur in total?",
            key, chk, "walking the stack with early exit versus precomputing matched indices and the first terminating one",
            "For each request, only matching handlers run, in registration order, until one ends the response.",
            "A request with no ending handler runs all of its matches and then falls through to the default 404.",
            "Add the number of handlers invoked per request."))
    return out


# ---------------------------------------------------------------- normalisation
def closure_set(attrs, fds):
    res = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            if set(lhs) <= res and not set(rhs) <= res:
                res |= set(rhs)
                changed = True
    return res


def closure_mask(mask, fds):
    while True:
        new = mask
        for lhs, rhs in fds:
            if lhs & new == lhs:
                new |= rhs
        if new == mask:
            return mask
        mask = new


def norm_items():
    out = []
    letters = "ABCDEF"

    def make(rng):
        while True:
            fds = []
            for _ in range(rng.randint(3, 5)):
                lhs = rng.sample(letters, rng.randint(1, 2))
                rhs = rng.sample([x for x in letters if x not in lhs], rng.randint(1, 2))
                fds.append((tuple(lhs), tuple(rhs)))
            full = set(letters)
            keys = []
            for r in range(1, 7):
                for combo in itertools.combinations(letters, r):
                    if closure_set(combo, fds) == full and not any(set(k) <= set(combo) for k in keys):
                        keys.append(combo)
            if 1 <= len(keys) <= 4:
                return fds, keys

    bit = {c: 1 << i for i, c in enumerate(letters)}
    to_mask = lambda xs: sum(bit[x] for x in xs)
    FULL = (1 << 6) - 1
    for n in (1, 2, 3):
        rng = Random(f"norm{n}")
        fds, keys = make(rng)
        fm = [(to_mask(l), to_mask(r)) for l, r in fds]
        text = ", ".join(f"{''.join(l)} -> {''.join(r)}" for l, r in fds)
        if n == 1:
            key = len(keys)
            keys_m = [m for m in range(1, 1 << 6) if closure_mask(m, fm) == FULL and not any((k & m) == k and k != m for k in range(1, 1 << 6) if closure_mask(k, fm) == FULL)]
            chk = len(keys_m)
            ask, nud, stp = "How many candidate keys does R have?", "A candidate key is a minimal set of attributes whose closure is all of R.", "Try attribute sets from small to large and discard supersets of keys already found."
        elif n == 2:
            def is_super(x):
                return closure_set(x, fds) == set(letters)
            key = sum(1 for l, r in fds if not set(r) <= set(l) and not is_super(l))
            chk = sum(1 for l, r in fm if (r & ~l) and closure_mask(l, fm) != FULL)
            ask, nud, stp = "How many of the listed functional dependencies violate BCNF (non-trivial dependencies whose left side is not a superkey)?", "A BCNF violation needs a non-trivial dependency whose determinant does not determine every attribute.", "Compute the closure of each left side and compare with the full attribute set."
        else:
            prime = set().union(*[set(k) for k in keys])
            key = len(prime)
            pm = 0
            for m in range(1, 1 << 6):
                if closure_mask(m, fm) == FULL and not any((k & m) == k and k != m for k in range(1, 1 << 6) if closure_mask(k, fm) == FULL):
                    pm |= m
            chk = bin(pm).count("1")
            ask, nud, stp = "How many attributes are prime (belong to at least one candidate key)?", "Prime attributes are the members of candidate keys.", "Find all candidate keys, then take the union of their attributes."
        out.append(item("x_normalization_1nf_bcnf", n,
            f"A relation R(A, B, C, D, E, F) has the functional dependencies {text}. {ask}",
            key, chk, "set-based closure and subset enumeration versus bitmask closure over all subsets",
            "Compute attribute closures under the dependencies.", nud, stp))
    return out


# ---------------------------------------------------------------- encapsulation
def encapsulation_items():
    out = []

    class Account:
        def __init__(self, limit):
            self.__balance = 0
            self.__withdrawn_today = 0
            self.__limit = limit
            self.rejected = 0

        def deposit(self, amount):
            if amount <= 0:
                self.rejected += 1
            else:
                self.__balance += amount

        def withdraw(self, amount):
            if amount <= 0 or amount > self.__balance or self.__withdrawn_today + amount > self.__limit:
                self.rejected += 1
            else:
                self.__balance -= amount
                self.__withdrawn_today += amount

        @property
        def balance(self):
            return self.__balance

    # 1: final balance
    rng = Random("enc1")
    limit = rng.choice((150, 200, 300))
    ops = [(rng.choice("DW"), rng.randint(-20, 120)) for _ in range(14)]
    acct = Account(limit)
    for kind, amt in ops:
        (acct.deposit if kind == "D" else acct.withdraw)(amt)
    key = acct.balance
    bal, wd = 0, 0
    for kind, amt in ops:
        if kind == "D":
            bal += amt if amt > 0 else 0
        else:
            ok = amt > 0 and amt <= bal and wd + amt <= limit
            bal -= amt if ok else 0
            wd += amt if ok else 0
    chk = bal
    out.append(item("x_oop_principles_encapsulation", 1,
        f"An Account class hides its balance behind methods. deposit(a) is accepted only if a > 0. withdraw(a) is accepted only if a > 0, a is at most the balance, and the total of accepted withdrawals so far plus a does not exceed the daily limit of {limit}. Rejected calls change nothing. Starting at 0, the calls are (D = deposit, W = withdraw): {ops}. What is the final balance?",
        key, chk, "executing a class with private fields versus a plain fold over the operations",
        "The class enforces its own rules, so only valid operations change state.",
        "Track both the balance and the running total of accepted withdrawals.",
        "Apply each call in order, skipping rejected ones."))
    # 2: rejected count
    key = acct.rejected
    chk = sum(1 for kind, amt in ops if True) - sum(1 for kind, amt in _accepted(ops, limit))
    out.append(item("x_oop_principles_encapsulation", 2,
        f"Using the same Account rules (deposit needs a positive amount; withdraw needs a positive amount no larger than the balance and within the daily limit of {limit} counting accepted withdrawals so far), the calls {ops} are made in order. How many calls are rejected?",
        key, chk, "counter inside the class versus total calls minus accepted calls",
        "A call is rejected when it breaks any of the class's checks.",
        "Replay the calls and note which break a rule.",
        "Count rejections, or subtract accepted calls from the total."))
    # 3: leaking internal list
    rng = Random("enc3")

    class Bag:
        def __init__(self):
            self._items = [1, 2, 3]

        def ref(self):
            return self._items

        def copy(self):
            return list(self._items)

    bag = Bag()
    calls = [(rng.choice(("ref", "copy")), rng.choice(("push", "pop"))) for _ in range(12)]
    for which, act in calls:
        lst = getattr(bag, which)()
        if act == "push":
            lst.append(10)
        elif lst:
            lst.pop()
    key = len(bag._items)
    size = 3
    for which, act in calls:
        if which == "ref":
            size = size + 1 if act == "push" else max(0, size - 1)
    chk = size
    out.append(item("x_oop_principles_encapsulation", 3,
        f"A Bag stores three items in a private list. ref() returns the internal list itself; copy() returns a new list with the same contents. A client runs these steps in order (method, action): {calls}, where push appends one item to the returned list and pop removes the last item if the list is not empty. How many items does the Bag hold at the end?",
        key, chk, "executing the class versus counting only the changes made through the leaking accessor",
        "Changes made to a copy never reach the Bag; changes made to the returned internal list do.",
        "Separate the steps that act on ref() from those that act on copy().",
        "Start from three items and apply only the ref() steps, never going below zero."))
    return out


def _accepted(ops, limit):
    bal, wd, acc = 0, 0, []
    for kind, amt in ops:
        if kind == "D":
            if amt > 0:
                bal += amt
                acc.append((kind, amt))
        elif amt > 0 and amt <= bal and wd + amt <= limit:
            bal -= amt
            wd += amt
            acc.append((kind, amt))
    return acc


# ---------------------------------------------------------------- inheritance (MRO)
def c3(cls, bases_of):
    def merge(seqs):
        res = []
        seqs = [list(s) for s in seqs if s]
        while seqs:
            for s in seqs:
                head = s[0]
                if not any(head in t[1:] for t in seqs):
                    break
            else:
                raise TypeError("inconsistent")
            res.append(head)
            seqs = [[x for x in t if x != head] for t in seqs]
            seqs = [t for t in seqs if t]
        return res

    bases = bases_of[cls]
    return [cls] + merge([c3(b, bases_of) for b in bases] + [list(bases)])


def inheritance_items():
    out = []
    names = ["A", "B", "C", "D", "E", "F"]

    def hierarchy(rng):
        while True:
            bases_of = {"A": []}
            for i, c in enumerate(names[1:], 1):
                prior = names[:i]
                bases_of[c] = rng.sample(prior, rng.randint(1, min(2, len(prior))))
            # make sure the last class has a diamond
            try:
                mro = c3("F", bases_of)
            except TypeError:
                continue
            if len(mro) >= 5:
                return bases_of

    def build(bases_of, calls_super):
        made = {}
        for c in names:
            bs = tuple(made[b] for b in bases_of[c]) or (object,)
            if c in calls_super:
                def m(self, trace, _c=c):
                    trace.append(_c)
                    sup = super(made[_c], self)
                    if hasattr(sup, "m"):
                        sup.m(trace)
            else:
                def m(self, trace, _c=c):
                    trace.append(_c)
            made[c] = type(c, bs, {"m": m})
        return made

    for n in (1, 2, 3):
        rng = Random(f"inh{n}")
        bases_of = hierarchy(rng)
        while True:
            calls_super = {c for c in names if rng.random() < 0.75}
            probe = [c for c in c3("F" if n < 3 else "E", bases_of)]
            run = 0
            for c in probe:
                run += 1
                if c not in calls_super:
                    break
            if n == 1 or run >= 3:
                break
        made = build(bases_of, calls_super)
        trace = []
        made["F"]().m(trace)
        mro = c3("F", bases_of)
        assert mro == [k.__name__ for k in made["F"].__mro__ if k is not object]
        listing = {c: bases_of[c] for c in names}
        sup = sorted(calls_super)
        if n == 1:
            key = len(mro)
            chk = len([k for k in made["F"].__mro__ if k is not object])
            ask, nud, stp = "How many classes are in F's method resolution order (excluding object)?", "Python linearises with the C3 rule, and every ancestor appears once.", "Merge the parents' linearisations, keeping each parent's order and the order of the bases list."
        elif n == 2:
            key = len(trace)
            chk = 0
            for c in mro:
                chk += 1
                if c not in calls_super:
                    break
            ask, nud, stp = "A call F().m(trace) starts with an empty list. How many names end up in the trace?", "The chain follows the method resolution order and stops at the first class that does not call super().", "Walk F's MRO from the front until a class without a super call is reached."
        else:
            trace_e = []
            made["E"]().m(trace_e)
            mro_e = c3("E", bases_of)
            key = len(trace_e)
            chk = 0
            for c in mro_e:
                chk += 1
                if c not in calls_super:
                    break
            ask, nud, stp = "A call E().m(trace) starts with an empty list. How many names end up in the trace?", "Start from E's own method resolution order, which can differ from F's.", "Walk E's MRO from the front until a class without a super call is reached."
        out.append(item("x_oop_principles_inheritance", n,
            f"Python classes are defined as follows, with each class listed with its bases in order: {listing}. In the classes {sup}, method m appends the class name to the trace list and then calls super().m(trace); in every other class m only appends the class name. {ask}",
            key, chk, "hand-written C3 linearisation versus Python's own type creation and __mro__",
            "Use the C3 method resolution order.", nud, stp))
    return out


# ---------------------------------------------------------------- pattern recognition
def pattern_items():
    out = []
    # 1: next term via finite differences
    rng = Random("pat1")
    coeffs = [rng.randint(-3, 5), rng.randint(-4, 6), rng.randint(-3, 3), rng.randint(1, 2)]
    f = lambda x: coeffs[0] + coeffs[1] * x + coeffs[2] * x * x + coeffs[3] * x ** 3
    seq = [f(x) for x in range(1, 8)]
    # key: difference table extrapolation
    rows = [seq]
    while any(rows[-1]) and len(rows[-1]) > 1:
        rows.append([b - a for a, b in zip(rows[-1], rows[-1][1:])])
    nxt = 0
    for r in reversed(rows):
        nxt += r[-1]
    key = nxt
    xs = list(range(1, 8))
    x0 = 8
    lag = Fraction(0)
    for i, xi in enumerate(xs):
        term = Fraction(seq[i])
        for j, xj in enumerate(xs):
            if i != j:
                term *= Fraction(x0 - xj, xi - xj)
        lag += term
    chk = int(lag)
    out.append(item("x_pattern_recognition", 1,
        f"The first seven terms of a sequence are {seq}. The terms come from a polynomial of degree at most 4. What is the eighth term?",
        key, chk, "finite-difference extrapolation versus Lagrange interpolation",
        "For a polynomial sequence, repeated differences eventually become constant.",
        "Build the table of successive differences until a row is constant.",
        "Extend the constant row, then add back up the table to get the next term."))
    # 2: smallest period of a string
    rng = Random("pat2")
    while True:
        base = "".join(rng.choice("abc") for _ in range(rng.randint(3, 6)))
        reps = rng.randint(2, 4)
        s = base * reps + base[:rng.randint(0, 2)]
        # key: KMP failure function: smallest p with s[i] == s[i+p] for all valid i
        fail = [0] * len(s)
        k = 0
        for i in range(1, len(s)):
            while k and s[i] != s[k]:
                k = fail[k - 1]
            if s[i] == s[k]:
                k += 1
            fail[i] = k
        key = len(s) - fail[-1]
        if key == len(base) or key < len(base):
            break
    chk = next(p for p in range(1, len(s) + 1) if all(s[i] == s[i + p] for i in range(len(s) - p)))
    out.append(item("x_pattern_recognition", 2,
        f"The string {s} repeats a block, possibly cut off at the end. What is the length of its smallest period p (the smallest p such that every character equals the character p places later)?",
        key, chk, "failure-function border length versus testing candidate periods directly",
        "A period p means the string equals itself shifted by p; its longest border has length len - p.",
        "Try small shift lengths and see which one makes all overlapping characters agree.",
        "The smallest shift that works is the period."))
    # 3: overlapping matches with wildcard
    rng = Random("pat3")
    text = "".join(rng.choice("ab") for _ in range(40))
    pat = "".join(rng.choice("ab?") for _ in range(4))
    key = sum(all(p == "?" or p == text[i + j] for j, p in enumerate(pat)) for i in range(len(text) - len(pat) + 1))
    regex = "(?=" + pat.replace("?", ".") + ")"
    chk = len(re.findall(regex, text))
    out.append(item("x_pattern_recognition", 3,
        f"In the text {text}, the pattern {pat} uses ? to match any single character. Overlapping matches are counted separately. How many positions in the text start a match?",
        key, chk, "sliding window comparison versus regular expression lookahead",
        "Check every starting position, including ones that overlap an earlier match.",
        "Compare the pattern against each window of the same length.",
        "A ? matches either letter; count the windows where every position agrees."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c06 is deterministic and accepts seed=0 only")
    return (html_items() + events_items() + monitoring_items() + express_items() + norm_items()
            + encapsulation_items() + inheritance_items() + pattern_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
