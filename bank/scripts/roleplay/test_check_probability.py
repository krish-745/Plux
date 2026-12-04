import json

import pytest

from bank.scripts.roleplay import check_probability as cp


def rows():
    return {r["id"]: r for r in json.loads(cp.BRIEFS.read_text(encoding="utf-8")) if r["kind"] == "probability"}


def test_fifteen_briefs():
    assert len(rows()) == 15 == len(cp.CHECKS)


@pytest.mark.parametrize("brief_id", sorted(cp.CHECKS))
def test_answer_checked_by_code(brief_id):
    cp.check(brief_id, rows()[brief_id])
