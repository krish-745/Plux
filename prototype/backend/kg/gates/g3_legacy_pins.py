"""Rebuild the legacy G3 pins from the packages that first recorded each receipt."""

import json
import subprocess
from pathlib import Path

from kg.gates.keygates import prompt_fingerprint

ROOT = Path(__file__).resolve().parents[2]
RECEIPT_RELEASES = (
    "53f36c25", "9b3897a5", "b8b78721", "4a0bf6b1", "c6d385c5", "a8fd8f17", "1c5d6f27",
)


def show(commit, path, optional=False):
    result = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True, check=not optional)
    return json.loads(result.stdout) if result.returncode == 0 else {}


def pins():
    graphs = sorted(path.name for path in (ROOT / "seed_data" / "kg").iterdir() if path.is_dir())
    commits = [subprocess.check_output(["git", "rev-parse", ref], cwd=ROOT, text=True).strip()
               for ref in RECEIPT_RELEASES]
    pinned = {}
    for graph in graphs:
        graph_pins = {}
        latest = ROOT / "kg" / graph / "keys.json"
        latest_receipts = json.loads(latest.read_text(encoding="utf-8")) if latest.is_file() else {}
        expected = {item_id for item_id, row in latest_receipts.items() if "prompt_sha256" not in row}
        if not expected:
            continue
        for commit in commits:
            receipts = show(commit, f"kg/{graph}/keys.json", optional=True)
            new = (expected & receipts.keys()) - graph_pins.keys()
            if not new:
                continue
            seed = f"seed_data/kg/{graph}"
            questions = {row["id"]: row for row in show(commit, f"{seed}/kg_questions.json")}
            answers = {row["question_id"]: row for row in show(commit, f"{seed}/kg_answers.json")}
            for item_id in sorted(new):
                question = questions[item_id]
                stem = questions.get(question.get("stem_id"))
                graph_pins[item_id] = prompt_fingerprint(question, answers[item_id], stem)
        if expected != graph_pins.keys():
            raise ValueError(f"{graph}: {len(expected - graph_pins.keys())} receipts without a contemporaneous bank pin")
        pinned[graph] = graph_pins
    return {"receipt_commits": commits, "by_graph": pinned}


if __name__ == "__main__":
    print(json.dumps(pins(), sort_keys=True, indent=2))
