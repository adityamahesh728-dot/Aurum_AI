"""Local database configuration and historical storage contract."""

import os
from functools import lru_cache
from pathlib import Path
import sqlalchemy as sa
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env", interpolate=False)
metadata = sa.MetaData()
C = sa.Column
timestamp = sa.DateTime(timezone=True)
price = sa.Numeric(16, 6)
candles = sa.Table(
    "candles",
    metadata,
    C("symbol", sa.String(12), nullable=False),
    C("broker", sa.String(128), primary_key=True),
    C("is_synthetic", sa.Boolean, primary_key=True),
    C("timeframe", sa.String(3), primary_key=True),
    C("timestamp_utc", timestamp, primary_key=True),
    *[C(k, price, nullable=False) for k in ("open", "high", "low", "close")],
    *[
        C(k, sa.BigInteger, nullable=False)
        for k in ("tick_volume", "real_volume", "spread")
    ],
    C("data_source", sa.String(32), nullable=False),
    C("ingestion_time", timestamp, nullable=False),
    C("closed_at", timestamp, nullable=False),
    C("is_closed", sa.Boolean, nullable=False),
    sa.CheckConstraint(
        "symbol = 'XAUUSD' AND is_closed AND closed_at > timestamp_utc AND closed_at <= ingestion_time"
    ),
    sa.CheckConstraint(
        "low > 0 AND low <= open AND low <= close AND high >= open AND high >= close"
    ),
    sa.CheckConstraint("tick_volume >= 0 AND real_volume >= 0 AND spread >= 0"),
    sa.CheckConstraint(
        "(is_synthetic AND data_source='fixture') OR (NOT is_synthetic AND data_source='mt5')"
    ),
)
imports = sa.Table(
    "imports",
    metadata,
    C("id", sa.Integer, primary_key=True),
    C("broker", sa.String(128), nullable=False, index=True),
    C("is_synthetic", sa.Boolean, nullable=False),
    C("event_time", timestamp, nullable=False),
    C("filename", sa.Text),
    C("status", sa.Text),
    C("inserted", sa.Integer),
    C("duplicates", sa.Integer),
    C("reason", sa.Text),
)
quotes = sa.Table(
    "quotes",
    metadata,
    C("broker", sa.String(128), primary_key=True),
    C("bid", price),
    C("ask", price),
    C("spread", price),
    C("tick_time", timestamp),
    C("heartbeat", timestamp),
    C("connected", sa.Boolean),
    C("forming", sa.JSON),
    C("received", timestamp),
)


@lru_cache
def engine() -> sa.Engine:
    url = os.getenv("DATABASE_URL")
    if not url and os.getenv("POSTGRES_PASSWORD"):
        url = sa.URL.create(
            "postgresql+psycopg",
            "aurum",
            os.environ["POSTGRES_PASSWORD"],
            "127.0.0.1",
            5432,
            "aurum",
        )
    if not url:
        raise ValueError("Database not configured")
    return sa.create_engine(url, pool_pre_ping=True, hide_parameters=True)


# Native exports have a local wall clock and no trustworthy UTC offset.
native = sa.Table(
    "native_m1",
    metadata,
    C("broker", sa.String(128), primary_key=True),
    C("symbol", sa.String(12), primary_key=True),
    C("timeframe", sa.String(3), primary_key=True),
    C("broker_time", sa.DateTime(timezone=False), primary_key=True),
    *[C(k, price, nullable=False) for k in ("open", "high", "low", "close")],
    *[
        C(k, sa.BigInteger, nullable=False)
        for k in ("tick_volume", "real_volume", "spread")
    ],
    C("file_sha256", sa.String(64), nullable=False),
    C("source_row", sa.Integer, nullable=False),
    C("verified_utc", timestamp),
    C("verification", sa.Text),
    sa.CheckConstraint("symbol='XAUUSD' AND timeframe='M1'"),
)

# Isolated broker-clock staging. No UTC mapping or analytical read path.
backfill = sa.Table(
    "backfill_m1",
    metadata,
    C("broker", sa.String(128), primary_key=True),
    C("symbol", sa.String(12), primary_key=True),
    C("broker_time", sa.DateTime(), primary_key=True),
    C("payload", sa.JSON, nullable=False),
    C("source_hash", sa.String(64), nullable=False),
)
batches = sa.Table(
    "backfill_batches",
    metadata,
    C("digest", sa.String(64), primary_key=True),
    C("filename", sa.Text, nullable=False),
    C("records", sa.Integer, nullable=False),
    C("inserted", sa.Integer, nullable=False),
)

zone_snapshots = sa.Table(
    "zone_snapshots",
    metadata,
    C("digest", sa.String(64), primary_key=True),
    C("broker", sa.String(128), nullable=False),
    C("payload", sa.LargeBinary, nullable=False),
)
