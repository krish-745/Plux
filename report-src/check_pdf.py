"""Checks the rendered report text: every guideline item is covered, no forbidden term appears.
Usage: python report-src/check_pdf.py report/<code>_endterm_report.pdf"""
import re
import sys
import unicodedata

import pypdf

text = " ".join(p.extract_text() or "" for p in pypdf.PdfReader(sys.argv[1]).pages)
text = unicodedata.normalize("NFKC", text)  # undo fi/fl/ff ligatures
flat = re.sub(r"\s+", " ", text.replace(chr(0x2010), "-").replace(chr(0x2011), "-")).lower()

# Guideline s1.4 and the rubric, phrased as the report should say them.
REQUIRED = [
    "architecture", "core models", "data flow", "student profile", "reliability",
    "evidence", "validat", "constraint", "request in a conversation", "memory", "evidence history",
    "plan version", "past decisions", "context management", "context size", "deterministic",
    "survey", "personas", "acceptance criteri", "learning objectives", "learning journey",
    "personalisation strategy", "interest versus grades", "mastery criteria", "success metrics",
    "evaluation process", "trade-off", "prerequisite", "eligibility", "course code",
    "clarifying question", "side question", "prompt injection", "rate limit", "timeout",
    "re-run", "impossible", "override", "goal change", "diagnostic", "grading",
    "question generation", "scalab", "latency", "token",
    "design decision", "strong", "weak", "as of",
]
FORBIDDEN = ["funda", "prototype 1", "prototype_1", "prototype/1.1", "experiments/", "p1_", "funda-p1", "engine2"]

missing = [p for p in REQUIRED if p not in flat]
found = [t for t in FORBIDDEN if t in flat]
print(f"coverage: {len(REQUIRED) - len(missing)}/{len(REQUIRED)}")
for p in missing:
    print(f"  missing: {p}")
for t in found:
    print(f"  FORBIDDEN term in PDF: {t}")
sys.exit(1 if missing or found else 0)
