"""Serve an isolated, disposable synthetic browser fixture on the test port."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import uvicorn


def main() -> None:
    with TemporaryDirectory() as tmp:
        os.environ.update(
            DATABASE_URL="sqlite:///" + str(Path(tmp) / "browser.db"),
            BROKER="AurumFixture",
            BROKER_TZ="UTC",
            SESSION_JSON='{"week":{"0":[[0,1440]]}}',
            FEED_VERIFIED="0",
            MT5_DIR=tmp,
            SYMBOL_SUFFIX="",
        )
        from backend.app.storage import engine, metadata
        from scripts.seed_fixture import main as seed

        metadata.create_all(engine())
        seed()
        uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8001)


if __name__ == "__main__":
    main()
