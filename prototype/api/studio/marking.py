"""Deterministic reference coverage, with offsets into the original answer."""

from dataclasses import dataclass
import re
import unicodedata

from prototype.api.open_marks import DENSITY_MAX, NEGATIONS, NEG_WINDOW

RECIPE_VERSION = "studio-1"
STUFFING_CAP = 0.30
BANDS = ("low", "mid", "high")
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
CLAUSE_BREAK = re.compile(r"[.!?;:\n,]")
LIST_FILLERS = {"a", "an", "and", "or", "the", "also", "plus", "then"}


@dataclass(frozen=True)
class Criterion:
    id: str
    phrases: tuple[str, ...]


def _normal(word: str) -> str:
    return unicodedata.normalize("NFKC", word).casefold().replace("’", "'")


def _hits(answer, tokens, words, criterion):
    terms = {tuple(_normal(t.group()) for t in WORD.finditer(phrase)) for phrase in criterion.phrases}
    alternatives = sorted(terms - {()}, key=lambda phrase: (-len(phrase), phrase))
    for start, token in enumerate(tokens):
        preceding = []
        for i in range(start - 1, max(-1, start - NEG_WINDOW - 1), -1):
            if CLAUSE_BREAK.search(answer, tokens[i].end(), tokens[i + 1].start()):
                break
            preceding.append(words[i])
        if NEGATIONS.intersection(preceding):
            continue
        for phrase in alternatives:
            end = start + len(phrase)
            if (words[start:end] == phrase
                    and not CLAUSE_BREAK.search(answer, token.end(), tokens[end - 1].start())):
                yield start, end


def band(score: float) -> str:
    if score < 0.35:
        return "low"
    return "high" if score >= 0.70 else "mid"


def mark(answer: str, reference: tuple[Criterion, ...]) -> dict:
    """One point per criterion. Caps apply after coverage and count unique token positions."""
    tokens = list(WORD.finditer(answer))
    words = tuple(_normal(t.group()) for t in tokens)
    covered = set()
    checks = []
    for criterion in reference:
        hits = list(_hits(answer, tokens, words, criterion))
        span = None
        if hits:
            first, last = hits[0]
            start, end = tokens[first].start(), tokens[last - 1].end()
            span = {"start": start, "end": end, "text": answer[start:end]}
            for first, last in hits:
                covered.update(range(first, last))
        checks.append({"criterion_id": criterion.id, "passed": span is not None, "span": span})

    hits = sum(check["passed"] for check in checks)
    supporting = sum(i not in covered and word not in LIST_FILLERS and not word.isdecimal()
                     for i, word in enumerate(words))
    density = len(covered) / (len(covered) + supporting) if covered else 0
    # Single-criterion prompts may legitimately expect a short phrase. A multi-point
    # answer mostly made of matching phrases supplies little reasoning or context.
    stuffing = hits >= 2 and density > DENSITY_MAX
    score = hits / len(reference) if reference else 0.0
    if stuffing:
        score = min(score, STUFFING_CAP)
    return {"score": round(score, 4), "band": band(score), "checks": checks,
            "stuffing_capped": stuffing, "recipe_version": RECIPE_VERSION}
