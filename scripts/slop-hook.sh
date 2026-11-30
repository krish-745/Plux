#!/usr/bin/env bash
# Claude Code PostToolUse hook (Edit|Write|MultiEdit): the anti-slop floor, applied to every UI edit.
# Rules come from .claude/skills/impeccable/reference/craft-floor.md ("Refuse"). This is our own copy of the
# mechanical checks, because impeccable's launcher downloads a binary and we never run it (memory: skill-install-safety).
# It lints only the text of the edit, so old code never nags. Exit 2 puts the findings in front of the agent.
# Silence a line on purpose with "slop-lint: ok, <reason>". `scripts/slop-hook.sh --self-test` proves each rule fires.
exec python3 -c '
import json, re, sys

RULES = [
    ("S1", "gradient text: emphasis comes from weight or size", re.compile(r"background-clip\s*:\s*text|text-fill-color\s*:\s*transparent")),
    ("S2", "hard offset shadow: a zero-blur block shadow is a costume, not depth", re.compile(r"box-shadow\s*:[^;}]*?(?<![\w.-])-?[1-9]\d*px\s+-?[1-9]\d*px\s+0(?:px)?\s+(?!0\b)")),
    ("S3", "zero-offset glow: use an offset, soft shadow instead of a halo", re.compile(r"box-shadow\s*:\s*(?!inset)0\s+0\s+[1-9]\d*px")),
    ("S4", "eyebrow/kicker above a heading: no brief earns this back, delete the label", re.compile(r"class(?:Name)?\s*=\s*[\"\x27{`][^\"\x27`]*\b[\w-]*(?:eyebrow|kicker|overline)\b")),
    ("S5", "tracking below -0.04em: use -0.02 to -0.03em", re.compile(r"letter-spacing\s*:\s*-(?:0\.0[4-9]\d*|0\.[1-9]\d*|[1-9]\d*(?:\.\d+)?)em")),
    ("S6", "stripe/grid texture: only with a real canvas, map or measuring tool under it", re.compile(r"repeating-(?:linear|radial)-gradient")),
    ("S7", "sketch SVG scene or feTurbulence grain reads as amateur", re.compile(r"feTurbulence|loose-sketch|\bdoodle\b")),
    ("S8", "emoji standing in for an icon: render through <Icon name=...> (Plux set)", re.compile("[\U0001F300-\U0001FAFF✨⚡✅❌⭐]")),
    ("S9", "transition: all animates things you did not mean to: name the properties", re.compile(r"transition\s*:\s*all\b")),
]
OK = re.compile(r"slop-lint:\s*ok")

def lint(text):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if OK.search(line):
            continue
        for rid, msg, rx in RULES:
            if rx.search(line):
                out.append(f"  {rid} line {n}: {msg}\n      {line.strip()[:120]}")
    return out

def self_test():
    fire = {
        "S1": "a{background-clip:text}", "S2": "a{box-shadow:4px 4px 0 #000}", "S3": "a{box-shadow:0 0 24px gold}",
        "S4": "<p className=\"an-eyebrow\">x</p>", "S5": "a{letter-spacing:-0.05em}", "S6": "a{background:repeating-linear-gradient(45deg,#000 0 2px,#fff 2px 4px)}",
        "S7": "<feTurbulence/>", "S8": "<b>\U0001F680 Go</b>", "S9": "a{transition:all 150ms}",
    }
    quiet = ["a{box-shadow:0 0 0 1px red}", "a{box-shadow:inset 0 0 12px red}", "a{box-shadow:0 8px 24px rgb(0 0 0/.3)}",
             "a{letter-spacing:-0.03em}", "a{border-left:1px solid red}", "a{box-shadow:4px 4px 0 0 red}",
             "<p className=\"x\">kicker word in prose</p>", "a{transition:opacity 150ms} /* slop-lint: ok, test */ a{background-clip:text}"]
    bad = [r for r, t in fire.items() if not any(r + " " in f for f in lint(t))]
    noisy = [t for t in quiet if lint(t)]
    print("self-test ok" if not bad and not noisy else f"self-test failed: silent={bad} noisy={noisy}")
    return 1 if bad or noisy else 0

if sys.argv[1:] == ["--self-test"]:
    sys.exit(self_test())

d = json.load(sys.stdin)
ti = d.get("tool_input", {})
path = ti.get("file_path", "")
if not re.search(r"/frontend/src/.*\.(css|tsx)$", path) or re.search(r"\.test\.|dialkit\.css$", path):
    sys.exit(0)
texts = [ti.get("new_string"), ti.get("content")] + [e.get("new_string") for e in ti.get("edits", [])]
found = [f for t in texts if t for f in lint(t)]
if found:
    sys.stderr.write(
        "Anti-slop floor (impeccable craft-floor.md) flagged your edit to " + path.split("/frontend/")[-1] + ":\n"
        + "\n".join(found)
        + "\nFix these, or mark a deliberate one with \"slop-lint: ok, <reason>\". Rules: .claude/skills/impeccable/reference/craft-floor.md\n")
    sys.exit(2)
' "$@"
