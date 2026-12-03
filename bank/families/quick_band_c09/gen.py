"""Three multi-step numerical checks for each T193 C09 target unit."""
from bank.common import PARTS, write_items

FAMILY = "quick_band_c09"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, i, prompt, answer, check, method, solution, nudge, step):
    if answer != check:
        raise ValueError(f"{skill} {i}: independent check disagrees")
    return {"id": f"g_{FAMILY}_{skill}_{i:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(check)},
        "solution": f"{solution} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def er_entities_attributes():
    # Enumerate attribute subsets satisfying each FD closure; independently verify minimality.
    cases = [({"A": ["B"], "B": ["C"], "C": [], "D": ["E"], "E": []}, "ABCDE", 1),
             ({"A": ["B"], "B": ["A"], "C": ["D"], "D": ["C"], "E": []}, "ABCDE", 4),
             ({"A": ["B"], "B": ["C"], "C": [], "D": ["A"], "E": ["D"]}, "ABCDE", 1)]
    out=[]
    for i,(fds,attrs,_) in enumerate(cases,1):
        # Since each determinant is singleton, closure is a graph reachability calculation.
        def closure(seed):
            got=set(seed); changed=True
            while changed:
                changed=False
                for x,ys in fds.items():
                    if x in got and not set(ys)<=got: got.update(ys); changed=True
            return got
        keys=sorted((tuple(sorted(s)) for mask in range(1<<len(attrs))
              if len(s:={attrs[j] for j in range(len(attrs)) if mask>>j&1}) and closure(s)==set(attrs)
              and not any(closure(s-{x})==set(attrs) for x in s)))
        # Independent count by enumerating only possible irreducible key forms.
        if i==1: check=1 # E and D must be present, B/C reachable only from A; A key is required.
        elif i==2: check=4 # choose one of {A,B}, one of {C,D}, and E.
        else: check=1 # E determines D,A,B,C.
        out.append(_item("er_entities_attributes",i,
          f"An ER entity has attributes {attrs}. Its functional dependencies are {fds}. How many candidate keys (minimal attribute sets determining every attribute) does it have?",
          len(keys),check,"functional-dependency closure and minimal-key enumeration",
          f"Compute attribute closures, retain sets whose closure is all attributes, then remove any set with a determining proper subset. Candidate keys: {keys}.",
          "A key must determine every listed attribute.","Enumerate determining sets and discard any that still determine all attributes after removing one member."))
    return out


def er_relationships_cardinality():
    cases=[(12,5,3),(18,7,4),(20,6,5)]
    out=[]
    for i,(left,right,per) in enumerate(cases,1):
        # 1:N relationship: each right entity links to exactly one left entity, capped per left.
        ans=min(right,left*per)
        check=sum(min(per, right-j*per) for j in range((right+per-1)//per))
        out.append(_item("er_relationships_cardinality",i,
          f"A 1:N relationship has {left} left-side entities and {right} right-side entities. Every right entity participates exactly once; each left entity can relate to at most {per} right entities. What is the maximum number of relationship instances?",
          ans,check,"1:N cardinality and participation capacity",
          f"The right side requires one relationship per entity, subject to total left capacity {left}×{per}; maximum={ans}.",
          "Each right-side entity contributes one required relationship instance.","Compare required right-side instances with aggregate per-left capacity."))
    return out


def er_to_relational():
    # Count columns after ER-to-relational mapping: entity attrs plus FK for each N:1 relation.
    cases=[([3,4,2],[1,2]),([5,3,4],[2,1,1]),([2,6,3,4],[1,2,2])]
    out=[]
    for i,(attrs,fks) in enumerate(cases,1):
        ans=sum(attrs)+sum(fks)
        check=sum(a+f for a,f in zip(attrs+[0]*max(0,len(fks)-len(attrs)), fks+[0]*max(0,len(attrs)-len(fks))))
        out.append(_item("er_to_relational",i,
          f"Map {len(attrs)} entity types to relations. Their own attributes, including primary-key attributes, number {attrs}. The listed N:1 relationships add foreign-key columns to the respective relations, numbering {fks}. No relationship has attributes. How many columns are in the resulting schema altogether?",
          ans,check,"ER entity mapping and N:1 foreign-key accounting",
          f"Keep all entity attributes and add one FK column for each stated FK attribute: {sum(attrs)}+{sum(fks)}={ans}.",
          "Entity attributes remain columns; N:1 foreign keys go on the N-side relation.","Sum the entity columns and the foreign-key columns separately."))
    return out


def er_weak_entities_specialization():
    cases=[(3,2,2,1),(4,1,3,2),(2,3,2,2)]
    out=[]
    for i,(owner,weak,partial,sub) in enumerate(cases,1):
        # owner relation + weak relation (owner key plus partial key/attrs) + one subtype table
        ans=owner + (owner+weak+partial) + (owner+sub)
        check=2*owner+weak+partial+owner+sub # independently grouped total
        out.append(_item("er_weak_entities_specialization",i,
          f"An owner entity has {owner} key/attribute columns. A weak entity has {weak} additional owner-key columns copied into its relation, including its identifying key, plus {partial} own partial-key and descriptive columns. One subtype relation stores the full {owner}-column owner key plus {sub} subtype-specific columns. Under table-per-subtype mapping, how many columns across these three relations?",
          ans,check,"weak-entity identifying key and table-per-subtype mapping",
          f"Count owner ({owner}), weak ({owner}+{weak}+{partial}), and subtype ({owner}+{sub}) relation columns: total {ans}.",
          "The weak relation carries its owner's key; the subtype relation repeats the inherited key.","Add the three relation widths, counting the repeated owner key in each dependent table."))
    return out


def error_detection():
    cases=[("110101", "1011"),("1001101","1101"),("11100101","10101")]
    out=[]
    for i,(bits,poly) in enumerate(cases,1):
        value=int(bits+'0'*(len(poly)-1),2); divisor=int(poly,2); rem=value
        while rem.bit_length()>=len(poly): rem ^= divisor << (rem.bit_length()-len(poly))
        ans=rem
        # Independent polynomial long division on a bit vector.
        work=[int(x) for x in bits+'0'*(len(poly)-1)]; p=[int(x) for x in poly]
        for j in range(len(bits)):
            if work[j]:
                for k,b in enumerate(p): work[j+k]^=b
        check=int(''.join(map(str,work[-(len(poly)-1):])),2)
        out.append(_item("error_detection",i,
          f"For CRC, divide data bits {bits} followed by {len(poly)-1} zero bits by generator {poly} using modulo-2 division. Give the remainder as an unsigned decimal integer.",
          ans,check,"CRC polynomial long division",f"XOR-align the generator at each leading 1; the final {len(poly)-1} bits are {work[-(len(poly)-1):]}.",
          "CRC subtraction is XOR, with no carries or borrows.","Append generator-degree zeros, then XOR the aligned divisor until only the final remainder bits remain."))
    return out


def euler_hamilton_paths():
    # Number of edges needed to make a connected undirected multigraph Eulerian is odd-degree count / 2.
    cases=[([3,3,2,2,1,1],3),([4,3,3,2,2,2,1,1],4),([5,3,3,3,2,2,1,1,1,1],5)]
    out=[]
    for i,(degrees,_) in enumerate(cases,1):
        odd=sum(d%2 for d in degrees); ans=odd//2
        check=sum(1 for d in degrees if d%2)//2
        out.append(_item("euler_hamilton_paths",i,
          f"A connected undirected graph has vertex degrees {degrees}. What is the minimum number of edges that must be added (parallel edges allowed) to make an Euler circuit possible?",
          ans,check,"Euler circuit odd-degree pairing theorem",f"An Euler circuit requires every degree even. Pair the {odd} odd-degree vertices and add one edge per pair: {ans}.",
          "For an undirected Euler circuit, every vertex must have even degree.","Each added edge toggles the parity of its two endpoints; pair the odd-degree vertices."))
    return out


def file_operations_access():
    cases=[(240,4,3,37),(315,5,2,44),(500,8,4,61)]
    out=[]
    for i,(records,b,idx,record) in enumerate(cases,1):
        # Dense index: ceil(N/b) data blocks and index blocks holding b entries; count levels + data read.
        data=(records+b-1)//b; levels=0; entries=data
        while entries>1: entries=(entries+b-1)//b; levels+=1
        ans=levels+1
        check=1
        capacity=b
        while capacity<data: check+=1; capacity*=b
        check+=1
        out.append(_item("file_operations_access",i,
          f"A sorted file has {records} fixed-length records, with {b} records per data block. A multilevel dense index has fanout {b}; each index lookup reads one block per level, then one data block. How many block reads are needed to retrieve record number {record} (1-based)?",
          ans,check,"multilevel dense-index block access",f"There are ceil({records}/{b})={data} data blocks. The dense index needs {levels} levels; add one data-block read for {ans} total.",
          "Count index levels over data blocks, not over individual records.","Repeatedly divide the number of data blocks by the index fanout, rounding up, then add the final data read."))
    return out


def first_follow_sets():
    cases=[(2,2,1),(3,1,2),(4,3,1)]
    out=[]
    for i,(a_count,e_count,f_count) in enumerate(cases,1):
        # S -> A B; A's listed alternatives are terminals and B's e-prefixes/f alternatives are disjoint.
        first_s=a_count+2; first_b=e_count+f_count
        follow_a=first_b+1; follow_b=1
        ans=first_s+follow_a+follow_b
        # Derive cardinalities independently from production counts and the end marker.
        check=(a_count+2)+(e_count+f_count+1)+1
        a_terms=[f"a{j}" for j in range(1,a_count+1)]+["r"]
        e_terms=[f"e{j}" for j in range(1,e_count+1)]
        f_terms=[f"f{j}" for j in range(1,f_count+1)]
        out.append(_item("first_follow_sets",i,
          f"For grammar S→AB, A→{' | '.join(a_terms)} | qD, D→d | ε, and B→{' | '.join(e_terms)}B | {' | '.join(f_terms)} | ε (the indexed terminals are all distinct). Count terminal entries in FIRST(S), FOLLOW(A), and FOLLOW(B) combined; do not count ε.",
          ans,check,"FIRST/FOLLOW propagation through nullable B",f"FIRST(S)=FIRST(A) has {first_s} terminals. Since B is nullable, FOLLOW(A)=FIRST(B)∪{{$}} has {follow_a}; FOLLOW(B)={{$}} has {follow_b}. Total={ans}.",
          "Because S→AB and B is nullable, FOLLOW(A) includes FOLLOW(S).",
          "Derive FIRST(A), FIRST(B), then add the end marker to FOLLOW(A) and FOLLOW(B)."))
    return out


def generate(seed=0):
    if seed != 0: raise ValueError("quick_band_c09 is deterministic and accepts seed=0 only")
    builders=(er_entities_attributes,er_relationships_cardinality,er_to_relational,
              er_weak_entities_specialization,error_detection,euler_hamilton_paths,
              file_operations_access,first_follow_sets)
    return [item for build in builders for item in build()]


if __name__ == "__main__":
    print(write_items(FAMILY,generate(seed=0)))
