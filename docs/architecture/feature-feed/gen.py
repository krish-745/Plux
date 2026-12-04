#!/usr/bin/env python3
"""Generate the deterministic PRD-to-API feature contract feed."""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


REPO = Path(__file__).resolve().parents[3]
REGISTER_FILES = (
    "05-requirements.md",
    "05b-requirements-p1-p2.md",
    "05c-requirements-tech.md",
    "05d-requirements-endterm.md",
)
HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD", "TRACE"}
STATUSES = {"built", "shadow", "later", "not built"}
RID_RE = re.compile(r"^R-(\d{3})$")
PRIORITY_RE = re.compile(r"\bP([0-2])\b", re.IGNORECASE)
SLICE_RE = re.compile(r"\bS(\d+)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Feature:
    rid: str
    title: str
    priority: str
    streams: str


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    tags: str = ""
    operation_id: str = ""
    schemas: str = ""

    @property
    def key(self) -> tuple[str, str]:
        return route_key(self.method, self.path)


@dataclass(frozen=True)
class Mapping:
    rid: str
    area: str = ""
    status: str = ""
    routes: tuple[str, ...] = ()
    schema: str = ""
    screens: tuple[str, ...] = ()
    owner: str = ""
    note: str = ""


@dataclass(frozen=True)
class Screen:
    screen: str
    mvp_file: str
    title: str
    calls_api: str
    rids: tuple[str, ...]


def normalized_text(value: str) -> str:
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())


def clean_cell(value: str) -> str:
    return normalized_text(value.strip())


def markdown_cell(value: Any) -> str:
    text = normalized_text(str(value))
    return text.replace("|", "\\|") or "—"


def sort_rid(rid: str) -> tuple[int, str]:
    match = RID_RE.match(rid)
    return (int(match.group(1)), rid) if match else (10**9, rid)


def sort_priority(priority: str) -> tuple[int, int, str]:
    value = priority.strip().upper()
    match = PRIORITY_RE.search(value)
    if match:
        return (0, int(match.group(1)), value)
    match = SLICE_RE.search(value)
    if match:
        return (1, int(match.group(1)), value)
    return (2, 0, value or "(unspecified)")


def route_key(method: str, path: str) -> tuple[str, str]:
    path = path.strip().split("?", 1)[0]
    if path != "/":
        path = path.rstrip("/")
    return (method.strip().upper(), path)


def split_ids(value: str, separator: str = ";") -> tuple[str, ...]:
    return tuple(sorted({part.strip() for part in value.split(separator) if part.strip()}))


def title_from_requirement(value: str) -> str:
    bold = re.search(r"\*\*(.+?)\*\*", value)
    title = bold.group(1) if bold else value
    title = re.sub(r"`([^`]*)`", r"\1", title)
    title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
    title = normalized_text(title)
    if not bold and len(title) > 90:
        title = title[:87].rstrip() + "..."
    return title


def heading_context(line: str, current_priority: str, current_slice: str) -> tuple[str, str]:
    if not re.match(r"^#{1,6}\s", line):
        return current_priority, current_slice
    p_match = PRIORITY_RE.search(line)
    s_matches = SLICE_RE.findall(line)
    if p_match:
        current_priority = f"P{p_match.group(1)}"
    if s_matches:
        current_slice = "; ".join(f"S{number}" for number in sorted(set(s_matches), key=int))
    return current_priority, current_slice


def row_priority(cells: list[str], section_priority: str, section_slice: str) -> str:
    row_text = " ".join(cells)
    p_match = PRIORITY_RE.search(row_text)
    if p_match:
        return f"P{p_match.group(1)}"
    if section_priority:
        return section_priority
    # In files without priority headings, the final column commonly carries a slice.
    tail = cells[-1] if cells else ""
    s_matches = SLICE_RE.findall(tail) or SLICE_RE.findall(row_text)
    if s_matches:
        return "; ".join(f"S{number}" for number in sorted(set(s_matches), key=int))
    return section_slice


def load_register(register_dir: Path) -> tuple[list[Feature], list[str]]:
    features: list[Feature] = []
    errors: list[str] = []
    seen: set[str] = set()
    for filename in REGISTER_FILES:
        path = register_dir / filename
        if not path.is_file():
            errors.append(f"missing register file: {path}")
            continue
        priority = ""
        section_slice = ""
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            errors.append(f"cannot read register file {path}: {exc}")
            continue
        for line_number, line in enumerate(lines, 1):
            priority, section_slice = heading_context(line, priority, section_slice)
            if not line.startswith("| R-"):
                continue
            cells = [clean_cell(part) for part in line.strip().strip("|").split("|")]
            rid = cells[0] if cells else ""
            if not RID_RE.match(rid):
                continue
            if rid in seen:
                continue
            if len(cells) < 2:
                errors.append(f"{path.name}:{line_number}: register row has no requirement text")
                continue
            seen.add(rid)
            streams = cells[5] if len(cells) > 5 else ""
            features.append(
                Feature(
                    rid=rid,
                    title=title_from_requirement(cells[1]),
                    priority=row_priority(cells, priority, section_slice),
                    streams=streams,
                )
            )
    features.sort(key=lambda feature: sort_rid(feature.rid))
    return features, errors


def read_tsv(path: Path, required: Iterable[str]) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    if not path.is_file():
        return [], [f"missing TSV input: {path}"]
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if not reader.fieldnames:
                return [], [f"{path}: missing header"]
            reader.fieldnames = [name.strip() for name in reader.fieldnames]
            missing = [name for name in required if name not in reader.fieldnames]
            if missing:
                return [], [f"{path}: missing columns: {', '.join(missing)}"]
            rows = []
            for line_number, row in enumerate(reader, 2):
                if not row or all(value is None or not value.strip() for value in row.values()):
                    continue
                rows.append({key: (value or "").strip() for key, value in row.items() if key})
            return rows, errors
    except (OSError, csv.Error) as exc:
        return [], [f"cannot read TSV {path}: {exc}"]


def load_mappings(path: Path) -> tuple[list[Mapping], list[str]]:
    rows, errors = read_tsv(path, ("rid", "area", "status", "routes", "schema", "screens", "owner", "note"))
    mappings: list[Mapping] = []
    for row in rows:
        mappings.append(
            Mapping(
                rid=row.get("rid", ""),
                area=row.get("area", ""),
                status=row.get("status", "").lower(),
                routes=split_ids(row.get("routes", "")),
                schema=row.get("schema", ""),
                screens=split_ids(row.get("screens", "")),
                owner=row.get("owner", ""),
                note=row.get("note", ""),
            )
        )
    return mappings, errors


def load_screens(path: Path) -> tuple[list[Screen], list[str]]:
    rows, errors = read_tsv(path, ("screen", "mvp_file", "title", "calls_api", "rids"))
    screens = [
        Screen(
            screen=row.get("screen", ""),
            mvp_file=row.get("mvp_file", ""),
            title=row.get("title", ""),
            calls_api=row.get("calls_api", ""),
            rids=split_ids(row.get("rids", "")),
        )
        for row in rows
    ]
    screens.sort(key=lambda screen: screen.screen)
    return screens, errors


def refs_in(value: Any) -> tuple[str, ...]:
    refs: set[str] = set()

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                refs.add(ref.rsplit("/", 1)[-1])
            for child in node.values():
                visit(child)
        elif isinstance(node, list):
            for child in node:
                visit(child)

    visit(value)
    return tuple(sorted(refs))


def operation_schemas(operation: dict[str, Any]) -> str:
    request_names: set[str] = set()
    body = operation.get("requestBody", {})
    if isinstance(body, dict):
        content = body.get("content", {})
        if isinstance(content, dict):
            for media in content.values():
                if isinstance(media, dict):
                    request_names.update(refs_in(media.get("schema", {})))
    response_names: set[str] = set()
    responses = operation.get("responses", {})
    if isinstance(responses, dict):
        response = responses.get("200", {})
        if isinstance(response, dict):
            content = response.get("content", {})
            if isinstance(content, dict):
                for media in content.values():
                    if isinstance(media, dict):
                        response_names.update(refs_in(media.get("schema", {})))
    details = []
    if request_names:
        details.append("request: " + ", ".join(sorted(request_names)))
    if response_names:
        details.append("200: " + ", ".join(sorted(response_names)))
    return "; ".join(details)


def load_routes_from_app() -> tuple[list[Route], list[str]]:
    # Always force the fake provider before importing app modules.
    os.environ["LLM_MODE"] = "fake"
    sys.path.insert(0, str(REPO))
    try:
        from prototype.api.main import app  # type: ignore[import-not-found]

        paths = app.openapi().get("paths", {})
    except Exception as exc:  # app imports can fail when optional local dependencies are absent
        return [], [f"cannot import prototype.api.main in fake mode: {type(exc).__name__}: {exc}"]
    routes: list[Route] = []
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method, operation in path_item.items():
            method = str(method).upper()
            if method not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            routes.append(
                Route(
                    method=method,
                    path=str(path),
                    tags="; ".join(sorted(str(tag) for tag in operation.get("tags", []))),
                    operation_id=str(operation.get("operationId", "")),
                    schemas=operation_schemas(operation),
                )
            )
    routes.sort(key=lambda route: route.key)
    return routes, []


def load_routes_tsv(path: Path) -> tuple[list[Route], list[str]]:
    rows, errors = read_tsv(path, ("METHOD", "PATH", "tags", "opId"))
    routes = [
        Route(
            method=row.get("METHOD", ""),
            path=row.get("PATH", ""),
            tags=row.get("tags", ""),
            operation_id=row.get("opId", ""),
        )
        for row in rows
        if row.get("METHOD") and row.get("PATH")
    ]
    routes.sort(key=lambda route: route.key)
    return routes, errors


def route_entries(value: str) -> tuple[tuple[str, str], ...]:
    parsed: set[tuple[str, str]] = set()
    for entry in value.split(";"):
        parts = entry.strip().split(None, 1)
        if len(parts) == 2:
            parsed.add(route_key(parts[0], parts[1]))
    return tuple(sorted(parsed))


def check_inputs(
    features: list[Feature], mappings: list[Mapping], screens: list[Screen], routes: list[Route],
    mapping_errors: list[str], screen_errors: list[str],
) -> list[str]:
    errors = list(mapping_errors) + list(screen_errors)
    feature_ids = {feature.rid for feature in features}
    route_keys = {route.key for route in routes}
    map_by_id: dict[str, Mapping] = {}
    for mapping in mappings:
        if mapping.rid in map_by_id:
            errors.append(f"duplicate map row: {mapping.rid}")
        else:
            map_by_id[mapping.rid] = mapping
        if mapping.rid not in feature_ids:
            errors.append(f"map row has unknown R-ID: {mapping.rid}")
        if mapping.status not in STATUSES:
            errors.append(f"{mapping.rid}: invalid status {mapping.status!r}")
        keys = route_entries("; ".join(mapping.routes))
        present = [key for key in keys if key in route_keys]
        if mapping.status in {"built", "shadow"} and not present:
            errors.append(f"{mapping.rid}: {mapping.status} row must name a route in OpenAPI")
        for key in keys:
            if key not in route_keys and mapping.status not in {"later", "not built"}:
                errors.append(
                    f"{mapping.rid}: route {key[0]} {key[1]} is not in OpenAPI; status must be later or not built"
                )
    for feature in features:
        if feature.rid not in map_by_id:
            errors.append(f"register R-ID has no map row: {feature.rid}")

    screen_ids = {screen.screen for screen in screens}
    screen_references: dict[str, set[str]] = defaultdict(set)
    for mapping in mappings:
        for screen_id in mapping.screens:
            screen_references[screen_id].add(mapping.rid)
    for screen in screens:
        for rid in screen.rids:
            if rid in map_by_id:
                screen_references[screen.screen].add(rid)
        if not screen_references[screen.screen]:
            errors.append(f"screen has no map row pointing at it: {screen.screen}")
    for mapping in mappings:
        for screen_id in mapping.screens:
            if screen_id not in screen_ids:
                errors.append(f"{mapping.rid}: unknown screen ID {screen_id}")
    return errors


def schema_for_mapping(mapping: Mapping | None, route_index: dict[tuple[str, str], Route]) -> str:
    parts: list[str] = []
    if mapping and mapping.schema:
        parts.append(f"map: {mapping.schema}")
    if mapping:
        for method, path in route_entries("; ".join(mapping.routes)):
            route = route_index.get((method, path))
            if route and route.schemas:
                parts.append(f"{method} {path}: {route.schemas}")
    return "; ".join(parts)


def feature_screens(feature: Feature, mapping: Mapping | None, screens: list[Screen]) -> tuple[str, ...]:
    screen_ids = set(mapping.screens if mapping else ())
    screen_ids.update(screen.screen for screen in screens if feature.rid in screen.rids)
    return tuple(sorted(screen_ids))


def route_label(key: tuple[str, str]) -> str:
    return f"{key[0]} {key[1]}"


def render(
    base: str, features: list[Feature], mappings: list[Mapping], screens: list[Screen], routes: list[Route]
) -> str:
    map_index = {mapping.rid: mapping for mapping in mappings if mapping.rid}
    route_index = {route.key: route for route in routes}
    features_index = {feature.rid: feature for feature in features}
    used_by_route: dict[tuple[str, str], set[str]] = defaultdict(set)
    for mapping in mappings:
        if mapping.rid not in features_index:
            continue
        for key in route_entries("; ".join(mapping.routes)):
            used_by_route[key].add(mapping.rid)

    status_counts: Counter[str] = Counter()
    priority_counts: Counter[str] = Counter()
    for feature in features:
        mapping = map_index.get(feature.rid)
        status_counts[mapping.status if mapping else "unmapped"] += 1
        priority_counts[feature.priority or "(unspecified)"] += 1

    lines = ["# Feature contract feed", "", f"Base: `{markdown_cell(base)}`", "", "## 1. Counts", "", "### By status", "", "| Status | Rows |", "| --- | ---: |"]
    status_order = ["built", "shadow", "later", "not built", "unmapped"]
    for status in status_order:
        if status_counts[status]:
            lines.append(f"| {markdown_cell(status)} | {status_counts[status]} |")
    for status in sorted(set(status_counts) - set(status_order)):
        lines.append(f"| {markdown_cell(status)} | {status_counts[status]} |")
    lines.extend(["", "### By priority", "", "| Priority | Rows |", "| --- | ---: |"])
    for priority in sorted(priority_counts, key=sort_priority):
        lines.append(f"| {markdown_cell(priority)} | {priority_counts[priority]} |")

    lines.extend([
        "", "## 2. Features", "",
        "| R-ID | Title | Priority | Area | Status | Routes | Schema | Screens | Owner |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for feature in features:
        mapping = map_index.get(feature.rid)
        status = mapping.status if mapping else "unmapped"
        routes_text = "; ".join(route_label(key) for key in route_entries("; ".join(mapping.routes))) if mapping else ""
        schema = schema_for_mapping(mapping, route_index)
        owner = mapping.owner if mapping and mapping.owner else (f"streams {feature.streams}" if feature.streams else "")
        screens_text = "; ".join(feature_screens(feature, mapping, screens))
        fields = (feature.rid, feature.title, feature.priority, mapping.area if mapping else "", status, routes_text, schema, screens_text, owner)
        lines.append("| " + " | ".join(markdown_cell(field) for field in fields) + " |")

    lines.extend([
        "", "## 3. Routes served and feature use", "",
        "| Method | Path | Request / 200 schemas | Features |",
        "| --- | --- | --- | --- |",
    ])
    for route in routes:
        users = "; ".join(sorted(used_by_route.get(route.key, ()), key=sort_rid))
        lines.append("| " + " | ".join(markdown_cell(value) for value in (route.method, route.path, route.schemas, users)) + " |")
    unused = [route for route in routes if not used_by_route.get(route.key)]
    lines.extend(["", "### Served routes with no mapped feature", ""])
    if unused:
        lines.extend(["| Method | Path |", "| --- | --- |"])
        for route in unused:
            lines.append(f"| {markdown_cell(route.method)} | {markdown_cell(route.path)} |")
    else:
        lines.append("None.")

    lines.extend([
        "", "## 4. Screens", "",
        "| Screen | Title | Calls API | Rows it maps to |",
        "| --- | --- | --- | --- |",
    ])
    for screen in screens:
        mapped_rids = set(screen.rids)
        mapped_rids.update(
            mapping.rid for mapping in mappings if screen.screen in mapping.screens and mapping.rid in features_index
        )
        rows_text = "; ".join(sorted(mapped_rids, key=sort_rid))
        lines.append("| " + " | ".join(markdown_cell(value) for value in (screen.screen, screen.title, screen.calls_api, rows_text)) + " |")

    gaps: dict[str, list[tuple[Feature, Mapping | None, tuple[tuple[str, str], ...]]]] = defaultdict(list)
    for feature in features:
        mapping = map_index.get(feature.rid)
        mapped_routes = route_entries("; ".join(mapping.routes)) if mapping else ()
        missing_routes = tuple(key for key in mapped_routes if key not in route_index)
        if mapping is None or mapping.status != "built" or missing_routes:
            owner = mapping.owner if mapping and mapping.owner else (f"streams {feature.streams}" if feature.streams else "unassigned")
            gaps[owner].append((feature, mapping, missing_routes))
    lines.extend(["", "## 5. Gaps", ""])
    if not gaps:
        lines.append("None.")
    else:
        for owner in sorted(gaps, key=lambda value: value.casefold()):
            lines.extend([
                f"### {markdown_cell(owner)}", "",
                "| R-ID | Status | Routes | Routes not in OpenAPI | Note |",
                "| --- | --- | --- | --- | --- |",
            ])
            for feature, mapping, missing_routes in sorted(gaps[owner], key=lambda item: sort_rid(item[0].rid)):
                status = mapping.status if mapping else "unmapped"
                route_text = "; ".join(route_label(key) for key in route_entries("; ".join(mapping.routes))) if mapping else ""
                missing_text = "; ".join(route_label(key) for key in missing_routes)
                note = mapping.note if mapping else ""
                lines.append("| " + " | ".join(markdown_cell(value) for value in (feature.rid, status, route_text, missing_text, note)) + " |")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="base revision label printed in the feed")
    parser.add_argument("--routes", type=Path, help="use METHOD<TAB>PATH<TAB>tags<TAB>opId instead of importing FastAPI")
    parser.add_argument("--register-dir", type=Path, default=REPO / "docs" / "prd_v2")
    parser.add_argument("--map", dest="map_file", type=Path, default=REPO / "docs" / "architecture" / "feature-feed" / "map.tsv")
    parser.add_argument("--screens", type=Path, default=REPO / "docs" / "architecture" / "feature-feed" / "screens.tsv")
    parser.add_argument("--output", type=Path, default=REPO / "docs" / "architecture" / "feature-contract-feed.md")
    parser.add_argument("--check", action="store_true", help="validate cross-file feature, route, and screen links")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    features, register_errors = load_register(args.register_dir)
    mappings, mapping_errors = load_mappings(args.map_file)
    screens, screen_errors = load_screens(args.screens)
    if args.routes:
        routes, route_errors = load_routes_tsv(args.routes)
    else:
        routes, route_errors = load_routes_from_app()
    errors = register_errors + route_errors
    if args.check:
        errors.extend(check_inputs(features, mappings, screens, routes, mapping_errors, screen_errors))
    elif mapping_errors or screen_errors:
        # Missing hand maps are valid during early setup; malformed supplied files are still surfaced.
        errors.extend(error for error in mapping_errors + screen_errors if not error.startswith("missing TSV input:"))
    if route_errors:
        print("Route loading failed:", file=sys.stderr)
        for error in route_errors:
            print(f"- {error}", file=sys.stderr)
        return 2
    if register_errors:
        print("Register loading failed:", file=sys.stderr)
        for error in register_errors:
            print(f"- {error}", file=sys.stderr)
        return 2
    content = render(args.base, features, mappings, screens, routes)
    extra = args.map_file.parent / "no-route-yet.tsv"
    if extra.exists():
        rows = [ln.split(chr(9)) for ln in extra.read_text(encoding="utf-8").splitlines()[1:] if ln.strip()]
        block = ["", "## 6. Routes that do not exist yet", "", "| Surface | R-IDs | Route | Owner | Note |", "| --- | --- | --- | --- | --- |"]
        block += ["| " + " | ".join(markdown_cell(c) for c in r[:5]) + " |" for r in rows]
        content = content.rstrip(chr(10)) + chr(10) + chr(10).join(block) + chr(10)
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8", newline="\n")
    except OSError as exc:
        print(f"cannot write output {args.output}: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("Checks failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
