"""Reproduce the released sprint item inputs. Mock assembly lives in build.py."""
from bank.families.mental_maths.gen import generate as gen_mental_maths

SPRINT_SEEDS = (101, 202, 303)


def build_sprint_items() -> tuple[list[dict], list[list[str]]]:
    """Generate the historical 240 sprint MCQs and their seed batches."""
    seen_texts = set()
    all_sprint = []
    per_batch_ids = []
    for seed in SPRINT_SEEDS:
        batch_ids = []
        for item in gen_mental_maths(seed):
            if item["format"] != "mcq" or item["question_text"] in seen_texts:
                continue
            seen_texts.add(item["question_text"])
            item_id = f"g_mental_maths_sprint_{len(all_sprint) + 1:04d}"
            all_sprint.append({**item, "id": item_id, "family": "mental_maths_sprint"})
            batch_ids.append(item_id)
            if len(batch_ids) == 80:
                break
        assert len(batch_ids) == 80, f"Only found {len(batch_ids)} unique sprint MCQs for seed {seed}"
        per_batch_ids.append(batch_ids)
    return all_sprint, per_batch_ids


if __name__ == "__main__":
    from bank.mocks.build import main

    main("goal_quant")
