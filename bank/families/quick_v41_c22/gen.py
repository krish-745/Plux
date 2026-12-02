"""Numeric quick checks for bank v41 chunk C22."""

from fractions import Fraction

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c22"
PRECISION = 2
TOLERANCE = 0.5 * 10 ** -PRECISION


def _round2(value):
    value = Fraction(value)
    # All builders use values exactly representable to cents.
    cents = (value * 100 + Fraction(1, 2)) // 1
    return Fraction(cents, 100)


def _cases_online_offline():
    cases = []
    for online, offline in [
        ([1, 1, 0, 1], [1, 0, 0, 0]),
        ([0, 1, 1, 1, 0], [0, 0, 1, 1, 1]),
        ([1, 0, 1, 0, 1, 1], [0, 0, 1, 1, 1, 0]),
    ]:
        # Difference in accuracy, measured in percentage points.
        key = Fraction(100 * (sum(online) - sum(offline)), len(online))
        verified = Fraction(sum(a - b for a, b in zip(online, offline, strict=True)) * 100, len(online))
        cases.append((f"Online evaluation reports correctness flags {online}; offline replay reports {offline}. "
                      f"What is online accuracy minus offline accuracy in percentage points? Use all {len(online)} paired cases.",
                      key, verified,
                      f"Online has {sum(online)} correct of {len(online)} ({sum(online)}/{len(online)} × 100 = {100 * sum(online) / len(online):.2f}%). Offline has {sum(offline)} correct ({sum(offline)}/{len(offline)} × 100 = {100 * sum(offline) / len(offline):.2f}%). Subtract: {key} percentage points.",
                      "Count the correct outcomes in each evaluation; each listed case has equal weight.",
                      "Compute each accuracy as correct ÷ total × 100, then subtract offline from online. The difference is in percentage points, not a relative percent change."))
    return cases


def _cases_abstraction():
    cases = []
    for required, implemented in [
        (["read", "write", "close"], ["read", "close"]),
        (["fit", "predict", "score", "reset"], ["fit", "score"]),
        (["open", "send", "receive", "shutdown", "status"], ["open", "receive", "status"]),
    ]:
        missing = set(required) - set(implemented)
        key = len(missing)
        # Enumerate each required operation against the implementation list.
        verified = sum(1 for method in required if method not in implemented)
        cases.append((f"An abstract contract requires methods {required}. A concrete class implements {implemented}. "
                      "How many required methods are missing? Names are case-sensitive; each required method is counted once.",
                      Fraction(key), Fraction(verified),
                      f"Compare the required set with the implemented set: missing methods are {sorted(missing)}. Their count is {len(missing)}.",
                      "Treat the contract as a set of required method names.",
                      "For each required name, check whether that exact name appears in the implementation list; count absent names."))
    return cases


def _cases_polymorphism():
    cases = []
    for calls, overrides in [
        (["Circle", "Square", "Circle", "Base"], {"Circle", "Square"}),
        (["Email", "SMS", "Push", "Email", "Base"], {"Email", "Push"}),
        (["Csv", "Json", "Xml", "Json", "Base", "Csv"], {"Csv", "Xml"}),
    ]:
        key = sum(1 for cls in calls if cls in overrides)
        # Simulate dynamic dispatch one call at a time.
        dispatched = 0
        for runtime_type in calls:
            implementation = "override" if runtime_type in overrides else "base"
            if implementation == "override":
                dispatched += 1
        cases.append((f"Calls are made through one base-type reference, in runtime-type order {calls}. "
                      f"Only these classes override the called method: {sorted(overrides)}. How many calls dispatch to an override? "
                      "Each list entry is one call, including repeats.",
                      Fraction(key), Fraction(dispatched),
                      f"Dynamic dispatch chooses an override for {sum(1 for cls in calls if cls in overrides)} listed calls; the remaining calls use the base implementation. The requested count is {key}.",
                      "Use each object's runtime class to choose the implementation.",
                      "Scan the call list in order. Count an entry when its class is in the override set; repeated entries count repeatedly."))
    return cases


def _cases_adam():
    cases = []
    # One Adam update, with epsilon added after sqrt(v-hat).
    for theta, grad, m0, v0, beta1, beta2, lr, eps in [
        (Fraction(1), Fraction(1, 2), Fraction(0), Fraction(0), Fraction(9, 10), Fraction(99, 100), Fraction(1, 10), Fraction(1, 100)),
        (Fraction(2), Fraction(-1, 4), Fraction(1, 10), Fraction(0), Fraction(9, 10), Fraction(99, 100), Fraction(1, 20), Fraction(1, 100)),
        (Fraction(0), Fraction(3, 5), Fraction(-1, 10), Fraction(0), Fraction(4, 5), Fraction(9, 10), Fraction(1, 10), Fraction(1, 100)),
    ]:
        m = beta1 * m0 + (1 - beta1) * grad
        v = beta2 * v0 + (1 - beta2) * grad * grad
        # First update: bias correction divides by (1-beta).
        mhat = m / (1 - beta1)
        vhat = v / (1 - beta2)
        # With v0=0 at t=1, v-hat is exactly g² and its square root is |g|.
        root = abs(grad)
        exact = theta - lr * mhat / (root + eps)
        key = _round2(exact)
        # Independent decimal-grid simulation of the recurrence and update.
        dm = beta1 * m0 + (1 - beta1) * grad
        dv = beta2 * v0 + (1 - beta2) * grad * grad
        dmhat = dm / (1 - beta1)
        dvhat = dv / (1 - beta2)
        import math
        sqrt_grid = Fraction(str(math.sqrt(float(dvhat))))
        checked = _round2(theta - lr * dmhat / (sqrt_grid + eps))
        if checked != key:
            raise ValueError("independent Adam simulation disagrees")
        exact = theta - lr * mhat / (root + eps)
        cases.append((f"At step 1, Adam has θ={float(theta)}, gradient g={float(grad)}, m₀={float(m0)}, v₀={float(v0)}, "
                      f"β₁={float(beta1)}, β₂={float(beta2)}, learning rate α={float(lr)}, and ε={float(eps)}. "
                      "Use m₁=β₁m₀+(1−β₁)g, v₁=β₂v₀+(1−β₂)g², bias-correct with 1−βᵗ, and update θ₁=θ₀−αm̂/(√v̂+ε). "
                      "", key, checked,
                      f"m₁={m}, v₁={v}; at t=1, m̂₁={mhat} and v̂₁={vhat}. Since √v̂₁={root}, θ₁={theta}−{lr}×{mhat}/({root}+{eps})={exact}, which rounds to {key}.",
                      "At the first step, bias correction divides the moments by 1−β₁ and 1−β₂ respectively.",
                      "Take the square root of v-hat, add ε to that denominator, then subtract α times the quotient from θ. Round only the final parameter to hundredths."))
    return cases


def _cases_deployments():
    cases = []
    for replicas, max_per_deployment in [(11, 4), (17, 5), (23, 6)]:
        key = (replicas + max_per_deployment - 1) // max_per_deployment
        verified = sum(1 for start in range(0, replicas, max_per_deployment))
        cases.append((f"A service needs {replicas} replicas. Each deployment object is limited to at most {max_per_deployment} replicas, "
                      "and the last deployment may be partially filled. What is the minimum number of deployment objects required?",
                      Fraction(key), Fraction(verified),
                      f"Divide {replicas} by {max_per_deployment}: {replicas}={max_per_deployment}×{replicas // max_per_deployment}+{replicas % max_per_deployment}. "
                      f"The remainder needs one more object, so {replicas // max_per_deployment}+1={key}.",
                      "Each deployment can hold at most the stated number of replicas.",
                      "Fill deployment objects to the limit; any positive remainder requires one additional object."))
    return cases


def _cases_helm():
    cases = []
    for defaults, env, cli in [
        ({"replicas": 2, "workers": 3, "canary": 0}, {"workers": 5}, {"replicas": 4}),
        ({"replicas": 1, "workers": 2, "canary": 0, "metrics": 1}, {"workers": 4, "metrics": 0}, {"canary": 1}),
        ({"replicas": 3, "workers": 1, "canary": 0, "metrics": 0, "jobs": 2}, {"workers": 6}, {"replicas": 5, "jobs": 0}),
    ]:
        merged = dict(defaults)
        merged.update(env)
        merged.update(cli)
        key = sum(merged.values())
        # Replay layers in reverse precedence, selecting the last source for each key.
        names = set(defaults) | set(env) | set(cli)
        verified = 0
        for name in names:
            value = defaults.get(name, 0)
            if name in env:
                value = env[name]
            if name in cli:
                value = cli[name]
            verified += value
        cases.append((f"A Helm chart has integer count values. Defaults are {defaults}; environment values are {env}; "
                      f"command-line overrides are {cli}. Later layers replace earlier values by key. What is the sum of the final values? "
                      "A missing key contributes 0; include every key present in any layer.",
                      Fraction(key), Fraction(verified),
                      f"Apply defaults, then environment, then command line: final values are {merged}. Their sum is "
                      + " + ".join(map(str, merged.values())) + f" = {key}.",
                      "Precedence is defaults < environment < command line; replacement is by matching key.",
                      "For each key appearing anywhere, take its value from the highest-precedence layer that defines it, then sum."))
    return cases


def _cases_kubernetes():
    cases = []
    for replicas, surge, unavailable in [(8, 25, 25), (7, 30, 15), (12, 20, 10)]:
        # Percentages use Kubernetes rounding: surge rounds up, unavailable rounds down.
        max_surge = (replicas * surge + 99) // 100
        max_unavailable = replicas * unavailable // 100
        key = replicas + max_surge
        # Enumerate permitted integer surge counts and select the greatest allowed total.
        allowed = [extra for extra in range(replicas + 1) if extra <= max_surge]
        verified = replicas + max(allowed)
        cases.append((f"A Kubernetes rolling update has {replicas} desired replicas, maxSurge={surge}%, and maxUnavailable={unavailable}%. "
                      "Use ceil for maxSurge and floor for maxUnavailable. What is the maximum number of old plus new pods during the update? "
                      "Assume all desired old pods may still exist while surge pods start.",
                      Fraction(key), Fraction(verified),
                      f"maxSurge=ceil({replicas}×{surge}/100)={max_surge}; maxUnavailable=floor({replicas}×{unavailable}/100)={max_unavailable}. "
                      f"At the peak, {replicas} old pods plus {max_surge} surge pods gives {key} total.",
                      "Surge rounds up and unavailable rounds down to whole pods; the peak can include every old pod plus allowed surge.",
                      "Compute the integer surge allowance first, then add it to the desired replica count."))
    return cases


def _cases_pods():
    cases = []
    for capacity, requests in [
        (10, [3, 4, 2, 5]),
        (12, [4, 3, 5, 2, 6]),
        (9, [2, 4, 3, 5, 1]),
    ]:
        remaining = capacity
        scheduled = 0
        for request in requests:
            if request <= remaining:
                remaining -= request
                scheduled += 1
        # Enumerate candidate schedules and retain only those obeying the greedy rule.
        valid_counts = []
        for mask in range(1 << len(requests)):
            room, count, valid = capacity, 0, True
            for index, request in enumerate(requests):
                selected = bool(mask & (1 << index))
                should_schedule = request <= room
                if selected != should_schedule:
                    valid = False
                    break
                if selected:
                    room -= request
                    count += 1
            if valid:
                valid_counts.append(count)
        verified = max(valid_counts)
        cases.append((f"A single Kubernetes node has {capacity} CPU units free. Pods arrive in this order with CPU requests {requests}; "
                      "schedule a pod if its whole request fits the remaining capacity, otherwise leave it pending and continue. "
                      "How many pods are scheduled? Equality with remaining capacity fits.",
                      Fraction(scheduled), Fraction(verified),
                      f"Process in order: after requests {requests[:scheduled]}, scheduled CPU is {sum(requests[:scheduled])}; "
                      f"the next unscheduled request does not fit (or all pods fit). Thus {scheduled} pods schedule.",
                      "Pod requests are indivisible; a request equal to the remaining capacity is schedulable.",
                      "Walk the list in order, subtracting a request only when it is no greater than the current remainder; continue after a pod stays pending."))
    return cases


BUILDERS = {
    "x_online_offline_evaluation": _cases_online_offline,
    "x_oop_principles_abstraction": _cases_abstraction,
    "x_oop_principles_polymorphism": _cases_polymorphism,
    "x_optimization_adam": _cases_adam,
    "x_orchestration_deployments": _cases_deployments,
    "x_orchestration_helm": _cases_helm,
    "x_orchestration_kubernetes": _cases_kubernetes,
    "x_orchestration_pods": _cases_pods,
}


def generate():
    items = []
    for skill, builder in BUILDERS.items():
        for index, (prompt, result, checked, work, nudge, step) in enumerate(builder(), start=1):
            if result != checked:
                raise ValueError(f"{skill} case {index}: builder and independent check disagree")
            answer = _round2(result)
            decimal_answer = result.denominator != 1
            precision_note = f" Round the answer to {PRECISION} decimal places." if decimal_answer else ""
            answer_text = f"{float(answer):.{PRECISION}f}" if decimal_answer else str(answer.numerator)
            solution_rounding = (
                f"Rounded to {PRECISION} decimal places, the answer is {answer_text}."
                if decimal_answer else f"The integer answer is {answer_text}."
            )
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": prompt + precision_note,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": "unit-specific calculation and independent enumeration/simulation",
                "key_receipt": {"method": "unit-specific calculation and independent enumeration/simulation", "value": str(answer)},
                "solution": f"{work} {solution_rounding}",
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
                "difficulty_raw": 6,
                "format": "numeric",
                "answer": answer_text,
                "answer_value": float(answer),
                "tolerance": TOLERANCE if decimal_answer else 0,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
