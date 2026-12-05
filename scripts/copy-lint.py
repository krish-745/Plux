#!/usr/bin/env python3
"""Copy lint for Plux's in-product strings (R-158, COPY-03).

The mechanical half of the copy check. The rules come from
docs/prd_v2/research/05b_copy_voice.md section 8.4 and 8.5. Taste (does it
sound like Plux, is it good enough to ship) is the copy-voice skill's job, not this
script's.

Input: copy decks in JSONL, one string per line (optional "fixed": numbers
that are product rules, not student data):
  {"id": "nb.saved", "moment": "celebration", "lang": "en", "text": "Saved. +1 in your DS notebook."}
moment is one of: celebration, teaching, miss, plan, empty, loading, serious,
error, button, label, plux (any other line Plux says).
lang is en or hinglish (default en).

Usage:
  scripts/copy-lint.py deck.jsonl [more.jsonl]   lint; exit 1 on any error
  scripts/copy-lint.py --self-test               prove each rule still fires
Warnings print but never fail the build.
"""
import json
import re
import sys

MOMENTS = {"celebration", "teaching", "miss", "plan", "empty", "loading",
           "serious", "error", "button", "label", "plux"}
NO_BANG = {"teaching", "miss", "plan", "serious", "error", "button", "label"}
MAX_WORDS = {"button": 4, "label": 8, "celebration": 22, "miss": 22,
             "empty": 16, "loading": 8, "error": 18, "serious": 25,
             "teaching": 30, "plan": 32, "plux": 30}

# Rules 6, 8, 9 of section 8.4, plus colour-copy.md.
BANNED = [
    r"\boops\b", r"happy to help", r"at your service", r"just an ai",
    r"i missed you", r"always here for you", r"i need you", r"don'?t give up",
    r"falling behind", r"last chance", r"\bhurry\b", r"are you sure",
    r"i hope (that|this) helps", r"don'?t worry", r"\busers?\b",
    r"great job!?$", r"amazing!", r"awesome!", r"you'?ll lose",
    r"before it'?s too late", r"plux (thinks|says|wants|feels)",
    r"as an ai", r"\bsorry\b.*\bai\b",
]
VAGUE_BUTTONS = re.compile(r"^(ok|okay|yes|no|submit|click here|go|done)\.?$", re.I)
# Rule 10: Plux is feminine; the student's gender is unknown.
HI_PLUX_MASC = re.compile(r"\bmain\b[^.?!]*\b(raha|gaya|sakta|karta|samjhata|deta|leta|chahta)\b", re.I)
HI_STUDENT_GENDER = re.compile(r"\b(tum|aap)\b[^.?!]*\b(gaye|gayi|sakte|sakti|thake|thaki|rahe|rahi)\b", re.I)
DASHES = re.compile("[–—]")
# Rule 12: numbers come from code. A digit outside {braces} is an error unless allowed.
# Global allow-list: fixed product values only. A string with another fixed
# number lists it in "fixed", e.g. {"fixed": ["2"], ...} for "2 questions".
ALLOWED_NUMBERS = {"404", "1947", "1.2", "1.3", "1.5"}


def check(item):
    """Return (errors, warnings) for one deck line."""
    errs, warns = [], []
    text = item.get("text", "")
    moment = item.get("moment", "")
    lang = item.get("lang", "en")
    low = text.lower().strip()
    if moment not in MOMENTS:
        errs.append(f"unknown moment {moment!r}")
    bangs = text.count("!")
    if bangs > 1:
        errs.append("more than one '!' (rule 5)")
    if bangs and moment in NO_BANG:
        errs.append(f"'!' in a {moment} string (rule 5: celebrations only)")
    for pat in BANNED:
        if re.search(pat, low):
            errs.append(f"banned phrase /{pat}/ (rules 6, 8, 9)")
    if DASHES.search(text):
        errs.append("em or en dash (house style)")
    bare = re.sub(r"\{[^}]*\}", "", text)
    bare = re.sub(r"\+1\b", "", bare)  # the "+1" motif (section 8.2)
    for num in re.findall(r"\d+(?:\.\d+)?", bare):
        if num not in ALLOWED_NUMBERS and num not in item.get("fixed", []):
            errs.append(f"hard-coded number {num} (rule 12: code fills numbers)")
    if lang == "hinglish":
        if HI_PLUX_MASC.search(text):
            errs.append("Plux speaks of herself in the masculine (rule 10)")
        if HI_STUDENT_GENDER.search(text):
            errs.append("guesses the student's gender (rule 10)")
    if moment in {"button", "label"}:
        if re.search(r"\b(i|i'm|i'll|i've|my|me)\b", low):
            errs.append(f"'I' in a {moment}; only Plux's own lines use first person (rule 3)")
        if moment == "button" and VAGUE_BUTTONS.match(low):
            errs.append("vague button; start with a verb and name the object (rule 11)")
    words = len(re.findall(r"\S+", text))
    if moment in MAX_WORDS and words > MAX_WORDS[moment]:
        errs.append(f"{words} words; a {moment} string stays under {MAX_WORDS[moment] + 1}")
    for sent in re.split(r"(?<=[.?!])\s+", text):
        if len(sent.split()) > 16:
            warns.append("a sentence over 16 words; two short beat one long (rule 4)")
            break
    if moment == "miss" and re.search(r"\b(wrong|incorrect|failed)\b", low) and not re.search(r"\b(right|goes|is|was)\b", low):
        warns.append("a miss that names the failure but not the fix (lead with the fact)")
    return errs, warns


def lint(paths):
    n_err = n_warn = n = 0
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            for ln, raw in enumerate(fh, 1):
                if not raw.strip() or raw.lstrip().startswith("#"):
                    continue
                n += 1
                try:
                    item = json.loads(raw)
                except json.JSONDecodeError as e:
                    print(f"{path}:{ln}: not JSON ({e})")
                    n_err += 1
                    continue
                errs, warns = check(item)
                tag = item.get("id", f"line {ln}")
                for e in errs:
                    print(f"{path}:{ln}: ERROR {tag}: {e}")
                for w in warns:
                    print(f"{path}:{ln}: warn  {tag}: {w}")
                n_err += len(errs)
                n_warn += len(warns)
    print(f"copy-lint: {n} strings, {n_err} errors, {n_warn} warnings")
    return 1 if n_err else 0


SELF_TEST = [
    ({"moment": "error", "text": "Oops! Something broke."}, 2),
    ({"moment": "celebration", "text": "Proven!! Nice."}, 1),
    ({"moment": "button", "text": "OK"}, 1),
    ({"moment": "button", "text": "Save my note"}, 1),
    ({"moment": "plux", "text": "I missed you — come back."}, 2),
    ({"moment": "plan", "text": "You have {d} days left, hurry."}, 1),
    ({"moment": "plux", "lang": "hinglish", "text": "Main samjhata hoon."}, 1),
    ({"moment": "plux", "lang": "hinglish", "text": "Tum thak gaye ho?"}, 1),
    ({"moment": "plux", "text": "Plux thinks you should rest."}, 1),
    ({"moment": "celebration", "text": "+1 proven, {mins} minutes in. Good start."}, 0),
    ({"moment": "plux", "lang": "hinglish", "text": "Chalo, main ise alag tarike se samjhati hoon."}, 0),
    ({"moment": "button", "text": "Start, {mins} min"}, 0),
    ({"moment": "plan", "text": "I moved Databases up to Sem 5"}, 1),
    ({"moment": "plux", "fixed": ["2"], "text": "I added 2 questions to tomorrow's deck."}, 0),
]


def self_test():
    bad = 0
    for item, want in SELF_TEST:
        got = len(check(item)[0])
        if got != want:
            bad += 1
            print(f"self-test FAIL: {item['text']!r} gave {got} errors, wanted {want}: {check(item)[0]}")
    print(f"copy-lint self-test: {len(SELF_TEST) - bad} of {len(SELF_TEST)} pass")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    sys.exit(self_test() if args == ["--self-test"] else lint(args))
