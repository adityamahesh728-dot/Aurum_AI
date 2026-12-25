"""Opaque local PostgreSQL backups. Restore verification always creates a new database."""

import os, sys, uuid, hashlib, subprocess
from datetime import datetime, UTC
from backend.app.ops.runtime import BACK, write, event


def pg(*args, **kwargs):
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", *args],
        check=True,
        timeout=600,
        stderr=subprocess.DEVNULL,
        **kwargs
    )


def schema(name: str) -> bytes:
    return pg(
        "psql",
        "-X",
        "-U",
        "aurum",
        "-d",
        name,
        "-Atc",
        "select version_num from alembic_version",
        stdout=subprocess.PIPE,
    ).stdout.strip()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def backup(test=False):
    os.umask(0o077)
    BACK.mkdir(parents=True, exist_ok=True)
    key = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ_") + uuid.uuid4().hex[:10]
    path = BACK / (key + ".dump")
    temp = path.with_suffix(".partial")
    meta = dict(name=key, status="FAILED")
    try:
        version = schema("aurum")
        with temp.open("xb") as f:
            pg("pg_dump", "-Fc", "-U", "aurum", "aurum", stdout=f)
            f.flush()
            os.fsync(f.fileno())
        checksum = digest(temp)
        with temp.open("rb") as f:
            pg("pg_restore", "--file=/dev/null", stdin=f)
        if digest(temp) != checksum or not version:
            raise ValueError()
        temp.rename(path)
        meta.update(schema=version.decode(), sha256=checksum, bytes=path.stat().st_size)
        if test:
            name = "verify_" + uuid.uuid4().hex
            pg("createdb", "-U", "aurum", name)
            try:
                with path.open("rb") as f:
                    pg(
                        "pg_restore",
                        "-U",
                        "aurum",
                        "--exit-on-error",
                        "--single-transaction",
                        "-d",
                        name,
                        stdin=f,
                    )
                if schema(name) != version:
                    raise ValueError()
                meta.update(restored=True)
            finally:
                pg("dropdb", "-U", "aurum", name)
        meta["status"] = "VERIFIED"
        print(key, meta)
    except Exception as exc:
        event("backup", "failed", type(exc).__name__)
        raise SystemExit(
            "Backup verification failed. Check local Docker and free disk."
        )
    finally:
        write(path.with_suffix(".json"), meta)


if __name__ == "__main__":
    backup("--test-restore" in sys.argv)
