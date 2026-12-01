from collections import Counter, deque
from fractions import Fraction as F
import itertools
import json
import math
from pathlib import Path
import re

from bank.common import band, check_item, check_spread
from bank.families.gate_numeric3 import generate as g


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
        assert re.fullmatch(r"g_gate_numeric3_\d{4}", it["id"])
        assert it["family"] == "gate_numeric3"
        assert 1 <= len(it["tests"]) <= 2
        assert all(t["skill"] in g.SKILLS for t in it["tests"])
        assert 2 <= len(it["solution"].splitlines()) <= 5


def test_deterministic_and_published_output_matches():
    items = g.generate(0)
    assert _lines(items) == _lines(g.generate(0))
    published = Path("bank/out/gate_numeric3.jsonl").read_bytes()
    assert _lines(items) == published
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
    raw_counts = Counter()
    for it in items:
        assert 4 <= it["difficulty_raw"] <= 16
        assert sum(it["difficulty_parts"].values()) == it["difficulty_raw"]
        raw_counts[it["difficulty_raw"]] += 1
        for t in it["tests"]:
            per_skill.setdefault(t["skill"], Counter())[band(it["difficulty_raw"])] += 1
    assert all(c <= len(items) * 0.4 for c in raw_counts.values())
    for skill in g.SKILLS:
        c = per_skill[skill]
        assert sum(c.values()) >= 5
        assert c["easy"] >= 2 and c["medium"] >= 2 and c["hard"] >= 2


def _stored_answer(it):
    if it["format"] == "numeric":
        return it["answer"]
    return it["options"]["ABCD".index(it["answer"])]


def _align_struct(members):
    sz_map = {"char": (1, 1), "short": (2, 2), "int": (4, 4), "long": (8, 8), "float": (4, 4), "double": (8, 8)}
    off, max_a = 0, 1
    for typ, cnt in members:
        sz, al = sz_map[typ]
        off = ((off + al - 1) // al) * al + sz * cnt
        max_a = max(max_a, al)
    return ((off + max_a - 1) // max_a) * max_a


def _resolve_independently(it):
    """Independently parse question_text and re-solve without calling generate.py helpers."""
    txt = it["question_text"]
    skill = it["tests"][0]["skill"]

    if skill == "c_data_types":
        sizes = {"char": 1, "short": 2, "int": 4, "long": 8, "float": 4, "double": 8}
        m = re.search(r"(\w+) arr\[(\d+)\];\n(\w+) x = 0;\nsize_t ans = sizeof\(arr\) \+ sizeof\(x\);", txt)
        if m:
            return str(int(m.group(2)) * sizes[m.group(1)] + sizes[m.group(3)])
        m = re.search(r"int a = (\d+), b = (\d+);\nunsigned char c = a - b;\nint ans = c;", txt)
        if m:
            return str((int(m.group(1)) - int(m.group(2))) % 256)
        m = re.search(r"unsigned short x = (\d+);\nx = x \+ (\d+);\nchar c = 1;\nint ans = x \+ \(int\)sizeof\(c \+ 1\);", txt)
        if m:
            return str(((int(m.group(1)) + int(m.group(2))) % 65536) + 4)

    if skill == "c_type_conversion":
        m = re.search(r"int a = (\d+), b = (\d+), c = (\d+), d = (\d+);\ndouble r = a / b \+ \(double\)c / d;", txt)
        if m:
            a, b, c, d = map(int, m.groups())
            ans = F(a // b) + F(c, d)
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")
        m = re.search(r"int a = (-\d+);\nunsigned int b = (\d+)u;\nint ans = \(a < b\) \? (\d+) : (\d+);", txt)
        if m:
            # Negative signed int converts to > 2^31 unsigned, so a < b is false
            return m.group(4)

    if skill == "c_string_library":
        m = re.search(r'char s\[32\] = "([^"]+)";\nstrcat\(s, "([^"]+)"\);\nprintf\("%zu\\n", strlen\(s\)\);', txt)
        if m:
            return str(len(m.group(1)) + len(m.group(2)))
        m = re.search(r'char s\[32\] = "([^"]+)";\nstrcat\(s, "([^"]+)"\);\nprintf\("%s\\n", s\);', txt)
        if m:
            return m.group(1) + m.group(2)
        m = re.search(r'char a\[\] = "([^"]+)", b\[\] = "([^"]+)", out\[32\] = "";\nint c = strcmp\(a, b\);\nif \(c < 0\) strcat\(out, "([^"]+)"\);\nelse if \(c > 0\) strcat\(out, "([^"]+)"\);', txt)
        if m:
            a, b, t_lt, t_gt = m.groups()
            return t_lt if a < b else t_gt

    if skill == "c_struct_basics":
        m = re.search(r"struct S \{\n(.*?)\n\};", txt, re.DOTALL)
        if m and "struct Inner" not in txt:
            members = []
            for line in m.group(1).strip().splitlines():
                line = line.strip().rstrip(";")
                m_arr = re.match(r"(\w+)\s+\w+\[(\d+)\]$", line)
                if m_arr:
                    members.append((m_arr.group(1), int(m_arr.group(2))))
                else:
                    typ = line.split()[0]
                    members.append((typ, 1))
            return str(_align_struct(members))

    if skill == "c_unions":
        m = re.search(r"union U \{\n(.*?)\n\};", txt, re.DOTALL)
        if m and "struct" not in txt and "arr[" not in txt:
            sz_map = {"char": (1, 1), "short": (2, 2), "int": (4, 4), "long": (8, 8), "float": (4, 4), "double": (8, 8)}
            max_sz, max_al = 0, 1
            for line in m.group(1).strip().splitlines():
                line = line.strip().rstrip(";")
                m_arr = re.match(r"(\w+)\s+\w+\[(\d+)\]$", line)
                if m_arr:
                    sz, al = sz_map[m_arr.group(1)]
                    max_sz = max(max_sz, sz * int(m_arr.group(2)))
                    max_al = max(max_al, al)
                else:
                    typ = line.split()[0]
                    sz, al = sz_map[typ]
                    max_sz = max(max_sz, sz)
                    max_al = max(max_al, al)
            return str(((max_sz + max_al - 1) // max_al) * max_al)

    if skill == "c_while_do_while":
        m = re.search(r"int x = (\d+), cnt = 0, sum = 0;\ndo \{ sum \+= x; cnt\+\+; \} while \(--x > 0\);\nint ans = sum \+ cnt;", txt)
        if m:
            x = int(m.group(1))
            s, c = 0, 0
            while True:
                s += x
                c += 1
                x -= 1
                if not (x > 0):
                    break
            return str(s + c)
        m = re.search(r"int p = 1, s = 0;\nwhile \(p < (\d+)\) \{ s \+= p; p \*= (\d+); \}", txt)
        if m:
            lim, k = int(m.group(1)), int(m.group(2))
            p, s = 1, 0
            while p < lim:
                s += p
                p *= k
            return str(s)

    if skill == "c_relational_logical_operators":
        m = re.search(r"int a = (\d+), b = (\d+), c = (\d+);\nint ans = \(a > b > c\);", txt)
        if m:
            a, b, c = map(int, m.groups())
            return str(int(int(a > b) > c))
        m = re.search(r"int x = (\d+), y = (\d+), z = (\d+);\nint r = x \|\| \+\+y && \+\+z;", txt)
        if m:
            x, y, z = map(int, m.groups())
            r = 1 if x != 0 else 0
            return str(r * 100 + y * 10 + z)

    if skill == "case_analysis":
        m = re.search(r"array of `n = (\d+)` distinct elements from index 0.*average-case", txt)
        if m:
            n = int(m.group(1))
            return str((n + 1) // 2)
        m = re.search(r"array of `n = (\d+)` distinct elements\. The target is present with probability `([0-9./]+)` .* absent with probability `([0-9./]+)`", txt)
        if m:
            n = int(m.group(1))
            p = F(m.group(2))
            q = F(m.group(3))
            ans = p * F(n + 1, 2) + q * n
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")

    if skill == "comparison_sort_lower_bound":
        m = re.search(r"ceil\(log2\((?:n!|(\d+)!)\)\).*?n = (\d+)", txt)
        if m:
            n = int(m.group(2))
            return str(math.ceil(math.log2(math.factorial(n))))
        m = re.search(r"ceil\(log2\((\d+)!\)\) for sorting `n = (\d+)`", txt)
        if m:
            n = int(m.group(2))
            return str(math.ceil(math.log2(math.factorial(n))))

    if skill == "connectives_truth_tables":
        m = re.search(r"over propositions `p, q` for the formula `\$([^$]+)\$`", txt)
        if m:
            expr = m.group(1)
            expr_py = (expr.replace(r"\leftrightarrow", " == ")
                           .replace(r"\land", " and ")
                           .replace(r"\lor", " or ")
                           .replace(r"\oplus", " != ")
                           .replace(r"\neg", " not "))
            # Handle simple binary \to only when no nested \to in level 0
            if r"\to" not in expr_py:
                cnt = sum(1 for p, q in itertools.product((False, True), repeat=2)
                          if eval(expr_py, {"__builtins__": {}}, {"p": p, "q": q}))
                return str(cnt)

    if skill == "cyclic_groups":
        m = re.search(r"\(Z_\{(\d+)\}, \+_\{(\d+)\}\)`?, what is the order of element `(\d+)`", txt)
        if m:
            n, a = int(m.group(1)), int(m.group(3))
            return str(n // math.gcd(a, n))
        m = re.search(r"How many generators does the (?:additive )?cyclic group `\(Z_\{(\d+)\}, \+_\{(\d+)\}\)` have", txt)
        if m:
            n = int(m.group(1))
            return str(sum(1 for x in range(n) if math.gcd(x, n) == 1))

    if skill == "deque":
        ops = re.findall(r"`(push_front|push_back|pop_front|pop_back)\((\d*)\)`", txt)
        dq = deque()
        for op, arg in ops:
            if op == "push_front":
                dq.appendleft(int(arg))
            elif op == "push_back":
                dq.append(int(arg))
            elif op == "pop_front":
                dq.popleft()
            else:
                dq.pop()
        if "final contents of the deque" in txt:
            return str(list(dq))
        if "sum(i * d_i" in txt:
            return str(sum((i + 1) * x for i, x in enumerate(dq)))

    if skill == "dma":
        m = re.search(r"transfers data at `(\d+) MB/s`.*moves a `(\d+)`-byte word.*in `(\d+) ns`", txt)
        if m:
            r_mb, w, t_ns = map(int, m.groups())
            ans = F(r_mb * 10**6, w) * F(t_ns, 10**9) * 100
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")
        m = re.search(r"buffers a `\d+ KB` \(`\d+`-byte\) block from a device at `(\d+) MB/s`.*burst at `(\d+) MB/s`", txt)
        if m:
            r_dev, r_bus = map(int, m.groups())
            ans = F(100 * r_dev, r_dev + r_bus)
            return str(ans.numerator) if ans.denominator == 1 else f"{float(ans):.2f}".rstrip("0").rstrip(".")

    if skill == "diagonalization":
        m = re.search(r"largest eigenvalue of \$A = \\begin\{pmatrix\}([^$]+)\\end\{pmatrix\}\$", txt)
        if m:
            rows = [[int(x) for x in r.split(" & ")] for r in m.group(1).split(r" \\ ")]
            tr = rows[0][0] + rows[1][1]
            dt = rows[0][0] * rows[1][1] - rows[0][1] * rows[1][0]
            r = math.isqrt(tr * tr - 4 * dt)
            return str((tr + r) // 2)
        m = re.search(r"A = \\begin\{pmatrix\}([^$]+)\\end\{pmatrix\}\$.*?entry in row (\d+), column (\d+) of \$A\^(\d+)\$", txt)
        if m:
            rows = [[F(int(x)) for x in r.split(" & ")] for r in m.group(1).split(r" \\ ")]
            ri, ci, k = int(m.group(2)) - 1, int(m.group(3)) - 1, int(m.group(4))
            cur = [[F(1 if a == b else 0) for b in range(2)] for a in range(2)]
            for _ in range(k):
                cur = [[sum(cur[a][t] * rows[t][b] for t in range(2)) for b in range(2)] for a in range(2)]
            return str(int(cur[ri][ci]))

    raise AssertionError(f"Unhandled item in independent solver: {it['id']} ({skill})")


def test_twenty_items_independently_resolved():
    items = g.generate(0)
    # 22 items spanning all 14 skills across easy, medium, and hard (both numeric and MCQ)
    picked = [
        items[0],    # c_data_types easy numeric
        items[3],    # c_data_types medium numeric
        items[6],    # c_data_types hard numeric
        items[9],    # c_type_conversion easy numeric
        items[13],   # c_type_conversion medium mcq
        items[18],   # c_string_library easy numeric
        items[19],   # c_string_library easy mcq
        items[22],   # c_string_library medium mcq
        items[27],   # c_struct_basics easy numeric
        items[28],   # c_struct_basics easy mcq
        items[36],   # c_unions easy numeric
        items[37],   # c_unions easy mcq
        items[48],   # c_while_do_while medium numeric
        items[50],   # c_while_do_while medium numeric
        items[55],   # c_relational_logical_operators easy mcq
        items[58],   # c_relational_logical_operators medium mcq
        items[63],   # case_analysis easy numeric
        items[66],   # case_analysis medium numeric
        items[72],   # comparison_sort_lower_bound easy numeric
        items[78],   # comparison_sort_lower_bound hard numeric
        items[81],   # connectives_truth_tables easy numeric
        items[90],   # cyclic_groups easy numeric
        items[91],   # cyclic_groups easy mcq
        items[99],   # deque easy numeric
        items[100],  # deque easy mcq
        items[108],  # dma easy numeric
        items[110],  # dma easy numeric (burst)
        items[117],  # diagonalization easy numeric
        items[120],  # diagonalization medium numeric
    ]
    assert len(picked) >= 20
    for it in picked:
        resolved = _resolve_independently(it)
        assert resolved == _stored_answer(it), f"{it['id']}: expected {_stored_answer(it)}, got {resolved}"
