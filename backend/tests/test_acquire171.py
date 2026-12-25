"""Fictional export fixtures only."""

import pytest
from scripts.acquire171 import manifest, reconcile, HEADER, START, FRAMES, EPOCH
from scripts.stage17 import FIELDS


def fixture(folder):
    p = folder / "manifest_1798221283_1.tsv"
    stamp = "2026.12.25 17:54:43"
    a = int((START - EPOCH).total_seconds())

    def row(f, status, n, lo, hi):
        return "\t".join(
            map(
                str,
                [
                    stamp,
                    "MetaQuotes-Demo",
                    "XAUUSD",
                    "PERIOD_" + f,
                    status,
                    lo,
                    hi,
                    n,
                    1000000,
                    1086912000,
                    1749600000,
                    1749600000,
                    1798156800,
                    0,
                ],
            )
        )

    lines = ["\t".join(HEADER)] + [row(f, "metadata", 2, a, a + 60) for f in FRAMES]
    lines.append(row("M1", "saved", 1, a, a + 60))
    p.write_text("\n".join(lines) + "\n")
    batch = folder / f"MQ17_M1_{a}_{a+60}.tsv"
    batch.write_text(
        "\t".join(FIELDS)
        + "\nMetaQuotes-Demo\tXAUUSD\tM1\t2025.06.11 01:00:00\t1\t2\t1\t2\t4\t0\t1\t1\n"
    )
    return p, batch


def test_preview_and_reimport(tmp_path, capsys):
    p, _ = fixture(tmp_path)
    assert manifest(p)[2] is None
    store = tmp_path / "test.sqlite"
    reconcile(tmp_path, store, False, 1)
    assert not store.exists()
    for _ in range(2):
        reconcile(tmp_path, store, True, 1)
    assert capsys.readouterr().out.count("staged 1 ") == 2


@pytest.mark.parametrize(
    "old,new",
    [
        ("XAUUSD", "other"),
        ("PERIOD_H4", "PERIOD_M1"),
        ("1798156800", "0"),
        ("metadata", "bogus"),
    ],
)
def test_manifest_rejected(tmp_path, old, new):
    p, _ = fixture(tmp_path)
    p.write_text(p.read_text().replace(old, new))
    with pytest.raises(ValueError):
        manifest(p)


def test_short_export(tmp_path):
    _, batch = fixture(tmp_path)
    batch.write_text("\t".join(FIELDS) + "\n")
    with pytest.raises(ValueError, match="count"):
        reconcile(tmp_path, tmp_path / "store", False, 1)
