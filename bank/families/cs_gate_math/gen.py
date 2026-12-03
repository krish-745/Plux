"""GATE discrete mathematics and number theory.

Each generated key is computed twice: CRT by an inverse formula vs residue enumeration;
modular powers by square-and-multiply vs repeated multiplication; primality by
a divisor loop vs a divisor set; finite relation counts by direct predicates vs set
comprehensions; Shannon entropy by a probability sum vs frequency-count formula.
The remaining finite-domain questions use independent direct and enumerated checks.
"""
from math import gcd, log2
from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "cs_gate_math"

def parts(c, l, i, k):
    return {"concepts": clamp(c), "length": clamp(l), "insight": clamp(i), "calculation": clamp(k)}

def egcd(a, b):
    if not b: return (a, 1, 0)
    g, x, y = egcd(b, a % b)
    return g, y, x - (a // b) * y

def inv_euclid(a, m):
    g, x, _ = egcd(a, m)
    return x % m if g == 1 else None

def inv_search(a, m):
    return next((x for x in range(m) if a*x % m == 1), None)

def pow_loop(a, e, m):
    out = 1
    for _ in range(e): out = out*a % m
    return out

def is_prime_loop(n):
    return n > 1 and all(n % d for d in range(2, int(n**.5)+1))

def is_prime_set(n):
    return n > 1 and not {d for d in range(2, n) if n % d == 0}

def make(rng, kind, skill):
    tier = rng.choice((0, 1, 2))
    c,l,i,k = (1+tier, 1+tier, 1+tier, 1+tier)
    if skill == "modular_inverse_crt":
        m1,m2=rng.sample([5,7,11,13,17,19,23,29,31],2)
        r1,r2=rng.randrange(m1),rng.randrange(m2); mod=m1*m2
        u,v=inv_euclid(m2,m1),inv_euclid(m1,m2)
        x=(r1*m2*u+r2*m1*v)%mod
        y=next(z for z in range(mod) if z%m1==r1 and z%m2==r2)
        if x != y: return None
        text=f"Find the least nonnegative x satisfying x = {r1} mod {m1} and x = {r2} mod {m2}."
        ans=x; by="CRT inverse formula vs residue enumeration"; solution=f"The moduli are coprime. Combining the two congruences gives the least solution x = {x} modulo {mod}."
        wrong=[((x+1)%mod,"Moves one residue forward."),((x-1)%mod,"Moves one residue backward."),(r1+r2,"Adds the residues without combining moduli."),(mod-x,"Uses the negative representative incorrectly.")]
        c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill in ("fermat_euler","diffie_hellman","rsa_details"):
        if skill=="rsa_details":
            p,q=rng.sample([11,13,17,19,23,29,31],2); m=p*q; phi=(p-1)*(q-1)
            e=rng.choice([x for x in range(3,20+8*tier) if gcd(x,phi)==1]); a=rng.randrange(2,m)
        else:
            m=rng.choice([11,13,17,19,23,29,31,37,41,43,47]); a=rng.randrange(2,m); e=rng.randint(3,8+8*tier)
        x=pow(a,e,m); y=pow_loop(a,e,m)
        if x!=y:return None
        if skill=="fermat_euler": text=f"For prime p={m}, what is {a}^{e} mod {m}?"
        elif skill=="diffie_hellman":
            g=rng.randrange(2,m); x=pow(g,e,m); y=pow_loop(g,e,m)
            text=f"In a Diffie-Hellman group modulo {m}, public base g={g} and private exponent {e} give which public value?"
            a=g
        else: text=f"RSA encryption uses public exponent e={e} and modulus n={m}. For message representative M={a}, compute ciphertext C=M^e mod n."
        if x!=y:return None
        ans=x; by="modular exponentiation vs repeated multiplication"; solution=f"Reduce after each multiplication; the residue is {ans}."
        wrong=[((x+1)%m,"Adds one to the final residue."),((x-1)%m,"Subtracts one from the final residue."),(pow(a,e,m-1),"Reduces the exponent modulo the modulus minus one without checking the group conditions."),(a,"Returns the unreduced base.")]
        c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill=="primality_testing":
        n=rng.randint(17,50+40*tier); p=is_prime_loop(n); q=is_prime_set(n)
        if p!=q:return None
        text=f"Is {n} prime? Answer 1 for yes and 0 for no."
        ans=int(p); by="trial divisors vs divisor set"; solution=f"Testing possible divisors through the square root shows {n} is {'prime' if p else 'composite'}; answer {ans}."
        wrong=[(1-ans,"Reverses prime and composite."),(int(n%2==1),"Treats every odd number as prime."),(int(n in (2,3,5,7,11,13,17,19,23,29,31,37,41,43,47)),"Checks only a short memorized list."),(ans+2,"Uses a non-binary label.")]
        c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill=="entropy_information":
        counts=[rng.randint(1,8+6*tier) for _ in range(rng.randint(2,4))]; total=sum(counts)
        h1=-sum((v/total)*log2(v/total) for v in counts); h2=log2(total)-sum(v*log2(v) for v in counts)/total
        if round(h1,2)!=round(h2,2): return None
        ans=round(h1,2); text=f"A source has outcome counts {counts}. What is its Shannon entropy in bits, rounded to 2 decimals?"
        by="probability sum vs frequency-count identity"; solution=f"Compute -sum(p log2(p)) using p=count/{total}; the entropy rounds to {ans:.2f} bits."
        wrong=[(round(max(0,ans-.5),2),"Confuses entropy with a lower concentration estimate."),(round(ans+.5,2),"Adds half a bit."),(round(log2(len(counts)),2),"Assumes all listed outcomes are equally likely."),(round(ans+1,2),"Adds one bit.")]; c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill in ("partial_orders","equivalence_relations","relation_properties","quantifiers"):
        n=rng.randint(4+tier*20,12+tier*20); U=list(range(1,n+1))
        if skill=="partial_orders":
            # Count comparable unordered distinct pairs and maximal elements in a divisibility poset.
            rel={(a,b) for a in U for b in U if b%a==0}
            maximal=[a for a in U if not any((a,b) in rel and a!=b for b in U)]
            maximal2=[a for a in U if all(a==b or (a,b) not in rel for b in U)]
            pairs=sum(1 for a in U for b in U if a<b and ((a,b) in rel or (b,a) in rel))
            alt=sum(len([b for b in U if b!=a and (a,b) in rel or b!=a and (b,a) in rel]) for a in U)//2
            if pairs!=alt or maximal!=maximal2:return None
            ans=len(maximal); text=f"On the integers 1 through {n}, ordered by divisibility, how many maximal elements are there?"
            wrong=[(ans+1,"Counts a nonmaximal divisor."),(max(1,ans-1),"Misses a maximal element."),(n,"Counts every element."),(pairs,"Reports comparable pairs instead.")]
            solution=f"An element is maximal when no distinct multiple remains in the set; there are {ans}."; by="relation scan vs pair enumeration"
        elif skill=="equivalence_relations":
            block= rng.randint(2,n); classes=[set(range(1,block+1)),set(range(block+1,n+1))]
            rel={(a,b) for a in U for b in U if any(a in z and b in z for z in classes)}
            direct=len({frozenset(b for b in U if (a,b) in rel) for a in U}); trans=len(classes)
            if direct!=trans:return None
            ans=direct; text=f"On the integers 1 through {n}, group 1 through {block} together and the remaining elements together. How many equivalence classes result?"
            wrong=[(ans+1,"Splits one block into an extra class."),(ans-1,"Merges the two blocks."),(n,"Treats every element as its own class."),(len(rel),"Counts ordered related pairs.")]
            solution=f"Elements in each block have identical related-element sets, producing {ans} classes."; by="row signatures vs block enumeration"
        elif skill=="relation_properties":
            start=rng.randint(1,20); U=list(range(start,start+n))
            rel={(a,b) for a in U for b in U if a<=b}
            reflex=all((a,a) in rel for a in U); refl2=len({a for a in U if (a,a) in rel})==n
            if reflex!=refl2:return None
            ans=int(reflex); text=f"On the integers {start} through {start+n-1}, let a R b exactly when a is at most b. Is R reflexive? Answer 1 for yes, 0 for no."
            wrong=[(1-ans,"Reverses yes and no."),(2,"Uses 2 as a truth value."),(n,"Reports the number of elements."),(len(rel),"Counts relation pairs.")]
            solution=f"Every element relates to itself because a is at most a; this holds, so answer {ans}."; by="predicate check vs diagonal count"
        else:
            n=rng.randint(8+tier,24+tier*8)
            U=list(range(1,n+1))
            pred=lambda x: x%2==0
            a=all(pred(x) for x in U); b=sum(pred(x) for x in U)==n
            if a!=b:return None
            ans=int(a); text=f"Over the finite domain of integers 1 through {n}, is every x even? Answer 1 for yes, 0 for no."
            wrong=[(1-ans,"Confuses 'every' with 'some'."),(int(any(pred(x) for x in U)),"Answers whether at least one value is even."),(n,"Reports domain size."),(2,"Uses 2 as a truth value.")]
            solution=f"Check the predicate for each domain value; the universal statement is {'true' if a else 'false'}."; by="all predicate checks vs count equality"
        c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill=="nested_quantifiers":
        n=rng.randint(8+tier,24+tier*8)
        # Evaluate forall x exists y: x <= y over a finite ordered domain.
        domain=range(1,n+1)
        a=all(any(x<=y for y in domain) for x in domain)
        b=all(max(domain)>=x for x in domain)
        if a!=b:return None
        ans=int(a); text=f"Over the ordered domain of integers 1 through {n}, evaluate: for every x there is a y such that x is at most y. Answer 1 for true, 0 for false."
        wrong=[(1-ans,"Reverses the truth value."),(int(any(x<=y for x in domain for y in domain)),"Confuses the two quantifiers with 'there exists a pair'."),(n,"Reports the domain size."),(2,"Uses 2 as a truth value.")]
        solution=f"For each x, check whether some domain value y is at least x; the statement is {'true' if a else 'false'}."; by="nested enumeration vs endpoint condition"
        c,l,i,k=2,1+tier,1+tier,1+tier
    elif skill=="unification":
        # Ground first-order terms: matching f(a, X) with f(Y, b).
        a=rng.choice("abc"); b=rng.choice([x for x in "abc" if x!=a])
        left=("f",a,"X"); right=("f","Y",b)
        subst={"Y":a,"X":b}
        direct=(left[0]==right[0] and subst["Y"]==left[1] and subst["X"]==right[2])
        applied=(left[1]==subst["Y"] and subst["X"]==right[2] and left[0]==right[0])
        if direct!=applied:return None
        ans=1; text=f"Unify f({a}, X) with f(Y, {b}). Give 1 if unifiable and 0 otherwise."
        wrong=[(0,"Treats variables as constants."),(2,"Uses 2 as a truth value."),(3,"Counts symbols instead of checking a substitution."),(4,"Counts term positions instead of checking a substitution.")]
        solution=f"The substitution Y maps to {a} and X maps to {b}, making both terms identical, so they unify."; by="substitution application vs positional constraints"
        c,l,i,k=2,1+tier,1+tier,1+tier
    else:
        return None
    rawparts=parts(c,l,i,k)
    rawparts["calculation"] = clamp(rawparts["calculation"] + 1)
    return dict(text=text,answer=ans,parts=rawparts,wrongs=wrong,by=by,solution=solution)

# Each skill maps to the shared parameterized builder and one kind.
SKILL_IDS=("modular_inverse_crt","fermat_euler","primality_testing","diffie_hellman","rsa_details","entropy_information","partial_orders","equivalence_relations","relation_properties","quantifiers","nested_quantifiers","unification")
# every draw of these has the same key, so a guess passes; add them back once the key varies
_CONSTANT_KEY={"equivalence_relations","relation_properties","quantifiers","nested_quantifiers","unification"}
SKILLS={s:(lambda rng,kind,_,s=s: make(rng,kind,s),["compute"]) for s in SKILL_IDS if s not in _CONSTANT_KEY}
HINTS={
 ("modular_inverse_crt","compute"): ("Use the inverse of each modulus after removing it from the product.","Let M be the product of the coprime moduli. For each congruence, multiply its residue by M divided by its modulus and by the corresponding modular inverse, then add and reduce modulo M."),
 ("fermat_euler","compute"): ("Reduce intermediate products modulo the prime.","Use repeated squaring or multiply one factor at a time, reducing after each operation."),
 ("primality_testing","compute"): ("A composite number has a divisor no larger than its square root.","Check candidate divisors from 2 through the integer square root; one divisor proves composite."),
 ("diffie_hellman","compute"): ("The public value is a modular power of the base.","Raise the public base to the private exponent, reducing modulo the group modulus."),
 ("rsa_details","compute"): ("RSA encryption applies the public exponent modulo n.","Compute the stated power with modular exponentiation; keep every intermediate residue modulo n."),
 ("entropy_information","compute"): ("Convert counts to probabilities before applying Shannon entropy.","For each outcome use p=count/total and add -p log2(p); round only the final sum to two decimals."),
 ("partial_orders","compute"): ("A maximal element has no strictly larger related element in this set.","Inspect each element's outgoing relation pairs and count those with no distinct successor."),
 ("equivalence_relations","compute"): ("Equivalent elements share the same equivalence class.","Group elements whose related-element rows match; each distinct row identifies one class."),
 ("relation_properties","compute"): ("Reflexivity is checked on every diagonal pair.","For each domain element, test whether it is related to itself; the property requires all such pairs."),
 ("quantifiers","compute"): ("A universal statement must hold at every domain value.","Evaluate the predicate for each listed integer; one counterexample makes the statement false.")}
HINTS[("nested_quantifiers","compute")]=( "For each x, search the domain for a witness y.","Hold x fixed and scan all possible y values. The universal statement holds only if each x has a witness.")
HINTS[("unification","compute")]=( "Treat variables as values to be consistently substituted.","Match the corresponding function symbols and argument positions, then assign each variable the constant required by its position.")

def build(seed=0): return run_family(FAMILY,SKILLS,seed,HINTS,quota=2)
def generate(seed=0): return [item for item,_ in build(seed)]
if __name__=="__main__":
 from bank.common import write_items
 write_items(FAMILY,generate())
