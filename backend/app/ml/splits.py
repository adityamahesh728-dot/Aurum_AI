"""Purged expanding or fixed-size rolling folds. Label end includes its close."""

from .eligibility import LEFT_TS, RIGHT_TS


def walk(
    rows: list, initial: int, size: int, embargo: int = 0, rolling: int | None = None
):
    if initial < 1 or size < 1 or embargo < 0 or rolling is not None and rolling < 1:
        raise ValueError("Invalid split")
    if any(a["prediction"] >= b["prediction"] for a, b in zip(rows, rows[1:])) or any(
        r["quality"] != "observed" or r["outcome"] <= r["prediction"] for r in rows
    ):
        raise ValueError("Require sorted resolved labels for one target")
    identities = {
        tuple(
            r.get(k)
            for k in ("config", "mode", "frame", "target", "horizon", "version")
        )
        for r in rows
    }
    if len(identities) > 1 or any(
        r["prediction"] < RIGHT_TS and r["outcome"] > LEFT_TS for r in rows
    ):
        raise ValueError("Mixed targets, partitions or protected horizon")
    for i in range(initial, len(rows), size):
        test = rows[i : i + size]
        before = rows[max(0, i - rolling) if rolling else 0 : i]
        train = [x for x in before if x["outcome"] + embargo < test[0]["prediction"]]
        if train:
            yield train, test, len(before) - len(train)
