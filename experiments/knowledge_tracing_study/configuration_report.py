"""Export every completed integrated toy configuration as an audit table."""

import json
from pathlib import Path

ROOT = Path(__file__).parent


def render():
    data = json.loads((ROOT / "results_extended_matrix.json").read_text())
    lines = [
        "# All integrated screening configurations",
        "",
        "These are unvalidated, hand-specified synthetic worlds. This table is a complete "
        "listing of the implemented screen, not the full plan's candidate pool or a leaderboard. "
        "Each row shares 24 paired scenarios from three seeds, four worlds and two memory models. "
        "Proof false counts compare a first declaration with an illustrative latent-strength threshold, "
        "not independently established mastery.",
        "",
        "| Routing | Belief | Item init | Proof | Review | Scenarios | Fresh accuracy | "
        "Expected fresh accuracy | Online Brier | First proofs | Below toy cutoff |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in data["summaries"]:
        arm = row["arm"]
        lines.append(
            f"| {arm['routing']} | {arm['belief']} | {arm['calibration']} | {arm['proof']} | "
            f"{arm['review']} | {row['n']} | {row['fresh_accuracy']:.4f} | "
            f"{row['fresh_expected_accuracy']:.4f} | {row['online_brier']:.4f} | "
            f"{row['first_proofs']} | {row['first_proofs_below_toy_cutoff']} |"
        )
    lines += [
        "",
        "Configurations are correlated and use different question choices. Differences "
        "may be noise, and no multiplicity adjustment or real-world validation is provided. "
        "Read `FACTORIAL_RESULTS.md` and the source JSON for scope and limitations.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "ALL_CONFIGURATIONS.md").write_text(render())
    print("Wrote all screened configurations")
