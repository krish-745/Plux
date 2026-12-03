"""Numeric checks for bounded concepts in bank v41 chunk 11."""

from collections import defaultdict
from itertools import permutations, product

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c11"


def _case(prompt, result, checked, method, work, nudge, step):
    return Case(prompt, work, result, checked, method, nudge, step)


def diffusion_schedule(rng, level):
    total = rng.randint(8 + level * 2, 14 + level * 3)
    stride = rng.randint(1, 3 + level)
    steps = list(range(total - 1, -1, -stride))
    checked_steps = []
    timestep = total - 1
    while timestep >= 0:
        checked_steps.append(timestep)
        timestep -= stride
    return _case(
        f"A shortened reverse diffusion sampler starts at timestep {total - 1} and visits "
        f"t={total - 1}, {total - 1}-{stride}, {total - 1}-2·{stride}, ... while t ≥ 0. "
        "It calls the denoising network once at each visited timestep. How many network calls are made?",
        len(steps), len(checked_steps), "range schedule construction + decrementing timestep simulation",
        f"The listed schedule is {steps}; one network call is made for each listed timestep, for {len(steps)} calls.",
        "Count visited reverse timesteps, including both the first timestep and any final nonnegative timestep.",
        "Start at the stated timestep, subtract the stride repeatedly, and stop before the value becomes negative.",
    )


def diffusion_evaluations(rng, level):
    total = rng.randint(10 + level * 2, 18 + level * 3)
    stride = rng.randint(1, 4 + level)
    schedule = range(total - 1, -1, -stride)
    calls = sum(1 for _ in schedule)
    manually_listed = []
    current = total - 1
    while current >= 0:
        manually_listed.append(current)
        current -= stride
    return _case(
        f"A deterministic diffusion sampler uses timesteps from {total - 1} down to 0 in jumps of {stride}. "
        "The denoiser runs once per timestep that is reached. How many denoiser evaluations occur?",
        calls, len(manually_listed), "range iteration + explicit schedule simulation",
        f"The reached timestep list is {manually_listed}, so the sampler makes {calls} evaluations.",
        "The last jump may pass below zero; that does not add an evaluation.",
        "List the nonnegative timesteps reached by repeatedly subtracting the jump size.",
    )


def umap_union_edges(rng, level):
    n = 5 + level
    directed = set()
    for source in range(n):
        for target in range(n):
            if source != target and rng.random() < 0.25 + 0.04 * level:
                directed.add((source, target))
    edges = {tuple(sorted(edge)) for edge in directed}
    checked_edges = [(a, b) for a in range(n) for b in range(a + 1, n)
                     if (a, b) in directed or (b, a) in directed]
    listed = sorted(directed)
    return _case(
        f"A UMAP k-nearest-neighbor graph on vertices 0 through {n - 1} has directed neighbor entries {listed}. "
        "After fuzzy union symmetrization, an undirected edge is present when either direction was listed. "
        "How many undirected edges are present?",
        len(edges), len(checked_edges), "canonical pair set + exhaustive upper-triangle scan",
        f"Collapsing reciprocal directed entries gives {sorted(edges)}, which contains {len(edges)} edges.",
        "For the fuzzy union, a pair is retained if at least one of its directed memberships is nonzero.",
        "Scan each unordered pair once and include it when either direction appears in the neighbor entries.",
    )


def umap_reciprocal_pairs(rng, level):
    n = 6 + level
    directed = set()
    for source in range(n):
        for target in range(n):
            if source != target and rng.random() < 0.18 + 0.04 * level:
                directed.add((source, target))
    reciprocal = {tuple(sorted((a, b))) for a, b in directed if (b, a) in directed}
    checked = sum(1 for a in range(n) for b in range(a + 1, n)
                  if (a, b) in directed and (b, a) in directed)
    return _case(
        f"For the directed neighbor entries {sorted(directed)} in a UMAP graph, fuzzy union keeps an undirected "
        "edge if either direction is present. How many kept edges had entries in both directions before union?",
        len(reciprocal), checked, "reciprocal canonical-pair set + pairwise enumeration",
        f"The reciprocal pairs are {sorted(reciprocal)}, so {len(reciprocal)} edges had both directions listed.",
        "Count unordered pairs for which both directed neighbor entries occur.",
        "Check each pair a < b for membership of both (a, b) and (b, a).",
    )


def fastapi_routes(rng, level):
    methods = ["GET", "POST", "PUT", "DELETE"]
    routes = [(rng.choice(methods), f"/items/{i}") for i in range(3 + level * 2)]
    registrations = list(routes)
    checked = sum(1 for method in methods for path in [r[1] for r in routes]
                  if (method, path) in routes)
    return _case(
        f"A FastAPI app registers these explicit method-path route pairs: {routes}. "
        "How many route registrations are listed?",
        len(registrations), checked, "registration-list length + method/path enumeration",
        f"Each listed method-path pair is one registration; there are {len(registrations)}.",
        "Count each method-path pair once; different HTTP methods would be separate registrations.",
        "Enumerate the listed pairs and count them without inferring any unlisted routes.",
    )


def django_routes(rng, level):
    names = ["home", "items", "detail", "health", "search", "login", "logout"]
    count = 3 + level * 2
    patterns = [(f"path_{i}", rng.choice(names), i) for i in range(count)]
    by_name = defaultdict(list)
    for pattern, view, position in patterns:
        by_name[view].append((pattern, position))
    checked = sum(len(rows) for rows in by_name.values())
    return _case(
        f"A Django urlpatterns list contains these entries (name, view, list position): {patterns}. "
        "How many URL pattern entries are registered?",
        len(patterns), checked, "urlpatterns length + grouped view enumeration",
        f"Every tuple is a separate URL pattern, even when views repeat; the list has {len(patterns)} entries.",
        "Repeated views do not merge URL patterns; count list entries.",
        "Group or enumerate all positions and count each registered pattern exactly once.",
    )


def jax_broadcast_shape(rng, level):
    shapes = []
    for _ in range(2 + (level > 1)):
        dims = tuple(rng.choice((1, 2, 3, 4)) for _ in range(rng.randint(1, 3)))
        shapes.append(dims)
    rank = max(map(len, shapes))
    padded = [(1,) * (rank - len(shape)) + shape for shape in shapes]
    out = tuple(max(dims[axis] for dims in padded) for axis in range(rank))
    result = 1
    for dim in out:
        result *= dim
    checked = len(set(product(*(range(dim) for dim in out))))
    return _case(
        f"JAX elementwise broadcasting combines arrays with shapes {shapes}. "
        f"Their right-aligned dimensions are compatible. How many elements are in the output array?",
        result, checked, "right-aligned dimension product + explicit output-index enumeration",
        f"The broadcast output shape is {out}; multiplying its dimensions gives {result} elements.",
        "Align dimensions from the right; each aligned size is the maximum compatible size.",
        "Multiply the dimensions of the output shape, or enumerate its valid index tuples.",
    )


def jax_broadcast_rank(rng, level):
    base = [rng.randint(2, 4) for _ in range(2 + level)]
    shapes = [tuple(base), (1,) + tuple(base[1:]), (1,) * len(base)]
    aligned = [tuple(1 if i < len(base) - len(shape) else shape[i - (len(base) - len(shape))]
                     for i in range(len(base))) for shape in shapes]
    out = tuple(max(shape[axis] for shape in aligned) for axis in range(len(base)))
    result = 1
    for dim in out:
        result *= dim
    indexes = list(product(*(range(dim) for dim in out)))
    return _case(
        f"Three JAX arrays have shapes {shapes} and are combined elementwise by broadcasting. "
        f"How many values are in the resulting array?",
        result, len(indexes), "broadcast axis maxima + enumeration of output indices",
        f"Right alignment gives output shape {out}; its element count is {result}.",
        "A dimension of size 1 expands to the other compatible size.",
        "Right-align all shapes, find the output size on each axis, then multiply those sizes.",
    )


def _topological_count(n, dependencies):
    predecessors = {node: {a for a, b in dependencies if b == node} for node in range(n)}
    memo = {0: 1}
    full = (1 << n) - 1
    for mask in range(full + 1):
        ways = memo.get(mask, 0)
        for node in range(n):
            bit = 1 << node
            if not mask & bit and all(mask & (1 << prev) for prev in predecessors[node]):
                memo[mask | bit] = memo.get(mask | bit, 0) + ways
    return memo.get(full, 0)


def compose_start_orders(rng, level):
    n = 4 + level
    deps = {(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.25}
    result = _topological_count(n, deps)
    checked = sum(1 for order in permutations(range(n))
                  if all(order.index(a) < order.index(b) for a, b in deps))
    labels = [f"svc{i}" for i in range(n)]
    readable = [(labels[a], labels[b]) for a, b in sorted(deps)]
    return _case(
        f"A Docker Compose project has services {labels}; each dependency pair (A, B) means A must start "
        f"before B: {readable}. How many complete startup orders satisfy all dependencies?",
        result, checked, "subset dynamic programming + exhaustive service permutations",
        f"The dependency constraints permit {result} topological startup orders.",
        "A service can start only after every service it depends on has started.",
        "Count topological orders: repeatedly choose any remaining service whose predecessors are already placed.",
    )


def compose_order_count(rng, level):
    n = 4 + level
    deps = {(0, 2), (1, 2)}
    if level > 0:
        deps.add((2, 3))
    if level > 1:
        deps.add((1, 4))
    result = _topological_count(n, deps)
    orders = [order for order in permutations(range(n))
              if all(order.index(a) < order.index(b) for a, b in deps)]
    return _case(
        f"A Compose file has services svc0 through svc{n - 1} with startup dependencies {sorted(deps)} "
        "(each pair A, B requires A before B). How many startup orders are valid?",
        result, len(orders), "bitmask topological-order dynamic program + permutation enumeration",
        f"There are {len(orders)} valid complete orders under the listed dependencies.",
        "Independent services may appear in either order, subject to every listed precedence constraint.",
        "Enumerate service permutations and retain only those where every dependency's first service comes earlier.",
    )


def _char_ngrams(word, low, high):
    wrapped = f"<{word}>"
    return [wrapped[i:i + width] for width in range(low, high + 1)
            for i in range(len(wrapped) - width + 1)]


def fasttext_ngram_count(rng, level):
    word = rng.choice(("cat", "embed", "vector", "token", "model", "learn"))
    low = 2
    high = min(len(word) + 2, 4 + level)
    result = sum(max(0, len(word) + 2 - width + 1) for width in range(low, high + 1))
    checked = len(_char_ngrams(word, low, high))
    return _case(
        f"For FastText's character n-gram step, wrap the word {word!r} with one < and > boundary marker, "
        f"then take every contiguous substring of lengths {low} through {high}, inclusive. "
        "How many n-gram occurrences are produced?",
        result, checked, "substring-count formula + explicit substring enumeration",
        f"The wrapped word has {len(word) + 2} characters; the requested lengths yield {result} occurrences.",
        "Count occurrences, not distinct substring values; the boundary markers are characters too.",
        "For each requested length k, count max(0, wrapped_length − k + 1) starting positions.",
    )


def fasttext_occurrences(rng, level):
    word = rng.choice(("vector", "learn", "orange", "meaning", "fast"))
    low, high = 3, 3 + level
    wrapped = f"<{word}>"
    result = sum(len(wrapped) - size + 1 for size in range(low, high + 1)
                 if len(wrapped) >= size)
    checked = sum(1 for size in range(low, high + 1)
                  for start in range(len(wrapped)) if start + size <= len(wrapped))
    return _case(
        f"A FastText character n-gram extractor uses the wrapped word {wrapped!r} and emits all contiguous "
        f"substrings of lengths {low} to {high}. How many n-gram occurrences does it emit?",
        result, checked, "length-based count + start-position enumeration",
        f"Adding the valid start positions for each allowed size gives {result} occurrences.",
        "The word-boundary characters participate in substrings, and repeated values still count as occurrences.",
        "For each allowed size, enumerate all starting positions that keep the substring within the wrapped word.",
    )


def word2vec_pairs(rng, level):
    n = 5 + level * 2
    window = 1 + level
    tokens = [f"w{i}" for i in range(n)]
    pairs = [(tokens[i], tokens[j]) for i in range(n) for j in range(max(0, i - window), min(n, i + window + 1)) if i != j]
    checked_pairs = []
    for center, token in enumerate(tokens):
        left = max(0, center - window)
        right = min(n, center + window + 1)
        for context in range(left, right):
            if context != center:
                checked_pairs.append((token, tokens[context]))
    return _case(
        f"A Word2Vec skip-gram pass uses token sequence {tokens} and a symmetric context window of {window}. "
        "For every token position, emit one ordered (center, context) pair for each other position in its window. "
        "How many training pairs are emitted?",
        len(pairs), len(checked_pairs), "bounded position comprehension + explicit center-context enumeration",
        f"Enumerating the context positions for all {n} centers gives {len(pairs)} ordered training pairs.",
        "Pairs are ordered by center then context; a pair in the reverse direction is another training pair.",
        "For each center position, count the in-range positions within the window, excluding the center itself.",
    )


def word2vec_contexts(rng, level):
    n = 6 + level * 2
    window = 1 + (level % 2)
    result = sum(min(n - 1, i + window) - max(0, i - window) for i in range(n))
    contexts = []
    for i in range(n):
        for j in range(n):
            if 0 < abs(i - j) <= window:
                contexts.append((i, j))
    return _case(
        f"A Word2Vec skip-gram example has {n} token positions and context window radius {window}. "
        "Each position predicts every other position at distance at most the radius. How many ordered training pairs result?",
        result, len(contexts), "per-position boundary formula + all-position pair enumeration",
        f"The in-range context counts sum to {result} ordered pairs.",
        "Positions near the beginning and end have fewer neighbors because the window is clipped to the sequence.",
        "Enumerate all ordered position pairs and keep those with nonzero distance no greater than the window radius.",
    )


def _parameter_shapes(width, vocab, hidden, output):
    return [(vocab, width), (width, hidden), (hidden,), (hidden, output), (output,)]


def encoder_decoder_parameters(rng, level):
    width, vocab, hidden, output = (rng.randint(2, 5), 7 + level, 3 + level, 4 + level)
    shapes = _parameter_shapes(width, vocab, hidden, output)
    result = sum(__import__("math").prod(shape) for shape in shapes)
    checked = sum(1 for shape in shapes for _ in product(*(range(dim) for dim in shape)))
    return _case(
        f"A toy encoder-decoder has trainable tensors with shapes {shapes} (embedding, encoder matrix, encoder bias, "
        "decoder matrix, decoder bias). What is the total number of scalar parameters?",
        result, checked, "tensor-shape products + explicit coordinate enumeration",
        f"The five tensor sizes sum to {result} trainable scalar parameters.",
        "Count each scalar entry in every listed tensor, including both bias vectors.",
        "Multiply dimensions within each tensor shape, then add the tensor sizes.",
    )


def encoder_decoder_tensor_count(rng, level):
    width, vocab, hidden, output = (3 + level, 6 + level, 2 + level, 5 + level)
    shapes = _parameter_shapes(width, vocab, hidden, output)
    sizes = [1 for shape in shapes for _ in product(*(range(dim) for dim in shape))]
    result = sum(__import__("math").prod(shape) for shape in shapes)
    return _case(
        f"A sequence encoder-decoder stores parameter tensors with these shapes: {shapes}. "
        "How many scalar parameter values are stored in total?",
        result, len(sizes), "shape multiplication and summation + enumeration of every tensor coordinate",
        f"Counting every coordinate across the tensors gives {result} parameters.",
        "A matrix contributes rows × columns values; a vector contributes one value per dimension entry.",
        "Count each tensor's entries from its shape and sum across all listed tensors.",
    )


BUILDERS = {
    "x_diffusion_models": diffusion_schedule,
    "x_dimensionality_reduction_umap": umap_union_edges,
    "x_django_fastapi": django_routes,
    "x_dl_frameworks_jax": jax_broadcast_shape,
    "x_docker_compose": compose_start_orders,
    "x_embeddings_fasttext": fasttext_ngram_count,
    "x_embeddings_word2vec": word2vec_pairs,
    "x_encoder_decoder": encoder_decoder_parameters,
}

ALTERNATES = {
    "x_diffusion_models": diffusion_evaluations,
    "x_dimensionality_reduction_umap": umap_reciprocal_pairs,
    "x_django_fastapi": fastapi_routes,
    "x_dl_frameworks_jax": jax_broadcast_rank,
    "x_docker_compose": compose_order_count,
    "x_embeddings_fasttext": fasttext_occurrences,
    "x_embeddings_word2vec": word2vec_contexts,
    "x_encoder_decoder": encoder_decoder_tensor_count,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
