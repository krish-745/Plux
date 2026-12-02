"""Student question intake stays out of the served bank until admin approval."""

import psycopg
import pytest

from kb import db, retrieve
from kb.db import migrate
from bank import intake

ADMIN = "host=127.0.0.1 port=5432 dbname=kb user=kb password=kb"
TEST_DB = "kb_test_t076_intake"
DSN = f"host=127.0.0.1 port=5432 dbname={TEST_DB} user=kb password=kb"


@pytest.fixture(scope="module")
def conn():
    try:
        with psycopg.connect(ADMIN, autocommit=True, connect_timeout=3) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
            admin.execute(f"CREATE DATABASE {TEST_DB}")
    except Exception as exc:
        pytest.skip(f"database unavailable: {exc}")
    c = psycopg.connect(DSN, row_factory=psycopg.rows.dict_row)
    try:
        migrate(c)
        c.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES ('skill_test', 'skill', 'cs')")
        c.execute("INSERT INTO kg_skills (id, name) VALUES ('skill_test', 'Test Skill')")
        c.commit()
        db.use(c)
        yield c
    finally:
        db.use(None)
        c.close()
        with psycopg.connect(ADMIN, autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")


@pytest.fixture(autouse=True)
def clean(conn):
    conn.execute("TRUNCATE bank_submission_authors, bank_submissions CASCADE")
    conn.execute("DELETE FROM kg_nodes WHERE origin = 'student'")
    conn.execute("DELETE FROM kg_nodes WHERE id = 'existing_q'")
    conn.commit()


def item(**changes):
    value = {"format": "mcq", "question_text": "Which value is prime?", "options": ["4", "5", "6", "8"],
             "answer": "B", "solution": "5 has no divisors other than one and itself.", "tolerance": None}
    return value | changes


def add_bank_question(conn, qid="existing_q", text="Which value is prime?"):
    conn.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'question', 'cs')", (qid,))
    conn.execute("INSERT INTO kg_questions (id, kind, source, format, question_text) VALUES (%s, 'question', 'pyq', 'mcq', %s)", (qid, text))
    conn.execute("INSERT INTO kg_answers (question_id, answer) VALUES (%s, 'A')", (qid,))
    conn.commit()


def submitted(conn, value=None, student="student1"):
    result = intake.submit(conn, student, "cs", value or item(), True)
    assert result["ok"], result
    return result


def test_submit_is_pending_without_author(conn):
    result = submitted(conn)
    assert intake.show(conn, result["id"])["status"] == "pending"
    assert "student_id" not in intake.show(conn, result["id"])
    assert "student_id" not in intake.pending(conn)[0]


def test_pending_never_served(conn):
    submitted(conn)
    assert retrieve.questions_for("cs", "skill_test", with_sources=False) == []


def test_approve_publishes_once_with_new_id(conn):
    result = submitted(conn)
    qid = intake.approve(conn, result["id"], "skill_test", 5)
    assert qid == "s_" + result["id"]
    assert conn.execute("SELECT count(*) FROM kg_questions WHERE id = %s", (qid,)).fetchone()["count"] == 1
    with pytest.raises(ValueError):
        intake.approve(conn, result["id"], "skill_test", 5)
    assert conn.execute("SELECT count(*) FROM kg_questions WHERE id = %s", (qid,)).fetchone()["count"] == 1


def test_author_excluded_others_served(conn):
    result = submitted(conn)
    qid = intake.approve(conn, result["id"], "skill_test", 5)
    assert qid in {q["id"] for q in retrieve.questions_for("cs", "skill_test", with_sources=False)}
    assert qid not in {q["id"] for q in retrieve.questions_for("cs", "skill_test", exclude=intake.authored_ids(conn, "student1"), with_sources=False)}


def test_no_consent_saves_nothing(conn):
    result = intake.submit(conn, "student", "cs", item(), False)
    assert not result["ok"]
    assert conn.execute("SELECT count(*) FROM bank_submissions").fetchone()["count"] == 0


def test_duplicate_of_bank_and_of_pending_blocked(conn):
    add_bank_question(conn)
    assert not intake.submit(conn, "a", "cs", item(), True)["ok"]
    distinct = item(question_text="Which value is even?")
    assert submitted(conn, distinct)["ok"]
    assert not intake.submit(conn, "b", "cs", distinct, True)["ok"]


def test_answer_in_stem_blocked(conn):
    assert not intake.submit(conn, "a", "cs", item(question_text="Which value is prime? The answer is B."), True)["ok"]


def test_canary_blocked(conn):
    assert not intake.submit(conn, "a", "cs", item(question_text="FUNDA-RESTRICTED-CANARY-7f3a"), True)["ok"]


def test_approved_trust_is_proposed(conn):
    result = submitted(conn)
    qid = intake.approve(conn, result["id"], "skill_test", 5)
    assert conn.execute("SELECT trust FROM kg_questions WHERE id = %s", (qid,)).fetchone()["trust"] == "proposed"


def test_submit_works_when_embedder_fails(conn, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("embedding called")
    monkeypatch.setattr(retrieve, "question_vector", fail)
    from kb import vectors
    monkeypatch.setattr(vectors, "litellm_embed", fail)
    assert submitted(conn)


def test_approve_rolls_back_on_error(conn, monkeypatch):
    result = submitted(conn)
    conn.execute("""CREATE OR REPLACE FUNCTION reject_student_question() RETURNS trigger LANGUAGE plpgsql AS $$
                   BEGIN RAISE EXCEPTION 'write failed'; END $$""")
    conn.execute("CREATE TRIGGER reject_student_question BEFORE INSERT ON kg_questions "
                 "FOR EACH ROW WHEN (NEW.source = 'student') EXECUTE FUNCTION reject_student_question()")
    conn.commit()
    with pytest.raises(Exception):
        intake.approve(conn, result["id"], "skill_test", 5)
    conn.execute("DROP TRIGGER reject_student_question ON kg_questions")
    conn.execute("DROP FUNCTION reject_student_question()")
    conn.commit()
    assert intake.show(conn, result["id"])["status"] == "pending"


@pytest.mark.parametrize("text", ["Email me at student@example.org", "Call +1 212 555 0198", "Roll number 2023CS123"])
def test_email_phone_roll_blocked(conn, text):
    assert not intake.submit(conn, "a", "cs", item(question_text=text), True)["ok"]


def test_retire_removes_from_bank(conn):
    result = submitted(conn)
    qid = intake.approve(conn, result["id"], "skill_test", 5)
    intake.retire(conn, result["id"])
    assert conn.execute("SELECT count(*) FROM kg_nodes WHERE id = %s", (qid,)).fetchone()["count"] == 0
    assert intake.show(conn, result["id"])["status"] == "retired"


def test_reject_needs_reason(conn):
    result = submitted(conn)
    with pytest.raises(ValueError):
        intake.reject(conn, result["id"], " ")
    intake.reject(conn, result["id"], "unsafe")
    assert intake.show(conn, result["id"])["status"] == "rejected"


def test_cli_list_shows_no_author(conn, capsys):
    submitted(conn)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(intake.db, "connect", lambda: conn)
    try:
        intake.main(["list"])
        assert "student_id" not in capsys.readouterr().out
    finally:
        monkeypatch.undo()
