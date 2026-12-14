"""Alembic: the whole chain upgrades and downgrades on a scratch database, and matches the models."""
import os
import secrets
import time
import uuid

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from .conftest import _BASE_NAME, SHARED, TEST_DB, _create_run_db


@pytest.fixture
def scratch_url():
    if SHARED:
        pytest.skip("TEST_DATABASE_SHARED=1 means the user may not CREATE DATABASE, which this test needs")
    base = make_url(TEST_DB)
    # Same name shape and comment marker as the per-run database, so a killed run's leftover is reclaimed by the
    # stale cleanup in conftest instead of leaking.
    name = f"{_BASE_NAME}_t{int(time.time())}_{os.getpid()}_{secrets.token_hex(3)}"
    plain = base.set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    with psycopg.connect(plain, autocommit=True) as admin:
        _create_run_db(admin, name)
    try:
        yield base.set(database=name).render_as_string(hide_password=False)
    finally:
        with psycopg.connect(plain, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


def _config(url: str) -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    config.attributes["db_auth"] = "password"
    return config


def _pending_index(url: str):
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            return conn.execute(text("SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_ai_usage_pending'")).scalar()
    finally:
        engine.dispose()


def test_pending_usage_partial_index_upgrades_and_downgrades(scratch_url):
    config = _config(scratch_url)
    command.upgrade(config, "0006")
    assert _pending_index(scratch_url) is None
    command.upgrade(config, "head")
    definition = _pending_index(scratch_url)
    assert definition and "(tenant_id, created_at)" in definition and "WHERE" in definition and "'pending'" in definition
    command.check(config)  # models and migrations agree, so autogenerate would add nothing
    command.downgrade(config, "0006")
    assert _pending_index(scratch_url) is None
    command.downgrade(config, "base")
    engine = create_engine(scratch_url)
    try:
        assert "ai_usage" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_scratch_database_carries_the_cleanup_marker(scratch_url):
    admin = make_url(scratch_url).set(drivername="postgresql", database="postgres").render_as_string(hide_password=False)
    name = make_url(scratch_url).database
    with psycopg.connect(admin, autocommit=True) as conn:
        comment = conn.execute("SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname = %s",
                               (name,)).fetchone()[0]
    assert comment == "starter-pytest-ephemeral"
    assert name.startswith(f"{_BASE_NAME}_t")


def test_pending_cancels_migration_upgrades_and_downgrades(scratch_url):
    config = _config(scratch_url)
    command.upgrade(config, "0009")
    engine = create_engine(scratch_url)
    try:
        assert "pending_cancels" not in inspect(engine).get_table_names()
        command.upgrade(config, "head")
        assert "pending_cancels" in inspect(engine).get_table_names()
        uniques = inspect(engine).get_unique_constraints("pending_cancels")
        assert any(u["column_names"] == ["provider", "ref"] for u in uniques)
        command.check(config)
        command.downgrade(config, "0009")
        assert "pending_cancels" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_pending_cancels_last_attempt_migration_upgrades_and_downgrades(scratch_url):
    config = _config(scratch_url)
    command.upgrade(config, "0010")
    engine = create_engine(scratch_url)
    try:
        assert "last_attempt_at" not in {c["name"] for c in inspect(engine).get_columns("pending_cancels")}
        command.upgrade(config, "head")
        column = {c["name"]: c for c in inspect(engine).get_columns("pending_cancels")}["last_attempt_at"]
        assert column["nullable"] is True and column["type"].timezone is True
        command.check(config)
        command.downgrade(config, "0010")
        assert "last_attempt_at" not in {c["name"] for c in inspect(engine).get_columns("pending_cancels")}
    finally:
        engine.dispose()


def test_claim_attestations_migration_upgrades_and_downgrades(scratch_url):
    config = _config(scratch_url)
    command.upgrade(config, "0019")
    engine = create_engine(scratch_url)
    try:
        assert "claim_attestations" not in inspect(engine).get_table_names()
        command.upgrade(config, "head")
        insp = inspect(engine)
        assert "claim_attestations" in insp.get_table_names()
        cols = {c["name"]: c for c in insp.get_columns("claim_attestations")}
        assert {"tenant_id", "pack_id", "claim_id", "draft_id", "text_sha256", "claim_span", "signer_user_id", "note",
                "created_at", "voided_at"} <= set(cols)
        assert cols["tenant_id"]["nullable"] is False and cols["note"]["nullable"] is False and cols["voided_at"]["nullable"] is True
        fks = {f["name"] for f in insp.get_foreign_keys("claim_attestations")}
        assert {"fk_claim_attestations_pack", "fk_claim_attestations_draft"} <= fks
        assert any(i["name"] == "uq_claim_attestations_active" and i["unique"] for i in insp.get_indexes("claim_attestations"))
        command.check(config)
        command.downgrade(config, "0019")
        assert "claim_attestations" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()


def test_pack_is_sample_migration_backfills_old_sample_packs_and_downgrades(scratch_url):
    """T-393: 0022 adds tender_packs.is_sample (non-null, default false) and flags packs whose buyer is the old marker."""
    config = _config(scratch_url)
    command.upgrade(config, "0021")
    tenant_id = uuid.uuid4()
    engine = create_engine(scratch_url)
    try:
        assert "is_sample" not in {c["name"] for c in inspect(engine).get_columns("tender_packs")}
        with engine.begin() as conn:
            # A real tenant row satisfies the packs' tenant FK (no superuser-only session_replication_role needed).
            conn.execute(text("INSERT INTO tenants (id, name, created_at) VALUES (:id, 'Migration test tenant', now())"), {"id": tenant_id})
            for title, buyer in (("old sample", "Fictional council (sample data)"), ("real", "Harrow Council"),
                                 ("lookalike", "Fictional council (sample data) ")):
                conn.execute(text("INSERT INTO tender_packs (id, tenant_id, title, buyer, status, created_at) "
                                  "VALUES (gen_random_uuid(), :tid, :t, :b, 'drafting', now())"), {"tid": tenant_id, "t": title, "b": buyer})
        command.upgrade(config, "head")
        column = {c["name"]: c for c in inspect(engine).get_columns("tender_packs")}["is_sample"]
        assert column["nullable"] is False
        with engine.connect() as conn:
            flags = dict(conn.execute(text("SELECT title, is_sample FROM tender_packs")).all())
            conn.execute(text("INSERT INTO tender_packs (id, tenant_id, title, buyer, status, created_at) "
                              "VALUES (gen_random_uuid(), :tid, 'new', '', 'uploaded', now())"), {"tid": tenant_id})
            assert conn.execute(text("SELECT is_sample FROM tender_packs WHERE title = 'new'")).scalar() is False
            conn.rollback()
        assert flags == {"old sample": True, "real": False, "lookalike": False}
        command.check(config)
        command.downgrade(config, "0021")
        assert "is_sample" not in {c["name"] for c in inspect(engine).get_columns("tender_packs")}
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM tender_packs")).scalar() == 3
    finally:
        engine.dispose()


def test_attestation_void_reason_migration_backfills_withdrawn_and_downgrades(scratch_url):
    """T-313b: 0023 adds claim_attestations.void_reason; every row voided before it was a person's withdrawal."""
    config = _config(scratch_url)
    command.upgrade(config, "0022")
    engine = create_engine(scratch_url)
    try:
        assert "void_reason" not in {c["name"] for c in inspect(engine).get_columns("claim_attestations")}
        with engine.begin() as conn:  # the scratch database is ours: drop the foreign keys so two bare rows can be inserted
            for fk in inspect(conn).get_foreign_keys("claim_attestations"):
                conn.execute(text(f'ALTER TABLE claim_attestations DROP CONSTRAINT "{fk["name"]}"'))
            for voided in (False, True):
                conn.execute(text("INSERT INTO claim_attestations (id, tenant_id, pack_id, claim_id, draft_id, text_sha256, claim_span, note, "
                                  "created_at, voided_at) VALUES (gen_random_uuid(), gen_random_uuid(), gen_random_uuid(), "
                                  "gen_random_uuid(), gen_random_uuid(), 'h', 's', 'a note for the test', now(), "
                                  + ("now()" if voided else "NULL") + ")"))
        command.upgrade(config, "head")
        cols = {c["name"]: c for c in inspect(engine).get_columns("claim_attestations")}
        assert cols["void_reason"]["nullable"] is True
        with engine.connect() as conn:
            got = conn.execute(text("SELECT voided_at IS NULL, void_reason FROM claim_attestations ORDER BY voided_at NULLS FIRST")).all()
        assert got == [(True, None), (False, "withdrawn")]
        command.downgrade(config, "0022")
        assert "void_reason" not in {c["name"] for c in inspect(engine).get_columns("claim_attestations")}
    finally:
        engine.dispose()
