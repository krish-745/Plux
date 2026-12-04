"""Original, deterministic KNN reasoning questions for the development eval."""

from __future__ import annotations

from hashlib import sha256

SKILL = "knn_classifier"
FORMS = ("neighbor_vote", "k_or_scaling", "changed_example")


def _parameters(seed: int, slot: int) -> tuple[int, int, int]:
    """Return query x, k, and a small translation; stable across Python versions."""
    digest = sha256(f"knn-questions-v1:{seed}:{slot}".encode("ascii")).digest()
    return 0, (digest[0] % 2) * 2 + 1, digest[1] % 5


def _case(seed: int, slot: int) -> dict:
    form = FORMS[slot // 4]
    x, k, shift = _parameters(seed, slot)
    if form == "neighbor_vote":
        # Distances 1, 4, 9, 16; two red and one blue among the nearest three.
        points = [(-1, "red"), (2, "blue"), (3, "red"), (4, "blue")]
        points = [(p + shift, label) for p, label in points]
        q = x + shift
        k = 3
        distances = sorted((abs(p - q) ** 2, label) for p, label in points)
        votes = [label for _, label in distances[:k]]
        key = "red" if votes.count("red") > votes.count("blue") else "blue"
        stem = (
            f"A one-dimensional training set has labeled points {points}; predict the label at query {q} "
            f"using Euclidean distance and k={k}. There is no distance tie."
        )
        solution = (
            f"Squared distances in order are {distances}; the first {k} labels are {votes}, "
            f"so the majority label is {key}."
        )
    elif form == "k_or_scaling":
        if slot % 4 < 2:
            points = [(-1, "A"), (2, "B"), (3, "B"), (4, "A")]
            points = [(p + shift, label) for p, label in points]
            q = x + shift
            k = 1 if slot % 4 == 0 else 3
            distances = sorted((abs(p - q) ** 2, label) for p, label in points)
            votes = [label for _, label in distances[:k]]
            key = max(("A", "B"), key=votes.count)
            stem = (
                f"For points {points}, classify query {q} in one dimension with Euclidean distance "
                f"and k={k}. Distances are untied."
            )
            solution = (
                f"Squared distances sorted are {distances}; the nearest {k} labels are {votes}, "
                f"whose majority is {key}."
            )
        elif slot % 4 == 2:
            key = "A"
            stem = (
                "A KNN classifier uses Euclidean distance and k=2. The training points are (-1, A) "
                "and (1, B), with query 0. The two neighbors vote one each; ties are resolved "
                "alphabetically by label. What is the prediction?"
            )
            solution = (
                "Both points are distance 1 from query 0, so both are included and cast one vote each. "
                "The stated alphabetical tie rule selects A."
            )
        else:
            key = "The nearest point changes from (2, 0), labeled B, to (0, 10), labeled A."
            stem = (
                "A 2D KNN dataset has (0, 10) labeled A and (2, 0) labeled B; the query is (0, 0). "
                "Using k=1, how does the nearest neighbor change if feature 2 is multiplied by 0.1 "
                "for every point and the query?"
            )
            solution = (
                "Initially the squared distances are 100 to A and 4 to B, so B is nearest. "
                "After scaling feature 2, the squared distances are 1 to A and 4 to B, so A is nearest."
            )
    else:
        points = [(-1, "A"), (2, "B"), (3, "B"), (4, "A")]
        points = [(p + shift, label) for p, label in points]
        q = x + shift
        k = 3
        original = sorted((abs(p - q) ** 2, label, p) for p, label in points)[:k]
        # Change the label of the second-nearest example; neighborhood unchanged.
        changed = [(d, ("A" if label == "B" else "B") if p == original[1][2] else label, p) for d, label, p in original]
        votes = [label for _, label, _ in changed]
        key = max(("A", "B"), key=votes.count)
        stem = (
            f"At query {q}, use k=3 on points {points}. Then change only the label of the second-nearest point "
            f"from {original[1][1]} to {'A' if original[1][1] == 'B' else 'B'}. What is the new prediction?"
        )
        solution = (
            f"The three nearest squared distances and labels become {changed}; "
            f"two of three votes are {key}, so predict {key}."
        )

    if form == "k_or_scaling" and slot % 4 == 2:
        distractors = ["B", "The labels remain tied.", "The farther point decides the label."]
    elif form == "k_or_scaling" and slot % 4 == 3:
        distractors = [
            "The nearest point remains (2, 0), labeled B.",
            "Both points become equally distant.",
            "Scaling a feature never affects distances.",
        ]
    elif form == "neighbor_vote":
        distractors = ["blue", "The labels tie.", "The farthest point decides the label."]
    elif form == "changed_example":
        distractors = ["A", "B", "The vote is tied."]
        distractors.remove(key)
        distractors.append("The prediction cannot be determined from the labeled neighbors.")
    else:
        distractors = ["A", "B", "The labels tie."]
        distractors.remove(key)
        distractors.append("The prediction cannot be determined from the neighbors.")
    options = [key, *distractors]
    rotate = (seed + slot) % 4
    options = options[rotate:] + options[:rotate]
    return {
        "id": f"g_eval_knn_v1_s{seed}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[options.index(key)],
        "solution": solution,
        "reasoning_form": form,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "provenance": {
            "kind": "original",
            "reference": "PRD v2 QB-01; skill alignment: seed_data/kg/cs/kg_skills.json#knn_classifier",
            "quote": False,
        },
        "needs_figure": False,
    }


def generate(seed: int = 0) -> list[dict]:
    """Generate twelve seeded KNN MCQs without external dependencies."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_case(seed, slot) for slot in range(12)]
