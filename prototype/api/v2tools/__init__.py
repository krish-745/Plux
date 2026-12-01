"""The PRD v2 tools the app was missing (04c §3, schemas 04h §3), one module each. Every module has:
- TOOL: the strict schema in the PRD's shape ({name, description, strict, parameters});
- LANES, ON_UNTRUSTED, STATUS: the table's lanes, its untrusted-turn rule and the status line;
- run(ctx, args): never raises, returns the success shape or 04h §2's {error, detail}.
Writes go on ctx.staged as (name, write) and run when the turn commits (LLM v2 step 5). Claude-A registers each module
in tools.py at step 10; nothing here edits tools.py."""
