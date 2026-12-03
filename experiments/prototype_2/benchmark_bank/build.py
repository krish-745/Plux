"""Build or verify the frozen lab bank without an engine or database."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

from . import digital, digital_holdout, discrete, discrete_holdout

ROOT = Path(__file__).parent
BANK = ROOT / "questions.jsonl"
SKILLS = ROOT / "skills.json"
BANDS = {"easy": 2, "medium": 5, "hard": 9}
AUTHORS = {"CSX07": digital, "CSX09": discrete}
HOLDOUT_AUTHORS = {"CSX07": digital_holdout, "CSX09": discrete_holdout}
BASE = "2d95a13a"


def read_bank(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def reuse_from_export(path):
    """Adapt the eligible v37 items exported from the pinned disposable database."""
    for skill, levels in json.loads(path.read_text()).items():
        for band, records in levels.items():
            for record in records:
                yield {
                    **record,
                    "skill_id": skill,
                    "band": band,
                    "split": "practice",
                    "family": f"{skill}/v37/unclassified",
                    "origin": "bank_v37",
                }


def authored(skill, band, split, family_items):
    for variant, item in enumerate(family_items, 1):
        family = f"{skill}/{item.family}"
        yield {
            "id": f"lab40_{skill}_{item.family.replace('-', '_')}_{variant:02d}",
            "skill_id": skill,
            "band": band,
            "difficulty": BANDS[band],
            "split": split,
            "family": family,
            "origin": "lab40",
            "format": item.format,
            "prompt": item.prompt,
            "stem": None,
            "options": item.options,
            "answer": item.answer,
        }


def build(skills, reused):
    cache = {(row["skill_id"], band): [] for row in skills for band in BANDS}
    for item in reused:
        cache[item["skill_id"], item["band"]].append(item)
    for row in skills:
        skill, course = row["skill_id"], row["course_id"]
        templates = getattr(AUTHORS[course], skill)
        variants = [templates(i) for i in range(3)]
        holdout_templates = getattr(HOLDOUT_AUTHORS[course], skill)
        extra_holdout = [holdout_templates(i) for i in range(2)]
        for level, band in enumerate(BANDS):
            existing = sorted(cache[skill, band], key=lambda item: item["id"])
            assert len(existing) <= 2
            for item in existing:
                yield {**item, "course_id": course, "family": f"{skill}/v37/unclassified"}
            for index, total, split in ((0, 3, "practice"), (1, 3-len(existing), "practice"), (2, 2, "holdout")):
                family_items = [variant[level][index] for variant in variants[:total]]
                for item in authored(skill, band, split, family_items):
                    yield {**item, "course_id": course}
            for family_items in zip(*(v[level] for v in extra_holdout), strict=True):
                for item in authored(skill, band, "holdout", family_items):
                    yield {**item, "course_id": course}


def prompt_key(item):
    return " ".join(f"{item['stem'] or ''} {item['prompt']}".casefold().split())


def verify(skills, items):
    skills_by_id = {row["skill_id"]: row for row in skills}
    assert len(skills_by_id) == len(skills) == 40
    assert Counter(row["course_id"] for row in skills) == {"CSX07": 20, "CSX09": 20}
    assert sum(row["in_original_slice"] for row in skills) == 15
    for row in skills:
        assert row["skill_id"] not in row["prerequisites"]
        assert set(row["prerequisites"]) <= skills_by_id.keys()
        assert all(skills_by_id[p]["course_id"] == row["course_id"] for p in row["prerequisites"])

    counts, families, origins, formats = Counter(), {}, Counter(), Counter()
    family_counts = Counter()
    ids, prompts = set(), set()
    for item in items:
        item_id, skill = item["id"], item["skill_id"]
        assert item_id not in ids, item_id
        ids.add(item_id)
        prompt = prompt_key(item)
        assert prompt and prompt not in prompts, item_id
        prompts.add(prompt)
        assert item["course_id"] == skills_by_id[skill]["course_id"], item_id
        band, split = item["band"], item["split"]
        assert band in BANDS and split in {"practice", "holdout"}, item_id
        difficulty = item["difficulty"]
        expected_band = "easy" if difficulty <= 3 else "medium" if difficulty <= 7 else "hard"
        assert 1 <= difficulty <= 10 and band == expected_band, item_id
        family = item["family"]
        assert family.startswith(f"{skill}/"), item_id
        if item["origin"] == "bank_v37":
            assert split == "practice" and item["bank_source"] == "generated", item_id
            assert family == f"{skill}/v37/unclassified", item_id
        else:
            assert item["origin"] == "lab40" and item_id.startswith("lab40_"), item_id
            assert families.setdefault(family, (skill, band, split)) == (skill, band, split), item_id
            family_counts[family] += 1
        fmt, options, answer = item["format"], item["options"], item["answer"]
        if fmt == "numeric":
            assert options is None and type(answer) in (int, float) and math.isfinite(answer), item_id
        else:
            assert fmt in {"mcq", "msq"} and options and len(options) <= 8, item_id
            assert len({" ".join(option.casefold().split()) for option in options}) == len(options), item_id
            assert answer == sorted(set(answer)) and 0 < len(answer) < len(options), item_id
            assert all(type(index) is int and 0 <= index < len(options) for index in answer), item_id
            assert fmt != "mcq" or len(answer) == 1, item_id
        counts[skill, band, split] += 1
        origins[item["origin"]] += 1
        formats[fmt] += 1

    expected = {(s, band, split): 6 for s in skills_by_id for band in BANDS for split in ("practice", "holdout")}
    assert counts == expected, (counts - expected, Counter(expected) - counts)
    assert len(items) == 1440
    assert len(families) == 600
    holdout_families = Counter((skill, band) for skill, band, split in families.values() if split == "holdout")
    assert holdout_families == {(s, band): 3 for s in skills_by_id for band in BANDS}
    assert all(family_counts[f] == 2 for f, (_, _, split) in families.items() if split == "holdout")
    return {"base": BASE, "skills": len(skills), "items": len(items), "practice": 720, "holdout": 720,
            "origins": dict(origins), "formats": dict(formats), "authored_families": len(families)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the checked-in dataset and reproduce its exact bytes")
    parser.add_argument("--baseline", type=Path, help="Bootstrap from the eligible bank v37 export")
    args = parser.parse_args()
    if not BANK.exists() and not args.baseline:
        parser.error("a baseline export is needed to create the first bank snapshot")
    skills = json.loads(SKILLS.read_text())
    reused = (reuse_from_export(args.baseline) if args.baseline else
              (item for item in read_bank(BANK) if item["origin"] == "bank_v37"))
    items = list(build(skills, reused))
    summary = verify(skills, items)
    content = "".join(json.dumps(item, ensure_ascii=False, allow_nan=False, sort_keys=True) + "\n" for item in items)
    if args.check:
        if content != BANK.read_text():
            sys.exit("questions.jsonl is out of sync with its templates")
    else:
        BANK.write_text(content)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
