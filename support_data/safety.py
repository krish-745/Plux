"""Conservative checks for contact numbers in model-written text."""
import re
import unicodedata

PHONE_LIKE = re.compile(
    r"(?<!\w)\+?\d(?:[\s()./\-]*\d){5,}(?!\w)"
    r"|(?:\b(?:zero|one|two|three|four|five|six|seven|eight|nine|oh)\b[\s,.-]*){3,}"
    r"|\b(?:call|dial|helpline|phone|hotline|ambulance|emergency)\b[^!?\n]*?\b\d(?:[\s()./\-]*\d){2,4}\b"
    r"|\b\d(?:[\s()./\-]*\d){2,4}\b[^!?\n]*?\b(?:call|dial|helpline|phone|hotline|ambulance|emergency)\b",
    re.I,
)
PHONE_WORDS = re.compile(r"\b(?:call|dial|helpline|phone|telephone|hotline|ambulance|emergency)\b", re.I)
NUMBER_WORDS = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand)\b", re.I
)


def model_phone(text: str) -> bool:
    """Reject common representations; this is not a complete semantic guarantee."""
    normalized = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    return bool(PHONE_LIKE.search(normalized) or
                (PHONE_WORDS.search(normalized) and len(NUMBER_WORDS.findall(normalized)) >= 2))
