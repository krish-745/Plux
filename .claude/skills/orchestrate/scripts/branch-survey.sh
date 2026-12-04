#!/bin/bash
# Survey every remote branch: base vs main, ahead count, prototype-1.1 ancestry, top dirs.
cd "${REPO:-$(git rev-parse --show-toplevel)}" || exit 1
P11=origin/wbs/2.5-prototype-1-1
U64=origin/wbs/6.4-unified-backend
for b in $(git for-each-ref --format='%(refname:short)' refs/remotes/origin | grep -v '^origin$' | grep -v HEAD); do
  mb=$(git merge-base "$b" origin/main)
  ahead=$(git rev-list --count origin/main.."$b")
  behind=$(git rev-list --count "$b"..origin/main)
  if git merge-base --is-ancestor "$P11" "$b" 2>/dev/null; then p="P11full"; else
    pm=$(git merge-base "$P11" "$b"); if git merge-base --is-ancestor "$pm" origin/main; then p="-"; else p="P11part"; fi; fi
  um=$(git merge-base "$U64" "$b"); if git merge-base --is-ancestor "$um" origin/main; then u="-"; else u="U64:$(git rev-list --count "$um"..$U64)behind"; fi
  last=$(git log -1 --format=%cs "$b")
  dirs=$(git diff --dirstat=files,8 "$mb" "$b" 2>/dev/null | awk '{print $2}' | cut -d/ -f1-2 | sort -u | head -6 | tr '\n' ' ')
  echo "$last $b ahead=$ahead behind=$behind $p $u | $dirs"
done | sort -r
