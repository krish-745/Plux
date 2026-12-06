from datetime import datetime

from experiments.mastery_bench import codebench as C

LOG = """== TEST (2023-12-04 16:30:42)
-- CODE:
print(1)
-- OUTPUT:
1
*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*
== SUBMITION (2023-12-04 16:31:04)
-- CODE:
print(1)
-- GRADE:
50%
*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*
== SUBMITION (2023-12-04 16:33:00)
-- CODE:
print(2)
-- GRADE:
100%
*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*-*
"""

ASSESS = """-- ASSESSMENT DATA:
---- assessment title: TP 3: Est. Condicional Encadeada
---- start: 2023-12-20 10:05
---- type: exam
-- EXERCISES:
---- exercise 01: 6476 or 6477
---- exercise 02: 5166
"""


def test_parse_executions_and_event():
    bl = C.parse_executions(LOG)
    assert [b[0] for b in bl] == ["TEST", "SUBMITION", "SUBMITION"]
    assert [b[2] for b in bl] == [None, 50.0, 100.0]
    at, first, final, attempts, secs, best = C.practice_event(bl)
    assert at == datetime(2023, 12, 4, 16, 30, 42)
    assert first is False and final is True and attempts == 2 and best == 100.0
    assert secs == 22.0  # 16:30:42 -> 16:31:04


def test_event_never_right_and_cap_and_codemirror():
    bl = C.parse_executions(LOG.split("== SUBMITION (2023-12-04 16:33:00)")[0])
    _, first, final, attempts, _, _ = C.practice_event(bl)
    assert (first, final, attempts) == (False, False, 1)
    cm = datetime(2023, 12, 4, 10, 0, 0)
    assert C.practice_event(bl, cm)[4] == 3600.0
    assert C.practice_event(C.parse_executions("== TEST (2023-12-04 16:30:42)\n")) is None


def test_parse_assessment_and_topic():
    a = C.parse_assessment(ASSESS)
    assert a["type"] == "exam" and a["start"] == datetime(2023, 12, 20, 10, 5)
    assert a["exercises"] == [[6476, 6477], [5166]]
    assert C.topic_of(a["title"], "exam") == (3, "ok")
    assert C.topic_of("Lab 4 – Repetição por Condição (while)", "homework") == (4, "ok")
    assert C.topic_of("Extras 6 - Repetição por Contagem (for)", "homework") == (6, "ok")
    assert C.topic_of("Lab 0 – Primeiros passos com o Python - 2020", "homework")[0] is None
    assert C.topic_of("TP Substitutivo", "exam")[0] is None
    assert C.topic_of("Lab 2: Revisão", "homework") == (2, "no_words")
    assert C.topic_of("Lab 2 - Vetores e Strings", "homework")[0] is None
