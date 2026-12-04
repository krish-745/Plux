"""Build deterministic design fundamentals checks for the requested T193 bands."""

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c05"


def _item(skill, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} {band} case {number}: independent check disagrees")
    raw = 8 if band == "medium" else 12
    part = raw // 4
    answer = str(result)
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": answer,
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": answer},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (part, part, part, part), strict=True)),
        "difficulty_raw": raw,
    }


def _palette_medium():
    cases = (
        ((20, 80, 160), (240, 220, 180), 40, 152,
         "A 40%-opaque navy swatch (20, 80, 160) is composited over an opaque sand swatch (240, 220, 180) using straight sRGB channel blending, with no linear-light conversion. What is the resulting red channel?",
         "transparent foreground-over-background sRGB blend",
         "The red channel is 0.40×20 + 0.60×240 = 152.",
         "Use alpha for the foreground and one minus alpha for the background.",
         "Apply the two weights to the red channels only."),
        ((40, 120, 200), (200, 40, 80), 3, 80,
         "A palette token is the equal-channel component mix of three parts blue (40, 120, 200) and one part coral (200, 40, 80), with no gamma correction. What is the resulting red channel?",
         "weighted palette component mix",
         "The total weight is four; red is (3×40 + 1×200)/4 = 80.",
         "Mix each channel with the stated 3:1 weights.",
         "For red, add three blue-swatch red values and one coral-swatch red value, then divide by four."),
        ((210, 60, 150), (30, 180, 90), 25, 105,
         "A design system overlays a 25%-opaque magenta swatch (210, 60, 150) on a green swatch (30, 180, 90). Under straight sRGB blending, what is the resulting blue channel?",
         "alpha blend of palette swatch channel",
         "Blue is 0.25×150 + 0.75×90 = 105.",
         "The top swatch contributes one quarter of each channel.",
         "Blend 150 with the background blue value 90 using weights 0.25 and 0.75."),
    )
    for index, (front, back, alpha, expected, prompt, method, work, nudge, step) in enumerate(cases, 1):
        if index == 2:
            checked = (3 * front[0] + back[0]) // 4
        else:
            a = alpha / 100
            channel = 0 if index == 1 else 2
            checked = round(a * front[channel] + (1 - a) * back[channel])
        result = expected
        yield _item("des_building_palettes", "medium", index, prompt, result, checked, method, work, nudge, step)


def _palette_hard():
    # Cases combine two distinct layers; checks use channel-weighted integer numerators.
    cases = (
        ((30, 90, 150), (230, 210, 170), (100, 40, 20), 50, 20, 124,
         "A two-layer palette is composited in straight sRGB: first place a 50%-opaque blue (30, 90, 150) over a cream base (230, 210, 170), then place a 20%-opaque red accent (100, 40, 20) over that result. What is the final red channel?",
         "two-stage foreground alpha compositing",
         "After the first layer red is 0.50×30 + 0.50×230 = 130. The accent gives 0.20×100 + 0.80×130 = 124.",
         "Composite the blue layer first, then use that result as the accent's background.",
         "Keep the intermediate red, 130, as the background for the second blend."),
        ((15, 75, 135), (215, 195, 175), (95, 155, 35), 40, 60, 159,
         "A palette recipe first mixes one part teal (15, 75, 135) with three parts ivory (215, 195, 175). A 60%-opaque olive accent (95, 155, 35) is then composited over that mix. What is the final green channel?",
         "weighted component mix followed by alpha compositing",
         "The initial green is (75 + 3×195)/4 = 165. Overlaying 60% of 155 gives 0.60×155 + 0.40×165 = 159.",
         "Find the base mix before applying the accent opacity.",
         "Compute the initial green with a 1:3 mix, then blend 60% accent and 40% base."),
        ((25, 65, 105), (225, 205, 185), 50, 57, 140,
         "A translucent cyan swatch (25, 65, 105) is blended over a warm base (225, 205, 185). The palette must have a blue channel at most 140. What is the minimum whole-number opacity percentage for the cyan that satisfies the constraint? Use straight sRGB blending without gamma correction.",
         "channel constraint solved from an alpha blend",
         "The blue channel is 185 − 80×alpha. Requiring it to be at most 140 means alpha is at least 45/80 = 56.25%; the minimum whole-number opacity that satisfies the limit is 57%.",
         "The top blue channel is lower than the background, so increasing opacity lowers the blend.",
         "Solve 105p + 185(1−p) ≤ 140 for p, then select the minimum integer percent that satisfies it."),
    )
    for index, row in enumerate(cases, 1):
        if index == 1:
            front, back, accent, alpha, top, result, prompt, method, work, nudge, step = row
            first = (front[0] + back[0]) / 2
            checked = round((top / 100) * accent[0] + (1 - top / 100) * first)
        elif index == 2:
            front, back, accent, mix_top, overlay, result, prompt, method, work, nudge, step = row
            first_green = (front[1] + 3 * back[1]) / 4
            checked = round((overlay / 100) * accent[1] + (1 - overlay / 100) * first_green)
        else:
            front, back, alpha, result, expected_blue, prompt, method, work, nudge, step = row
            checked = next(percent for percent in range(0, 101)
                           if (percent * front[2] + (100 - percent) * back[2]) <= expected_blue * 100)
        yield _item("des_building_palettes", "hard", index, prompt, result, checked, method, work, nudge, step)


def _colour_hard():
    cases = (
        (350, 145, -95,
         "A hue wheel uses degrees modulo 360. A sample starts at hue 350°, rotates +145°, then rotates −95°. What is its final hue in degrees?",
         "modular color-wheel rotation",
         "350° + 145° − 95° = 400°; subtract one full 360° turn to get 40°.",
         "Add the rotations algebraically, then wrap into [0, 360).",
         "Reduce the total modulo 360."),
        (210, 180, -35,
         "A cool blue hue is 210°. A palette generates its complement by adding 180° and then rotates that result 35° toward red (subtract 35°). Hue wraps modulo 360°. What is the final hue?",
         "complement and hue rotation",
         "The complement is (210° + 180°) mod 360° = 30°. Rotating back 35° gives −5°, which wraps to 355°.",
         "Find the complement first, then apply the signed rotation.",
         "Wrap the result into the interval from 0° inclusive to 360° exclusive."),
        (350, 50, 85,
         "Two HSL palette colors have hues 350° and 50°. Interpolate two-thirds of the way from the first hue to the second along the increasing hue arc, then rotate the interpolated hue forward by 85°. What is the final hue in degrees modulo 360?",
         "weighted hue-arc interpolation and modular rotation",
         "The increasing arc from 350° to 50° spans 60°. Two-thirds is 40°, so interpolation gives 390° ≡ 30°. Rotating forward 85° gives 115°.",
         "Find the increasing arc length across the 0° boundary before interpolating.",
         "Move two-thirds of that arc from 350°, wrap the interpolated hue, then add 85°."),
    )
    for index, (start, first, second, prompt, method, work, nudge, step) in enumerate(cases, 1):
        if index < 3:
            result = (start + first + second) % 360
            # Independent check normalizes each operation before applying the next.
            checked = ((start + first) % 360 + second) % 360
        else:
            arc = (first - start) % 360
            interpolated = (start + (2 * arc) // 3) % 360
            result = (interpolated + second) % 360
            # Weighted endpoint average independently checks the arc interpolation.
            checked = (((start + arc) * 2 + start) // 3 + second) % 360
        yield _item("des_colour_theory", "hard", index, prompt, result, checked, method, work, nudge, step)


def _size_medium():
    cases = (
        (16, 1.25, 2, 25,
         "A type scale starts at 16 px for body text and multiplies by 1.25 at each upward step. What size is two steps above body text?",
         "type-scale step multiplication", "16×1.25×1.25 = 25 px.",
         "Apply the ratio once for each step.", "Multiply the body size by 1.25 twice."),
        (18, 1.5, 2, 8,
         "A compact type scale starts at 18 px and uses a 1.5 ratio per step. What is the size two steps below the starting style?",
         "downward type-scale traversal", "18÷1.5÷1.5 = 8 px.",
         "Moving down divides by the scale ratio.", "Divide twice by the scale ratio."),
        (16, 1.25, 1, 20,
         "A design token sets body text to 16 px. Its next type-scale step is 1.25 times larger. What size does the scale specify?",
         "type token scale lookup", "16×1.25 = 20 px.",
         "Apply the scale ratio once.", "Multiply the body size by 1.25."),
    )
    for index, (base, ratio, steps, result, prompt, method, work, nudge, step) in enumerate(cases, 1):
        checked = base * (ratio ** steps) if index == 1 else base / (ratio ** steps) if index == 2 else base * ratio
        yield _item("des_size_and_weight", "medium", index, prompt, result, checked, method, work, nudge, step)


def _size_hard():
    cases = (
        (16, 1.5, 2, 36,
         "A type system has a 16 px body token and a 1.5 ratio between adjacent steps. A heading is two steps larger. What size does the scale specify?",
         "multi-step type-scale application",
         "16×1.5² = 36 px.",
         "Count two ratio multiplications from the body token.", "Apply the scale ratio twice."),
        (16, 1.25, 3, 1,
         "A product defines a four-step typography ladder from 16 px body text, multiplying by 1.25 at every step. Each style also has a rendered weight. The ladder is body 400, step 1: 500, step 2: 600, step 3: 600, step 4: 700. How many steps fail to increase both size and weight relative to the immediately preceding step?",
         "paired size-and-weight hierarchy audit",
         "Every size step increases by 1.25. Weight fails to increase at step 3 (600 after 600), so exactly one step breaks the joint rule.",
         "Check the size and weight transition at every adjacent pair.", "A step fails when either its size or its weight does not increase."),
        (12, 1.5, 4, 1,
         "A type scale starts at 12 px and grows by 1.5 per step. A hierarchy rule requires a heading to be at least 3 times the body size and at least 600 weight; the proposed heading is two steps above body and uses weight 700. How many of these two requirements does it satisfy?",
         "type-scale hierarchy constraint evaluation",
         "Two steps give 12×1.5² = 27 px, only 2.25 times body, so the size requirement fails. Weight 700 meets the minimum 600. One requirement is satisfied.",
         "Evaluate the size ratio and weight threshold separately.", "Compute the two-step size, compare it with three times 12, then check 700 against 600."),
    )
    for index, (base, ratio, steps, result, prompt, method, work, nudge, step) in enumerate(cases, 1):
        if index == 1:
            checked = round(base * ratio ** steps)
        elif index == 2:
            weights = (400, 500, 600, 600, 700)
            sizes = [base * ratio ** n for n in range(5)]
            checked = sum(sizes[n] <= sizes[n - 1] or weights[n] <= weights[n - 1] for n in range(1, 5))
        else:
            size_ok = base * ratio ** 2 >= base * 3
            weight_ok = 700 >= 600
            checked = int(size_ok) + int(weight_ok)
        yield _item("des_size_and_weight", "hard", index, prompt, result, checked, method, work, nudge, step)


def _target_medium():
    cases = (
        (36, 32, 4, 44, 2,
         "A button's visible label occupies 36×32 px. Uniform padding adds 4 px on every side, and the target must be at least 44 px wide and 44 px high. What additional padding in pixels must be added to each side to meet both dimensions?",
         "effective hit-box dimension calculation", "The current hit box is 44×40 px. Width already meets 44; height needs 4 more pixels total, or 2 px on each vertical side. The required uniform addition is 2 px per side.",
         "Add padding on both sides of each dimension.", "Compare the current width and height with 44 px, then split any shortfall across two sides."),
        (24, 24, 8, 44, 2,
         "A 24×24 px icon has 8 px of hit-area padding on each side. The required target is 44×44 px. How many additional pixels of padding are needed on each side?",
         "icon hit-area padding requirement", "The current target is 40×40 px. It is 4 px short in each dimension, so add 2 px to every side.",
         "Include the existing padding before comparing to the target minimum.", "Find the shortfall in one dimension and divide by two sides."),
        (40, 36, 2, 44, 2,
         "A control's visible bounds are 40×36 px with 2 px padding on every side. It must reach 44×44 px. How many extra pixels of padding per side are needed?",
         "padding plus visible bounds threshold check", "The effective target is 44×40 px. Height is short by 4 px total, so another 2 px per side is needed.",
         "Compute the padded width and height first.", "Only the height is short; split its remaining four pixels between top and bottom."),
    )
    for index, (width, height, padding, minimum, result, prompt, method, work, nudge, step) in enumerate(cases, 1):
        current_w, current_h = width + 2 * padding, height + 2 * padding
        checked = max(0, (minimum - current_w + 1) // 2, (minimum - current_h + 1) // 2)
        yield _item("des_target_size", "medium", index, prompt, result, checked, method, work, nudge, step)


def _styles_medium():
    cases = (
        (16, 4, 1.5, 30,
         "A text style inherits a 16 px font size from its parent token, then applies an explicit +4 px local override. A separate line-height token is 1.5× the final font size. What is the line height in pixels?",
         "style inheritance with local override", "The local override makes the font 20 px; line height is 1.5×20 = 30 px.",
         "Apply the local override after resolving the inherited font token.", "Calculate the final font size, then multiply by the line-height ratio."),
        (8, 12, 2, 44,
         "A card style inherits 8 px horizontal spacing from a base style. A component override adds 12 px to each side; the card is placed in a container that adds a 2 px inset on each side. What is the total left-to-right horizontal spacing contributed by both sides?",
         "cascaded style spacing resolution", "One side resolves to 8+12+2 = 22 px; both sides contribute 44 px.",
         "Resolve inherited, component, and container values for one side first.", "Add the three per-side values and double the result."),
        (14, 2, 1.5, 24,
         "A heading style inherits 14 px text and a 1.5 line-height multiplier. A local style override raises text size by 2 px while preserving the multiplier. What is the resulting line height?",
         "inherited line-height multiplier after font override", "The overridden font is 16 px; its line height is 1.5×16 = 24 px.",
         "Resolve the font override before applying the inherited multiplier.", "Add 2 to the inherited font size, multiply by 1.5."),
    )
    for index, (base, delta, factor, result, prompt, method, work, nudge, step) in enumerate(cases, 1):
        checked = (base + delta) * factor if index != 2 else 2 * (base + delta + factor)
        yield _item("des_working_in_a_design_tool_styles", "medium", index, prompt, result, checked, method, work, nudge, step)


BUILDERS = {
    ("des_building_palettes", "medium"): _palette_medium,
    ("des_building_palettes", "hard"): _palette_hard,
    ("des_colour_theory", "hard"): _colour_hard,
    ("des_size_and_weight", "medium"): _size_medium,
    ("des_size_and_weight", "hard"): _size_hard,
    ("des_target_size", "medium"): _target_medium,
    ("des_working_in_a_design_tool_styles", "medium"): _styles_medium,
}


def generate(seed=0):
    # Accept seed positionally for parity with shared family generators; fixtures stay fixed.
    return sorted((item for build in BUILDERS.values() for item in build()), key=lambda item: item["id"])


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
