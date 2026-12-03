"""Prompts. Layout for the provider's prefix cache (plan §2.1):
system = the static block (identical for every role); user = [context pack] + [role task]. The role, the item and the
criterion order all sit in the tail, so permuting them never breaks the shared prefix.

Bump PROMPT_VERSION whenever a file here changes: it goes into the cache key and onto every item's provenance.
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT_VERSION = "qgen-v1"
STATIC = (HERE / "static.md").read_text(encoding="utf-8")

GENERATE = """<task role="item writer">
Write {n} new practice item(s) for this skill.
Leaf skill id: {skill}
Skill: {skill_name}
{outcome}Item type: {type}
Target band: {band}
{exemplars}{framing}
Each item: `skill` is the leaf skill id above; `options` empty for numeric items; `key.value` and `key.unit` for numeric
items (null otherwise); `key.text` for a code-trace item without options; `check_expr` null unless the item is numeric.
For several items, make them test different facts or steps of the skill.
</task>"""

EXEMPLARS = """Exam-style anchors for this course (match their style and level; do not copy them or their numbers):
{items}
"""

SOLVE = """<task role="solver">
Solve this item yourself, using only the chunks. You are not told the answer.
Work it out step by step in `work` (keep it short), then answer.
- Options: put the letter(s) you choose in `choice` (one letter for single-answer items).
- Numeric: put the number in `value` and the unit in `unit`.
- Code trace without options: put the exact output in `text`.
Set `answerable` to false if the chunks don't give enough to answer, or if more than one option is correct for a
single-answer item; still give your best answer.

<item>
{item}
</item>
</task>"""

JUDGE = """<task role="reviewer">
Review this item against the checklist. Answer every criterion, in this order: {order}.
For each: `evidence` first (quote the item or the chunk; at most two sentences), then `verdict`.
The item's leaf skill: {skill_name} ({skill}).

<item>
{item}
</item>
</task>"""

ESCALATE = """<task role="senior reviewer">
Review only this criterion, carefully: {criterion}: {definition}
Think it through against the chunks. Give `criteria` with exactly one entry, for {criterion}.
The item's leaf skill: {skill_name} ({skill}).

<item>
{item}
</item>
</task>"""

REPAIR = """<task role="item writer, repair">
A reviewer found one problem with this item. Fix only that problem and return the whole item.
Keep the key, the skill and the source spans unless the problem is in them.
Problem: {criterion}: {definition}
Reviewer's evidence: {evidence}

<item_json>
{item}
</item_json>
</task>"""

RESKIN = """<task role="item writer, re-skin">
Rewrite only the surface of this verified item so it fits a student whose goal is: {framing}.
Keep the skill, the structure, every number that affects the answer, the key, the options' meaning and the source
spans. Change the setting and wording only. Return one item in `items`.

<item_json>
{item}
</item_json>
</task>"""
