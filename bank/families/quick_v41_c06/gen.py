"""Numeric quick checks for eight cloud, CNN, and algorithms units."""

from math import ceil

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c06"


def _case(prompt, result, checked, method, nudge, step, work):
    return Case(prompt, work, result, checked, method, nudge, step)


def lambda_capacity(rng, level):
    invocations = rng.randint(37, 92) + level * 11
    concurrency = rng.randint(4, 11)
    formula = ceil(invocations / concurrency)
    waves = [0] * concurrency
    for invocation in range(invocations):
        waves[invocation % concurrency] += 1
    simulated = max(waves)
    return _case(
        f"A Lambda worker pool has a reserved concurrency of {concurrency}. If {invocations} invocations arrive together and each slot runs one invocation at a time, what is the minimum number of sequential waves needed to finish all invocations?",
        formula, simulated, "ceiling division + round-robin slot simulation",
        "Each concurrency slot can process only one invocation in a wave.",
        ("Divide the invocation count by the number of slots and round up." if formula == concurrency
         else f"Divide {invocations} by {concurrency} and round up any remainder."),
        f"The required wave count is ceil({invocations}/{concurrency}) = {formula}.",
    )


def lambda_batch(rng, level):
    batch = rng.randint(5, 13)
    requests = batch * rng.randint(3, 8) + rng.randint(1, batch - 1)
    formula = (requests + batch - 1) // batch
    records = list(range(requests))
    groups = [records[i:i + batch] for i in range(0, requests, batch)]
    enumerated = len(groups)
    return _case(
        f"A Lambda event source sends {requests} records in batches of at most {batch}. What is the minimum number of invocations needed to process every record?",
        formula, enumerated, "integer ceiling + explicit batch partition",
        "Every invocation can carry up to the batch limit.",
        f"Partition the {requests} records into consecutive groups of at most {batch}.",
        f"There are {enumerated} groups, so {enumerated} invocations are needed.",
    )


def rds_round_robin(rng, level):
    requests = rng.randint(43, 120) + level * 7
    replicas = rng.randint(3, 9)
    max_load = ceil(requests / replicas)
    loads = [sum(1 for request in range(requests) if request % replicas == replica)
             for replica in range(replicas)]
    simulated = max(loads)
    return _case(
        f"An RDS database has {replicas} read replicas. A proxy assigns {requests} read requests in round-robin order, starting at replica 0. What is the largest number of requests assigned to any one replica?",
        max_load, simulated, "ceiling division + enumerated round-robin routing",
        "With round-robin routing, replica loads differ by at most one request.",
        f"Count the requests assigned to each of the {replicas} replicas and take the largest count.",
        f"The largest replica load is ceil({requests}/{replicas}) = {max_load} requests.",
    )


def rds_read_split(rng, level):
    primary = rng.randint(19, 47)
    replica_count = rng.randint(2, 6)
    reads = rng.randint(31, 83)
    formula = reads // replica_count
    routed = [0] * replica_count
    for request in range(reads):
        routed[request % replica_count] += 1
    minimum = min(routed)
    return _case(
        f"An RDS primary receives {primary} writes, while a proxy round-robins {reads} read requests across {replica_count} read replicas. What is the smallest read-request count received by any replica?",
        formula, minimum, "integer quotient + explicit cyclic assignment",
        "The primary and replicas are all destinations in this stated routing policy.",
        f"Divide the {reads} read requests across the {replica_count} replicas in order.",
        f"The smallest replica load is {minimum} read requests.",
    )


def s3_storage(rng, level):
    object_sizes = [rng.randint(2, 19) for _ in range(rng.randint(5, 9))]
    versions = rng.randint(2, 4)
    live = [size * versions for size in object_sizes]
    formula = sum(object_sizes) * versions
    enumerated = sum(size for size in live)
    rendered = ", ".join(map(str, object_sizes))
    return _case(
        f"An S3 bucket keeps {versions} equally sized versions of each object. The object sizes are {rendered} MiB. How many MiB are stored across all versions?",
        formula, enumerated, "sum-times-version-count + enumerated version sizes",
        "Each listed object has the same number of retained versions.",
        f"For every object, multiply its size by {versions}, then add those stored sizes.",
        f"The total is {sum(object_sizes)} MiB per version times {versions} versions = {formula} MiB.",
    )


def s3_expiration(rng, level):
    sizes = [rng.randint(3, 24) for _ in range(rng.randint(6, 10))]
    expired = set(rng.sample(range(len(sizes)), rng.randint(2, len(sizes) - 1)))
    formula = sum(size for index, size in enumerate(sizes) if index not in expired)
    retained = [size for index, size in enumerate(sizes) if index not in expired]
    enumerated = sum(retained)
    listing = ", ".join(f"{i}:{size}" for i, size in enumerate(sizes))
    expired_text = ", ".join(map(str, sorted(expired)))
    return _case(
        f"An S3 lifecycle rule expires objects at indices {expired_text}. The bucket has one current version per object with index:size pairs in MiB: {listing}. How many MiB remain?",
        formula, enumerated, "indexed sum excluding expired objects + explicit retained-object enumeration",
        "Only the objects at the listed expired indices are removed.",
        f"Add the sizes for indices not in {{{expired_text}}}.",
        f"The retained objects contain {formula} MiB in total.",
    )


def efficientnet_width(rng, level):
    base = rng.randint(25, 97) + 8 * level
    numerator = rng.randint(11, 19)
    denominator = 10
    divisor = 8
    # EfficientNet rounds scaled channels to the nearest divisor multiple.
    scaled = base * numerator / denominator
    channels = max(divisor, int(scaled + divisor / 2) // divisor * divisor)
    candidates = [multiple for multiple in range(divisor, int(scaled) + 2 * divisor, divisor)]
    enumerated = min(candidates, key=lambda multiple: (abs(multiple - scaled), -multiple))
    return _case(
        f"An EfficientNet width multiplier scales a layer with {base} base channels by {numerator}/{denominator}. Round the scaled channel count to the nearest multiple of {divisor} (ties round up). How many channels does the layer use?",
        channels, enumerated, "nearest-divisor channel scaling + exhaustive multiple comparison",
        "Scale the base channel count before rounding to the channel divisor.",
        f"Compute {base} × {numerator}/{denominator}, then choose the nearest multiple of {divisor}.",
        f"The scaled width is {scaled:g}; the nearest eligible multiple is {channels} channels.",
    )


def efficientnet_depth(rng, level):
    repeats = rng.randint(2, 6) + level
    numerator = rng.randint(11, 18)
    denominator = 10
    formula = ceil(repeats * numerator / denominator)
    repeated_blocks = [1 for _ in range(repeats)]
    # Enumerate scaled repeat capacity by adding a block until base capacity is met.
    required_capacity = repeats * numerator / denominator
    blocks, capacity = 0, 0
    while capacity < required_capacity:
        blocks += 1
        capacity += 1
    return _case(
        f"An EfficientNet stage repeats a block {repeats} times before scaling. Its depth coefficient is {numerator}/{denominator}; round the scaled repeat count up to a whole block. How many blocks are used?",
        formula, blocks, "ceiling depth scaling + incremental block enumeration",
        "Depth scaling rounds upward so the stage has enough repeated blocks.",
        f"Multiply {repeats} by {numerator}/{denominator} and take the ceiling.",
        f"ceil({repeats} × {numerator}/{denominator}) = {formula} blocks.",
    )


def _conv_output(size, kernel, stride):
    return (size - kernel) // stride + 1


def _enumerated_conv_output(size, kernel, stride):
    starts = [start for start in range(size) if start + kernel <= size and start % stride == 0]
    return len(starts)


def resnet_valid_stack(rng, level):
    input_size = rng.randint(36, 64) + level * 4
    layers = [(7, 2), (3, 2), (3, 1), (3, 2)]
    current = input_size
    for kernel, stride in layers:
        current = _conv_output(current, kernel, stride)
    enumerated = input_size
    for kernel, stride in layers:
        enumerated = _enumerated_conv_output(enumerated, kernel, stride)
    stages = ", ".join(f"kernel {k}, stride {s}" for k, s in layers)
    return _case(
        f"A ResNet feature path starts with a square input of side {input_size} pixels and applies valid spatial layers in order: {stages}. What is the output feature-map side length?",
        current, enumerated, "valid-convolution dimension formula + enumerated valid window starts",
        "Apply each layer to the previous layer's output size; valid padding adds no border pixels.",
        "For each layer use floor((input size − kernel size)/stride) + 1.",
        f"Applying the four valid layers in order leaves a side length of {current} pixels.",
    )


def resnet_pool(rng, level):
    size = rng.randint(21, 44) + level * 3
    kernel = rng.choice((2, 3, 4))
    stride = rng.choice((2, 3))
    formula = _conv_output(size, kernel, stride)
    windows = [range(start, start + kernel) for start in range(0, size - kernel + 1, stride)]
    enumerated = len(windows)
    return _case(
        f"A ResNet feature map has side length {size}. A valid max-pooling layer uses a {kernel}×{kernel} window and stride {stride}. What is the output side length?",
        formula, enumerated, "valid pooling dimension formula + explicit window enumeration",
        "Pooling windows start at 0 and move by the stated stride while they fit.",
        f"Count the starts 0, {stride}, {2 * stride}, … that leave {kernel} pixels inside the input.",
        f"There are {enumerated} valid window starts, so the output side length is {enumerated}.",
    )


def vgg_conv_params(rng, level):
    input_channels = rng.choice((3, 32, 64, 128))
    output_channels = rng.choice((32, 64, 128, 256))
    kernel = rng.choice((1, 3, 5))
    formula = kernel * kernel * input_channels * output_channels + output_channels
    weights = [1 for _ in range(kernel) for _ in range(kernel)
               for _ in range(input_channels) for _ in range(output_channels)]
    biases = [1 for _ in range(output_channels)]
    enumerated = sum(weights) + sum(biases)
    return _case(
        f"A VGG convolution layer has {input_channels} input channels, {output_channels} output channels, and a {kernel}×{kernel} kernel. It uses one bias per output channel. How many trainable parameters does it have?",
        formula, enumerated, "convolution parameter formula + explicit weight and bias enumeration",
        "Each output channel has one kernel for every input channel, plus one bias.",
        f"Count {kernel}×{kernel}×{input_channels} weights for each of {output_channels} outputs, then add one bias per output.",
        f"The layer has {formula} trainable parameters.",
    )


def vgg_dense_params(rng, level):
    inputs = rng.randint(12, 38) * 8
    outputs = rng.randint(5, 17) * 8
    formula = inputs * outputs + outputs
    row_counts = [outputs for _ in range(inputs)]
    enumerated = sum(row_counts) + len(row_counts) * 0 + outputs
    return _case(
        f"A VGG fully connected layer maps {inputs} input features to {outputs} output features and has one bias per output. How many trainable parameters are in the layer?",
        formula, enumerated, "dense parameter product + enumerated matrix rows and biases",
        "Every input feature connects to every output feature.",
        f"Count {inputs}×{outputs} weights and add {outputs} bias terms.",
        f"The layer has {inputs * outputs} weights plus {outputs} biases, or {formula} parameters.",
    )


def code_splitting_eager(rng, level):
    count = rng.randint(7, 11) + level
    entry = "app"
    names = [entry] + [f"m{i}" for i in range(1, count)]
    static_edges = {name: set() for name in names}
    dynamic_edges = {name: set() for name in names}
    for i, name in enumerate(names[:-1]):
        target = names[i + 1]
        if i in {1, 4}:
            dynamic_edges[name].add(target)
        else:
            static_edges[name].add(target)
    # Add deterministic branches and cycles without crossing dynamic boundaries.
    for i in range(3, count - 1, 3):
        static_edges[names[i]].add(names[i - 1])
    pending, reached = [entry], set()
    while pending:
        module = pending.pop()
        if module in reached:
            continue
        reached.add(module)
        pending.extend(static_edges[module] - reached)
    eager_count = len(reached)
    # Independent closure by repeated set expansion over the static edge relation.
    closure = {entry}
    changed = True
    while changed:
        expanded = closure | {target for source, targets in static_edges.items()
                              if source in closure for target in targets}
        changed = expanded != closure
        closure = expanded
    checked = len(closure)
    edge_text = ", ".join(
        f"{source}→{target}{' (dynamic)' if target in dynamic_edges[source] else ''}"
        for source in names for target in sorted(static_edges[source] | dynamic_edges[source])
    )
    return _case(
        f"A code-split app has modules {', '.join(names)} and import edges {edge_text}. Starting at app, count modules loaded in the initial bundle by following static imports only; do not follow dynamic imports. How many modules are in the initial bundle?",
        eager_count, checked, "static-import graph traversal + repeated transitive-closure expansion",
        "Dynamic imports begin separate chunks and are excluded from the initial bundle.",
        "Start with app and repeatedly add targets of static imports from already included modules.",
        f"The static-import closure contains {eager_count} modules in the initial bundle.",
    )


def code_splitting_chunks(rng, level):
    modules = rng.randint(5, 9) + level
    dynamic = rng.randint(2, min(4, modules - 1))
    # One entry chunk plus one async chunk for each dynamic import site.
    sites = [f"feature{i}" for i in range(1, dynamic + 1)]
    chunks = 1 + len(sites)
    emitted = {"entry": {"app"}}
    emitted.update({site: {site + ".module"} for site in sites})
    enumerated = len(emitted)
    return _case(
        f"A bundler emits one initial chunk and one separate asynchronous chunk for each of {dynamic} distinct dynamic-import sites. How many chunks are emitted in total?",
        chunks, enumerated, "initial-plus-async chunk count + explicit chunk manifest enumeration",
        "The initial bundle is one chunk, and each stated dynamic-import site emits one async chunk.",
        f"Add one initial chunk to the {dynamic} asynchronous chunks.",
        f"The manifest has {enumerated} chunks in total.",
    )


def dsa_selection_comparisons(rng, level):
    n = rng.randint(6, 14) + level
    formula = n * (n - 1) // 2
    values = list(range(n, 0, -1))
    comparisons = 0
    for position in range(n - 1):
        minimum = position
        for candidate in range(position + 1, n):
            comparisons += 1
            if values[candidate] < values[minimum]:
                minimum = candidate
        values[position], values[minimum] = values[minimum], values[position]
    return _case(
        f"Selection sort scans the unsorted suffix to find the minimum on each pass. How many element-to-element comparisons does it make to sort {n} elements, regardless of their values?",
        formula, comparisons, "triangular comparison formula + instrumented selection-sort simulation",
        "The unsorted suffix shrinks by one after every pass.",
        f"Add the comparisons {n - 1} + {n - 2} + … + 1.",
        f"The triangular sum is {n}×({n}−1)/2 = {formula} comparisons.",
    )


def dsa_linear_probes(rng, level):
    n = rng.randint(9, 20) + level * 2
    position = rng.randint(0, n - 1)
    formula = position + 1
    array = list(range(n))
    probes = 0
    for value in array:
        probes += 1
        if value == position:
            break
    return _case(
        f"A linear search scans the sorted array [0, 1, 2, …, {n - 1}] from left to right and stops when it finds {position}. How many array elements does it inspect?",
        formula, probes, "zero-based position plus one + terminating linear-search simulation",
        "The search includes the matching element in its probe count.",
        f"Count indices starting at 0 through the index containing {position}, inclusive.",
        f"The match is at index {position}, so the search inspects {formula} elements.",
    )


BUILDERS = {
    "x_cloud_lambda": lambda_capacity,
    "x_cloud_rds": rds_round_robin,
    "x_cloud_s3": s3_storage,
    "x_cnns_efficientnet": efficientnet_width,
    "x_cnns_resnet": resnet_valid_stack,
    "x_cnns_vgg": vgg_conv_params,
    "x_code_splitting": code_splitting_eager,
    "x_coding_round_dsa": dsa_selection_comparisons,
}

ALTERNATES = {
    "x_cloud_lambda": lambda_batch,
    "x_cloud_rds": rds_read_split,
    "x_cloud_s3": s3_expiration,
    "x_cnns_efficientnet": efficientnet_depth,
    "x_cnns_resnet": resnet_pool,
    "x_cnns_vgg": vgg_dense_params,
    "x_code_splitting": code_splitting_chunks,
    "x_coding_round_dsa": dsa_linear_probes,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
