"""Design numeric and rule-based items (PRD v2 04f §2-3).

Code writes every stem and computes every key two independent ways; any draw
where the two methods disagree is dropped. Reuses `run_family` from cs_automata.
"""
import math
from fractions import Fraction

from bank.common import write_items
from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "design_numeric"

# Invented product/app names for stems (no real companies or books)
APPS = ("KiteNote", "BramblePay", "LoomaDocs", "TrellisCal", "VerveTask", "CairnMap", "PebbleMail", "DriftGrid")


def _num(val, ndigits=2):
    """Clean int when exact, else rounded float."""
    if isinstance(val, Fraction):
        if val.denominator == 1:
            return int(val.numerator)
        f = round(float(val), ndigits)
        return int(f) if f == int(f) else f
    r = round(float(val), ndigits)
    return int(r) if abs(r - round(r)) < 1e-9 else r


def _parts(rng, c, l, i, calc):
    return {"concepts": clamp(c), "length": clamp(l), "insight": clamp(i), "calculation": clamp(calc)}


# ---------------------------------------------------------------- 1. des_sus_score
def build_sus(rng, kind, _):
    app = rng.choice(APPS)
    tier = rng.choice(["easy", "medium", "hard"])
    scores = [rng.randint(1, 5) for _ in range(10)]
    # Make scores realistic or varied
    m1 = sum((s - 1) if idx % 2 == 0 else (5 - s) for idx, s in enumerate(scores)) * 2.5
    odd_sum = sum(scores[0::2])
    even_sum = sum(scores[1::2])
    m2 = (odd_sum - even_sum + 20) * 2.5
    if abs(m1 - m2) > 1e-9:
        return None
    sus = _num(m1, 1)
    if kind == "single":
        s_str = ", ".join(f"Q{i+1}={s}" for i, s in enumerate(scores))
        if tier == "easy":
            # Only ask for contribution sum before *2.5 or simple even-count
            text = (f"In a usability test of {app}, one participant rates the 10-item System Usability Scale (SUS, 1 to 5): "
                    f"{s_str}. Using the SUS rule—odd items contribute (score - 1), even items contribute (5 - score), "
                    f"and the total is multiplied by 2.5—what is the participant's SUS score? Give the exact number.")
            parts = _parts(rng, 1, 1, 1, 2)  # raw 5 -> easy
        elif tier == "medium":
            text = (f"A participant testing {app} submits these 10 SUS ratings (1 to 5): {s_str}. "
                    f"Odd-numbered items contribute (score - 1), even-numbered items contribute (5 - score), "
                    f"and the sum is scaled by 2.5. Compute the SUS score.")
            parts = _parts(rng, 2, 2, 2, 3)  # raw 9 -> medium
        else:
            # Missing Q10 given SUS score
            s9_str = ", ".join(f"Q{i+1}={s}" for i, s in enumerate(scores[:9]))
            ans_q10 = scores[9]
            m_check = 5 - int(round(sus / 2.5 - sum((s - 1) if i % 2 == 0 else (5 - s) for i, s in enumerate(scores[:9]))))
            if m_check != ans_q10:
                return None
            text = (f"A {app} SUS response achieved an overall SUS score of {sus}. The first nine ratings (1 to 5) are "
                    f"{s9_str}. Under the standard SUS rule (odd items: score - 1; even items: 5 - score; sum times 2.5), "
                    f"what was the rating for Q10? Give an integer from 1 to 5.")
            wrongs = [(x, "Forgets to invert the even-numbered item Q10.") if x == 6 - ans_q10
                      else (x, "Misapplies the 2.5 scaling or arithmetic.") for x in [6 - ans_q10, (ans_q10 % 5) + 1, ((ans_q10 + 1) % 5) + 1, 3] if x != ans_q10]
            parts = _parts(rng, 3, 3, 4, 3)  # raw 13 -> hard
            return dict(text=text, answer=ans_q10, parts=parts, wrongs=wrongs, by="direct inversion vs SUS sum",
                        solution=f"Total contribution = {sus} / 2.5 = {int(sus/2.5)}. Subtracting Q1..Q9 leaves {5 - ans_q10} for Q10, so 5 - Q10 = {5 - ans_q10}, giving Q10 = {ans_q10}.")
        naive_no_inv = _num(sum(s - 1 for s in scores) * 2.5, 1)
        flip_inv = _num(sum((5 - s) if idx % 2 == 0 else (s - 1) for idx, s in enumerate(scores)) * 2.5, 1)
        wrong_scale = _num(sum((s - 1) if idx % 2 == 0 else (5 - s) for idx, s in enumerate(scores)) * 2.0, 1)
        wrongs = [(naive_no_inv, "Applies (score - 1) to all items instead of inverting even items."),
                  (flip_inv, "Inverts odd items instead of even items."),
                  (wrong_scale, "Multiplies the sum by 2 instead of 2.5."),
                  (_num(sus + 5, 1), "Off by 2 raw contribution points.")]
        return dict(text=text, answer=sus, tol=0.05, parts=parts, wrongs=wrongs, by="item loop vs odd-even closed form",
                    solution=f"Odd sum = {odd_sum}, even sum = {even_sum}. Raw total = ({odd_sum} - {even_sum} + 20) = {int(m1/2.5)}; SUS = {sus}.")
    else:
        # Compare / average across 2 or 3 participants
        n_p = 2 if tier == "easy" else 3
        all_scores = [[rng.randint(1, 5) for _ in range(10)] for _ in range(n_p)]
        suses = [sum((s - 1) if i % 2 == 0 else (5 - s) for i, s in enumerate(row)) * 2.5 for row in all_scores]
        avg1 = sum(suses) / n_p
        avg2 = (sum(sum(r[0::2]) - sum(r[1::2]) + 20 for r in all_scores) * 2.5) / n_p
        if abs(avg1 - avg2) > 1e-9:
            return None
        ans = _num(avg1, 1)
        rows_txt = "; ".join(f"P{k+1}: [{', '.join(map(str, r))}]" for k, r in enumerate(all_scores))
        text = (f"In a {app} study, {n_p} participants rate the 10 SUS items (Q1 to Q10, scale 1 to 5): {rows_txt}. "
                f"Using the SUS formula (odd: score - 1; even: 5 - score; sum * 2.5), what is the mean SUS score "
                f"across the {n_p} participants? Round to 1 decimal place.")
        parts = _parts(rng, 2, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 3, 2, 3) if tier == "medium" else _parts(rng, 3, 4, 3, 4)
        wrong_no_inv = _num(sum(sum(s - 1 for s in r) * 2.5 for r in all_scores) / n_p, 1)
        wrongs = [(wrong_no_inv, "Forgets to invert even-numbered SUS items."),
                  (_num(sum(suses), 1), "Sums the SUS scores instead of averaging them."),
                  (_num(ans + 2.5, 1), "Off by one raw point in the mean."),
                  (_num(max(0, ans - 5.0), 1), "Miscalculates one participant's inversion.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="per-user SUS vs pooled odd-even",
                    solution=f"Individual SUS scores are {[ _num(x,1) for x in suses ]}; their mean is {ans}.")


# ---------------------------------------------------------------- 2. des_task_success_rate
def build_task_success(rng, kind, _):
    app = rng.choice(APPS)
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "weighted":
        total = rng.choice([20, 25, 40, 50])
        full = rng.randint(total // 3, total - 4)
        partial = rng.randint(2, total - full - 1)
        fail = total - full - partial
        # Weighted: full=1, partial=0.5, fail=0
        r1 = Fraction(full * 2 + partial, 2 * total) * 100
        r2 = (Fraction(full, total) + Fraction(partial, 2 * total)) * 100
        if r1 != r2:
            return None
        ans = _num(r1, 1)
        text = (f"During usability testing on {app}, {total} task attempts were recorded: {full} succeeded unassisted, "
                f"{partial} succeeded with assistance (weighted 0.5), and {fail} failed (weighted 0). "
                f"What is the weighted task success rate in percent? Give the number (e.g. 75 for 75%), rounded to 1 decimal place.")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        only_full = _num(Fraction(full, total) * 100, 1)
        equal_wt = _num(Fraction(full + partial, total) * 100, 1)
        drop_fail = _num(Fraction(full * 2 + partial, 2 * (full + partial)) * 100, 1)
        wrongs = [(only_full, "Ignores assisted (partial) successes."),
                  (equal_wt, "Counts assisted tasks at full weight 1.0 instead of 0.5."),
                  (drop_fail, "Excludes failed attempts from the denominator."),
                  (_num(100 - ans, 1), "Computes the failure rate instead of success rate.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction weighted sum vs split rates",
                    solution=f"Weighted successes = {full} + 0.5 * {partial} = {full + partial/2}. Rate = {full + partial/2} / {total} = {ans}%.")
    else:
        # Pooled or time-boxed success rate
        n1 = rng.choice([15, 20, 25, 30])
        n2 = rng.choice([15, 20, 25, 30])
        s1 = rng.randint(4, n1 - 2)
        s2 = rng.randint(4, n2 - 2)
        if tier == "hard":
            # Time limit rule: some completed over time limit don't count
            over1 = rng.randint(1, min(3, s1 - 1))
            over2 = rng.randint(1, min(3, s2 - 1))
            ok1, ok2 = s1 - over1, s2 - over2
            r1 = Fraction(ok1 + ok2, n1 + n2) * 100
            r2 = (Fraction(ok1, n1) * n1 + Fraction(ok2, n2) * n2) / (n1 + n2) * 100
            if r1 != r2:
                return None
            ans = _num(r1, 1)
            text = (f"Two cohorts tested {app} with a 90-second task limit (completions over 90s count as failures). "
                    f"Cohort A ({n1} users) had {s1} completions, of which {over1} exceeded 90s. "
                    f"Cohort B ({n2} users) had {s2} completions, of which {over2} exceeded 90s. "
                    f"What is the overall task success rate (%) across both cohorts? Round to 1 decimal place.")
            parts = _parts(rng, 3, 3, 3, 3)
            wrongs = [(_num(Fraction(s1 + s2, n1 + n2) * 100, 1), "Counts completions over the 90s limit as successes."),
                      (_num((Fraction(ok1, n1) + Fraction(ok2, n2)) * 50, 1), "Takes an unweighted average of the two cohort rates."),
                      (_num(Fraction(ok1 + ok2, s1 + s2) * 100, 1), "Divides by total completions instead of total attempts."),
                      (_num(100 - ans, 1), "Reports the failure rate instead of the success rate.")]
        else:
            r1 = Fraction(s1 + s2, n1 + n2) * 100
            r2 = (Fraction(s1, n1) * n1 + Fraction(s2, n2) * n2) / (n1 + n2) * 100
            if r1 != r2:
                return None
            ans = _num(r1, 1)
            text = (f"In {app} testing, Cohort A had {s1} of {n1} users complete a task, and Cohort B had {s2} of {n2} users "
                    f"complete it. What is the combined task success rate in percent? Round to 1 decimal place.")
            parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3)
            wrongs = [(_num((Fraction(s1, n1) + Fraction(s2, n2)) * 50, 1), "Averages the two percentages without weighting by cohort size."),
                      (_num(Fraction(s1, n1) * 100, 1), "Uses only Cohort A's rate."),
                      (_num(Fraction(s2, n2) * 100, 1), "Uses only Cohort B's rate."),
                      (_num(100 - ans, 1), "Computes the failure percentage instead.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="pooled Fraction vs weighted cohort rates",
                    solution=f"Total valid successes divided by {n1 + n2} total attempts gives {ans}%.")


# ---------------------------------------------------------------- 3. des_layout_and_spacing_grids
def build_grids(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    cols = rng.choice([8, 12, 12, 16])
    col_w = rng.choice([48, 56, 60, 64, 72, 80])
    gutter = rng.choice([16, 20, 24, 32])
    margin = rng.choice([16, 24, 32, 48, 64])
    total_w = 2 * margin + cols * col_w + (cols - 1) * gutter
    check_col = (total_w - 2 * margin - (cols - 1) * gutter) // cols
    if check_col != col_w:
        return None
    if kind == "col_width":
        if tier == "easy":
            ans = col_w
            text = (f"A {cols}-column layout grid has a total container width of {total_w} px, left and right outer margins "
                    f"of {margin} px each, and gutters of {gutter} px between columns. What is the width of a single column in px?")
            parts = _parts(rng, 1, 1, 1, 2)
            wrongs = [(col_w + gutter, "Includes a gutter inside the column width."),
                      ((total_w - margin - (cols - 1) * gutter) // cols, "Subtracts only one outer margin instead of two."),
                      ((total_w - 2 * margin - cols * gutter) // cols, "Subtracts C gutters instead of C - 1 gutters."),
                      ((total_w - 2 * margin) // cols, "Ignores gutters completely.")]
        else:
            span = rng.randint(2, min(6, cols - 1))
            span_w1 = span * col_w + (span - 1) * gutter
            span_w2 = total_w - 2 * margin - (cols - span) * col_w - (cols - span) * gutter
            if span_w1 != span_w2:
                return None
            ans = span_w1
            text = (f"A {cols}-column grid spans a {total_w} px container with {margin} px outer margins on both left and right "
                    f"and {gutter} px gutters between columns. A card spans {span} columns (including the internal gutters between "
                    f"those {span} columns). What is the card's width in px?")
            parts = _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
            wrongs = [(span * col_w, "Forgets to add the internal gutters between spanned columns."),
                      (span * col_w + span * gutter, "Adds k gutters instead of k - 1 internal gutters."),
                      (span * col_w + (span - 2) * gutter, "Uses k - 2 internal gutters."),
                      (span_w1 + 2 * margin, "Includes outer margins in the card width.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="column formula vs total-minus-remainder",
                    solution=f"Single column = ({total_w} - 2*{margin} - {cols-1}*{gutter}) / {cols} = {col_w} px. Answer = {ans} px.")
    else:
        # 8pt grid snapping / spacing budget
        base = rng.choice([4, 8])
        raw_pad = rng.randint(10, 35)
        snapped = ((raw_pad + base // 2) // base) * base
        if snapped == raw_pad:
            raw_pad += 1
            snapped = ((raw_pad + base // 2) // base) * base
        n_cards = rng.randint(3, 6)
        card_h = rng.choice([64, 72, 80, 96])
        gap = rng.choice([8, 16, 24])
        total_h = 2 * snapped + n_cards * card_h + (n_cards - 1) * gap
        total_h2 = sum([snapped, snapped] + [card_h] * n_cards + [gap] * (n_cards - 1))
        if total_h != total_h2:
            return None
        ans = total_h
        text = (f"A vertical list uses a {base}-pt spacing grid: all padding and gaps must snap to the nearest multiple of {base} px "
                f"(ties round up). The designer's draft top and bottom container padding is {raw_pad} px, there are {n_cards} cards "
                f"each {card_h} px tall, and the vertical gap between cards is {gap} px. What is the total container height in px "
                f"after snapping the padding?")
        parts = _parts(rng, 1, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(2 * raw_pad + n_cards * card_h + (n_cards - 1) * gap, "Uses the unsnapped padding instead of snapping to the grid."),
                  (snapped + n_cards * card_h + (n_cards - 1) * gap, "Counts top padding only once instead of top and bottom."),
                  (2 * snapped + n_cards * card_h + n_cards * gap, "Uses N gaps instead of N - 1 gaps."),
                  (2 * ((raw_pad // base) * base) + n_cards * card_h + (n_cards - 1) * gap, "Floors padding instead of rounding to nearest multiple.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="closed-form height vs element sum",
                    solution=f"{raw_pad} px snaps to {snapped} px. Total height = 2*{snapped} + {n_cards}*{card_h} + {n_cards-1}*{gap} = {ans} px.")


# ---------------------------------------------------------------- 4. des_responsive_layouts
def build_responsive(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    # Standard 3-breakpoint table
    # <600: 4 cols, margin 16, gutter 12
    # 600-1023: 8 cols, margin 24, gutter 16
    # >=1024: 12 cols, margin 32, gutter 24 (max container 1200)
    vp = rng.choice([375, 412, 520, 640, 768, 840, 960, 1080, 1280, 1440])
    if vp < 600:
        cols, margin, gutter = 4, 16, 12
    elif vp < 1024:
        cols, margin, gutter = 8, 24, 16
    else:
        cols, margin, gutter = 12, 32, 24
    # Table-driven check
    table = [(600, 4, 16, 12), (1024, 8, 24, 16), (99999, 12, 32, 24)]
    t_cols, t_m, t_g = next((c, m, g) for lim, c, m, g in table if vp < lim)
    if (cols, margin, gutter) != (t_cols, t_m, t_g):
        return None
    max_w = 1200
    eff_w = min(vp, max_w)
    col_w = Fraction(eff_w - 2 * margin - (cols - 1) * gutter, cols)
    if kind == "col_at_vp":
        ans = _num(col_w, 1)
        text = (f"A responsive system uses these breakpoints: width < 600 px -> 4 cols, 16 px margin, 12 px gutter; "
                f"600-1023 px -> 8 cols, 24 px margin, 16 px gutter; >= 1024 px -> 12 cols, 32 px margin, 24 px gutter "
                f"(container capped at {max_w} px). At a {vp} px viewport, what is one column's width in px? Round to 1 decimal place.")
        parts = _parts(rng, 1, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrong_no_cap = _num(Fraction(vp - 2 * margin - (cols - 1) * gutter, cols), 1)
        wrong_12col = _num(Fraction(eff_w - 64 - 11 * 24, 12), 1)
        wrong_no_gut = _num(Fraction(eff_w - 2 * margin, cols), 1)
        wrongs = [(wrong_no_cap, "Forgets the 1200 px max container cap.") if wrong_no_cap != ans else (wrong_12col, "Uses the desktop 12-column rule."),
                  (wrong_12col, "Applies the wrong breakpoint's column count."),
                  (wrong_no_gut, "Omits gutters when dividing available width."),
                  (_num(ans + 8, 1), "Uses single margin instead of left and right margins.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="if-else vs table lookup",
                    solution=f"At {vp} px (effective {eff_w} px), {cols} cols, {margin} px margin, {gutter} px gutter -> col width = {ans} px.")
    else:
        # How many cards of min_w fit per row inside content area = eff_w - 2*margin, with gutter between cards?
        min_w = rng.choice([160, 180, 200, 220, 240])
        avail = eff_w - 2 * margin
        # k * min_w + (k - 1) * gutter <= avail  =>  k <= (avail + gutter) // (min_w + gutter)
        k1 = (avail + gutter) // (min_w + gutter)
        k2 = max(k for k in range(1, 20) if k * min_w + (k - 1) * gutter <= avail)
        if k1 != k2:
            return None
        ans = k1
        text = (f"A responsive card grid has breakpoints: < 600 px (16 px margin, 12 px gutter), 600-1023 px (24 px margin, 16 px gutter), "
                f">= 1024 px (32 px margin, 24 px gutter, max container {max_w} px). Each card requires at least {min_w} px width. "
                f"At a {vp} px viewport, what is the maximum number of cards that fit in one row?")
        parts = _parts(rng, 2, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 3, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        wrongs = [(avail // min_w, "Divides available width by card width without accounting for gutters."),
                  (k1 + 1, "Fits one too many cards by ignoring margin or gutter."),
                  (max(1, k1 - 1), "Under-counts by adding an extra gutter."),
                  (cols, "Assumes one card per grid column regardless of minimum card width.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="closed-form floor vs iterative fit",
                    solution=f"Available width = {avail} px, gutter = {gutter} px. {k1}*{min_w} + {k1-1}*{gutter} = {k1*min_w + (k1-1)*gutter} <= {avail} px.")


# ---------------------------------------------------------------- 5. des_auto_layout
def build_auto_layout(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    n = rng.randint(3, 5)
    pad_x = rng.choice([8, 12, 16, 20, 24])
    pad_y = rng.choice([8, 12, 16])
    gap = rng.choice([4, 8, 12, 16])
    if kind == "hug":
        widths = [rng.choice([40, 48, 56, 64, 72, 80, 96]) for _ in range(n)]
        # Optional absolute-positioned badge on hard
        has_abs = tier == "hard"
        abs_w = 20
        # Iterative cursor placement
        x = pad_x
        for idx, w in enumerate(widths):
            x += w
            if idx < n - 1:
                x += gap
        w1 = x + pad_x
        w2 = 2 * pad_x + sum(widths) + (n - 1) * gap
        if w1 != w2:
            return None
        ans = w1
        abs_txt = f" One additional {abs_w} px badge inside the frame is set to Absolute Position (ignored by Auto Layout flow)." if has_abs else ""
        text = (f"A horizontal Auto Layout frame is set to Hug Contents with {pad_x} px left/right padding, {pad_y} px top/bottom padding, "
                f"and {gap} px item spacing. It contains {n} fixed-width children of widths {widths} px.{abs_txt} "
                f"What is the total width of the frame in px?")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(w1 + (abs_w + gap if has_abs else gap), "Includes the absolute-positioned item or an extra gap." if has_abs else "Adds N gaps instead of N - 1 gaps."),
                  (w1 - pad_x, "Adds horizontal padding only once instead of left and right."),
                  (sum(widths) + (n - 1) * gap, "Omits left and right padding."),
                  (w1 + gap, "Adds an extra gap after the last item.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="cursor simulation vs closed-form sum",
                    solution=f"Width = 2*{pad_x} + sum({widths}) + {n-1}*{gap} = {ans} px.")
    else:
        # Fill container inside Fixed frame
        frame_w = rng.choice([320, 360, 400, 480, 560, 640])
        n_fill = rng.choice([2, 3])
        n_fixed = rng.randint(1, 2)
        fixed_ws = [rng.choice([32, 40, 48, 60]) for _ in range(n_fixed)]
        total_items = n_fill + n_fixed
        rem = frame_w - 2 * pad_x - sum(fixed_ws) - (total_items - 1) * gap
        if rem <= 0:
            return None
        fill_w1 = Fraction(rem, n_fill)
        fill_w2 = (Fraction(frame_w - 2 * pad_x - (total_items - 1) * gap, 1) - sum(fixed_ws)) / n_fill
        if fill_w1 != fill_w2:
            return None
        ans = _num(fill_w1, 1)
        text = (f"A horizontal Auto Layout frame has a Fixed width of {frame_w} px, {pad_x} px left/right padding, and {gap} px gap. "
                f"Inside it are {n_fixed} Fixed-width item(s) ({fixed_ws} px) and {n_fill} equal Fill Container items. "
                f"What is the width of each Fill Container item in px? Round to 1 decimal place.")
        parts = _parts(rng, 2, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 3, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        wrongs = [(_num(Fraction(frame_w - 2 * pad_x - sum(fixed_ws), n_fill), 1), "Forgets to subtract the item gaps."),
                  (_num(Fraction(frame_w - pad_x - sum(fixed_ws) - (total_items - 1) * gap, n_fill), 1), "Subtracts padding only once."),
                  (_num(Fraction(rem, total_items), 1), "Divides remaining space by all items instead of only Fill items."),
                  (_num(Fraction(frame_w - 2 * pad_x - sum(fixed_ws) - total_items * gap, n_fill), 1), "Subtracts N gaps instead of N - 1 gaps.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="remaining-width division vs step subtraction",
                    solution=f"Remaining width = {frame_w} - 2*{pad_x} - {sum(fixed_ws)} - {total_items-1}*{gap} = {rem} px; per Fill item = {ans} px.")


# ---------------------------------------------------------------- 6. des_typography_readability
def build_typography(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "measure":
        font_sz = rng.choice([14, 16, 18, 20])
        char_ratio = rng.choice([0.5, 0.55, 0.6])
        line_w = rng.choice([360, 440, 520, 600, 680, 760, 840])
        cpl1 = Fraction(line_w) / (Fraction(font_sz) * Fraction(str(char_ratio)))
        cpl2 = (line_w / font_sz) / char_ratio
        if abs(float(cpl1) - cpl2) > 1e-9:
            return None
        ans = _num(cpl1, 1)
        text = (f"A body paragraph uses {font_sz} px font size with an average character width of {char_ratio} * font_size "
                f"inside a {line_w} px wide column. Estimate the average characters per line (CPL). Round to 1 decimal place.")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(_num(line_w / font_sz, 1), "Divides line width by font size without multiplying by character-width ratio."),
                  (_num(line_w * char_ratio / font_sz, 1), "Multiplies by character-width ratio instead of dividing."),
                  (_num(ans * 1.25, 1), "Confuses line-height ratio with character-width ratio."),
                  (_num(ans / 2, 1), "Halves the character count.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction CPL vs sequential division",
                    solution=f"Avg char width = {font_sz} * {char_ratio} = {font_sz * char_ratio} px. CPL = {line_w} / {font_sz * char_ratio} = {ans}.")
    else:
        base = rng.choice([14, 16])
        ratio, r_name = rng.choice([(1.25, "Major Third (1.25)"), (1.2, "Minor Third (1.2)"), (1.5, "Perfect Fifth (1.5)")])
        steps = 2 if tier == "easy" else 3 if tier == "medium" else 4
        # Iterative vs power
        v1 = Fraction(base)
        for _ in range(steps):
            v1 *= Fraction(str(ratio))
        v2 = base * (ratio ** steps)
        if abs(float(v1) - v2) > 1e-6:
            return None
        ans = _num(v1, 1)
        text = (f"A modular type scale starts at a body size of {base} px and uses a {r_name} ratio. "
                f"What is the font size {steps} steps above the body size (in px)? Round to 1 decimal place.")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 4)
        wrongs = [(_num(base * (1 + steps * (ratio - 1)), 1), "Uses linear addition instead of geometric compounding."),
                  (_num(base * (ratio ** (steps - 1)), 1), "Applies one step too few."),
                  (_num(base * (ratio ** (steps + 1)), 1), "Applies one step too many."),
                  (_num(base + steps * ratio, 1), "Adds the ratio instead of multiplying.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="iterative Fraction vs power formula",
                    solution=f"{base} * {ratio}^{steps} = {ans} px.")


# ---------------------------------------------------------------- 7. des_dark_mode
def _srgb_lum(c255):
    c = c255 / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def build_dark_mode(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "elevation":
        base = 18  # #121212
        alpha = rng.choice([0.05, 0.08, 0.11, 0.12, 0.16])
        pct = int(round(alpha * 100))
        c1 = round(base * (1 - alpha) + 255 * alpha)
        c2 = round(base + (255 - base) * alpha)
        if c1 != c2:
            return None
        ans = c1
        text = (f"In Material dark mode, a base surface is #121212 (RGB 18, 18, 18). An elevated card adds a white "
                f"#FFFFFF (RGB 255, 255, 255) overlay at {pct}% opacity using standard alpha blending: "
                f"C_out = C_base * (1 - alpha) + 255 * alpha. What is each RGB channel value (rounded to the nearest integer)?")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(round(base + 255 * alpha), "Adds 255*alpha without scaling the base by (1 - alpha)."),
                  (round(base * (1 + alpha)), "Multiplies base by (1 + alpha) instead of blending toward 255."),
                  (round(255 * alpha), "Drops the base surface contribution."),
                  (base, "Ignores the elevation overlay.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="alpha blend vs delta blend",
                    solution=f"18 * {1-alpha:.2f} + 255 * {alpha:.2f} = {base*(1-alpha)+255*alpha:.2f}, which rounds to {ans}.")
    else:
        # Dark mode WCAG contrast ratio from given relative luminances
        l_bg = rng.choice([0.008, 0.012, 0.018, 0.024, 0.032])
        l_fg = rng.choice([0.22, 0.30, 0.42, 0.55, 0.72])
        r1 = (l_fg + 0.05) / (l_bg + 0.05)
        r2 = float((Fraction(str(l_fg)) + Fraction(1, 20)) / (Fraction(str(l_bg)) + Fraction(1, 20)))
        if abs(r1 - r2) > 1e-9:
            return None
        ans = _num(r1, 2)
        text = (f"On a dark-mode surface with relative luminance L_bg = {l_bg}, muted text has relative luminance "
                f"L_fg = {l_fg}. Using the WCAG contrast formula (L_lighter + 0.05) / (L_darker + 0.05), "
                f"what is the contrast ratio (e.g. 7.25 for 7.25:1)? Round to 2 decimal places.")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 4)
        wrongs = [(_num(l_fg / l_bg, 2), "Omits the +0.05 offset in numerator and denominator."),
                  (_num((l_fg + 0.05) / l_bg, 2), "Adds 0.05 only to the numerator."),
                  (_num((l_bg + 0.05) / (l_fg + 0.05), 2), "Inverts the ratio (darker over lighter)."),
                  (_num(ans + 1.0, 2), "Arithmetic slip in division.")]
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="float WCAG vs exact Fraction",
                    solution=f"({l_fg} + 0.05) / ({l_bg} + 0.05) = {ans}:1.")


# ---------------------------------------------------------------- 8. des_building_palettes
def build_palettes(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "60_30_10":
        w, h = rng.choice([(1440, 900), (1280, 800), (1200, 800), (1000, 600)])
        area = w * h
        role = rng.choice([("dominant neutral", 60), ("secondary", 30), ("accent", 10)])
        a1 = Fraction(area * role[1], 100)
        a2 = Fraction(w, 1) * h * Fraction(role[1], 100)
        if a1 != a2:
            return None
        ans = _num(a1, 0)
        text = (f"A {w} x {h} px dashboard screen follows the 60-30-10 color palette rule (60% dominant neutral, "
                f"30% secondary, 10% accent). How many square pixels are allocated to the {role[0]} color?")
        parts = _parts(rng, 1, 1, 1, 1) if tier == "easy" else _parts(rng, 2, 2, 1, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        others = [p for _, p in [("dominant neutral", 60), ("secondary", 30), ("accent", 10)] if p != role[1]]
        wrongs = [(area * o // 100, f"Computes the {o}% bucket instead of {role[1]}%.") for o in others]
        wrongs.append((area // 100 * (role[1] + 5), "Uses the wrong percentage."))
        wrongs.append(((w + h) * role[1] // 100, "Uses perimeter/sum of dimensions instead of area."))
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="area Fraction vs dimension product",
                    solution=f"Total area = {area} px^2; {role[1]}% of {area} = {ans} px^2.")
    else:
        # Tonal scale linear lightness interpolation
        l50 = rng.choice([94, 96, 98])
        l900 = rng.choice([10, 12, 14, 16])
        step_k = rng.choice([200, 300, 400, 500, 600, 700, 800])
        # Linear interpolation between tone 50 and tone 900
        l_k1 = Fraction(l50) - Fraction(step_k - 50, 850) * (l50 - l900)
        l_k2 = Fraction(l900) + Fraction(900 - step_k, 850) * (l50 - l900)
        if l_k1 != l_k2:
            return None
        ans = _num(l_k1, 1)
        text = (f"A brand tonal palette interpolates HSL lightness linearly from tone 50 (L = {l50}%) down to "
                f"tone 900 (L = {l900}%). What is the lightness L% of tone {step_k}? Round to 1 decimal place.")
        parts = _parts(rng, 2, 1, 2, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        wrongs = [(_num(Fraction(l50) - Fraction(step_k, 900) * (l50 - l900), 1), "Interpolates from 0 to 900 instead of 50 to 900."),
                  (_num(Fraction(l900) + Fraction(step_k - 50, 850) * (l50 - l900), 1), "Interpolates upward from L_900 instead of downward from L_50."),
                  (_num(Fraction(l50 + l900, 2), 1), "Takes the midpoint regardless of the tone number."),
                  (_num(ans + 4.0, 1), "Off by one tonal step.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="top-down vs bottom-up interpolation",
                    solution=f"L_{step_k} = {l50} - ({step_k}-50)/850 * ({l50}-{l900}) = {ans}%.")


# ---------------------------------------------------------------- 9. des_design_tokens
def build_tokens(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    base_unit = rng.choice([4, 8])
    s1 = base_unit
    s2 = base_unit * 2
    s3 = base_unit * 3
    s4 = base_unit * 4
    prims = {"space.1": s1, "space.2": s2, "space.3": s3, "space.4": s4}
    sem_choice = rng.choice(["space.2", "space.3", "space.4"])
    mult = rng.choice([1.5, 2.0]) if tier != "easy" else 1.0
    extra = rng.choice([0, base_unit]) if tier == "hard" else 0
    # Method 1: recursive resolution
    env = dict(prims)
    env["spacing.card.pad"] = env[sem_choice]
    env["button.pad.x"] = env["spacing.card.pad"] * mult + extra
    # Method 2: direct substitution
    v2 = prims[sem_choice] * mult + extra
    if abs(env["button.pad.x"] - v2) > 1e-9:
        return None
    if kind == "rem":
        root_px = rng.choice([16, 20])
        rem1 = Fraction(int(v2), root_px)
        rem2 = float(v2) / root_px
        if abs(float(rem1) - rem2) > 1e-9:
            return None
        ans = _num(rem1, 2)
        text = (f"A design token system defines primitives: `space.1={s1}px`, `space.2={s2}px`, `space.3={s3}px`, `space.4={s4}px`. "
                f"Semantic token `spacing.card.pad` aliases `{{{sem_choice}}}`. Component token `button.pad.x` equals "
                f"`{{spacing.card.pad}} * {mult}`" + (f" + `{{space.1}}`" if extra else "") +
                f". With root `1rem = {root_px}px`, what is `button.pad.x` in rem? Round to 2 decimal places.")
        parts = _parts(rng, 2, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 3, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        wrongs = [(_num(v2, 2), "Reports the value in px instead of converting to rem."),
                  (_num(Fraction(prims[sem_choice], root_px), 2), "Stops at the semantic token without applying the component formula."),
                  (_num(Fraction(int(v2), 10), 2), "Assumes 1rem = 10px instead of the stated root size."),
                  (_num(ans + 0.5, 2), "Off by one base spacing unit.")]
        return dict(text=text, answer=ans, tol=0.01, parts=parts, wrongs=wrongs, by="token env vs direct substitution",
                    solution=f"button.pad.x = {prims[sem_choice]} * {mult} + {extra} = {int(v2)} px = {int(v2)}/{root_px} = {ans} rem.")
    else:
        # Light/dark theme override resolution
        light_alpha = rng.choice([0.1, 0.15, 0.2])
        dark_alpha = rng.choice([0.25, 0.3, 0.4])
        theme = rng.choice(["light", "dark"])
        chosen_a = light_alpha if theme == "light" else dark_alpha
        # base opacity * modifier
        base_op = rng.choice([0.8, 1.0])
        res1 = round(base_op * chosen_a * 100, 1)
        res2 = _num(Fraction(str(base_op)) * Fraction(str(chosen_a)) * 100, 1)
        if abs(res1 - res2) > 1e-9:
            return None
        ans = _num(res1, 1)
        text = (f"In a token architecture, `surface.overlay.base` = {int(base_op*100)}% opacity. "
                f"The light theme sets `theme.scrim` = `{{surface.overlay.base}} * {light_alpha}`, while the dark theme overrides "
                f"`theme.scrim` = `{{surface.overlay.base}} * {dark_alpha}`. What is the resolved `theme.scrim` opacity (%) in {theme} mode?")
        parts = _parts(rng, 1, 2, 1, 1) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        other_a = dark_alpha if theme == "light" else light_alpha
        wrongs = [(_num(base_op * other_a * 100, 1), "Uses the wrong theme's override."),
                  (_num(base_op * 100, 1), "Uses the base token without applying the theme multiplier."),
                  (_num((base_op + chosen_a) * 100, 1), "Adds the multiplier instead of multiplying."),
                  (_num(ans / 2, 1), "Halves the resolved opacity.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="override lookup vs Fraction",
                    solution=f"{int(base_op*100)}% * {chosen_a} = {ans}%.")


# ---------------------------------------------------------------- 10. des_size_and_weight
def build_size_weight(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "touch_target":
        min_t = rng.choice([44, 48])
        icon = rng.choice([16, 18, 20, 24])
        # Needed uniform padding on each side: (min_t - icon) / 2
        pad1 = Fraction(min_t - icon, 2)
        pad2 = (min_t - icon) / 2.0
        if abs(float(pad1) - pad2) > 1e-9:
            return None
        ans = _num(pad1, 1)
        std = "Apple HIG (44x44 pt)" if min_t == 44 else "Material Design (48x48 dp)"
        unit = "pt" if min_t == 44 else "dp"
        text = (f"An icon button uses a {icon} x {icon} {unit} icon. To meet the {std} minimum touch target of "
                f"{min_t} x {min_t} {unit} with equal padding on all four sides, what is the minimum padding (in {unit}) "
                f"needed on each side?")
        parts = _parts(rng, 1, 1, 1, 1) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(min_t - icon, "Forgets to divide by 2 for left/right (or top/bottom) sides."),
                  (_num(Fraction(min_t + icon, 2), 1), "Adds icon size to target instead of subtracting."),
                  (min_t // 2, "Ignores the icon's own size."),
                  (_num(pad1 + 4, 1), "Adds extra margin to padding.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="Fraction padding vs reverse target check",
                    solution=f"({min_t} - {icon}) / 2 = {ans} {unit} per side.")
    else:
        # Fitts's Law Index of Difficulty: ID = log2(D/W + 1)
        ratio = rng.choice([3, 7, 15, 31])
        w = rng.choice([32, 40, 48, 64])
        d = ratio * w
        id1 = math.log2(d / w + 1)
        id2 = int(round(math.log(ratio + 1, 2)))
        if abs(id1 - id2) > 1e-9:
            return None
        ans = id2
        text = (f"Using Fitts's Law Index of Difficulty ID = log2(D / W + 1), a primary CTA button has width W = {w} px "
                f"at distance D = {d} px from the user's cursor. What is the Index of Difficulty (in bits)?")
        parts = _parts(rng, 2, 1, 2, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        wrongs = [(id2 - 1, "Forgets the +1 or subtracts 1."),
                  (id2 + 1, "Adds 1 to the log result."),
                  (ratio, "Computes D / W without taking log2."),
                  (id2 * 2, "Doubles the bit count.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="math.log2 vs integer power check",
                    solution=f"D/W + 1 = {d}/{w} + 1 = {ratio + 1}; log2({ratio + 1}) = {ans} bits.")


# ---------------------------------------------------------------- 11. des_visual_hierarchy_proximity
def build_proximity(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    k = rng.choice([2, 3])
    g_in = rng.choice([4, 6, 8, 10, 12])
    g_out_min = k * g_in
    n_groups = rng.randint(2, 4)
    n_items = rng.randint(3, 5)
    item_h = rng.choice([24, 32, 40])
    if kind == "min_height":
        h1 = n_groups * (n_items * item_h + (n_items - 1) * g_in) + (n_groups - 1) * g_out_min
        h2 = n_groups * n_items * item_h + n_groups * (n_items - 1) * g_in + (n_groups - 1) * k * g_in
        if h1 != h2:
            return None
        ans = h1
        text = (f"By the Gestalt proximity rule here, the gap between groups (G_out) must be at least {k} times the gap "
                f"between items inside a group (G_in). A sidebar has {n_groups} groups, each with {n_items} items of height "
                f"{item_h} px and intra-group gap G_in = {g_in} px. What is the minimum total height (in px) of the stack "
                f"(excluding outer container padding)?")
        parts = _parts(rng, 1, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(h1 - (n_groups - 1) * (g_out_min - g_in), "Uses G_in for inter-group gaps instead of k * G_in."),
                  (h1 + g_out_min, "Uses N_groups inter-group gaps instead of N_groups - 1."),
                  (n_groups * n_items * item_h + (n_groups * n_items - 1) * g_in, "Treats all items as one flat list."),
                  (h1 - (n_groups - 1) * g_out_min, "Omits inter-group gaps completely.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="grouped height vs expanded sum",
                    solution=f"G_out >= {k}*{g_in} = {g_out_min} px. Each group height = {n_items*item_h + (n_items-1)*g_in} px. Total = {ans} px.")
    else:
        # Max G_in given fixed total height H
        H = n_groups * (n_items * item_h + (n_items - 1) * g_in) + (n_groups - 1) * g_out_min
        denom = n_groups * (n_items - 1) + (n_groups - 1) * k
        ans1 = (H - n_groups * n_items * item_h) // denom
        if ans1 != g_in:
            return None
        text = (f"A panel of fixed height {H} px holds {n_groups} groups of {n_items} items each (each item {item_h} px tall, "
                f"no outer padding). Gestalt proximity requires inter-group gap G_out >= {k} * G_in. "
                f"What is the maximum integer intra-group gap G_in (in px) that fits?")
        parts = _parts(rng, 2, 2, 2, 2) if tier == "easy" else _parts(rng, 2, 3, 3, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 4)
        wrongs = [((H - n_groups * n_items * item_h) // (n_groups * n_items - 1), "Sets G_out = G_in instead of k * G_in."),
                  (g_in + 2, "Exceeds available height."),
                  (max(1, g_in - 2), "Leaves unused vertical slack."),
                  ((H - n_groups * n_items * item_h) // (n_groups * (n_items - 1)), "Ignores inter-group gaps.")]
        return dict(text=text, answer=g_in, parts=parts, wrongs=wrongs, by="inequality solve vs forward check",
                    solution=f"Total gaps = {denom} * G_in = {H - n_groups*n_items*item_h}, so G_in = {g_in} px.")


# ---------------------------------------------------------------- 12. des_inclusive_design
def build_inclusive(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "wcag_threshold":
        # Choose large text vs normal text and check minimum foreground luminance L1
        is_large = rng.choice([True, False])
        threshold = 3.0 if is_large else 4.5
        l_dark = rng.choice([0.02, 0.04, 0.05, 0.08, 0.10])
        # (L1 + 0.05) / (l_dark + 0.05) >= threshold => L1 >= threshold*(l_dark + 0.05) - 0.05
        l1_a = Fraction(str(threshold)) * (Fraction(str(l_dark)) + Fraction(1, 20)) - Fraction(1, 20)
        l1_b = threshold * (l_dark + 0.05) - 0.05
        if abs(float(l1_a) - l1_b) > 1e-9 or l1_b > 1.0:
            return None
        ans = _num(l1_a, 3)
        txt_desc = "20 px regular (normal text, WCAG AA threshold 4.5:1)" if not is_large else "18 pt bold (large text, WCAG AA threshold 3.0:1)"
        text = (f"A component displays {txt_desc} on a dark background with relative luminance L_bg = {l_dark}. "
                f"Using the WCAG formula (L_fg + 0.05) / (L_bg + 0.05) >= threshold, what is the minimum foreground "
                f"relative luminance L_fg required to pass AA? Round to 3 decimal places.")
        parts = _parts(rng, 2, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 4, 3)
        other_t = 4.5 if is_large else 3.0
        wrongs = [(_num(other_t * (l_dark + 0.05) - 0.05, 3), "Applies the wrong WCAG AA text-size threshold (3.0 vs 4.5)."),
                  (_num(threshold * l_dark, 3), "Omits the +0.05 luminance offset."),
                  (_num(threshold * (l_dark + 0.05), 3), "Forgets to subtract 0.05 at the end."),
                  (_num(ans + 0.05, 3), "Adds 0.05 instead of subtracting 0.05.")]
        return dict(text=text, answer=ans, tol=0.002, parts=parts, wrongs=wrongs, by="Fraction threshold vs float solve",
                    solution=f"L_fg >= {threshold} * ({l_dark} + 0.05) - 0.05 = {ans}.")
    else:
        # 200% zoom text reflow line count
        cont_w = rng.choice([320, 360, 400, 480])
        base_fs = rng.choice([14, 16])
        chars = rng.randint(60, 140)
        char_r = 0.5
        # At 200% zoom, font size doubles -> 2 * base_fs
        cpl_200 = int(cont_w // (2 * base_fs * char_r))
        lines1 = math.ceil(chars / cpl_200)
        lines2 = (chars + cpl_200 - 1) // cpl_200
        if lines1 != lines2:
            return None
        ans = lines1
        text = (f"To test WCAG 200% text resize, a {base_fs} px body paragraph of {chars} characters (average char width = 0.5 * font_size) "
                f"is zoomed to 200% inside a fixed {cont_w} px container. At 200% zoom, how many wrapped lines does the paragraph take?")
        parts = _parts(rng, 1, 2, 2, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        cpl_100 = int(cont_w // (base_fs * char_r))
        wrongs = [((chars + cpl_100 - 1) // cpl_100, "Computes lines at 100% zoom instead of 200% zoom."),
                  (chars // cpl_200, "Floors the line count instead of rounding up for the partial last line."),
                  (lines1 + 1, "Off by one line."),
                  (max(1, lines1 - 1), "Off by one line.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="math.ceil vs integer ceiling",
                    solution=f"At 200%, font size = {2*base_fs} px, char width = {base_fs} px, CPL = {cpl_200}. Lines = ceil({chars}/{cpl_200}) = {ans}.")


# ---------------------------------------------------------------- 13. des_figma_frames
def build_figma_frames(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    w0 = rng.choice([320, 360, 400, 480])
    dw = rng.choice([80, 120, 160, -40, -80])
    w1 = w0 + dw
    x0 = rng.choice([20, 32, 40, 60])
    cw0 = rng.choice([120, 160, 200])
    if x0 + cw0 > w0 - 16:
        return None
    right_margin = w0 - (x0 + cw0)
    if kind == "position":
        mode = rng.choice(["Right", "Center", "Left"])
        if mode == "Right":
            nx1 = w1 - right_margin - cw0
            nx2 = x0 + dw
        elif mode == "Center":
            # Center offset from frame center stays constant
            offset = (x0 + cw0 / 2) - w0 / 2
            nx1 = w1 / 2 + offset - cw0 / 2
            nx2 = x0 + dw / 2
        else:
            nx1 = x0
            nx2 = x0
        if abs(nx1 - nx2) > 1e-9:
            return None
        ans = _num(nx1, 1)
        text = (f"A Figma frame of width {w0} px contains a child layer at x = {x0} px with width {cw0} px. "
                f"Its horizontal constraint is set to '{mode}'. When the parent frame is resized to {w1} px, "
                f"what is the child's new x coordinate (in px)?")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(_num(x0 if mode != "Left" else x0 + dw, 1), "Applies Left constraint behavior instead of the stated constraint."),
                  (_num(x0 + dw / 2 if mode != "Center" else x0 + dw, 1), "Confuses Center and Right constraints."),
                  (_num(x0 * w1 / w0, 1), "Applies Scale constraint instead."),
                  (_num(ans + 16, 1), "Miscomputes the margin delta.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="margin preservation vs delta shift",
                    solution=f"Under '{mode}' constraint, resizing by {dw} px moves x from {x0} to {ans} px.")
    else:
        mode = rng.choice(["Left and Right", "Scale"])
        if mode == "Left and Right":
            nw1 = w1 - x0 - right_margin
            nw2 = cw0 + dw
        else:
            nw1 = Fraction(cw0 * w1, w0)
            nw2 = cw0 * (w1 / w0)
        if abs(float(nw1) - float(nw2)) > 1e-9:
            return None
        ans = _num(nw1, 1)
        text = (f"A Figma frame of width {w0} px contains a child layer at x = {x0} px with width {cw0} px. "
                f"Its horizontal constraint is set to '{mode}'. When the parent frame is resized to {w1} px, "
                f"what is the child's new width (in px)? Round to 1 decimal place.")
        parts = _parts(rng, 2, 1, 2, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(_num(cw0, 1), "Keeps width fixed instead of resizing with the frame."),
                  (_num(cw0 + dw if mode == "Scale" else Fraction(cw0 * w1, w0), 1), "Confuses 'Left and Right' with 'Scale'."),
                  (_num(cw0 + abs(dw), 1), "Uses wrong sign for the frame delta."),
                  (_num(ans + 20, 1), "Includes left margin in the child width.")]
        return dict(text=text, answer=ans, tol=0.05, parts=parts, wrongs=wrongs, by="constraint formula vs proportional check",
                    solution=f"Under '{mode}', the child's new width is {ans} px.")


# ---------------------------------------------------------------- 14. des_components_and_variants
def build_variants(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    sizes = rng.choice([2, 3, 4])
    states = rng.choice([3, 4, 5])  # e.g. Default, Hover, Focus, Disabled...
    icons = rng.choice([2, 3])      # e.g. None, Left, Right
    themes = 2 if tier != "easy" else 1
    if kind == "valid_count":
        # Rule: Disabled state cannot have Hover/Focus, or Icon=None cannot have IconSize/Position
        # State list: Default, Hover, Focus, Disabled (if 4)
        # Rule: when State == Disabled, Theme is still valid, OR when Icon == None, no IconSide (already 1 option)
        # Let's make an explicit exclusion: Disabled only exists in 1 Size (or Disabled has no Icon=Left/Right? Better: Icon has {None, Left, Right}, Loading=bool, and Disabled+Loading is invalid)
        has_loading = tier == "hard"
        if not has_loading:
            # All combinations minus (Disabled & Focus/Hover? No, each state is one value, so say: Size x State x VariantStyle where Outlined has no Disabled? Or State in {Default, Hover, Active, Disabled} and Icon in {None, Leading, Trailing}, and Disabled cannot be Trailing)
            # Enumeration:
            valid = [(s, st, ic, th) for s in range(sizes) for st in range(states) for ic in range(icons) for th in range(themes)
                     if not (st == states - 1 and ic == icons - 1)]
            formula = sizes * states * icons * themes - sizes * themes
            if len(valid) != formula:
                return None
            ans = formula
            t_txt = f", {themes} Themes" if themes > 1 else ""
            text = (f"A Button component has {sizes} Sizes, {states} States (ending with Disabled), and {icons} Icon modes "
                    f"(ending with Trailing){t_txt}. Design rules forbid combining State=Disabled with Icon=Trailing. "
                    f"How many valid variants are in the component set?")
            parts = _parts(rng, 1, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2)
            wrongs = [(sizes * states * icons * themes, "Multiplies all axes without subtracting the forbidden combination."),
                      (sizes * states * icons * themes - 1, "Subtracts only 1 variant instead of all Sizes/Themes with that combination."),
                      (sizes + states + icons + (themes if themes > 1 else 0), "Adds axis counts instead of multiplying."),
                      (formula - sizes * themes, "Subtracts the forbidden combination twice.")]
        else:
            # Hard: Loading=True cannot combine with Disabled AND cannot combine with Icon=Trailing
            valid = [(s, st, ic, th, ld) for s in range(sizes) for st in range(states) for ic in range(icons)
                     for th in range(themes) for ld in (0, 1)
                     if not (ld == 1 and (st == states - 1 or ic == icons - 1))]
            total = sizes * states * icons * themes * 2
            # Inclusion-exclusion for ld==1: invalid = sizes*themes*(states + icons - 1)
            formula = total - sizes * themes * (states + icons - 1)
            if len(valid) != formula:
                return None
            ans = formula
            text = (f"A Button component has {sizes} Sizes, {states} States (including Disabled), {icons} Icon modes "
                    f"(including Trailing), {themes} Themes, and Loading (True/False). Rules forbid Loading=True with "
                    f"State=Disabled OR Icon=Trailing. How many valid variants exist?")
            parts = _parts(rng, 3, 3, 4, 3)
            wrongs = [(total - sizes * themes * (states + icons), "Double-counts the overlap (Loading=True, Disabled, Trailing)."),
                      (total, "Multiplies all axes without applying the exclusion rules."),
                      (total - sizes * themes * 2, "Subtracts only two variants instead of full cross-products."),
                      (formula + sizes * themes, "Misapplies inclusion-exclusion.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="inclusion-exclusion vs tuple enumeration",
                    solution=f"Valid combinations after removing forbidden tuples = {ans}.")
    else:
        # Property refactor: replacing 2 boolean-like variant axes (each size 2) with component boolean properties
        extra_axes = [rng.choice([2, 3]), rng.choice([2, 3])]
        total_before = sizes * states * extra_axes[0] * extra_axes[1]
        # Convert the two 2-option axes (or one 2-option axis) to boolean properties
        b_axes = 2 if tier == "hard" else 1
        # Make sure the converted axis has 2 options
        total_before = sizes * states * 2 * (2 if b_axes == 2 else extra_axes[1])
        total_after = sizes * states * (1 if b_axes == 2 else extra_axes[1])
        saved1 = total_before - total_after
        saved2 = total_after * ((2 ** b_axes) - 1)
        if saved1 != saved2:
            return None
        ans = saved1
        text = (f"A Card component has {sizes} Sizes, {states} States, "
                + (f"2 Header options, and 2 Footer options" if b_axes == 2 else f"{extra_axes[1]} Elevations, and 2 Badge options")
                + f" as variant axes. Converting the {'2-option Header and Footer axes' if b_axes == 2 else '2-option Badge axis'} "
                f"into boolean component properties removes {'them' if b_axes == 2 else 'it'} from the variant matrix. "
                f"How many variants are eliminated?")
        parts = _parts(rng, 1, 2, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(total_after, "Reports the remaining variant count instead of variants eliminated."),
                  (total_before, "Reports the original variant count."),
                  (2 ** b_axes, "Subtracts only the axis option count instead of the multiplicative slice."),
                  (saved1 // 2, "Halves the eliminated count.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="before-minus-after vs factor expansion",
                    solution=f"Before = {total_before}, after = {total_after}; eliminated = {ans} variants.")


# ---------------------------------------------------------------- 15. des_developer_handoff
def build_handoff(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "density":
        dp = rng.choice([12, 16, 20, 24, 32, 48])
        density, scale = rng.choice([("mdpi", 1.0), ("hdpi", 1.5), ("xhdpi", 2.0), ("xxhdpi", 3.0), ("xxxhdpi", 4.0)])
        px1 = Fraction(dp) * Fraction(str(scale))
        px2 = dp * scale
        if abs(float(px1) - px2) > 1e-9:
            return None
        ans = _num(px1, 0)
        text = (f"For Android developer handoff, a spec defines an icon as {dp} x {dp} dp. Using standard density buckets "
                f"(mdpi=1x, hdpi=1.5x, xhdpi=2x, xxhdpi=3x, xxxhdpi=4x), what is the exported asset width in px for {density}?")
        parts = _parts(rng, 1, 1, 1, 1) if tier == "easy" else _parts(rng, 2, 2, 1, 2) if tier == "medium" else _parts(rng, 3, 2, 3, 2)
        wrongs = [(int(dp * 2) if scale != 2.0 else int(dp * 3), "Uses the wrong density scale factor."),
                  (int(round(dp / scale)) if scale > 1 else dp * 2, "Divides by scale factor instead of multiplying."),
                  (dp, "Leaves value in dp without scaling."),
                  (ans * 2, "Doubles the pixel dimension.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="Fraction scale vs float product",
                    solution=f"{dp} dp * {scale} ({density}) = {ans} px.")
    else:
        # CSS box-model: content-box vs border-box
        css_w = rng.choice([160, 200, 240, 300])
        pad = rng.choice([8, 12, 16, 20])
        border = rng.choice([1, 2, 4])
        mode = rng.choice(["content-box", "border-box"])
        if mode == "content-box":
            # Total rendered width
            r1 = css_w + 2 * pad + 2 * border
            r2 = css_w + 2 * (pad + border)
            ask = "total rendered width (in px)"
        else:
            # Content area width
            r1 = css_w - 2 * pad - 2 * border
            r2 = css_w - 2 * (pad + border)
            ask = "inner content width (in px)"
        if r1 != r2 or r1 <= 0:
            return None
        ans = r1
        text = (f"A button is styled with CSS `box-sizing: {mode}`, `width: {css_w}px`, `padding: {pad}px`, and `border: {border}px solid`. "
                f"What is its {ask}?")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(css_w + pad + border if mode == "content-box" else css_w - pad - border, "Adds/subtracts padding and border only once instead of both left and right."),
                  (css_w, "Assumes the CSS width equals the target width without box-model adjustment."),
                  (css_w + 2 * pad if mode == "content-box" else css_w - 2 * pad, "Ignores the border width."),
                  (css_w - 2 * pad - 2 * border if mode == "content-box" else css_w + 2 * pad + 2 * border, "Applies the opposite box-sizing rule.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="box-model sum vs grouped padding+border",
                    solution=f"In {mode}, {ask} = {ans} px.")


# ---------------------------------------------------------------- 16. des_prototyping_transitions
def build_transitions(rng, kind, _):
    tier = rng.choice(["easy", "medium", "hard"])
    if kind == "stagger":
        n_items = rng.randint(4, 9)
        dur = rng.choice([150, 200, 250, 300])
        stagger = rng.choice([30, 40, 50, 60])
        if stagger >= dur:
            return None
        t1 = dur + (n_items - 1) * stagger
        t2 = max(i * stagger + dur for i in range(n_items))
        if t1 != t2:
            return None
        ans = t1
        text = (f"A list of {n_items} cards animates in with a staggered entrance: each card's animation lasts {dur} ms, "
                f"and each subsequent card starts {stagger} ms after the previous card began. What is the total duration (in ms) "
                f"from when the first card starts until the last card finishes?")
        parts = _parts(rng, 1, 1, 2, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 2) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        wrongs = [(n_items * dur, "Multiplies N * duration as if cards ran sequentially without overlap."),
                  (dur + n_items * stagger, "Uses N staggers instead of N - 1 staggers."),
                  (n_items * (dur + stagger), "Adds duration and stagger for every card."),
                  (dur, "Ignores the stagger delay.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="closed-form stagger vs end-time simulation",
                    solution=f"Last card starts at ({n_items}-1)*{stagger} = {(n_items-1)*stagger} ms and finishes {dur} ms later -> {ans} ms.")
    else:
        # Frame budget at 60 fps or 120 fps
        fps = rng.choice([60, 120])
        n_screens = 2 if tier == "easy" else 3
        durs = [rng.choice([150, 200, 250, 300, 350]) for _ in range(n_screens)]
        total_ms = sum(durs)
        # Frames = round(total_ms * fps / 1000)
        f1 = round(total_ms * fps / 1000)
        f2 = round(total_ms / (1000 / fps))
        if f1 != f2:
            return None
        ans = f1
        text = (f"A prototype flow chains {n_screens} Smart Animate transitions with durations {durs} ms back-to-back. "
                f"At {fps} frames per second, how many total frames does the chained animation span (rounded to the nearest integer)?")
        parts = _parts(rng, 1, 1, 1, 2) if tier == "easy" else _parts(rng, 2, 2, 2, 3) if tier == "medium" else _parts(rng, 3, 3, 3, 3)
        other_fps = 120 if fps == 60 else 60
        wrongs = [(round(total_ms * other_fps / 1000), f"Uses {other_fps} fps instead of {fps} fps."),
                  (round(max(durs) * fps / 1000), "Converts only the longest transition instead of the sum."),
                  (round(total_ms / fps), "Divides ms by fps instead of multiplying seconds by fps."),
                  (f1 + 5, "Arithmetic rounding error.")]
        return dict(text=text, answer=ans, parts=parts, wrongs=wrongs, by="ms*fps/1000 vs ms/(1000/fps)",
                    solution=f"Total time = {total_ms} ms = {total_ms/1000:.2f} s; at {fps} fps -> {ans} frames.")


SKILLS = {
    "des_sus_score": (build_sus, ["single", "mean"]),
    "des_task_success_rate": (build_task_success, ["weighted", "pooled"]),
    "des_layout_and_spacing_grids": (build_grids, ["col_width", "spacing_snap"]),
    "des_responsive_layouts": (build_responsive, ["col_at_vp", "cards_fit"]),
    "des_auto_layout": (build_auto_layout, ["hug", "fill"]),
    "des_typography_readability": (build_typography, ["measure", "scale"]),
    "des_dark_mode": (build_dark_mode, ["elevation", "contrast"]),
    "des_building_palettes": (build_palettes, ["60_30_10", "tonal"]),
    "des_design_tokens": (build_tokens, ["rem", "theme"]),
    "des_size_and_weight": (build_size_weight, ["touch_target", "fitts"]),
    "des_visual_hierarchy_proximity": (build_proximity, ["min_height", "max_gin"]),
    "des_inclusive_design": (build_inclusive, ["wcag_threshold", "zoom_reflow"]),
    "des_figma_frames": (build_figma_frames, ["position", "width"]),
    "des_components_and_variants": (build_variants, ["valid_count", "bool_prop"]),
    "des_developer_handoff": (build_handoff, ["density", "box_model"]),
    "des_prototyping_transitions": (build_transitions, ["stagger", "frames"]),
}

HINTS = {
    ("des_sus_score", "single"): ("Odd SUS items use score minus one, while even items invert from five.",
                                  "For each odd item take score minus one; for each even item take five minus score. Add all ten contributions and multiply by two point five."),
    ("des_sus_score", "mean"): ("Compute each participant's SUS score using the odd-even inversion rule, then average them.",
                                "For each participant, sum (score - 1) on odd items and (5 - score) on even items, then multiply by 2.5. Average the resulting participant scores."),
    ("des_task_success_rate", "weighted"): ("Weight full completions at 1.0 and assisted completions at 0.5 over all attempts.",
                                            "Add full successes plus half of assisted successes, then divide by total task attempts (including failures) and multiply by 100."),
    ("des_task_success_rate", "pooled"): ("Pool valid successes across both cohorts and divide by total attempts.",
                                          "Subtract any completions that broke the time rule, add valid successes from both cohorts, and divide by the combined attempt count."),
    ("des_layout_and_spacing_grids", "col_width"): ("Subtract both outer margins and all gutters between columns before dividing.",
                                                    "Subtract twice the margin and (C - 1) gutters from container width, then divide by C for one column. A k-column span adds (k - 1) internal gutters."),
    ("des_layout_and_spacing_grids", "spacing_snap"): ("Snap padding to the grid multiple first, then sum top/bottom padding, cards, and gaps.",
                                                       "Round the draft padding to the nearest grid multiple, double it for top and bottom, then add all card heights and (N - 1) inter-card gaps."),
    ("des_responsive_layouts", "col_at_vp"): ("Match the viewport to its breakpoint first, capping width at the max container.",
                                              "Clamp the viewport at the max container width, look up the breakpoint's column count, margin, and gutter, then divide remaining width by columns."),
    ("des_responsive_layouts", "cards_fit"): ("Each additional card after the first needs both a card width and one gutter.",
                                              "Find the breakpoint's margin and gutter, subtract both margins from the capped container width, and count the largest k with k*min_width + (k-1)*gutter fitting."),
    ("des_auto_layout", "hug"): ("Sum fixed child widths, (N - 1) gaps, and both horizontal paddings; ignore absolute layers.",
                                 "Add left and right padding, the widths of all flow children, and (N - 1) times the item gap. Layers with Absolute Position do not contribute."),
    ("des_auto_layout", "fill"): ("Subtract paddings, fixed children, and all gaps, then split equally among Fill children.",
                                  "From the fixed frame width, subtract twice the horizontal padding, the fixed children's widths, and (total_items - 1) gaps, then divide by Fill count."),
    ("des_typography_readability", "measure"): ("Divide line width by the average character width (font size times width ratio).",
                                                "Multiply font size by the character-width ratio to get pixels per character, then divide the column width by that value."),
    ("des_typography_readability", "scale"): ("A modular type scale compounds multiplicatively at each step.",
                                              "Multiply the base body font size by the scale ratio raised to the number of steps above body."),
    ("des_dark_mode", "elevation"): ("Blend the base RGB channel toward 255 using the overlay alpha.",
                                     "Multiply the base channel by (1 - alpha) and add 255 * alpha, then round to the nearest integer."),
    ("des_dark_mode", "contrast"): ("Add 0.05 to both luminances before dividing lighter by darker.",
                                    "Compute (L_fg + 0.05) / (L_bg + 0.05) and round to two decimal places."),
    ("des_building_palettes", "60_30_10"): ("Compute total screen area in square pixels, then take the role's percentage.",
                                            "Multiply width by height to get total pixel area, then multiply by the stated percentage for that color role."),
    ("des_building_palettes", "tonal"): ("Interpolate linearly across the 850-unit span from tone 50 to tone 900.",
                                         "Compute the fraction (tone - 50) / (900 - 50) and move that fraction of the lightness range down from L_50."),
    ("des_design_tokens", "rem"): ("Resolve the alias chain to px first, then divide by the root px per rem.",
                                   "Look up the primitive value referenced by the semantic token, evaluate the component expression in px, and divide by the root font size."),
    ("des_design_tokens", "theme"): ("Pick the requested theme's override formula and multiply by the base opacity.",
                                     "Select the multiplier for the named theme (light or dark) and multiply it by the base overlay opacity."),
    ("des_size_and_weight", "touch_target"): ("Subtract the icon size from the minimum target and split across two sides.",
                                              "Take (minimum_target - icon_size) and divide by 2 to get the uniform padding required on each side."),
    ("des_size_and_weight", "fitts"): ("Compute D / W + 1 first, then take its base-2 logarithm.",
                                       "Divide distance D by target width W, add 1, and compute log2 of that sum."),
    ("des_visual_hierarchy_proximity", "min_height"): ("Use G_in inside each group and k * G_in between groups.",
                                                       "Each group has N*item_height + (N-1)*G_in; multiply by group count and add (groups - 1) * k * G_in."),
    ("des_visual_hierarchy_proximity", "max_gin"): ("Express all intra-group and inter-group gaps in terms of G_in.",
                                                    "Subtract all item heights from the fixed height, then divide by [groups*(items-1) + (groups-1)*k]."),
    ("des_inclusive_design", "wcag_threshold"): ("Solve (L_fg + 0.05) / (L_bg + 0.05) = threshold for L_fg.",
                                                 "Multiply the AA threshold (4.5 for normal, 3.0 for large text) by (L_bg + 0.05), then subtract 0.05."),
    ("des_inclusive_design", "zoom_reflow"): ("Double the font size for 200% zoom, find chars per line, and round up.",
                                              "At 200% zoom, divide container width by (2 * font_size * 0.5) to get integer chars per line, then divide character count and round up."),
    ("des_figma_frames", "position"): ("Each constraint preserves a different anchor (left edge, right edge, or center offset).",
                                       "For Left, x is unchanged; for Right, x shifts by the frame width delta; for Center, x shifts by half the frame width delta."),
    ("des_figma_frames", "width"): ("Left-and-Right preserves both margins; Scale multiplies width by the frame ratio.",
                                    "For Left and Right, add the frame width delta to child width; for Scale, multiply child width by new_frame_width / old_frame_width."),
    ("des_components_and_variants", "valid_count"): ("Multiply all axis sizes, then subtract the forbidden combinations carefully.",
                                                     "Compute the full Cartesian product, then subtract tuples violating the stated rule (using inclusion-exclusion if two rules overlap)."),
    ("des_components_and_variants", "bool_prop"): ("Converting a 2-option axis to a boolean property halves the matrix.",
                                                   "Compare the product of all axes before conversion with the product after removing the converted 2-option axis(es)."),
    ("des_developer_handoff", "density"): ("Multiply the dp dimension by the target density bucket's scale factor.",
                                           "Look up the scale multiplier for the named density bucket and multiply the dp value by that factor."),
    ("des_developer_handoff", "box_model"): ("In content-box, add 2*(padding+border); in border-box, subtract them to get content.",
                                             "Remember padding and border apply on both left and right sides: add them to width for content-box total, or subtract them for border-box content."),
    ("des_prototyping_transitions", "stagger"): ("Overlapping cards finish at (N - 1) * stagger + duration.",
                                                 "Multiply (N - 1) by the stagger delay to find when the last card starts, then add one card's duration."),
    ("des_prototyping_transitions", "frames"): ("Sum the transition durations in seconds and multiply by frames per second.",
                                                "Add all chained transition durations in ms, divide by 1000 to get seconds, and multiply by the frame rate."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
