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
# 6 Dec: a date (14-12-2026, 2026-12-06) read as a phone number and swapped the whole reply for the fallback. Only a
# calendar-valid date not glued to more digits by - / . is set aside (a number after a space, "on 14-12-2026. 3 topics
# left", is fine); the digits around it are still scanned on their own, and "call" next to any 3+ digits still counts.
DATE = re.compile(r"(?<![\d+])(?<!\d[-/.])(?:(\d{1,2})([-/.])(\d{1,2})\2((?:19|20)\d{2}|\d{2})"
                  r"|((?:19|20)\d{2})([-/.])(\d{1,2})\6(\d{1,2}))"
                  r"(?![\d]|[-/.]\d)")


def _date(m: re.Match) -> str:
    day, month = (m[1], m[3]) if m[1] else (m[8], m[7])
    return " " if 1 <= int(day) <= 31 and 1 <= int(month) <= 12 else m.group()


def _phone_run(run: str) -> bool:
    groups = re.findall(r"\d+", run)
    digits = sum(map(len, groups))
    if all(len(g) <= 2 for g in groups) and not re.search(r"[^\d\s]", run.lstrip("+")):
        # 6 Dec: numbers spaced one or two digits apart are a worked example ("insert 12 15 18 21 24 27 into the
        # heap") unless they add up to a mobile number: 10 digits, or 11-12 with a 0 or 91 in front (98 76 54 32 10)
        return ("\n" not in run and all(len(g) == 1 for g in groups)) or digits == 10 or (
            digits in (11, 12) and (groups[0].startswith("0") or groups[0] == "91"))
    return (any(len(g) >= 3 for g in groups) or digits >= 10
            or ("\n" not in run and all(len(g) == 1 for g in groups)))


# 6 Dec: a phone word and two number words only count inside one sentence. A week plan with "call stack", "call
# trees" and "call and return" plus "one-variable" and "in one go" on other lines was swapped for the fallback.
SENTENCE = re.compile(r"[\n!?;]|\.(?:\s|$)")


def _spelled_phone(text: str) -> bool:
    return any(PHONE_WORDS.search(s) and len(NUMBER_WORDS.findall(s)) >= 2 for s in SENTENCE.split(text))


def model_phone(text: str) -> bool:
    """Reject common representations; this is not a complete semantic guarantee."""
    normalized = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    normalized = DATE.sub(_date, normalized)
    return bool(any(_phone_run(m.group()) for m in DIGIT_RUN.finditer(normalized)) or PHONE_LIKE.search(normalized) or
                _spelled_phone(normalized))
