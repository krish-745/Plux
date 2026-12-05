# Add or edit an Admin screen (new frontend, live backend)

1. **API call**: add a typed function in its own `<name>Api.ts` using `get`/`post` from `@/api/client` (same origin; `next.config.ts` proxies `/api` to `FUNDA_API`, default 127.0.0.1:8000). Link the backend route, don't copy its shape: see `prototype/api/admin*.py`, `course_changes.py`, `admin_turns.py`.
2. **Component**: `Admin<Name>.tsx` plus `admin-<name>.css` on `src/funda/tokens.css` variables. Logic stays in a pure `.ts` file with a vitest test. Show a plain "Backend is off" state; parse 422 `detail.errors` from `ApiError.body`.
3. **Tab**: add `{ id, t }` to `TABS` in `AdminScreen.tsx` and render `{tab === id && <Admin<Name> />}`. Routes are `#admin/<id>`. The live student comes from `funda.sid` (`sid()`).
4. **Check**: `npx vitest run src/mvp/<test>` and `npx tsc --noEmit` (only your files matter); then run `pnpm dev` with `FUNDA_API` pointing at a backend that has your routes.
5. **Ship**: branch `wbs/<stream>.<n>-<slug>` from the integration branch, `scripts/overlap-check.sh`, push, note on the ticket. The backend routes you call must be merged into the unified backend first.

Examples: `AdminCourses.tsx` (T256), `AdminTurns.tsx` (T257).
