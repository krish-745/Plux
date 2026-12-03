"""Original deterministic MCQs for binary-tree preorder traversal."""

from __future__ import annotations

from hashlib import sha256

GENERATOR_VERSION = 1
FAMILY = "preorder_questions"
SKILL = "preorder_traversal"
FORM_IDS = ("produce_preorder", "find_missing_position", "check_constrained_order")
_SOURCE = {
    "kind": "original",
    "title": "CSX03 preorder traversal skill map",
    "url": "kg/common/kg_skills.json",
    "anchor": "preorder_traversal",
    "reference": "PRD v2 04f §2 (QB-01)",
    "licence": "Original item; skill map used for alignment only",
    "attribution": "Original stem authored for this family; no source wording copied.",
    "quote": False,
}


def _draw(seed: int, slot: int, stream: str, low: int, high: int) -> int:
    raw = f"{FAMILY}-v{GENERATOR_VERSION}:{seed}:{slot}:{stream}".encode("ascii")
    return low + int.from_bytes(sha256(raw).digest()[:8], "big") % (high - low + 1)


def _tree(seed: int, slot: int) -> dict[str, tuple[str | None, str | None]]:
    """Build a connected binary tree from a seeded subset of heap positions."""
    count = _draw(seed, slot, "count", 5, 7)
    # Select from the current frontier so the requested size is reached and
    # every selected node has an already-selected parent.
    chosen = [1]
    frontier = [2, 3]
    while len(chosen) < count:
        choice = _draw(seed, slot, f"node:{len(chosen)}", 0, len(frontier) - 1)
        position = frontier.pop(choice)
        chosen.append(position)
        frontier.extend((2 * position, 2 * position + 1))
    labels = {position: chr(65 + i) for i, position in enumerate(chosen)}
    return {
        labels[p]: (
            labels.get(2 * p),
            labels.get(2 * p + 1),
        )
        for p in chosen
    }


def _recursive(tree: dict[str, tuple[str | None, str | None]]) -> tuple[str, ...]:
    out: list[str] = []

    def visit(node: str | None) -> None:
        if node is None:
            return
        out.append(node)
        left, right = tree[node]
        visit(left)
        visit(right)

    visit("A")
    return tuple(out)


def _iterative(tree: dict[str, tuple[str | None, str | None]]) -> tuple[str, ...]:
    out: list[str] = []
    stack = ["A"]
    while stack:
        node = stack.pop()
        out.append(node)
        left, right = tree[node]
        if right is not None:
            stack.append(right)
        if left is not None:
            stack.append(left)
    return tuple(out)


def _record(tree: dict[str, tuple[str | None, str | None]]) -> str:
    return "; ".join(
        f"{node}: left={left or 'none'}, right={right or 'none'}"
        for node, (left, right) in tree.items()
    )


def _node_choices(seed: int, slot: int, tree: dict[str, tuple[str | None, str | None]], answer: str) -> list[str]:
    """Choose three distinct labeled-node distractors for the missing-position form."""
    candidates = [node for node in tree if node != answer]
    # A seed-keyed rotation avoids always making the earliest labels the distractors.
    offset = _draw(seed, slot, "node-choice-offset", 0, len(candidates) - 1)
    candidates = candidates[offset:] + candidates[:offset]
    return candidates[:3]


def _candidate_orders(
    tree: dict[str, tuple[str | None, str | None]], correct: tuple[str, ...]
) -> list[tuple[str, ...]]:
    """Produce distinct plausible orders, verified against tree traversal semantics."""
    post: list[str] = []
    inorder: list[str] = []

    def walk(node: str | None) -> None:
        if node is None:
            return
        left, right = tree[node]
        walk(left)
        inorder.append(node)
        walk(right)
        post.append(node)

    walk("A")
    candidates = [post, inorder, tuple(reversed(correct))]
    # Other permutations offer an independent pool for tiny/symmetric tree collisions.
    import itertools

    candidates.extend(itertools.permutations(correct))
    distinct: list[tuple[str, ...]] = []
    seen = {correct}
    for candidate in candidates:
        candidate = tuple(candidate)
        if candidate not in seen:
            seen.add(candidate)
            distinct.append(candidate)
        if len(distinct) == 3:
            break
    if len(distinct) != 3:
        raise AssertionError("could not construct three unique distractors")
    return distinct


def _build_row(seed: int, slot: int) -> dict:
    form = FORM_IDS[slot // 4]
    tree = _tree(seed, slot)
    correct = _recursive(tree)
    iterative = _iterative(tree)
    if correct != iterative or len(correct) != len(tree) or len(set(correct)) != len(tree):
        raise AssertionError(f"independent traversal check failed for seed={seed}, slot={slot}")
    choices = _candidate_orders(tree, correct)
    answer_index = (slot + seed) % 4
    def render(order: tuple[str, ...]) -> str:
        return " → ".join(order)

    records = _record(tree)
    if form == "produce_preorder":
        ordered = [correct if index == answer_index else choices.pop(0) for index in range(4)]
        options = [render(order) for order in ordered]
        stem = f"For this binary tree (parent: left child, right child): {records}. What is its preorder listing?"
        solution = (
            "Preorder visits each node, then its left subtree, then its right subtree. "
            f"Applying that rule gives {render(correct)}."
        )
    elif form == "find_missing_position":
        position = _draw(seed, slot, "position", 2, len(correct))
        answer_node = correct[position - 1]
        node_distractors = _node_choices(seed, slot, tree, answer_node)
        node_distractors = node_distractors[:3]
        node_options = [answer_node if index == answer_index else node_distractors.pop(0) for index in range(4)]
        options = node_options
        partial = " → ".join("□" if i == position - 1 else n for i, n in enumerate(correct))
        stem = (
            f"For this binary tree: {records}. Its preorder listing has a blank at position "
            f"{position}: {partial}. Which node fills the blank?"
        )
        solution = (
            f"Visit root, then left subtree, then right subtree: {render(correct)}. "
            f"Position {position} is {answer_node}."
        )
    else:
        ordered = [correct if index == answer_index else choices.pop(0) for index in range(4)]
        options = [render(order) for order in ordered]
        stem = f"For this binary tree: {records}. Which proposed node order satisfies root-left-right preorder?"
        solution = (
            "The root A must come first; then traverse the left subtree before the right subtree. "
            f"The resulting order is {render(correct)}."
        )
    seed_token = f"m{-seed}" if seed < 0 else f"p{seed}"
    return {
        "id": f"g_eval_preorder_v{GENERATOR_VERSION}_s{seed_token}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[answer_index],
        "solution": solution,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "form_id": f"preorder_traversal_v{GENERATOR_VERSION}_{form}_s{seed}_{slot + 1:02d}",
        "reasoning_form": form,
        "needs_figure": False,
        "source": dict(_SOURCE),
        "provenance": dict(_SOURCE),
        "checked_by": "recursive_walk_and_independent_iterative_stack",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
    }


def generate(seed: int = 0) -> list[dict]:
    """Return twelve deterministic, original figure-free preorder MCQs."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be an integer")
    return [_build_row(seed, slot) for slot in range(12)]
