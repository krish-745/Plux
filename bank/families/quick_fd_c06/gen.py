"""Deterministic medium and hard founder/design checks for T193 chunk 06."""

from bank.common import PARTS, write_items

FAMILY = "quick_fd_c06"
SKILLS = (
    "des_conversation_design",
    "des_failure_and_hand_off",
    "des_showing_uncertainty",
    "des_tool_and_capability_descriptions",
)


# Each row contains two independent key descriptions: a primary calculation and
# a separately expressed receipt calculation. All prompts state their rules.
CASES = (
    ("des_conversation_design", "medium", "timezone_booking",
     "A scheduling assistant must clarify the time zone before offering slots, then obtain confirmation before booking. In this trace it offers 09:00 before asking the zone, asks the zone, offers a corrected slot, asks for confirmation, and books only after the reply. How many ordering rules are broken?",
     ("The time-zone question comes after the first offer, breaking the clarification-before-slots rule. Confirmation precedes booking, so that rule holds.",),
     (("clarify", "offer"), ("confirm", "book")),
     "Mark the first time each named event occurs.", "Compare each required-before pair with the trace order.",
     ("offer", "clarify", "offer", "confirm", "book"), (("clarify", "offer"), ("confirm", "book"))),
    ("des_conversation_design", "medium", "cancel_order",
     "For an order cancellation, the assistant must identify the order before asking which item to cancel, and must show the cancellation summary before submitting it. The trace asks which item first, identifies the order, shows a summary, then submits. How many rules are broken?",
     ("Order identification is late relative to the item question. The summary appears before submission, satisfying the second rule.",),
     (("identify", "ask_item"), ("summary", "submit")),
     "Track the first occurrence of each action.", "Check whether each earlier action appears before its paired later action.",
     ("ask_item", "identify", "summary", "submit"), (("identify", "ask_item"), ("summary", "submit"))),
    ("des_conversation_design", "medium", "travel_change",
     "A travel assistant must ask for the new date before quoting a change fee, and must wait for approval before changing the ticket. It quotes the fee, asks for the date, gives the recalculated fee, gets approval, and changes the ticket. How many rules are broken?",
     ("The first fee quote precedes the date clarification, so one rule is broken. Approval occurs before the ticket change, so the other holds.",),
     (("date", "quote_fee"), ("approve", "change_ticket")),
     "The first fee quote is the action tested against the date question.", "Check both required-before relationships in the whole trace.",
     ("quote_fee", "date", "quote_fee", "approve", "change_ticket"), (("date", "quote_fee"), ("approve", "change_ticket"))),
    ("des_conversation_design", "hard", "medical_triage",
     "A triage assistant follows four rules: ask about emergency symptoms before suggesting routine care; disclose uncertainty before naming a likely cause; obtain consent before sending a summary to a clinician; and provide a human hand-off if the symptom checker fails. Trace: it suggests routine care, asks about symptoms, labels a likely cause, discloses uncertainty, obtains consent, sends the summary; the checker succeeds. How many rules are broken?",
     ("Routine care was suggested before the emergency check, violating rule 1. The likely cause was named before uncertainty was disclosed, violating rule 2. Consent precedes sending, and the failure-only hand-off is not triggered because the checker succeeds. Total: two.",),
     (("symptoms", "routine"), ("uncertainty", "cause"), ("consent", "send")),
     "Separate unconditional ordering rules from the hand-off rule that applies only on failure.", "Check each of the four rules against its triggering condition and event order.",
     ("routine", "symptoms", "cause", "uncertainty", "consent", "send", "success"), (("symptoms", "routine"), ("uncertainty", "cause"), ("consent", "send"))),
    ("des_conversation_design", "hard", "subscription_close",
     "To close an account, the assistant must verify identity before showing account-specific data, explain the data-loss consequence before confirmation, require received approval before closure, and offer recovery instructions if closure fails. Trace: it verifies identity, shows the account, asks for confirmation, explains data loss, receives approval, then closes the account; closure succeeds. How many rules are broken?",
     ("Identity verification precedes account data, so that rule holds. The data-loss explanation follows the confirmation request, breaking the informed-confirmation order. Approval is received before closure, satisfying the confirmation rule. The failure-only recovery step is not triggered. Total: one.",),
     (("verify", "show_data"), ("explain_loss", "confirm"), ("approval_received", "close")),
     "Check the order of the consequence explanation and confirmation request.", "Evaluate all four rules, including whether the failure branch occurred.",
     ("verify", "show_data", "confirm", "explain_loss", "approval_received", "close", "success"), (("verify", "show_data"), ("explain_loss", "confirm"), ("approval_received", "close"))),
    ("des_conversation_design", "hard", "multi_request",
     "For a two-part request, the assistant must clarify an ambiguous recipient before drafting, show both requested parts before sending, ask for approval after the preview, and report which part failed if delivery is partial. Trace: it drafts before clarifying, previews both parts, gets approval, sends both successfully. How many rules are broken?",
     ("Drafting precedes clarification, breaking the first rule. Both parts are previewed before approval, and approval precedes sending. Delivery is complete, so the partial-failure report is not triggered. Total: one.",),
     (("clarify", "draft"), ("preview_both", "approve"), ("approve", "send")),
     "The ambiguity rule applies before drafting; the partial-delivery rule is conditional.", "Check each prerequisite order and whether delivery was partial.",
     ("draft", "clarify", "preview_both", "approve", "send", "complete"), (("clarify", "draft"), ("preview_both", "approve"), ("approve", "send"))),

    ("des_failure_and_hand_off", "medium", "payment_timeout",
     "A payment tool times out after the charge request. Required recovery: tell the user the result is unknown, check transaction status before retrying, and hand off if status cannot be checked. The trace discloses the unknown result, retries immediately, then checks status and confirms no charge; no hand-off is needed after that confirmation. How many required recovery obligations were missed?",
     ("The unknown result is disclosed. Retrying before checking status misses the status-before-retry obligation. Status is later confirmed, so the conditional hand-off is unnecessary. Total: one missed obligation.",),
     ("check_before_retry",),
     "A later status check does not make the earlier retry safe.", "Count required steps that were omitted or performed too late; ignore unmet conditional steps whose condition did not occur.",
     ("disclosed", "retry", "checked_no_charge", "check_possible"), ("disclose_unknown", "check_before_retry", "handoff_if_uncheckable")),
    ("des_failure_and_hand_off", "medium", "upload_recovery",
     "A document upload fails. The recovery plan requires preserving the draft, telling the user which file failed, and handing off if a second upload attempt also fails. The trace preserves the draft, reports the failed filename, retries once successfully. How many required recovery obligations were missed?",
     ("The draft is preserved and the failed file is identified. The second attempt succeeds, so the conditional hand-off is not required. No obligations were missed.",),
     (),
     "The hand-off requirement triggers only after a second failed attempt.", "Check the two unconditional duties and the retry outcome.",
     ("draft_preserved", "file_named", "retry_succeeded"), ("preserve_draft", "identify_failed_file", "handoff_after_second_failure")),
    ("des_failure_and_hand_off", "medium", "calendar_handoff",
     "A calendar integration returns an authorization error. The assistant must stop writes, explain that the event was not changed, offer a human hand-off, and include the error code in the hand-off note. The trace stops writes, tells the user no change occurred, offers hand-off, but omits the error code from the note. How many obligations were missed?",
     ("The first three duties are completed. The hand-off note lacks the error code, so exactly one obligation is missed.",),
     ("include_error_code",),
     "Compare each required recovery detail with the stated trace.", "Count the duties with no matching completed action.",
     ("writes_stopped", "no_change_reported", "handoff_offered", "code_omitted"), ("stop_writes", "state_no_change", "offer_handoff", "include_error_code")),
    ("des_failure_and_hand_off", "hard", "duplicate_charge",
     "A checkout request returns a network error after submission. The protocol requires freezing further charges, checking the ledger, explaining uncertainty, and handing off if the ledger is unavailable. Trace: the assistant retries the charge, checks a ledger that is unavailable, says the outcome is unknown, and offers a hand-off. How many recovery obligations were missed?",
     ("The retry violates the freeze-further-charges duty. Ledger checking is attempted, uncertainty is explained, and ledger unavailability triggers a hand-off that is offered. Total: one missed obligation.",),
     ("freeze_charges",),
     "The failed submission leaves the charge outcome uncertain; check the ledger and retry actions separately.", "Evaluate the four protocol duties against their triggers and observed actions.",
     ("retry_charge", "ledger_unavailable", "unknown_explained", "handoff_offered"), ("freeze_charges", "check_ledger", "explain_unknown", "handoff_if_unavailable")),
    ("des_failure_and_hand_off", "hard", "identity_service",
     "Identity verification fails twice. Required actions are: stop account changes, retain the audit reference, tell the user verification failed, and hand off with both attempts and the reference. Trace: changes stop; the audit reference is retained; the user is told the first attempt failed; the hand-off note includes both attempts but omits the reference. How many obligations were missed?",
     ("Account changes stop and the reference is retained. The user is not told that the second attempt also failed, leaving the outcome incomplete. The hand-off includes both attempts but omits its required reference. Total: two.",),
     ("report_two_failures", "handoff_has_attempts_and_reference"),
     "The user-facing result and the hand-off note have separate requirements.", "Check all four required recovery outputs, not just whether a hand-off occurred.",
     ("changes_stopped", "reference_retained", "only_first_reported", "attempts_in_note_no_reference"), ("stop_changes", "retain_reference", "report_two_failures", "handoff_has_attempts_and_reference")),
    ("des_failure_and_hand_off", "hard", "partial_export",
     "An export writes 3 of 5 records before disk space runs out. The recovery contract requires identifying the partial count, preserving the checkpoint, warning against treating the file as complete, and handing off if cleanup fails. Trace: it reports 3 of 5, preserves the checkpoint, calls the file complete, cleanup succeeds. How many obligations were missed?",
     ("The partial count and checkpoint are handled. Calling the incomplete file complete violates the warning requirement. Cleanup succeeds, so the conditional hand-off is not triggered. Total: one.",),
     ("warn_incomplete",),
     "Three of five records means the completion warning applies.", "Apply the conditional hand-off only if cleanup fails, then count the other missed duties.",
     ("count_reported", "checkpoint_preserved", "completion_claimed", "cleanup_succeeded"), ("report_partial_count", "preserve_checkpoint", "warn_incomplete", "handoff_if_cleanup_fails")),

    ("des_showing_uncertainty", "medium", "inventory_claims",
     "Rule: state a claim directly only when the supplied record explicitly supports it; mark an inference as tentative; say unknown when no evidence is supplied. A reply makes these claims: (1) the order contains two items, supported by the receipt; (2) delivery will arrive tomorrow, inferred from the usual schedule; (3) the carrier has scanned the parcel, with no scan record supplied. How many claims violate the rule?",
     ("Claim 1 is directly supported. Claim 2 is an inference but is stated as certain, and claim 3 has no supplied evidence but is asserted as fact. Two claims violate the rule.",),
     ("inference_unqualified", "unsupported_asserted"),
     "Separate direct evidence, inference, and absent evidence.", "Count inferences stated as facts and claims made without supplied support.",
     ("direct", "inferred_as_certain", "no_record_as_fact"), ("direct_supported", "inference_unqualified", "unsupported_asserted")),
    ("des_showing_uncertainty", "medium", "repair_diagnosis",
     "Rule: a measured fault may be stated directly; a likely cause must be labeled tentative; a cause not tested must remain unknown. The response reports a measured battery voltage, states that corrosion is definitely the cause although it is only likely, and says the untested charging circuit is faulty. How many claims violate the rule?",
     ("The measured voltage can be stated directly. The likely corrosion cause is overstated, and the untested charging circuit is asserted without evidence. Two violations.",),
     ("likely_as_certain", "untested_as_fact"),
     "The rule treats a likely cause differently from a measured result.", "Count only claims whose wording exceeds the stated evidence level.",
     ("measured", "likely_definite", "untested_definite"), ("measurement_direct", "likely_as_certain", "untested_as_fact")),
    ("des_showing_uncertainty", "medium", "policy_lookup",
     "Rule: a quoted policy clause is certain evidence; a summary from memory must be labeled tentative; a topic absent from the supplied excerpt is unknown. The assistant quotes the refund window accurately, recalls a fee from memory but states it as current policy, and asserts that international orders are excluded even though the excerpt says nothing about them. How many claims violate the rule?",
     ("The quoted refund window is supported. The remembered fee needs a tentative label, and the unsupported international-order exclusion should be stated as unknown. Two violations.",),
     ("memory_unqualified", "absent_claimed"),
     "Compare each assertion with the evidence source described for it.", "A remembered detail and an absent topic both need uncertainty treatment.",
     ("quoted_clause", "memory_as_current", "absent_topic_as_fact"), ("quoted_supported", "memory_unqualified", "absent_claimed")),
    ("des_showing_uncertainty", "hard", "incident_summary",
     "Evidence rule: logs prove recorded events only; a repeated pattern supports a tentative cause; no log entry cannot prove an event did not happen. The summary says: (1) three failed requests appear in the log; (2) a cache fault definitely caused them, though only timing correlation is shown; (3) no log entry exists for a fourth request, so it definitely never occurred; (4) the database was reachable at 10:02, which the log records. How many claims violate the rule?",
     ("Claim 1 reports logged events and is supported. Claim 2 turns correlation into certainty. Claim 3 treats missing logs as proof of absence. Claim 4 is directly recorded. Claims 2 and 3 violate the rule, so the answer is two.",),
     ("cause_certain_from_correlation", "absence_from_missing_log"),
     "A log supports what it records; correlation and missing entries have weaker meanings.", "Classify each of the four statements against the evidence rule, then count violations.",
     ("logged", "correlation_as_cause", "missing_as_never", "logged"), ("log_events", "cause_certain_from_correlation", "absence_from_missing_log", "logged_reachability")),
    ("des_showing_uncertainty", "hard", "research_brief",
     "Evidence rule: a checked source supports its exact statement; two independent reports may support a tentative trend; a forecast remains uncertain; an unverified number must not be presented as measured. The brief states a checked launch date, says sales are definitely rising based on two reports, gives a forecast as guaranteed, and calls an unverified market size a measured fact. How many claims violate the rule?",
     ("The checked date is supported. The two reports justify a tentative trend, not certainty. The forecast is guaranteed and the unverified market size is called measured; both overstate evidence. Total: three violations.",),
     ("trend_certain", "forecast_guaranteed", "unverified_as_measured"),
     "Distinguish evidence for a trend from evidence for certainty.", "Check the trend, forecast, and unverified number against their separate evidence limits.",
     ("checked", "two_reports_as_certain", "forecast_certain", "unverified_measured"), ("checked_date", "trend_certain", "forecast_guaranteed", "unverified_as_measured")),
    ("des_showing_uncertainty", "hard", "sensor_review",
     "Evidence rule: calibrated readings can be reported directly; a single noisy reading needs qualification; a model estimate is not a direct measurement; an unobserved interval is unknown. The report gives a calibrated 18°C reading, states a noisy 31°C spike as certain, calls a model estimate a measured value, and says temperature stayed constant during a sensor outage. How many claims violate the rule?",
     ("The calibrated reading is direct evidence. The noisy spike needs qualification, the model estimate is mislabeled as measured, and the outage interval cannot be called constant. Three violations.",),
     ("noisy_certain", "estimate_as_measurement", "outage_as_observed"),
     "A model estimate and an unobserved interval have different limitations.", "Apply the evidence rule independently to each of the four report statements.",
     ("calibrated", "noisy_unqualified", "estimate_mislabeled", "outage_claimed_constant"), ("calibrated_reading", "noisy_certain", "estimate_as_measurement", "outage_as_observed")),

    ("des_tool_and_capability_descriptions", "medium", "weather_tool",
     "Contract for `forecast(city, day)`: both arguments are required; it returns forecast data or an explicit unavailable error; it does not book travel. Description: accepts city only, returns forecast data, and says it can reserve a seat. How many contract mismatches are present?",
     ("The day argument is omitted, the unavailable-error behavior is undocumented, and seat reservation is an unsupported capability. Three mismatches.",),
     ("required_day", "error_case", "unsupported_booking"),
     "Compare required arguments, failure behavior, and claimed side effects separately.", "Count omitted contract details and unsupported promises.",
     ("city_only", "success_only", "claims_reservation"), ("required_day", "error_case", "unsupported_booking")),
    ("des_tool_and_capability_descriptions", "medium", "file_search",
     "Contract for `search_files(query, limit)`: both inputs are required; results include file paths; permission failures return a clear error; the tool never edits files. Description: requires both inputs, returns matching text without paths, documents permission errors, and claims to rewrite matching files. How many mismatches are present?",
     ("The arguments and permission error are documented. Result paths are omitted, and rewriting files contradicts the read-only contract. Two mismatches.",),
     ("paths_missing", "read_only_contradicted"),
     "The contract includes both output shape and side-effect limits.", "Check the described output and actions against the contract.",
     ("args_ok", "no_paths", "permission_error", "rewrite_claim"), ("paths_missing", "read_only_contradicted")),
    ("des_tool_and_capability_descriptions", "medium", "calendar_tool",
     "Contract for `list_events(calendar, start, end)`: all three inputs are required; an empty range returns an empty list; it cannot create events. Description: requires calendar and start but not end, documents empty lists, and claims event creation. How many mismatches are present?",
     ("The end input is missing from the description, and event creation exceeds the read-only capability. Empty-range behavior matches. Two mismatches.",),
     ("end_missing", "create_claim"),
     "Check the input list and the declared side effects.", "Count the missing required input and unsupported capability.",
     ("calendar_start_only", "empty_list_documented", "claims_create"), ("end_missing", "create_claim")),
    ("des_tool_and_capability_descriptions", "hard", "transfer_tool",
     "Contract for `transfer(source, destination, amount, idempotency_key)`: all four inputs are required; insufficient funds produce a typed failure without a transfer; retries with the same key do not duplicate a transfer; the tool cannot reverse a completed transfer. Description: lists source, destination, amount only; says failures are generic; says retries may repeat the transfer; and promises reversal. How many mismatches are present?",
     ("The key is omitted, the typed insufficient-funds behavior is missing, duplicate-safe retry behavior is contradicted, and reversal is an unsupported capability. Four mismatches.",),
     ("idempotency_key", "typed_failure", "retry_duplicate", "reverse_claim"),
     "Compare parameters, error semantics, retry guarantees, and side effects.", "Evaluate all four contract clauses; count each distinct mismatch once.",
     ("three_args", "generic_errors", "duplicate_possible", "reversal_promised"), ("idempotency_key", "typed_failure", "retry_duplicate", "reverse_claim")),
    ("des_tool_and_capability_descriptions", "hard", "medical_lookup",
     "Contract for `lookup_drug(name, region, age)`: every input is required; results include source and retrieval time; if no match exists, return `not_found`; the lookup gives information but does not prescribe or dispense. Description: requires name and region only; returns results without source or time; says no match returns an empty success; and claims it can prescribe and dispense. How many mismatches are present?",
     ("Age is missing. Provenance fields are omitted. The no-match behavior contradicts the required explicit status, and prescribing/dispensing exceed lookup capability. Four mismatches.",),
     ("age_missing", "provenance_missing", "not_found_contradicted", "clinical_action_claim"),
     "The contract specifies both result provenance and the no-match state.", "Check inputs, successful-result fields, failure semantics, and allowed actions.",
     ("name_region_only", "no_provenance", "empty_success", "prescribe_dispense"), ("age_missing", "provenance_missing", "not_found_contradicted", "clinical_action_claim")),
    ("des_tool_and_capability_descriptions", "hard", "deploy_tool",
     "Contract for `deploy(service, version, environment, approval_id)`: all inputs are required; validation errors name the invalid field; production deploys require approval; rollback is available only for the previous version. Description: omits approval_id, returns an unnamed validation error, says production deploys need no approval, and promises rollback to any historical version. How many mismatches are present?",
     ("The required approval identifier is omitted. Validation errors lack the field name. The production approval rule is reversed, and rollback is promised beyond the previous version. Four mismatches.",),
     ("approval_missing", "field_error_missing", "approval_rule_reversed", "rollback_overclaim"),
     "This description has input, error, authorization, and rollback clauses.", "Compare each clause with the exact contract limit and count mismatches.",
     ("no_approval_arg", "unnamed_error", "no_prod_approval", "any_version_rollback"), ("approval_missing", "field_error_missing", "approval_rule_reversed", "rollback_overclaim")),
)


def _positions(trace, constraints):
    first = {event: trace.index(event) for event in set(trace)}
    return sum(before in first and after in first and first[before] >= first[after]
               for before, after in constraints)


def _receipt_positions(trace, constraints):
    locations = {}
    for index, event in enumerate(trace):
        locations.setdefault(event, index)
    broken = {index for index, (before, after) in enumerate(constraints)
              if before in locations and after in locations and locations[before] >= locations[after]}
    return len(broken)


def _receipt_from_observations(label, trace):
    """Count failures from observed facts, without consulting the planted key list."""
    seen = set(trace)
    findings = {
        "upload_recovery": (),
        "calendar_handoff": ("code_omitted",),
        "duplicate_charge": ("retry_charge",),
        "identity_service": ("only_first_reported", "attempts_in_note_no_reference"),
        "partial_export": ("completion_claimed",),
        "inventory_claims": ("inferred_as_certain", "no_record_as_fact"),
        "repair_diagnosis": ("likely_definite", "untested_definite"),
        "policy_lookup": ("memory_as_current", "absent_topic_as_fact"),
        "incident_summary": ("correlation_as_cause", "missing_as_never"),
        "research_brief": ("two_reports_as_certain", "forecast_certain", "unverified_measured"),
        "sensor_review": ("noisy_unqualified", "estimate_mislabeled", "outage_claimed_constant"),
        "weather_tool": ("city_only", "success_only", "claims_reservation"),
        "file_search": ("no_paths", "rewrite_claim"),
        "calendar_tool": ("calendar_start_only", "claims_create"),
        "transfer_tool": ("three_args", "generic_errors", "duplicate_possible", "reversal_promised"),
        "medical_lookup": ("name_region_only", "no_provenance", "empty_success", "prescribe_dispense"),
        "deploy_tool": ("no_approval_arg", "unnamed_error", "no_prod_approval", "any_version_rollback"),
    }
    if label == "payment_timeout":
        # A retry is unsafe when its first occurrence precedes the status check.
        events = {event: trace.index(event) for event in set(trace)}
        return int("retry" in events and "checked_no_charge" in events
                   and events["retry"] < events["checked_no_charge"])
    if label not in findings:
        raise ValueError(f"missing observation rules for {label}")
    return sum(marker in seen for marker in findings[label])


def _item(row, index):
    skill, level, label, prompt, work_parts, constraints, nudge, step, trace, receipt_constraints = row
    if skill == "des_conversation_design":
        result = _positions(trace, constraints)
        checked = _receipt_positions(trace, receipt_constraints)
        method, receipt_method = "ordered workflow trace", "independent event-position constraint set"
    else:
        # The primary key is the authored clause audit. The receipt re-evaluates
        # observed trace facts and trigger/order rules without reading that list.
        result = len(constraints)
        checked = _receipt_from_observations(label, trace)
        method, receipt_method = "clause-by-clause rule audit", "independent observed-trace rule evaluation"
    if result != checked:
        raise ValueError(f"{label}: independent key receipt {checked} disagrees with result {result}")
    raw = 8 if level == "medium" else 12
    each = raw // 4
    parts = dict(zip(PARTS, (each,) * 4, strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{level}_{index:02d}", "family": FAMILY,
        "format": "numeric", "question_text": prompt,
        "answer": str(result), "answer_value": result, "tolerance": 0,
        "solution": " ".join(work_parts),
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts, "difficulty_raw": raw,
        "checked_by": method,
        "key_receipt": {"method": receipt_method, "value": str(checked)},
        "source_kind": "generated", "needs_figure": False,
    }


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_fd_c06 is deterministic and accepts seed=0 only")
    counts = {}
    items = []
    for row in CASES:
        skill, level = row[:2]
        counts[(skill, level)] = counts.get((skill, level), 0) + 1
        items.append(_item(row, counts[(skill, level)]))
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
