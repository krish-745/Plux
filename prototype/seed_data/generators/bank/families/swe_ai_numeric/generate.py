"""Software and AI engineering numeric questions (graph cs; skills in seed_data/kg/cs and common).

Code writes every stem and computes every key. Each key comes from a first method and is checked by a second, different
method: sqlite3 against plain Python (SQL), an iterative loop against a recursion or closed form, a bottom-up merge against
a top-down one, a loop count against a closed-form count, a counter against the formula, a float computation against an
exact fraction. Irrational values are rounded to 3 decimal places in both methods before comparing. An item whose two
methods disagree is retried with a new salt and never shipped. Difficulty follows REPORT.md.
"""
import bisect
import math
import random
import sqlite3
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "swe_ai_numeric"
SKILLS = ("sql_select_where", "sql_joins", "sql_aggregation", "sql_subqueries", "recursion_vs_iteration",
          "merge_sort", "quick_sort", "x_big_o", "x_hashmap_hashset", "classification_metrics",
          "ds_model_evaluation", "regression_metrics", "sigmoid_log_loss", "logistic_regression_intro",
          "regularization_l1_l2", "linear_regression_gradient_descent", "ds_decision_trees",
          "attention_in_generative_models")
PART_NAMES = ("concepts", "length", "insight", "calculation")
PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}  # concepts, length, insight by level (easy, medium, hard)


# ---------- helpers ----------

def fmt(v):
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    if 1000 % v.denominator == 0:
        s = f"{abs(v.numerator) * (1000 // v.denominator) / 1000:.3f}".rstrip("0").rstrip(".")
        return ("-" if v < 0 else "") + s
    return f"{v.numerator}/{v.denominator}"


def dec(x, nd=3):
    """Round a float to nd decimals and return it as an exact fraction of that decimal."""
    return F(str(round(float(x), nd)))


def tofrac(v):
    return dec(v) if isinstance(v, float) else F(v)


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def run_sql(setup, query):
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(setup)
        row = con.execute(query).fetchone()
    finally:
        con.close()
    if row is None or row[0] is None:
        raise ValueError("query returned NULL")
    return row[0]


def _ask(query):
    """Aggregate queries return a value, not rows; only plain selects are asked for rows."""
    if any(k in query for k in ("COUNT(", "SUM(", "MAX(", "AVG(")):
        return "What value does this query return?"
    return "How many rows does this query return?"


def _sig(z):
    return 1 / (1 + math.exp(-z))


def _sig2(z):  # same sigmoid through tanh, for the second method
    return 0.5 * (1 + math.tanh(z / 2))


# ---------- templates: each returns dict(stem, value, check, solution, mistakes, checked_by[, opts]) ----------

def t_sql_select_where(level, variant, rng):
    n = 4 + level
    rows = [(i + 1, rng.randint(1, 9), rng.randint(1, 9)) for i in range(n)]
    setup = ("CREATE TABLE items (id INTEGER, qty INTEGER, price INTEGER);"
             + "".join(f"INSERT INTO items VALUES ({a}, {b}, {c});" for a, b, c in rows))
    table = md_table(["id", "qty", "price"], rows)
    if level == 0:
        t = rng.randint(3, 6)
        query = f"SELECT COUNT(*) FROM items WHERE qty > {t};"
        value = run_sql(setup, query)
        check = sum(1 for _, q, _ in rows if q > t)
        mistakes = [(n, "counted every row"), (sum(1 for _, q, _ in rows if q >= t), "used >= instead of >"),
                    (sum(1 for _, _, p in rows if p > t), "filtered on price instead of qty")]
        note = f"Filter on qty above {t} and count the rows."
    elif level == 1:
        p0, q0 = rng.randint(2, 6), rng.randint(5, 9)
        query = f"SELECT SUM(qty) FROM items WHERE price >= {p0} AND qty < {q0};"
        value = run_sql(setup, query)
        check = sum(q for _, q, p in rows if p >= p0 and q < q0)
        mistakes = [(sum(q for _, q, p in rows if p >= p0), "dropped the qty condition"),
                    (sum(q for _, q, p in rows if p > p0 and q < q0), "used > instead of >="),
                    (sum(p for _, q, p in rows if p >= p0 and q < q0), "summed price instead of qty")]
        note = "Both conditions must hold, and the sum is over qty."
    else:
        a, b, c = rng.randint(2, 6), rng.randint(2, 8), rng.randint(1, 9)
        query = f"SELECT COUNT(*) FROM items WHERE (qty > {a} OR price < {b}) AND NOT qty = {c};"
        value = run_sql(setup, query)
        check = sum(1 for _, q, p in rows if (q > a or p < b) and q != c)
        mistakes = [(sum(1 for _, q, p in rows if q > a or p < b), "dropped the NOT condition"),
                    (sum(1 for _, q, p in rows if q > a and p < b and q != c), "used AND instead of OR"),
                    (n, "counted every row")]
        note = "Apply the OR inside the parentheses first, then the NOT."
    stem = (f"Table items holds these rows. {note}\n\n{table}\n\n{_ask(query)}\n\n```sql\n{query}\n```")
    return dict(stem=stem, value=value, check=check, mistakes=mistakes, checked_by="sqlite3 and a plain Python filter",
                solution="Run the WHERE filter on the rows. Count or sum the rows that pass, in plain Python as a check.")


def t_sql_joins(level, variant, rng):
    cities = ["Oslo", "Lima", "Quito"]
    custs = [(i + 1, rng.choice(cities)) for i in range(4 + level)]
    orders = [(k + 1, rng.randint(1, len(custs) + 1), rng.randint(1, 9)) for k in range(5 + level)]
    setup = ("CREATE TABLE customers (cid INTEGER, city TEXT); CREATE TABLE orders (oid INTEGER, cid INTEGER, amt INTEGER);"
             + "".join(f"INSERT INTO customers VALUES ({c}, '{t}');" for c, t in custs)
             + "".join(f"INSERT INTO orders VALUES ({o}, {c}, {a});" for o, c, a in orders))
    city = rng.choice(cities)
    ctab = md_table(["cid", "city"], custs)
    otab = md_table(["oid", "cid", "amt"], orders)
    if level == 0:
        query = f"SELECT COUNT(*) FROM customers c JOIN orders o ON c.cid = o.cid WHERE c.city = '{city}';"
        value = run_sql(setup, query)
        check = sum(1 for _, oc, _ in orders for cid, cc in custs if cid == oc and cc == city)
        mistakes = [(sum(1 for _, cc in custs if cc == city), "counted customers, not joined rows"),
                    (len(orders), "counted every order"),
                    (sum(1 for _, oc, _ in orders if oc <= len(custs)), "counted orders with a valid cid only")]
        question = _ask(query)
        stem_tail = f"```sql\n{query}\n```"
    elif level == 1:
        query = f"SELECT SUM(o.amt) FROM customers c JOIN orders o ON c.cid = o.cid WHERE c.city = '{city}';"
        value = run_sql(setup, query)
        check = sum(a for _, oc, a in orders for cid, cc in custs if cid == oc and cc == city)
        mistakes = [(sum(a for _, _, a in orders), "dropped the city filter"),
                    (sum(oc for _, oc, _ in orders), "summed cid instead of amt"),
                    (sum(a for _, oc, a in orders if oc <= len(custs)), "kept orders with an unknown cid")]
        question = "What value does this query return?"
        stem_tail = f"```sql\n{query}\n```"
    else:
        query = ("SELECT COUNT(*) FROM customers c LEFT JOIN orders o ON c.cid = o.cid WHERE o.oid IS NULL;")
        value = run_sql(setup, query)
        check = sum(1 for cid, _ in custs if not any(oc == cid for _, oc, _ in orders))
        mistakes = [(len(custs), "counted every customer"),
                    (sum(1 for cid, _ in custs if any(oc == cid for _, oc, _ in orders)), "counted customers with orders"),
                    (sum(1 for _, oc, _ in orders if oc > len(custs)), "counted orders with an unknown cid")]
        question = "What value does this query return?"
        stem_tail = f"```sql\n{query}\n```"
    stem = (f"Table customers:\n\n{ctab}\n\nTable orders:\n\n{otab}\n\n{question}\n\n{stem_tail}")
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="sqlite3 and a nested-loop join in Python",
                solution="Join on cid, keep the rows that pass the filter, then count or sum them. Check the nested loop agrees.")


def t_sql_aggregation(level, variant, rng):
    regions = ["east", "west", "north", "south"]
    rows = [(rng.choice(regions), rng.randint(1, 9)) for _ in range(5 + level)]
    setup = ("CREATE TABLE sales (region TEXT, amt INTEGER);"
             + "".join(f"INSERT INTO sales VALUES ('{r}', {a});" for r, a in rows))
    table = md_table(["region", "amt"], rows)
    sums = {r: sum(a for rr, a in rows if rr == r) for r in set(x for x, _ in rows)}
    if level == 0:
        query = "SELECT COUNT(*) FROM (SELECT region FROM sales GROUP BY region);"
        value = run_sql(setup, query)
        check = len(sums)
        mistakes = [(len(rows), "counted rows, not groups"), (len(regions), "counted every possible region"),
                    (len(sums) + 1, "off by one")]
        note = "Count the distinct groups formed by GROUP BY region."
    elif level == 1:
        query = "SELECT MAX(t) FROM (SELECT region, SUM(amt) AS t FROM sales GROUP BY region);"
        value = run_sql(setup, query)
        check = max(sums.values())
        mistakes = [(sum(sums.values()), "summed all groups"), (min(sums.values()), "took the smallest group sum"),
                    (sum(a for _, a in rows) // len(sums), "used the mean group total")]
        note = "Sum the amounts within each region first, then take the largest total."
    else:
        k = rng.randint(3, 6)
        query = f"SELECT COUNT(*) FROM (SELECT region FROM sales GROUP BY region HAVING AVG(amt) > {k});"
        value = run_sql(setup, query)
        check = sum(1 for r in sums if F(sums[r], sum(1 for rr, _ in rows if rr == r)) > k)
        mistakes = [(len(sums), "counted every group"),
                    (sum(1 for r in sums if sums[r] > k), "compared the sum, not the average"),
                    (sum(1 for _, a in rows if a > k), "counted rows above the threshold")]
        note = "Keep the groups whose average amount is above the threshold, then count them."
    stem = f"Table sales holds these rows. {note}\n\n{table}\n\n{_ask(query)}\n\n```sql\n{query}\n```"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="sqlite3 and a dictionary grouping in Python",
                solution="Group the rows by region, compute the group value, then apply the outer step. Check with a dictionary.")


def t_sql_subqueries(level, variant, rng):
    depts = ["eng", "ops", "sales"]
    emps = [(f"e{i + 1}", rng.choice(depts), rng.randint(4, 9) * 10) for i in range(5 + level)]
    setup = ("CREATE TABLE emp (name TEXT, dept TEXT, salary INTEGER);"
             + "".join(f"INSERT INTO emp VALUES ('{a}', '{d}', {s});" for a, d, s in emps))
    table = md_table(["name", "dept", "salary"], emps)
    if level == 0:
        query = "SELECT COUNT(*) FROM emp WHERE salary > (SELECT AVG(salary) FROM emp);"
        value = run_sql(setup, query)
        avg = F(sum(s for _, _, s in emps), len(emps))
        check = sum(1 for _, _, s in emps if s > avg)
        mistakes = [(len(emps), "counted every employee"), (sum(1 for _, _, s in emps if s >= avg), "used >= instead of >"),
                    (sum(1 for _, _, s in emps if s > min(x for _, _, x in emps)), "compared with the minimum salary")]
        note = "The inner query is the average salary over all rows."
    elif level == 1:
        query = ("SELECT MAX(salary) FROM emp WHERE dept IN "
                 "(SELECT dept FROM emp GROUP BY dept HAVING COUNT(*) >= 2);")
        big = [d for d in depts if sum(1 for _, dd, _ in emps if dd == d) >= 2]
        if not big:
            raise ValueError("no department with two employees")
        value = run_sql(setup, query)
        check = max(s for _, d, s in emps if d in big)
        mistakes = [(max(s for _, _, s in emps), "dropped the department filter"),
                    (min(s for _, d, s in emps if d in big), "took the smallest salary"),
                    (sorted(s for _, d, s in emps)[-2], "returned the second-highest salary")]
        note = "Keep departments that have at least two employees, then take the largest salary."
    else:
        query = ("SELECT COUNT(*) FROM emp e WHERE e.salary = "
                 "(SELECT MAX(e2.salary) FROM emp e2 WHERE e2.dept = e.dept);")
        value = run_sql(setup, query)
        check = sum(1 for _, d, s in emps if s == max(x for _, dd, x in emps if dd == d))
        mistakes = [(len(set(d for _, d, _ in emps)), "counted departments"),
                    (sum(1 for _, _, s in emps if s == max(x for _, _, x in emps)), "compared with the overall maximum"),
                    (sum(1 for _, d, s in emps if s < max(x for _, dd, x in emps if dd == d)), "counted non-maximum rows")]
        note = "The correlated subquery finds the top salary inside each row's department."
    stem = f"Table emp holds these rows. {note}\n\n{table}\n\n{_ask(query)}\n\n```sql\n{query}\n```"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="sqlite3 and a plain Python subquery",
                solution="Evaluate the inner subquery first, then count or pick the rows that meet it. Check with Python loops.")


def t_recursion_vs_iteration(level, variant, rng):
    if level == 0:
        k = rng.randint(3, 7)
        code = "def f(n):\n    return 1 if n == 0 else 2 * f(n - 1) + 1"

        def f(m):
            return 1 if m == 0 else 2 * f(m - 1) + 1
        value = f(k)
        v = 1
        for _ in range(k):  # iterative version of the same recurrence
            v = 2 * v + 1
        check = v
        stem = f"A recursive function is defined as\n\n```python\n{code}\n```\n\nWhat value does f({k}) return?"
        mistakes = [(2 ** k, "dropped the +1 at each level"), (k + 1, "counted the calls, not the value"),
                    (2 * k + 1, "added instead of doubling")]
    elif level == 1:
        k = rng.randint(4, 8)
        code = "def fib(n):\n    return n if n < 2 else fib(n - 1) + fib(n - 2)"
        counter = [0]

        def fib(m):
            counter[0] += 1
            return m if m < 2 else fib(m - 1) + fib(m - 2)
        fib(k)
        value = counter[0]
        a, b = 0, 1
        for _ in range(k + 1):  # a is fib(k + 1); the call count is 2 fib(k + 1) - 1
            a, b = b, a + b
        check = 2 * a - 1
        x, y = 0, 1
        for _ in range(k):
            x, y = y, x + y
        fk = x
        stem = (f"The naive recursive Fibonacci below counts from 0.\n\n```python\n{code}\n```\n\n"
                f"Counting the first call, how many calls are made when fib({k}) runs?")
        mistakes = [(fk, "returned fib(n), not the call count"), (2 * a, "forgot the minus one"),
                    (k, "counted the depth of the recursion")]
    else:
        k = rng.randint(20, 200)
        code = "def steps(n):\n    count = 0\n    while n > 1:\n        n = n // 2\n        count += 1\n    return count"

        def steps(m):
            c = 0
            while m > 1:
                m //= 2
                c += 1
            return c
        value = steps(k)
        check = k.bit_length() - 1
        stem = f"An iterative function is defined as\n\n```python\n{code}\n```\n\nWhat value does steps({k}) return?"
        mistakes = [(k // 2, "returned the halved value"), (k.bit_length(), "counted bits, not halvings"),
                    (k // 4, "divided by four each time")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="direct execution and a closed form or bit count",
                solution="Trace the recursion or loop for the given input. Check it against the closed form in the second method.")


def _merge_count(a):
    """Top-down merge sort; returns (sorted list, comparisons)."""
    if len(a) <= 1:
        return list(a), 0
    m = len(a) // 2
    left, cl = _merge_count(a[:m])
    right, cr = _merge_count(a[m:])
    out, i, j, c = [], 0, 0, 0
    while i < len(left) and j < len(right):
        c += 1
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out += left[i:] + right[j:]
    return out, cl + cr + c


def _bottom_up_count(a):
    """Bottom-up merge sort over runs of width 1, 2, 4, ...; returns (sorted list, comparisons)."""
    a = list(a)
    n, width, total = len(a), 1, 0
    while width < n:
        nxt = []
        for s in range(0, n, 2 * width):
            left, right = a[s:s + width], a[s + width:s + 2 * width]
            out, i, j = [], 0, 0
            while i < len(left) and j < len(right):
                total += 1
                if left[i] <= right[j]:
                    out.append(left[i])
                    i += 1
                else:
                    out.append(right[j])
                    j += 1
            nxt += out + left[i:] + right[j:]
        a = nxt
        width *= 2
    return a, total


def t_merge_sort(level, variant, rng):
    n = 4 if level == 0 else 8
    arr = rng.sample(range(1, 30), n)
    value = _merge_count(arr)[1]
    check = _bottom_up_count(arr)[1]
    stem = (f"A top-down merge sort splits the list at its middle, sorts each half, then merges the halves. "
            f"Each merge step makes one comparison while both halves still have items. "
            f"Sort the list {arr} and count the comparisons made in total.")
    mistakes = [(n - 1, "counted the merged elements, not the comparisons"),
                (2 * (n - 1), "counted each comparison twice"),
                (n * (n.bit_length() - 1), "used n log n as the count")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="top-down recursion and bottom-up iteration",
                solution="Each merge counts one comparison per step until one half is empty. Sum the counts over all merges.")


def t_quick_sort(level, variant, rng):
    n = 5 + level
    arr = rng.sample(range(1, 40), n)
    pivot = arr[-1]
    a, i = list(arr), -1
    for j in range(n - 1):  # Lomuto partition, last element as pivot
        if a[j] < pivot:
            i += 1
            a[i], a[j] = a[j], a[i]
    p = i + 1
    a[p], a[n - 1] = a[n - 1], a[p]
    if level < 2:
        value = p
        check = sum(1 for x in arr[:-1] if x < pivot)  # rank of the pivot among the others
        stem = (f"Quicksort partitions the list {arr} with the Lomuto scheme. The last element is the pivot. "
                f"Indices are 0 based. After the first partition, which index does the pivot occupy?")
        mistakes = [(n - 1, "used the last index"), (n // 2, "used the middle index"), (pivot, "returned the pivot value")]
    else:
        value = a[0]
        check = next((x for x in arr[:-1] if x < pivot), pivot)  # first element smaller than the pivot, else the pivot
        stem = (f"Quicksort partitions the list {arr} with the Lomuto scheme. The last element is the pivot. "
                f"Indices are 0 based. After the first partition, what value sits at index 0?")
        mistakes = [(arr[0], "kept the first element in place"), (min(arr), "took the minimum of the list"),
                    (pivot, "took the pivot")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="Lomuto simulation and the rank rule for the pivot",
                solution="Scan left to right, moving each smaller element to the front of the unsorted region. The pivot then goes after them.")


def _count_nest(kind, n, c):
    count = 0
    if kind == 1:
        for _ in range(n):
            for _ in range(c):
                count += 1
    elif kind == 2:
        for i in range(n):
            for _ in range(i + c):
                count += 1
    else:
        for i in range(n):
            for _ in range(i + c):
                for _ in range(n):
                    count += 1
    return count


def _closed(kind, n, c):
    if kind == 1:
        return c * n
    if kind == 2:
        return n * (n - 1) // 2 + c * n
    return n * (n * (n - 1) // 2 + c * n)


def _tb(k):
    return "O(n)" if k == 1 else f"O(n^{k})"


def t_x_big_o(level, variant, rng):
    kind, c = level + 1, rng.randint(2, 5)
    value = round(math.log2(_count_nest(kind, 64, c) / _count_nest(kind, 32, c)))  # loops counted at n = 32, 64
    check = round(math.log2(_closed(kind, 256, c) / _closed(kind, 128, c)))  # closed form at n = 128, 256
    code = {1: f"for i in range(n):\n    for j in range({c}):\n        work()",
            2: f"for i in range(n):\n    for j in range(i + {c}):\n        work()",
            3: f"for i in range(n):\n    for j in range(i + {c}):\n        for k in range(n):\n            work()"}[kind]
    k = value
    opts = None
    if variant == 1:
        wrong = [(_tb(k + 1), "one power too high"), ("O(n log n)", "a log factor, not a power"),
                 (_tb(k + 2) if k == 1 else _tb(k - 1), "two powers too high" if k == 1 else "one power too low")]
        opts = [(_tb(k), "")] + wrong
        question = "Which is the tight bound on the running time?"
    else:
        question = "What is the exponent k in the tight bound O(n^k) on the running time?"
    stem = f"Consider this loop nest, where work() takes constant time:\n\n```python\n{code}\n```\n\n{question}"
    return dict(stem=stem, value=k, check=check, mistakes=[], opts=opts,
                checked_by="loop count at two sizes and a closed-form count at two larger sizes",
                solution="Count the inner iterations as a polynomial in n. Its leading power gives the tight bound.")


def t_x_hashmap_hashset(level, variant, rng):
    keys = [1, 2, 3, 4, 5]
    if level == 0:
        ops = [(rng.choice(["add", "add", "remove"]), rng.choice(keys)) for _ in range(6)]
        s, L = set(), []
        for op, k in ops:
            if op == "add":
                s.add(k)
                if k not in L:
                    L.append(k)
            else:
                s.discard(k)
                L = [x for x in L if x != k]
        value, check = len(s), len(L)
        text = ", ".join(f"{op}({k})" for op, k in ops)
        stem = f"Start with an empty hash set. Apply these operations in order: {text}. What is the size of the set at the end?"
        mistakes = [(len(ops), "counted every operation"),
                    (len({k for op, k in ops if op == "add"}), "counted distinct keys added, ignoring removals"),
                    (sum(1 for op, _ in ops if op == "add"), "counted add operations")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="built-in set and a list with linear membership",
                    solution="Track membership after each operation. Removing a missing key changes nothing.")
    ops = [(rng.choice(["put", "put", "del"]), rng.choice(keys), rng.randint(1, 9)) for _ in range(7)]
    d = {}
    pairs = []
    for op, k, v in ops:
        if op == "put":
            d[k] = v
            pairs = [(a, b) for a, b in pairs if a != k] + [(k, v)]
        else:
            d.pop(k, None)
            pairs = [(a, b) for a, b in pairs if a != k]
    text = ", ".join(f"put({k}, {v})" if op == "put" else f"del({k})" for op, k, v in ops)
    intro = ("Start with an empty hash map. put(k, v) sets the value of key k, overwriting any old value. "
             "del(k) removes key k if it is present.")
    if level == 1:
        value, check = len(d), len(pairs)
        question = "How many entries does the map hold at the end?"
        mistakes = [(sum(1 for op, _, _ in ops if op == "put"), "counted put operations"),
                    (len({k for _, k, _ in ops}), "counted distinct keys ever used"),
                    (len(ops), "counted every operation")]
    else:
        value, check = sum(d.values()), sum(b for _, b in pairs)
        question = "What is the sum of the values stored in the map at the end?"
        mistakes = [(sum(v for op, _, v in ops if op == "put"), "summed every value ever put"),
                    (sum(d.keys()), "summed the keys instead of the values"),
                    (len(d), "counted entries instead of summing values")]
    stem = f"{intro} Apply these operations in order: {text}. {question}"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="built-in dict and an association list",
                solution="Overwrites replace the old value. Deletes drop the key only when present. Read the final state.")


def t_classification_metrics(level, variant, rng):
    tp, fp, fn, tn = rng.randint(3, 12), rng.randint(1, 8), rng.randint(1, 8), rng.randint(3, 12)
    n = tp + fp + fn + tn
    pairs = [(1, 1)] * tp + [(0, 1)] * fp + [(1, 0)] * fn + [(0, 0)] * tn  # (truth, prediction)
    intro = (f"A binary classifier is scored on {n} examples, with class 1 as positive. "
             f"Its confusion counts are: true positives {tp}, false positives {fp}, false negatives {fn}, "
             f"true negatives {tn}.")
    if level == 0:
        value = F(tp + tn, n)
        check = F(sum(1 for y, p in pairs if y == p), n)
        question = "What is the accuracy?"
        mistakes = [(F(tp, n), "left out the true negatives"), (F(tn, n), "used true negatives only"),
                    (F(tp, tp + fp), "reported precision")]
    elif level == 1:
        value = F(tp, tp + fp)
        predicted_pos = sum(1 for _, p in pairs if p == 1)
        check = F(sum(1 for y, p in pairs if y == 1 and p == 1), predicted_pos)
        question = "What is the precision?"
        mistakes = [(F(tp, tp + fn), "used recall"), (F(tp, n), "divided by all examples"),
                    (F(tn, tn + fn), "used negative predictive value")]
    else:
        P, R = F(tp, tp + fp), F(tp, tp + fn)
        value = 2 * P * R / (P + R)
        pp = sum(1 for _, p in pairs if p == 1)
        ap = sum(1 for y, _ in pairs if y == 1)
        tpc = sum(1 for y, p in pairs if y == 1 and p == 1)
        Pc, Rc = F(tpc, pp), F(tpc, ap)
        check = 2 * Pc * Rc / (Pc + Rc)
        question = "What is the F1 score?"
        mistakes = [((P + R) / 2, "averaged precision and recall"), (F(2 * tp, 2 * tp + fp), "left out false negatives"),
                    (F(tp, tp + fp + fn), "used the Jaccard form")]
    stem = f"{intro} {question}"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="formula on the counts and a count over (truth, prediction) pairs",
                solution="Read precision, recall and accuracy from the four counts. F1 combines precision and recall.")


def t_ds_model_evaluation(level, variant, rng):
    n = 6 + 2 * level
    y = [rng.randint(0, 1) for _ in range(n)]
    p = [rng.randint(0, 1) for _ in range(n)]
    stem_head = (f"A model predicts a label for each of {n} records. Class 1 is positive.\n\n"
                 f"True labels:  {y}\nPredictions: {p}")
    c = {}
    for a, b in zip(y, p):
        c[(a, b)] = c.get((a, b), 0) + 1
    tp, fp, fn, tn = c.get((1, 1), 0), c.get((0, 1), 0), c.get((1, 0), 0), c.get((0, 0), 0)
    tp_loop = sum(1 for a, b in zip(y, p) if a == 1 and b == 1)  # first method: loop over records
    fp_loop = sum(1 for a, b in zip(y, p) if a == 0 and b == 1)
    if level == 0:
        value = F(tp_loop + sum(1 for a, b in zip(y, p) if a == 0 and b == 0), n)
        check = F(tn + tp, n)
        question = "What is the accuracy?"
        mistakes = [(F(tp, n), "counted only true positives"), (F(sum(p), n), "measured the positive rate of predictions"),
                    (F(sum(1 for a, b in zip(y, p) if a != b), n), "reported the error rate")]
    elif level == 1:
        if tp_loop + fp_loop == 0:
            raise ValueError("no positive predictions")
        value = F(tp_loop, tp_loop + fp_loop)
        check = F(tp, tp + fp)
        question = "What is the precision?"
        mistakes = [(F(tp, sum(y)), "used recall"), (F(tp, n), "divided by all records"),
                    (F(fp_loop, tp_loop + fp_loop), "reported the false discovery rate")]
    else:
        if 2 * tp + fp + fn == 0:
            raise ValueError("no positives at all")
        value = F(2 * tp_loop, 2 * tp_loop + fp_loop + sum(1 for a, b in zip(y, p) if a == 1 and b == 0))
        check = F(2 * tp, 2 * tp + fp + fn)
        question = "What is the F1 score for the positive class?"
        mistakes = [(F(tp_loop, tp_loop + fp_loop + sum(1 for a, b in zip(y, p) if a == 1 and b == 0)), "used the Jaccard form"),
                    (F(2 * tp_loop, 2 * tp_loop + fp_loop), "left out false negatives"),
                    (F(sum(y), n), "reported the positive base rate")]
    stem = f"{stem_head}\n\n{question}"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="loop over records and a counter over (truth, prediction) pairs",
                solution="Count the four outcomes for each record. Build the metric from those counts.")


def t_regression_metrics(level, variant, rng):
    n = 5
    ys = [rng.randint(2, 9) for _ in range(n)]
    ps = [y + rng.randint(-3, 3) for y in ys]
    res = [y - p for y, p in zip(ys, ps)]
    stem_head = f"A regression model predicts five values. True values: {ys}. Predictions: {ps}."
    if level == 0:
        value = F(sum(r * r for r in res), n)
        check = F(sum(y * y - 2 * y * p + p * p for y, p in zip(ys, ps)), n)
        question = "What is the mean squared error?"
        mistakes = [(F(sum(abs(r) for r in res), n), "reported the mean absolute error"),
                    (F(sum(r * r for r in res)), "left out the division by n"),
                    (F(sum(res), n), "reported the mean signed error")]
    elif level == 1:
        value = F(sum(abs(r) for r in res), n)
        check = F(2 * sum(max(r, 0) for r in res) - sum(res), n)
        question = "What is the mean absolute error?"
        mistakes = [(F(sum(r * r for r in res), n), "reported the MSE"),
                    (F(sum(res), n), "kept the signs"),
                    (F(sum(abs(r) for r in res)), "left out the division by n")]
    else:
        mean = F(sum(ys), n)
        sst = sum((y - mean) ** 2 for y in ys)
        if sst == 0:
            raise ValueError("constant targets")
        sse = sum(r * r for r in res)
        value = 1 - F(sse) / sst
        var = F(sum(y * y for y in ys), n) - mean * mean
        check = 1 - F(sum(y * y - 2 * y * p + p * p for y, p in zip(ys, ps)), n) / var
        question = "What is the R-squared score?"
        mistakes = [(F(sse) / sst, "reported the unexplained share without subtracting from one"),
                    (1 - F(sse, sum(ys)), "divided by the sum of values"),
                    (1 - F(sse, n), "subtracted the MSE from one")]
    stem = f"{stem_head} {question}"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="direct sums and the expanded square identity",
                solution="Compute each residual, then the metric as defined. R-squared compares the residual sum with the spread of the targets.")


def t_sigmoid_log_loss(level, variant, rng):
    if level == 0:
        z = rng.randint(-3, 3)
        value = dec(_sig(z))
        check = dec(_sig2(z))
        stem = f"A logistic model produces the linear score z = {z}. What is the predicted probability sigma(z), where sigma(z) = 1/(1 + exp(-z))?"
        mistakes = [(dec(1 - _sig(z)), "returned the complement"), (dec(math.tanh(z)), "used tanh instead of the sigmoid"),
                    (dec(_sig(2 * z)), "doubled the score")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="logistic formula and the tanh identity",
                    solution="The sigmoid maps any score into (0, 1) with sigma(0) = 1/2.")
    m = 3 if level == 1 else 4
    zs = [rng.randint(-2, 2) for _ in range(m)]
    ys = [rng.randint(0, 1) for _ in range(m)]
    loss1 = sum(-(y * math.log(_sig(z)) + (1 - y) * math.log(1 - _sig(z))) for z, y in zip(zs, ys))
    loss2 = sum(math.log1p(math.exp(-z)) if y == 1 else math.log1p(math.exp(z)) for z, y in zip(zs, ys))
    agg = "average" if level == 1 else "total"
    if level == 1:
        loss1, loss2 = loss1 / m, loss2 / m
    value, check = dec(loss1), dec(loss2)
    stem = (f"{m} examples have scores {zs} and true labels {ys}. The log-loss of one example is "
            f"-[y ln p + (1 - y) ln(1 - p)], where p = sigma(z). Give the {agg} log-loss over the examples.")
    mistakes = [(dec(sum((y - _sig(z)) ** 2 for z, y in zip(zs, ys)) / (m if level == 1 else 1)), "used squared error"),
                (dec(loss1 * math.log(2) if level == 1 else loss1 / m), "used a different normalisation"),
                (dec(sum(abs(y - _sig(z)) for z, y in zip(zs, ys))), "used absolute error")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="direct log form and the softplus form log(1 + exp(-z))",
                solution="For each example take the log of the probability of its true label. Sum, then average if asked.")


def t_logistic_regression_intro(level, variant, rng):
    if level == 0:
        w1, w2, b = rng.randint(-3, 3), rng.randint(-3, 3), rng.randint(-2, 2)
        x1, x2 = rng.randint(-2, 2), rng.randint(-2, 2)
        z = w1 * x1 + w2 * x2 + b
        value = dec(_sig(z))
        check = dec(_sig2(z))
        stem = (f"A logistic regression has weights w1 = {w1} and w2 = {w2} with bias b = {b}. "
                f"For the input (x1, x2) = ({x1}, {x2}), what is the predicted probability of class 1?")
        mistakes = [(dec(1 - _sig(z)), "returned the probability of class 0"),
                    (dec(_sig(z - b)), "left out the bias"),
                    (dec(math.tanh(z)), "used tanh instead of the sigmoid")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="sigmoid of the linear score, two ways",
                    solution="Compute the linear score w1 x1 + w2 x2 + b first. Then apply the sigmoid.")
    if level == 1:
        zs = [rng.randint(-3, 3) for _ in range(4)]
        value = sum(1 for z in zs if z >= 0)
        check = sum(1 for z in zs if _sig2(z) >= 0.5)
        stem = (f"Four inputs have linear scores {zs}. A logistic model predicts class 1 when the probability is at least 0.5. "
                f"How many inputs are predicted class 1?")
        mistakes = [(sum(1 for z in zs if z > 0), "used a strict threshold"), (len(zs), "counted every input"),
                    (sum(1 for z in zs if z < 0), "predicted class 0 instead")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="score sign and the probability threshold",
                    solution="Probability is at least 0.5 exactly when the score is nonnegative. Count those inputs.")
    z = rng.randint(-3, 3)
    y = rng.randint(0, 1)
    value = dec(_sig(z) - y)
    check = dec(_sig2(z) - y)
    stem = (f"For one logistic regression example with score z = {z} and label y = {y}, "
            f"what is the derivative of the log-loss with respect to the bias b?")
    mistakes = [(dec(_sig(z) + y), "added the label"), (dec(_sig(z)), "left out the label"),
                (dec(_sig(z) * (1 - _sig(z))), "used the sigmoid derivative")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="p minus y formula and the tanh form of the sigmoid",
                solution="The bias gradient of the log-loss is the predicted probability minus the label.")


def t_regularization_l1_l2(level, variant, rng):
    if level == 0:
        xs = [rng.randint(1, 4) for _ in range(3)]
        ys = [rng.randint(1, 6) for _ in range(3)]
        lam = rng.randint(1, 4)
        sxy = sum(x * y for x, y in zip(xs, ys))
        sxx = sum(x * x for x in xs)
        value = F(sxy, sxx + lam)
        check = F(sxy / (sxx + lam)).limit_denominator(1000)
        stem = (f"Ridge regression without an intercept fits one weight w to the points (x, y) = {list(zip(xs, ys))}, "
                f"by minimising the sum of (y - w x)^2 plus lambda w^2 with lambda = {lam}. What is w?")
        mistakes = [(F(sxy, sxx), "left out the penalty"), (F(sxy, sxx + 2 * lam), "doubled lambda"),
                    (F(sum(ys), sxx + lam), "summed y instead of x y")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="closed form in exact fractions and in floats",
                    solution="Set the derivative to zero. The ridge weight is sum of x y over sum of x squared plus lambda.")
    if level == 1:
        zs = [rng.randint(-6, 6) for _ in range(4)]
        lam = rng.randint(1, 4)
        value = sum(1 for z in zs if abs(z) <= lam)
        check = bisect.bisect_right(sorted(abs(z) for z in zs), lam)
        stem = (f"After one lasso soft-threshold step with lambda = {lam}, a feature with unpenalised value z gets the "
                f"coefficient sign(z) times max(|z| - lambda, 0). The four unpenalised values are {zs}. "
                f"How many of the four coefficients are exactly zero?")
        mistakes = [(sum(1 for z in zs if abs(z) < lam), "used a strict inequality"),
                    (sum(1 for z in zs if z > 0), "counted positive values"),
                    (len(zs), "counted every feature")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="direct threshold test and a sorted bisect count",
                    solution="A coefficient is zero when its absolute unpenalised value is at most lambda.")
    lam = rng.randint(1, 4)
    z = rng.randint(-8, 8)
    value = int(math.copysign(max(abs(z) - lam, 0), z))
    check = (z - lam if z > lam else z + lam if z < -lam else 0)
    stem = (f"A lasso soft-threshold step with lambda = {lam} maps an unpenalised value z to sign(z) times "
            f"max(|z| - lambda, 0). For z = {z}, what is the coefficient after the step?")
    mistakes = [(z, "returned z without thresholding"), (abs(z) - lam, "dropped the sign"),
                (0, "set every coefficient to zero")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="sign times max form and the piecewise form",
                solution="Shrink |z| by lambda, floor at zero, and keep the sign of z.")


def t_linear_regression_gradient_descent(level, variant, rng):
    pts = [(rng.randint(0, 3), rng.randint(0, 6)) for _ in range(rng.choice([3, 4]))]
    n = len(pts)
    steps = 1 if level < 2 else 2
    lr = rng.choice([F(1, 10), F(1, 4), F(1, 5), F(1, 8)])
    w, b = F(0), F(0)
    for _ in range(steps):  # first method: loop over points
        dw, db = F(0), F(0)
        for x, y in pts:
            e = y - (w * x + b)
            dw += -2 * x * e
            db += -2 * e
        w, b = w - lr * dw / n, b - lr * db / n
    value = w
    Sx = sum(x for x, _ in pts)
    Sy = sum(y for _, y in pts)
    Sxx = sum(x * x for x, _ in pts)
    Sxy = sum(x * y for x, y in pts)
    w2, b2 = F(0), F(0)
    for _ in range(steps):  # second method: expanded sums
        dw2 = -2 * F(Sxy - w2 * Sxx - b2 * Sx, n)
        db2 = -2 * F(Sy - w2 * Sx - b2 * n, n)
        w2, b2 = w2 - lr * dw2, b2 - lr * db2
    check = w2
    word = "one step" if steps == 1 else "two steps"
    stem = (f"Fit y = w x + b by gradient descent on the mean squared error, starting from w = 0 and b = 0, "
            f"with learning rate $\\eta = {fmt(lr)}$. The points are {pts}. What is w after {word}?")
    mistakes = [(b, "reported the intercept instead of the slope"), (value * 2, "doubled the update"),
                (value + lr, "flipped the sign of the update")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="per-point loop and expanded sums",
                solution="The gradient of the mean squared error gives the update. Apply it once per step, with the learning rate.")


def t_ds_decision_trees(level, variant, rng):
    n = 6 + level
    feats = [rng.choice("AB") for _ in range(n)]
    labels = [rng.choice(["yes", "no"]) for _ in range(n)]
    pos = sum(1 for l in labels if l == "yes")
    table = md_table(["feature", "label"], list(zip(feats, labels)))
    stem_head = f"A decision tree node holds these records (feature, label):\n\n{table}\n"
    if level == 0:
        if pos in (0, n):
            raise ValueError("pure node")
        value = 1 - F(pos, n) ** 2 - F(n - pos, n) ** 2
        check = 1 - F(pos * pos + (n - pos) ** 2, n * n)
        stem = stem_head + "\nWhat is the Gini impurity of this node?"
        mistakes = [(F(pos, n), "reported the positive share"), (1 - F(pos, n), "reported one minus the share"),
                    (F(2 * pos * (n - pos), n), "used the unnormalised product")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="1 minus sum of squared shares, two forms",
                    solution="Gini is one minus the sum of squared class shares. Use the counts of yes and no.")
    groups = {g: [l for f, l in zip(feats, labels) if f == g] for g in "AB"}
    if any(not groups[g] for g in "AB"):
        raise ValueError("split leaves an empty side")
    if level == 1:
        value = sum(F(len(groups[g]), n) * (1 - F(sum(1 for l in groups[g] if l == "yes"), len(groups[g])) ** 2
                                           - F(sum(1 for l in groups[g] if l == "no"), len(groups[g])) ** 2)
                    for g in "AB")
        check = sum(F(2 * sum(1 for l in groups[g] if l == "yes") * sum(1 for l in groups[g] if l == "no"),
                      n * len(groups[g])) for g in "AB")
        stem = stem_head + "\nWhat is the weighted Gini impurity after splitting on feature A versus B?"
        mistakes = [(value * 2, "doubled the weights"), (F(sum(1 for l in groups['A'] if l == 'yes'), len(groups['A'])), "used the A side only"),
                    (1 - F(pos, n), "reported the parent impurity term")]
        return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                    checked_by="weighted per-group Gini and the 2 p q identity",
                    solution="Weight each side's Gini by its share of records, then add the two terms.")
    if pos in (0, n):
        raise ValueError("pure parent")

    def h_log2(yes, tot):
        if yes in (0, tot):
            return 0.0
        p = yes / tot
        return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))

    def h_ln(yes, tot):
        if yes in (0, tot):
            return 0.0
        p = yes / tot
        return -(p * math.log(p) + (1 - p) * math.log(1 - p)) / math.log(2)

    yes = {g: sum(1 for l in groups[g] if l == "yes") for g in "AB"}
    gain1 = h_log2(pos, n) - sum(len(groups[g]) / n * h_log2(yes[g], len(groups[g])) for g in "AB")
    gain2 = h_ln(pos, n) - sum(len(groups[g]) / n * h_ln(yes[g], len(groups[g])) for g in "AB")
    value, check = dec(gain1), dec(gain2)
    stem = stem_head + "\nWhat is the information gain in bits from splitting on the feature? Use entropy with base-2 logarithms."
    mistakes = [(dec(h_log2(pos, n)), "reported the parent entropy"), (dec(gain1 + 0.5), "added a constant"),
                (dec(1 - gain1), "used one minus the gain")]
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="entropy in log2 and entropy via natural logs",
                solution="Information gain is parent entropy minus the weighted entropy of the two sides.")


def t_attention_in_generative_models(level, variant, rng):
    q = [rng.randint(-2, 2) for _ in range(4)]
    K = [[rng.randint(-2, 2) for _ in range(4)] for _ in range(3)]
    V = [[rng.randint(-3, 3) for _ in range(2)] for _ in range(3)]
    raw = [sum(a * b for a, b in zip(q, k)) for k in K]
    scores = [F(r, 2) for r in raw]  # sqrt(d) = 2 for d = 4, so the scaled score is exact
    scores_f = [r / math.sqrt(4) for r in raw]
    m = max(scores_f)
    w_direct = [math.exp(s) / sum(math.exp(t) for t in scores_f) for s in scores_f]
    ex = [math.exp(s - m) for s in scores_f]  # second method: shifted softmax
    w_shift = [e / sum(ex) for e in ex]
    intro = (f"A single attention head has d = 4, query q = {q}, keys k1 = {K[0]}, k2 = {K[1]}, k3 = {K[2]}, "
             f"and values v1 = {V[0]}, v2 = {V[1]}, v3 = {V[2]}. Scores are q dot k_i divided by sqrt(d), "
             f"and weights are the softmax of the scores.")
    if level == 0:
        value = max(scores)
        check = dec(max(scores_f))
        question = "What is the largest scaled score?"
        mistakes = [(max(scores) * 2, "forgot to scale by sqrt(d)"), (min(scores), "took the smallest score"),
                    (sum(scores), "summed the scores")]
    elif level == 1:
        value = dec(w_direct[1])
        check = dec(w_shift[1])
        question = "What is the attention weight on key k2? Round to 3 decimal places."
        mistakes = [(dec(1 / 3), "used uniform weights"), (dec(scores_f[1]), "reported the raw score"),
                    (dec(w_direct[0]), "read the weight of key k1")]
    else:
        value = dec(sum(w * v[0] for w, v in zip(w_direct, V)))
        check = dec(sum(w * v[0] for w, v in zip(w_shift, V)))
        question = "What is the first coordinate of the output vector?"
        mistakes = [(dec(sum(v[0] for v in V) / 3), "used uniform weights"), (dec(V[1][0]), "copied one value vector"),
                    (dec(sum(w * v[1] for w, v in zip(w_direct, V))), "used the second coordinate")]
    stem = f"{intro} {question}"
    return dict(stem=stem, value=value, check=check, mistakes=mistakes,
                checked_by="direct exponentials and a max-shifted softmax",
                solution="Scale the dot products, take the softmax, then form the weighted sum of the value vectors.")


TEMPLATES = {
    "sql_select_where": t_sql_select_where, "sql_joins": t_sql_joins, "sql_aggregation": t_sql_aggregation,
    "sql_subqueries": t_sql_subqueries, "recursion_vs_iteration": t_recursion_vs_iteration, "merge_sort": t_merge_sort,
    "quick_sort": t_quick_sort, "x_big_o": t_x_big_o, "x_hashmap_hashset": t_x_hashmap_hashset,
    "classification_metrics": t_classification_metrics, "ds_model_evaluation": t_ds_model_evaluation,
    "regression_metrics": t_regression_metrics, "sigmoid_log_loss": t_sigmoid_log_loss,
    "logistic_regression_intro": t_logistic_regression_intro, "regularization_l1_l2": t_regularization_l1_l2,
    "linear_regression_gradient_descent": t_linear_regression_gradient_descent, "ds_decision_trees": t_ds_decision_trees,
    "attention_in_generative_models": t_attention_in_generative_models,
}
assert tuple(TEMPLATES) == SKILLS


def problem(skill, level, variant, seed):
    """First salt whose two methods agree after rounding; None if none does."""
    for salt in range(60):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, IndexError, KeyError, TypeError, OverflowError):
            continue
        if tofrac(p["value"]) == tofrac(p["check"]):
            p["salt"] = salt
            return p
    return None


def build(skill, level, variant, seed):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")
    value = tofrac(p["value"])
    fmt_ = "mcq" if variant == 1 else "numeric"
    idx = SKILLS.index(skill) * 100 + level * 10 + variant + 1
    item = {
        "id": f"g_{FAMILY}_{idx:04d}", "family": FAMILY, "format": fmt_,
        "question_text": p["stem"], "solution": p["solution"], "checked_by": p["checked_by"],
        "tests": [{"skill": skill, "w": 1}],
    }
    calc = min(4, 1 + level + variant % 2)
    parts = dict(zip(PART_NAMES, (*PARTS[level], calc)))
    item["difficulty_parts"] = parts
    item["difficulty_raw"] = sum(parts.values())
    if fmt_ == "numeric":
        if value.denominator == 1:
            note = "Give an exact integer."
        elif 1000 % value.denominator == 0:
            note = "Give a decimal rounded to 3 decimal places."
        else:
            note = "Give an exact fraction, or a decimal rounded to 3 decimal places."
        item["question_text"] += "\n\n" + note
        item["answer"] = fmt(value)
        item["answer_value"] = float(value)
        item["tolerance"] = 0.0 if value.denominator == 1 else 0.0005
    else:
        rng = random.Random(f"{FAMILY}:opts:{seed}:{skill}:{level}:{variant}")
        if p.get("opts"):
            entries = list(p["opts"])
            rng.shuffle(entries)
            key = next(i for i, (_, r) in enumerate(entries) if r == "")
            item["options"] = [t for t, _ in entries]
            item["distractor_reasons"] = [r for _, r in entries]
        else:
            wrong, seen = [], {value}
            for v, reason in p["mistakes"]:
                v = tofrac(v)
                if v not in seen:
                    wrong.append((v, reason))
                    seen.add(v)
            step = 1
            while len(wrong) < 3:  # near-miss fallback, only if the named mistakes collide
                v = value + step
                step += 1
                if v not in seen:
                    wrong.append((v, "a near-miss of the key value"))
                    seen.add(v)
            entries = [(value, "")] + wrong[:3]
            rng.shuffle(entries)
            key = next(i for i, (v, _) in enumerate(entries) if v == value)
            item["options"] = [fmt(v) for v, _ in entries]
            item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[key]
    return item


def generate(seed: int = 0) -> list[dict]:
    """One item per (skill, level, variant). A stem that repeats an earlier one is redrawn with a new seed."""
    items, seen = [], set()
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                k = 0
                while True:
                    item = build(skill, level, variant, seed + 1000 * k)
                    if item["question_text"] not in seen:
                        break
                    k += 1
                seen.add(item["question_text"])
                items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
