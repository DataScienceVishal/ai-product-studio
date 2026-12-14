"""T-313 slice 1 (security S5, S6 from the T-312 gates): the attestation note refuses C1 control characters, combining marks
do not count towards the visible minimum, and a unique-index clash raised while the pack status refresh flushes the new row
is a clean 409, not a 500."""
from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.routes import tender as tender_routes
from app.routes.tender import attest_note
from app.errors import AppError
from app.tender_models import ClaimAttestation

from .test_tender_claimcheck import client, db  # noqa: F401
from .test_tender_t312 import NOTE, attest, pack_with, target


# ---------- pure: attest_note ----------
@pytest.mark.parametrize("note", [
    "Payroll export\u0085Nov 2026",            # NEL (C1 control, category Cc), a line break in some renderers
    "Payroll export \u009b31m Nov 2026",        # CSI (C1 control): terminal escape introducer
    "\u0080Payroll export Nov 2026",            # first C1 code point
    "Payroll export Nov 2026\u009f",            # last C1 code point
    "abc" + "́" * 12,                      # combining acute accents: shows as 3 characters
    "abc" + "️" * 12,                      # variation selectors (Mn): invisible padding
    "abc" + "⃝" * 12,                      # enclosing circle (Me)
    "abcd" + "̀́̂" * 4,          # 4 letters + 12 marks: 4 bases + 1 mark counted
])
def test_note_refuses_c1_controls_and_mark_padding(note):
    with pytest.raises(AppError) as e:
        attest_note(note)
    assert e.value.code == "invalid_note"


@pytest.mark.parametrize("note", [
    "Payroll export Nov 2026",
    "Café payroll export Nov 2026",              # precomposed accent
    "Café payroll export 2026",            # decomposed accent: allowed, the base letters still count
    "Relevé de paie novembre 2026",
    "Lohnabrechnung März 2026",
])
def test_note_accepts_ordinary_accented_text(note):
    assert attest_note(note) == note


def test_mark_counts_once_per_base_and_stacks_do_not_add():
    assert attest_note("abcdefghijḱl") == "abcdefghijḱl"      # 12 base letters + 1 mark
    assert attest_note("abcdefghij\u0301k") == "abcdefghij\u0301k"   # T-313b: 11 bases + the mark of one base = 12
    with pytest.raises(AppError):
        attest_note("abcdefghi" + "j\u0301\u0302")           # 10 bases + a stack counted once = 11


# ---------- route ----------
def test_c1_note_is_refused_by_the_route(client, app, db):
    pid, _ = pack_with(client, app)
    r = attest(client, pid, target(client, pid), note="Payroll export\u0085Nov 2026")
    assert r.status_code == 422 and r.json()["error"] == "invalid_note", r.text
    assert db.scalar(select(ClaimAttestation)) is None


def pgerror(constraint):
    """A driver error that carries the violated constraint's name the way psycopg's `diag` does."""
    from types import SimpleNamespace
    e = Exception(constraint)
    e.diag = SimpleNamespace(constraint_name=constraint)
    return e


def test_integrity_error_during_status_refresh_is_409(client, app, db, monkeypatch):
    """S5: a concurrent attest of the same claim can make the refresh's flush hit the partial unique index."""
    pid, _ = pack_with(client, app)
    t = target(client, pid)

    def clash(db_, tenant_id, pack):
        raise IntegrityError("INSERT INTO claim_attestations", {}, pgerror("uq_claim_attestations_active"))

    monkeypatch.setattr(tender_routes, "_refresh_pack_status", clash)
    r = attest(client, pid, t)
    assert r.status_code == 409 and r.json()["error"] == "already_attested", r.text
    monkeypatch.undo()
    assert db.scalar(select(ClaimAttestation)) is None
    assert attest(client, pid, t, note=NOTE).status_code == 201         # the session was rolled back cleanly


def test_other_integrity_errors_are_not_reported_as_already_attested(client, app, db, monkeypatch):
    """T-313b: a foreign-key violation (claim or draft removed at the same time) must not read as 'already attested'."""
    pid, _ = pack_with(client, app)
    t = target(client, pid)

    def clash(db_, tenant_id, pack):
        raise IntegrityError("INSERT INTO claim_attestations", {}, pgerror("fk_claim_attestations_draft"))

    monkeypatch.setattr(tender_routes, "_refresh_pack_status", clash)
    with pytest.raises(IntegrityError):
        r = attest(client, pid, t)
        assert r.status_code != 409   # if the app returns instead of raising, it must be a 5xx, never already_attested
        raise IntegrityError("x", {}, Exception())
    monkeypatch.undo()
    assert db.scalar(select(ClaimAttestation)) is None
    assert attest(client, pid, t).status_code == 201                    # rolled back cleanly either way
