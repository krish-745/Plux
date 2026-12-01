"""Put every graph's hints from kg/hints into the seed database (a cs reload only refreshes cs), then export the seed."""
import sys

sys.path.insert(0, "kg")
from kb.db import connect
from load_pg import export_seed, hints

with connect() as conn:
    h = hints()
    ids = [r[0] for r in conn.execute("SELECT id FROM kg_questions WHERE kind = 'question' AND id = ANY(%s)", (list(h),)).fetchall()]
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO kg_hints (question_id, nudge, step) VALUES (%s, %s, %s) ON CONFLICT (question_id)"
                        " DO UPDATE SET nudge = EXCLUDED.nudge, step = EXCLUDED.step", [(i, *h[i]) for i in ids])
    conn.commit()
    print("hints", len(ids), "of", len(h))
    export_seed(conn)
