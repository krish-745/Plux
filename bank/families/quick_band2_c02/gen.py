"""Three medium-band computed checks for each T193 AI-engineer gap in chunk 02."""
import math
from fractions import Fraction
from random import Random

import numpy as np

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c02"
PARTS_MEDIUM = dict(zip(PARTS, (2, 2, 2, 3), strict=True))


def item(skill, n, prompt, answer, independent, method, work, nudge, step):
    if answer != independent:
        raise ValueError(f"independent receipt differs for {skill} {n}: {answer} vs {independent}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": PARTS_MEDIUM.copy(), "difficulty_raw": 9}


# ---------------------------------------------------------------- bias detection
def bias_items():
    out = []
    # 1: demographic parity gap in selections per 1000
    rng = Random("bias1")
    while True:
        na, nb = rng.randint(4, 12) * 50, rng.randint(4, 12) * 50
        sa, sb = rng.randint(30, na - 30), rng.randint(30, nb - 30)
        gap = Fraction(sa, na) - Fraction(sb, nb)
        if (gap * 1000).denominator == 1 and gap != 0:
            break
    key = abs(int(gap * 1000))
    ra = [1] * sa + [0] * (na - sa)
    rb = [1] * sb + [0] * (nb - sb)
    chk = abs(round(1000 * (sum(ra) / len(ra) - sum(rb) / len(rb))))
    out.append(item("x_bias_detection", 1,
        f"A screening model accepted {sa} of {na} applicants in group A and {sb} of {nb} applicants in group B. "
        "What is the absolute difference between the two acceptance rates, expressed per 1000 applicants (demographic parity gap)?",
        key, chk, "exact rate difference versus per-record averages",
        f"Group A's rate is {Fraction(sa, na)} and group B's is {Fraction(sb, nb)}; their absolute difference per 1000 is {key}.",
        "Compare the acceptance rates, not the raw acceptance counts.",
        "Divide accepted by total in each group, subtract, and scale by 1000."))
    # 2: equal-opportunity gap (TPR) in percentage points
    rng = Random("bias2")
    while True:
        pa, pb = rng.randint(2, 10) * 10, rng.randint(2, 10) * 10
        ta, tb = rng.randint(1, pa - 1), rng.randint(1, pb - 1)
        gap = Fraction(ta, pa) - Fraction(tb, pb)
        if (gap * 100).denominator == 1 and gap != 0:
            break
    key = abs(int(gap * 100))
    pos_a = [(1 if i < ta else 0) for i in range(pa)]
    pos_b = [(1 if i < tb else 0) for i in range(pb)]
    chk = abs(round(100 * (np.mean(pos_a) - np.mean(pos_b))))
    out.append(item("x_bias_detection", 2,
        f"Among applicants who are truly qualified, the model approves {ta} of {pa} in group A and {tb} of {pb} in group B. "
        "By how many percentage points do the true positive rates differ (equal-opportunity gap)? Give the absolute value.",
        key, chk, "exact TPR difference versus mean of indicator lists",
        f"True positive rates are {Fraction(ta, pa)} and {Fraction(tb, pb)}; the gap in points is {key}.",
        "Equal opportunity looks only at people who are truly positive.",
        "Compute each group's approved-among-qualified rate and subtract."))
    # 3: groups failing the four-fifths rule
    rng = Random("bias3")
    while True:
        g = [(rng.randint(5, 20) * 20, None) for _ in range(6)]
        groups = [(n, rng.randint(n // 10, n // 2)) for n, _ in g]
        rates = [Fraction(s, n) for n, s in groups]
        top = max(rates)
        if all(r * 5 != top * 4 for r in rates) and len(set(rates)) == 6:
            break
    key = sum(1 for r in rates if r * 5 < top * 4)  # exact cross-multiplication
    chk = sum(1 for n, s in groups if (s / n) / (max(s2 / n2 for n2, s2 in groups)) < 0.8)
    out.append(item("x_bias_detection", 3,
        f"Selection results for six groups as (applicants, selected): {groups}. The four-fifths rule flags a group whose selection rate is below 80% of the highest group's rate. How many groups are flagged?",
        key, chk, "integer cross-multiplied rule versus floating ratios",
        f"The highest selection rate is {float(top):.4f}; {key} groups fall below 80% of it.",
        "Find each group's selection rate and the highest of them.",
        "Flag a group when its rate divided by the highest rate is under 0.8."))
    return out


# ---------------------------------------------------------------- convolutions
def conv_items():
    out = []
    # 1: activation count
    rng = Random("cnn1")
    while True:
        h, w, c = rng.randint(20, 64), rng.randint(20, 64), rng.choice((3, 8, 16))
        k, s, p, f = rng.choice((3, 5, 7)), rng.choice((1, 2, 3)), rng.randint(0, 3), rng.choice((8, 16, 32))
        if h + 2 * p >= k and w + 2 * p >= k:
            break
    ho, wo = (h + 2 * p - k) // s + 1, (w + 2 * p - k) // s + 1
    key = f * ho * wo
    pos = lambda n: sum(1 for st in range(-p, n + p - k + 1, s))
    chk = f * pos(h) * pos(w)
    out.append(item("x_cnns_convolutions", 1,
        f"A convolution layer takes an input of {h}x{w} pixels with {c} channels and applies {f} filters of size {k}x{k}, stride {s}, zero padding {p} on every side. How many output activation values does it produce (all filters, one image)?",
        key, chk, "output-size formula versus counting valid window positions",
        f"Each spatial output dimension is floor((n + 2p - k)/s) + 1, giving {ho} by {wo}; with {f} filters that is {key} values.",
        "Output height and width depend on size, padding, kernel and stride, not on the channel count.",
        "Compute the spatial output size, then multiply by the number of filters."))
    # 2: parameter count of a stack
    rng = Random("cnn2")
    chans = [rng.choice((3, 4)), rng.choice((8, 16)), rng.choice((16, 32)), rng.choice((32, 64))]
    ks = [rng.choice((3, 5)) for _ in range(3)]
    key = sum(ks[i] * ks[i] * chans[i] * chans[i + 1] + chans[i + 1] for i in range(3))
    chk = sum(np.zeros((chans[i + 1], chans[i], ks[i], ks[i])).size + np.zeros(chans[i + 1]).size for i in range(3))
    out.append(item("x_cnns_convolutions", 2,
        f"Three convolution layers (each with a bias per filter) map channel counts {chans[0]} -> {chans[1]} -> {chans[2]} -> {chans[3]} using square kernels of sizes {ks[0]}, {ks[1]} and {ks[2]} respectively. How many learnable parameters do the three layers have in total?",
        key, chk, "closed-form parameter formula versus allocated weight tensors",
        "Each layer has kernel x kernel x input channels x output channels weights plus one bias per output channel; the three layers add up to the stated total.",
        "Weights depend on kernel area and both channel counts; biases depend only on output channels.",
        "Add weight and bias counts for each layer, then add the layers."))
    # 3: sum of a valid convolution (cross-correlation) output
    rng = Random("cnn3")
    img = [[rng.randint(-3, 5) for _ in range(6)] for _ in range(6)]
    ker = [[rng.randint(-2, 3) for _ in range(3)] for _ in range(3)]
    key = 0
    for i in range(4):
        for j in range(4):
            for a in range(3):
                for b in range(3):
                    key += img[i + a][j + b] * ker[a][b]
    win = np.lib.stride_tricks.sliding_window_view(np.array(img), (3, 3))
    chk = int(np.tensordot(win, np.array(ker), axes=([2, 3], [0, 1])).sum())
    out.append(item("x_cnns_convolutions", 3,
        f"A 6x6 single-channel image {img} is convolved (deep-learning convention: kernel slides without flipping, stride 1, no padding) with the 3x3 kernel {ker}. What is the sum of all 16 entries of the output map?",
        key, chk, "nested-loop cross-correlation versus sliding-window tensor contraction",
        f"The 16 window dot products with the kernel add to {key}.",
        "Slide the kernel over each of the 16 valid positions and take elementwise products.",
        "Add the 16 dot products; no kernel flip is applied."))
    return out


# ---------------------------------------------------------------- collaborative filtering
def cf_items():
    out = []
    # 1: mean-centred user-based prediction
    rng = Random("cf1")
    while True:
        base = rng.randint(2, 4)
        target_mean = Fraction(rng.randint(2, 4))
        nb = [(rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 5)) for _ in range(3)]  # (similarity, neighbour rating, neighbour mean)
        num = sum(s * (r - m) for s, r, m in nb)
        den = sum(s for s, _, _ in nb)
        pred = target_mean + Fraction(num, den)
        if pred.denominator == 1 and 1 <= pred <= 5:
            break
    key = int(pred)
    arr = np.array(nb, dtype=float)
    chk = round(float(target_mean + (arr[:, 0] * (arr[:, 1] - arr[:, 2])).sum() / arr[:, 0].sum()))
    out.append(item("x_collaborative_filtering", 1,
        f"User U has mean rating {target_mean}. Three similar users rated item X; each is described as (similarity to U, rating of X, that user's own mean rating): {nb}. "
        "Using the mean-centred weighted average prediction (U's mean plus the similarity-weighted average of the neighbours' deviations), what rating is predicted for U on X?",
        key, chk, "exact fraction prediction versus numpy weighted deviations",
        f"The weighted average deviation is {Fraction(num, den)}; adding U's mean gives {key}.",
        "Use each neighbour's deviation from their own mean, not their raw rating.",
        "Weight deviations by similarity, divide by the sum of similarities, and add U's mean."))
    # 2: matrix factorisation total of unseen predictions
    rng = Random("cf2")
    U = [[rng.randint(0, 3) for _ in range(2)] for _ in range(4)]
    V = [[rng.randint(0, 3) for _ in range(2)] for _ in range(5)]
    seen = {(rng.randrange(4), rng.randrange(5)) for _ in range(9)}
    key = sum(U[u][0] * V[i][0] + U[u][1] * V[i][1] for u in range(4) for i in range(5) if (u, i) not in seen)
    P = np.array(U) @ np.array(V).T
    mask = np.ones((4, 5), dtype=bool)
    for u, i in seen:
        mask[u, i] = False
    chk = int(P[mask].sum())
    out.append(item("x_collaborative_filtering", 2,
        f"A rank-2 matrix factorisation predicts the rating of user u for item i as the dot product of latent vectors. User factors (users 0 to 3): {U}. Item factors (items 0 to 4): {V}. "
        f"Pairs (user, item) already rated are {sorted(seen)}. What is the sum of predicted ratings over all pairs that have not been rated?",
        key, chk, "loop dot products versus masked matrix product",
        f"Predictions are the entries of U times V transposed; the unrated cells add to {key}.",
        "Predicted ratings come from the dot product of a user's vector with an item's vector.",
        "Sum the predictions only for pairs that are not in the rated list."))
    # 3: user pairs with cosine above threshold
    rng = Random("cf3")
    while True:
        R = [[rng.randint(0, 5) for _ in range(6)] for _ in range(6)]
        thr2 = Fraction(1, 2)  # cosine > 1/sqrt(2)  <=> cos^2 > 1/2
        ok = True
        key = 0
        for i in range(6):
            for j in range(i + 1, 6):
                d = sum(a * b for a, b in zip(R[i], R[j]))
                n1 = sum(a * a for a in R[i])
                n2 = sum(a * a for a in R[j])
                if n1 == 0 or n2 == 0 or Fraction(d * d, n1 * n2) == thr2:
                    ok = False
                    continue
                key += Fraction(d * d, n1 * n2) > thr2
        if ok:
            break
    A = np.array(R, dtype=float)
    cos = (A @ A.T) / np.sqrt(np.outer((A * A).sum(1), (A * A).sum(1)))
    chk = int(sum(cos[i, j] > math.sqrt(0.5) for i in range(6) for j in range(i + 1, 6)))
    out.append(item("x_collaborative_filtering", 3,
        f"Six users rated six items (0 means unrated, treated as 0): {R}. Two users are neighbours when the cosine similarity of their rating rows exceeds 1/sqrt(2) (about 0.7071). How many of the 15 user pairs are neighbours?",
        int(key), chk, "squared-cosine integer comparison versus floating cosine matrix",
        f"Comparing squared cosine with 1/2 avoids square roots; {int(key)} pairs exceed the threshold.",
        "Compare squared cosine similarity with one half to avoid a square root.",
        "For each of the 15 pairs compute the dot product and both squared norms."))
    return out


# ---------------------------------------------------------------- cross-validation
def cv_items():
    out = []
    # 1: total fits for grid search with k-fold CV and refit
    rng = Random("cv1")
    grid = [rng.randint(2, 5) for _ in range(3)]
    k, reps = rng.choice((5, 10)), rng.randint(2, 3)
    key = math.prod(grid) * k * reps + 1
    chk = 0
    for _ in range(reps):
        for combo in range(math.prod(grid)):
            for fold in range(k):
                chk += 1
    chk += 1
    out.append(item("x_cross_validation", 1,
        f"A grid search tries {grid[0]} values of one hyperparameter, {grid[1]} of a second and {grid[2]} of a third. Each combination is scored with {k}-fold cross-validation repeated {reps} times with different shuffles. "
        "Afterwards the best combination is refit once on the full training data. How many model fits happen in total?",
        key, chk, "product formula versus explicit loop count",
        f"{math.prod(grid)} combinations, {k} folds and {reps} repeats give {math.prod(grid) * k * reps} fits, plus one refit.",
        "Count combinations, folds and repeats, then remember the refit.",
        "Multiply the three grid sizes, the fold count and the repeats, then add one."))
    # 2: expanding-window time-series CV: total training rows used
    rng = Random("cv2")
    block, splits = rng.randint(20, 60), rng.randint(4, 7)
    n = block * (splits + 1)
    key = sum(block * j for j in range(1, splits + 1))
    chk = 0
    for t in range(splits):
        train_end = block * (t + 1)
        chk += len(range(0, train_end))
    out.append(item("x_cross_validation", 2,
        f"A time series of {n} rows is cut into {splits + 1} consecutive blocks of {block} rows. Expanding-window validation trains on the first j blocks and validates on block j+1, for j = 1 to {splits}. "
        "What is the total number of training rows used across all splits (counting a row once per split in which it is used for training)?",
        key, chk, "arithmetic series versus index range lengths",
        f"Split j trains on {block}*j rows; adding j = 1..{splits} gives {key}.",
        "In split j, the training window contains the first j blocks.",
        "Add the training window sizes of all splits."))
    # 3: leave-one-out squared error of a mean predictor
    rng = Random("cv3")
    while True:
        n = rng.randint(4, 8)
        y = [rng.randint(1, 20) for _ in range(n)]
        tot = sum(y)
        direct = sum((v - Fraction(tot - v, n - 1)) ** 2 for v in y)
        if direct.denominator == 1:
            break
    key = int(direct)
    ybar = Fraction(tot, n)
    ss = sum((v - ybar) ** 2 for v in y)
    chk = ss * Fraction(n, n - 1) ** 2
    out.append(item("x_cross_validation", 3,
        f"A model predicts each target by the mean of the other training targets. With targets {y}, perform leave-one-out cross-validation: each point is held out and predicted from the mean of the remaining {len(y) - 1}. What is the sum of squared prediction errors over all points?",
        key, chk, "held-out means computed directly versus shrinkage identity on total variation",
        "Each held-out error equals the deviation from the overall mean scaled by n/(n-1); squaring and adding the errors gives the stated total.",
        "Compute the mean of the other points separately for each held-out point.",
        "Square each held-out error and add them."))
    return out


# ---------------------------------------------------------------- DDP
def ddp_items():
    out = []
    # 1: ring all-reduce time in ms
    rng = Random("ddp1")
    while True:
        N = rng.choice((4, 8, 16))
        M = rng.choice((200, 400, 800, 1200)) * 10 ** 6  # bytes
        bw = rng.choice((25, 50, 100)) * 10 ** 9  # bytes/s per link
        t = Fraction(2 * (N - 1) * M, N * bw) * 1000
        if t.denominator == 1:
            break
    key = int(t)
    chunk = Fraction(M, N)
    total = Fraction(0)
    for _ in range(N - 1):  # reduce-scatter
        total += chunk / bw
    for _ in range(N - 1):  # all-gather
        total += chunk / bw
    chk = int(total * 1000)
    out.append(item("x_distributed_training_ddp", 1,
        f"Gradients of {M // 10 ** 6} MB are synchronised across {N} GPUs with ring all-reduce. Each link moves {bw // 10 ** 9} GB/s in each direction, and every step of the ring sends one chunk of size (gradient size)/{N} per GPU. Ignoring latency, how many milliseconds does the all-reduce take? (1 GB = 1000 MB.)",
        key, chk, "closed-form 2(N-1)/N volume versus step-by-step ring simulation",
        f"Reduce-scatter and all-gather each take N-1 = {N - 1} steps of one chunk; the total transfer time is {key} ms.",
        "A ring all-reduce has two phases, each with N-1 steps.",
        "Each step moves gradient size over N bytes per GPU; divide by the link speed and add all steps."))
    # 2: optimiser steps per epoch with gradient accumulation
    rng = Random("ddp2")
    D, b, g, a = rng.randint(40, 90) * 1000 + 37, rng.choice((16, 32, 64)), rng.choice((4, 8)), rng.choice((2, 4))
    eff = b * g * a
    key = -(-D // eff)
    seen, steps = 0, 0
    while seen < D:
        seen += eff
        steps += 1
    out.append(item("x_distributed_training_ddp", 2,
        f"A dataset has {D} samples. Training uses DistributedDataParallel on {g} GPUs with a per-GPU micro-batch of {b} and gradient accumulation over {a} micro-batches before each optimiser step. A final incomplete group still triggers one optimiser step. How many optimiser steps happen per epoch?",
        key, steps, "ceiling division versus consuming samples in a loop",
        f"One optimiser step consumes {eff} samples ({b} x {g} x {a}); the epoch needs {key} steps.",
        "Effective batch size multiplies micro-batch size, GPU count and accumulation steps.",
        "Divide the dataset size by the effective batch size and round up."))
    # 3: gradient buckets
    rng = Random("ddp3")
    cap = 25
    sizes = [rng.randint(2, 18) for _ in range(14)]  # MB per layer, forward order
    rev = sizes[::-1]
    buckets, cur = 1, 0
    for s in rev:
        if cur + s > cap and cur > 0:
            buckets += 1
            cur = 0
        cur += s
    key = buckets
    # independent: repeatedly slice the reversed list greedily with a pointer
    i, nb = 0, 0
    while i < len(rev):
        j, tot = i, 0
        while j < len(rev) and tot + rev[j] <= cap:
            tot += rev[j]
            j += 1
        i = max(j, i + 1)
        nb += 1
    out.append(item("x_distributed_training_ddp", 3,
        f"DDP groups gradient tensors into buckets of at most {cap} MB, filling them in reverse layer order (the order gradients become ready) and starting a new bucket when the next tensor would overflow the current one. "
        f"The layers' gradient sizes in forward order are {sizes} MB. How many buckets are used?",
        key, nb, "single-pass accumulator versus pointer slicing of the reversed list",
        f"Walking the reversed list and closing a bucket whenever the next tensor overflows gives {key} buckets.",
        "Reverse the layer list first; the last layer's gradient is ready first.",
        "Keep a running total, start a new bucket when adding the next size would exceed the cap, and count buckets."))
    return out


# ---------------------------------------------------------------- PyTorch
def torch_items():
    out = []
    # 1: broadcast result element count
    rng = Random("pt1")
    while True:
        nd = 4
        full = [rng.randint(2, 7) for _ in range(nd)]
        sa = [d if rng.random() < 0.6 else 1 for d in full]
        sb = [d if rng.random() < 0.6 else 1 for d in full]
        cut = rng.randint(0, 1)
        sb = sb[cut:]
        if tuple(np.broadcast_shapes(tuple(sa), tuple(sb))) == tuple(full) and sa != full and sb != full[cut:]:
            break
    # manual rule: align right, dims must be equal or 1, result takes the larger
    res = []
    for i in range(1, nd + 1):
        da = sa[-i]
        db = sb[-i] if i <= len(sb) else 1
        assert da == db or da == 1 or db == 1
        res.append(max(da, db))
    key = math.prod(res)
    chk = int(np.broadcast_to(np.zeros(tuple(sa)) + np.zeros(tuple(sb)), full).size)
    out.append(item("x_dl_frameworks_pytorch", 1,
        f"In PyTorch, a tensor of shape {tuple(sa)} is added to a tensor of shape {tuple(sb)}. How many elements does the result tensor have?",
        key, chk, "manual right-aligned broadcasting rule versus actually adding arrays",
        f"Aligning shapes from the right and expanding size-1 dimensions gives {tuple(res[::-1])}, which has {key} elements.",
        "Broadcasting aligns dimensions starting from the last one.",
        "A dimension of size 1 stretches to match the other; multiply the final sizes."))
    # 2: parameter count of a small module
    rng = Random("pt2")
    cin, c1, c2 = rng.choice((3, 4)), rng.choice((8, 16)), rng.choice((16, 32))
    k = rng.choice((3, 5))
    feat, hid, cls = c2 * rng.choice((4, 9)), rng.choice((64, 128)), rng.choice((10, 20))
    key = (cin * c1 * k * k + c1) + 2 * c1 + (c1 * c2 * k * k + c2) + 2 * c2 + (feat * hid + hid) + (hid * cls + cls)
    shapes = [(c1, cin, k, k), (c1,), (c1,), (c1,), (c2, c1, k, k), (c2,), (c2,), (c2,), (hid, feat), (hid,), (cls, hid), (cls,)]
    chk = sum(np.zeros(s).size for s in shapes)
    out.append(item("x_dl_frameworks_pytorch", 2,
        f"A PyTorch model is Conv2d({cin}, {c1}, kernel_size={k}, bias=True) -> BatchNorm2d({c1}) -> Conv2d({c1}, {c2}, kernel_size={k}, bias=True) -> BatchNorm2d({c2}) -> Flatten -> Linear({feat}, {hid}) -> Linear({hid}, {cls}). "
        "How many trainable parameters does it have? (BatchNorm has a learnable scale and shift per channel; its running statistics are buffers and not counted.)",
        key, chk, "closed-form layer sums versus allocated parameter tensors excluding buffers",
        "Count each convolution's weights and biases, two parameters per batch-norm channel, and the weights and biases of both linear layers.",
        "Buffers such as running mean and variance are not trainable parameters.",
        "Sum the layer contributions one by one: convolutions, batch norms, linears."))
    # 3: autograd derivative through a ReLU network, forward-mode dual numbers versus hand chain rule
    rng = Random("pt3")
    while True:
        x, w1, b1, w2, b2, t = (rng.randint(1, 5), rng.randint(-4, 4), rng.randint(-3, 3), rng.randint(-4, 4), rng.randint(-3, 3), rng.randint(-5, 5))
        h = w1 * x + b1
        if h > 0 and w2 != 0 and w2 * h + b2 != t:
            break
    y = w2 * h + b2
    key = 2 * (y - t) * w2 * x  # dL/dw1 for L=(y-t)^2 with relu active

    class Dual:
        def __init__(s, v, d=0):
            s.v, s.d = v, d

        def __add__(s, o):
            o = o if isinstance(o, Dual) else Dual(o)
            return Dual(s.v + o.v, s.d + o.d)

        def __sub__(s, o):
            o = o if isinstance(o, Dual) else Dual(o)
            return Dual(s.v - o.v, s.d - o.d)

        def __mul__(s, o):
            o = o if isinstance(o, Dual) else Dual(o)
            return Dual(s.v * o.v, s.v * o.d + s.d * o.v)

    hh = Dual(w1, 1) * x + b1
    hh = hh if hh.v > 0 else Dual(0, 0)
    yy = hh * w2 + b2
    loss = (yy - t) * (yy - t)
    chk = loss.d
    out.append(item("x_dl_frameworks_pytorch", 3,
        f"In PyTorch, w1 = {w1}, b1 = {b1}, w2 = {w2}, b2 = {b2} are tensors with requires_grad=True, x = {x} and target t = {t}. The code computes h = torch.relu(w1*x + b1); y = w2*h + b2; loss = (y - t)**2; loss.backward(). What is w1.grad?",
        key, chk, "hand chain rule versus forward-mode dual numbers",
        f"Here relu is active (w1*x+b1 = {h}), so dloss/dw1 = 2(y - t) * w2 * x.",
        "Check whether the ReLU input is positive before applying the chain rule.",
        "Multiply the loss derivative 2(y - t), the factor w2, the ReLU slope and x."))
    return out


# ---------------------------------------------------------------- GPU utilisation
def gpu_items():
    out = []
    # 1: resident warps per SM
    rng = Random("gpu1")
    while True:
        tpb = rng.choice((96, 128, 192, 256, 320))
        regs = rng.choice((24, 32, 40, 48, 64))
        smem = rng.choice((4, 8, 12, 16)) * 1024
        R, S, MT, MB = 65536, 98304, 2048, 16
        by_regs = R // (regs * tpb)
        by_smem = S // smem
        by_threads = MT // tpb
        blocks = min(by_regs, by_smem, by_threads, MB)
        if len({by_regs, by_smem, by_threads, MB}) >= 3:
            break
    warps = blocks * (-(-tpb // 32))
    # simulate adding blocks until a resource runs out
    nb, r, s, t = 0, 0, 0, 0
    while nb < MB and r + regs * tpb <= R and s + smem <= S and t + tpb <= MT:
        nb, r, s, t = nb + 1, r + regs * tpb, s + smem, t + tpb
    chk = nb * (-(-tpb // 32))
    out.append(item("x_gpu_utilization", 1,
        f"A GPU streaming multiprocessor has {R} registers, {S // 1024} KB of shared memory, a limit of {MT} resident threads and a limit of {MB} resident blocks. A kernel uses blocks of {tpb} threads, {regs} registers per thread and {smem // 1024} KB shared memory per block. How many warps (32 threads) are resident on one SM?",
        warps, chk, "min of per-resource limits versus adding blocks until one resource is exhausted",
        f"Registers allow {by_regs} blocks, shared memory {by_smem}, thread count {by_threads} and the block limit {MB}; the smallest limit gives {blocks} blocks.",
        "Each resource caps the number of resident blocks independently; the binding one wins.",
        "Divide each resource by the per-block need, take the smallest, then convert threads to warps."))
    # 2: roofline attainable GFLOP/s
    rng = Random("gpu2")
    while True:
        peak = rng.choice((10000, 20000, 40000))  # GFLOP/s
        bw = rng.choice((500, 900, 1500))  # GB/s
        flops = rng.randint(2, 40) * 10 ** 9
        bytes_ = rng.randint(1, 20) * 10 ** 9
        ai = Fraction(flops, bytes_)
        attain = min(Fraction(peak), ai * bw)
        if attain.denominator == 1 and ai * bw != peak:
            break
    key = int(attain)
    t_compute = Fraction(flops, peak * 10 ** 9)
    t_mem = Fraction(bytes_, bw * 10 ** 9)
    chk = int(Fraction(flops) / max(t_compute, t_mem) / 10 ** 9)
    out.append(item("x_gpu_utilization", 2,
        f"A kernel performs {flops // 10 ** 9} GFLOP of arithmetic and moves {bytes_ // 10 ** 9} GB to and from memory. The GPU peaks at {peak} GFLOP/s and {bw} GB/s memory bandwidth. Using the roofline model, what throughput in GFLOP/s can the kernel attain?",
        key, chk, "roofline min(peak, intensity x bandwidth) versus max of compute and memory times",
        f"Arithmetic intensity is {float(ai)} FLOP/byte, so the memory roof gives {float(ai * bw)} GFLOP/s against a compute peak of {peak}.",
        "Attainable throughput is the lower of the compute roof and intensity times bandwidth.",
        "Compute arithmetic intensity first, then compare the two roofs."))
    # 3: data-loader workers needed to keep the GPU busy
    rng = Random("gpu3")
    while True:
        step_ms = rng.randint(12, 40)
        prep_ms = rng.randint(60, 200)
        if prep_ms % step_ms != 0:
            break
    key = -(-prep_ms // step_ms)
    w = 1
    while True:
        # steady state: w workers each deliver one batch per prep_ms; GPU consumes one per step_ms
        delivered_per_ms = Fraction(w, prep_ms)
        if delivered_per_ms >= Fraction(1, step_ms):
            break
        w += 1
    out.append(item("x_gpu_utilization", 3,
        f"Each training step takes the GPU {step_ms} ms. Each data-loading worker needs {prep_ms} ms to prepare one batch, and workers run in parallel and continuously. What is the smallest number of workers for which batches arrive at least as fast as the GPU consumes them (so the GPU never waits in steady state)?",
        key, w, "ceiling of prep time over step time versus raising worker count until supply meets demand",
        f"Supply with w workers is w batches per {prep_ms} ms and demand is one per {step_ms} ms, so w must reach {key}.",
        "Compare batches produced per millisecond with batches consumed per millisecond.",
        "Divide the preparation time by the step time and round up."))
    return out


# ---------------------------------------------------------------- gradient descent
def gd_items():
    out = []
    # 1: steps until |x| < tol for f = a x^2 / 2
    rng = Random("gd1")
    while True:
        a = Fraction(rng.randint(2, 9))
        eta = Fraction(rng.randint(1, 9), 20)
        x0, tol = rng.randint(50, 500), Fraction(1, rng.choice((10, 100, 1000)))
        rho = abs(1 - eta * a)
        if 0 < rho < 1:
            k = 0
            x = Fraction(x0)
            while abs(x) >= tol:
                x *= (1 - eta * a)
                k += 1
            lg = math.log(float(tol / x0)) / math.log(float(rho))
            if abs(lg - round(lg)) > 1e-3:
                break
    key = k
    chk = math.floor(lg) + 1
    out.append(item("x_gradient_descent", 1,
        f"Gradient descent with step size {float(eta)} minimises f(x) = ({a}/2) x^2 starting at x = {x0}. After how many updates is |x| first below {float(tol)}?",
        key, chk, "iterating the update versus solving the geometric decay with a logarithm",
        f"Each update multiplies x by {1 - eta * a}, so |x| decays geometrically with ratio {float(rho)}; the threshold is first crossed at update {key}.",
        "For a quadratic, each gradient step scales x by 1 - step size times curvature.",
        "Iterate until the magnitude drops under the threshold, or solve with logarithms and round up."))
    # 2: momentum trace
    rng = Random("gd2")
    while True:
        eta, beta = Fraction(1, 4), rng.choice((Fraction(1, 2), Fraction(1, 4)))
        x0 = rng.randint(1, 5) * 2 ** 16
        steps = rng.randint(5, 8)
        x_prev, x = Fraction(x0), Fraction(x0)
        for _ in range(steps):
            g = x  # f = x^2/2
            x_prev, x = x, x - eta * g + beta * (x - x_prev)
        if x.denominator == 1 and x != 0:
            break
    key = int(x)
    # independent: linear recurrence as matrix power on state (x_k, x_{k-1})
    M = [[1 - eta + beta, -beta], [Fraction(1), Fraction(0)]]
    S = [[Fraction(1), Fraction(0)], [Fraction(0), Fraction(1)]]
    for _ in range(steps):
        S = [[sum(S[i][k_] * M[k_][j] for k_ in range(2)) for j in range(2)] for i in range(2)]
    chk = int(S[0][0] * x0 + S[0][1] * x0)
    out.append(item("x_gradient_descent", 2,
        f"Gradient descent with momentum minimises f(x) = x^2/2. The update is x_(t+1) = x_t - {eta}*grad f(x_t) + {beta}*(x_t - x_(t-1)), with x_0 = x_(-1) = {x0}. What is x after {steps} updates?",
        key, chk, "step-by-step recurrence versus matrix power on the two-term state",
        f"Since grad f(x) = x, each update is x_(t+1) = {1 - eta + beta} x_t - {beta} x_(t-1); applying it {steps} times gives {key}.",
        "For this f the gradient equals x, so the update is a linear recurrence.",
        "Keep both the current and previous x and apply the recurrence repeatedly."))
    # 3: number of step sizes that converge
    rng = Random("gd3")
    while True:
        a = rng.randint(3, 12)
        etas = sorted({Fraction(rng.randint(1, 54), 18 * a) for _ in range(10)})
        if all(abs(1 - e * a) != 1 for e in etas) and len(etas) >= 8 and 3 <= sum(abs(1 - e * a) < 1 for e in etas) <= 6:
            break
    key = sum(1 for e in etas if abs(1 - e * a) < 1)
    chk = 0
    for e in etas:
        x = Fraction(1)
        for _ in range(60):
            x = x * (1 - e * a)
            if abs(x) > 10 ** 12:
                break
        chk += abs(x) < 1
    chk = int(chk)
    out.append(item("x_gradient_descent", 3,
        f"Gradient descent is run on f(x) = ({a}/2) x^2 with each of these step sizes: {[f'{e.numerator}/{e.denominator}' if e.denominator != 1 else str(e) for e in etas]}. Starting from x = 1, how many of the step sizes make |x| shrink toward 0 as the number of updates grows?",
        key, chk, "contraction factor |1 - step*a| < 1 versus iterating 60 updates",
        f"Each update multiplies x by 1 - {a}*step, so convergence needs a step size below {Fraction(2, a)}; {key} of the listed values qualify.",
        "A step of size s multiplies x by a fixed factor each update.",
        "Convergence needs that factor to lie strictly between -1 and 1; test every step size."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c02 is deterministic and accepts seed=0 only")
    return (bias_items() + conv_items() + cf_items() + cv_items() + ddp_items() + torch_items()
            + gpu_items() + gd_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
