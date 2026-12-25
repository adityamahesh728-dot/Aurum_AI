"""Append-only, atomic research panels. PostgreSQL server owns every audit clock."""

from alembic import op

revision = "84a001"
down_revision = "40a001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
    CREATE TABLE shadow_protocol (
        experiment text PRIMARY KEY, activated double precision NOT NULL,
        protocol jsonb NOT NULL);
    CREATE TABLE shadow_panel (
        experiment text REFERENCES shadow_protocol, reference bigint CHECK(reference%900=0),
        issued double precision NOT NULL, due bigint GENERATED ALWAYS AS (reference+3600) STORED,
        latency double precision GENERATED ALWAYS AS (issued-reference) STORED,
        reason text, snapshot jsonb, forecasts jsonb,
        PRIMARY KEY(experiment,reference),
        CHECK((reason IS NOT NULL AND forecasts IS NULL) OR
            (reason IS NULL AND forecasts IS NOT NULL AND snapshot IS NOT NULL
             AND issued BETWEEN reference AND reference+120)));
    CREATE TABLE shadow_result (
        experiment text, reference bigint, recorded double precision NOT NULL,
        status text CHECK(status IN ('RESOLVED','MISSING','CENSORED','INVALID')) NOT NULL,
        detail jsonb NOT NULL, PRIMARY KEY(experiment,reference),
        FOREIGN KEY(experiment,reference) REFERENCES shadow_panel);
    CREATE TABLE shadow_explanation (
        experiment text, reference bigint, recorded double precision NOT NULL,
        detail jsonb NOT NULL, PRIMARY KEY(experiment,reference),
        FOREIGN KEY(experiment,reference) REFERENCES shadow_panel);
    CREATE FUNCTION shadow_guard() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE stamp double precision := extract(epoch from clock_timestamp());
        origin double precision; cfg jsonb; v jsonb; k text; probs jsonb;
    BEGIN
        IF TG_OP <> 'INSERT' THEN RAISE EXCEPTION 'immutable research ledger'; END IF;
        IF TG_TABLE_NAME='shadow_protocol' THEN
            NEW.activated:=stamp;
            RETURN NEW;
        END IF;
        SELECT activated,protocol INTO STRICT origin,cfg FROM shadow_protocol WHERE experiment=NEW.experiment;
        IF NEW.reference<=origin OR NEW.reference>stamp THEN RAISE EXCEPTION 'outside active clock'; END IF;
        IF TG_TABLE_NAME='shadow_panel' THEN
            NEW.issued:=stamp;
            IF NEW.reason IS NULL THEN
                IF (NEW.snapshot->>'end')::bigint IS DISTINCT FROM NEW.reference
                  OR ((NEW.snapshot->>'available')::double precision BETWEEN NEW.reference AND stamp) IS NOT TRUE
                  OR NEW.snapshot->>'quality' IS DISTINCT FROM 'Q7.1'
                  OR NEW.snapshot->>'eligible' IS DISTINCT FROM 'true'
                  OR (SELECT count(*) FROM jsonb_object_keys(NEW.forecasts))<>6
                THEN RAISE EXCEPTION 'invalid panel'; END IF;
                FOR k IN SELECT jsonb_array_elements_text(cfg->'fit'->'models') LOOP
                    v:=NEW.forecasts->k;
                    probs:=v->'p';
                    IF v IS NULL OR v->>'hash' IS DISTINCT FROM cfg->'fit'->'artifacts'->>k
                        OR jsonb_array_length(probs) IS DISTINCT FROM 3
                        OR EXISTS (SELECT FROM jsonb_array_elements(probs) a WHERE jsonb_typeof(a)<>'number' OR a::numeric NOT BETWEEN 0 AND 1)
                        OR abs((SELECT sum(a::numeric) FROM jsonb_array_elements(probs) a)-1)>0.00000001
                    THEN RAISE EXCEPTION 'invalid forecast'; END IF;
                END LOOP;
            END IF;
        ELSE
            IF NOT EXISTS(SELECT FROM shadow_panel p WHERE p.experiment=NEW.experiment AND p.reference=NEW.reference AND p.reason IS NULL)
                THEN RAISE EXCEPTION 'missing forecast'; END IF;
            IF TG_TABLE_NAME='shadow_result' AND stamp<NEW.reference+3600 THEN RAISE EXCEPTION 'premature'; END IF;
            NEW.recorded:=stamp;
        END IF;
        RETURN NEW;
    END $$;
    """
    )
    for table in (
        "shadow_protocol",
        "shadow_panel",
        "shadow_result",
        "shadow_explanation",
    ):
        op.execute(
            f"CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} FOR EACH STATEMENT EXECUTE FUNCTION shadow_guard()"
        )
        op.execute(
            f"CREATE TRIGGER audit BEFORE INSERT ON {table} FOR EACH ROW EXECUTE FUNCTION shadow_guard()"
        )


def downgrade():
    raise RuntimeError("Preserve the immutable research ledger")
