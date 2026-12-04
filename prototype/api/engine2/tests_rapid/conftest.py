"""Pure tests need nothing. The route tests reuse the contract tests' `client` (a throwaway Postgres database,
P1_TEST_DB, and a temporary engine store); they skip when Postgres is not up."""

from prototype.api.tests.conftest import client  # noqa: F401
