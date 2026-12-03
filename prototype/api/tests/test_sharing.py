"""T178: opt-in sharing exposes only a synthetic, revocable study-day card."""

from __future__ import annotations

import importlib
from uuid import uuid4

from prototype.api import db


def test_sharing_is_not_mounted_by_default(client):
    import prototype.api.main as main

    assert not any(getattr(route, "path", "").startswith("/api/share/") for route in main.app.routes)


def test_share_requires_consent_is_opaque_revocable_and_forgotten(client, monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("FUNDA_SHARING", "1")
    import prototype.api.main as main

    main = importlib.reload(main)
    from prototype.api.engine import world

    sid = next(iter(world().student_ids))
    with TestClient(main.app) as sharing_client:
        no_consent = sharing_client.post(f"/api/students/{sid}/sharing", json={"consent": False})
        assert no_consent.status_code == 400
        assert sharing_client.get("/api/share/not-a-real-token").status_code == 404
        other_sid = next(student for student in world().student_ids if student != sid)
        with db.cursor() as cur:
            cur.execute("SELECT count(DISTINCT (started_at AT TIME ZONE 'UTC')::date) AS days "
                        "FROM p1_sessions WHERE student_id=%s", (sid,))
            expected_days = int(cur.fetchone()["days"])
            cur.execute("INSERT INTO p1_sessions (id, student_id, started_at) VALUES (%s,%s,'2099-12-31')",
                        (f"sharing-{uuid4()}", other_sid))

        made = sharing_client.post(f"/api/students/{sid}/sharing", json={"consent": True})
        assert made.status_code == 201, made.text
        token = made.json()["token"]
        assert len(token) >= 40
        assert sid not in token
        public = sharing_client.get(f"/api/share/{token}")
        assert public.status_code == 200
        assert sid not in public.text
        assert public.json() == {"artifact": "study_days", "study_days": expected_days}
        assert other_sid not in token
        assert not any(word in public.text.lower() for word in ("answer", "grade", "notebook", "memory"))

        revoked = sharing_client.delete(f"/api/students/{sid}/sharing/{token}")
        assert revoked.status_code == 204
        assert sharing_client.get(f"/api/share/{token}").status_code == 404

        made_again = sharing_client.post(f"/api/students/{sid}/sharing", json={"consent": True})
        assert made_again.status_code == 201
        forgotten = sharing_client.post(f"/api/students/{sid}/memory/forget-all")
        assert forgotten.status_code == 200
        assert sharing_client.get(f"/api/share/{made_again.json()['token']}").status_code == 404

