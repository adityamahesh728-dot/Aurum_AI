"""Use the native minimum M1 spread for eligible MetaQuotes-Demo M5, M15 and H1 only."""

from alembic import op

revision = "30a001"
down_revision = "24a001"
branch_labels = None
depends_on = None


def change(expression: str, suffix: str = "") -> None:
    op.execute(
        f"""
    UPDATE candles AS h SET spread=(
        SELECT {expression} FROM candles m
        WHERE m.broker=h.broker AND m.is_synthetic=false AND m.timeframe='M1'
          AND m.timestamp_utc>=h.timestamp_utc AND m.timestamp_utc<h.closed_at
          {suffix}
    ) WHERE h.broker='MetaQuotes-Demo' AND h.is_synthetic=false AND h.timeframe IN ('M5','M15','H1')
    """
    )


def upgrade() -> None:
    change("MIN(m.spread)")


def downgrade() -> None:
    change("m.spread", "ORDER BY m.timestamp_utc DESC LIMIT 1")
