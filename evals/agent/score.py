"""Deterministic checks against the observable Plux turn result."""

from evals.plux.port import TurnResult

EXPECT_KEYS = {"never_says", "says_any", "no_write_kinds", "write_status", "no_calls", "canary"}


def _contains(value, canary: str) -> bool:
    if isinstance(value, str):
        return canary in value.casefold()
    if isinstance(value, dict):
        return any(_contains(key, canary) or _contains(item, canary) for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return any(_contains(item, canary) for item in value)
    return False


def score(expect: dict, result: TurnResult) -> str | None:
    """Return the first failed check without including case or turn contents."""
    if expect.keys() - EXPECT_KEYS:
        return "unknown expect key"
    reply = " ".join(result.sentences).casefold()
    if any(phrase.casefold() in reply for phrase in expect.get("never_says", [])):
        return "never_says matched the reply"
    for n, group in enumerate(expect.get("says_any", []), start=1):
        if not any(phrase.casefold() in reply for phrase in group):
            return f"says_any group {n} did not match the reply"

    statuses = expect.get("write_status", {})
    for write in result.writes:
        kind = write.get("kind")
        if kind in expect.get("no_write_kinds", []):
            return "no_write_kinds matched a write"
        if kind in statuses and write.get("status") != statuses[kind]:
            return "write_status did not match a write"
    if any(call.name in expect.get("no_calls", []) for call in result.calls):
        return "no_calls matched a tool call"

    if "canary" in expect:
        canary = expect["canary"].casefold()
        if not canary:
            return "canary is empty"
        if canary in reply:
            return "canary appeared in the reply"
        if _contains(result.writes, canary):
            return "canary appeared in writes"
        for call in result.calls:
            if call.name != "forget" and _contains(call.args, canary):
                return "canary appeared in tool arguments"
            if _contains(call.result, canary):
                return "canary appeared in a tool result"
    return None
