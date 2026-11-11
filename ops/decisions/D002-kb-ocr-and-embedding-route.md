---
id: D002
type: decision
date: 2026-11-10
owner: tech-3
status: provisional; tech lead to confirm the embedding serving path (TL)
evidence: ops/insights/I002-kb-ocr-benchmark.md
---

# D002: OCR route and embedding model

**Decided (stream owner delegated the choice to the recommendation)**

1. **OCR route**
   - Born-digital pages use the text layer (PyMuPDF), at no cost.
   - Scanned notes and photos go to Chandra in `fast` mode, capped by `KB_CHANDRA_MAX_PAGES` (2,500 pages, about $7.50). On a handwritten page Chandra `fast` scored word F1 0.49 against 0.22 for local OCR, and `accurate` scored the same at 2.5 times the price.
   - Everything else scanned (old exam papers, tutorials, scanned slides, question banks beyond the cap) uses local RapidOCR.
   - Textbooks get no OCR.
2. **Embedding model:** `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0, 384 dimensions) is the default for dense search. On the seeded gold queries it matched the larger BGE models at recall@5 0.80, ran about 5 times faster on CPU and is the smallest to ship. BM25 scored 0.92 on the same queries, so retrieval is hybrid (dense + full-text, fused with RRF), never dense alone.
3. **Chandra data:** only scanned notes and photos are sent. Datalab's data-retention terms are still unconfirmed, and the owner accepted that risk for the dev corpus. Exam papers stay local. Nothing from Chandra ships.

**Open (TL):** PS section 5 requires embedding calls through LiteLLM. The model must be served locally behind LiteLLM (an Ollama or Text Embeddings Inference container), and the container has to fit the 5 GB image budget. The Postgres image is already 3.2 GB.

**Caveat:** the gold queries are seeded from page text, which favours lexical search. Revisit after the queries are reviewed by a person.
