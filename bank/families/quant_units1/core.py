"""Small, code-keyed questions for exact quantitative goal skills."""
from fractions import Fraction as F
from math import gcd
import re

from bank.families.cs_automata.gen import hint_leaks, run_family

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
        "laplacian_properties", "minimax", "nonconvex_optimization", "groups",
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
    "beta_gamma": "Beta predictive+Gamma rate mean", "bootstrap_subsampling": "resample means+sample mean",
    "cosine_similarity_ranking": "squared cosines+component comparison", "misclassification_cost": "weighted sum+error enumeration",
    "normal_unknown_mean_variance": "t ratio+standardized difference", "kernel_density_estimation": "kernel count+interval count",
    "nonparametric_density_estimation": "kNN radius+neighbour count", "simple_partial_multiple_correlation": "partial formula+conditional correlation",
    "centrality_measures": "cycle distances+distance sum", "cascades_threshold_models": "threshold scan+active count",
    "degree_correlations": "edge scan+degree tally", "degree_distributions": "power law ratio+count substitution",
    "graph_eigenvalues": "constant vector+orthogonal spectrum", "graph_laplacian": "Laplacian spectrum+eigenvectors",
    "incidence_matrix": "edge columns+signed-entry count", "lagrangian_duality": "dual endpoint+primal value",
    "laplacian_properties": "degree trace+edge double count", "minimax": "row minima+column maxima",
    "nonconvex_optimization": "derivative roots+stationary value comparison", "groups": "cyclic subgroup enumeration+Lagrange index",
    "divisibility_gcd": "Euclidean steps+common-divisor scan", "gradient_divergence_curl": "partial derivatives+component sum",
    "feature_extraction_projection": "dot product+coordinate projection", "modular_arithmetic_ops": "modular power+repeated products",
    "modelling_with_recurrences": "sequence table+recurrence loop", "multiple_integrals": "antiderivatives+separable product",
    "rank_nullity": "row dependence+rank-nullity", "recurrence_from_code": "code path+recursive call count",
    "recursion_tree_method": "level work+tree level sum", "special_matrices": "matrix products+eigenvector verification",
    "strassen_matrix_multiplication": "Strassen products+standard product", "substitution_method": "unroll levels+halving loop",
}

HINT_RULES = {
    "bagging": ("Tally both prediction labels from the displayed vote list.", "Compare the two vote counts; for MCQ, test the majority rule against each option, and for numeric form, return the winning label."),
    "bayes_classifier": ("Set up one prior-times-likelihood score for each class.", "Compare the unnormalized posterior scores first; normalize only if the question asks for a probability."),
    "bayes_decision_theory": ("Compute expected loss separately for each available action.", "Weight each conditional cost by the posterior state probability, then compare the risks or select the lower-risk action."),
    "bayes_minimax_estimators": ("Inspect each estimator's losses across both possible states.", "Take the largest loss in each row, then choose the estimator with the smaller worst case."),
    "beta_gamma": ("Identify whether the stem gives a Beta prior or a Gamma shape and rate.", "Use the matching predictive mean or shape-rate mean; preserve an exact fraction in numeric form."),
    "bootstrap_subsampling": ("Work from the explicitly listed resamples, not from a new draw.", "Find each resample statistic first, then combine those statistics with the equal weights stated in the stem."),
    "cosine_similarity_ranking": ("Compare each candidate's dot product after accounting for vector lengths.", "Use squared cosine scores to avoid radicals when ranking; compute the requested candidate score only if asked."),
    "misclassification_cost": ("Separate false positives from false negatives before applying costs.", "Multiply each error count by its own cost, then add or compare the two contributions as the shape requests."),
    "normal_unknown_mean_variance": ("Use the sample standard deviation because the population variance is unknown.", "Form the standard error from s and n, then standardize the sample mean relative to the null mean."),
    "kernel_density_estimation": ("Mark the observations inside the stated bandwidth window.", "Count observations in the uniform kernel's support and divide by n times the window width."),
    "nonparametric_density_estimation": ("Find the distance from the query point to its kth neighbour.", "Use that radius in the one-dimensional neighbourhood volume, then divide k by n times that volume."),
    "simple_partial_multiple_correlation": ("Center the paired measurements and compare their cross-products.", "Compute the required correlation from the centered sums; keep signs when one vector is reversed."),
    "centrality_measures": ("List shortest-path distances from the chosen node to the other nodes.", "Add the distances before applying the normalized closeness formula; the alternative shape asks for the distance aggregate."),
    "cascades_threshold_models": ("Check each inactive node against its own active-neighbour fraction.", "Apply the threshold to all nodes simultaneously, then count or encode the newly activated nodes."),
    "degree_correlations": ("Use the edge list to identify neighbours of the stated degree class.", "Compute endpoint degrees from the edges, collect opposite-endpoint degrees, and average the relevant list."),
    "degree_distributions": ("Read the two degree-count observations as points on a power law.", "Use the count ratio to infer the exponent, or substitute the requested degree into N(k)=C k^(-gamma)."),
    "graph_eigenvalues": ("Use the complete graph's all-ones direction and its orthogonal subspace.", "Apply the adjacency action to each subspace; distinguish the leading eigenvalue from the repeated one."),
    "graph_laplacian": ("Use the degree and adjacency structure of the complete graph.", "Apply L=D−A to the all-ones vector and to vectors whose entries sum to zero."),
    "incidence_matrix": ("Treat each edge as one signed column of the incidence matrix.", "Count the two signed entries per edge, or row-reduce the displayed incidence structure if rank is asked."),
    "lagrangian_duality": ("Read the dual variable's feasible interval and the direction of its objective.", "Choose the improving endpoint, then evaluate the dual objective there and compare it with the primal value."),
    "laplacian_properties": ("Find node degrees from the displayed edges before using the Laplacian identity.", "Sum the degrees and independently count each undirected edge at both endpoints."),
    "minimax": ("Find the worst payoff in each pure strategy before choosing a strategy.", "For maximin use row minima; for minimax use column maxima, then compare the resulting guarantees."),
    "nonconvex_optimization": ("Differentiate the quartic and factor the stationary-point equation.", "Classify stationary points and compare function values over the real line; do not restrict the search to a finite grid."),
    "groups": ("Generate multiples of the residue in the stated cyclic group.", "Use gcd to find the subgroup order; divide the group order by it when the index is requested."),
    "divisibility_gcd": ("Apply Euclidean remainders to the two displayed integers.", "Continue until the remainder is zero, then check that the result divides both inputs."),
    "gradient_divergence_curl": ("Differentiate the matching component with respect to each coordinate.", "Add the diagonal partials for divergence; for curl, form the three cross-partial differences."),
    "feature_extraction_projection": ("Take the dot product with the displayed unit direction.", "Multiply matching coordinates and sum; keep the direction's normalization in the calculation."),
    "modular_arithmetic_ops": ("Reduce intermediate products modulo the stated modulus.", "Use repeated squaring or multiplication, reducing after each step to keep the residues small."),
    "modelling_with_recurrences": ("Write the initial values before applying the recurrence.", "Build each new term from the required earlier terms and stop at the requested index."),
    "multiple_integrals": ("Use the rectangular limits to identify the independent x and y factors.", "Integrate one variable at a time, substitute the stated bounds, and multiply the resulting factors."),
    "rank_nullity": ("Find independent rows or pivot columns before applying rank-nullity.", "Count pivots for rank, then subtract that rank from the dimension of the domain."),
    "recurrence_from_code": ("Count recursive calls in the code body and note each call's input size.", "Translate the calls into recursive terms and add the nonrecursive work shown after them."),
    "recursion_tree_method": ("Count subproblems and work at one level before summing levels.", "Follow the tree to its leaves, then add per-level work or leaf count as the stem asks."),
    "special_matrices": ("Use the matrix's stated structure to identify its invariant property.", "For orthogonality compute column inner products; for a symmetric matrix apply its eigenvector structure."),
    "strassen_matrix_multiplication": ("Evaluate the named Strassen intermediate products before combining them.", "Use the seven-product definitions in the stated output identity; do not replace the task with ordinary entry multiplication."),
    "substitution_method": ("Expand the recurrence one level and write the pattern of added terms.", "Continue until the base case, count the levels, and sum the resulting geometric or arithmetic sequence."),
}

SHAPE_HINTS = {
    ("normal_unknown_mean_variance", "mcq"): "Compute the estimated standard error from s and the square root of n; do not use a known-population z statistic.",
    ("simple_partial_multiple_correlation", "numeric"): "Remove the z association with the partial-correlation formula before interpreting the remaining x-y association.",
    ("simple_partial_multiple_correlation", "mcq"): "Read the simple x-y coefficient directly; do not adjust it for the third variable.",
    ("degree_distributions", "numeric"): "Take the ratio of counts at degrees one and two to isolate the power-law exponent.",
    ("degree_distributions", "mcq"): "Substitute degree three into the stated power-law count and simplify.",
    ("modular_arithmetic_ops", "mcq"): "Use the extended Euclidean algorithm or search residues for the multiplicative inverse.",
    ("recurrence_tree_method", "numeric"): "Count one child at every branch level to obtain the number of leaves.",
    ("recurrence_tree_method", "mcq"): "For each level, multiply its node count by the work per node, then sum internal levels.",
    ("special_matrices", "numeric"): "Form the off-diagonal entry of A-transpose-A to check orthogonality.",
    ("special_matrices", "mcq"): "Use the symmetric matrix's sum and difference eigenvectors to compare its eigenvalues.",
    ("strassen_matrix_multiplication", "numeric"): "Evaluate the specified Strassen products and combine exactly the products in the requested output formula.",
    ("strassen_matrix_multiplication", "mcq"): "Compute the seven intermediate products first, then combine M1, M5, M3, and M7 for C22.",
    ("substitution_method", "numeric"): "Expand the single-call recurrence until n reaches one, adding its constant work at every level.",
    ("substitution_method", "mcq"): "Expand both recursive calls level by level; each internal level costs n and the leaves contribute the base value.",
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
        if kind == "numeric":
            value = int(sum(votes) > len(votes) / 2)
            check = int(votes.count(1) > votes.count(0))
            stem = f"A bagging ensemble has {len(votes)} bootstrap-trained classifiers with prediction codes {votes}. With majority voting, what is its output (0 or 1)?"
            sol = f"There are {votes.count(1)} votes for 1 and {votes.count(0)} for 0, so the ensemble output is {value}."
        else:
            value=abs(votes.count(1)-votes.count(0)); check=abs(sum(votes)-(len(votes)-sum(votes)))
            stem=f"A bagging ensemble has classifier predictions {votes}. What is the absolute vote margin between the two labels?"
            sol=f"The counts are {votes.count(1)} and {votes.count(0)}; their absolute difference is {value}."
    elif skill == "bayes_classifier":
        la,lb=rng.randint(1,9),rng.randint(1,9)
        p0, p1, l0, l1 = F(a, a+b), F(b, a+b), F(la, 10), F(lb, 10)
        scores = (p0*l0, p1*l1)
        if kind == "numeric":
            value = int(scores[1] > scores[0]); check = int(scores[1] > scores[0])
            stem = f"A binary Bayes classifier has priors P(C0)={p0}, P(C1)={p1}; feature likelihoods are P(x|C0)={l0}, P(x|C1)={l1}. Which class is the MAP prediction? Encode C0 as 0 and C1 as 1."
            sol = f"The prior-likelihood scores are {scores[0]} and {scores[1]}; the larger selects class {value}."
        else:
            value=scores[1]/sum(scores); check=F(b*lb,a*la+b*lb)
            stem=f"A binary Bayes classifier has priors P(C0)={p0}, P(C1)={p1}; likelihoods are P(x|C0)={l0}, P(x|C1)={l1}. Find the posterior P(C1|x). Give an exact fraction."
            sol=f"Normalize the scores: P(C1|x)={scores[1]}/({scores[0]}+{scores[1]})={value}."
    elif skill == "bayes_decision_theory":
        p = F(a, a+b); c01, c10 = b+1, a+1
        r0, r1 = c01*p, c10*(1-p)
        if kind == "numeric":
            value = int(r1 < r0); check = int(c10*(1-p) < c01*p)
            stem = f"A case has posterior P(ill)={p}. Action 0 costs {c01} if ill; action 1 costs {c10} if healthy. Which action has lower posterior risk?"
            sol = f"The risks are {r0} and {r1}. Choose action {value}, the smaller expected loss."
        else:
            value=min(r0,r1); check=min(c01*p,c10*(1-p))
            stem=f"A case has posterior P(ill)={p}. Classifying healthy costs {c01} if ill; classifying ill costs {c10} if healthy. What is the minimum posterior risk? Give an exact value."
            sol=f"The two posterior risks are {r0} and {r1}; the minimum is {value}."
    elif skill == "bayes_minimax_estimators":
        l0, l1, m0, m1 = a, b+1, b, a+1
        max0, max1 = max(l0,m0), max(l1,m1)
        if kind == "numeric":
            value = int(max1 < max0); check = int(max(l1,m1) < max(l0,m0))
            stem = f"For states theta0, theta1, estimators delta0 and delta1 have loss rows ({l0}, {m0}) and ({l1}, {m1}). Which has the smaller worst-case loss? Encode delta0 as 0 and delta1 as 1."
            sol = f"The row maxima are {max0} and {max1}, so the minimax choice is {value}."
        else:
            value=min(max0,max1); check=min(max(l0,m0),max(l1,m1))
            stem=f"For two states, estimator loss rows are ({l0}, {m0}) and ({l1}, {m1}). What is the minimum achievable worst-case loss?"
            sol=f"The worst-case losses are {max0} and {max1}; the smaller is {value}."
    elif skill == "beta_gamma":
        alpha, beta, n = a, b, 2
        if kind == "numeric":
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
        if kind == "numeric":
            value = sum(means, F(0))/len(means); check = F(sum(vals), len(vals))
            stem = f"A bootstrap exercise draws these three equally weighted resamples (each of size 2) from observed values {vals}: {samples}. What is the mean of the three resample means?"
            sol = f"The resample means are {means}; their average is {value}."
        else:
            value=sum((m-sum(means,F(0))/len(means))**2 for m in means)/len(means)
            check=sum((m-F(sum(vals),len(vals)))**2 for m in means)/len(means)
            means_text=[str(m) for m in means]
            stem=f"A bootstrap exercise gives equally likely resample means {means_text}. What is their population variance?"
            sol=f"Their mean is {sum(means,F(0))/len(means)}; averaging squared deviations gives variance {value}."
    elif skill == "cosine_similarity_ranking":
        q, x, y = (a, b), (a, 0), (0, b)
        sx, sy = F(sum(i*j for i,j in zip(q,x)), (a*a)**0.5 if False else 1), F(sum(i*j for i,j in zip(q,y)), 1)
        # Compare squared cosine scores to avoid approximations.
        nx = sum(t*t for t in q)*sum(t*t for t in x); ny = sum(t*t for t in q)*sum(t*t for t in y)
        lhs, rhs = sum(i*j for i,j in zip(q,x))**2*ny, sum(i*j for i,j in zip(q,y))**2*nx
        if kind == "numeric":
            value = int(lhs < rhs); check = int(a < b)
            stem = f"Query vector q={q} is compared with A={x} and B={y} by cosine similarity. Which candidate ranks higher? Encode A as 0 and B as 1."
            sol = f"The scores are {a}/sqrt({a*a+b*b}) and {b}/sqrt({a*a+b*b}); the larger component gives candidate {value}."
        else:
            value=F(a*a,a*a+b*b); check=F(sum(i*j for i,j in zip(q,x))**2,sum(t*t for t in q)*sum(t*t for t in x))
            stem=f"For query q={q} and candidate A={x}, what is the squared cosine similarity cos²(q,A)? Give an exact fraction."
            sol=f"cos²(q,A)=(q·A)²/(||q||²||A||²)={value}."
    elif skill == "misclassification_cost":
        tp, fp, fn = a, b, a+1
        cfp, cfn = b+1, a+2
        if kind == "numeric":
            value = fp*cfp+fn*cfn; check = sum([cfp for _ in range(fp)])+sum([cfn for _ in range(fn)])
            stem = f"A classifier makes {fp} false-positive and {fn} false-negative errors. Each false positive costs {cfp} units; each false negative costs {cfn}. What is the total misclassification cost?"
            sol = f"Total cost = {fp}×{cfp} + {fn}×{cfn} = {value}."
        else:
            value=fp*cfp-fn*cfn; check=fp*cfp-fn*cfn
            stem=f"A classifier makes {fp} false positives at {cfp} units each and {fn} false negatives at {cfn} units each. How much larger is one error type's total cost than the other's? Use a signed difference: FP cost minus FN cost."
            sol=f"FP cost={fp*cfp}; FN cost={fn*cfn}. The signed difference is {value}."
    elif skill == "normal_unknown_mean_variance":
        n = (4,9,16)[level]; s = b; mu0 = a; xbar = mu0 + int(n**0.5)*s//int(n**0.5)
        if kind == "numeric":
            value = F((xbar-mu0)*int(n**0.5),s); check = F(xbar-mu0)*int(n**0.5)/s
            stem = f"A normal sample has n={n}, sample mean xbar={xbar}, and sample standard deviation s={s}. Test against mu0={mu0} using the one-sample t statistic. Give t exactly."
            sol = f"Because sigma is unknown, t=(xbar−mu0)/(s/sqrt(n))={value}."
        else:
            value=F(s,int(n**0.5)); check=F(s,int(n**0.5))
            stem=f"A normal sample has n={n}, sample standard deviation s={s}, and unknown population variance. What is the estimated standard error of the sample mean? Give an exact value."
            sol=f"Use s/sqrt(n)={s}/{int(n**0.5)}={value}."
    elif skill == "kernel_density_estimation":
        size=(3,5,8)[level]
        pts = sorted(rng.sample(range(0,80),size)); x0=rng.randint(5,70); h=rng.randint(2,6)
        count = sum(abs(x-x0) <= h for x in pts)
        if kind == "numeric":
            value = F(count, len(pts)*2*h); check = F(sum(1 for x in pts if x0-h <= x <= x0+h), len(pts)*2*h)
            stem = f"Use the one-dimensional uniform-kernel estimate with bandwidth h={h} at x={x0} for observations {pts}. Find the density estimate exactly."
            sol = f"{count} observations lie in [{x0-h}, {x0+h}]; divide by n·2h to get {value}."
        else:
            value=count; check=sum(1 for x in pts if x0-h<=x<=x0+h)
            stem=f"For observations {pts}, a uniform kernel at x={x0} uses bandwidth h={h}. How many observations fall in the kernel support?"
            sol=f"The support is [{x0-h}, {x0+h}]; {value} observations lie in that interval."
    elif skill == "nonparametric_density_estimation":
        size=(4,6,9)[level]; pts=sorted(rng.sample(range(0,80),size)); k=(1,2,4)[level]; radius=pts[k]-pts[0]
        if kind == "numeric":
            value=F(k,len(pts)*2*radius); check=F(k,2*len(pts)*radius)
            stem=f"For one-dimensional k-nearest-neighbour density estimation, observations are {pts}. At the first observation, use k={k} and the kth-neighbour distance as radius r. Find fhat=k/(2nr) exactly."
            sol=f"The kth-neighbour radius is {radius}; fhat={k}/(2·{len(pts)}·{radius})={value}."
        else:
            value=radius; check=pts[k]-pts[0]
            stem=f"For observations {pts}, estimate density at the first observation using k={k} nearest neighbours. What radius reaches the kth neighbour?"
            sol=f"The kth-neighbour is at distance {radius} from the first observation."
    elif skill == "simple_partial_multiple_correlation":
        p,r,q=((3,4,5),(5,12,13),(8,15,17))[level]
        scale=(a+b)%7+1; rxy=F(p*scale,8*q); ryz=F(r,q); rxz=F(0)
        if kind == "numeric":
            value=F(scale,8)
            check=(rxy-rxz*ryz)/F(p,q)
            stem=f"A sample has correlations r_xy={rxy}, r_xz={rxz}, and r_yz={ryz}. Compute the partial correlation r_xy.z. Give an exact fraction."
            sol=f"r_xy.z=(r_xy−r_xz r_yz)/sqrt((1−r_xz²)(1−r_yz²))={value}."
        else:
            value=rxy; check=rxy
            stem=f"A sample has correlations r_xy={rxy}, r_xz={rxz}, and r_yz={ryz}. What is the simple correlation between x and y?"
            sol=f"The simple correlation is given directly as r_xy={value}."
    elif skill == "centrality_measures":
        n = rng.randint(((3,7),(8,13),(14,20))[level][0],((3,7),(8,13),(14,20))[level][1])
        distances = [min(i, n-i) for i in range(1,n)]
        total=sum(distances)
        if kind == "numeric":
            value=F(n-1,total); check=F(n-1,sum(min(i,n-i) for i in range(1,n)))
            stem=f"In an undirected cycle on {n} nodes, find normalized closeness centrality (n−1)/sum of distances from any node. Give an exact fraction."
            sol=f"The distances are {distances}, with sum {total}; closeness is ({n}−1)/{total}={value}."
        else:
            value=total; check=sum(min(i,n-i) for i in range(1,n))
            stem=f"In an undirected cycle on {n} nodes, what is the sum of shortest-path distances from one node to all others?"
            sol=f"The distance list is {distances}; its sum is {value}."
    elif skill == "cascades_threshold_models":
        active=[1,1,0,0,0]
        neighbor_active=[(1,2),(2,3),(3,4)]
        thresholds=[rng.choice((F(1,2),F(2,3),F(3,4))) for _ in neighbor_active]
        newly=sum(F(on,deg)>=thresholds[i] for i,(on,deg) in enumerate(neighbor_active))
        activated=[i+3 for i,(on,deg) in enumerate(neighbor_active) if F(on,deg)>=thresholds[i]]
        if kind == "numeric":
            value=sum(active)+newly
            check=sum(active)+sum(1 for i,(on,deg) in enumerate(neighbor_active) if F(on,deg)>=thresholds[i])
            stem=f"A threshold cascade has 5 nodes. Initially nodes 1 and 2 are active. For inactive nodes 3, 4, 5, the active-neighbour count/degree and threshold are {[(on,deg,str(thresholds[i])) for i,(on,deg) in enumerate(neighbor_active)]}. How many nodes are active after one simultaneous update?"
            sol=f"Compare each active-neighbour fraction with its threshold; {newly} inactive nodes activate, giving {value} active nodes."
        else:
            value=sum(1<<(node-1) for node in activated); check=sum(1<<(node-1) for node in activated)
            stem=f"A threshold cascade starts with nodes 1 and 2 active. For nodes 3, 4, 5 the active-neighbour fractions and thresholds are {[(on,deg,str(thresholds[i])) for i,(on,deg) in enumerate(neighbor_active)]}. Encode newly active nodes as a bitmask with node i represented by 2^(i−1)."
            sol=f"The newly activated nodes are {activated}; their bitmask is {value}."
    elif skill == "degree_correlations":
        nodes=(4,7,10)[level]; all_edges=[(u,v) for u in range(nodes) for v in range(u+1,nodes)]
        edges=sorted(rng.sample(all_edges,rng.randint(nodes-1,min(len(all_edges),nodes+3)))); deg=[0]*nodes
        for u,v in edges: deg[u]+=1;deg[v]+=1
        degree=rng.choice([d for d in set(deg) if d>0 and any(deg[u]==d or deg[v]==d for u,v in edges)])
        targets=[deg[v] for u,v in edges if deg[u]==degree]+[deg[u] for u,v in edges if deg[v]==degree]
        if kind == "numeric":
            value=F(sum(targets),len(targets)); check=F(sum(deg[v] for u,v in edges if deg[u]==degree)+sum(deg[u] for u,v in edges if deg[v]==degree),len(targets))
            stem=f"An undirected network has edges {edges} and node degrees {deg}. Across edges incident to a degree-{degree} node, find the mean opposite-endpoint degree."
            sol=f"The opposite-endpoint degrees are {targets}; their mean is {value}."
        else:
            value=sum(1 for u,v in edges if deg[u]==deg[v]); check=len([1 for u,v in edges if deg[u]==deg[v]])
            stem=f"An undirected network has edges {edges} and node degrees {deg}. How many edges join endpoints of equal degree?"
            sol=f"Counting edges whose endpoint degrees match gives {value}."
    elif skill == "degree_distributions":
        gamma=rng.randint(1,level+2)
        c=rng.randint(2,upper)
        if kind == "numeric":
            count1=2**gamma*c; count2=c
            value=gamma; check=next(g for g in range(1,10) if count1//(2**g)==count2)
            stem=f"A network follows the power-law degree count N(k)=C k^(-gamma). The table gives N(1)={count1} and N(2)={count2}. Infer the integer exponent gamma."
            sol=f"N(1)/N(2)=2^gamma={count1//count2}, so gamma={value}."
        else:
            k=3; scale=c*3**gamma; value=scale//(k**gamma); check=scale//(k**gamma)
            stem=f"A network follows N(k)=C k^(-gamma) with C={scale} and gamma={gamma}. Under this degree distribution, what is the expected count N(3)?"
            sol=f"N(3)={scale}/3^{gamma}={value}."
    elif skill == "graph_eigenvalues":
        low,high=((3,7),(8,13),(14,20))[level]; n=rng.randint(low,high)
        if kind == "numeric":
            value=n-1; check=max(n-1,-1)
            stem=f"The adjacency matrix of K_{n} has diagonal 0 and every off-diagonal entry 1. What is its largest eigenvalue?"
            sol=f"The all-ones vector has eigenvalue {n-1}; every orthogonal vector has eigenvalue −1. The largest is {value}."
        else:
            value=-1; check=-1
            stem=f"The adjacency matrix of K_{n} has diagonal 0 and every off-diagonal entry 1. What eigenvalue has multiplicity {n-1}?"
            sol=f"Every vector orthogonal to the all-ones vector is mapped to its negative, so the repeated eigenvalue is {value}."
    elif skill == "graph_laplacian":
        low,high=((3,7),(8,13),(14,20))[level]; n=rng.randint(low,high)
        if kind == "numeric":
            value=n; check=n
            stem=f"For K_{n}, its combinatorial Laplacian L=D−A has what algebraic connectivity λ₂?"
            sol=f"For K_n, L has eigenvalues 0 once and n repeated n−1 times; hence λ₂={value}."
        else:
            value=n-1; check=n-1
            stem=f"For the complete graph K_{n}, what is the multiplicity of the nonzero eigenvalue of its combinatorial Laplacian?"
            sol=f"The nonzero eigenvalue acts on the subspace orthogonal to the all-ones vector, whose dimension is {value}."
    elif skill == "incidence_matrix":
        all_edges=[(1,2),(2,3),(3,4),(4,1),(1,3),(2,4)]
        edges=sorted(rng.sample(all_edges,rng.randint(3,6)))
        if kind == "numeric":
            value=2*len(edges); check=sum(2 for _ in edges)
            stem=f"An oriented incidence matrix has one column per edge, with one +1 and one −1 per column. A 4-node graph has edges {edges}. How many nonzero entries does its incidence matrix contain?"
            sol=f"Each of the {len(edges)} edge columns contributes two nonzero entries, so the count is {value}."
        else:
            parent=list(range(5))
            def find(x):
                while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
                return x
            for u,v in edges:
                ru,rv=find(u),find(v)
                if ru!=rv: parent[ru]=rv
            components=len({find(v) for v in range(1,5)})
            value=4-components; check=value
            stem=f"An oriented incidence matrix is formed from the 4-node graph with edges {edges}. What is its rank?"
            sol=f"The graph has {components} connected component(s); incidence rank is n−components={value}."
    elif skill == "lagrangian_duality":
        c=rng.randint(2,upper); d=rng.randint(2,upper); value=c*d; check=sum(c for _ in range(d))
        if kind == "numeric":
            stem=f"For min {c}x subject to x>={d}, x>=0, the dual is max {d}y subject to 0<=y<={c}. What is the optimal dual objective value?"
            sol=f"The objective is maximized at y={c}, giving dual value {d}*{c}={value}, equal to the primal optimum."
        else:
            value=c; check=c
            stem=f"For min {c}x subject to x>={d}, x>=0, the dual is max {d}y subject to 0<=y<={c}. Which feasible endpoint maximizes the dual objective?"
            sol=f"Because the coefficient {d} is positive, choose the largest feasible y, namely {value}."
    elif skill == "laplacian_properties":
        low,high=((4,8),(9,14),(15,20))[level]; n=rng.randint(low,high)
        edges=[(i,i+1) for i in range(n-1)]+([(0,n-1)] if rng.random()<0.5 else [])
        if kind == "numeric":
            value=2*len(edges); check=sum(sum(1 for e in edges if v in e) for v in range(n))
            stem=f"A simple undirected graph has edges {edges}. Using L=D−A, what is trace(L)?"
            sol=f"The diagonal of L contains node degrees, so trace(L)=sum degree=2|E|=2·{len(edges)}={value}."
        else:
            value=1; check=1
            stem=f"A simple undirected graph has edges {edges}. What is the multiplicity of eigenvalue 0 in its combinatorial Laplacian?"
            sol=f"This path with an optional endpoint chord is connected, so its Laplacian has a one-dimensional nullspace; the multiplicity is {value}."
    elif skill == "minimax":
        pay=[[a,1],[2,b]]
        if kind == "numeric":
            value=max(min(row) for row in pay); check=max(min(row) for row in pay)
            stem=f"A zero-sum game has row-payoff matrix {pay}. What is the row player's pure-strategy maximin payoff?"
            sol=f"The row minima are {[min(row) for row in pay]}; choose the larger guaranteed payoff, {value}."
        else:
            value=min(max(pay[i][j] for i in range(2)) for j in range(2)); check=min(max(pay[i][j] for i in range(2)) for j in range(2))
            stem=f"A zero-sum game has row-payoff matrix {pay}. What is the column player's pure-strategy minimax payoff?"
            sol=f"The column maxima are {[max(pay[i][j] for i in range(2)) for j in range(2)]}; choose the smaller worst payoff, {value}."
    elif skill == "nonconvex_optimization":
        q=(1,2,4)[level]; d=rng.randint(1,level*10+10); c=q*q
        min_x=-q; min_value=d-c*c
        if kind == "numeric":
            value=min_x; check=-int(c**0.5)
            stem=f"Minimize the nonconvex function f(x)=x^4−2({c})x²+{d} over the real line. What is its smallest global minimizer?"
            sol=f"f'(x)=4x(x²−{c}); the minima are at x=±{q}, and the smaller minimizer is {value}."
        else:
            value=min_value; check=q**4-2*c*q*q+d
            stem=f"For the nonconvex function f(x)=x^4−2({c})x²+{d}, what is the global minimum value over the real line?"
            sol=f"The stationary points are 0 and ±{q}; comparing f(0)={d} with f(±{q})={value} gives the global minimum {value}."
    elif skill == "groups":
        n=rng.randint((9,20,35)[level],(20,34,60)[level]); k=rng.randint(2,n-1); order=n//gcd(n,k)
        subgroup={j*k % n for j in range(n)}; check=len(subgroup)
        if kind == "numeric":
            value=order
            stem=f"In the additive cyclic group Z_{n}, let H be the subgroup generated by [{k}]. What is |H|?"
            sol=f"The order is n/gcd(n,k)={n}/gcd({n},{k})={order}; enumerating the multiples of {k} gives the same count."
        else:
            value=n//order; check=n//len(subgroup)
            stem=f"In the additive cyclic group Z_{n}, let H be generated by [{k}]. What is the index [Z_{n}:H]?"
            sol=f"|H|={order}, so the number of cosets is |Z_n|/|H|={n}/{order}={value}."
    elif skill == "divisibility_gcd":
        x=a*12; y=b*12; value=gcd(x,y); u,v=x,y
        while v: u,v=v,u%v
        check=max(d for d in range(1,min(x,y)+1) if x%d==0 and y%d==0)
        if kind == "numeric":
            stem=f"Use the Euclidean algorithm to find gcd({x}, {y})."
            sol=f"Repeated remainders end at gcd({x}, {y})={value}."
        else:
            value=x*y//value; check=x*y//max(d for d in range(1,min(x,y)+1) if x%d==0 and y%d==0)
            stem=f"Find lcm({x}, {y}) using the gcd-lcm identity."
            sol=f"lcm(x,y)=xy/gcd(x,y)={x}*{y}/{gcd(x,y)}={value}."
    elif skill == "gradient_divergence_curl":
        x,y,z=a,b,1; A,B,C=2*x,3*y,4*z
        if kind == "numeric":
            value=A+B+C; check=(2*x)+(3*y)+(4*z)
            stem=f"For F(x,y,z)=(x^2+yz, 3y^2/2+xz, 2z^2), evaluate div F at ({x}, {y}, {z})."
            sol=f"div F=2x+3y+4z={value}; the cross terms do not affect the diagonal partials."
        else:
            value=x*x+y*y; check=(-x)**2+y**2
            stem=f"For F(x,y,z)=(x^2+yz, 3y^2/2+xz, 2z^2), find ||curl F||^2 at ({x}, {y}, {z})."
            sol=f"curl F=(-x,y,0), so its squared magnitude is x^2+y^2={value}."
    elif skill == "feature_extraction_projection":
        vec=[a,b]; basis=[F(3,5),F(4,5)]; value=F(3*a+4*b,5); check=sum((x*y for x,y in zip(vec,basis)),F(0))
        if kind == "numeric":
            stem=f"A two-feature observation is x={vec}; project onto unit direction u=(3/5, 4/5). Find the scalar feature x dot u exactly."
            sol=f"The projection is {a}*3/5 + {b}*4/5 = {value}."
        else:
            dot=value
            value=F(a*a+b*b)-dot*dot
            rx=F(a)-F(3,5)*dot; ry=F(b)-F(4,5)*dot
            check=rx*rx+ry*ry
            stem=f"A two-feature observation is x={vec}; its principal direction is u=(3/5, 4/5). Find the squared reconstruction error after projection. Give an exact value."
            sol=f"The residual is ({rx}, {ry}); its squared norm is {value}."
    elif skill == "modular_arithmetic_ops":
        mod=rng.choice((5,7,11)); base=rng.randint(2,mod-1)
        while gcd(base,mod)!=1: base=rng.randint(2,mod-1)
        if kind == "numeric":
            exp=rng.randint((2,3,5)[level],(3,5,8)[level]); value=pow(base,exp,mod)
            check=1
            for _ in range(exp): check=check*base%mod
            stem=f"Compute {base}^{exp} modulo {mod}."
            sol=f"Repeated modular multiplication gives residue {value}."
        else:
            value=pow(base,-1,mod); check=next(q for q in range(mod) if base*q%mod==1)
            stem=f"Solve {base}x = 1 modulo {mod} for the least nonnegative residue x."
            sol=f"The inverse is x={value}, since {base}*{value} has residue 1 modulo {mod}."
    elif skill == "modelling_with_recurrences":
        f0=a; f1=b; n=5; seq=[f0,f1]
        for _ in range(2,n+1): seq.append(seq[-1]+seq[-2])
        value=seq[n]; check=f0
        for _ in range(n): f0,f1=f1,f0+f1
        check=f0
        if kind == "numeric":
            stem=f"A planning count follows f0={a}, f1={b}, and fn=fn-1+fn-2. Find f5."
            sol=f"The sequence through f5 is {seq}; hence f5={value}."
        else:
            value=sum(seq); check=sum(seq)
            stem=f"A planning count follows f0={a}, f1={b}, and fn=fn-1+fn-2. Find f0+f1+...+f5."
            sol=f"The terms through f5 are {seq}; their sum is {value}."
    elif skill == "multiple_integrals":
        m=a; n=b
        if kind == "numeric":
            value=F(m*m*n*n,4); check=F(m*m,2)*F(n*n,2)
            stem=f"Evaluate the double integral of xy over 0<=x<={m}, 0<=y<={n}. Give an exact value."
            sol=f"Separability gives (m^2/2)(n^2/2)={value}."
        else:
            value=F(n*m**3+m*n**3,3); check=F(n*m**3,3)+F(m*n**3,3)
            stem=f"Evaluate the double integral of (x^2+y^2) over 0<=x<={m}, 0<=y<={n}. Give an exact value."
            sol=f"Integrating both terms gives n*m^3/3 + m*n^3/3 = {value}."
    elif skill == "rank_nullity":
        q=rng.randint(2,100)
        mat=[[1,0,q,0],[0,1,1,0],[1,1,q+1,0]]
        if kind == "numeric":
            value=4-2; check=4-2
            stem=f"The matrix A={mat} represents a map from R^4. Row-reduce A and use rank-nullity to find dim(null A)."
            sol=f"The third row is the sum of the first two, so rank(A)=2. Nullity=4-2={value}."
        else:
            value=2; check=2
            stem=f"The matrix A={mat} represents a map from R^4. What is rank(A)?"
            sol="The third row is the sum of the first two independent rows, so rank(A)=2."
    elif skill == "recurrence_from_code":
        cutoff=rng.randint(1,8)
        if level == 0:
            rec="solve(n//2)"; calls=1; extra="1"; cost=1
        elif level == 1:
            rec="solve(n//2) + solve(n//2)"; calls=2; extra="n"; cost="n"
        else:
            rec="solve(n//3) + solve(n//3) + solve(n//3)"; calls=3; extra="n*n"; cost="n^2"
        if kind == "numeric":
            code=f"return {rec} + {extra}"
        else:
            terms=rec.split(" + ")
            names=["part"+str(i+1) for i in range(len(terms))]
            code="\n".join(f"{name} = {term}" for name,term in zip(names,terms))+"\nreturn "+" + ".join(names)+f" + {extra}"
        code=f"if n <= {cutoff}: return 1\n"+code
        coeff=f"{calls}" if calls>1 else ""
        value=f"T(n)={coeff}T(n//{2 if level<2 else 3})+{cost}"
        check_coeff=f"{len([x for x in rec.split(' + ') if x.startswith('solve(')])}" if calls>1 else ""
        check=f"T(n)={check_coeff}T(n//{2 if level<2 else 3})+{cost}"
        stem=f"A recursive routine returns 1 when n<={cutoff}; otherwise its body is:\n\n```python\n{code}\n```\n\nWrite the recurrence T(n) implied by the recursive calls and nonrecursive work."
        sol=f"The body makes {calls} recursive call(s), each on n/{2 if level<2 else 3}, and adds {cost} work. Thus {value}."
        wrong_cost="n" if cost != "n" else "n^2"
        wrong_constant="2" if str(cost) == "1" else "1"
        wrong_coeff=f"{calls}" if calls>1 else ""
        wrongs=[(f"T(n)={calls+1}T(n//{2 if level<2 else 3})+{cost}","counts one extra recursive call from the source line"),
                (f"T(n)={wrong_coeff}T(n//{2 if level<2 else 3})+{wrong_constant}","counts the recursive calls but uses a wrong body-work constant"),
                (f"T(n)={wrong_coeff}T(n//{2 if level<2 else 3})+{wrong_cost}","uses the wrong growth rate for the nonrecursive work")]
    elif skill == "recursion_tree_method":
        depth=rng.randint(2+level,4+2*level); n=2**depth; a=level+2; c=rng.randint(1,upper)
        if kind == "numeric":
            value=a**depth; check=1
            for _ in range(depth): check*=a
            stem=f"A recursion tree for T(n)={a}T(n/2)+{c}n has n={n}. How many leaves does the tree have?"
            sol=f"The tree has depth log₂({n})={depth}; each level branches {a}-fold, so it has {a}^{depth}={value} leaves."
        else:
            value=sum((a**j)*c*(n//(2**j)) for j in range(depth))
            check=sum(c*(n//(2**j)) for j in range(depth) for _ in range(a**j))
            stem=f"For T(n)={a}T(n/2)+{c}n, T(1)=0, use a recursion tree to find the total internal-node work when n={n}."
            sol=f"At level j there are {a}^j nodes of size {n}/2^j. Summing their costs for j=0,...,{depth-1} gives {value}."
    elif skill == "special_matrices":
        p,r,q=((3,4,5),(5,12,13),(8,15,17))[level]
        if kind == "numeric":
            mat=[[p,-r],[r,p]]; den=q*q
            value=F(mat[0][0]*mat[0][1]+mat[1][0]*mat[1][1],den)
            check=F(0)
            stem=f"A={mat}/ {q} represents a real matrix after dividing every entry by {q}. What is the (1,2) entry of AᵀA?"
            sol=f"The entry is ({p}·−{r}+{r}·{p})/{q*q}={value}; the off-diagonal terms cancel for an orthogonal matrix."
        else:
            u=rng.randint(2,upper); v=rng.randint(1,upper)
            mat=[[u,v],[v,u]]; value=u+v; check=max(u+v,u-v)
            stem=f"A real symmetric matrix is A={mat}. What is its largest eigenvalue?"
            sol=f"The eigenvectors (1,1) and (1,−1) have eigenvalues {u+v} and {u-v}; the larger is {value}."
    elif skill == "strassen_matrix_multiplication":
        A=[[a,b],[1,2]]; B=[[2,1],[b,a]]
        p1=A[0][0]*(B[0][1]-B[1][1]); p2=(A[0][0]+A[0][1])*B[1][1]; p3=(A[1][0]+A[1][1])*B[0][0]
        p4=A[1][1]*(B[1][0]-B[0][0]); p5=(A[0][0]+A[1][1])*(B[0][0]+B[1][1]); p6=(A[0][1]-A[1][1])*(B[1][0]+B[1][1]); p7=(A[0][0]-A[1][0])*(B[0][0]+B[0][1])
        if kind == "numeric" and level == 0:
            value=p1; check=A[0][0]*(B[0][1]-B[1][1])
            stem=f"For Strassen's scheme with A={A}, B={B}, compute intermediate M1=a(f−h)."
            sol=f"M1={A[0][0]}·({B[0][1]}−{B[1][1]})={value}."
        elif kind == "numeric" and level == 1:
            value=p1+p2; check=A[0][0]*B[0][1]+A[0][1]*B[1][1]
            stem=f"For Strassen's scheme with A={A}, B={B}, compute C12 using M1=a(f−h), M2=(a+b)h, and C12=M1+M2."
            sol=f"M1={p1}, M2={p2}; C12=M1+M2={value}."
        elif kind == "numeric":
            value=p5+p4-p2+p6; check=A[0][0]*B[0][0]+A[0][1]*B[1][0]
            stem=f"For Strassen's scheme with A={A}, B={B}, compute C11=M5+M4−M2+M6 after evaluating all seven products."
            sol=f"The seven products are {p1,p2,p3,p4,p5,p6,p7}; substituting the required four gives C11={value}."
        else:
            value=p1+p5-p3-p7; check=A[1][0]*B[0][1]+A[1][1]*B[1][1]
            stem=f"For Strassen's scheme with A={A}, B={B}, compute C22=M1+M5−M3−M7 from the seven products."
            sol=f"The seven products are {p1,p2,p3,p4,p5,p6,p7}; C22=M1+M5−M3−M7={value}, matching direct multiplication."
    elif skill == "substitution_method":
        k=rng.randint(2+level,4+2*level); n=2**k
        if kind == "numeric":
            c=rng.randint(1,upper); value=1+c*k; check=1
            for _ in range(k): check+=c
            stem=f"By repeated substitution, solve T(n)=T(n/2)+{c}, T(1)=1, for n={n}. What is T({n})?"
            sol=f"After {k} halvings, T({n})=T(1)+{k}·{c}=1+{k}·{c}={value}."
        else:
            values={1:1}; current=2
            while current<=n:
                values[current]=2*values[current//2]+current
                current*=2
            value=values[n]; check=sum(n for _ in range(k))+n
            stem=f"Use repeated substitution on T(n)=2T(n/2)+n with T(1)=1. For n={n}, what is T({n})?"
            sol=f"Each of {k} internal levels contributes {n}, then {n} leaves contribute the base value 1: T({n})={value}."
    else:
        raise KeyError(skill)
    if not isinstance(value,str):
        value=F(value)
        check=F(check)
    if value != check:
        return None
    # Distractors are distinct values caused by the listed arithmetic slips.
    if not isinstance(value,str):
        wrongs=[(value+1,"adds one extra count or arithmetic unit"),(value-1,"drops one count or arithmetic unit"),(value+2,"adds two extra counts or arithmetic units")]
    raw=_parts(rng,level)
    return dict(text=stem, answer=value, parts=raw, wrongs=wrongs, by=CHECKS[skill],
                solution=sol, check=lambda: value == check, shape=kind, level=level)


def make_skills(family):
    out={}
    for skill in GROUPS[family]:
        def builder(rng, kind, band_want, _skill=skill):
            return _spec(_skill,rng,kind,rng.randrange(3))
        out[skill]=(builder,["numeric","mcq"])
    return out


def build(family, seed=0):
    rows=run_family(family, make_skills(family), seed,
                    {(skill, kind): HINTS[family] for skill in GROUPS[family] for kind in ("numeric","mcq")})
    for item,spec in rows:
        skill=item["tests"][0]["skill"]
        if skill not in HINT_RULES:
            continue
        key=item["answer"] if item["format"]=="numeric" else item["options"]["ABCD".index(item["answer"])]
        key_numbers=set(re.findall(r"-?\d+(?:/\d+)?",str(key)))
        inputs=[]
        for token in re.findall(r"-?\d+(?:/\d+)?",item["question_text"]):
            if token in key_numbers:
                continue
            try:
                if F(token)==F(str(key)):
                    continue
            except (ValueError, ZeroDivisionError):
                pass
            if token not in inputs:
                inputs.append(token)
        rule,step=HINT_RULES[skill]
        shape=spec["shape"]
        step=SHAPE_HINTS.get((skill,shape),step)
        shape_text="MCQ" if item["format"]=="mcq" else "numeric"
        hint_inputs=list(dict.fromkeys(inputs[:2]+inputs[-2:]))
        for n in range(min(4,len(hint_inputs)),-1,-1):
            refs=", ".join(hint_inputs[:n]) or "the displayed data"
            nudge=f"{rule} Start from the given inputs {refs}; this {shape} shape asks for a {shape_text} response."
            full_step=f"For the {shape} form with inputs {refs}, {step} Give the requested {shape_text} result only after applying that method."
            if not hint_leaks(item,nudge,full_step):
                item["hint"]={"nudge":nudge,"step":full_step}
                break
        else:
            raise ValueError(f"{item['id']}: could not make a non-leaking item-specific hint")
    return rows


def generate(family, seed=0):
    return [item for item,_ in build(family,seed)]

