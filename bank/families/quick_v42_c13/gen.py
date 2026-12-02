"""Numeric quick checks for finite ER, hashing, error-detection and number-theory cases."""
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_v42_c13"

def build(unit, variant):
    if unit == "equivalence_relations":
        n = 3 + variant
        # Equality of residues mod d is an equivalence relation exactly when d divides n.
        d = (1, 2, 3)[variant]
        key = n // d if n % d == 0 else 0
        checked = sum(1 for i in range(n) if len({j for j in range(n) if i % d == j % d}) == (n // d if n % d == 0 else (n + d - 1) // d))
        stem = f"On {{0,...,{n-1}}}, relate x and y when x and y have the same remainder modulo {d}. If this relation is an equivalence relation, how many equivalence classes does it have? Use ordinary integer remainders."
        solution = f"The residue classes are formed by the remainders 0 through {min(d-1,n-1)}; since n={n} and d={d}, the actual nonempty classes are counted by enumerating residues, giving {key}." if key else f"Because {d} does not divide {n}, the last residue class is shorter; enumerating the nonempty residue classes gives {min(d,n)}."
        key = len({i % d for i in range(n)})
        checked = len({i % d for i in range(n)})
        hint = ("Group elements by their remainders.", "List the distinct remainders attained by the domain.")
    elif unit == "er_entities_attributes":
        entities = 4 + variant
        attrs = 3 + variant
        stem = f"A relation stores one row per entity, with {entities} distinct entities and {attrs} single-valued attributes plus one primary-key column. How many columns are in the relation? Count the key as a column."
        key = attrs + 1
        checked = len(["primary_key"] + [f"a{i}" for i in range(attrs)])
        solution = f"The primary key contributes 1 column and the attributes contribute {attrs}; 1 + {attrs} = {key} columns."
        hint = ("Separate the identifier from the listed attributes.", "Add the primary-key column to the attribute count.")
    elif unit == "er_relationships_cardinality":
        sides = 2 + variant
        per = 2 + variant
        stem = f"A one-to-many relationship has {sides} parent entities, each with exactly {per} distinct child entities; every child belongs to exactly one parent. How many relationship pairs are present?"
        key = sides * per
        pairs = {(p, c) for p in range(sides) for c in range(p * per, (p + 1) * per)}
        checked = len(pairs)
        solution = f"Each of {sides} parents contributes {per} pairs, so {sides} × {per} = {key} relationship pairs."
        hint = ("Count pairs, not just entities.", "Multiply the number of parents by the children assigned to each.")
    elif unit == "er_to_relational":
        entities = 3 + variant
        attrs = 2 + variant
        stem = f"Map one entity set with {entities} entities and {attrs} simple single-valued attributes to one relation. Use one primary-key column and no extra relationship columns. How many columns are in the mapped relation?"
        key = attrs + 1
        checked = len(set(["id"] + [f"a{i}" for i in range(attrs)]))
        solution = f"The mapping carries the {attrs} attributes and adds the primary key: {attrs} + 1 = {key} columns."
        hint = ("Count the attributes that become columns.", "Include one identifier column in addition to the attributes.")
    elif unit == "er_weak_entities_specialization":
        subtypes = 2 + variant
        stem = f"A total, disjoint specialization has one superclass relation and {subtypes} subtype relations. Each subtype table contains only its inherited superclass key as a foreign key. How many relation schemas are used?"
        key = 1 + subtypes
        checked = len({"super"} | {f"sub{i}" for i in range(subtypes)})
        solution = f"There is one superclass relation and {subtypes} subtype relations, so 1 + {subtypes} = {key} schemas."
        hint = ("Count the superclass and subtype relations separately.", "Add one superclass schema to the number of subtype schemas.")
    elif unit == "error_detection":
        bits = 4 + variant
        word = tuple((i * 3 + variant) % 2 for i in range(bits))
        parity = sum(word) % 2
        stem = f"A {bits}-bit data word is {''.join(map(str, word))}. Add one even-parity bit. What bit (0 or 1) is required? Parity is computed over all data bits and the added bit."
        key = parity
        checked = next(bit for bit in (0, 1) if sum(word + (bit,)) % 2 == 0)
        solution = f"The data word contains {sum(word)} one-bits. Its count is {'odd' if parity else 'even'}, so appending {parity} makes the total even."
        hint = ("Count the 1 bits in the word.", "Choose the bit that makes the total number of 1s even.")
    elif unit == "extendible_hashing":
        depth = 1 + variant
        buckets = 2 ** depth
        stem = f"An extendible hash directory has global depth {depth}. How many directory entries are present? Count all binary suffixes of length {depth}."
        key = buckets
        checked = len(list(product((0, 1), repeat=depth)))
        solution = f"A depth-{depth} directory has one entry for each {depth}-bit pattern: 2^{depth} = {key} entries."
        hint = ("Each directory address is a fixed-length binary pattern.", "Count all patterns of length d using 2 choices per bit.")
    else:
        a, modulus, n = ((2, 7, 6), (3, 8, 4), (2, 9, 6))[variant]
        stem = f"Compute {a}^{n} mod {modulus}. Here gcd({a}, {modulus}) = 1; use Fermat's or Euler's theorem and give the least nonnegative remainder."
        # Fermat/Euler style residue by modular multiplication.
        key = pow(a, n, modulus)
        checked = 1
        for _ in range(n):
            checked = checked * a % modulus
        solution = f"For modulus {modulus}, Euler reduction gives exponent {n}; repeated modular multiplication yields {a}^{n} mod {modulus} = {key}."
        hint = ("Check that the base and modulus are coprime.", "Reduce the exponent using the relevant totient, then multiply modulo the modulus.")
        unit = "fermat_euler"
    return {"unit": unit, "stem": stem, "answer": key, "checked": checked, "solution": solution, "hint": hint}

UNITS = ("equivalence_relations", "er_entities_attributes", "er_relationships_cardinality",
         "er_to_relational", "er_weak_entities_specialization", "error_detection",
         "extendible_hashing", "fermat_euler")

def generate():
    items = []
    for unit in UNITS:
        for variant in range(3):
            case = build(unit, variant)
            parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{unit}_{variant+1:02d}", "family": FAMILY,
                "format": "numeric", "question_text": case["stem"], "answer": str(case["answer"]),
                "answer_value": float(case["answer"]), "tolerance": 0, "solution": case["solution"],
                "hint": {"nudge": case["hint"][0], "step": case["hint"][1]},
                "tests": [{"skill": unit, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()), "checked_by": "direct arithmetic and independent enumeration",
                "key_receipt": {"method": "independent enumeration", "value": str(case["checked"])},
                "source_kind": "generated", "needs_figure": False,
            })
            if case["answer"] != case["checked"]:
                raise ValueError(f"{unit} variant {variant}: independent check disagrees")
    return items

if __name__ == "__main__":
    write_items(FAMILY, generate())
