#!/usr/bin/env bash
# Claude Code PreToolUse hook (Bash): refuses a `git commit` whose message carries a Co-Authored-By line.
# docs/anonymity.md allows only the team identity in history; T003 found the line on main twice after the rule.
# .claude/settings.json also sets attribution.commit to "" so Claude Code stops adding it; this is the backstop.
exec python3 -c '
import json, re, sys
cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
is_commit = re.search(r"\bgit\b[^;&|\n]*\scommit(\s|$)", cmd)
if is_commit and re.search(r"co-authored-by", cmd, re.I):
    sys.stderr.write("Blocked: remove the Co-Authored-By line from the commit message (docs/anonymity.md, T003), then commit again.\n")
    sys.exit(2)
'
