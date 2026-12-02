"""Summarize labels in the audit sheet."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from stats import kappa, wilson

HERE = Path(__file__).resolve().parent


def render():
    metadata = json.loads((HERE / 'strata.json').read_text(encoding='utf-8-sig'))
    with (HERE / 'sheet.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    valid = {'', 'correct', 'wrong', 'unsure'}
    if any(row[col] not in valid for row in rows for col in ('label', 'label_b')):
        raise ValueError('Labels must be empty, correct, wrong or unsure')
    grouped = defaultdict(list)
    for row in rows:
        if row['kind'] in ('course_skill', 'goal_skill'):
            grouped[row['stratum']].append(row)
    if set(grouped) != set(metadata) or any(len(grouped[k]) != v['sample'] for k, v in metadata.items()):
        raise ValueError('Sheet does not match recorded strata and sample sizes')
    lines = ['# Audit report', '', 'Label each row correct, wrong, or unsure in `label`; enter the reviewer in `labeller` and notes in `note`. A second reviewer independently fills `label_b` and `labeller_b` for agreement. Leave labels blank when not reviewed. Save the CSV as UTF-8, then run `kb/.venv/Scripts/python.exe kg/audit/report.py`.', '', 'Sampling: seed 41; proportional allocation with a minimum of three per non-empty stratum, capped at its population. Course-skill items are paths via a topic, not direct seed edges. The CSV and strata metadata must remain together.', '', '| Stratum | Population | Sample | Correct / assessed | Accuracy (Wilson 95%) | Unlabelled | Unsure |', '|---|---:|---:|---:|---|---:|---:|']
    weighted = 0.0
    variance_weight = 0.0
    total = sum(x['population'] for x in metadata.values())
    complete = True
    for key, meta in metadata.items():
        group = grouped[key]
        assessed = [r for r in group if r['label'] in ('correct', 'wrong')]
        correct = sum(r['label'] == 'correct' for r in assessed)
        interval = wilson(correct, len(assessed))
        accuracy = f"{correct/len(assessed):.1%} ({interval[0]:.1%}, {interval[1]:.1%})" if assessed else 'not available'
        lines.append(f"| {key.replace('|', ' / ')} | {meta['population']} | {meta['sample']} | {correct} / {len(assessed)} | {accuracy} | {sum(not r['label'] for r in group)} | {sum(r['label'] == 'unsure' for r in group)} |")
        if assessed:
            weight = meta['population'] / total
            weighted += weight * correct / len(assessed)
            variance_weight += weight**2 / len(assessed)
        else:
            complete = False
    lines += ['', '## Results', '']
    if complete and total:
        effective_n = 1 / variance_weight
        lo, hi = wilson(weighted * effective_n, effective_n)
        lines.append(f'- DQ-07 population-weighted accuracy: {weighted:.1%}; approximate Wilson 95% interval {lo:.1%}–{hi:.1%} (effective sample size {effective_n:.1f}). Assessed labels only; missing and unsure labels can bias this estimate. The interval uses a weight-based effective sample size and is approximate.')
    else:
        lines.append('- DQ-07 weighted accuracy and interval: unavailable until every stratum has at least one assessed label.')
    frozen = [r for r in rows if r['kind'] == 'frozen_skill']
    candidates = [r for r in rows if r['kind'] == 'journey_skill_candidate']
    lines.append(f"- Frozen skills verified: {sum(r['label'] == 'correct' for r in frozen)} / {len(frozen)}.")
    if candidates:
        lines.append(f"- {len(candidates)} journey cards are listed for review from [PRD Appendix A](../../docs/product/journeys.md#appendix-a-journeys-and-cards). The selection of 35 cards is pending.")
    lines.append('- DQ-06 in the measures document is a separate census of rule values against quoted clauses; this sheet does not establish its verification status.')
    assessed_rows = [r for group in grouped.values() for r in group] + frozen
    pairs = [(r['label'], r['label_b']) for r in assessed_rows if r['label'] and r['label_b']]
    value = kappa(pairs)
    lines.append(f"- Reviewer Cohen’s kappa: {value:.3f} across {len(pairs)} paired labels." if value is not None else f'- Reviewer Cohen’s kappa: unavailable across {len(pairs)} paired labels.')
    lines.append('- DQ-08 requires a separate comparison between the model tagger and human review.')
    lines.append(f"- Unlabelled: {sum(not r['label'] for r in rows)} primary and {sum(not r['label_b'] for r in rows)} second-review labels; unsure: {sum(r['label'] == 'unsure' for r in rows)} primary labels.")
    lines += ['']
    return '\n'.join(lines)


if __name__ == '__main__':
    report = render()
    (HERE / 'REPORT.md').write_text(report, encoding='utf-8', newline='\n')
    print(report)

