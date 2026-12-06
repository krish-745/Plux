"""Conservative checks for contact numbers in model-written text."""
import re
import unicodedata

# A run of 6+ digits joined by spaces or punctuation counts when it has a 3+ digit group (98765 43210, 022-2576-7000,
# even split over lines), has 10+ digits in all (98 76 54 32 10), or is spelled one digit at a time on one line: a worked example's numbers ("insert 10, 20
# and 30") or an ASCII tree drawn over several lines is not a phone number (6 Dec: a BST lesson was being dropped).
DIGIT_RUN = re.compile(r"(?<!\w)\+?\d(?:[\s()./\-]*\d){5,}(?!\w)")
PHONE_LIKE = re.compile(
    r"(?:\b(?:zero|one|two|three|four|five|six|seven|eight|nine|oh)\b[\s,.-]*){3,}"
    r"|\b(?:call|dial|helpline|phone|hotline|ambulance|emergency)\b[^!?\n]*?\b\d(?:[\s()./\-]*\d){2,4}\b"
    r"|\b\d(?:[\s()./\-]*\d){2,4}\b[^!?\n]*?\b(?:call|dial|helpline|phone|hotline|ambulance|emergency)\b",
    re.I,
)
PHONE_WORDS = re.compile(r"\b(?:call|dial|helpline|phone|telephone|hotline|ambulance|emergency)\b", re.I)
NUMBER_WORDS = re.compile(
    r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand)\b", re.I
)


def _phone_run(run: str) -> bool:
    groups = re.findall(r"\d+", run)
    return (any(len(g) >= 3 for g in groups) or sum(map(len, groups)) >= 10
            or ("\n" not in run and all(len(g) == 1 for g in groups)))


def model_phone(text: str) -> bool:
    """Reject common representations; this is not a complete semantic guarantee."""
    normalized = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    return bool(any(_phone_run(m.group()) for m in DIGIT_RUN.finditer(normalized)) or PHONE_LIKE.search(normalized) or
                (PHONE_WORDS.search(normalized) and len(NUMBER_WORDS.findall(normalized)) >= 2))
