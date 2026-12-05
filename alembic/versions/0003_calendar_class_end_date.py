"""Correct the unchanged original autumn class-end date in existing calendars."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(sa.text(
        "UPDATE academic_calendar SET start_date = '2026-11-20', end_date = '2026-11-20' "
        "WHERE kind = 'term_end' AND label = 'Last day of classes' "
        "AND start_date = '2026-11-21' AND end_date = '2026-11-21' AND applies_to = 'all'"
    ))


def downgrade() -> None:
    # Keep corrected data and any later admin edits on downgrade.
    pass
