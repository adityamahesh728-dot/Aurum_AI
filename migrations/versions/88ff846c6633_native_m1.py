"""native_m1

Revision ID: 88ff846c6633
Revises: 8859440a948b
Create Date: 2026-12-21 13:04:30.429572

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "88ff846c6633"
down_revision: Union[str, Sequence[str], None] = "8859440a948b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "native_m1",
        sa.Column("broker", sa.String(length=128), nullable=False),
        sa.Column("symbol", sa.String(length=12), nullable=False),
        sa.Column("timeframe", sa.String(length=3), nullable=False),
        sa.Column("broker_time", sa.DateTime(), nullable=False),
        sa.Column("open", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("high", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("low", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("close", sa.Numeric(precision=16, scale=6), nullable=False),
        sa.Column("tick_volume", sa.BigInteger(), nullable=False),
        sa.Column("real_volume", sa.BigInteger(), nullable=False),
        sa.Column("spread", sa.BigInteger(), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("verified_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification", sa.Text(), nullable=True),
        sa.CheckConstraint("symbol='XAUUSD' AND timeframe='M1'"),
        sa.PrimaryKeyConstraint("broker", "symbol", "timeframe", "broker_time"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("native_m1")
