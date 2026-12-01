"""Loop tests. The API tests reuse prototype/api/tests' `client` fixture, on a throwaway database (never funda_test)."""

from __future__ import annotations

import os

os.environ.setdefault("P1_TEST_DB", "funda_t6_evlev")  # throwaway; set before the base conftest reads it

from prototype.api.tests.conftest import client  # noqa: E402,F401  (re-exported fixture)
