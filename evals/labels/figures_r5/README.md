# Figure matches to review (T231, T208 item 8)

170 question-to-figure matches from the S5 round-5 run. Each one is a high-confidence match that clears every other gate. A person looks at each crop before it serves. Agents never fill the verdict fields.

**For each row in `matches.jsonl`:**
1. Open `image` and read `question_text`. Is this the figure the question needs?
2. Does the crop show an institute name, logo, seal or a person's name? If it does, reject it.
3. Set `verdict` to `accept` or `reject`, then fill in `reviewed_by` (your handle) and `reviewed_on` (the date).

**Flags:**
- `institute_text_on_same_page`: the OCR found the institute's name elsewhere on that page, usually in the header, but not in the crop's own text. Check the crop's edges.
- `shared_with_other_question`: another question group matched the same crop. Check that it fits this question.

**Not in this set (23 of the 193):** 6 have an institute term in the crop text, evidence or question; 11 have no source path; 6 have no crop file. They stay held.

Crops were copied by file path only and renamed to the question ID. No archive path or PDF name is included. The exporter is `/tmp/funda-orch-pl/figures/export_review.py` on the product lead's machine.
