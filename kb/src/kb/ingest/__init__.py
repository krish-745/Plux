"""Live upload of teaching material into the knowledge graph (docs/architecture/live-ingest.md).

Steps: read (read.py) -> clean and cut into pieces (text.py) -> cheap rejects and guess the course (locate.py) -> the AI
groups and tags pieces, code checks (tag.py) -> decide and save (write.py) -> embed. worker.py runs them for one upload.

text.py and tags.py hold the offline pipeline's own clean / chunk / check / links / dedupe code (pipeline/ imports it from
here), so a live upload and the offline build cut and check text the same way. Keep this file free of imports: pipeline
scripts import kb.ingest.text without the kb package's dependencies.
"""
