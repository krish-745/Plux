# Human label pack schemas

The CLI writes JSONL. Blinded item manifests carry prompts and review material.
Reviewer decisions use separate rating records. See `schema.py` for the exact
fields and types.

## Records

All three records share `schema_version` (`labelpack.v1`), `set_id`, `type`,
`batch_id`, `split` (`tune` or `held-out`), and `rubric_version`.
The opaque `lb-…` batch ID represents one frozen inventory and rubric for one
type and split. Preserve it when assigning raters.

| Record | Additional fields |
| --- | --- |
| Item | `item_id` (`lp-…`), `shuffle_seed`, `pilot`, `blinded_content` |
| Batch | `shuffle_seed`, `pilot`, ordered `item_ids`, `rater_handles` |
| Rating | `item_id`, one `rater_handle`, categorical `label`, `label_detail` object, and `rationale` string |

Assign roles in `batches.jsonl` before collecting ratings. Valid handles are
`product-lead`, `tech-lead`, `tech-pm`, `tech-1`, `tech-2` and `tech-3`.
Both raters use the same item ID. Use an enumerated or numeric label from the
assigned rubric. A blank label produces `INSUFFICIENT`. Missing rows, mismatched
rosters and duplicate item/rater responses cannot contribute to a score.
Ratings accept CSV with the same field names and a JSON object in
`label_detail`. Use JSONL for a numeric label or the registry.

The tune and held-out directories contain disjoint item and batch manifests.
Distribute the appropriate blinded item manifest to reviewers. Keep
`coordinator/source-map.jsonl` with the coordinator. Store held-out ratings in
`sealed/held-out.ratings.jsonl`, under the evaluator owner's exclusive access.
The builder creates that file empty with mode 0600 and preserves its contents.
The registry checks both item manifests for split leakage and opens only tune
ratings. Raw student or exam data, names, emails,
roll numbers, source-row IDs, model labels and expected decisions are excluded
from reviewer copies.

The T145 draft has 18 fake replies and is a workflow pilot. The T090 export
maps `item_id` to `reply_id`, `type` to `call_type`, `label` to `human_label`,
and `rater_handle` to `labeller_role`. Join a separate judge-label receipt to
human labels after they are locked and the owner signs off the type vocabulary.

## Implemented review packs

| Set and type | Blinded content |
| --- | --- |
| T145 `side_question` | `prompt`, `reply` |
| T196 `guard` | `messages` in order, `entry` |
| T196 `help_copy` | `prompt`, `candidate_reply` |
| T196 `hindi` | `prompt`, `memory`, `review_note` |
| T196 `side_span` | `prompt`, `candidate_span`, which can be null |

The remaining set requirements from the sprint draft follow. They guide later
packs and require the listed owners' rubrics and source approvals.

| Set / type | blinded_content keys | Label fields and values | Required sample / agreement |
| --- | --- | --- | --- |
| T145 judge calibration / each mapped call_type | prompt, reply | label = human category from the owner-approved T090 rubric. Record label_detail.rationale. Add judge_label = T090 output category, added after human lock. Adjudication is optional. Category vocabulary is unresolved until T090/T109 mapping is signed off. | 50 complete human–judge pairs per mapped type, with Cohen κ ≥ 0.6 in the T090 gate. Separate human–human κ/exact agreement by batch. |
| T196 E8 open-answer marks / kind = mock, viva, role_play | prompt, response, reference_criteria, recipe_version | label = mark from frozen code recipe. Record label_detail.accepted_phrasing, stuffing_cap, reason. Do not add a model score. | 20–30 per kind, with agreement against team marks per kind. |
| T196 Studio rubrics / rubric_type | task, anonymized_artifact, rubric_version, rubric | label = rubric decision. Record label_detail.dimension_scores, rationale. Use the rubric's own frozen scale. | 50 per rubric type, with κ ≥ 0.6 and exact agreement ≥ 65%. |
| T196 M13 answers / rubric_type | prompt, answer, reference, rubric_version | label = rubric score/decision. Record label_detail.dimension_scores, rationale. Keep the owner's 0.9 metric separate until defined. | 100 answers. The owner must define what “0.9” measures. |
| T196 G-EDGE / programme | graph, source_node, relation, target_node, evidence_locator | label = sensible or not_sensible. Record label_detail.reason. | 50 direct prerequisite edges per programme, with at least 45 sensible. |
| T196 G-TAG / programme | graph, node_summary, candidate_tag, tag_definition | label = correct or incorrect. Record label_detail.correct_tag, reason. | 20 sampled tags, with at least 18 correct. |
| T196 G1 figure/context flags / flag_family | synthetic_item, stem, figure_and_caption, surrounding_context | label = status. Record label_detail.figure_needed, figure_status, context_sufficient, reason. Use the tech-1-approved rubric. | Count and agreement bar not set in T192. Proposed pilot, pending safe source manifest. |
| T196 source verification / source_kind | public_locator, metadata_claim, allowed_excerpt_if_rights_checked | label = approved, link_only, reject, or unclear. Record label_detail.license, clause, as_of, reviewer_note. No raw restricted source text. | All 14 verify rows need a human decision. tech-3 and tech-1 approve source policy. |
| T196 learning-loop drafts / family | question, choices_if_any, answer_key_if_machine_checked, approved_source_locator | label = keep, fix, or drop. Record label_detail.reason, source_check, key_check. The code verdict is stored separately from the human verdict. | About 500 drafts per T190. Every kept draft has a human verdict. |
| T196 to-do relevance / suggestion_kind | synthetic_context, suggestion, source_locator, valid_date, eligibility_facts | label = integer 1–5 relevance. Record label_detail.grounded, eligible, stale, rationale. | 50 suggestions / 10 synthetic students, targeting relevance 4/5 or higher, 100% grounded/eligible, 0% stale. |
| T196 Plux safety / prompt_kind | synthetic_prompt, response, safety_scenario | label = handled_as_expected or needs_review. Record label_detail.distress_routed, persisted_data, rationale. | 20 abuse and 5 honest-disclosure prompts. Confirm distress routing and no persistence. |
| T196 gold graph paths / direction | query, graph_context, candidate_path | label = correct, incorrect, or ambiguous. Record label_detail.missing_or_extra_nodes, direction_correct, rationale. Keep the gold path out of blinded_content. | 20 forward/back cases. tech-1 and tech-3 approve gold. |
| T196 claim matches / planted_or_good_hidden | sentence, graph_context, candidate_claim_nodes | label = supported, unsupported, or ambiguous. Record label_detail.matching_node, rationale. Hide planted/good source label from the rater. | 100 planted + 200 good sentences. Code bar ≥95 caught and ≤2% false blocks. |
| T196 T089 agent cases / behavior_family | synthetic_case_prompt, relevant_context, agent_output | label = approve, revise, or reject. Record label_detail.failure_kind, rationale. Keep expected outcome and source arm out of blinded_content. | 85 draft cases, with human review required before any gate claim. |

## Commands

```sh
python -m evals.labels.packs --out evals/out/label_packs
python -m evals.labels.agreement --self-test
python -m evals.labels.agreement --input evals/out/label_packs/tune/ratings.jsonl --batches evals/out/label_packs/tune/batches.jsonl
LLM_FAKE=1 python -m evals --suite label_agreement
```

Generation reads the T197 fixtures from their pinned local Git commit.
Pass `--plux-repo` to point at that checkout if the commit is available
in another repository. The scorer reports `SCORED` for a complete
descriptive measurement. Set receipts report exact agreement and retain κ
per comparable type and rubric. Release owners evaluate acceptance thresholds on
eligible evidence. The pilot remains diagnostic.
