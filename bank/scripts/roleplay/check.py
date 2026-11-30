"""Surface-level coverage for role-play transcripts."""
import re


def covered(brief, transcript):
    # shortcut: literal cues miss paraphrases; upgrade when semantic review is available.
    text = " ".join(transcript.casefold().split())
    return {p["id"]: any(re.search(r"(?<!\w)" + re.escape(t.casefold()) + r"(?!\w)", text) for t in p["triggers"]) for p in brief["points"]}


def score(brief, transcript):
    flags = covered(brief, transcript)
    return sum(flags.values()) / len(flags) if flags else 0.0
