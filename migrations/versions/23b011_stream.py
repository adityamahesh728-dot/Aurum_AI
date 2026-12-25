"""Last provisional M1 snapshot, never stored in historical candles."""

from alembic import op
import sqlalchemy as sa

revision = "23b011"
down_revision = "88ff846c6633"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("quotes", sa.Column("forming", sa.JSON(), nullable=True))
    op.add_column(
        "quotes", sa.Column("received", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("quotes", "received")
    op.drop_column("quotes", "forming")
