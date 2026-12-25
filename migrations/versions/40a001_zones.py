"""Content-addressed explicit snapshot archive."""

from alembic import op
import sqlalchemy as sa

revision = "40a001"
down_revision = "31a001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "zone_snapshots",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("broker", sa.String(128), nullable=False),
        sa.Column("payload", sa.LargeBinary, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("zone_snapshots")
