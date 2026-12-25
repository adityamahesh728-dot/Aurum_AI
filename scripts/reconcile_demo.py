"""Audited, file-specific reconciliation. Dry run unless --apply is supplied."""

import argparse
import json
from pathlib import Path
from datetime import timedelta
from collections import Counter
from backend.app.diagnostics import PROFILE, diagnostic, consensus, FORMAT
from backend.app.native import parse_native, promote, preview_native
from backend.app.sessions import MIN, server_time, calendar
from backend.app.ingest import broker, VALUES


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    raw = Path("data/raw/XAUUSD_M1.csv").read_bytes()
    rows = parse_native(raw, server="MetaQuotes-Demo", symbol="XAUUSD", frame="M1")
    samples = [
        diagnostic(Path(f"data/diagnostics/diagnostic_{i}.tsv"))
        for i in (1797860356, 1797860373, 1797860383, 1797860424)
    ]
    tail = consensus(samples, rows[-1])
    manifest = json.loads(Path("data/diagnostics/review.json").read_text())
    if (
        rows[0]["file_sha256"] != manifest["sha256"]
        or len(rows) != 26737
        or manifest["files"] != {s["name"]: s["digest"] for s in samples}
    ):
        raise ValueError("Source is outside the reviewed batch")
    cal = calendar()
    if (
        cal.zone.key != "Europe/Helsinki"
        or cal.week != PROFILE["week"]
        or cal.anchor
        or cal.exceptions
    ):
        raise ValueError("Unexpected historical calendar")
    for row in rows:
        wall = row["broker_time"]
        t = server_time(wall.strftime(FORMAT), cal.zone)
        if wall - t.replace(tzinfo=None) != timedelta(hours=2) or not cal.active(t):
            raise ValueError("Clock or schedule mismatch")
    proof = dict(
        server=broker(),
        zone=cal.zone.key,
        sessions=PROFILE,
        sha256=manifest["sha256"],
        closed_before=(rows[-1]["broker_time"] + MIN).strftime(FORMAT),
        timezone_reference="MQL5 forum 516958 reply 6, EU 2021/C 149/01, four Dec 21 anchors",
        session_reference="Weekly trade windows in data/diagnostics/review.json, exceptions not assumed",
        closure_reference="Later M1 bars and four concordant export_tail readings supersede partial final record",
        diagnostic_review=True,
    )
    proof["from"] = rows[0]["broker_time"].strftime(FORMAT)
    print(
        "Validated",
        len(rows),
        "rows and",
        len(samples),
        "diagnostics. Partial and completed tail:",
        rows[-1]["close"],
        tail["close"],
    )
    if not args.apply:
        return
    print("New canonical M1:", promote(proof, diagnostics=samples, original=rows))
    info = preview_native()
    lines = [
        "# MetaQuotes-Demo · XAUUSD M1 reconciliation",
        "",
        f"Source SHA-256 {manifest['sha256']}. Broker time {info['first']} to {info['last']}.",
        f"\n{info['verified']:,} reconciled timestamps. 26,736 unchanged observations and one completed replacement. The CSV and native table retain the original.",
        "\n## Clock and instrument checks",
        "\n|Diagnostic|Server|GMT|Offset seconds|Bid|Ask|Previous completed M1|",
        "|---|---|---|---|---|---|---|",
    ]
    for s in samples:
        lines.append(
            f"|{s['name']}|{s['now']}|{s['gmt']}|{s['offset']}|{s['bid']}|{s['ask']}|{s['previous']['broker_time']}|"
        )
    lines.extend(
        [
            "",
            "Gold vs US Dollar, two digits, point 0.01. All four snapshots show 15 points. Weekdays 00:00–23:00. Saturday 0–0 is ambiguous and Sunday returned no session.",
            "\n[MetaQuotes-Demo moderator statement, reply 6](https://www.mql5.com/en/forum/516958) and [European Commission transition dates](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52021XC0427(01)) support UTC+02 throughout this batch. Europe/Helsinki models the rule, not the physical location. No extrapolation to other servers.",
            "\n## Last minute comparison · 2026-12-21 09:21 broker time",
            "\n|Field|CSV|Completed terminal|",
            "|---|---:|---:|",
        ]
    )
    lines.extend(f"|{k}|{rows[-1][k]}|{tail[k]}|" for k in VALUES)
    q = info["session_coverage"]
    lines.extend(
        [
            "",
            "## Complete candles",
            "",
            str(info["frames"]),
            "\n## Gap accounting in broker minutes",
            f"\n{q['weekend']:,} weekend-pattern minutes, {q['scheduled']:,} outside the weekday window, {q['unresolved']:,} unresolved. Provisional coverage {info['verified']:,} / {q['expected']:,} = {q['percent']}%.",
            "\nEach interval includes an unresolved midnight hour. The [Thanksgiving schedule for another broker](https://www.tickmill.com/uk/news/thanksgiving-day-in-the-us-trading-schedule-2026) matches the extra 90 and 75 minutes on November 26–27. This is corroboration only. No dated MetaQuotes exception or quote-session evidence was available. No prices filled.",
            "\n|Previous|Following|Absent|Breakdown|",
            "|---|---|---:|---|",
        ]
    )
    lines.extend(
        f"|{g['previous']}|{g['following']}|{g['minutes']}|{g['classification']}|"
        for g in info["gaps"]
    )
    Path("data/reports/diagnostic_reconciliation.md").write_text(
        "\n".join(lines) + "\n"
    )
    print(info["frames"], q)


if __name__ == "__main__":
    main()
