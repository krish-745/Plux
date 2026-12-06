"""Reload the vectors seed into the seed database, embed what is new (LLM provider through LiteLLM), export."""
import json
from kb.db import connect
from kb import vectors
m = vectors.model_key()
print("key", m)
with connect() as conn:
    conn.execute("DELETE FROM kg_vectors WHERE model = %s", (m,)); conn.commit()
    print("loaded from seed", vectors.load(conn, m))
    print("missing before", len(vectors.missing(conn, m)), [r[0] for r in vectors.missing(conn, m)][:20])
    n = vectors.embed_missing(conn, m, vectors.litellm_embed())
    print("embedded", n, "missing after", len(vectors.missing(conn, m)))
    print("exported", vectors.export(conn, m))
