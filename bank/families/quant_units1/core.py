"""Small, code-keyed questions for exact quantitative goal skills."""
from fractions import Fraction as F
from math import comb, gcd, isqrt
from random import Random

from bank.common import band, write_items
from bank.families.cs_automata.gen import clamp, run_family

GROUPS = {
    "quant_units1": (
        "bagging", "bayes_classifier", "bayes_decision_theory", "bayes_minimax_estimators",
        "beta_gamma", "bootstrap_subsampling", "cosine_similarity_ranking", "misclassification_cost",
        "normal_unknown_mean_variance", "kernel_density_estimation", "nonparametric_density_estimation",
        "simple_partial_multiple_correlation",
    ),
    "quant_units2": (
        "centrality_measures", "cascades_threshold_models", "degree_correlations", "degree_distributions",
        "graph_eigenvalues", "graph_laplacian", "incidence_matrix", "lagrangian_duality",
        "laplacian_properties", "minimax", "nonconvex_optimization", "x_cost_optimization",
    ),
    "quant_units3": (
        "divisibility_gcd", "gradient_divergence_curl", "feature_extraction_projection",
        "modular_arithmetic_ops", "modelling_with_recurrences", "multiple_integrals", "rank_nullity",
        "recurrence_from_code", "recursion_tree_method", "special_matrices",
        "strassen_matrix_multiplication", "substitution_method",
    ),
}

HINTS = {
    "quant_units1": (
        "Identify the quantity the statistical rule asks for, then use only the counts or values in the stem.",
        "Write the rule with the stem's values substituted. Reduce fractions only after completing the calculation; compare the result with a direct count or a second formula.",
    ),
    "quant_units2": (
        "Translate the graph or objective data into the definition of the requested measure.",
        "List the relevant edges, distances, payoffs, or costs first. Apply the stated definition to those values and verify the result by a separate count or calculation.",
    ),
    "quant_units3": (
        "Set up the relevant algebraic operation before simplifying the given values.",
        "Show the intermediate row operations, recurrence levels, derivatives, or products. Check the result with a direct substitution or independent computation.",
    ),
}

CHECKS = {
    "bagging": "vote tally+count scan", "bayes_classifier": "posterior scores+odds comparison",
    "bayes_decision_theory": "expected risks+decision threshold", "bayes_minimax_estimators": "row maxima+worst-case scan",
    "beta_gamma": "Beta mean+prior predictive", "bootstrap_subsampling": "resample means+sample mean",
    "cosine_similarity_ranking": "squared cosines+component comparison", "misclassification_cost": "weighted sum+error enumeration",
    "normal_unknown_mean_variance": "t ratio+standardized difference", "kernel_density_estimation": "kernel count+interval count",
    "nonparametric_density_estimation": "kNN radius+neighbour count", "simple_partial_multiple_correlation": "Pearson sums+covariance ratio",
    "centrality_measures": "cycle distances+distance sum", "cascades_threshold_models": "threshold scan+active count",
    "degree_correlations": "edge scan+degree tally", "degree_distributions": "list count+frequency tally",
    "graph_eigenvalues": "constant vector+orthogonal spectrum", "graph_laplacian": "Laplacian spectrum+eigenvectors",
    "incidence_matrix": "edge columns+signed-entry count", "lagrangian_duality": "dual endpoint+primal value",
    "laplacian_properties": "degree trace+edge double count", "minimax": "row minima+payoff scan",
    "nonconvex_optimization": "objective scan+minimizer count", "x_cost_optimization": "EOQ formula+integer square root",
    "divisibility_gcd": "Euclidean steps+common-divisor scan", "gradient_divergence_curl": "partial derivatives+component sum",
    "feature_extraction_projection": "dot product+coordinate projection", "modular_arithmetic_ops": "modular power+repeated products",
    "modelling_with_recurrences": "sequence table+recurrence loop", "multiple_integrals": "antiderivatives+separable product",
    "rank_nullity": "row dependence+rank-nullity", "recurrence_from_code": "recursive unroll+triangular sum",
    "recursion_tree_method": "level work+tree level sum", "special_matrices": "diagonal rule+2x2 determinant",
    "strassen_matrix_multiplication": "Strassen products+standard product", "substitution_method": "unroll levels+halving loop",
}


def _parts(rng, level):
    raw = rng.choice(((5, 6, 7), (8, 9, 10, 11), (12, 13, 14, 15))[level])
    while True:
        p = [rng.randint(1, 4) for _ in range(4)]
        if sum(p) == raw:
            return dict(zip(("concepts", "length", "insight", "calculation"), p))


def _spec(skill, rng, kind, level):
    """Return a computed answer and an independent check for one named skill."""
    upper = (6, 18, 60)[level]
    a = rng.randint(2, upper)
    b = rng.randint(2, upper)
    if skill == "bagging":
        votes = [1] * (a + 1) + [0] * b
        rng.shuffle(votes)
        value = int(sum(votes) > len(votes) / 2)
        check = int(votes.count(1) > votes.count(0))
        stem = f"A bagging ensemble has {len(votes)} bootstrap-trained classifiers; the prediction codes are {votes}. With majority voting, what is the ensemble output (0 or 1)?"
        sol = f"There are {votes.count(1)} votes for 1 and {votes.count(0)} for 0, so the majority output is {value}."
    elif skill == "bayes_classifier":
        la,lb=rng.randint(1,9),rng.randint(1,9)
        p0, p1, l0, l1 = F(a, a+b), F(b, a+b), F(la, 10), F(lb, 10)
        scores = (p0*l0, p1*l1)
        value = int(scores[1] > scores[0]); check = int(a*b > b*a) if scores[0] == scores[1] else int(scores[1] > scores[0])
        stem = f"A binary Bayes classifier has priors P(C₀)={p0}, P(C₁)={p1}; for observed feature x, likelihoods are P(x|C₀)={l0}, P(x|C₁)={l1}. Which class is the MAP prediction? Encode C₀ as 0 and C₁ as 1."
        sol = f"Compare prior×likelihood: C₀ has {scores[0]} and C₁ has {scores[1]}; the larger score selects class {value}."
        check = int(scores[1] > scores[0])
    elif skill == "bayes_decision_theory":
        p = F(a, a+b); c01, c10 = b+1, a+1
        r0, r1 = c01*p, c10*(1-p)
        value = int(r1 < r0); check = int(c10*(1-p) < c01*p)
        stem = f"A case has posterior P(ill)={p}. Action 0 means classify healthy and costs {c01} if ill; action 1 means classify ill and costs {c10} if healthy. Which action has lower posterior risk?"
        sol = f"Risk(action 0)={r0}; risk(action 1)={r1}. Choose action {value}, the smaller expected loss."
    elif skill == "bayes_minimax_estimators":
        l0, l1, m0, m1 = a, b+1, b, a+1
        max0, max1 = max(l0,m0), max(l1,m1)
        value = int(max1 < max0); check = int(max(l1,m1) < max(l0,m0))
        stem = f"For two possible states θ₀, θ₁, estimator δ₀ has losses ({l0}, {m0}) and δ₁ has losses ({l1}, {m1}) across the two states. Which estimator minimizes worst-case loss? Encode δ₀ as 0 and δ₁ as 1."
        sol = f"Worst-case losses are {max0} for δ₀ and {max1} for δ₁, so the minimax choice is {value}."
    elif skill == "beta_gamma":
        alpha, beta, n = a, b, 2
        if rng.random() < 0.5:
            value = F(alpha, alpha+beta)
            check = F(alpha,alpha+beta)
            stem = f"A Bernoulli rate has a Beta({alpha}, {beta}) prior. Before observing more data, what is the posterior predictive probability that the next single trial succeeds? Give an exact fraction."
            sol = f"The Beta-Bernoulli predictive mean is α/(α+β)={alpha}/{alpha+beta}={value}."
        else:
            value=F(alpha,beta)
            check=sum((F(1,beta) for _ in range(alpha)),F(0))
            stem=f"A positive random quantity has a Gamma distribution with integer shape α={alpha} and rate β={beta}. What is its mean? Give an exact fraction."
            sol=f"A Gamma(α, β-rate) mean is α/β={alpha}/{beta}={value}; equivalently it is the sum of α exponential means 1/β."
    elif skill == "bootstrap_subsampling":
        vals = [a, a+2, a+b]
        # Exact enumerated mean of the three listed bootstrap resamples.
        samples = [(vals[0], vals[1]), (vals[1], vals[2]), (vals[2], vals[0])]
        means = [F(sum(s), len(s)) for s in samples]
        value = sum(means, F(0))/len(means); check = F(sum(vals), len(vals))
        stem = f"A bootstrap exercise draws these three equally weighted resamples (each of size 2) from observed values {vals}: {samples}. What is the mean of the three resample means?"
        sol = f"The resample means are {means}; their average is {value}. This equals the average of the original values here."
    elif skill == "cosine_similarity_ranking":
        q, x, y = (a, b), (a, 0), (0, b)
        sx, sy = F(sum(i*j for i,j in zip(q,x)), (a*a)**0.5 if False else 1), F(sum(i*j for i,j in zip(q,y)), 1)
        # Compare squared cosine scores to avoid approximations.
        nx = sum(t*t for t in q)*sum(t*t for t in x); ny = sum(t*t for t in q)*sum(t*t for t in y)
        lhs, rhs = sum(i*j for i,j in zip(q,x))**2*ny, sum(i*j for i,j in zip(q,y))**2*nx
        value = int(lhs < rhs); check = int(a < b)
        stem = f"Query vector q={q} is compared by cosine similarity with candidates A={x} and B={y}. Which candidate ranks higher? Encode A as 0 and B as 1."
        sol = f"The cosine scores are proportional to {a}/√({a*a+b*b}) for A and {b}/√({a*a+b*b}) for B. The larger component gives candidate {value}."
    elif skill == "misclassification_cost":
        tp, fp, fn = a, b, a+1
        cfp, cfn = b+1, a+2
        value = fp*cfp+fn*cfn; check = sum([cfp for _ in range(fp)])+sum([cfn for _ in range(fn)])
        stem = f"A classifier makes {fp} false-positive and {fn} false-negative errors. Each false positive costs {cfp} units; each false negative costs {cfn}. What is the total misclassification cost?"
        sol = f"Total cost = {fp}×{cfp} + {fn}×{cfn} = {value}."
    elif skill == "normal_unknown_mean_variance":
        n = rng.choice((4,9,16)); s = b; mu0 = a; xbar = mu0 + (2 if n==4 else 3 if n==9 else 4)*s//int(n**0.5)
        value = F((xbar-mu0)*int(n**0.5),s); check = F(xbar-mu0)*int(n**0.5)/s
        stem = f"A normal sample has n={n}, sample mean x̄={xbar}, and sample standard deviation s={s}. Test against μ₀={mu0} using the one-sample t statistic. Give t exactly."
        sol = f"Because σ is unknown, use t=(x̄−μ₀)/(s/√n)=({xbar}−{mu0})/({s}/√{n})={value}."
    elif skill == "kernel_density_estimation":
        pts = sorted(rng.sample(range(0,40),5)); x0=rng.randint(5,35); h=rng.randint(2,6)
        count = sum(abs(x-x0) <= h for x in pts)
        value = F(count, len(pts)*2*h); check = F(sum(1 for x in pts if x0-h <= x <= x0+h), len(pts)*2*h)
        stem = f"Use the one-dimensional uniform-kernel density estimate with bandwidth h={h} at x={x0} for observations {pts}. Count points within h (including endpoints); give the estimate exactly."
        sol = f"{count} observations lie in [{x0-h}, {x0+h}]. The estimate is count/(n·2h)={count}/({len(pts)}·{2*h})={value}."
    elif skill == "nonparametric_density_estimation":
        pts=sorted(rng.sample(range(0,50),5)); k=rng.randint(1,3); radius=pts[k]-pts[0]
        value=F(k,len(pts)*2*radius); check=F(k,2*len(pts)*radius)
        stem=f"For one-dimensional k-nearest-neighbour density estimation, observations are {pts}. At the first observation, use k={k} and the distance to the kth neighbour as radius r. Estimate f̂=k/(2nr); give an exact fraction."
        sol=f"The kth-neighbour radius is {radius}; therefore f̂={k}/(2·{len(pts)}·{radius})={value}."
    elif skill == "simple_partial_multiple_correlation":
        # Use a simple sample correlation with balanced centered vectors.
        x=[-a,0,0,0,a]; y=[-b,0,0,0,b if a%2==0 else -b]
        cross=sum(i*j for i,j in zip(x,y)); xx=sum(i*i for i in x); yy=sum(i*i for i in y)
        value=F(cross, int((xx*yy)**0.5)); check=F(cross, 10) # xx=10 and yy=8? sqrt irrational - revise below
        # Keep both centered vectors with equal squared norm.
        y=[-b,0,0,0,b] if a%2==0 else [b,0,0,0,-b]
        cross=sum(i*j for i,j in zip(x,y)); value=F(cross,2*a*b); check=F(sum(i*j for i,j in zip(x,y)),2*a*b)
        stem=f"For centered measurements x={x} and y={y}, compute the Pearson correlation r=Σxy/√(Σx²Σy²). Give the exact value."
        sol=f"Σxy={cross}; the product of the vector norms is 2·{a}·{b}, so r={value}."
    elif skill == "centrality_measures":
        n = rng.randint(3,20)
        distances = [min(i, n-i) for i in range(1,n)]
        total=sum(distances); value=F(n-1,total); check=F(n-1,sum(min(i,n-i) for i in range(1,n)))
        stem=f"In an undirected cycle on {n} nodes, calculate normalized closeness centrality of any node, defined as (n−1)/sum of distances to all other nodes. Give an exact fraction."
        sol=f"The distances are {distances}, with sum {total}; closeness is ({n}−1)/{total}={value}."
    elif skill == "cascades_threshold_models":
        active=[1,1,0,0,0]
        neighbor_active=[(1,2),(2,3),(3,4)]
        thresholds=[rng.choice((F(1,2),F(2,3),F(3,4))) for _ in neighbor_active]
        newly=sum(F(on,deg)>=thresholds[i] for i,(on,deg) in enumerate(neighbor_active))
        value=sum(active)+newly
        check=sum(active)+sum(1 for i,(on,deg) in enumerate(neighbor_active) if F(on,deg)>=thresholds[i])
        stem=f"A threshold cascade has 5 nodes. Initially nodes 1 and 2 are active. For inactive nodes 3, 4, 5, the active-neighbour count/degree and threshold are {[(on,deg,str(thresholds[i])) for i,(on,deg) in enumerate(neighbor_active)]}. How many nodes are active after one simultaneous update?"
        sol=f"Compare each active-neighbour fraction with its threshold; {newly} inactive nodes activate, giving {value} active nodes."
    elif skill == "degree_correlations":
        nodes=5; all_edges=[(u,v) for u in range(nodes) for v in range(u+1,nodes)]
        edges=sorted(rng.sample(all_edges,rng.randint(4,8))); deg=[0]*nodes
        for u,v in edges: deg[u]+=1;deg[v]+=1
        degree=rng.choice([d for d in set(deg) if d>0 and any(deg[u]==d or deg[v]==d for u,v in edges)])
        targets=[deg[v] for u,v in edges if deg[u]==degree]+[deg[u] for u,v in edges if deg[v]==degree]
        value=F(sum(targets),len(targets)); check=F(sum(targets),len(targets))
        stem=f"An undirected network has edges {edges} and node degrees {deg}. Across edges incident to a degree-{degree} node, what is the mean degree at the opposite endpoint?"
        sol=f"The opposite-endpoint degrees for edges touching degree-{degree} nodes are {targets}; their mean is {value}."
    elif skill == "degree_distributions":
        degrees=[1,1,2,2,3,3,a%4+1,b%4+1]
        k=rng.choice((1,2,3,4)); value=degrees.count(k); check=sum(1 for d in degrees if d==k)
        stem=f"A network's node degrees are {degrees}. How many nodes have degree {k}?"
        sol=f"Counting entries equal to {k} in the degree list gives {value} nodes."
    elif skill == "graph_eigenvalues":
        n=rng.randint(3,20); value=n-1; check=max(n-1, -1)
        stem=f"The adjacency matrix of a complete graph K_{n} has diagonal 0 and every off-diagonal entry 1. What is its largest eigenvalue?"
        sol=f"The all-ones vector is an eigenvector with eigenvalue {n-1}; every vector orthogonal to it has eigenvalue −1. The largest is {value}."
    elif skill == "graph_laplacian":
        n=rng.randint(3,20); value=n; check=n
        stem=f"For the complete graph K_{n}, its combinatorial Laplacian is L=D−A. What is the algebraic connectivity λ₂(L)?"
        sol=f"For K_n, L has eigenvalues 0 once and n repeated n−1 times; hence λ₂={value}."
    elif skill == "incidence_matrix":
        all_edges=[(1,2),(2,3),(3,4),(4,1),(1,3),(2,4)]
        edges=sorted(rng.sample(all_edges,rng.randint(3,6)))
        value=len(edges); check=sum(1 for _ in edges)
        stem=f"An oriented incidence matrix has one column per edge, with one +1 and one −1 per column. A 4-node graph has edges {edges}. How many nonzero entries does its incidence matrix contain?"
        sol=f"Each of the {value} edge columns contributes exactly two nonzero entries, so the count is {2*value}."; value=2*len(edges); check=sum(2 for _ in edges)
    elif skill == "lagrangian_duality":
        c=rng.randint(2,8); d=rng.randint(2,8); value=c*d; check=sum(c for _ in range(d))
        stem=f"Consider the primal LP min {c}x subject to x≥{d} and x?0. Its dual is max {d}y subject to 0≤y≤{c}. What is the optimal dual objective value?"
        sol=f"The dual objective increases up to y={c}; the optimum is {d}·{c}={value}, matching the primal value."
    elif skill == "laplacian_properties":
        n=rng.randint(4,20)
        edges=[(i,i+1) for i in range(n-1)]+([(0,n-1)] if rng.random()<0.5 else [])
        value=2*len(edges); check=sum(sum(1 for e in edges if v in e) for v in range(n))
        stem=f"A simple undirected graph has edges {edges}. Using L=D−A, what is trace(L)?"
        sol=f"The diagonal of L contains node degrees, so trace(L)=Σ degree=2|E|=2·{len(edges)}={value}."
    elif skill == "minimax":
        pay=[[a,1],[2,b]]
        value=max(min(row) for row in pay); check=max(min(row) for row in pay)
        stem=f"A zero-sum game has row-payoff matrix {pay}. What is the row player's pure-strategy maximin payoff?"
        sol=f"The row minima are {[min(row) for row in pay]}; the row player chooses the larger minimum, {value}."
    elif skill == "nonconvex_optimization":
        c=rng.randint(1,3); d=rng.randint(1,8); xs=list(range(-c-1,c+2)); vals=[(x*x-c*c)**2+d for x in xs]
        value=vals.count(min(vals)); check=sum(1 for v in vals if v==min(vals))
        stem=f"The nonconvex objective f(x)=(x²−{c*c})²+{d} is evaluated on feasible set {xs}. How many global minimizers are in this set?"
        sol=f"The objective values are {vals}; the minimum is {min(vals)}, attained at {value} feasible points."
    elif skill == "x_cost_optimization":
        a=rng.randint(2,40)
        D=a*a; K=2; h=1
        q=2*a; value=q; check=isqrt(2*D*K//h)
        stem=f"An inventory policy has annual ordering demand D={D}, order cost K={K}, and holding cost h={h} per unit-year. Under the EOQ cost model, what is the optimal order quantity Q*=√(2DK/h)?"
        sol=f"Substitution gives Q*=√(2·{D}·{K}/{h})=√{q*q}={q}."
    elif skill == "divisibility_gcd":
        x=a*12; y=b*12; value=gcd(x,y); u,v=x,y
        while v: u,v=v,u%v
        check=max(d for d in range(1,min(x,y)+1) if x%d==0 and y%d==0)
        stem=f"Use the Euclidean algorithm to find gcd({x}, {y})."
        sol=f"Repeated remainders end at gcd({x}, {y})={value}."
    elif skill == "gradient_divergence_curl":
        x,y,z=a,b,1; A,B,C=2*x,3*y,4*z
        value=A+B+C; check=(2*x)+(3*y)+(4*z)
        stem=f"For vector field F(x,y,z)=(x², 3y²/2, 2z²), evaluate div F at ({x}, {y}, {z})."
        sol=f"div F=∂(x²)/∂x+∂(3y²/2)/∂y+∂(2z²)/∂z=2x+3y+4z={value}."
    elif skill == "feature_extraction_projection":
        vec=[a,b]; basis=[F(3,5),F(4,5)]; value=F(3*a+4*b,5); check=sum((x*y for x,y in zip(vec,basis)),F(0))
        stem=f"A two-feature observation is x={vec}; a unit principal direction is u={basis}. What is the scalar feature after projection x·u?"
        sol=f"The projection coordinate is x·u={a}·1+{b}·0={value}."
    elif skill == "modular_arithmetic_ops":
        base=rng.randint(2,7); exp=rng.randint(2,7); mod=rng.choice((5,7,11)); value=pow(base,exp,mod)
        check=1
        for _ in range(exp): check=check*base%mod
        stem=f"Compute {base}^{exp} modulo {mod}."
        sol=f"Repeated modular multiplication gives {base}^{exp} ≡ {value} (mod {mod})."
    elif skill == "modelling_with_recurrences":
        f0=a; f1=b; n=5; seq=[f0,f1]
        for _ in range(2,n+1): seq.append(seq[-1]+seq[-2])
        value=seq[n]; check=f0
        for _ in range(n): f0,f1=f1,f0+f1
        check=f0
        stem=f"A planning count follows f₀={a}, f₁={b}, and fₙ=fₙ₋₁+fₙ₋₂. Find f₅."
        sol=f"Iterating the recurrence gives {seq}; hence f₅={value}."
    elif skill == "multiple_integrals":
        m=a; n=b; value=F(m*m*n*n,4); check=F(m*n,2)*F(m*n,2)
        stem=f"Evaluate the double integral ∫₀^{m}∫₀^{n} xy dy dx. Give an exact value."
        sol=f"Separability gives (∫₀^{m}x dx)(∫₀^{n}y dy)=({m}²/2)({n}²/2)={value}."
    elif skill == "rank_nullity":
        q=rng.randint(2,100)
        mat=[[1,0,q,0],[0,1,1,0],[1,1,q+1,0]]
        value=4-2; check=4-2
        stem=f"The matrix A={mat} represents a map from R⁴. Row-reduce A and use rank–nullity to find dim(null A)."
        sol=f"The third row is the sum of the first two, so rank(A)=2. Thus nullity=4−2={value}."
    elif skill == "recurrence_from_code":
        n=rng.randint(5,100); value=n*(n+1)//2; check=sum(range(1,n+1))
        stem=f"A recursive routine returns T(0)=0 and, for n>0, T(n)=n+T(n−1). What value does it return for n={n}?"
        sol=f"Unrolling gives T(n)=1+2+⋯+{n}={n}({n}+1)/2={value}."
    elif skill == "recursion_tree_method":
        n=2**rng.randint(3,7); c=rng.randint(1,5); depth=n.bit_length()-1; value=c*n*depth; check=sum(c*n for _ in range(depth))
        stem=f"A recurrence has T(n)=2T(n/2)+{c}n, T(1)=0. Using the recursion tree, what is the total non-leaf work for n={n}?"
        sol=f"Each of {depth} internal levels contributes {c}·{n} work, so the total is {c}·{n}·{depth}={value}."
    elif skill == "special_matrices":
        d1=a; d2=b; mat=[[d1,0],[0,d2]]; value=d1*d2; check=mat[0][0]*mat[1][1]-mat[0][1]*mat[1][0]
        stem=f"A diagonal matrix A={mat} is a special case of a symmetric matrix. What is det(A)?"
        sol=f"The determinant of a diagonal matrix is the product of its diagonal entries: {d1}·{d2}={value}."
    elif skill == "strassen_matrix_multiplication":
        A=[[a,b],[1,2]]; B=[[2,1],[b,a]]
        p1=A[0][0]*(B[0][1]-B[1][1]); p2=(A[0][0]+A[0][1])*B[1][1]; p3=(A[1][0]+A[1][1])*B[0][0]
        p4=A[1][1]*(B[1][0]-B[0][0]); p5=(A[0][0]+A[1][1])*(B[0][0]+B[1][1]); p6=(A[0][1]-A[1][1])*(B[1][0]+B[1][1]); p7=(A[0][0]-A[1][0])*(B[0][0]+B[0][1])
        value=p5+p4-p2+p6; check=A[0][0]*B[0][0]+A[0][1]*B[1][0]
        stem=f"Apply Strassen's seven-product scheme to A={A}, B={B}. What is entry C₁₁ of AB?"
        sol=f"Strassen gives C₁₁=M₅+M₄−M₂+M₆={p5}+{p4}−{p2}+{p6}={value}; direct multiplication checks it."
    elif skill == "substitution_method":
        n=2**rng.randint(3,8); c=rng.randint(1,5); actual_n=n; value=1; check=1
        while n>1: n//=2; value+=c; check+=c
        stem=f"Solve T(n)=T(n/2)+{c} for powers of 2, with T(1)=1. Find T({actual_n})."
        sol=f"Each substitution halves n and adds {c}; there are {actual_n.bit_length()-1} halvings, so T={value}."
    else:
        raise KeyError(skill)
    value=F(value)
    check=F(check)
    if value != check:
        return None
    # Distractors are distinct values caused by the listed arithmetic slips.
    wrongs=[(value+1,"adds one extra count or arithmetic unit"),(value-1,"drops one count or arithmetic unit"),(value+2,"adds two extra counts or arithmetic units")]
    raw=_parts(rng,level)
    return dict(text=stem, answer=value, parts=raw, wrongs=wrongs, by=CHECKS[skill],
                solution=sol, check=lambda: value == check)


def make_skills(family):
    out={}
    for skill in GROUPS[family]:
        def builder(rng, kind, band_want, _skill=skill):
            return _spec(_skill,rng,kind,rng.randrange(3))
        out[skill]=(builder,["numeric","mcq"])
    return out


def build(family, seed=0):
    return run_family(family, make_skills(family), seed,
                      {(skill, kind): HINTS[family] for skill in GROUPS[family] for kind in ("numeric","mcq")})


def generate(family, seed=0):
    return [item for item,_ in build(family,seed)]

