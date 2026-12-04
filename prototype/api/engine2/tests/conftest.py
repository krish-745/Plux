import uuid
from contextlib import contextmanager

import pytest
from psycopg import sql
from psycopg.rows import tuple_row

from prototype.api import db


@contextmanager
def isolated_db():
    schema = sql.Identifier(f"p2test_{uuid.uuid4().hex}")
    with db.connect() as conn:
        conn.row_factory = tuple_row
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        try:
            conn.execute(sql.SQL("SET search_path TO {}, public").format(schema))
            yield conn
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


@pytest.fixture
def shadow_db():
    with isolated_db() as conn:
        yield conn
