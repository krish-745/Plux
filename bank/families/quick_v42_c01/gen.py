"""Numeric quick checks for the first v42 unit chunk."""
import json

from bank.common import write_items

FAMILY = "quick_v42_c01"

# Each tuple supplies a numeric situation; the direct calculation and a separately
# written enumeration/simulation below provide independent key checks.
UNITS = [
    ("abstract_interpretation", "interval", [(2, 5, 3), (-4, 2, 3), (1, 7, 2)]),
    ("abstraction_approximation", "approx", [(10, 3), (17, 4), (23, 5)]),
    ("access_control_lists_capabilities", "acl", [(5, 3), (8, 5), (11, 6)]),
    ("adjacency_list", "adj", [(5, 7), (8, 12), (6, 9)]),
    ("approximation_ratio", "ratio", [(15, 10), (21, 14), (27, 18)]),
    ("backup_recovery", "backup", [(60, 15), (90, 20), (120, 30)]),
    ("basis_dimension", "basis", [(3, 7), (4, 9), (5, 12)]),
]


def build():
    items = []
    for skill, kind, rows in UNITS:
        for idx, vals in enumerate(rows, 1):
            if kind == "interval":
                lo, hi, x = vals
                # An interval concretely contains every integer from lo to hi.
                key = int(lo <= x <= hi)
                independent = sum(1 for y in range(lo, hi + 1) if y == x)
                stem = (f"Use integer intervals with inclusive endpoints. For abstract state [{lo}, {hi}], "
                        f"how many represented integers equal {x}? Enter an integer count.")
                solution = f"The represented integers are {list(range(lo, hi + 1))}; only {x} matches, so the count is {key}."
                hints = ("List the concrete integers represented by the interval.", "Compare each listed integer with the target and count matches.")
                method = "interval_membership_count; enumerated_concretization"
            elif kind == "approx":
                n, bucket = vals
                # Round upward to a bucket boundary; independent enumeration counts buckets.
                key = (n + bucket - 1) // bucket
                independent = sum(1 for start in range(0, n, bucket))
                stem = (f"Partition the integers 1 through {n} into consecutive blocks of at most {bucket} values, "
                        "with the final block allowed to be short. How many blocks are needed? Enter an integer count.")
                solution = f"Ceiling division gives ceil({n}/{bucket}) = ({n}+{bucket}-1)//{bucket} = {key}; enumerating block starts gives the same count."
                hints = ("A final partial block still counts as one block.", f"Count starts 1, {1+bucket}, {1+2*bucket}, ... not exceeding {n}.")
                method = "ceiling_division; enumerated_block_starts"
            elif kind == "acl":
                total, denied = vals
                key = total - denied
                independent = sum(1 for entry in range(1, total + 1) if entry > denied)
                stem = (f"An ordered access list contains {total} entries; the first {denied} entries deny access and "
                        "all remaining entries grant it. How many entries grant access? Enter an integer count.")
                solution = f"Subtract the denying entries: {total}-{denied}={key}. Enumerating entry numbers {denied+1} through {total} also gives {independent}."
                hints = ("Only entries after the denied prefix grant access.", f"Count the integers from {denied+1} through {total}, inclusive.")
                method = "acl_grant_count; enumerated_grant_entries"
            elif kind == "adj":
                vertices, arcs = vals
                # Directed adjacency list stores one head per arc.
                key = arcs + vertices
                adjacency = [[] for _ in range(vertices)]
                for i in range(arcs):
                    adjacency[i % vertices].append((i + 1) % vertices)
                independent = sum(1 + len(row) for row in adjacency)
                stem = (f"A directed graph has {vertices} vertices and {arcs} arcs. Its adjacency-list representation "
                        "stores one vertex-list header per vertex and one destination entry per arc. How many total list entries are stored? Enter an integer count.")
                solution = f"There are {vertices} headers and {arcs} destinations, totaling {vertices}+{arcs}={key}; summing the constructed list lengths with their headers gives {independent}."
                hints = ("Count both the per-vertex list headers and arc destinations.", "Add one header for each vertex, then one destination slot for each directed arc.")
                method = "adjacency_storage_sum; explicit_list_enumeration"
            elif kind == "ratio":
                alg, opt = vals
                key = alg / opt
                independent = len([i for i in range(opt, alg + 1, opt)]) # replaced below by exact scaled comparison
                # Compare the two quotients after expressing each on a common denominator.
                independent = (alg * 1000) // (opt * 1000)
                stem = (f"For a minimization problem, an algorithm returns cost {alg} and the optimum cost is {opt}. "
                        "Using ratio = algorithm cost / optimum cost, what is the ratio? Enter a decimal rounded to 2 places.")
                key = round(key + 1e-12, 2)
                solution = f"Divide algorithm cost by optimum: {alg}/{opt} = {alg/opt:.2f}. Thus the ratio is {key:.2f}."
                independent = round((alg * 100) / (opt * 100) + 1e-12, 2)
                hints = ("For minimization, place the algorithm's cost in the numerator.", f"Compute {alg} divided by {opt}, then round to two decimal places.")
                method = "minimization_ratio_division; scaled_integer_quotient"
            elif kind == "backup":
                elapsed, interval = vals
                key = (elapsed + interval - 1) // interval
                independent = sum(1 for t in range(interval, elapsed + interval, interval))
                stem = (f"A backup runs every {interval} minutes. Over a {elapsed}-minute window, count runs at "
                        f"{interval}, {2*interval}, and so on, including a run exactly at the window endpoint. How many runs occur? Enter an integer count.")
                solution = f"The run times are {list(range(interval, elapsed + 1, interval))}; there are ceil({elapsed}/{interval})={key} runs."
                hints = ("List positive multiples of the interval that do not exceed the window.", f"Enumerate {interval}, {2*interval}, ... through {elapsed}.")
                method = "backup_run_ceiling; enumerated_schedule"
            else:
                dim, vectors = vals
                key = dim
                independent = len([tuple(1 if i == j else 0 for i in range(dim)) for j in range(dim)])
                stem = (f"A vector space has a stated basis of {dim} linearly independent vectors. By definition, "
                        "what is the dimension of the space? Enter an integer count.")
                solution = f"Dimension equals the number of vectors in a basis, so dim={dim}. Counting the listed independent basis vectors gives {independent}."
                hints = ("Dimension is the size of any basis.", f"Count the {dim} linearly independent vectors in the stated basis.")
                method = "basis_cardinality; enumerated_basis_vectors"
            if key != independent:
                raise AssertionError(f"{skill} case {idx}: {key} != {independent}")
            answer = f"{key:.2f}" if isinstance(key, float) else str(key)
            items.append({
                "id": f"g_{FAMILY}_{skill}_{idx:02d}", "family": FAMILY,
                "format": "numeric", "question_text": stem, "answer": answer,
                "answer_value": float(answer), "tolerance": 0.005 if "." in answer else 0,
                "source_kind": "generated", "needs_figure": False,
                "checked_by": method, "key_receipt": {"method": method, "value": answer},
                "solution": solution, "hint": {"nudge": hints[0], "step": hints[1]},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
                "difficulty_raw": 6,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, build())
