"""Numeric quick checks for bank v41 chunk C10."""

from decimal import Decimal

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c10"
UNITS = (
    "x_deep_learning_concepts",
    "x_design_patterns_adapter",
    "x_design_patterns_builder",
    "x_design_patterns_decorator",
    "x_design_patterns_strategy",
    "x_design_problems_uber",
    "x_design_problems_youtube",
    "x_differential_privacy",
)


def _deep_learning(data):
    input_size, hidden_size, output_size = data
    return input_size * hidden_size + hidden_size + hidden_size * output_size + output_size


def _adapter(data):
    requests, supported = data
    return sum(code in supported for code in requests)


def _builder(data):
    recipes = data
    return sum(len(recipe) for recipe in recipes)


def _decorator(data):
    base_price, discount_percent, tax_percent = data
    after_discount = base_price * (100 - discount_percent) // 100
    return after_discount + after_discount * tax_percent // 100


def _strategy(data):
    weights, per_unit, base = data
    return sum(base + weight * per_unit for weight in weights)


def _uber(data):
    trips, trips_per_driver = data
    return (trips + trips_per_driver - 1) // trips_per_driver


def _youtube(data):
    minutes, megabits_per_second = data
    return minutes * 60 * megabits_per_second // 8


def _privacy(data):
    epsilons = data
    return sum((Decimal(str(epsilon)) for epsilon in epsilons), Decimal(0))


BUILDERS = {
    "x_deep_learning_concepts": _deep_learning,
    "x_design_patterns_adapter": _adapter,
    "x_design_patterns_builder": _builder,
    "x_design_patterns_decorator": _decorator,
    "x_design_patterns_strategy": _strategy,
    "x_design_problems_uber": _uber,
    "x_design_problems_youtube": _youtube,
    "x_differential_privacy": _privacy,
}


CASES = {
    "x_deep_learning_concepts": [
        ((3, 4, 2), "A fully connected network has 3 inputs, one hidden layer of 4 units, and 2 outputs. Count all trainable weights and biases."),
        ((5, 3, 4), "A fully connected network has 5 inputs, one hidden layer of 3 units, and 4 outputs. Count all trainable weights and biases."),
        ((2, 6, 3), "A fully connected network has 2 inputs, one hidden layer of 6 units, and 3 outputs. Count all trainable weights and biases."),
    ],
    "x_design_patterns_adapter": [
        ((("old_json", "v2", "old_xml", "old_json"), {"old_json", "old_xml"}), "A client sends four payloads with format codes old_json, v2, old_xml, old_json. An adapter supports old_json and old_xml. How many payloads can it convert?"),
        ((("legacy_csv", "json", "legacy_csv", "legacy_xml", "json"), {"legacy_csv", "legacy_xml"}), "A client sends five payloads with format codes legacy_csv, json, legacy_csv, legacy_xml, json. An adapter supports legacy_csv and legacy_xml. How many payloads can it convert?"),
        ((("v1", "v1", "v3", "v2", "v1", "v3"), {"v1", "v2"}), "A client sends six payloads with format codes v1, v1, v3, v2, v1, v3. An adapter supports v1 and v2. How many payloads can it convert?"),
    ],
    "x_design_patterns_builder": [
        ((("frame", "wheels", "seat"), ("frame", "wheels", "seat", "basket")), "A builder has two product recipes: [frame, wheels, seat] and [frame, wheels, seat, basket]. If the director runs both recipes once, how many component placements are made?"),
        ((("base", "roof", "engine", "wheels"), ("base", "roof", "solar_panel"), ("base", "engine", "wheels")), "A director runs three builder recipes: [base, roof, engine, wheels], [base, roof, solar_panel], and [base, engine, wheels]. How many component placements are made in total?"),
        ((("shell", "screen", "battery"), ("shell", "screen", "battery", "keyboard"), ("shell", "screen")), "A director runs three builder recipes: [shell, screen, battery], [shell, screen, battery, keyboard], and [shell, screen]. How many component placements are made in total?"),
    ],
    "x_design_patterns_decorator": [
        ((100, 10, 5), "A decorated service charges 100 credits, then applies a 10% discount rounded down to whole credits, then 5% tax rounded down. What is the final charge?"),
        ((240, 25, 10), "A decorated service charges 240 credits, then applies a 25% discount rounded down to whole credits, then 10% tax rounded down. What is the final charge?"),
        ((175, 20, 8), "A decorated service charges 175 credits, then applies a 20% discount rounded down to whole credits, then 8% tax rounded down. What is the final charge?"),
    ],
    "x_design_patterns_strategy": [
        (((2, 4, 7), 3, 5), "A shipping strategy charges a base 5 credits plus 3 credits per kilogram. Three parcels weigh 2, 4, and 7 kg. What is the total charge?"),
        (((1, 3, 6, 8), 2, 9), "A shipping strategy charges a base 9 credits plus 2 credits per kilogram. Four parcels weigh 1, 3, 6, and 8 kg. What is the total charge?"),
        (((5, 5, 2), 4, 1), "A shipping strategy charges a base 1 credit plus 4 credits per kilogram. Three parcels weigh 5, 5, and 2 kg. What is the total charge?"),
    ],
    "x_design_problems_uber": [
        ((47, 5), "A dispatch plan needs 47 driver-trips. Each driver can complete at most 5 of them during the planning window. What is the minimum number of drivers needed?"),
        ((68, 8), "A dispatch plan needs 68 driver-trips. Each driver can complete at most 8 of them during the planning window. What is the minimum number of drivers needed?"),
        ((101, 9), "A dispatch plan needs 101 driver-trips. Each driver can complete at most 9 of them during the planning window. What is the minimum number of drivers needed?"),
    ],
    "x_design_problems_youtube": [
        ((12, 8), "A video is stored at a constant bitrate of 8 megabits per second for 12 minutes. Ignoring container overhead, how many megabytes are needed? Use 8 bits per byte."),
        ((25, 16), "A video is stored at a constant bitrate of 16 megabits per second for 25 minutes. Ignoring container overhead, how many megabytes are needed? Use 8 bits per byte."),
        ((7, 24), "A video is stored at a constant bitrate of 24 megabits per second for 7 minutes. Ignoring container overhead, how many megabytes are needed? Use 8 bits per byte."),
    ],
    "x_differential_privacy": [
        ((0.2, 0.3, 0.1), "Three differentially private queries use epsilon values 0.2, 0.3, and 0.1. Under basic sequential composition, what is the total epsilon bound? Round to 2 decimal places."),
        ((0.4, 0.15, 0.25, 0.1), "Four differentially private queries use epsilon values 0.4, 0.15, 0.25, and 0.1. Under basic sequential composition, what is the total epsilon bound? Round to 2 decimal places."),
        ((0.05, 0.05, 0.2, 0.3, 0.1), "Five differentially private queries use epsilon values 0.05, 0.05, 0.2, 0.3, and 0.1. Under basic sequential composition, what is the total epsilon bound? Round to 2 decimal places."),
    ],
}


def _independent_check(skill, data):
    if skill == "x_deep_learning_concepts":
        inputs, hidden, outputs = data
        params = [
            (f"w1_{i}_{j}", 1) for i in range(inputs) for j in range(hidden)
        ] + [(f"b1_{j}", 1) for j in range(hidden)]
        params += [(f"w2_{i}_{j}", 1) for i in range(hidden) for j in range(outputs)]
        params += [(f"b2_{j}", 1) for j in range(outputs)]
        return sum(value for _, value in params)
    if skill == "x_design_patterns_adapter":
        requests, supported = data
        return sum(1 for request in requests if request in supported)
    if skill == "x_design_patterns_builder":
        return sum(1 for recipe in data for _component in recipe)
    if skill == "x_design_patterns_decorator":
        base, discount, tax = data
        events = [base, -(base * discount // 100)]
        after_discount = sum(events)
        events.append(after_discount * tax // 100)
        return sum(events)
    if skill == "x_design_patterns_strategy":
        weights, per_unit, base = data
        parcels = [{"weight": weight} for weight in weights]
        return sum(base for _parcel in parcels) + sum(
            parcel["weight"] * per_unit for parcel in parcels
        )
    if skill == "x_design_problems_uber":
        trips, capacity = data
        assigned = 0
        drivers = 0
        while assigned < trips:
            assigned += min(capacity, trips - assigned)
            drivers += 1
        return drivers
    if skill == "x_design_problems_youtube":
        minutes, bitrate = data
        seconds = sum(1 for _ in range(minutes * 60))
        bits = sum(bitrate for _ in range(seconds))
        megabytes = 0
        while (megabytes + 1) * 8 <= bits:
            megabytes += 1
        return megabytes
    if skill == "x_differential_privacy":
        # Convert the decimal inputs to integer hundredths, compose, then restore units.
        hundredths = [round(epsilon * 100) for epsilon in data]
        total = 0
        for epsilon in hundredths:
            total += epsilon
        return Decimal(total) / Decimal(100)
    raise KeyError(skill)


def _worked_details(skill, data):
    if skill == "x_deep_learning_concepts":
        inputs, hidden, outputs = data
        work = (
            f"Input-to-hidden weights: {inputs}×{hidden}={inputs * hidden}; hidden biases: {hidden}. "
            f"Hidden-to-output weights: {hidden}×{outputs}={hidden * outputs}; output biases: {outputs}. "
            f"Total: {inputs * hidden}+{hidden}+{hidden * outputs}+{outputs}="
            f"{inputs * hidden + hidden + hidden * outputs + outputs}."
        )
        return work, "Separate the trainable weights from the biases in each layer.", "Multiply each adjacent layer-size pair for its weights, add that layer's biases, then add both layers."
    if skill == "x_design_patterns_adapter":
        requests, supported = data
        matched = [code for code in requests if code in supported]
        return (
            f"The supported request codes are {matched}; there are {len(matched)} such requests among {len(requests)}. "
            f"Thus {len(matched)} payloads can be converted.",
            f"Compare each of the {len(requests)} request codes with the adapter's supported-code set.",
            f"The supported set is {sorted(supported)}; count every matching request, including repeated codes."
        )
    if skill == "x_design_patterns_builder":
        counts = [len(recipe) for recipe in data]
        additions = " + ".join(map(str, counts))
        return (
            f"The recipes make {additions} component placements, so {additions} = {sum(counts)} placements total.",
            f"Count the listed components in each of the {len(data)} recipes separately.",
            f"Add the recipe counts {counts}; repeated components still count each time they are placed."
        )
    if skill == "x_design_patterns_decorator":
        base, discount, tax = data
        discount_amount = base * discount // 100
        subtotal = base - discount_amount
        tax_amount = subtotal * tax // 100
        return (
            f"Discount: {base}×{discount}/100={discount_amount}; subtotal: {base}-{discount_amount}={subtotal}. "
            f"Tax: {subtotal}×{tax}/100={tax_amount}; final charge: {subtotal}+{tax_amount}={subtotal + tax_amount}.",
            f"Apply the {discount}% discount to the {base}-credit base before calculating tax.",
            f"Round the discount down to whole credits, subtract it, then calculate {tax}% tax on that subtotal and round down."
        )
    if skill == "x_design_patterns_strategy":
        weights, per_unit, base = data
        charges = [base + weight * per_unit for weight in weights]
        terms = " + ".join(f"({base}+{weight}×{per_unit})={charge}" for weight, charge in zip(weights, charges, strict=True))
        return (
            f"Each parcel is charged its base plus weight rate: {terms}. Total: {' + '.join(map(str, charges))}={sum(charges)}.",
            f"Use the selected strategy's {base}-credit base and {per_unit}-credit per-kilogram rate for every parcel.",
            f"Calculate {base}+weight×{per_unit} separately for weights {list(weights)}, then add the parcel charges."
        )
    if skill == "x_design_problems_uber":
        trips, capacity = data
        full, remainder = divmod(trips, capacity)
        drivers = full + bool(remainder)
        extra = f" {remainder} trips remain, requiring one more driver." if remainder else " No trips remain after the full groups."
        return (
            f"Divide {trips} driver-trips into groups of at most {capacity}: {trips}={full}×{capacity}+{remainder}. "
            f"That is {full} full groups.{extra} Minimum drivers: {drivers}.",
            f"Divide {trips} trips by the {capacity}-trip limit per driver.",
            "Count each full group as one driver; if any trips remain, add one driver for that partial group."
        )
    if skill == "x_design_problems_youtube":
        minutes, bitrate = data
        seconds = minutes * 60
        megabits = seconds * bitrate
        megabytes = megabits // 8
        return (
            f"Duration: {minutes}×60={seconds} seconds. Data: {seconds}×{bitrate}={megabits} megabits. "
            f"Convert bits to bytes: {megabits}/8={megabytes} megabytes.",
            f"Convert {minutes} minutes to seconds before multiplying by the bitrate.",
            ("Multiply the duration in seconds by the bitrate, then convert megabits to megabytes."
             if seconds == megabytes else
             f"Multiply {seconds} seconds by {bitrate} megabits per second, then divide by 8 bits per byte.")
        )
    if skill == "x_differential_privacy":
        epsilons = [Decimal(str(epsilon)) for epsilon in data]
        expression = " + ".join(f"{epsilon:.2f}" for epsilon in epsilons)
        total = sum(epsilons, Decimal(0))
        return (
            f"Basic sequential composition adds the query budgets: {expression} = {total:.2f} total epsilon.",
            f"Under basic sequential composition, combine all {len(epsilons)} query epsilon values.",
            f"Add {expression} and report the sum to two decimal places."
        )
    raise KeyError(skill)


def generate():
    items = []
    for skill in UNITS:
        for index, (data, prompt) in enumerate(CASES[skill], start=1):
            answer = BUILDERS[skill](data)
            checked = _independent_check(skill, data)
            if answer != checked:
                raise AssertionError(f"{skill} case {index}: {answer} != {checked}")
            is_decimal = isinstance(answer, Decimal)
            answer_text = f"{answer:.2f}" if is_decimal else str(answer)
            work, nudge, step = _worked_details(skill, data)
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": prompt,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": "independent enumeration/simulation",
                "key_receipt": {"method": "independent enumeration/simulation", "value": answer_text},
                "solution": f"{work} The answer is {answer_text}.",
                "hint": {
                    "nudge": nudge,
                    "step": step,
                },
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
                "difficulty_raw": 6,
                "format": "numeric",
                "answer": answer_text,
                "answer_value": float(answer),
                "tolerance": 0.005 if is_decimal else 0,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
