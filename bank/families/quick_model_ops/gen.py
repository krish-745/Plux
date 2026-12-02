"""Check scoring, tokenization, inference and monitoring with small executable examples."""

from collections import Counter
from fractions import Fraction as F
from functools import partial
from itertools import combinations, product
from math import ceil
import re

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_model_ops"


def quantize(rng, level):
    scale = F(1, rng.randrange(2, 7))
    zero = rng.randrange(-4, 5)
    xs = rng.sample(range(-12, 13), 4 + level)
    checks = [min(7, max(-8, x + zero)) for x in xs]
    a = sum((q - zero) * scale for q in checks)
    choices = [(q - zero) * scale for q in range(-8, 8)]
    b = sum(min(choices, key=lambda value: abs(value - x * scale)) for x in xs)
    return Case(f"A signed 4-bit affine quantizer has scale {scale}, zero point {zero}, and levels -8 through 7. "
                f"Inputs are exact multiples of the scale with integer multipliers {xs}. After quantizing (clip to legal "
                "levels if necessary) and dequantizing each one, what is their exact sum?",
                f"For each multiplier add {zero} and clip to the allowed integer levels, giving {checks}. Subtract the "
                f"zero point from each level and multiply by {scale} before summing.", a, b,
                "affine offset and clipping + nearest representable value search", "Some multiples may be outside the represented interval.",
                "For each input, find the closest allowed dequantized value and ignore any unreachable levels.")


def tensor(rng, level, mode):
    heads = rng.randrange(2, 7)
    depth = rng.randrange(3, 13)
    tokens = rng.randrange(4, 16) + 8 * level
    batch = rng.randrange(2, 5)
    if mode == "cache":
        layers = rng.randrange(2, 8) + level
        a = 2 * batch * heads * tokens * depth * layers
        b = sum(1 for _ in product("KV", range(batch), range(heads), range(tokens), range(depth), range(layers)))
        prompt = (f"A decoder has {layers} layers. In each layer, it caches one key and one value vector of width {depth} "
                  f"for each of {heads} heads and each of {tokens} positions in each of {batch} sequences. How many scalars are cached?")
        work = "For each layer, index by sequence, head, position, key/value and component. Multiply all axis lengths."
        method = "KV shape product + index exhaustion"
        step = "Count keys and values separately at every retained position, then include all heads, sequences and layers."
    else:
        a = batch * heads * tokens * depth
        b = sum(1 for _ in product(range(batch), range(tokens), range(heads), range(depth)))
        prompt = (f"A batch of {batch} sequences, each with {tokens} tokens, uses attention with {heads} parallel heads. "
                  f"Each head outputs {depth} components at every token. Before the output projection, concatenate the heads. "
                  "How many scalar components are in the resulting batch tensor?")
        work = f"Concatenation gives {heads * depth} components at each token. Multiply by the token and sequence counts."
        method = "concatenated width + tensor index enumeration"
        step = "Multiply the number of heads by head width, then multiply by the number of token positions across the batch."
    return Case(prompt, work, a, b, method, "Find every independent index of an output scalar.", step)


def context(rng, level, mode):
    width = rng.randrange(12, 27) + 8 * level
    used = rng.randrange(3, width - 3)
    hold = rng.randrange(1, 4 + level)
    if mode == "window":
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
    for i in range(0, text, stride):
        covered.update(range(i, min(i + width, text)))
        b += 1
        if len(covered) == text:
            break
    return Case(f"A {text}-token document is chunked from left to right. Chunks have width {width} and consecutive chunks "
                f"overlap by {hold} tokens. Stop as soon as every token is covered and allow a shorter final chunk. How many chunks are built?",
                f"After the first chunk, each new start advances by {stride} tokens. The zero-based starts are {starts}.", a, b,
                "stride formula + token coverage simulation", "The first chunk contributes its full width.",
                "Advance by width minus overlap until the last token appears in an emitted chunk.")


def text_units(rng, level, mode):
    if mode == "ngram":
        width = rng.randrange(2, 4 + level)
        ks = rng.choices("abcd", k=9 + 4 * level)
        a = len({tuple(ks[i:i + width]) for i in range(len(ks) - width + 1)})
        b = len(set(zip(*(ks[offset:] for offset in range(width)))))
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
    return Case(f"A BPE pass applies only the merge `{a0} {a1}` → `{a0}{a1}` to {pieces}, scanning left to right and "
                "merging nonoverlapping adjacent pairs only. How many tokens remain after this single pass?",
                f"The post-merge token stream is `{merged.strip()}`. Each bracketed token consumes two input tokens.", a, b,
                "token-stream rewrite + nonoverlapping pattern match", "A token can participate in only one merge in this pass.",
                "On a matching pair, emit a single token and advance by two input positions. Otherwise advance by one.")


def retrieval(rng, level, mode):
    n = 5 + 2 * level
    lexical = rng.sample(range(1, n + 1), n)
    dense = rng.sample(range(1, n + 1), n)
    if mode == "rrf":
        offset = rng.randrange(3, 9)
        scores = {doc: F(1, offset + lexical.index(doc) + 1) + F(1, offset + dense.index(doc) + 1)
                  for doc in lexical}
        a = min(lexical, key=lambda doc: (-scores[doc], doc))
        contributions = Counter()
        for order in (lexical, dense):
            contributions.update({doc: F(1, offset + rank) for rank, doc in enumerate(order, 1)})
        b = max(sorted(contributions), key=contributions.get)
        return Case(f"Lexical and dense retrievers rank the same documents as {lexical} and {dense}. Fuse by reciprocal "
                    f"rank with score 1/({offset}+r₁) + 1/({offset}+r₂), using one-based ranks. Which document ID wins? "
                    "Break ties by smaller ID.", "Compute both reciprocal weights for each ID, add them per ID and choose the highest total.",
                    a, b, "direct per-document scores + accumulated rank contributions", "Use both lists even if their leaders disagree.",
                    "Give each rank its reciprocal contribution, add contributions for shared document IDs and apply the stated tie rule.")
    cutoff = rng.randrange(2, n)
    top = lexical[:cutoff]
    a = min(top, key=dense.index)
    b = next(doc for doc in dense if doc in set(top))
    return Case(f"A first-stage retriever orders documents {lexical}. Keep only its first {cutoff} documents. A cross-encoder "
                f"would globally order all documents as {dense}. Which document ID finishes first after reranking only the retained candidates?",
                f"The retained candidates are {top}. Drop everything else from the cross-encoder ranking, then take its first remaining ID.",
                a, b, "rank minimization over candidates + filtered rank scan", "The second stage only sees the first stage’s pool.",
                "Scan the reranker’s preference order, skipping every document that was outside the retained set.")


def majority(rng, level, mode):
    n = 3 + 2 * level
    rows = [rng.choices((0, 1), k=n) for _ in range(5 + 2 * level)]
    threshold = n // 2 + 1
    a = sum(sum(row) >= threshold for row in rows)
    b = sum(sorted(row)[n // 2] for row in rows)
    if mode == "trees":
        model = f"A random forest contains {n} binary trees. Each input’s row lists the individual tree votes."
    else:
        model = f"A weak-supervision system uses {n} binary labeling rules, with no abstentions. Each row lists one example’s rule outputs."
    return Case(f"{model} Take the majority vote on each row of {rows}. How many rows receive class 1?",
                f"A row receives class 1 if at least {threshold} entries are 1. Count the rows that meet the threshold.", a, b,
                "strict majority threshold + binary median", "Treat each row independently.",
                "A row’s median is its majority label because the vote count is odd.")


def regression_loss(rng, level, mode):
    truth = rng.sample(range(-9, 15), 4 + 2 * level)
    offsets = rng.sample(range(-7, 8), len(truth))
    predicted = [y + offset for y, offset in zip(truth, offsets)]
    if mode == "distill":
        truth = [F(1 + (y % 7), 8) for y in truth]
        predicted = [F(1 + (y % 7), 8) for y in predicted]
        prompt = (f"A student binary model outputs positive-class probabilities [{', '.join(map(str, predicted))}]. Its teacher supplies soft target "
                  f"probabilities [{', '.join(map(str, truth))}] in the same order. Using the stated distillation loss, mean squared error against "
                  "teacher targets, find the exact loss.")
    else:
        prompt = f"Regression targets are {truth} and paired predictions are {predicted}. Find the exact mean squared error."
    a = F(sum((x - y) ** 2 for x, y in zip(truth, predicted)), len(truth))
    b = F(sum(x * x for x in truth) + sum(y * y for y in predicted)
          - 2 * sum(x * y for x, y in zip(truth, predicted)), len(truth))
    return Case(prompt, f"Square each paired residual, giving {[str((x - y) ** 2) for x, y in zip(truth, predicted)]}. "
                "Take their mean.", a, b, "squared residual sum + expanded inner-product identity",
                "Pair predictions with the corresponding targets.", "Square the residuals before averaging, so their signs do not cancel.")


def history(rng, level, mode):
    count = 7 + 3 * level
    n = rng.randrange(5, 9)
    events = [rng.randrange(n) for _ in range(count)]
    if mode == "cache":
        a = count - len(set(events))
        seen = set()
        b = 0
        for event in events:
            b += event in seen
            seen.add(event)
        prompt = (f"A prediction service caches deterministic outputs by input ID for one fixed model version. The cache "
                  f"starts empty and never expires during requests {events}. How many requests reuse a cached prediction?")
        work = f"There are {len(set(events))} first-seen IDs. Each triggers one inference; all other calls reuse results."
        method = "distinct input count + sequential cache replay"
        step = "Track which IDs have already had a prediction produced by this model version."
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
    return Case(prompt, work, a, b, method, "The order of the observations is given.", step)


def arima(rng, level):
    count = 6 + 2 * level
    xs = rng.sample(range(10, 50), count)
    phi = F(rng.randrange(1, 4), 4)
    difference = xs[-1] - xs[-2]
    a = xs[-1] + phi * difference
    b = (1 + phi) * xs[-1] - phi * xs[-2]
    return Case(f"An ARIMA(1,1,0) model with zero drift is fitted to {xs}. Its AR coefficient on first differences is "
                f"{phi}. What exact one-step forecast does it give on the original scale?",
                f"The last difference is {difference}. Forecast the next difference by multiplying by {phi}, then add it to the last level.",
                a, b, "differenced AR forecast + substituted levels formula", "The AR process is on changes in the series.",
                "Take the final first difference, apply the AR coefficient, then undo differencing from the last observed level.")


def resize(rng, level, mode):
    height, width = rng.randrange(3, 8) + level, rng.randrange(5, 9) + level
    xs = [rng.sample(range(10, 80), width) for _ in range(height)]
    row, col = rng.randrange(height), rng.randrange(width)
    if mode == "flip":
        a = xs[row][width - 1 - col]
        output = [[*reversed(line)] for line in xs]
        b = output[row][col]
        prompt = f"Horizontally flip grayscale image {xs} as augmentation. Which value is now at zero-based row {row}, column {col}?"
        work = f"A horizontal flip keeps the row and reflects the column through the image midpoint. Read original column {width - 1 - col}."
        method = "reflected coordinate + explicit row reversal"
        step = "Keep the row fixed and reflect the column around the width’s midpoint."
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
    return Case(prompt, work, a, b, method, "Trace the requested output position back to an input position.", step)


def filters(rng, level):
    n = 4 + level
    xs = [rng.sample(range(5, 32), n) for _ in range(n)]
    r, c = rng.randrange(n - 2), rng.randrange(n - 2)
    direct = [xs[y][x] for y, x in product(range(r, r + 3), range(c, c + 3))]
    a = F(sum(direct), len(direct))
    horizontal = [F(sum(row[c:c + 3]), 3) for row in xs]
    b = F(sum(horizontal[r:r + 3]), 3)
    return Case(f"A grayscale input is {xs}. Apply a 3 × 3 mean filter with stride one, using valid windows only. What exact "
                f"value is emitted at zero-based output row {r}, column {c}?",
                f"The window contains {direct}. Add the nine values and divide by nine.", a, b,
                "2-D window mean + separable horizontal/vertical passes", "The output coordinate marks the upper-left corner of a valid window.",
                "Average the next three entries in each of three rows. Then average those three row means.")


def anomaly(rng, level):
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


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
