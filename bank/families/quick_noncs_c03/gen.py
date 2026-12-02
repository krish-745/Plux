"""Deterministic numeric checks for non-CS chunk 03."""

from collections import deque
from pathlib import Path

from bank.common import write_items

FAMILY = "quick_noncs_c03"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
METHOD = "parameterized arithmetic with independent model"

# Each skill group stores only scenario inputs; answers are computed below.
GROUPS = {
    "des_building_palettes": {
        "kind": "hue",
        "cases": [("triadic", 32, 120), ("complementary", 247, 180), ("split-complementary", 15, 150)],
    },
    "des_interactive_prototypes": {
        "kind": "flow",
        "cases": [
            ({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": ["E"], "E": []}, "A", "E"),
            ({"Start": ["Form", "Help"], "Help": ["Form"], "Form": ["Review"], "Review": ["Done"], "Done": []}, "Start", "Done"),
            ({"Home": ["Search", "Saved"], "Saved": ["Search", "Profile"], "Search": ["Item"], "Item": ["Checkout"], "Profile": [], "Checkout": []}, "Home", "Checkout"),
        ],
    },
    "des_prototyping_transitions": {
        "kind": "timeline",
        "cases": [(120, 0, 280), (0, 0, 310, 240), (90, 60, 200, 180)],
    },
    "des_testing_with_prototypes": {
        "kind": "testing",
        "cases": [("rate", 18, 24), ("rate", 21, 28), ("mean", (42, 54, 48))],
    },
    "des_visual_hierarchy_proximity": {
        "kind": "spacing",
        "cases": [("centres", 120, 24, 150), ("gap", 20, 68, 92, 140), ("row", (80, 110, 90), (16, 20))],
    },
    "des_working_in_a_design_tool_styles": {
        "kind": "styles",
        "cases": [(14, 3, 0), (9, 0, 2), (16, 5, 4)],
    },
    "fnd_market_segmentation": {
        "kind": "segments",
        "cases": [
            (80, 46, 38, 20, False, "shop on mobile", "shop on desktop"),
            (120, 55, 42, 18, False, "study full-time", "commute by train"),
            (200, 72, 64, 25, True, "request consolidated invoices", "use purchase orders"),
        ],
    },
}


def _solve(kind, data):
    if kind == "hue":
        mode, base, offset = data
        answer = (base + offset) % 360
        stem = (f"A base hue is {base} degrees. A {mode} palette uses a {offset}-degree clockwise offset. "
                "What is the resulting hue, in degrees on a 0–359 color wheel?")
        work = f"Add the offset and wrap around the wheel: ({base}+{offset}) modulo 360 = {answer} degrees."
        hints = ("Use the stated clockwise offset from the base hue.", "Add the offset, then wrap the result to 0–359 degrees.")
    elif kind == "flow":
        links, start, goal = data
        distances = {start: 0}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for neighbor in links[node]:
                if neighbor not in distances:
                    distances[neighbor] = distances[node] + 1
                    queue.append(neighbor)
        answer = distances[goal]
        directed_links = ", ".join(f"{source}→{target}" for source, targets in links.items() for target in targets)
        stem = f"A prototype has directed links {directed_links}. What is the minimum number of link interactions from {start} to {goal}?"
        work = f"Breadth-first search reaches {goal} at distance {answer}; each link contributes one interaction."
        hints = ("Count links rather than screens.", "Trace outward from the start and keep the first distance at which the goal is reached.")
    elif kind == "timeline":
        if len(data) == 3:
            delay, slide_offset, slide_duration = data
            fade_duration = 0
        else:
            delay, slide_offset, slide_duration, fade_duration = data
        fade_end = delay + fade_duration
        slide_end = delay + slide_offset + slide_duration
        answer = max(fade_end, slide_end)
        if fade_duration == 0:
            stem = f"A screen transition starts after a {delay} ms delay and lasts {slide_duration} ms. What is its end time from the trigger, in milliseconds?"
            work = f"End time = delay + duration = {delay}+{slide_duration}={answer} ms."
        elif slide_offset == 0:
            stem = f"Two transition tracks start together: a {fade_duration} ms fade and a {slide_duration} ms slide. When have both finished, in milliseconds?"
            work = f"The tracks overlap, so completion is the later endpoint: max({fade_end}, {slide_end})={answer} ms."
        else:
            stem = (f"After a {delay} ms delay, a {fade_duration} ms fade begins. A {slide_duration} ms slide starts "
                    f"{slide_offset} ms after the fade begins. When do both finish, in milliseconds from the trigger?")
            work = f"Fade end={fade_end} ms; slide end={slide_end} ms; the later endpoint is {answer} ms."
        hints = ("Place both tracks on the timeline, including their start offset.", "Compute each track's end time from the trigger and take the later endpoint.")
    elif kind == "testing":
        if data[0] == "rate":
            _, successes, attempts = data
            answer, remainder = divmod(successes * 100, attempts)
            assert remainder == 0
            stem = f"A prototype test records {successes} successful completions from {attempts} attempts. What is the success rate, in percent?"
            work = f"Success rate = {successes}/{attempts} × 100 = {answer}%."
            hints = ("Divide successes by all attempts.", "Multiply the fraction by 100 to express it as a percent.")
        else:
            _, times = data
            answer, remainder = divmod(sum(times), len(times))
            assert remainder == 0
            observations = ", ".join(map(str, times))
            stem = f"The prototype task completion times are {observations} seconds. What is the mean, in seconds?"
            work = f"Mean time = sum of observations / count = {sum(times)}/{len(times)} = {answer} seconds."
            hints = ("Add the observed completion times.", "Divide their total by the number of observations.")
    elif kind == "spacing":
        if data[0] == "centres":
            _, width_a, gap, width_b = data
            answer = width_a // 2 + gap + width_b // 2
            stem = f"Two cards are {width_a} px and {width_b} px wide, with a {gap} px gap between their nearest edges. What is their centre-to-centre distance, in pixels?"
            work = f"Centre distance = {width_a}/2 + {gap} + {width_b}/2 = {answer} px."
            hints = ("Include half of each card and the gap.", "Add the two half-widths and the edge-to-edge gap.")
        elif data[0] == "gap":
            _, top_a, bottom_a, top_b, bottom_b = data
            answer = top_b - bottom_a
            stem = f"Two groups have vertical bounds [{top_a}, {bottom_a}] px and [{top_b}, {bottom_b}] px. What is the empty gap between them, in pixels?"
            work = f"The empty gap is the second top minus the first bottom: {top_b}−{bottom_a}={answer} px."
            hints = ("Use the nearest edges of the two groups.", "Subtract the first group's bottom coordinate from the second group's top.")
        else:
            _, widths, gaps = data
            answer = sum(widths) + sum(gaps)
            stem = f"Three adjacent cards have widths {widths} px and the two intervening gaps are {gaps} px. What is the total row width, in pixels?"
            work = f"Total row width = sum of widths + sum of gaps = {sum(widths)}+{sum(gaps)}={answer} px."
            hints = ("Count each card and each gap once.", "Add all three widths and both intervening gaps.")
    elif kind == "styles":
        total, detached, overridden = data
        answer = total - detached - overridden
        stem = (f"A shared style has {total} references. {detached} references are detached and another {overridden} "
                "different references have local overrides. How many still follow the style?")
        work = f"Following references = {total}−{detached}−{overridden}={answer}."
        hints = ("Detached and overridden references do not follow the shared style.", "Subtract both disjoint exception groups from the total.")
    else:
        population, group_a, group_b, both, neither, trait_a, trait_b = data
        union = group_a + group_b - both
        answer = population - union if neither else union
        membership = "in neither segment" if neither else "in at least one segment"
        stem = (f"To segment a market of {population} customers, a team finds that {group_a} {trait_a}, "
                f"{group_b} {trait_b}, and {both} fit both descriptions. How many customers are {membership}?")
        work = f"The union has {group_a}+{group_b}−{both}={union}; the requested count is {population}−{union}={answer}." if neither else f"By inclusion–exclusion, the union has {group_a}+{group_b}−{both}={answer}."
        hints = ("People in both groups are counted twice in the two totals.", "Subtract the overlap once; if asked for neither, subtract the union from the population.")
    return answer, stem, work, hints


def generate():
    items = []
    for skill, group in GROUPS.items():
        for number, data in enumerate(group["cases"], 1):
            answer, stem, work, (nudge, step) = _solve(group["kind"], data)
            key = str(answer)
            items.append({
                "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
                "question_text": stem, "source_kind": "generated", "needs_figure": False,
                "checked_by": METHOD, "key_receipt": {"method": METHOD, "value": key},
                "solution": f"{work} The result is {key}.", "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
                "difficulty_raw": 6, "format": "numeric", "answer": key,
                "answer_value": float(answer), "tolerance": 0,
            })
    if len({item["question_text"] for item in items}) != len(items):
        raise ValueError("duplicate question stems")
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
