"""Isolate backfill evidence from both trading history and the original archive."""

from alembic import op
import sqlalchemy as sa

revision = "31a001"
down_revision = "30a001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "backfill_m1",
        sa.Column("broker", sa.String(128), primary_key=True),
        sa.Column("symbol", sa.String(12), primary_key=True),
        sa.Column("broker_time", sa.DateTime(), primary_key=True),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("source_hash", sa.String(64), nullable=False),
    )
    op.create_table(
        "backfill_batches",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("filename", sa.Text, nullable=False),
        sa.Column("records", sa.Integer, nullable=False),
        sa.Column("inserted", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("backfill_batches")
    op.drop_table("backfill_m1")
