#!/usr/bin/env bash
# Anonymity eval: fails if anything identifying could ship. Run before every submission push.
# Checks branches and tags only (Entire checkpoint refs never ship). Checks: git identity, Co-authored-by lines, member names outside team.yaml,
# and private terms listed in .anonymity-local (gitignored: surnames, usernames, institute, roll prefixes).
set -u
cd "$(git rev-parse --show-toplevel)"
ID="IIT_5709 <iit5709.interiittech15.0@gmail.com>"
fail=0
bad=$(git log --branches --tags --format='%an <%ae>%n%cn <%ce>' | sort -u | grep -vxF "$ID")
[ -n "$bad" ] && { echo "FAIL git identity:"; echo "$bad"; fail=1; }
co=$(git log --format=%B | grep -i '^co-authored-by:' | grep -vF "$ID" | sort -u)
[ -n "$co" ] && { echo "FAIL Co-authored-by lines:"; echo "$co"; fail=1; }
terms=$(grep -E '^\s+- name:' team.yaml | sed -E 's/.*name:\s*//' | grep -v '^$')
[ -f .anonymity-local ] && terms="$terms"$'\n'"$(grep -v '^#' .anonymity-local | grep -v '^$')"
terms="$terms"$'\n''/Users/'$'\n''noreply.github.com'
while IFS= read -r t; do
  [ -z "$t" ] && continue
  # kb/placements/ is exempt from the name scan: first-name matches there are public YouTube/NPTEL creators and company names (T287 review, 5 Dec).
  hits=$(git grep -n -I -i -F -e "$t" -- . ':!team.yaml' ':!.anonymity-local' ':!scripts/anonymity-check.sh' ':!docs/anonymity.md' ':!kb/placements/')
  [ -n "$hits" ] && { echo "FAIL '$t' found:"; echo "$hits" | head -5; fail=1; }
done <<< "$terms"
roll=$(git grep -n -I -E '\b(1[5-9]|2[0-9])[0-9]{2}[A-Z]{2}[0-9]{2,3}\b' -- . ':!scripts/anonymity-check.sh' ':!docs/anonymity.md')
[ -n "$roll" ] && { echo "FAIL roll-number pattern found:"; echo "$roll" | head -5; fail=1; }
mail=$(git grep -n -I -o -E '[A-Za-z0-9._+-]+@[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}' -- . ':!scripts/anonymity-check.sh' ':!docs/anonymity.md' | grep -viF 'iit5709.interiittech15.0@gmail.com')
[ -n "$mail" ] && { echo "FAIL email address found:"; echo "$mail" | head -5; fail=1; }
[ -f .anonymity-local ] || echo "WARN no .anonymity-local: add surnames, usernames, institute names (one per line)"
[ $fail -eq 0 ] && echo "PASS anonymity check" ; exit $fail
