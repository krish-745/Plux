from collections import Counter, deque
from fractions import Fraction as F
import itertools
import json
import math
from pathlib import Path
import random
import re

from bank.common import band, check_item, check_spread
from bank.families.gate_numeric import generate as g


def _lines(rows):
    return "".join(
        json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
        for r in sorted(rows, key=lambda r: r["id"])
    ).encode("utf-8")


def test_all_items_pass_check_and_spread():
    items = g.generate(0)
    assert len(items) == len(g.SKILLS) * 9
    assert [err for it in items for err in check_item(it)] == []
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)
    assert len({it["id"] for it in items}) == len(items)
    for it in items:
        assert 1 <= len(it["tests"]) <= 2
        assert all(t["skill"] in g.SKILLS for t in it["tests"])
        assert 2 <= len(it["solution"].splitlines()) <= 5


def test_deterministic_and_published_output_matches(tmp_path):
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    published = Path("bank/out/gate_numeric.jsonl").read_bytes()
    assert _lines(items) == published
    # Verify write_items rerun writes byte-identical file
    out_path = g.write_items(g.FAMILY, g.generate(0))
    assert out_path.read_bytes() == published


def test_mcq_options_distinct_reasons_and_balance():
    items = g.generate(0)
    mcqs = [it for it in items if it["format"] == "mcq"]
    nums = [it for it in items if it["format"] == "numeric"]
    assert len(mcqs) >= 28 and len(nums) >= 56
    for it in mcqs:
        assert len(set(it["options"])) == 4
        key = "ABCD".index(it["answer"])
        assert [bool(r) for r in it["distractor_reasons"]] == [i != key for i in range(4)]
    keys = Counter(it["answer"] for it in mcqs)
    assert all(0.15 <= keys[k] / len(mcqs) <= 0.35 for k in "ABCD")


def test_difficulty_and_per_skill_bands():
    items = g.generate(0)
    per_skill = {}
    for it in items:
        assert 4 <= it["difficulty_raw"] <= 16
        assert sum(it["difficulty_parts"].values()) == it["difficulty_raw"]
        for t in it["tests"]:
            per_skill.setdefault(t["skill"], Counter())[band(it["difficulty_raw"])] += 1
    for skill in g.SKILLS:
        c = per_skill[skill]
        assert sum(c.values()) >= 5
        assert c["easy"] >= 2 and c["medium"] >= 2 and c["hard"] >= 2


def _stored_answer(it):
    if it["format"] == "numeric":
        return it["answer"]
    return it["options"]["ABCD".index(it["answer"])]


def _resolve_independently(it):
    """Independently parse question_text and re-solve without calling generate.py helpers."""
    txt = it["question_text"]
    skill = it["tests"][0]["skill"]

    if skill == "amat":
        m = re.search(
            r"hit rate of (\d+)%, a hit time of (\d+) ns, and a miss penalty of (\d+) ns",
            txt,
        )
        if m:
            h, th, tm = int(m.group(1)), int(m.group(2)), int(m.group(3))
            ans = F(th) + F(100 - h, 100) * tm
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")
        m = re.search(
            r"L1 cache \(hit time (\d+) ns, hit rate (\d+)%\) and an L2 cache \(hit time (\d+) ns, local miss rate (\d+)%\)\. The main memory miss penalty is (\d+) ns",
            txt,
        )
        if m:
            t1, h1, t2, m2, tm = map(int, m.groups())
            ans = F(t1) + F(100 - h1, 100) * (F(t2) + F(m2, 100) * tm)
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")

    if skill == "bankers_algorithm":
        rows = re.findall(r"\|\s*P(\d+)\s*\|\s*\(([^)]+)\)\s*\|\s*\(([^)]+)\)\s*\|", txt)
        alloc = [[int(x) for x in r[1].split(",")] for r in rows]
        mx = [[int(x) for x in r[2].split(",")] for r in rows]
        need = [[mx[i][j] - alloc[i][j] for j in range(3)] for i in range(len(rows))]
        m_need = re.search(r"Need\[P(\d+), R(\d+)\]", txt)
        if m_need:
            return str(need[int(m_need.group(1))][int(m_need.group(2))])
        m_av = re.search(r"Available = \((\d+), (\d+), (\d+)\)", txt)
        if m_av and "How many distinct safe sequences" in txt:
            av = [int(m_av.group(i)) for i in (1, 2, 3)]
            cnt = 0
            for perm in itertools.permutations(range(len(rows))):
                work = list(av)
                ok = True
                for p in perm:
                    if all(need[p][r] <= work[r] for r in range(3)):
                        work = [work[r] + alloc[p][r] for r in range(3)]
                    else:
                        ok = False
                        break
                if ok:
                    cnt += 1
            return str(cnt)

    if skill == "b_trees":
        m = re.search(r"order (\d+) .*?height (\d+)", txt)
        if m and "maximum number of keys" in txt:
            order, h = int(m.group(1)), int(m.group(2))
            return str(order ** (h + 1) - 1)
        if m and "minimum number of keys" in txt:
            order, h = int(m.group(1)), int(m.group(2))
            return str(2 * (math.ceil(order / 2) ** h) - 1)

    if skill == "bfs_unweighted_shortest_path":
        n = int(re.search(r"vertices 0\.\.(\d+)", txt).group(1)) + 1
        elist = ast_edges = re.findall(r"\((\d+), (\d+)\)", txt.split("edge list")[1].split(".")[0])
        edges = [(int(u), int(v)) for u, v in ast_edges]
        adj = {i: [] for i in range(n)}
        for u, v in edges:
            adj[u].append(v)
            adj[v].append(u)
        src = int(re.search(r"source (?:vertex )?(\d+)", txt).group(1))
        dist = [-1] * n
        dist[src] = 0
        q = deque([src])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if dist[v] == -1:
                    dist[v] = dist[u] + 1
                    q.append(v)
        m_t = re.search(r"distance to vertex (\d+)", txt)
        if m_t:
            return str(dist[int(m_t.group(1))])
        if "array of BFS shortest-path distances" in txt:
            return str(dist)

    if skill == "bst_delete":
        keys = [int(x) for x in re.search(r"Keys \[([^\]]+)\]", txt).group(1).split(",")]
        tgt = int(re.search(r"(?:If key|After deleting key|Delete key) (\d+)", txt).group(1))
        # Build BST iteratively as dict {val: [left, right]}
        nodes = {}
        root = None
        for k in keys:
            nodes[k] = [None, None]
            if root is None:
                root = k
            else:
                cur = root
                while True:
                    side = 0 if k < cur else 1
                    if nodes[cur][side] is None:
                        nodes[cur][side] = k
                        break
                    cur = nodes[cur][side]
        # Find inorder successor of tgt
        cur = nodes[tgt][1]
        while nodes[cur][0] is not None:
            cur = nodes[cur][0]
        if "what key is its inorder successor" in txt:
            return str(cur)
        # Delete tgt by replacing with cur
        def delete_key(r, k):
            if r is None:
                return None
            if k < r:
                nodes[r][0] = delete_key(nodes[r][0], k)
                return r
            if k > r:
                nodes[r][1] = delete_key(nodes[r][1], k)
                return r
            if nodes[r][0] is None:
                return nodes[r][1]
            if nodes[r][1] is None:
                return nodes[r][0]
            s = nodes[r][1]
            while nodes[s][0] is not None:
                s = nodes[s][0]
            nodes[s][0] = nodes[r][0]
            nodes[s][1] = delete_key(nodes[r][1], s) if False else None
            return s
        # Clean recursive tuple BST delete
        def ins(t, k):
            return (k, None, None) if t is None else ((t[0], ins(t[1], k), t[2]) if k < t[0] else (t[0], t[1], ins(t[2], k)))
        def dele(t, k):
            if k < t[0]:
                return (t[0], dele(t[1], k), t[2])
            if k > t[0]:
                return (t[0], t[1], dele(t[2], k))
            if t[1] is None:
                return t[2]
            if t[2] is None:
                return t[1]
            s = t[2]
            while s[1] is not None:
                s = s[1]
            return (s[0], t[1], dele(t[2], s[0]))
        def pre(t):
            return [] if t is None else [t[0]] + pre(t[1]) + pre(t[2])
        tree = None
        for k in keys:
            tree = ins(tree, k)
        tree = dele(tree, tgt)
        return str(pre(tree))

    if skill == "binary_heap":
        m_h = re.search(r"containing (\d+) elements", txt)
        if m_h:
            return str(int(math.floor(math.log2(int(m_h.group(1))))))
        m_ins = re.search(r"stored as \[([^\]]+)\].*?inserting (?:key )?(\d+)", txt)
        if m_ins:
            arr = [int(x) for x in m_ins.group(1).split(",")]
            k = int(m_ins.group(2))
            arr.append(k)
            i = len(arr) - 1
            swaps = 0
            while i > 0 and arr[i] < arr[(i - 1) // 2]:
                arr[i], arr[(i - 1) // 2] = arr[(i - 1) // 2], arr[i]
                swaps += 1
                i = (i - 1) // 2
            return str(swaps) if "How many element swaps" in txt else str(arr)

    if skill == "c_bitwise_operators":
        m = re.search(r"int a = (\d+), b = (\d+), c = (\d+);\nprintf\(\"%d\\n\", ([^;]+)\);", txt)
        if m:
            env = {"a": int(m.group(1)), "b": int(m.group(2)), "c": int(m.group(3))}
            return str(eval(m.group(4), {"__builtins__": {}}, env))

    if skill == "c_arithmetic_operators":
        m = re.search(r"int r = ([^;]+);\nprintf", txt)
        if m:
            expr = m.group(1).replace("/", "//")
            return str(eval(expr, {"__builtins__": {}}))

    if skill == "c_break_continue":
        m = re.search(r"i <= (\d+); i\+\+\) \{\n\s*if \(i % (\d+) == 0\) continue;", txt)
        if m:
            n, skip = int(m.group(1)), int(m.group(2))
            return str(sum(i for i in range(1, n + 1) if i % skip != 0))
        m2 = re.search(
            r"for \(int i = 1; i <= (\d+); i\+\+\) \{\n\s*for \(int j = 1; j <= (\d+); j\+\+\) \{\n\s*if \(j == i\) continue;\n\s*if \(i \+ j > (\d+)\) break;\n\s*total \+= i \+ j;",
            txt,
        )
        if m2:
            out_n, in_n, lim = map(int, m2.groups())
            total = 0
            for i in range(1, out_n + 1):
                for j in range(1, in_n + 1):
                    if j == i:
                        continue
                    if i + j > lim:
                        break
                    total += i + j
            return str(total)

    if skill == "byte_ordering_endianness":
        m = re.search(r"0x([0-9A-F]{8}) is stored .*?0x([0-9A-F]{4}) in (little-endian|big-endian) byte order.*?0x([0-9A-F]{4})", txt)
        if m:
            val = int(m.group(1), 16)
            base = int(m.group(2), 16)
            endian = m.group(3)
            addr = int(m.group(4), 16)
            off = addr - base
            b = val.to_bytes(4, "little" if endian == "little-endian" else "big")[off]
            return str(b) if "decimal" in txt else f"0x{b:02X}"

    if skill == "bipartite_matching":
        nu = int(re.search(r"U = \{u0\.\.u(\d+)\}", txt).group(1)) + 1
        nv = int(re.search(r"V = \{v0\.\.v(\d+)\}", txt).group(1)) + 1
        edges = [(int(u), int(v)) for u, v in re.findall(r"\(u(\d+), v(\d+)\)", txt)]
        adj = {u: [] for u in range(nu)}
        for u, v in edges:
            adj[u].append(v)
        # Brute-force maximum matching over all assignments
        best = 0
        def bt(u, used):
            nonlocal best
            if u == nu:
                best = max(best, len(used))
                return
            bt(u + 1, used)
            for v in adj[u]:
                if v not in used:
                    bt(u + 1, used | {v})
        bt(0, set())
        return str(best)

    if skill == "basic_blocks_cfg":
        code = re.search(r"```\n(.*?)```", txt, re.DOTALL).group(1).strip().splitlines()
        n = len(code)
        leaders = {1}
        for line in code:
            ln, stmt = line.split(": ", 1)
            idx = int(ln)
            m = re.search(r"goto (\d+)$", stmt)
            if m:
                leaders.add(int(m.group(1)))
                if idx + 1 <= n:
                    leaders.add(idx + 1)
        if "How many basic blocks" in txt:
            return str(len(leaders))
        if "leader line numbers" in txt:
            return "{" + ", ".join(map(str, sorted(leaders))) + "}"

    if skill == "available_expressions":
        univ = set(x.strip() for x in re.search(r"universe \{([^}]+)\}", txt).group(1).split(","))
        body = re.search(r"```\n(.*?)```", txt, re.DOTALL).group(1).strip()
        # Sequential B1 -> B2
        if "B1:" in body and "B3:" not in body:
            stmts = re.findall(r"([a-d]) = ([a-d] [+\-*] [a-d])", body)
            avail = set()
            for lhs, expr in stmts:
                if expr in univ:
                    avail.add(expr)
                avail = {e for e in avail if lhs not in re.findall(r"[a-d]", e)}
            if "How many expressions" in txt:
                return str(len(avail))
            return "{" + ", ".join(sorted(avail)) + "}" if avail else "{}"

    if skill == "alu_design":
        m_add = re.search(r"adds A = 0x([0-9A-F]{2}) and B = 0x([0-9A-F]{2})", txt)
        if m_add:
            a, b = int(m_add.group(1), 16), int(m_add.group(2), 16)
            r = (a + b) & 0xFF
            return str(r - 256 if r >= 128 else r)
        m_min = re.search(r"operand A = (\d+) \(0x[0-9A-F]{2}\)\. What is the smallest positive", txt)
        if m_min:
            return str(128 - int(m_min.group(1)))
        m_cnt = re.search(r"operand A = (-?\d+) \(0x[0-9A-F]{2}\)\. Across all 256", txt)
        if m_cnt:
            sa = int(m_cnt.group(1))
            return str(sum(1 for sb in range(-128, 128) if not (-128 <= sa + sb <= 127)))

    raise AssertionError(f"Unhandled item in independent solver: {it['id']} ({skill})")


def test_twenty_items_independently_resolved():
    items = g.generate(0)
    # Pick 20 items spanning all 14 skills across easy, medium, and hard
    picked = [
        items[0],   # amat easy numeric
        items[3],   # amat medium numeric
        items[9],   # bankers_algorithm easy numeric (Need)
        items[12],  # bankers_algorithm medium numeric (safe seq count)
        items[18],  # b_trees easy numeric (max keys)
        items[19],  # b_trees easy mcq (min keys)
        items[27],  # bfs easy numeric (dist)
        items[28],  # bfs easy mcq (dist array)
        items[36],  # bst_delete easy numeric (inorder succ)
        items[37],  # bst_delete easy mcq (preorder)
        items[45],  # binary_heap easy numeric (insert swaps)
        items[47],  # binary_heap easy numeric (height)
        items[54],  # c_bitwise_operators easy numeric
        items[63],  # c_arithmetic_operators easy numeric
        items[72],  # byte_ordering_endianness easy numeric
        items[87],  # bipartite_matching hard numeric
        items[90],  # available_expressions easy numeric
        items[100], # basic_blocks_cfg easy mcq
        items[116], # alu_design hard numeric (overflow count)
        items[123], # c_break_continue hard numeric (nested loop)
    ]
    assert len(picked) == 20
    for it in picked:
        resolved = _resolve_independently(it)
        assert resolved == _stored_answer(it), f"{it['id']}: expected {_stored_answer(it)}, got {resolved}"
