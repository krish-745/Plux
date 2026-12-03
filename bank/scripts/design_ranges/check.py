"""Deterministic checks for the Canvas export. Run with --help for CLI usage."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator, validators

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "schema.json").read_text(encoding="utf-8"))
JSON_NUMBER = Draft202012Validator.TYPE_CHECKER
FINITE_NUMBER = JSON_NUMBER.redefine(
    "number",
    lambda checker, value: JSON_NUMBER.is_type(value, "number") and (
        not isinstance(value, float) or math.isfinite(value)
    ),
)
VALIDATOR = validators.extend(Draft202012Validator, type_checker=FINITE_NUMBER)(SCHEMA)
WCAG = "https://www.w3.org/TR/WCAG22/"
POLICY = "bank/scripts/design_ranges/README.md#ranges"
STATES = ("default", "hover", "disabled", "error")
RULES = {
    "contrast": ("body ≥4.5:1, large ≥3:1", WCAG + "#contrast-minimum"),
    "target_size": ("width and height ≥24 CSS px", WCAG + "#target-size-minimum"),
    "spacing": ("distance from a multiple of 4 CSS px ≤1 CSS px", POLICY),
    "line_length": ("45–90 characters per body line", POLICY),
    "line_height": ("1.3–1.6 × font size", POLICY),
    "type_scale": ("1–5 sizes, adjacent ratio ≥1.2×", POLICY),
    "palette": ("0 undeclared paint references", POLICY),
    "alignment": ("≤3 left-edge groups per surface, within 2 CSS px of group start", POLICY),
}
REUSE_RULES = {
    "component": ("≥1 button or input definition", POLICY),
    "variants": ("default, hover, disabled and error present", POLICY),
    "variant_structure": ("same ordered layers and properties except paint, 4 distinct paint states", POLICY),
    "instance_screens": ("≥3 distinct frames reference the same definition", POLICY),
    "variant_ranges": ("all variants, including the 4 required states, pass all applicable ranges", POLICY),
}


def check_result(passed, measured, spec):
    allowed, source = spec
    return {"passed": passed, "measured": measured, "range": allowed, "source": source}


def observation(path, value, passed):
    return {"path": path, "value": value, "passed": passed}


def relative_luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))


def text_contrast(layer, surface, tokens, path):
    large = layer["size"] >= 24 or (layer["weight"] >= 700 and layer["size"] >= 56 / 3)
    minimum = 3 if large else 4.5
    foreground = tokens.get(layer["color"])
    background = tokens.get(layer.get("fill", surface["fill"]))
    ratio = None
    if foreground is not None and background is not None:
        dark, light = sorted(map(relative_luminance, (foreground, background)))
        ratio = (light + 0.05) / (dark + 0.05)
    return observation(path, {"ratio": ratio, "minimum": minimum}, ratio is not None and ratio >= minimum)


def target_size(layer, path):
    width, height = layer["width"], layer["height"]
    return observation(path, {"width": width, "height": height}, min(width, height) >= 24)


def paints(node, path):
    for key in ("fill", "color"):
        if key in node:
            yield f"{path}/{key}", node[key]


def off_grid(value):
    remainder = value % 4
    return min(remainder, 4 - remainder)


def left_edge_groups(layers):
    starts = []
    for edge in sorted(layer["x"] for layer in layers):
        if not starts or edge - starts[-1] > 2:
            starts.append(edge)
    return starts


def surface_checks(surface, tokens, path, component=None):
    measured = {name: [] for name in RULES}
    layers = surface["layers"]
    color_uses = list(paints(surface, path))
    positions = [(f"{path}/spacing/{i}", value) for i, value in enumerate(surface["spacing"])]
    sizes = set()
    if component is not None:
        measured["target_size"].append(target_size(component, path))
    for i, layer in enumerate(layers):
        at = f"{path}/layers/{i}"
        positions.extend((f"{at}/{axis}", layer[axis]) for axis in ("x", "y"))
        color_uses.extend(paints(layer, at))
        if layer["kind"] == "target":
            measured["target_size"].append(target_size(layer, at))
        if layer["kind"] != "text":
            continue
        sizes.add(layer["size"])
        measured["contrast"].append(text_contrast(layer, surface, tokens, at))
        height = layer["line_height"]
        measured["line_height"].append(observation(at, height, 1.3 <= height <= 1.6))
        if layer["role"] == "body":
            for number, line in enumerate(layer["text"].splitlines(), start=1):
                length = len(line.strip())
                measured["line_length"].append(observation(f"{at}/text#line-{number}", length, 45 <= length <= 90))
    for at, value in positions:
        error = off_grid(value)
        measured["spacing"].append(observation(at, {"px": value, "error": error}, error <= 1))
    for at, token in color_uses:
        measured["palette"].append(observation(at, {"token": token}, token in tokens))
    starts = left_edge_groups(layers)
    measured["alignment"].append(observation(path, {"count": len(starts), "starts": starts}, len(starts) <= 3))
    return measured, sizes


def type_scale(sizes, path):
    ordered = sorted(sizes)
    ratios = [right / left for left, right in zip(ordered, ordered[1:])]
    return observation(
        path, {"sizes": ordered, "ratios": ratios},
        1 <= len(ordered) <= 5 and all(ratio >= 1.2 for ratio in ratios),
    )


def document_errors(document):
    errors = [
        {"path": error.json_path, "message": error.message}
        for error in VALIDATOR.iter_errors(document)
    ]
    if errors:
        return errors
    components = {component["id"]: component for component in document["components"]}
    groups = [
        ("/frames", document["frames"]),
        ("/components", document["components"]),
    ]
    for i, frame in enumerate(document["frames"]):
        path = f"/frames/{i}/layers"
        groups.append((path, frame["layers"]))
        for j, layer in enumerate(frame["layers"]):
            if layer["kind"] == "instance":
                component = components.get(layer["component_ref"])
                if component is None or layer["variant"] not in component["variants"]:
                    errors.append({"path": f"{path}/{j}", "message": "Unresolved component or variant reference"})
    for i, component in enumerate(document["components"]):
        for name, variant in component["variants"].items():
            groups.append((f"/components/{i}/variants/{name}/layers", variant["layers"]))
    for path, nodes in groups:
        duplicates = sorted(key for key, count in Counter(node["id"] for node in nodes).items() if count > 1)
        if duplicates:
            errors.append({"path": path, "message": f"Duplicate IDs: {duplicates}"})
    return errors


def structure(variant):
    layers = [{key: value for key, value in layer.items() if key not in {"color", "fill"}} for layer in variant["layers"]]
    return variant["spacing"], layers


def paint_signature(variant, tokens):
    # Compare rendered colors so two token names for the same RGB do not count twice.
    colors = [tokens.get(variant["fill"], "").lower()]
    for layer in variant["layers"]:
        fill = layer.get("fill", variant["fill"])
        colors.append(tokens.get(fill, "").lower())
        if layer["kind"] == "text":
            colors.append(tokens.get(layer["color"], "").lower())
    return tuple(colors)


def reuse_checks(document, variants_by_component):
    candidates = []
    tokens = document["tokens"]
    for component in document["components"]:
        component_id = component["id"]
        variants = component["variants"]
        present = [state for state in STATES if state in variants]
        complete = present == list(STATES)
        same = complete and all(structure(variant) == structure(variants["default"]) for variant in variants.values())
        distinct = len({paint_signature(variants[state], tokens) for state in present})
        screens = [
            frame["id"] for frame in document["frames"]
            if any(layer.get("component_ref") == component_id for layer in frame["layers"])
        ]
        faults = variants_by_component[component_id]
        failed = {state: failures for state, failures in faults.items() if failures}
        results = {
            "component": (True, component_id),
            "variants": (complete, present),
            "variant_structure": (
                same and distinct == len(STATES),
                {"same_non_paint_properties": same, "distinct_paints": distinct},
            ),
            "instance_screens": (len(screens) >= 3, {"count": len(screens), "frames": screens}),
            "variant_ranges": (complete and not failed, {"evaluated": sorted(faults), "failures": failed}),
        }
        candidates.append((component_id, results))
    if not candidates:
        return {name: check_result(False, None, spec) for name, spec in REUSE_RULES.items()}
    # Each result must come from the same component.
    _, best = min(candidates, key=lambda candidate: (
        -sum(passed for passed, _ in candidate[1].values()), candidate[0],
    ))
    return {name: check_result(*best[name], spec) for name, spec in REUSE_RULES.items()}


def evaluate(document, *, required=None, reusable=False, require_body=False):
    """Evaluate one export. Unscorable exports and empty screens receive zero."""
    required = tuple(RULES if required is None else required)
    requested = (*required, *REUSE_RULES) if reusable else required
    specs = RULES | REUSE_RULES
    if not requested or len(set(requested)) != len(requested) or set(required) - RULES.keys():
        raise ValueError("Select unique, known range checks")
    errors = document_errors(document)
    if not errors and not any(frame["layers"] for frame in document["frames"]):
        errors = [{"path": "/frames", "message": "Add visible layers to at least one screen"}]
    if errors:
        return {
            "score": 0, "passed": False, "errors": errors,
            "checks": {name: check_result(False, None, specs[name]) for name in requested},
        }

    all_samples = {name: [] for name in RULES}
    all_sizes = set()
    variant_faults = {}
    tokens = document["tokens"]
    for i, frame in enumerate(document["frames"]):
        samples, sizes = surface_checks(frame, tokens, f"/frames/{i}")
        for name, rows in samples.items():
            all_samples[name].extend(rows)
        all_sizes.update(sizes)
    for i, component in enumerate(document["components"]):
        faults = variant_faults[component["id"]] = {}
        for state, variant in component["variants"].items():
            path = f"/components/{i}/variants/{state}"
            samples, sizes = surface_checks(variant, tokens, path, component)
            samples["type_scale"].append(type_scale(sizes, path))
            faults[state] = [
                name for name, rows in samples.items()
                if any(not row["passed"] for row in rows) or (name == "contrast" and not rows)
            ]
            for name, rows in samples.items():
                if name != "type_scale":
                    all_samples[name].extend(rows)
            all_sizes.update(sizes)
    all_samples["type_scale"].append(type_scale(all_sizes, "/"))

    has_samples = {"contrast", "target_size", "line_height"}
    if require_body:
        has_samples.add("line_length")
    checks = {
        name: check_result(
            (bool(all_samples[name]) or name not in has_samples) and all(row["passed"] for row in all_samples[name]),
            all_samples[name], RULES[name],
        )
        for name in required
    }
    if reusable:
        checks.update(reuse_checks(document, variant_faults))
    passed = sum(result["passed"] for result in checks.values())
    return {"score": 100 * passed // len(checks), "passed": passed == len(checks), "errors": [], "checks": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("--task", help="task ID from tasks.json")
    args = parser.parse_args()
    settings = {}
    if args.task:
        tasks = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
        task = next((item for item in tasks if item["id"] == args.task), None)
        if task is None:
            parser.error(f"Unknown task: {args.task}")
        settings = {
            "required": task["checks"],
            "reusable": task.get("reusable", False),
            "require_body": task.get("require_body", False),
        }
    try:
        document = json.loads(args.design.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    result = evaluate(document, **settings)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
