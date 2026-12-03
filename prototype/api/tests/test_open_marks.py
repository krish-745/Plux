"""04i §6: open answers are marked by code. Same answer, same score; stuffing and far-off answers are capped."""
from collections import Counter

from prototype.api import open_marks as om

RECIPE = {
    "points": [
        {"id": "base", "any": ["base case", "stopping condition"]},
        {"id": "smaller", "any": ["smaller subproblem", "smaller input", "smaller version"]},
        {"id": "stack", "any": ["call stack", "stack frame"]},
    ],
    "structure": [{"id": "example", "check": "example"}, {"id": "conclusion", "check": "conclusion"}],
    "wrong_ideas": [{"id": "always_faster", "any": ["recursion is always faster"]}],
    "model_answers": [
        "A recursive function calls itself on a smaller subproblem and stops at a base case; each call adds a frame "
        "to the call stack. For example, factorial of n calls factorial of n minus one, so the depth grows with n.",
        "Recursion solves a problem by reducing it to a smaller input until it reaches a stopping condition. Every "
        "pending call waits on the call stack. For instance, summing a list adds the head to the sum of the tail, "
        "therefore it needs a base case for the empty list.",
    ],
}


def bag_embed(texts):
    """A fixed, local embedding for tests: word counts over a shared vocabulary."""
    counts = [Counter(om.words(t)) for t in texts]
    vocab = sorted(set().union(*counts))
    return [[c[w] for w in vocab] for c in counts]


GOOD = ("Recursion means a function calls itself on a smaller subproblem until it hits the base case. Each call "
        "sits on the call stack until it returns. For example, factorial of 5 calls factorial of 4, so the stack "
        "grows with the input.")


def test_recipe_is_valid():
    assert om.validate(RECIPE) == []
    assert "needs 2-3 model answers" in " ".join(om.validate({**RECIPE, "model_answers": ["one"]}))


def test_same_answer_same_score_every_time():
    runs = {om.mark(GOOD, RECIPE, embed=bag_embed)["score"] for _ in range(10)}
    assert len(runs) == 1


def test_a_good_answer_scores_high_and_shows_why():
    r = om.mark(GOOD, RECIPE, embed=bag_embed)
    assert set(r["points_hit"]) == {"base", "smaller", "stack"} and r["caps"] == []
    assert r["score"] >= 0.9 and not r["can_prove_alone"]


def test_keyword_stuffing_is_capped():
    stuffed = "base case smaller subproblem call stack base case call stack"
    r = om.mark(stuffed, RECIPE, embed=bag_embed)
    assert "keyword_stuffing" in r["caps"] and r["score"] <= om.CLOSENESS_CAP


def test_a_negated_point_does_not_count():
    r = om.mark("You do not need a base case. It calls a smaller subproblem, so it uses the call stack.", RECIPE,
                embed=bag_embed)
    assert "base" in r["points_negated"] and "base" not in r["points_hit"]


def test_a_wrong_idea_costs_marks():
    right = om.mark(GOOD, RECIPE, embed=bag_embed)["score"]
    wrong = om.mark(GOOD + " Recursion is always faster than a loop.", RECIPE, embed=bag_embed)
    assert wrong["wrong_ideas"] == ["always_faster"] and wrong["score"] < right


def test_far_from_the_model_answers_is_capped():
    recipe = {**RECIPE, "closeness_floor": 0.99}
    r = om.mark(GOOD, recipe, embed=bag_embed)
    assert "far_from_model_answers" in r["caps"] and r["score"] <= om.CLOSENESS_CAP


def test_timed_sub_questions_are_marked_exactly():
    recipe = {"points": [], "sub_questions": [{"id": "q1", "answer": "120"}, {"id": "q2", "answer": "0.50"}]}
    assert om.mark("", recipe, sub_answers={"q1": " 120 ", "q2": "0.5"})["score"] == 1.0
    assert om.mark("", recipe, sub_answers={"q1": "121", "q2": "0.5"})["score"] == 0.5
