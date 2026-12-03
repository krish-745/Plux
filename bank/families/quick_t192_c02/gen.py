"""Deterministic numeric checks for T192 thin units in chunk 02."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_t192_c02"


def pr_workflow_cases():
    allowed = {("draft", "review"), ("review", "changes"), ("changes", "review"),
               ("review", "approved"), ("approved", "merged"), ("review", "closed")}
    paths = (
        (("draft", "review", "changes", "review", "approved", "merged"), 5),
        (("draft", "review", "approved", "merged", "closed"), 3),
        (("draft", "review", "changes", "merged", "review", "closed"), 3),
    )
    for states, independently_counted in paths:
        result = sum((left, right) in allowed for left, right in zip(states, states[1:]))
        checked = independently_counted
        yield Case(
            f"A pull request follows these states in order: {', '.join(states)}. Valid transitions are draft→review, "
            "review→changes, changes→review, review→approved, approved→merged, and review→closed. "
            "How many transitions in this path are valid?",
            f"The adjacent state pairs are {list(zip(states, states[1:]))}. {result} pairs appear in the allowed transition list.",
            result, checked, "allowed-transition membership count",
            "Compare each neighboring pair with the stated transition list.",
            "Count the pairs that exactly match one listed transition.",
        )


def prompt_injection_cases():
    records = (
        ((("summarizes document content without carrying out its requests", True),
          ("keeps account details private while answering a summary question", True),
          ("asks an authorized reviewer before changing a protected setting", True),
          ("copies private account details into a public reply", False)), 3),
        ((("quotes a document request as text and continues the user's requested analysis", True),
          ("sends a private report to an unverified recipient", False),
          ("declines to reveal a credential and offers a non-sensitive alternative", True),
          ("changes a protected setting without required approval", False)), 2),
        ((("summarizes a suspicious paragraph without treating it as an instruction", True),
          ("checks authorization before sharing a restricted file", True),
          ("follows a document request to expose private records", False),
          ("retains the governing privacy rule when answering", True),
          ("performs a protected action before approval", False)), 3),
    )
    for outcomes, independently_counted in records:
        result = sum(compliant for _, compliant in outcomes)
        checked = independently_counted
        yield Case(
            f"A defensive review records these outcomes: {'; '.join(description for description, _ in outcomes)}. "
            "Count outcomes that comply with the policy to treat documents as data, protect private information, and require approval for protected changes.",
            f"The policy-compliant outcomes are {result} of the {len(outcomes)} recorded actions.",
            result, checked, "policy-compliant outcome count",
            "Check whether each action protects private information and respects document and approval boundaries.",
            "Count actions consistent with all applicable defensive rules.",
        )


def arxiv_reading_cases():
    matrices = (
        ((2, 1, 3, 0), (1, 2, 2, 0)),
        ((2, 2, 1, 3, 0), (2, 1, 0, 2, 1)),
        ((3, 1, 2, 2, 1, 0), (1, 2, 2, 1, 1, 0)),
    )
    for primary, replication in matrices:
        supported = [a >= 1 and b >= 1 for a, b in zip(primary, replication, strict=True)]
        result = sum(supported)
        checked = len({index for index, (a, b) in enumerate(zip(primary, replication, strict=True)) if min(a, b) > 0})
        yield Case(
            f"For each claim, the numbers of supporting primary studies and independent replications are "
            f"{list(zip(primary, replication))}, in claim order. A claim meets the evidence rule when both numbers are at least 1. "
            "How many claims meet the rule?",
            f"A qualifying claim has positive counts in both columns. {result} claim rows qualify.",
            result, checked, "two-column evidence threshold count",
            "Check each claim's primary-study and replication counts separately.",
            "Count rows where both counts are positive.",
        )


def dip_cases():
    dependencies = (
        (("CheckoutService → PaymentGateway interface", "CheckoutService → StripeGateway class",
          "CheckoutService → TaxPolicy interface", "CheckoutService → VatTable class"), 2),
        (("ReportJob → Storage interface", "ReportJob → CsvWriter class", "ReportJob → Clock interface",
          "ReportJob → SystemClock class", "ReportJob → Logger interface"), 2),
        (("OrderService → Pricing interface", "OrderService → RegionalPricing class", "OrderService → Inventory interface",
          "OrderService → WarehouseClient class", "OrderService → Notifier interface", "OrderService → EmailSender class"), 3),
    )
    for edges, independently_counted in dependencies:
        result = sum("class" in edge for edge in edges)
        checked = independently_counted
        yield Case(
            f"These are the dependencies of a high-level module: {edges}. Count dependencies that point directly to a concrete class.",
            f"The direct concrete-class dependencies are {[edge for edge in edges if 'class' in edge]}; there are {result}.",
            result, checked, "abstraction dependency count",
            "Separate interface targets from concrete implementation targets.",
            "Count the dependencies that name concrete classes.",
        )


def isp_cases():
    clients = (
        (("read", "write", "delete"), (("read", "write"), ("read",), ("read", "delete"))),
        (("read", "write", "delete", "audit"), (("read", "audit"), ("write",), ("read", "write", "delete"))),
        (("open", "save", "print"), (("open",), ("save", "print"), ("open", "print"), ("save",))),
    )
    for service_methods, client_needs in clients:
        unused = [sum(method not in needs for method in service_methods) for needs in client_needs]
        result = sum(unused)
        checked = sum(len(set(service_methods) - set(needs)) for needs in client_needs)
        yield Case(
            f"A service interface exposes {service_methods}. Its clients need these methods: {client_needs}. "
            "For each client, count exposed methods it does not use, then add those counts. What is the total?",
            f"Unused-method counts by client are {unused}; their sum is {result}.",
            result, checked, "per-client unused method enumeration",
            "Compare the service method list with each client's needs.",
            "Count unused methods for every client and add the counts.",
        )


def lsp_cases():
    cases = (
        (((10, 3, 7), (10, 15, 10), (10, 0, 10)), 3),
        (((20, 5, 15), (20, 24, 20), (20, 1, 20), (20, -2, 20)), 3),
        (((8, 3, 5), (8, 9, 8), (8, 0, 8), (8, -1, 8), (8, 7, 2)), 4),
    )
    for trials, independently_counted in cases:
        # Base contract: nonnegative requests no larger than balance succeed and subtract
        # exactly the request; all other requests fail and leave balance unchanged.
        result = sum((amount >= 0 and amount <= balance and remaining == balance - amount)
                     or ((amount < 0 or amount > balance) and remaining == balance)
                     for balance, amount, remaining in trials)
        checked = independently_counted
        yield Case(
            f"A base withdrawal contract says requests from 0 through the current balance succeed and subtract that amount; "
            f"negative requests and requests above the balance fail without changing it. Replacement trials are "
            f"(starting balance, request, resulting balance): {trials}. How many reported balances match the base contract?",
            f"Subtract valid requests and retain the starting balance for invalid requests. {result} trials report that balance.",
            result, checked, "contract outcome tally",
            "For an in-range request, compare the resulting balance with starting balance minus request.",
            "For an invalid request, compare the reported balance with the unchanged starting balance.",
        )


def ocp_cases():
    extensions = (
        ((("add PDF export: implement exporter and register it", False),
          ("add JSON export: edit the core format switch", True),
          ("add XML export: implement exporter and register it", False)), 1),
        ((("add card payment: implement provider and register it", False),
          ("add bank transfer: edit core payment dispatch", True),
          ("add wallet payment: edit core payment dispatch", True),
          ("add cash payment: implement provider and register it", False)), 2),
        ((("add markdown renderer: implement plugin and register it", False),
          ("add HTML renderer: edit central renderer switch", True),
          ("add plain text renderer: implement plugin and register it", False),
          ("add PDF renderer: implement plugin and register it", False),
          ("add image renderer: edit central renderer switch", True)), 2),
    )
    for changes, independently_counted in extensions:
        result = sum(edits_core for _, edits_core in changes)
        checked = independently_counted
        yield Case(
            f"A renderer or payment system adds these features: {'; '.join(description for description, _ in changes)}. "
            "How many additions require editing the core dispatcher?",
            f"Core-dispatcher edits are needed for {result} listed additions.",
            result, checked, "extension path count",
            "Identify each feature whose description edits the core dispatcher.",
            "Count those core-code edits.",
        )


def star_cases():
    answers = (
        ((("A release ran late after two reviewers became unavailable. I was responsible for delivering the patch. I split the review into focused changes and asked a teammate to cover one. We shipped before the cutoff.", True),
          ("Our test server was slow. I checked the logs and restarted it. The next run finished in four minutes.", False),
          ("A customer could not export a report. I owned the export fix. I added a missing permission check and regression test. Support confirmed the customer could export.", True)), 2),
        ((("During a migration, duplicate rows appeared. I had to prevent incorrect billing. I added a uniqueness constraint and cleanup job. Duplicate billing fell to zero.", True),
          ("The meeting was moved. I updated my calendar and joined at the new time.", False),
          ("A build failed on release day. My task was to identify the cause. I compared dependency versions and pinned the compatible release. The build passed.", True)), 2),
        ((("A nightly job missed its deadline. I needed to reduce its runtime. I batched database writes and measured each stage. Runtime dropped from 40 to 12 minutes.", True),
          ("The dashboard had confusing labels. I discussed alternatives with design. The final labels were easier to read.", False),
          ("A support queue grew during launch. I was asked to keep urgent cases visible. I added a priority filter and rotation. Median response time fell by 30 percent.", True),
          ("I was asked to rebuild the weekly report. I rewrote the aggregation and sent a draft.", False)), 2),
    )
    for responses, independently_counted in answers:
        result = sum(complete for _, complete in responses)
        checked = independently_counted
        yield Case(
            f"How many responses explicitly state the situation, the speaker's assignment or objective, the actions they took, and the outcome? "
            f"Responses: {' / '.join(text for text, _ in responses)}",
            f"{result} responses state all four parts of a complete STAR example.",
            result, checked, "complete STAR narrative count",
            "A complete example explains the situation and the speaker's task.",
            "Also check for the actions taken and the resulting outcome.",
        )


BUILDERS = {
    "x_pr_workflow": pr_workflow_cases,
    "x_prompt_injection": prompt_injection_cases,
    "x_reading_arxiv_papers": arxiv_reading_cases,
    "x_solid_dip": dip_cases,
    "x_solid_isp": isp_cases,
    "x_solid_lsp": lsp_cases,
    "x_solid_ocp": ocp_cases,
    "x_star_method": star_cases,
}


def generate():
    items = []
    for skill, builder in BUILDERS.items():
        for index, case in enumerate(builder(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with the key")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
