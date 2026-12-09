# pitch/: the Plux pitch deck (branch `presentation`)

You are one of several Claude sessions, run by different teammates, editing the same deck. Stay in sync this way.

## Every session
1. **Start in sync.** `git switch presentation && git pull --rebase`. Never edit the deck on another branch.
2. **Use the `plux-deck` skill** (`.claude/skills/plux-deck`) for any deck change. It holds the build loop and the rules.
3. **Read new feedback first.** It lives in `pitch/feedback/*.json`, one file per reviewer, exported from `pitch/review/index.html`. Applied files move to `pitch/feedback/applied/`.
4. **Keep changes small and tell the user which slides you are taking.** If two people are editing at once, split by slide (for example "I take 8 to 13"). The source of truth is `pitch/deck/build/*.py`, `pitch/deck/assets/*` and `pitch/deck/OUTLINE.md`.
5. **Rebuild before every commit.** Run `cd pitch/deck && python3 build/package.py --no-zip`. It regenerates `deck.html`, the PDF (git-ignored), the review images and `review/index.html`, with every feedback file embedded. Then look at the slides you changed in `pitch/review/slides/`.
6. **Commit and push straight away.** Run `scripts/anonymity-check.sh` first, then `git pull --rebase && git push`. Write commit messages as "deck: what changed (slides N, M)". Don't add a Co-Authored-By line (repo rule).
7. **Resolve conflicts on the source, never on generated files.**
   - If `deck.html`, `review/` or the PDF conflict, take either side, re-run `package.py --no-zip` and commit the result.
   - If `build.py` conflicts, merge by hand, keeping both people's slides.

## After applying feedback
- Move each applied feedback file to `pitch/feedback/applied/`.
- In your reply to the user, list per reviewer what you changed and what you didn't, with the reason.
- Rebuild, commit and push, so the team can open the new `pitch/review/index.html` and annotate the new version.

## Rules (these don't change with taste)
- **Numbers** come only from `pitch/deck/research/`; never invent one.
- **Data-lead hygiene:** no versions, dates, sources or file paths on slides.
- **Anonymity:** say "the institute", never its name. No member names.
- **Plux** is never "she" or "her". No mood system. Desktop screens only. No em dashes.
- **Safety:** never claim the guard suites pass.
- **Style is the team's call.** The `slide-copy` skill and `research/titles_grounded.md` are a starting point, not a law. The repo's `design` and `ui-craft` skills win on visuals.
