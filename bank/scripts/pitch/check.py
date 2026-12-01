"""Report pitch sections suggested by literal cues, not their quality."""
import re

CUES = {
    "problem": ("problem", "pain point"),
    "customer": ("customer", "user", "buyer"),
    "solution": ("solution", "product", "service"),
    "traction_or_evidence": ("traction", "evidence", "pilot"),
    "business_model": ("business model", "revenue", "pricing"),
    "ask": ("ask", "seeking", "raising"),
}


def covers_parts(pitch_text):
    # shortcut: literal cues miss paraphrases; upgrade when semantic review is available.
    text = " ".join(pitch_text.casefold().split())
    return {part: any(re.search(r"(?<!\w)" + re.escape(cue) + r"(?!\w)", text) for cue in cues) for part, cues in CUES.items()}
