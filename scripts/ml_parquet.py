"""Optional isolated Parquet export from an audited publication, using PyArrow."""

from pathlib import Path
import json, gzip, hashlib, os, argparse, re
import pyarrow as pa
import pyarrow.parquet as pq


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["strict", "research"], default="strict")
    mode = parser.parse_args().mode
    folder = Path(__file__).resolve().parents[1] / "data" / "ml" / mode
    run = json.loads((folder / "published.json").read_text())["id"]
    if not re.fullmatch("[0-9a-f]{64}", run):
        raise ValueError("Publication ID")
    manifest = json.loads((folder / (run + ".manifest.json")).read_text())
    registry = json.loads((folder / (run + ".registry.json")).read_text())
    report = json.loads((folder / (run + ".report.json")).read_text())
    if (
        manifest["settings"]["mode"] != mode
        or not report["checks"]["passed"]
        or manifest["id"] != run
        or report["config"] != manifest["config"]
    ):
        raise ValueError("Unpublished")
    target = folder / run
    target.mkdir(exist_ok=True)
    text = pa.string()
    integer = pa.int64()
    number = pa.float64()
    base = dict(frame=text, prediction=integer, mode=text, config=text)
    features = pa.schema(
        dict(
            **base,
            available=integer,
            open_time=integer,
            first=integer,
            events=text,
            support=text,
            eligible=pa.bool_(),
            source=text,
            broker=text,
            symbol=text,
            quality=text,
            schema=text,
            **{
                k: (text if r["dtype"] == "category" else number)
                for k, r in registry.items()
            }
        )
    )
    labels = pa.schema(
        dict(
            **base,
            target=text,
            horizon=integer,
            entry=integer,
            window_start=integer,
            horizon_end=integer,
            outcome=integer,
            value=text,
            continuous=number,
            version=text,
            ambiguous=pa.bool_(),
            quality=text,
            cost=text
        )
    )
    for kind, schema in [("features", features), ("labels", labels)]:
        tmp = target / (kind + ".tmp")
        count = 0
        with pq.ParquetWriter(
            tmp, schema.with_metadata({"dataset": run}), compression="zstd"
        ) as writer:
            for p in manifest["parts"]:
                ref = p[kind]
                blob = (folder / ref["file"]).read_bytes()
                if hashlib.sha256(blob).hexdigest() != ref["sha256"]:
                    raise ValueError("Part digest")
                records = []
                for line in gzip.decompress(blob).splitlines():
                    row = json.loads(line)
                    if row["mode"] != mode or row["config"] != manifest["config"]:
                        raise ValueError("Mixed partition")
                    if kind == "features":
                        row.update(row.pop("values"))
                        for key in ("support", "events"):
                            row[key] = json.dumps(row[key], sort_keys=True)
                    elif not isinstance(row["value"], str):
                        row["continuous"] = row.pop("value")
                    records.append(row)
                writer.write_table(pa.Table.from_pylist(records, schema=schema))
                count += len(records)
        if pq.read_metadata(tmp).num_rows != count:
            raise ValueError("Row mismatch")
        path = target / (kind + ".parquet")
        os.replace(tmp, path)
        print(kind, count, path.stat().st_size)


if __name__ == "__main__":
    main()
