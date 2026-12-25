"""Local integration check. Entire synthetic schema and records are rolled back."""

from importlib import import_module
from types import SimpleNamespace
from uuid import uuid4
import json
import sqlalchemy as sa
from backend.app.storage import engine
from backend.app.ml.shadow84 import MODELS


def main():
    migration = import_module("migrations.versions.84a001_shadow")
    with engine().connect() as db:
        schema = "fixture_" + uuid4().hex
        db.execute(sa.text("CREATE SCHEMA " + schema))
        db.execute(sa.text("SET LOCAL search_path TO " + schema))
        # Fixed synthetic clock in this test schema only. Original DDL and production clocks stay untouched.
        db.execute(sa.text("create table test_clock (t numeric)"))
        db.execute(sa.text("insert into test_clock values(800)"))
        migration.op = SimpleNamespace(
            execute=lambda sql: db.execute(
                sa.text(
                    sql.replace(
                        "extract(epoch from clock_timestamp())",
                        "(SELECT t FROM test_clock)",
                    )
                )
            )
        )
        migration.upgrade()

        def rejected(sql, **params):
            try:
                with db.begin_nested():
                    db.execute(sa.text(sql), params)
            except sa.exc.DBAPIError:
                return
            raise AssertionError(sql)

        proto = dict(fit=dict(models=MODELS, artifacts={k: "fixture" for k in MODELS}))
        db.execute(
            sa.text(
                "insert into shadow_protocol(experiment,protocol) values('fixture',cast(:p as jsonb))"
            ),
            dict(p=json.dumps(proto)),
        )
        sql = """insert into shadow_panel(experiment,reference,snapshot,forecasts,issued)
        values('fixture',900,cast(:s as jsonb),cast(:p as jsonb),800)"""
        forecasts = {k: dict(hash="fixture", p=[0.3, 0.3, 0.4]) for k in MODELS}
        snap = dict(end=900, available=905, eligible=True, quality="Q7.1")
        values = dict(s=json.dumps(snap), p=json.dumps(forecasts))
        rejected(sql, **values)
        db.execute(sa.text("update test_clock set t=910"))
        rejected(sql, s=json.dumps(dict(snap, available=920)), p=values["p"])
        rejected(
            sql,
            s=values["s"],
            p=json.dumps(dict(forecasts, LR=dict(hash="other", p=[0.3, 0.3, 0.4]))),
        )
        rejected(
            sql,
            s=values["s"],
            p=json.dumps(dict(forecasts, LR=dict(hash="fixture", p=[0.3, 0.3, 0.7]))),
        )
        db.execute(sa.text(sql), values)
        assert db.scalar(sa.text("select issued from shadow_panel")) == 910
        rejected(sql, **values)
        rejected("update shadow_panel set forecasts=null")
        rejected("delete from shadow_panel")
        rejected("update shadow_protocol set activated=0")
        finish = "insert into shadow_result(experiment,reference,status,detail) values('fixture',900,'CENSORED','{}')"
        rejected(finish)
        db.execute(sa.text("update test_clock set t=4600"))
        rejected(
            sql.replace("900", "1800"),
            s=json.dumps(dict(snap, end=1800, available=1810)),
            p=values["p"],
        )
        db.execute(sa.text(finish))
        rejected(finish)
        rejected("delete from shadow_result")
        db.rollback()
        print("PASS isolated ledger checks, transaction rolled back")


if __name__ == "__main__":
    main()
