"""04g §4 egress contract for the prototype API, with the model transport stubbed.

04g §4 says voice on; voice is not built yet (T053), so the voice placeholders stand in until it lands.
"""

from __future__ import annotations

import json
import os
import socket
from collections import Counter
from contextlib import contextmanager
from types import SimpleNamespace
from urllib.parse import urlsplit

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

ALLOWED = {"127.0.0.1", "localhost", "::1", "db", "api", "web", "speech", "voice"}  # 6.4 Part 5: the voice service


@contextmanager
def egress_guard(monkeypatch):
    allowed = ALLOWED.copy()
    provider = urlsplit(os.environ.get("LLM_API_BASE", "")).hostname
    if provider:
        allowed.add(provider)
    seen = []
    denied = set()

    def record(host):
        seen.append(host)
        if host not in allowed:
            denied.add(host)
            raise PermissionError(f"unexpected outbound host: {host}")

    def socket_address(addr):
        if isinstance(addr, tuple):
            record(addr[0])

    create_connection = socket.create_connection
    connect = socket.socket.connect
    connect_ex = socket.socket.connect_ex
    getaddrinfo = socket.getaddrinfo
    gethostbyname = socket.gethostbyname
    gethostbyname_ex = socket.gethostbyname_ex
    getnameinfo = socket.getnameinfo
    sendto = socket.socket.sendto
    pg_connect = psycopg.connect

    def guarded_create_connection(addr, *args, **kwargs):
        socket_address(addr)
        return create_connection(addr, *args, **kwargs)

    def guarded_connect(sock, addr):
        socket_address(addr)
        return connect(sock, addr)

    def guarded_connect_ex(sock, addr):
        socket_address(addr)
        return connect_ex(sock, addr)

    def guarded_sendto(sock, data, *args):
        # UDP has no connect step: the destination is the last argument (flags may precede it).
        socket_address(args[-1])
        return sendto(sock, data, *args)

    def guarded_gethostbyname(host, *args, **kwargs):
        record(host)
        return gethostbyname(host, *args, **kwargs)

    def guarded_gethostbyname_ex(host, *args, **kwargs):
        record(host)
        return gethostbyname_ex(host, *args, **kwargs)

    def guarded_getnameinfo(sockaddr, *args, **kwargs):
        socket_address(sockaddr)
        return getnameinfo(sockaddr, *args, **kwargs)

    def guarded_getaddrinfo(host, *args, **kwargs):
        # Check before DNS. A socket can then use an IP returned for an approved name.
        if host is not None:
            record(host)
        answers = getaddrinfo(host, *args, **kwargs)
        if host is not None:
            allowed.update(addr[0] for family, _, _, _, addr in answers if family in (socket.AF_INET, socket.AF_INET6))
        return answers

    def guarded_pg_connect(conninfo="", **kwargs):
        # libpq can open sockets outside Python's socket module.
        overrides = {key: kwargs[key] for key in ("host", "hostaddr") if key in kwargs}
        params = conninfo_to_dict(conninfo, **overrides)
        hosts = params.get("host", os.environ.get("PGHOST", "localhost"))
        addresses = params.get("hostaddr", os.environ.get("PGHOSTADDR", ""))
        for host in hosts.split(","):
            if not host.startswith("/"):  # PostgreSQL's local Unix-domain socket
                record(host or "localhost")
        for address in filter(None, addresses.split(",")):
            record(address)
        return pg_connect(conninfo, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(socket, "create_connection", guarded_create_connection)
        patch.setattr(socket.socket, "connect", guarded_connect)
        patch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
        patch.setattr(socket, "getaddrinfo", guarded_getaddrinfo)
        patch.setattr(socket, "gethostbyname", guarded_gethostbyname)
        patch.setattr(socket, "gethostbyname_ex", guarded_gethostbyname_ex)
        patch.setattr(socket, "getnameinfo", guarded_getnameinfo)
        patch.setattr(socket.socket, "sendto", guarded_sendto)
        patch.setattr(psycopg, "connect", guarded_pg_connect)
        try:
            yield seen
        finally:
            # A caller might catch PermissionError and fall back. That attempt must still fail the test.
            assert not denied, f"unexpected outbound hosts: {sorted(denied)}"


def test_egress_guard_catches_unapproved_connection(monkeypatch):
    monkeypatch.delenv("LLM_API_BASE", raising=False)
    forwarded = []
    monkeypatch.setattr(socket.socket, "connect", lambda _, addr: forwarded.append(addr))

    with pytest.raises(AssertionError, match=r"unexpected outbound hosts: .*blocked\.invalid"):
        with egress_guard(monkeypatch) as seen, socket.socket() as sock:
            sock.connect(("localhost", 80))
            try:
                sock.connect(("blocked.invalid", 80))
            except PermissionError:
                pass  # Model callers can fall back after a connection error.

    assert seen == ["localhost", "blocked.invalid"]
    assert forwarded == [("localhost", 80)]


def test_egress_no_outbound(request, monkeypatch, tmp_path):
    from prototype.api import config  # noqa: F401  (pins offline defaults before importing LiteLLM)

    # Fake the provider at LiteLLM so its call path executes. The door's offline
    # fake mode returns earlier, and side questions and digests skip the model there.
    monkeypatch.setenv("LLM_FAKE", "0")
    monkeypatch.setenv("LLM_STORE", "sqlite")  # the call log in a file under tmp_path, so earlier runs add no rows
    monkeypatch.setenv("LLM_API_KEY", "test-key")  # T008: with no key the door sends nothing, so nothing to watch
    monkeypatch.setenv("LITELLM_TELEMETRY", "False")
    monkeypatch.setenv("LITELLM_TELEMETRY_GROUPS", "")

    with egress_guard(monkeypatch):
        import litellm

        from prototype.api import digest, kg_read, llm

        completions = []

        def fake_completion(**kwargs):
            assert "temperature" not in kwargs
            assert kwargs["timeout"] and kwargs["max_tokens"]
            fmt = kwargs.get("response_format")
            name = fmt.get("json_schema", {}).get("name") if fmt else None
            completions.append(name)
            if name == "probe":
                answer = {"word": "ok"}
            elif name == "route":
                answer = {"intent": "what_i_know", "topic": "", "confidence": 1}
            elif name == "prof_reply":
                answer = {"text": "Keep going with your week.", "cites": []}
            elif name == "side_answer":
                answer = {"answerable": True, "text": "A hash table stores entries by key.", "cites": ["P1"]}
            elif name == "admin_digest":
                prompt = kwargs["messages"][-1]["content"]
                answer = digest.template(json.loads(prompt.split("<facts>\n", 1)[1].rsplit("\n</facts>", 1)[0]))
            else:
                assert name is None
                answer = "Start with what you already know."
            content = json.dumps(answer) if fmt else answer
            if kwargs.get("stream"):  # the streamed reply: one text chunk, then the usage chunk
                return iter([
                    litellm.ModelResponseStream(model=kwargs["model"], choices=[
                        {"index": 0, "delta": {"content": content}, "finish_reason": "stop"},
                    ]),
                    litellm.ModelResponseStream(model=kwargs["model"], choices=[],
                                                usage={"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}),
                ])
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason="stop")],
                usage=SimpleNamespace(cost=0),
            )

        def fake_embedding(**kwargs):
            dim = kwargs.get("dimensions") or config.get_memory_settings().embedding_dim
            data = [{"embedding": [1.0] + [0.0] * (dim - 1)} for _ in kwargs["input"]]
            return SimpleNamespace(data=data, usage=SimpleNamespace(prompt_tokens=1))

        monkeypatch.setattr(litellm, "completion", fake_completion)
        monkeypatch.setattr(litellm, "embedding", fake_embedding)
        # Resolve the session fixture after installing the guard so API startup is covered too.
        client = request.getfixturevalue("client")
        monkeypatch.setenv("LLM_MODEL", "openrouter/test-only")
        monkeypatch.setenv("LLM_CACHE", "0")
        monkeypatch.setenv("LLM_DAILY_CAP", "100")
        monkeypatch.setenv("LLM_SEND_TEMPERATURE", "0")
        monkeypatch.setattr(llm, "_llm", None)
        monkeypatch.setattr(llm, "_preflight", None)
        with monkeypatch.context() as patch:
            patch.setenv("P1_DATA_DIR", str(tmp_path))
            model = llm.get_llm()

        def get(path):
            return client.get(path).raise_for_status().json()

        def post(path, body=None):
            return client.post(path, json=body).raise_for_status().json()

        try:
            post("/api/admin/reset")
            assert llm.preflight(force=True)["ok"]
            student = "/api/students/S028"
            today = get(f"{student}/today")
            block = get(f"{student}/blocks/{today['step']['topic']}")
            answers = [
                {"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0}
                for q in block["questions"] if q["gradable"]
            ]
            result = post(f"{student}/blocks/{block['topic']}/answers", {"answers": answers})
            get(f"{student}/changes/{result['version']}/explanation")

            turn = post("/api/professor/turn", {"student_id": "S028", "text": "Where am I making progress?"})
            assert turn["route"] == turn["source"] == "llm"
            side = post("/api/professor/turn", {"student_id": "S026", "text": "What is a hash table?"})
            assert side["intent"] == "side_question" and side["source"] == "llm"

            item = block["questions"][0]["item_id"]
            public = kg_read.item_public(item)
            with monkeypatch.context() as patch:
                patch.setattr(kg_read, "item_public", lambda _: {**public, "source": "derived"})
                # Exercise the model fallback even when this release includes stored hints.
                patch.setattr(kg_read, "stored_hint", lambda *_: None)
                assert post(f"/api/items/{item}/hint", {"rung": 1})["source"] == "llm"
            assert get("/api/admin/digest/student/S028")["source"] == "model"

            from prototype.api import course_map

            with monkeypatch.context() as patch:
                patch.setenv("EMBEDDING_MODEL", "openrouter/test-only")
                patch.setenv("EMBEDDING_DIMENSIONS", "768")
                patch.setattr(course_map, "_cache", {})
                patch.setattr(course_map, "_seeded", set())
                assert course_map._embed(["Course mapping egress sample"]).shape == (1, 768)

            rows = model.door.store.report_rows()
            assert Counter(row["call_type"] for row in rows) == Counter(
                ["preflight"] * 4 + ["explain", "route", "reply", "side_question", "hint", "admin_digest", "kb_rows"]
            )
            assert all(row["ok"] and row["attempts"] == 1 for row in rows)
            assert Counter(completions) == Counter([None] * 6 + ["probe", "route", "side_answer", "admin_digest"])  # 3 probe calls, explain, the streamed reply, hint
        finally:
            model.door.store.close()
