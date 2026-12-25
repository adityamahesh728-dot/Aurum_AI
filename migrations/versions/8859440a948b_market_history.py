"""market history

Revision ID: 8859440a948b
Revises:
Create Date: 2026-12-21 12:35:46.161639

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "8859440a948b"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "candles",
        sa.Column("symbol", sa.String(length=12), nullable=False),
        sa.Column("broker", sa.String(length=128), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("timeframe", sa.String(length=3), nullable=False),
        sa.Column("timestamp_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("high", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("low", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("close", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("tick_volume", sa.BigInteger(), nullable=False),
        sa.Column("real_volume", sa.BigInteger(), nullable=False),
        sa.Column("spread", sa.BigInteger(), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False),
        sa.Column("ingestion_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "(is_synthetic AND data_source='fixture') OR (NOT is_synthetic AND data_source='mt5')"
        ),
        sa.CheckConstraint(
            "symbol = 'XAUUSD' AND is_closed AND closed_at > timestamp_utc AND closed_at <= ingestion_time"
        ),
        sa.CheckConstraint(
            "low > 0 AND low <= open AND low <= close AND high >= open AND high >= close"
        ),
        sa.CheckConstraint("tick_volume >= 0 AND real_volume >= 0 AND spread >= 0"),
        sa.PrimaryKeyConstraint("broker", "is_synthetic", "timeframe", "timestamp_utc"),
    )
    op.create_table(
        "imports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("broker", sa.String(length=128), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("filename", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=True),
        sa.Column("inserted", sa.Integer(), nullable=True),
        sa.Column("duplicates", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_imports_broker"), "imports", ["broker"], unique=False)
    op.create_table(
        "quotes",
        sa.Column("broker", sa.String(length=128), nullable=False),
        sa.Column("bid", sa.Numeric(precision=16, scale=6), nullable=True),
        sa.Column("ask", sa.Numeric(precision=16, scale=6), nullable=True),
        sa.Column("spread", sa.Numeric(precision=16, scale=6), nullable=True),
        sa.Column("tick_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("heartbeat", sa.DateTime(timezone=True), nullable=True),
        sa.Column("connected", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("broker"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("quotes")
    op.drop_index(op.f("ix_imports_broker"), table_name="imports")
    op.drop_table("imports")
    op.drop_table("candles")
