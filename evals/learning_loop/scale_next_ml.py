"""Original seeded MCQs for seven thin first-week CS skill pools."""

from __future__ import annotations

from hashlib import sha256
from random import Random

SKILLS = {
    "ai_history": ("cs", "CSX08", "n_csx08_b402bc_e3f24ad1"),
    "decision_tree_intro": ("cs", "CSX08", "n_csx17_94d330_99fae7bf; n_csx17_94d330_e3072660"),
    "ml_definition_tasks": ("cs", "CSX21", "note_course_ml_linear_regression"),
    "hill_climbing": ("cs", "CSX13", "q_csx13_mse2023_f5735f_1_b; MIT OCW 6.034 Lecture 4"),
    "cluster_evaluation": (
        "cs",
        "CSX21",
        "https://scikit-learn.org/stable/modules/clustering.html#silhouette-coefficient",
    ),
    "lda_fisher": ("cs", "CSX21", "https://scikit-learn.org/stable/modules/lda_qda.html"),
    "adjacency_list": ("common", "CSX03", "n_csx03_a12a25_d1023b64; n_csx06_36ffa4_fbc70c60; n_csx06_e5ba27_d558a42d"),
}

# Each row is a worked decision/calculation, with a unique misconception for each distractor.
_ITEMS = {
    "ai_history": [
        (
            "timeline",
            "A lab builds a rule-based program that manipulates explicit symbols. Which tradition does that design represent?",
            "Symbolic AI",
            ["Deep learning", "Reinforcement learning", "Statistical clustering"],
            "The representation is explicit symbols and rules, the defining approach of symbolic AI; learned weights are not described.",
        ),
        (
            "timeline",
            "A system's knowledge is encoded as facts and inference rules, and its behavior can be traced rule by rule. Which era's approach is this?",
            "Symbolic AI",
            ["Deep learning", "Connectionist representation only", "Unsupervised clustering"],
            "Facts plus inspectable inference rules are symbolic AI. The other choices rely on learned representations or grouping.",
        ),
        (
            "cause_effect",
            "A company cuts funding after brittle expert systems fail to meet inflated promises. What historical pattern best describes the resulting decline in AI support?",
            "An AI winter",
            ["The deep-learning era", "The symbolic-AI origin", "A benchmark test set"],
            "Reduced support after unmet expectations is an AI winter; it is a funding and confidence downturn.",
        ),
        (
            "cause_effect",
            "After a wave of AI claims is followed by disappointing practical results, grants and hiring fall. Which term fits this cycle?",
            "An AI winter",
            ["A training epoch", "A decision boundary", "The deep-learning era"],
            "A sustained contraction in support after overpromising is called an AI winter.",
        ),
        (
            "evidence_shift",
            "A team attributes recent image-recognition gains to large datasets, multilayer neural networks, and faster hardware. Which period is it describing?",
            "The deep-learning era",
            ["An AI winter", "The symbolic-AI era", "The perceptron winter alone"],
            "The combination of multilayer neural learning, data, and compute characterizes the deep-learning era.",
        ),
        (
            "evidence_shift",
            "An engineer explains a vision breakthrough through representation learning in many neural-network layers and abundant compute. Which era is the best fit?",
            "The deep-learning era",
            ["Symbolic AI", "An AI winter", "Hand-coded expert systems"],
            "Learned hierarchical representations in deep networks plus compute point to the deep-learning era.",
        ),
        (
            "compare",
            "A museum exhibit contrasts an expert system's hand-authored rules with a modern network's learned internal weights. What is the central distinction?",
            "Explicit symbolic rules versus learned distributed representations",
            [
                "Both systems use only hand-written rules",
                "The modern network cannot learn from examples",
                "The expert system is defined by multilayer weights",
            ],
            "The contrast is explicit rules versus representations learned across network parameters.",
        ),
        (
            "compare",
            "A historian sorts two projects: one stores named facts and rules; the other adjusts many weights from examples. Which classification is accurate?",
            "The first is symbolic AI; the second is connectionist learning",
            [
                "Both are symbolic AI because they run on computers",
                "The first is deep learning; the second is an AI winter",
                "The first learns weights; the second stores rules",
            ],
            "Named facts and rules are symbolic; fitting distributed weights is connectionist learning.",
        ),
    ],
    "decision_tree_intro": [
        (
            "split_choice",
            "A node has 8 positive and 8 negative records. A split makes one child pure (8 positive) and the other pure (8 negative). What is the weighted child Gini?",
            "0",
            ["1/2", "1/4", "1"],
            "Each child is pure: 1-(1²+0²)=0. Their weighted average is also 0.",
        ),
        (
            "split_choice",
            "A balanced binary target is split into two leaves, one containing only class 0 and one only class 1. What is the post-split entropy?",
            "0 bits",
            ["1 bit", "1/2 bit", "2 bits"],
            "Each leaf has one class, so each entropy is zero and the weighted sum is zero.",
        ),
        (
            "trace",
            "A tree tests `age < 18` at the root. For a record with age 16, does traversal follow the true child or the false child?",
            "The true child for `age < 18`",
            ["The false/right child", "Both children are averaged", "A leaf is selected without following an edge"],
            "16 is less than 18, so traversal follows the true branch.",
        ),
        (
            "trace",
            "A root asks whether income is at least 50. A case has income 42. Which branch receives it?",
            "The branch for income below 50",
            ["The branch for income at least 50", "Both branches", "No branch until labels are known"],
            "42 fails the >=50 condition, so it follows the below-50 branch.",
        ),
        (
            "generalize",
            "A deep tree fits every training record but changes prediction after tiny input changes. Which adjustment most directly reduces this overfitting?",
            "Limit depth or require a minimum leaf size",
            ["Add more unrestricted splits", "Evaluate only on training data", "Remove the stopping rule"],
            "Restricting tree complexity prevents leaves from encoding tiny training-specific groups.",
        ),
        (
            "generalize",
            "A model tree has many one-record leaves and poor validation accuracy. Which next step best addresses the likely cause?",
            "Prune the tree or constrain its growth",
            [
                "Increase depth further",
                "Choose splits from validation labels",
                "Report training accuracy as generalization",
            ],
            "Pruning or growth constraints reduce variance from overly specific branches.",
        ),
        (
            "criterion",
            "For a candidate split, parent Gini is 0.5; child Ginis are 0 and 0.25 with equal child sizes. What is the Gini decrease?",
            "3/8",
            ["1/8", "1/4", "1/2"],
            "Weighted child impurity=(0+1/4)/2=1/8. Decrease=1/2-1/8=3/8.",
        ),
        (
            "criterion",
            "A node has class proportions 1/2 and 1/2. A split yields equal-sized children with proportions (1,0) and (1/2,1/2). What is information gain?",
            "1/2 bit",
            ["0 bits", "1/4 bit", "1 bit"],
            "Parent entropy is 1 bit; child entropies are 0 and 1, average 1/2, so gain is 1/2.",
        ),
    ],
    "ml_definition_tasks": [
        (
            "task_map",
            "A clinic uses labeled past cases to assign each new patient to `urgent` or `routine`. Which task is being performed?",
            "Classification",
            ["Clustering", "Regression", "Dimensionality reduction"],
            "The output is a discrete label learned from labeled examples, so this is classification.",
        ),
        (
            "task_map",
            "A forecaster estimates tomorrow's electricity demand in megawatt-hours from prior labeled days. Which task is this?",
            "Regression",
            ["Clustering", "Classification", "Association mining"],
            "Demand is a numeric quantity, making the supervised prediction task regression.",
        ),
        (
            "task_map",
            "A retailer groups unlabeled baskets by purchasing patterns without predefined group names. Which task is this?",
            "Clustering",
            ["Classification", "Regression", "Supervised prediction"],
            "Grouping unlabeled examples by similarity is clustering.",
        ),
        (
            "task_map",
            "An email system assigns each message one of the known labels `spam` and `not spam`. Which task matches the output?",
            "Classification",
            ["Regression", "Clustering", "Dimensionality reduction"],
            "Choosing among known discrete classes is classification.",
        ),
        (
            "output_type",
            "A model reports a numerical house-price estimate for a new listing. Which output type and task pair fits?",
            "Continuous value; regression",
            ["Class label; clustering", "Cluster ID; classification", "Continuous value; classification"],
            "A numeric price is a continuous-valued prediction, the standard regression task.",
        ),
        (
            "output_type",
            "A system estimates the remaining minutes until a bus arrives. Which task does this illustrate?",
            "Regression",
            ["Classification", "Clustering", "Rule induction without prediction"],
            "Minutes are numeric, so estimating them is regression.",
        ),
        (
            "purpose",
            "A model is trained on old labeled transactions and then used to assign a class to a newly arriving transaction. What is the new-record step called?",
            "Prediction",
            ["Clustering", "Training-label creation", "Regression regardless of output"],
            "Applying a fitted model to a new input to produce an output is prediction; classification describes the label-valued task.",
        ),
        (
            "purpose",
            "After learning from examples, a model returns a category for a case never seen during training. What is the model doing at inference time?",
            "Making a prediction",
            ["Clustering the training labels", "Refitting from the answer", "Performing regression by definition"],
            "Using a learned mapping on a new input to return an output is prediction.",
        ),
    ],
    "hill_climbing": [
        (
            "neighbor_choice",
            "A maximization search is at score 7. Its neighbors score 6, 9, and 8. Under steepest-ascent hill climbing, where does it move?",
            "To the neighbor with score 9",
            ["To score 6", "Stop because one neighbor is worse", "To score 8 before comparing"],
            "Steepest ascent compares all neighbors and selects the largest improvement, score 9.",
        ),
        (
            "neighbor_choice",
            "A route state has objective value 20, and neighboring values are 18, 23, and 21; larger is better. What is the steepest-ascent move?",
            "Move to value 23",
            ["Move to value 18", "Stop because values vary", "Move to value 21 without comparing"],
            "The best improving neighbor is 23, a gain of 3.",
        ),
        (
            "local_optimum",
            "A search stops because every one-step neighbor is no better, but a distant state has a higher objective. What limitation caused the stop?",
            "A local optimum",
            ["A global optimum is guaranteed", "A heuristic became admissible", "The search enumerated every state"],
            "Hill climbing can stop at a point better than its immediate neighbors but worse than a distant state.",
        ),
        (
            "local_optimum",
            "A schedule has no improving single swap, although a sequence of two swaps would improve it. What explains the algorithm's termination?",
            "The current state is locally optimal under the one-swap neighborhood",
            ["It has proved global optimality", "The objective must be constant", "The second swap is not a state"],
            "No one-swap move improves the value, so this neighborhood defines a local optimum.",
        ),
        (
            "variant_choice",
            "A robot has a plateau: several neighboring states have equal value. Which variant can move across equal-valued neighbors to seek an exit?",
            "Allow sideways moves with a limit",
            [
                "Reject every equal move and claim global optimality",
                "Always take a downhill move",
                "Replace the objective with a random label",
            ],
            "Bounded sideways moves can traverse a plateau while limiting cycles.",
        ),
        (
            "variant_choice",
            "Repeated runs of local search end in different basins. Which strategy helps explore alternatives without changing the objective?",
            "Random-restart hill climbing",
            ["Keep only the first start forever", "Accept only the worst neighbor", "Stop after one unsuccessful run"],
            "Random restarts begin from new states and can reach different attraction basins.",
        ),
        (
            "objective",
            "A minimization problem has current cost 12 and neighbors costing 15, 10, and 11. Which neighbor does steepest-descent hill climbing choose?",
            "Cost 10",
            ["Cost 15", "Stop because 11 is also an improvement", "Cost 12"],
            "For minimization, the lowest neighbor cost is best; 10 improves the objective most.",
        ),
        (
            "objective",
            "A minimization search sees neighbor costs 8, 9, and 13 from a current cost of 10. What is its steepest-descent move?",
            "Move to cost 8",
            ["Move to cost 13", "Stop despite lower costs", "Move to cost 9 because it is closer"],
            "Cost 8 is the lowest neighboring value and gives the greatest descent.",
        ),
    ],
    "cluster_evaluation": [
        (
            "silhouette",
            "For one observation, mean within-cluster distance a=2 and nearest-other-cluster mean distance b=6. What is its silhouette?",
            "2/3",
            ["1/3", "-2/3", "4"],
            "s=(b-a)/max(a,b)=(6-2)/6=2/3.",
        ),
        (
            "silhouette",
            "A point has a=5 within its cluster and b=3 to the nearest other cluster. What is its silhouette value?",
            "-2/5",
            ["2/5", "-5/3", "0"],
            "(3-5)/max(5,3)=-2/5, indicating the alternative cluster is nearer.",
        ),
        (
            "interpret",
            "A point's silhouette is close to +1. What does that say about its assignment?",
            "It is much closer on average to its own cluster than to the nearest other cluster",
            [
                "It is equally close to all clusters",
                "It is certainly assigned incorrectly",
                "Its within-cluster distance is negative",
            ],
            "A value near +1 means b substantially exceeds a.",
        ),
        (
            "interpret",
            "A point has silhouette near zero. Which interpretation is most appropriate?",
            "It lies near a boundary between its cluster and a neighboring cluster",
            [
                "It is perfectly separated",
                "It must be an outlier with negative distance",
                "Every cluster has identical membership",
            ],
            "When a and b are similar, the normalized difference is near zero, consistent with a boundary point.",
        ),
        (
            "compare",
            "Two clusterings have mean silhouettes 0.62 and 0.18 on the same dataset and distance definition. Which conclusion is supported?",
            "The first has better average cohesion/separation by silhouette",
            [
                "The first must have more clusters",
                "Every point in the first is correctly labeled",
                "The second has lower within-cluster distance for every point",
            ],
            "A higher mean silhouette indicates better average within-cluster proximity relative to the nearest alternative.",
        ),
        (
            "compare",
            "A clustering's mean silhouette is -0.12. What is the most defensible reading?",
            "The average normalized separation favors competing clusters",
            [
                "All points have silhouette exactly -1",
                "The clustering has zero clusters",
                "The labels are proven correct",
            ],
            "A negative individual silhouette means a>b. A negative mean describes the average normalized score and does not imply this holds for every point.",
        ),
        (
            "edge_case",
            "For a point with a=4 and b=4, what is its silhouette?",
            "0",
            ["1", "-1", "Undefined because the denominator is zero"],
            "The denominator is max(4,4)=4 and numerator is 0, so s=0.",
        ),
        (
            "edge_case",
            "A cluster contains several identical observations. For one of them a=0 and b=5. What is its silhouette?",
            "1",
            ["0", "-1", "5"],
            "(5-0)/max(0,5)=1, the best possible silhouette.",
        ),
    ],
    "lda_fisher": [
        (
            "direction",
            "Two classes have means (0,0) and (2,0); within-class variation is small along x and large along y. Which coordinate axis gives the better Fisher ratio?",
            "Along the x-axis",
            ["Along the y-axis", "Along (1,1) regardless of variance", "No direction can use the means"],
            "The class means differ along x, where within-class scatter is small, yielding a strong Fisher ratio.",
        ),
        (
            "direction",
            "Two class centroids differ vertically, while observations are tightly grouped vertically and spread horizontally. Which of the two coordinate axes is preferred by Fisher's criterion?",
            "The vertical direction",
            [
                "The horizontal direction",
                "A direction maximizing only total variance",
                "A direction orthogonal to both means",
            ],
            "Between-class separation is vertical and within-class scatter there is small.",
        ),
        (
            "criterion",
            "For a candidate direction, between-class projected scatter is 18 and within-class scatter is 3. What is their Fisher ratio?",
            "6",
            ["1/6", "15", "21"],
            "The ratio is between-class scatter divided by within-class scatter: 18/3=6.",
        ),
        (
            "criterion",
            "A direction yields between-class scatter 8 and within-class scatter 4. What Fisher criterion value does it receive?",
            "2",
            ["1/2", "4", "12"],
            "The Fisher criterion is 8/4=2.",
        ),
        (
            "dimension",
            "Fisher LDA has three classes. What is the maximum number of independent discriminant directions?",
            "2",
            ["3", "4", "Unlimited"],
            "The between-class scatter rank is at most C-1, hence at most 2 directions for three classes.",
        ),
        (
            "dimension",
            "A four-class problem uses classical LDA. What is the upper bound on the number of useful discriminant axes?",
            "3",
            ["4", "1", "Unlimited"],
            "At most C-1=3 independent between-class directions exist.",
        ),
        (
            "contrast",
            "A high-variance direction also has equally high within-class scatter and little centroid separation. Why may LDA reject it?",
            "Fisher LDA seeks between-class separation relative to within-class scatter, not total variance",
            [
                "LDA always chooses the highest total-variance axis",
                "Within-class scatter is the numerator",
                "Class means do not affect LDA",
            ],
            "The criterion is a ratio, so variance without class separation is not useful discrimination.",
        ),
        (
            "contrast",
            "PCA selects an axis with large overall variance, but class labels overlap along it. What does Fisher LDA optimize instead?",
            "A direction with large between-class and small within-class scatter",
            [
                "Maximum total variance regardless of labels",
                "Minimum number of observations",
                "Largest within-class scatter",
            ],
            "Unlike unsupervised PCA, LDA uses labels and optimizes the between/within scatter ratio.",
        ),
    ],
    "adjacency_list": [
        (
            "representation",
            "An undirected graph has edges {A,B}, {A,C}, and {B,C}. Which adjacency list for A and C is correct?",
            "A: B,C; C: A,B",
            ["A: only A; C: only C", "A: B; C: A", "A: B,C; C: only B"],
            "Each undirected edge appears in both endpoint lists; A and C are also adjacent to each other.",
        ),
        (
            "representation",
            "A directed graph contains A→B and C→A. Which outgoing-neighbor lists are correct for A and C?",
            "A: B; C: A",
            ["A: C; C: none", "A: B,C; C: A", "A: A; C: B"],
            "Adjacency lists record outgoing edges: A points to B, and C points to A.",
        ),
        (
            "storage",
            "A simple undirected graph has 5 vertices and 4 edges. How many neighbor entries are stored across all adjacency lists?",
            "8",
            ["4", "5", "20"],
            "Each undirected edge contributes one entry at each endpoint, so 2×4=8.",
        ),
        (
            "storage",
            "A directed graph has 7 edges. Ignoring metadata, how many adjacency-list neighbor entries represent those edges?",
            "7",
            ["14", "49", "The vertex count"],
            "Each directed edge is stored once, at its source.",
        ),
        (
            "traversal",
            "In BFS from S, adjacency lists are S:[A,B], A:[C], B:[D], C:[], D:[]. With listed order, what is the visit order?",
            "S, A, B, C, D",
            ["S, B, A, D, C", "S, A, C, B, D", "A, S, B, C, D"],
            "BFS queues A and B from S, then C and D, giving S,A,B,C,D.",
        ),
        (
            "traversal",
            "A DFS starts at P and visits neighbors in listed order: P:[Q,R], Q:[S], S:[], R:[]. What is its preorder?",
            "P, Q, S, R",
            ["P, R, Q, S", "Q, P, S, R", "P, Q, R, S"],
            "Depth-first traversal follows Q then its child S before returning to P and visiting R.",
        ),
        (
            "complexity",
            "A BFS visits every vertex of a sparse graph using adjacency lists. What is its time complexity in V vertices and E edges?",
            "O(V+E)",
            ["O(V²) always", "O(E²+V)", "O(log V)"],
            "Each vertex is enqueued once and each adjacency entry is scanned once: O(V+E).",
        ),
        (
            "complexity",
            "A vertex's degree is d in an adjacency-list graph. What time is needed to enumerate all its neighbors?",
            "O(d)",
            ["O(V²)", "O(1) regardless of d", "O(E log E)"],
            "The list has d entries, each inspected once, so enumeration takes O(d).",
        ),
    ],
}

FORMS = ("worked_decision", "worked_trace", "worked_comparison", "worked_calculation")


def generate(seed: int = 0) -> dict[str, list[dict]]:
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    result = {"cs": [], "common": []}
    for skill, rows in _ITEMS.items():
        for slot, (kind, stem, key, wrong, solution) in enumerate(rows):
            form = FORMS[slot // 2]
            options = [key, *wrong]
            rng = Random(int.from_bytes(sha256(f"scale-next-ml:{seed}:{skill}:{slot}".encode()).digest()[:8], "big"))
            rng.shuffle(options)
            explanations = [
                f"{solution} Therefore, {choice} is not supported by the stated evidence." for choice in wrong
            ]
            item = {
                "id": f"g_scale_next_ml_{skill}_{slot + 1:02d}",
                "format": "mcq",
                "question_text": stem,
                "options": options,
                "answer": "ABCD"[options.index(key)],
                "solution": solution,
                "wrong_answer_explanations": dict(zip(wrong, explanations)),
                "reasoning_form": form,
                "tests": [{"skill": skill, "w": 1.0}],
                "provenance": {
                    "kind": "original",
                    "reference": f"PRD v2 04f QB-01/QB-02; {SKILLS[skill][1]} {SKILLS[skill][2]}",
                    "quote": False,
                },
                "needs_figure": False,
            }
            result[SKILLS[skill][0]].append(item)
    return result
