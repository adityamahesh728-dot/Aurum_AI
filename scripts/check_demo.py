"""Independent pandas audit of the reviewed winter interval against the raw files."""

from pathlib import Path
import pandas as pd
import sqlalchemy as sa
from backend.app.storage import engine, candles
from backend.app.ingest import VALUES, broker


def main() -> None:
    data = pd.read_csv("data/raw/XAUUSD_M1.csv", sep="\t")
    index = pd.to_datetime(
        data.pop("<DATE>") + " " + data.pop("<TIME>"), format="%Y.%m.%d %H:%M:%S"
    )
    data.index = index
    data.columns = VALUES
    for path in sorted(Path("data/diagnostics").glob("diagnostic_1797860*.tsv")):
        tail = next(
            x for x in path.read_text().splitlines() if x.startswith("export_tail\t")
        ).split("\t")
        if tail[1] != index.iloc[-1].strftime("%Y.%m.%d %H:%M:%S"):
            raise ValueError("Tail time")
        data.iloc[-1] = [float(v) for v in tail[2:]]
    expected = pd.date_range(
        index.iloc[0].normalize(),
        index.iloc[-1].normalize() + pd.Timedelta(hours=23),
        freq="min",
    )
    expected = expected[(expected.weekday < 5) & (expected.hour < 23)]
    data = data.reindex(expected)
    c = candles.c
    with engine().connect() as db:
        for name, freq in [
            ("M1", "1min"),
            ("M5", "5min"),
            ("M15", "15min"),
            ("H1", "1h"),
            ("H4", "4h"),
            ("D1", "1D"),
        ]:
            groups = data.groupby(data.index.floor(freq))
            frame = groups.agg(
                dict(
                    open="first",
                    high="max",
                    low="min",
                    close="last",
                    tick_volume="sum",
                    real_volume="sum",
                    spread="min" if name in ("M5", "M15", "H1", "H4") else "last",
                )
            )
            complete = groups.size() == groups["open"].count()
            ends = data.index.to_series().groupby(
                data.index.floor(freq)
            ).max() + pd.Timedelta(minutes=1)
            complete &= (ends.dt.hour.eq(23) & ends.dt.minute.eq(0)) | (
                ends == ends.index + pd.Timedelta(freq)
            )
            frame = frame.loc[complete].copy()
            frame["closed_at"] = (
                ends.loc[complete].dt.tz_localize("Etc/GMT-2").dt.tz_convert("UTC")
            )
            frame.index = frame.index.tz_localize("Etc/GMT-2").tz_convert("UTC")
            q = (
                sa.select(c.timestamp_utc, *[c[k] for k in VALUES], c.closed_at)
                .where(
                    c.broker == broker(),
                    c.timeframe == name,
                    c.is_closed,
                    c.is_synthetic.is_(False),
                    c.timestamp_utc
                    >= index.iloc[0].tz_localize("Etc/GMT-2").to_pydatetime(),
                    c.closed_at
                    <= (
                        index.iloc[-1].tz_localize("Etc/GMT-2")
                        + pd.Timedelta(minutes=1)
                    ).to_pydatetime(),
                )
                .order_by(c.timestamp_utc)
            )
            actual = pd.read_sql(q, db, index_col="timestamp_utc")
            if len(frame) or len(actual):
                pd.testing.assert_frame_equal(
                    actual,
                    frame,
                    check_dtype=False,
                    check_names=False,
                    check_freq=False,
                    check_exact=True,
                )
            print(name, len(actual), "match")


if __name__ == "__main__":
    main()
