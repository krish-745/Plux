"""Count external archive files through the graph, text index and product."""

import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import PurePosixPath
from unicodedata import normalize
from zipfile import ZipFile

from evals.source_coverage import csv_member, populated, read_json


STAGES = ("in_zip", "held", "linked", "text_indexed", "served")
PROVENANCES = ("internal", "external_by_skill", "external_by_search")


def licence_status(row):
    licence = row.get("licence_id")
    if not populated(licence) or licence.strip().lower() in {"unknown", "missing", "unlicensed", "none", "n/a"}:
        return "missing"
    return row.get("status") or "recorded"


def member_name(name):
    # The newer ZIPs include UTF-8 names with the ZIP language flag unset.
    try:
        name = name.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return normalize("NFC", name)


def archive_files(path, *, scope="external", hash_index=None):
    """Count physical payload placements, including duplicate bytes at different paths."""
    with ZipFile(path) as archive:
        manifests = [m for m in archive.namelist() if m.endswith("/_index/manifest.csv")]
        if scope == "first_external":
            manifests = [m for m in manifests if "Structured Raw Data(External)/" in m]
        if len(manifests) != 1:
            raise ValueError(f"{path.name}: expected one {scope} manifest, found {len(manifests)}")
        manifest = manifests[0]
        prefix = manifest.removesuffix("_index/manifest.csv")
        manifest_only = scope != "first_external"
        if manifest_only:
            section = "Internal" if scope == "internal" else "External"
            nested_prefix = f"{prefix}Structured Raw Data({section})/"
            if any(name.startswith(nested_prefix) for name in archive.namelist()):
                prefix = nested_prefix
        rows = {}
        for row in csv_member(archive, manifest):
            member = normalize("NFC", prefix + row["dest_path"])
            if member in rows and rows[member]["sha256"] != row["sha256"]:
                raise ValueError(f"{path.name}: conflicting SHA-256 for a manifest path")
            rows[member] = row

        indexed = {}
        if hash_index is not None:
            with hash_index.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if row["archive"] == path.name:
                        indexed[member_name(row["archive_path"])] = row["sha256"]

        files = {}
        manifest_members = set()
        hash_disagreements = 0
        for info in archive.infolist():
            member = member_name(info.filename)
            if info.is_dir() or not member.startswith(prefix):
                continue
            parts = PurePosixPath(member.removeprefix(prefix)).parts
            row = rows.get(member, {})
            if row:
                manifest_members.add(member)
            if manifest_only:
                if not row:
                    continue
            elif any(x == "__MACOSX" or x.startswith((".", "_index", "_Licences")) for x in parts):
                continue
            digest = indexed.get(member) or row.get("sha256")
            licence = licence_status(row) if scope != "internal" else "not_in_manifest"
            if digest and row.get("sha256") and digest != row["sha256"]:
                # Prefer the streamed digest. The manifest licence may describe different bytes.
                hash_disagreements += 1
                licence = "hash_disagreement"
            meta = (parts[0] if len(parts) > 1 else "(root)", digest, licence)
            if member in files and files[member] != meta:
                raise ValueError(f"{path.name}: duplicate member with conflicting metadata")
            files[member] = meta

    identity = json.dumps(sorted(files.items()), ensure_ascii=False, separators=(",", ":")).encode()
    return {
        "archive": path.name, "scope": scope, "manifest": manifest,
        "selection": "manifest_payload" if manifest_only else "external_payload",
        "inventory_sha256": hashlib.sha256(identity).hexdigest(), "files": files,
        "manifest_paths_missing_from_zip": len(rows.keys() - manifest_members),
        "manifest_hash_disagreements": hash_disagreements,
    }


def load_graphs(root, ref=None):
    """Read held sources and positive skill edges from a pinned Git tree or fixture."""
    kg = root / "kg"
    if ref:
        names = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", ref, "--", "kg"], cwd=root, text=True,
        ).splitlines()
        paths = [PurePosixPath(name) for name in names]
        graph_names = {p.parts[1] for p in paths if len(p.parts) == 3
                       and p.name in {"sources.json", "goals.json", "keys.json"}}
    else:
        paths = [p.relative_to(root) for p in kg.glob("*/ext/**/*.json")]
        graph_names = {p.name for p in kg.iterdir() if p.is_dir()}
    graphs = {name: {"sources": {}, "linked": set()} for name in sorted(graph_names)}
    for path in sorted(paths):
        if path.match("kg/*/ext/sources.json"):
            is_source = True
        elif path.match("kg/*/ext/resources/*.json"):
            is_source = False
        else:
            continue
        data = json.loads(subprocess.check_output(
            ["git", "show", f"{ref}:{path}"], cwd=root,
        )) if ref else read_json(root / path)
        graph = graphs.setdefault(path.parts[1], {"sources": {}, "linked": set()})
        if is_source:
            graph["sources"].update((row["id"], row) for row in data)
        else:
            graph["linked"].update(
                row["from_source"] for row in data["resources"]
                if row.get("from_source") and any(c.get("skill") and c.get("w", 0) > 0 for c in row.get("covers", ()))
            )
    return graphs


def passage_ids(directory):
    """Use ext_chunk evidence from an index export or a product response capture."""
    if directory is None:
        return set()
    paths = sorted(directory.glob("*.jsonl"))
    if not paths:
        raise ValueError("Passage evidence directory contains no JSONL files")
    ids = set()
    for path in paths:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row["kind"] == "ext_chunk" and row["provenance"] == "external" and populated(row.get("text")):
                    ids.add((row["graph"], row["source_id"]))
    return ids


def measure(archives, graphs, indexed=(), served=()):
    if len({a["archive"] for a in archives}) != len(archives):
        raise ValueError("Archive basenames must be unique within a coverage run")
    digest_matches = defaultdict(list)
    for graph, data in graphs.items():
        for source_id, row in data["sources"].items():
            if populated(row.get("sha256")):
                digest_matches[row["sha256"]].append((graph, source_id, row))

    rows, summaries = [], []
    graph_matches = defaultdict(set)
    for archive in archives:
        name = archive["archive"]
        buckets = defaultdict(list, {None: []})
        for path, (folder, digest, archive_licence) in archive["files"].items():
            per_graph = defaultdict(list)
            for graph, source_id, row in digest_matches.get(digest, ()):
                if row.get("archive") and row["archive"] != name:
                    continue
                if row.get("archive_path") and member_name(row["archive_path"]) != path:
                    continue
                graph_matches[graph].add(source_id)
                key = (graph, source_id)
                linked = source_id in graphs[graph]["linked"]
                licence = licence_status(row)
                text_indexed = linked and licence in {"ship", "ship_nc"} and key in indexed
                product_served = text_indexed and key in served
                per_graph[graph].append((sum((True, linked, text_indexed, product_served)), licence))
            entry = (per_graph, archive_licence, path.lower().endswith(".pdf"))
            buckets[None].append(entry)
            buckets[folder].append(entry)
        for graph in (None, *sorted(graphs)):
            for folder, entries in sorted(buckets.items(), key=lambda pair: pair[0] or ""):
                stages, pdf_stages, licences, archive_licences = Counter(), Counter(), Counter(), Counter()
                for per_graph, archive_licence, is_pdf in entries:
                    matches = (per_graph.get(graph, ()) if graph is not None
                               else [match for group in per_graph.values() for match in group])
                    highest = max((stage for stage, _ in matches), default=0)
                    stages.update(STAGES[:highest + 1])
                    if is_pdf:
                        pdf_stages.update(STAGES[:highest + 1])
                    archive_licences[archive_licence] += 1
                    if matches:
                        categories = {licence for _, licence in matches}
                        category = "missing" if "missing" in categories else (
                            next(iter(categories)) if len(categories) == 1 else "mixed"
                        )
                        licences[category] += 1
                rows.append({
                    "archive": name, "graph": graph, "folder": folder,
                    **dict.fromkeys(STAGES, 0), **stages, "held_licences": dict(licences),
                    "archive_licences": dict(archive_licences),
                    "pdf_funnel": {**dict.fromkeys(STAGES, 0), **pdf_stages},
                })
        summaries.append({
            **{key: value for key, value in archive.items() if key != "files"},
            "files_with_sha256": sum(bool(meta[1]) for meta in archive["files"].values()),
            "distinct_sha256": len({meta[1] for meta in archive["files"].values() if meta[1]}),
            "pdfs": sum(path.lower().endswith(".pdf") for path in archive["files"]),
        })

    inventory = {}
    for graph, data in sorted(graphs.items()):
        licences = Counter(map(licence_status, data["sources"].values()))
        inventory[graph] = {
            "held_sources": len(data["sources"]), "linked_sources": len(data["sources"].keys() & data["linked"]),
            "archive_matched_sources": len(graph_matches[graph]), "licences": dict(licences),
            "missing_licence_count": licences["missing"],
        }
    return {"schema_version": 1, "archives": summaries, "graphs": inventory, "rows": rows}


def exit_status(report):
    return int(any(row["missing_licence_count"] for row in report["graphs"].values()))


def teaching_links(root, ref, graphs):
    """Return explicit T216 teaching links, with missing graph exports left unknown."""
    links = {}
    for name in graphs:
        result = subprocess.run(
            ["git", "show", f"{ref}:kg/{name}/teaching_sources.jsonl"],
            cwd=root, capture_output=True, text=True,
        )
        if result.returncode == 0:
            links[name] = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        elif "does not exist in" not in result.stderr:
            raise ValueError(f"Could not read the teaching link export for {name}: {result.stderr.strip()}")
    return links


def teaching_coverage(graphs, links):
    rows = []
    for graph, data in sorted(graphs.items()):
        eligible = defaultdict(set)
        for item, question in data["questions"].items():
            if question["eligible"]:
                eligible[question["item_source"]].add(item)
        provenance = defaultdict(set)
        for row in links.get(graph, ()):
            if row["role"] == "teach" and row["provenance"] in PROVENANCES and row.get("review_state") != "rejected":
                provenance[row["provenance"]].add(row["item_id"])
        any_provenance = set().union(*provenance.values())
        for source, ids in sorted(eligible.items()):
            counts = with_source = None
            if graph in links:
                counts = {key: len(ids & provenance[key]) for key in PROVENANCES}
                with_source = len(ids & any_provenance)
            rows.append({"graph": graph, "item_source": source, "total": len(ids),
                         "with_teaching_source": with_source, "by_provenance": counts})
    return rows


def markdown(report):
    lines = [
        "", "## External coverage (PS §6, KG-02 / T210)", "",
        f"Licence gate: **{'FAIL' if exit_status(report) else 'PASS'}**.",
        "Each graph uses the full archive denominator. All-graph rows count each archive path once.",
        "Indexed and served counts require explicit T212 index and product-response evidence, respectively.",
        "", "| Graph | Held registry rows | Skill-linked rows | Matched registry rows | Missing licence | Licence split |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for graph, row in report["graphs"].items():
        split = ", ".join(f"{key} {n}" for key, n in sorted(row["licences"].items())) or "—"
        lines.append(
            f"| {graph} | {row['held_sources']} | {row['linked_sources']} | {row['archive_matched_sources']} |"
            f" {row['missing_licence_count']} | {split} |"
        )
    lines.extend(["", "| Archive | Graph | Folder | In zip | Held | Linked | Text indexed | Served | Held licence split | Archive licence split |",
                  "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |"])
    for row in report["rows"]:
        counts = " | ".join(str(row[stage]) for stage in STAGES)
        licences = ", ".join(f"{key} {n}" for key, n in sorted(row["held_licences"].items())) or "—"
        archive_licences = ", ".join(f"{key} {n}" for key, n in sorted(row["archive_licences"].items())) or "—"
        lines.append(
            f"| {row['archive']} | {row['graph'] or 'all'} | {row['folder'] or 'all'} |"
            f" {counts} | {licences} | {archive_licences} |"
        )
    lines.extend(["", "### Teaching sources on eligible bank questions (T216)", "",
                  "Provenance columns can overlap. Unknown means the graph has no T216 export.", "",
                  "| Graph | Item source | With teaching source | Internal | External by skill | External by search |",
                  "| --- | --- | ---: | ---: | ---: | ---: |"])
    for row in report.get("teaching_sources", ()):
        total = row["total"]
        counts = row["by_provenance"]
        shares = " | ".join(f"{counts[key]}/{total}" if counts is not None else "unknown" for key in PROVENANCES)
        with_source = row["with_teaching_source"] if counts is not None else "unknown"
        lines.append(f"| {row['graph']} | {row['item_source']} | {with_source}/{total} | {shares} |")
    return lines
