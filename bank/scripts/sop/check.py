"""Check visible structural cues and an upper word limit."""
import re


def structure(text, prompt):
    # shortcut: literal cues miss paraphrases; upgrade when semantic review is available.
    normal = " ".join(text.casefold().split())
    parts = {part: any(re.search(r"(?<!\w)" + re.escape(cue.casefold()) + r"(?!\w)", normal) for cue in cues) for part, cues in prompt["required_parts"].items()}
    words = len(text.split())
    return {"parts": parts, "word_count": words, "within_limit": words <= prompt["word_limit"]}
