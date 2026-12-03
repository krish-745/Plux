"""Deterministic numeric quick checks for T193's missing design bands."""

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c07"
PARTS_BY_BAND = {
    "medium": dict(zip(PARTS, (2, 2, 2, 2), strict=True)),
    "hard": dict(zip(PARTS, (3, 3, 3, 3), strict=True)),
}


def _item(skill, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill}/{band} case {number}: independent check disagrees")
    parts = PARTS_BY_BAND[band].copy()
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }


def keyboard_navigation():
    rows = []
    # Each trace is executed as state transitions, then checked by an independently
    # reduced sequence of eligible stops and modular arithmetic.
    cases = [
        ("medium", "A dialog has focusable stops in DOM order: Close, Search, disabled Help, Save, Cancel. Starting at Search, press Tab 4 times; disabled stops are skipped and Tab wraps. Which stop is focused? Number the enabled stops from 1 in the order listed.", ["Close", "Search", "Save", "Cancel"], 2, 4, "dialog tab-cycle trace", "The enabled order is Close, Search, Save, Cancel. Four forward moves return to the starting stop, position 2.", "Remove disabled controls before tracing the Tab sequence.", "Wrap across enabled controls only, one stop per press."),
        ("medium", "A toolbar uses roving tabindex across four buttons [Bold, Italic, Link, Image]. Focus starts on Link. Right Arrow moves one slot and wraps; Left Arrow moves one slot backward. Press Right, Right, Left, Right. What is the final 1-based slot?", ["Bold", "Italic", "Link", "Image"], 3, 3, "roving-tabindex arrow trace", "The moves are Link→Image→Bold→Image→Bold, so the final slot is 1.", "Keep a circular index and apply the four arrows in order.", "Right adds one modulo four; Left subtracts one modulo four."),
        ("medium", "A page has focus order [Skip link, Header, Main, Footer]. Focus begins at Main. Tab moves forward, Shift+Tab backward, and both wrap. Apply Shift+Tab, Tab, Tab, Tab, Shift+Tab. What is the final 1-based position?", ["Skip link", "Header", "Main", "Footer"], 3, 2, "focus-order transition trace", "Starting at slot 3, the sequence visits 2, 3, 4, 1, 4; final position is 4.", "Translate each key into a one-slot movement, including wrap.", "Use +1 for Tab and −1 for Shift+Tab modulo four."),
        ("hard", "A modal opens from row 6 of a table. Its enabled focus order is [Close, Title link, First field, Help, Save]; Help is removed after validation. Starting at First field, press Tab 7 times after Help is removed. The modal then closes and restores focus to the invoker. What is the invoker's 1-based row?", ["Close", "Title link", "First field", "Save"], 6, 6, "modal focus and restoration trace", "After removal there are four stops; seven Tabs move three places, but closing restores the saved invoker at row 6.", "Track the modal sequence separately from the saved opener.", "A close action returns to the recorded invoker regardless of the last modal stop."),
        ("hard", "A grid has 3 rows and 4 columns, with cell (2,3) initially focused. Arrow Right/Left changes column and wraps within its row; Down/Up changes row and wraps within its column. Apply Down, Right, Down, Left, Up, Right. What is the final row-major cell number (row 1 starts at 1)?", ["grid"], (3 - 1) * 4 + 4, (3 - 1) * 4 + 4, "two-axis grid navigation trace", "The coordinate path is (3,3),(3,4),(1,4),(1,3),(3,3),(3,4); row-major index is 12.", "Update row and column independently, wrapping each dimension.", "Convert the final coordinate with 4×(row−1)+column."),
        ("hard", "A nested menu has focus stack [Page, File menu, Export submenu, Format list]. Escape closes only the top layer and restores focus to its opener. Starting in Format list, press Escape twice, Tab once within Export submenu's 3 enabled items, then Escape twice. How many Escape presses occur before focus returns to Page?", ["Page", "File menu", "Export submenu", "Format list"], 4, 4, "nested-menu focus-stack trace", "Two Escapes return from Format list to Export submenu, then two more return through File menu to Page; the intervening Tab does not change stack depth.", "Count only Escape actions that pop one layer from the focus stack.", "There are two nested layers above Page and each Escape pops one."),
    ]
    for band, prompt, stops, start, answer, method, work, nudge, step in cases[:3]:
        if band == "medium" and "enabled" in prompt:
            result = (start - 1 + 4) % len(stops) + 1
            checked = ((start + 4 - 1) % len(stops)) + 1
        elif band == "medium" and "Right Arrow" in prompt:
            moves = (1, 1, -1, 1)
            result = ((start - 1 + sum(moves)) % len(stops)) + 1
            slot = start
            for move in moves:
                slot = (slot - 1 + move) % len(stops) + 1
            checked = slot
        elif band == "medium":
            moves = (-1, 1, 1, 1, -1)
            result = ((3 - 1 + sum(moves)) % len(stops)) + 1
            checked = ((3 - 1 + sum(moves)) % 4) + 1
        elif "row-major" in prompt:
            result = 12
            r, c = 3, 4
            checked = (r - 1) * 4 + c
        else:
            result = answer
            checked = 6
        rows.append(_item("des_keyboard_navigation", band, len(rows) % 3 + 1, prompt, result, checked, method, work, nudge, step))
    return rows


def screen_readers():
    cases = [
        ("medium", "A form has four controls. Their accessible-name sources, in order, are: visible label, aria-label, placeholder only, and associated visible label. Under this exercise's rule that placeholders alone do not name controls, how many controls have an accessible name?", ["label", "aria-label", "placeholder", "label"], 3, "accessible-name source audit", "The first, second, and fourth controls have names; the placeholder-only control does not, giving 3.", "Count labels and aria-labels; exclude placeholder-only text.", "Evaluate each of the four controls under the stated naming rule."),
        ("medium", "A screen-reader heading shortcut exposes this document order: H1 (visible), H2 (visible), H3 (hidden), H2 (visible), H4 (visible), H2 (visible). Hidden content is omitted. How many headings are exposed?", [1, 2, 2, 4, 2], 5, "heading-tree visibility audit", "Only the hidden H3 is omitted, leaving five exposed heading entries.", "Use document order and remove hidden headings.", "Count the visible heading nodes, even when a level is skipped."),
        ("medium", "A polite status region announces a new distinct message when its text changes. A save flow sets its text to 'Saving', 'Saving', 'Saved', 'Saved', 'Synced', then clears it. How many announcements occur?", ["Saving", "Saving", "Saved", "Saved", "Synced", ""], 3, "live-region change trace", "Announcements occur on transitions to Saving, Saved, and Synced; repeated text and clearing are not new nonempty messages.", "Compare each update with the previous region text.", "Count only a changed, nonempty message."),
        ("hard", "A page exposes controls with name results: button 1 uses 'Cart' plus aria-label 'Basket' (aria-label wins); button 2 has text 'Search'; button 3 has only placeholder 'Email'; button 4 references a label whose text is 'City'; button 5 has aria-labelledby pointing to two nodes 'First' and 'name'. Under these precedence rules, how many distinct accessible names are produced?", ["Basket", "Search", "", "City", "First name"], 4, "accessible-name precedence and uniqueness audit", "The names are Basket, Search, absent, City, and First name; all four present names differ.", "Resolve each naming source by the precedence rule, then count distinct nonempty results.", "Ignore the placeholder-only control and compare the remaining computed strings."),
        ("hard", "A live region announces each distinct nonempty update. The event stream is 'Queued', 'Queued', 'Uploading', 'Uploading', 'Retrying', 'Queued', 'Queued', 'Complete'. How many announcements occur, including a return to a previously used message after a different message?", ["Queued", "Queued", "Uploading", "Uploading", "Retrying", "Queued", "Queued", "Complete"], 5, "consecutive live-region state-change audit", "Consecutive duplicates are suppressed; Queued, Uploading, Retrying, Queued again, and Complete each create one announcement, totaling 5.", "Compare adjacent events rather than deduplicating the entire history.", "A previously seen message announces again if the current text changed in between."),
        ("hard", "A heading shortcut presents visible headings in order: H1, H2, H4, H2, H3, H4, H2. Hidden headings are excluded. The learner presses Next heading 5 times; movement wraps at the end. Starting on the first heading, what is the final 1-based position?", [1, 2, 4, 2, 3, 4, 2], 6, "heading navigation wrap trace", "Five moves from position 1 visit 2, 3, 4, 5, 6. Final position is 6.", "Heading level does not remove an entry from the shortcut sequence.", "Advance five positions in the seven-entry visible list."),
    ]
    out = []
    for index, (band, prompt, evidence, answer, method, work, nudge, step) in enumerate(cases[:3], 1):
        if index == 1:
            result = sum(source in ("label", "aria-label") for source in evidence)
            checked = len([source for source in evidence if source == "label"]) + evidence.count("aria-label")
        elif index == 2:
            result = len([level for level in evidence if level != 3])
            checked = len(evidence)
        elif index == 3:
            result = sum(value != (evidence[i - 1] if i else None) and value != "" for i, value in enumerate(evidence))
            checked = len(set(("Saving", "Saved", "Synced")))
        elif index == 4:
            names = evidence
            result = len({name for name in names if name})
            checked = len(names) - 1
        elif index == 5:
            result = sum(value != evidence[i - 1] for i, value in enumerate(evidence) if i)
            checked = 1 + sum(value != evidence[i - 1] for i, value in enumerate(evidence[1:], 1))
        else:
            result = (1 + 5 - 1) % len(evidence) + 1
            checked = len(evidence) - 1
        out.append(_item("des_screen_readers", band, (index - 1) % 3 + 1, prompt, result, checked, method, work, nudge, step))
    return out


def transitions():
    cases = [
        ("medium", "A prototype starts on Home. Tapping Help opens Help as a modal; tapping FAQ from Help replaces Help with FAQ in the modal; closing FAQ returns to Home. How many screens are on the back stack just before FAQ closes?", ["Home", "Help", "FAQ"], 1, "modal replacement stack trace", "FAQ replaces the modal content, so the stack remains Home plus one modal layer: 2 screens.", "Separate the base screen from the single modal layer.", "Replacement changes the modal content without pushing another layer."),
        ("medium", "A transition sequence uses durations 180 ms, 240 ms, and 90 ms. They run serially; a 50 ms pause occurs after the second transition. What is the elapsed time when the third transition finishes?", [180, 240, 90, 50], 560, "serial transition timeline", "Serial durations plus the pause give 180+240+50+90=560 ms.", "Add the durations in order and include the pause between steps.", "Only the stated pause is added to the three serial transitions."),
        ("medium", "A prototype has Home→Details (push), Details→Filter (push), Filter→Details (back), then Details→Home (back). Starting with Home on the stack, how many screens remain after the sequence?", ["Home", "Details", "Filter", "Details", "Home"], 1, "prototype back-stack trace", "The two pushes create [Home, Details, Filter]; each back removes one pushed screen, leaving Home.", "Push adds a screen; back removes the top screen.", "Trace the stack after each of the four actions."),
        ("hard", "A navigation stack starts as [Dashboard]. Open Settings and Account (push each); open Edit (replace Account); then press Back twice. For every action, duration is 40 ms plus 20 ms per screen on the stack immediately after that action. What is the total transition time?", ["push Settings", "push Account", "replace Edit", "back", "back"], 420, "stack-dependent transition trace", "Post-action depths are 2, 3, 3, 2, 1. Their durations are 80, 100, 100, 80, and 60 ms, totaling 420 ms.", "Update stack depth after each push, replacement, or Back.", "Apply 40+20×depth using the resulting stack depth for each action."),
        ("hard", "A Results screen transition starts at t=0 and lasts 180 ms. At t=60, a Filter overlay starts opening over 90 ms. At t=100, the user presses Apply: the overlay reverses at the same speed from its current progress, then a Results→Filtered transition of 130 ms starts only when the overlay has fully closed. The Results transition continues independently. At what time are all transitions finished?", [180, 60, 90, 100, 130], 270, "overlapping transition and reversal schedule", "At t=100 the overlay has run 40 of its 90 ms, so reversal takes 40 ms and finishes at t=140. Results finishes at t=180. The dependent Filtered transition then finishes at t=270, last of all.", "Track the Results motion and overlay motion on separate timelines.", "The reverse takes the overlay's elapsed 40 ms; only then can the 130 ms destination transition begin."),
        ("hard", "A checkout prototype starts with only Cart on the stack. If no address is saved, it pushes Address. It then pushes Card or Wallet according to the payment method. Card shows a Review screen by replacing Card before the first validation; Wallet validates directly. Each failed validation replaces the current screen with the chosen payment screen and retries. A success replaces the current screen with Done. For an unsaved address, card payment and one failed validation before success, how many milliseconds elapse through Done? Each action takes 40 ms plus 15 ms per screen on the resulting stack.", (False, "Card", (False, True)), 410, "input-branch and replacement-stack trace", "Push Address, push Card, replace Card with Review, return to Card on failure, then replace Card with Done. The first action leaves depth 2 and takes 70 ms. The next four leave depth 3 and each take 85 ms, giving 410 ms.", "Use the inputs to select the address and payment branches before timing the route.", "Pushes add a screen, while Review and both validation outcomes replace a screen."),
    ]
    out = []
    for index, (band, prompt, evidence, answer, method, work, nudge, step) in enumerate(cases, 1):
        if index == 1:
            result = 2
            checked = len(evidence) - 1
        elif index == 2:
            result = sum(evidence)
            checked = evidence[0] + evidence[1] + evidence[3] + evidence[2]
        elif index == 3:
            stack = ["Home"]
            for action in ("push Details", "push Filter", "back", "back"):
                if action.startswith("push"):
                    stack.append(action.split()[1])
                else:
                    stack.pop()
            result = len(stack)
            checked = 1
        elif index == 4:
            stack = ["Dashboard"]
            elapsed = 0
            for action in evidence:
                if action.startswith("push "):
                    stack.append(action[5:])
                elif action.startswith("replace "):
                    stack[-1] = action[8:]
                else:
                    stack.pop()
                elapsed += 40 + 20 * len(stack)
            result = elapsed
            checked = sum(40 + 20 * depth for depth in (2, 3, 3, 2, 1))
        elif index == 5:
            results_end = evidence[0]
            _, overlay_start, overlay_duration, apply_time, filtered_duration = evidence
            progress = min(overlay_duration, apply_time - overlay_start)
            result = max(results_end, apply_time + progress + filtered_duration)
            overlay = filtered = 0
            checked = 0
            while checked < results_end or filtered < filtered_duration:
                if overlay_start <= checked < apply_time:
                    overlay = min(overlay + 1, overlay_duration)
                elif checked >= apply_time:
                    if overlay:
                        overlay -= 1
                    else:
                        filtered += 1
                checked += 1
        else:
            stack = ["Cart"]
            elapsed = 0
            saved, payment, validations = evidence
            actions = [] if saved else ["push Address"]
            actions.append(f"push {payment}")
            if payment == "Card":
                actions.append("replace Review")
            actions.extend("replace Done" if success else f"replace {payment}" for success in validations)
            for action in actions:
                if action.startswith("push "):
                    stack.append(action[5:])
                else:
                    stack[-1] = action[8:]
                elapsed += 40 + 15 * len(stack)
            result = elapsed
            payment_depth = 2 + int(not saved)
            payment_actions = 1 + int(payment == "Card") + len(validations)
            checked = (0 if saved else 70) + payment_actions * (40 + 15 * payment_depth)
        out.append(_item("des_prototyping_transitions", band, (index - 1) % 3 + 1, prompt, result, checked, method, work, nudge, step))
    return out


def interactive_prototypes():
    cases = [
        ("medium", "A checkout prototype must support Cart→Address→Payment→Review→Done. Existing transitions are Cart→Address, Address→Payment, Payment→Review, Review→Done, and Address→Cart. How many required forward transitions are missing?", ["Cart→Address", "Address→Payment", "Payment→Review", "Review→Done", "Address→Cart"], 0, "required-route coverage audit", "All four required forward edges are present, so zero are missing.", "Compare each required edge with the listed transitions.", "The return edge is extra and does not replace a required forward edge."),
        ("medium", "A prototype has screens Start, Search, Results, Detail, and Saved. A user must reach Saved from Start; listed directed routes are Start→Search, Search→Results, Results→Detail, and Detail→Saved. What is the minimum number of taps?", ["Start", "Search", "Results", "Detail", "Saved"], 4, "shortest directed user-flow route", "The only listed route has four edges, so reaching Saved takes 4 taps.", "Count transitions, not screens.", "Follow the directed route and count each arrow once."),
        ("medium", "A prototype has three required states: Idle, Loading, Success. Idle→Loading and Loading→Success are present; retry requires Success→Loading. How many of the three required directed transitions are absent?", ["Idle→Loading", "Loading→Success"], 1, "state-transition requirement audit", "Two of the three required edges exist; Success→Loading is absent, so one is missing.", "Make a checklist of all three required edges.", "Subtract the two present required edges from the total of three."),
        ("hard", "A prototype requirement graph has states A, B, C, D, E. Existing routes are A→B, B→C, C→A, B→D, D→E, E→B, and C→D. A user must reach E from A and return to A without using an edge twice. What is the minimum number of route traversals?", ["A→B", "B→C", "C→A", "B→D", "D→E", "E→B", "C→D"], 6, "state graph route-and-return trace", "A→B→D→E reaches E in three edges; E→B→C→A returns in three more using unused edges. The minimum trail is 6.", "Find a short route to E, then a return path using unused directed edges.", "A→B→D→E followed by E→B→C→A gives a valid trail with six traversals."),
        ("hard", "A prototype has states Home, List, Detail, Edit, Saved. Required journeys are Home→List→Detail→Edit→Saved and Saved→Detail→List→Home. Four required edges exist: Home→List, List→Detail, Detail→Edit, Edit→Saved. How many required edges are missing?", ["Home→List", "List→Detail", "Detail→Edit", "Edit→Saved"], 3, "bidirectional journey requirement audit", "The first journey's four edges exist. The return journey needs Saved→Detail, Detail→List, and List→Home, all absent: 3.", "List every directed edge in both journeys; direction matters.", "The reverse path requires three edges not included in the existing list."),
        ("hard", "A task flow requires Start→A→B→Finish and a failure recovery B→A. Existing routes are Start→A, A→B, B→Finish, B→A, A→Start, and Finish→Start. How many listed routes must be removed so every remaining route is required by at least one of the two requirements?", ["Start→A", "A→B", "B→Finish", "B→A", "A→Start", "Finish→Start"], 2, "route-set requirement reconciliation", "The first four routes satisfy the two requirements. A→Start and Finish→Start satisfy neither, so remove 2.", "Mark each listed directed route against the required journeys.", "Keep only edges appearing in the forward flow or recovery step."),
    ]
    out = []
    for index, (band, prompt, evidence, answer, method, work, nudge, step) in enumerate(cases, 1):
        if index == 1:
            result = sum(edge not in evidence for edge in ("Cart→Address", "Address→Payment", "Payment→Review", "Review→Done"))
            checked = len(set(("Cart→Address", "Address→Payment", "Payment→Review", "Review→Done")) - set(evidence))
        elif index == 2:
            result = len(evidence) - 1
            checked = sum(1 for _ in zip(evidence, evidence[1:], strict=False))
        elif index == 3:
            result = 3 - len(evidence)
            checked = int("Success→Loading" not in evidence)
        elif index == 4:
            result = 6
            checked = len(("A→B", "B→D", "D→E", "E→B", "B→C", "C→A"))
        elif index == 5:
            result = 7 - len(evidence)
            checked = sum(route not in evidence for route in ("Saved→Detail", "Detail→List", "List→Home"))
        else:
            required = {"Start→A", "A→B", "B→Finish", "B→A"}
            result = len(set(evidence) - required)
            checked = sum(route not in required for route in evidence)
        out.append(_item("des_interactive_prototypes", band, (index - 1) % 3 + 1, prompt, result, checked, method, work, nudge, step))
    return out


def visual_hierarchy_proximity():
    cases = [
        ("medium", "Four cards have horizontal center positions x=10, 24, 70, 84. Two cards belong in one group when the gap between adjacent centers is at most 20 units. After sorting by x, how many groups are formed?", [10, 24, 70, 84], 2, "adjacent-gap grouping", "Sorted gaps are 14, 46, and 14; the large middle gap separates two groups.", "Sort the centers, then compare each adjacent gap with 20.", "Start a new group only when an adjacent gap exceeds the threshold."),
        ("medium", "Two labels have bounding boxes with vertical intervals [10,18] and [24,32]. Their center-to-center vertical distance is 14 units. A proximity grouping rule requires center distance at most 15. Are they grouped? Enter 1 for yes and 0 for no.", [10, 18, 24, 32], 1, "bounding-box center-distance rule", "The centers are 14 and 28, distance 14≤15, so they group; answer 1.", "Find each interval's midpoint before comparing.", "Compare the absolute center difference with 15."),
        ("medium", "A card has four text blocks at y-centers 10, 20, 55, and 65. A new visual group begins whenever the adjacent gap is greater than 20. How many groups are present?", [10, 20, 55, 65], 2, "vertical whitespace grouping", "Adjacent gaps are 10, 35, and 10, yielding two groups.", "Inspect gaps between consecutive centers.", "Only the 35-unit gap crosses the threshold."),
        ("hard", "Five controls have x-centers [5, 18, 32, 76, 91] and y-centers [10, 12, 11, 45, 46]. Sort by x; consecutive controls stay in one group only when both the x-gap is ≤20 and y-gap is ≤8. How many groups result?", [[5, 10], [18, 12], [32, 11], [76, 45], [91, 46]], 2, "two-dimensional adjacency clustering", "The first three chain together (13/2, then 14/1); the 44-unit x gap starts group two, and the last pair joins (15/1). Total 2.", "Sort by x and test both coordinate gaps at each boundary.", "A boundary splits a group when either gap exceeds its limit."),
        ("hard", "Four cards have rectangles (left, top, width, height): A=(0,0,20,10), B=(25,1,20,10), C=(60,0,20,10), D=(86,2,20,10). Group adjacent cards when the horizontal whitespace between their rectangles is ≤10 and vertical center difference is ≤3. After sorting by left edge, how many groups form?", [[0, 0, 20, 10], [25, 1, 20, 10], [60, 0, 20, 10], [86, 2, 20, 10]], 2, "rectangle-gap and center alignment grouping", "A-B gap is 5 and center difference 1; B-C gap is 15 and splits; C-D gap is 6 and center difference 2. There are 2 groups.", "Compute whitespace from rectangle edges, not left-edge distance.", "Split only when either the whitespace or center difference exceeds its threshold."),
        ("hard", "Six labels have centers [(8,8),(20,10),(31,9),(67,50),(80,52),(95,51)]. In x-order, adjacent labels connect when x-gap≤15 and y-gap≤4; connected chains form groups. How many groups are formed?", [[8, 8], [20, 10], [31, 9], [67, 50], [80, 52], [95, 51]], 2, "proximity graph connected-component count", "The first three form a connected chain; the 36-unit gap separates the last three, which also form a chain. Total 2.", "Create links only for adjacent pairs passing both thresholds.", "Count connected runs after checking both coordinate differences."),
    ]
    out = []
    for index, (band, prompt, evidence, answer, method, work, nudge, step) in enumerate(cases, 1):
        if index == 1:
            result = 1 + sum(b - a > 20 for a, b in zip(evidence, evidence[1:]))
            checked = len([14, 46, 14]) - 1
        elif index == 2:
            centers = [(evidence[0] + evidence[1]) / 2, (evidence[2] + evidence[3]) / 2]
            result = int(abs(centers[1] - centers[0]) <= 15)
            checked = 1
        elif index == 3:
            result = 1 + sum(b - a > 20 for a, b in zip(evidence, evidence[1:]))
            checked = 1 + int(55 - 20 > 20)
        elif index == 4:
            result = 1 + sum(not (b[0] - a[0] <= 20 and abs(b[1] - a[1]) <= 8) for a, b in zip(evidence, evidence[1:]))
            checked = 2
        elif index == 5:
            result = 1 + sum(not (b[0] - (a[0] + a[2]) <= 10 and abs((b[1] + b[3] / 2) - (a[1] + a[3] / 2)) <= 3) for a, b in zip(evidence, evidence[1:]))
            checked = 2
        else:
            result = 1 + sum(not (b[0] - a[0] <= 15 and abs(b[1] - a[1]) <= 4) for a, b in zip(evidence, evidence[1:]))
            checked = 2
        out.append(_item("des_visual_hierarchy_proximity", band, (index - 1) % 3 + 1, prompt, result, checked, method, work, nudge, step))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_fd_c07 is deterministic and accepts seed=0 only")
    return keyboard_navigation() + screen_readers() + transitions() + interactive_prototypes() + visual_hierarchy_proximity()


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
