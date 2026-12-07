"""Check scoring, tokenization, inference and monitoring with small executable examples."""

from collections import Counter
from fractions import Fraction as F
from functools import partial
from itertools import accumulate, groupby, product
from math import ceil, lcm
import re

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_model_ops"


def quantize(rng, level, *, count=False):
    scale = F(1, rng.randrange(2, 7))
    zero = rng.randrange(-4, 5)
    xs = rng.sample(range(-12, 13), 4 + level)
    checks = [min(7, max(-8, x + zero)) for x in xs]
    a = sum((q - zero) * scale for q in checks)
    choices = [(q - zero) * scale for q in range(-8, 8)]
    b = sum(min(choices, key=lambda value: abs(value - x * scale)) for x in xs)
    if count:
        return Case(f"A 4-bit affine quantizer with scale {scale} and zero point {zero} clamps code values to "
                    f"the inclusive interval -8 through 7. Inputs are multiples of the scale with multipliers {xs}. "
                    "How many inputs change after a quantize/dequantize round trip?",
                    "An input changes precisely when its offset integer code is outside the supported interval.",
                    sum(x + zero not in range(-8, 8) for x in xs), sum(x * scale not in choices for x in xs),
                    "code boundary test + exact dequantized codebook membership",
                    "These inputs require no rounding to the quantization grid.", "Check whether each shifted code can be represented.")
    return Case(f"A signed 4-bit affine quantizer has scale {scale}, zero point {zero}, and levels -8 through 7. "
                f"Inputs are exact multiples of the scale with integer multipliers {xs}. After quantizing (clip to legal "
                "levels if necessary) and dequantizing each one, what is their sum?",
                f"For each multiplier add {zero} and clip to the allowed integer levels, giving {checks}. Subtract the "
                f"zero point from each level and multiply by {scale} before summing.", a, b,
                "affine offset and clipping + nearest representable value search", "Some multiples may be outside the represented interval.",
                "For each input, find the closest allowed dequantized value and ignore any unreachable levels.")


def tensor(rng, level, mode, *, alternate=False):
    heads = rng.randrange(2, 7)
    depth = rng.randrange(3, 13)
    tokens = rng.randrange(4, 16) + 8 * level
    batch = rng.randrange(2, 5)
    if mode == "cache":
        lengths = [rng.randrange(2, tokens + 5) for _ in range(batch)]
        lengths[0] = tokens + rng.randrange(2, 6)
        lengths[1] = tokens - rng.randrange(1, tokens)
        per_position = 2 * heads * depth
        a = per_position * sum(max(0, length - tokens) for length in lengths)
        evicted = []
        for length in lengths:
            cache = []
            for _ in range(length):
                cache.append(([0] * (heads * depth), [0] * (heads * depth)))
                if len(cache) > tokens:
                    evicted.extend(cache.pop(0))
        b = sum(map(len, evicted))
        prompt = (f"A decoder layer keeps separate key and value vectors of width {depth} for each of {heads} KV heads "
                  f"per token. It retains the most recent {tokens} tokens of each sequence, evicting older tokens. "
                  f"Starting empty, it processes sequences of lengths {lengths} with separate caches. How many scalar "
                  "entries are evicted in total across both the key and value caches?")
        work = f"Each evicted token removes {per_position} scalars. Count how far each sequence individually exceeds the cap, then multiply."
        method = "sequence overflow calculation + bounded cache allocation and eviction"
        step = "Apply the retention limit to each sequence separately, then count the keys and values of the evicted positions."
        if alternate:
            budget = rng.randrange(4, 15) * per_position + rng.randrange(per_position)
            return Case(f"An attention layer caches keys and values of width {depth} for each of {heads} KV heads "
                        f"per position. A single sequence has {budget} scalar slots reserved for its contiguous KV cache. "
                        "What is the greatest number of position entries it can retain in full?",
                        "Allocate a complete set of K and V vectors for a position before counting it.",
                        budget // per_position, len(range(per_position, budget + 1, per_position)),
                        "per-position KV storage budget + fitting positions",
                        "Partial vectors cannot be used.", "Count both K and V width for every head in a position.")
    else:
        a = batch * heads * tokens * depth
        one_head = [[0] * depth for _ in range(tokens)]
        one_sequence = [sum((row.copy() for _ in range(heads)), []) for row in one_head]
        b = sum(sum(map(len, one_sequence)) for _ in range(batch))
        if alternate:
            component = rng.randrange(heads * depth)
            sources = [head for head in range(heads) for _ in range(depth)]
            return Case(f"Multi-head attention has {heads} heads, each emitting {depth} components per token. "
                        f"Heads are concatenated in increasing zero-based head order. Which head owns zero-based "
                        f"feature {component} immediately after concatenation?",
                        "Each head occupies one contiguous block of the specified width.",
                        component // depth, sources[component], "integer block index + explicit concatenated head tags",
                        "The feature index spans the concatenated output, not the tokens.", "Divide by the head width and discard the remainder.")
        prompt = (f"A batch of {batch} sequences, each with {tokens} tokens, uses attention with {heads} parallel heads. "
                  f"Each head outputs {depth} components at every token. Before the output projection, concatenate the heads. "
                  "How many scalar components are in the resulting batch tensor?")
        work = f"Concatenation gives {heads * depth} components at each token. Multiply by the token and sequence counts."
        method = "concatenated width + tensor index enumeration"
        step = "Multiply the number of heads by head width, then multiply by the number of token positions across the batch."
    return Case(prompt, work, a, b, method, "Find every independent index of an output scalar.", step)


def context(rng, level, mode, *, alternate=False):
    width = rng.randrange(12, 27) + 8 * level
    used = rng.randrange(3, width - 3)
    hold = rng.randrange(1, min(4 + level, width - used + 1))
    if mode == "window":
        if alternate:
            blocks = [rng.randrange(1, 7) for _ in range(5 + level)]
            excess = sum(blocks) + used + hold - width
            a = next(i for i, spent in enumerate([0, *accumulate(blocks)]) if spent >= excess)
            left = blocks.copy()
            while sum(left) + used + hold > width:
                left.pop(0)
            return Case(f"A context window holds {width} total tokens. Required headers take {used} and output is "
                        f"reserved {hold}. History turns from oldest to newest take {blocks} tokens. How many oldest "
                        "turns must be removed to fit, removing full turns only?",
                        "Remove oldest whole turns until headers, retained history, and the output reserve all fit.",
                        a, len(blocks) - len(left), "prefix deficit comparison + trimming replay",
                        "Do not partially keep a removed turn.", "Compare the remaining token total with the full context budget.")
        a = max(0, width - used - hold)
        b = len(range(used, width - hold))
        return Case(f"A model can hold {width} tokens of combined input and generated output. Headers and history use {used} "
                    f"tokens, and the caller reserves {hold} for output. How many further input tokens can fit exactly?",
                    "Remove the already occupied input positions and the reserved output positions from the total capacity.",
                    a, b, "token budget subtraction + free-position enumeration", "The output reserve consumes context too.",
                    "Begin at the first unused input position and stop before the reserved suffix.")
    text = rng.randrange(width * 2, width * (4 + level))
    stride = width - hold
    a = 1 + ceil(F(text - width, stride))
    starts = list(range(0, text - width, stride)) + [ceil(F(text - width, stride)) * stride]
    b = 0
    covered = set()
    simulated = []
    position = 0
    while len(covered) < text:
        chunk = list(range(position, min(position + width, text)))
        simulated.append(chunk)
        covered.update(chunk)
        b += 1
        position = chunk[-hold]
    if alternate:
        return Case(f"Chunk a {text}-token document from the beginning using width {width} and overlap {hold}. "
                    "Stop once all tokens are covered; the final chunk can be shorter. How many tokens are in the final chunk?",
                    f"The final zero-based start is {starts[-1]}; count the remaining suffix.",
                    text - starts[-1], len(simulated[-1]), "closed-form last start + replay from previous chunk's retained suffix",
                    "Even a short final chunk begins with the required overlap.", "Subtract the last start index from document length.")
    return Case(f"A {text}-token document is chunked from left to right. Chunks have width {width} and consecutive chunks "
                f"overlap by {hold} tokens. Stop as soon as every token is covered and allow a shorter final chunk. How many chunks are built?",
                f"After the first chunk, each new start advances by {stride} tokens. The zero-based starts are {starts}.", a, b,
                "stride formula + token coverage simulation", "The first chunk contributes its full width.",
                "Advance by width minus overlap until the last token appears in an emitted chunk.",
                ((ceil(F(text, width)), "This uses disjoint chunks, ignoring the specified overlap."),
                 (len(range(0, text - width + 1, stride)), "This counts complete chunks only and omits a required short tail."),
                 (1 + ceil(F(text - width, hold)), "This advances starts by the overlap, rather than by width minus overlap."),
                 (len(range(0, text, stride)), "This keeps starting more chunks after an earlier chunk already reaches the end.")),
                range(1, text + 1))


def text_units(rng, level, mode, *, alternate=False):
    if mode == "ngram":
        width = rng.randrange(2, 4 + level)
        ks = rng.choices("abcd", k=9 + 4 * level)
        a = len({tuple(ks[i:i + width]) for i in range(len(ks) - width + 1)})
        b = len(set(zip(*(ks[offset:] for offset in range(width)))))
        if alternate:
            target = ks[:width]
            a = sum(ks[i:i + width] == target for i in range(len(ks) - width + 1))
            matches = re.findall("(?=" + "".join(target) + ")", "".join(ks))
            return Case(f"In token stream {ks}, how many occurrences of the contiguous {width}-gram {target} are "
                        "there? Count overlapping occurrences.",
                        "Slide by one token after each comparison, even after a match.", a, len(matches),
                        "contiguous slices + overlapping pattern matches",
                        "Occurrences are distinct by starting position.", "Check each start with enough remaining tokens.")
        return Case(f"The token stream is {ks}. Count the distinct contiguous {width}-grams without adding boundary tokens.",
                    f"Slide a length-{width} window one token at a time. Keep each resulting ordered tuple only once.",
                    a, b, "sliding slices + shifted zipped streams", "Order within each window matters.",
                    "Advance the window by one token and count the number of unique full-length tuples.")
    pieces = rng.choices("abcd", k=8 + 5 * level)
    a0, a1 = rng.choice(list(zip(pieces, pieces[1:])))
    merged = ""
    i = 0
    a = 0
    while i < len(pieces):
        matched = pieces[i:i + 2] == [a0, a1]
        merged += (f"[{a0}{a1}] " if matched else f"{pieces[i]} ")
        i += 2 if matched else 1
        a += 1
    regex = re.compile(a0 + a1)
    b = len(pieces) - sum(1 for _ in regex.finditer("".join(pieces)))
    if alternate:
        return Case(f"A BPE pass on tokens {pieces} merges only `{a0} {a1}` into `{a0}{a1}`, left to right "
                    "with no token used twice. How many original tokens survive as single-character tokens?",
                    "Each merge consumes two original tokens. Count only the untouched original tokens.",
                    a - merged.count("["), len(pieces) - 2 * (len(pieces) - b),
                    "explicit output tokens + nonoverlapping regex match count",
                    "A merged token is not a survivor of this kind.", "Exclude two original tokens for every merge.")
    return Case(f"A BPE pass applies only the merge `{a0} {a1}` → `{a0}{a1}` to {pieces}, scanning left to right and "
                "merging nonoverlapping adjacent pairs only. How many tokens remain after this single pass?",
                f"The post-merge token stream is `{merged.strip()}`. Each bracketed token consumes two input tokens.", a, b,
                "token-stream rewrite + nonoverlapping pattern match", "A token can participate in only one merge in this pass.",
                "On a matching pair, emit a single token and advance by two input positions. Otherwise advance by one.")


def retrieval(rng, level, mode, *, alternate=False):
    n = 5 + 2 * level
    lexical = rng.sample(range(1, n + 1), n)
    dense = rng.sample(range(1, n + 1), n)
    if mode == "rrf":
        offset = rng.randrange(3, 9)
        scores = {doc: F(1, offset + lexical.index(doc) + 1) + F(1, offset + dense.index(doc) + 1)
                  for doc in lexical}
        a = min(lexical, key=lambda doc: (-scores[doc], doc))
        denominator = lcm(*range(offset + 1, offset + n + 1))
        contributions = Counter()
        for order in (lexical, dense):
            weights = [denominator // i for i in range(offset + 1, offset + n + 1)]
            contributions.update(dict(zip(order, weights, strict=True)))
        b = max(sorted(contributions), key=contributions.get)
        if alternate:
            ref = rng.choice(lexical)
            a = sum(value > scores[ref] for value in scores.values())
            b = sum(weight > contributions[ref] for weight in contributions.values())
            return Case(f"Lexical and dense document rankings are {lexical} and {dense}. RRF gives a document "
                        f"1/({offset}+r) from each list with one-based rank r. How many documents have a strictly higher "
                        f"fused score than document {ref}?",
                        "Sum both reciprocal contributions per document and count scores strictly above the reference.",
                        a, b, "exact reciprocal scores + common-denominator integer ranking",
                        "A tie does not qualify.", "Compare both ranks together; leading either individual list does not establish the fused score.")
        wrongs = (
            (lexical[0], "This selects the lexical leader without using the dense ranking."),
            (dense[0], "This selects the dense leader without using the lexical ranking."),
            (min(lexical, key=lambda doc: (lexical.index(doc) + dense.index(doc), doc)),
             "This minimizes the sum of the ranks instead of maximizing the reciprocal sum."),
            (max(lexical, key=lambda doc: (scores[doc], doc)), "This breaks a tie in favor of the larger document ID."),
        )
        return Case(f"Lexical and dense retrievers rank the same documents as {lexical} and {dense}. Fuse by reciprocal "
                    f"rank with score 1/({offset}+r₁) + 1/({offset}+r₂), using one-based ranks. Which document ID wins? "
                    "Break ties by smaller ID.", "Compute both reciprocal weights for each ID, add them per ID and choose the highest total.",
                    a, b, "exact reciprocal scores + common-denominator integer ranking", "Use both lists even if their leaders disagree.",
                    "Give each rank its reciprocal contribution, add contributions for shared document IDs and apply the stated tie rule.",
                    wrongs, frozenset(lexical))
    cutoff = rng.randrange(2, n)
    top = lexical[:cutoff]
    a = min(top, key=dense.index)
    b = next(doc for doc in dense if doc in set(top))
    if alternate:
        target = rng.choice(top)
        chosen = set(top)
        return Case(f"The first-stage order is {lexical}, keeping its first {cutoff} documents. The global reranker "
                    f"order would be {dense}, but it reranks the retained set only. What is the one-based final rank of document {target}?",
                    "Remove unretained documents from the reranker order before counting the target's rank.",
                    1 + sum(dense.index(doc) < dense.index(target) for doc in top),
                    [doc for doc in dense if doc in chosen].index(target) + 1,
                    "eligible predecessor count + filtered rerank ordering",
                    "Global rerank position and final pool rank can differ.", "Count only retained documents ranked ahead of the target.")
    wrongs = (
        (top[0], "This keeps the first-stage leader without reranking."),
        (max(top, key=dense.index), "This reads the rerank order backward."),
        (min(top, key=lambda doc: (top.index(doc) + dense.index(doc), doc)),
         "This blends the two ranks despite the reranker replacing the first-stage order."),
    )
    return Case(f"A first-stage retriever orders documents {lexical}. Keep only its first {cutoff} documents. A cross-encoder "
                f"would globally order all documents as {dense}. Which document ID finishes first after reranking only the retained candidates?",
                f"The retained candidates are {top}. Drop everything else from the cross-encoder ranking, then take its first remaining ID.",
                a, b, "rank minimization over candidates + filtered rank scan", "The second stage only sees the first stage’s pool.",
                "Scan the reranker’s preference order, skipping every document that was outside the retained set.",
                wrongs, frozenset(top))


def majority(rng, level, mode, *, alternate=False):
    n = 3 + 2 * level
    if mode == "trees":
        trees = [(rng.randrange(2), rng.randrange(2, 9), rng.randrange(2)) for _ in range(n)]
        inputs = [tuple(rng.randrange(11) for _ in range(2)) for _ in range(4 + 2 * level)]
        votes = [[label if x[axis] >= cut else 1 - label for axis, cut, label in trees] for x in inputs]
        a = sum(sum(row) > n // 2 for row in votes)
        positives = Counter()
        for axis, cut, label in trees:
            positives.update(i for i, x in enumerate(inputs) if x[axis] in (range(cut, 11) if label else range(cut)))
        b = sum(count * 2 > n for count in positives.values())
        if alternate:
            target = rng.randrange(n)
            without = [row[:target] + row[target + 1:] for row in votes]
            changed = sum((sum(row) * 2 > n) != (sum(new) * 2 > n - 1) for row, new in zip(votes, without))
            feature, cutoff, label = trees[target]
            checked = sum((positives[i] * 2 > n) != (
                (positives[i] - int((x[feature] >= cutoff) == bool(label))) * 2 > n - 1) for i, x in enumerate(inputs))
            return Case(f"A forest's stumps are {trees}, as (zero-based feature, threshold, vote if feature ≥ threshold); "
                        f"the other branch votes its complement. Inputs are {inputs}. A strict majority votes class 1, "
                        f"ties vote class 0. Remove stump {target} (zero-based). How many predictions change?",
                        "Compare the strict majority per input before and after excluding the selected stump's vote.",
                        changed, checked, "before-and-after vote vectors + per-tree support subtraction",
                        "The majority threshold changes when a stump is removed.", "Compute the selected stump's vote for each input.")
        return Case(f"A random forest has decision stumps {trees}, each specified by (zero-based feature index, threshold, "
                    f"label on the ≥ branch). The other branch votes the opposite label. Inputs are {inputs}. "
                    "Using one vote per stump, how many inputs does the forest predict as class 1?",
                    f"The per-input vote vectors are {votes}. Count strict class-1 majorities.", a, b,
                    "per-input tree traversal + per-tree positive-region accumulation",
                    "Each tree votes using the feature selected by its own split.",
                    "Evaluate each stump on the input before counting votes across trees.")
    rows = [rng.choices((-1, 0, 1), k=n) for _ in range(5 + 2 * level)]
    rows[0] = [-1] * n
    rows[1] = [0, 1, *([-1] * (n - 2))]
    tallies = [(row.count(0), row.count(1)) for row in rows]
    a = sum(left == right for left, right in tallies)
    b = sum(sum({-1: 0, 0: -1, 1: 1}[vote] for vote in row) == 0 for row in rows)
    if alternate:
        index = rng.randrange(n)
        def outcome(x, y):
            return (x > y) - (x < y)
        changed = sum(outcome(pos, neg) != outcome(pos - (row[index] == 1), neg - (row[index] == 0))
                      for (neg, pos), row in zip(tallies, rows))
        def signed(row):
            return outcome(sum(v == 1 for v in row), sum(v == 0 for v in row))
        checked = sum(signed(row) != signed(row[:index] + row[index + 1:]) for row in rows)
        return Case(f"Weak label rules output {rows} per example. -1 means abstain; majority of remaining votes wins "
                    f"and ties are unlabeled. Remove rule {index} (zero-based column). How many examples' outcomes change, "
                    "counting a change to or from unlabeled?",
                    "Delete the selected vote per row and recompute the majority or tie on the remaining votes.",
                    changed, checked, "local vote removal + full rule-matrix replay",
                    "Removal affects only votes that were actually cast.", "Compare predicted label or unlabeled state before and after.")
    return Case(f"Weak labeling rules emit -1 to abstain, or vote 0 or 1. Their votes per example are {rows}. "
                "The label model ignores abstentions, predicts the majority of emitted votes, and leaves ties and all-abstain "
                "examples unlabeled. How many examples are left unlabeled?",
                f"The counts of actual votes (class 0, class 1) are {tallies}. Equal counts leave the example unlabeled.", a, b,
                "class-vote tally + signed evidence cancellation",
                "An abstention never counts as a class vote.", "Compare the emitted vote counts, treating a row of only abstentions as a tie.")


def regression_loss(rng, level, mode, *, alternate=False):
    truth = rng.sample(range(-9, 15), 4 + 2 * level)
    offsets = rng.sample(range(-7, 8), len(truth))
    predicted = [y + offset for y, offset in zip(truth, offsets)]
    if mode == "distill":
        truth = [F(1 + (y % 7), 8) for y in truth]
        predicted = [F(1 + (y % 7), 8) for y in predicted]
        prompt = (f"A student binary model outputs positive-class probabilities [{', '.join(map(str, predicted))}]. Its teacher supplies soft target "
                  f"probabilities [{', '.join(map(str, truth))}] in the same order. Using the stated distillation loss, mean squared error against "
                  "teacher targets, find the loss.")
    else:
        prompt = f"Regression targets are {truth} and paired predictions are {predicted}. Find the mean squared error."
    a = F(sum((x - y) ** 2 for x, y in zip(truth, predicted)), len(truth))
    b = F(sum(x * x for x in truth) + sum(y * y for y in predicted)
          - 2 * sum(x * y for x, y in zip(truth, predicted)), len(truth))
    if alternate:
        i = rng.randrange(len(truth))
        replaced = predicted.copy()
        replaced[i] = truth[i]
        decrease = (truth[i] - predicted[i]) ** 2 / F(len(truth))
        check = b - sum((x - y) ** 2 for x, y in zip(truth, replaced)) / F(len(truth))
        source = "teacher soft targets" if mode == "distill" else "regression targets"
        return Case(f"The {source} are [{', '.join(map(str, truth))}] and paired predictions are "
                    f"[{', '.join(map(str, predicted))}]. Set prediction {i} (zero-based) to its corresponding target. "
                    "By how much does mean squared error decrease?",
                    "The edit removes one squared residual while leaving the average's denominator fixed.",
                    decrease, check, "local squared residual + aggregate before-and-after losses",
                    "The other residuals do not change.", "Divide the removed squared error by the original number of pairs.")
    return Case(prompt, f"Square each paired residual, giving {[str((x - y) ** 2) for x, y in zip(truth, predicted)]}. "
                "Take their mean.", a, b, "squared residual sum + expanded inner-product identity",
                "Pair predictions with the corresponding targets.", "Square the residuals before averaging, so their signs do not cancel.")


def history(rng, level, mode, *, alternate=False):
    count = 7 + 3 * level
    n = rng.randrange(5, 9)
    events = [rng.randrange(n) for _ in range(count)]
    if mode == "cache":
        versions = [rng.randrange(2) for _ in events]
        requests = [(events[0], 0), (events[0], 1), (events[0], 0), *zip(events, versions)]
        a = len(requests) - len(set(requests))
        b = sum(any(old == pair for old in requests[:i]) for i, pair in enumerate(requests))
        prompt = (f"A prediction service caches deterministic outputs by (input ID, model version), starting empty and "
                  f"with no expiry. Requests are {requests} in order, and the first request for any pair runs inference. "
                  "How many requests reuse a cached prediction?")
        work = "A first occurrence of a pair is a miss, even when the input already has a cached result from the other version."
        method = "distinct compound keys + earlier request search"
        step = "The same input and the same model version must both match a previous request for a hit."
        if alternate:
            switch = rng.randrange(2, len(requests))
            refresh = requests[switch][1]
            post = {pair for pair in requests[:switch] if pair[1] != refresh}
            misses = []
            for i, pair in enumerate(requests[switch:], switch):
                if pair not in post:
                    misses.append(i)
                    post.add(pair)
            b = sum(pair not in (requests[switch:i] if pair[1] == refresh else requests[:i])
                    for i, pair in enumerate(requests[switch:], switch))
            return Case(f"An initially empty prediction cache uses (input ID, model version) as its key. Requests in "
                        f"order are {requests}. Just before zero-based request {switch}, purge all cached entries for "
                        f"version {refresh} only. How many requests from that index onward need fresh inference?",
                        f"Only the purged version loses entries. After the purge, misses occur at positions {misses}.",
                        len(misses), b, "version-specific purge replay + pre/post first-occurrence scans",
                        "Keys from other versions survive the purge.", "For the purged version ignore only the history before the purge.")
    else:
        limit = rng.randrange(1, n)
        min_windows = rng.randrange(2, 4 + level)
        events += [0] * min_windows
        low = [i for i, k in enumerate(events, 1) if k < limit]
        windows = set(low)
        a = next(i for i in low if set(range(i - min_windows + 1, i + 1)) <= windows)
        streak = 0
        for b, value in enumerate(events, 1):
            streak = streak + 1 if value < limit else 0
            if streak == min_windows:
                break
        prompt = (f"Held-out correct-prediction counts for successive equal-size monitoring windows are {events}, with "
                  f"{n} labeled observations per window. A policy triggers retraining after {min_windows} consecutive windows "
                  f"with fewer than {limit} correct. In which one-based window does it first trigger?")
        work = f"The below-threshold windows are {low}. Find the end of the first run of {min_windows} consecutive windows."
        method = "set of qualifying windows + monitoring policy state machine"
        step = "Reset a run when a window meets or exceeds the threshold."
        if alternate:
            best = max((len(list(group)) for flag, group in groupby(events, key=lambda k: k < limit) if flag), default=0)
            maximum = current = 0
            for value in events:
                current = current + 1 if value < limit else 0
                maximum = max(current, maximum)
            return Case(f"Monitoring windows have correct-prediction counts {events}. A retraining streak consists "
                        f"of consecutive windows with fewer than {limit} correct predictions. What is the longest such streak?",
                        "Split the windows into runs of qualifying and nonqualifying results. Take the longest qualifying run.",
                        best, maximum, "run grouping + monitoring state replay",
                        "One window meeting the threshold interrupts the streak.", "Track both the current streak and the longest so far.")
    return Case(prompt, work, a, b, method, "The order of the observations is given.", step)


def arima(rng, level, *, alternate=False):
    count = 6 + 2 * level
    xs = rng.sample(range(10, 50), count)
    phi = F(rng.randrange(1, 4), 4)
    difference = xs[-1] - xs[-2]
    steps = 2 + level if alternate else 1
    # An exact finite mixture: at each step the current change persists with
    # probability phi, or becomes zero and stays there for the rest of the path.
    def replay(tickets):
        value, change = xs[-1], difference
        for ticket in tickets:
            if ticket >= phi.numerator:
                change = 0
            value += change
        return value

    paths = product(range(phi.denominator), repeat=steps)
    checked = F(sum(map(replay, paths)), phi.denominator ** steps)
    a = xs[-1] + sum(phi ** i * difference for i in range(1, steps + 1))
    question = ("What is the forecasted change from the last observed value to the end of the forecast horizon?"
                if alternate else "What level does the forecast give on the original scale?")
    return Case(f"An ARIMA(1,1,0) model with zero drift observes {xs}. Its AR coefficient on first differences is "
                f"{phi}, with a {steps}-step forecast horizon. {question}",
                f"The last difference is {difference}. Generate forecast differences through the horizon using {phi} "
                "and sum them. Add this change to the last level only if asked for the forecast level.",
                a - xs[-1] if alternate else a, checked - xs[-1] if alternate else checked,
                "geometric differenced forecast + exhaustive finite-mixture paths", "The AR process is on changes in the series.",
                "Take the final first difference, apply the AR coefficient, then undo differencing from the last observed level.")


def resize(rng, level, mode, *, alternate=False):
    height, width = rng.randrange(3, 8) + level, rng.randrange(5, 9) + level
    xs = [rng.sample(range(10, 80), width) for _ in range(height)]
    row, col = rng.randrange(height), rng.randrange(width)
    if mode == "flip":
        lo, hi = sorted(rng.sample(range(width + 1), 2))
        crop = width - lo - rng.randrange(1, hi - lo + 1)
        a = height * max(0, min(crop, width - lo) - (width - hi))
        labels = [[lo <= j < hi for j in range(width)] for _ in range(height)]
        b = sum(sum(line[::-1][:crop]) for line in labels)
        prompt = (f"An image is {height} rows by {width} columns. An object's bounding box covers every row and "
                  f"zero-based columns [{lo}, {hi}) (left inclusive, right exclusive). Apply a horizontal flip and "
                  f"then crop to the leftmost {crop} columns. How many pixels of the transformed box remain visible?")
        work = f"The flipped box spans columns [{width - hi}, {width - lo}). Intersect it with the crop and multiply by the height."
        method = "flipped bounding-box intersection + transformed pixel mask"
        step = "Transform the object's annotation with the image before clipping it to the crop."
        if alternate:
            y, x = rng.randrange(1, height), rng.randrange(1, width)
            orig = xs[y][x]
            flags = [[(r, c) == (y, x) for c in range(width)] for r in range(height)]
            flat = [flag for line in flags[::-1] for flag in line[::-1]]
            return Case(f"Augment image {xs} with a horizontal flip followed by a vertical flip. A labeled pixel "
                        f"is at zero-based input row {y}, column {x}, with pixel value {orig}. What is its new "
                        "zero-based row-major linear index?",
                        "Reflect each coordinate around its axis midpoint, then multiply the row by width and add the column.",
                        (height - 1 - y) * width + width - 1 - x,
                        flat.index(True), "two coordinate reflections + explicit tagged flip",
                        "Both flips move the annotation with the image.", "Rows are stored consecutively, each with the full original width.")
    else:
        a = xs[row][col]
        output = [line for line in xs for _ in range(2)]
        output = [[x for x in line for _ in range(2)] for line in output]
        j = 2 * row + rng.randrange(2)
        k = 2 * col + rng.randrange(2)
        b = output[j][k]
        prompt = (f"OpenCV `INTER_NEAREST` enlarges image {xs} by exactly 2 along each axis. What value is now at "
                  f"zero-based output row {j}, column {k}?")
        work = f"Each source pixel repeats as a 2 × 2 block. Floor-dividing output coordinates by two gives source row {row}, column {col}."
        method = "source coordinate mapping + explicit pixel duplication"
        step = "Nearest-neighbor zoom at this exact integer factor duplicates source rows and columns."
        if alternate:
            target = xs[row][col]
            return Case(f"OpenCV doubles each axis with INTER_NEAREST on image {xs}. How many output pixels have "
                        f"value {target}?",
                        "Each source occurrence produces four copies in its own 2 × 2 output block.",
                        4 * sum(line.count(target) for line in xs), sum(line.count(target) for line in output),
                        "source multiplicity times block area + duplicated image scan",
                        "The same value can occur more than once in the source.", "Every source pixel generates four output pixels.")
    return Case(prompt, work, a, b, method, "Trace the requested output position back to an input position.", step)


def filters(rng, level, *, alternate=False):
    n = 4 + level
    xs = [rng.sample(range(5, 32), n) for _ in range(n)]
    r, c = rng.randrange(n - 2), rng.randrange(n - 2)
    direct = [xs[y][x] for y, x in product(range(r, r + 3), range(c, c + 3))]
    a = F(sum(direct), len(direct))
    horizontal = [F(sum(row[c:c + 3]), 3) for row in xs]
    b = F(sum(horizontal[r:r + 3]), 3)
    if alternate:
        shift = rng.randrange(1, 10)
        return Case(f"A grayscale image {xs} uses a valid 3 × 3 mean filter with stride one and no clipping. "
                    f"Increase input pixel ({r}, {c}) by {shift} (zero-based row, column). By how much does output "
                    f"pixel ({r}, {c}) increase?",
                    "The edited pixel lies in the requested window. Only one of its nine terms changes.",
                    F(shift, 9), F(sum(direct) + shift, 9) - b,
                    "single-pixel linearity + recomputed window average",
                    "The output coordinates identify the top-left of the input window.", "The changed term has weight one ninth.")
    return Case(f"A grayscale input is {xs}. Apply a 3 × 3 mean filter with stride one, using valid windows only. What "
                f"value is emitted at zero-based output row {r}, column {c}?",
                f"The window contains {direct}. Add the nine values and divide by nine.", a, b,
                "2-D window mean + separable horizontal/vertical passes", "The output coordinate marks the upper-left corner of a valid window.",
                "Average the next three entries in each of three rows. Then average those three row means.")


def anomaly(rng, level, *, alternate=False):
    half = 2 + level
    spread = rng.randrange(3, 7)
    midpoint = rng.randrange(10, 31)
    deviations = rng.sample(range(1, 13), half)
    training = [midpoint] + [midpoint + signal * d for d in deviations for signal in (-1, 1)]
    observations = rng.sample(range(midpoint - 15, midpoint + 16), 6 + 2 * level)
    a = sum(abs(x - midpoint) > spread for x in observations)
    center = sorted(training)[len(training) // 2]
    legal = set(range(center - spread, center + spread + 1))
    b = len(set(observations) - legal)
    if alternate:
        count = rng.randrange(1, len(observations))
        distances = sorted(abs(x - midpoint) for x in observations)
        checked = next(r for r in range(16) if len(set(observations) - set(range(center - r, center + r + 1))) <= count)
        return Case(f"Reference values {training} define the center as their median. An anomaly rule flags a value "
                    f"strictly farther than an integer radius from that center. For values {observations}, what is "
                    f"the smallest nonnegative radius that flags at most {count} observations?",
                    "Sort absolute distances. The radius must cover enough observations to leave no more than the allowed count outside.",
                    distances[-count - 1], checked, "distance order statistic + exhaustive closed-interval radius search",
                    "Observations on the radius are accepted.", "Retain at least the total count minus the alarm budget.")
    return Case(f"An anomaly rule centers on the median of reference values {training}. It flags a new value if it is more "
                f"than {spread} units from that center. How many observations in {observations} are flagged?",
                f"The reference values balance around their median {center}. Accept values in the closed interval "
                f"[{center - spread}, {center + spread}] and count the others.", a, b,
                "symmetric median with direct distances + sorted median and range subtraction",
                "Compute the center on the reference values only.", "A value on either boundary is allowed. Count only observations outside both cutoffs.")


BUILDERS = {
    "x_inference_optimization_quantization": quantize, "x_kv_cache": partial(tensor, mode="cache"),
    "x_multi_head_attention": partial(tensor, mode="multi-head"), "x_context_windows": partial(context, mode="window"),
    "x_rag_chunking": partial(context, mode="chunk"), "x_n_grams": partial(text_units, mode="ngram"),
    "x_tokenization_bpe_wordpiece": partial(text_units, mode="bpe"), "x_hybrid_search": partial(retrieval, mode="rrf"),
    "x_retrieval_and_re_ranking": partial(retrieval, mode="rerank"), "x_random_forest": partial(majority, mode="trees"),
    "x_weak_supervision": partial(majority, mode="weak"), "x_loss_functions": partial(regression_loss, mode="loss"),
    "x_inference_optimization_distillation": partial(regression_loss, mode="distill"),
    "x_caching_predictions": partial(history, mode="cache"), "x_retraining_triggers": partial(history, mode="monitor"),
    "x_time_series_arima": arima, "x_image_processing_augmentation": partial(resize, mode="flip"),
    "x_image_processing_opencv": partial(resize, mode="opencv"), "x_image_processing_filters": filters,
    "x_anomaly_detection": anomaly,
}


ALTERNATES = {skill: partial(builder, **{"count" if builder is quantize else "alternate": True})
              for skill, builder in BUILDERS.items()}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
