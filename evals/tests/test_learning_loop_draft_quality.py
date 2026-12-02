from evals.learning_loop.draft_quality import check_drafts


def test_rejects_relabelled_duplicates_and_placeholder_options():
    first = {"id": "a", "question_text": "Case 1 (compute): Add  1 and 2.", "options": ["3", "Alternative 2"]}
    second = {"id": "b", "question_text": "Case 9 (transfer): Add 1 and 2.", "options": ["3", "2"]}
    third = {"id": "c", "question_text": "Case 9: Add 1 and 3.", "options": ["4", "3"]}
    existing = [{"id": "shipped", "question_text": "Add 1 and 2."}]
    assert check_drafts([first, second, third], existing) == {
        "drafts": 3,
        "duplicate_ids": [],
        "duplicate_stems": [["a", "b"]],
        "shared_templates_across_forms": [],
        "matches_existing_stems": {"a": ["shipped"], "b": ["shipped"]},
        "placeholder_options": {"a": ["Alternative 2"]},
    }



def test_reports_number_only_changes_between_named_reasoning_forms():
    rows = [
        {
            "id": item, "question_text": f"Add {number} and 2.", "reasoning_form": form,
            "tests": [{"skill": "addition", "w": 1}],
        }
        for item, number, form in (("a", 1, "compute"), ("b", 3, "compute"), ("c", 4, "transfer"))
    ]
    assert check_drafts(rows)["shared_templates_across_forms"] == [
        {"skill": "addition", "forms": {"compute": ["a", "b"], "transfer": ["c"]}},
    ]
