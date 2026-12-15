"""T-493: stacked scale words and unread scale-like units are unreadable (fail closed); more spellings in the extra-figure check.
True = exported (supported). All examples are invented."""
from __future__ import annotations

from decimal import Decimal

import pytest

from app.tender import claimcheck as cc


def _sup(claim_fig: str, ev: str, lead: str = "We hold insurance of") -> bool:
    claim = f"{lead} {claim_fig} [E-1]."
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=f"{lead} {ev}.", reason=None)
    out = cc.apply_rules(claim, [c], {1: f"{lead} {ev}."}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


# ---- C-1 stacked scale words
STACKED = ["£250 thousand million", "£250k million", "£2 million million", "£250 thousand bn", "£250 thousand m", "£250 thousand k",
           "£250 thousand billion", "£250 thousands million", "£250m k"]


@pytest.mark.parametrize("claim", STACKED)
@pytest.mark.parametrize("ev", ["£250,000", "£250k", "£250", "£250 thousand", "£250,000,000", "£250m", "£2,000,000", "£2 million", "£250 million"])
def test_stacked_claim_is_never_backed(claim, ev):
    assert not _sup(claim, ev)


@pytest.mark.parametrize("ev", STACKED)
@pytest.mark.parametrize("claim", ["£250,000", "£250k", "£250", "£250 thousand", "£250,000,000", "£250m", "£2,000,000", "£2 million"])
def test_stacked_evidence_backs_nothing(claim, ev):
    assert not _sup(claim, ev)


# ---- B-492-2 extra figure in another role (same harness as t490c)
def _extra(tail: str, fig: str = "£5m") -> bool:
    claim = f"We have public liability insurance with a limit of indemnity of {fig} [E-1]."
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="public liability insurance", reason=None)
    out = cc.apply_rules(claim, [c], {1: f"We hold public liability insurance of {fig}{tail}"}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


@pytest.mark.parametrize("unit", ["mil", "mill", "mils", "mills", "mns", "mlns", "mios", "Mil.", "millón", "millones", "MMs", "MILLON",
                                  "mn", "Mio", "mm", "millions"])
@pytest.mark.parametrize("sp", [" ", ""])
def test_extra_figure_other_role_all_spellings_block(unit, sp):
    assert not _extra(f" (excess £5{sp}{unit}).")


def test_extra_figure_other_figures_still_export():
    assert _extra(" (excess £4m).")


# ---- B-492-3 / C-3 unread unit words
@pytest.mark.parametrize("claim,ev", [("£5 mil", "£5 b"), ("£5 millions", "£5 mnemonic"), ("£5mm", "£5 b"), ("£5 mil", "£5 mnemonic"),
                                      ("£250 thousands", "£250 MM"), ("£250 thousand", "£250 MM"), ("£5 mil", "£5 mil"), ("£5 mil", "£5"),
                                      ("£5 mil", "£5m"), ("£5 mil", "£5 tn"), ("£5 trillion", "£5 billion"), ("£5 mills", "£5 mils"),
                                      ("£5 millones", "£5 millón"), ("£250 thousandths", "£250"), ("£5 b", "£5 bn"), ("£5 b", "£5 mm")])
def test_unread_unit_figures_block(claim, ev):
    assert not _sup(claim, ev)


@pytest.mark.parametrize("claim,ev", [("£5 per hour", "£5 per hour"), ("£5m of turnover", "£5m of turnover"), ("£250 each", "£250 each"),
                                      ("£5 million", "£5 millions"), ("£5m", "£5 millions"), ("£5 millions", "£5,000,000"), ("£5 millions", "£5 million"), ("£5 billions", "£5bn"),
                                      ("£250 thousands", "£250,000"), ("£250 thousands", "£250k"), ("£5 per hour", "£5 each")])
def test_narrow_and_read_plurals_export(claim, ev):
    assert _sup(claim, ev)


# ---- reviewer locks
def test_bare_thousand_stays_unscaled():
    assert not _sup("250 thousand", "250,000", lead="We employ")
    assert not _sup("640 thousand litres", "640,000 litres", lead="We process")
    assert _sup("640 thousand litres", "640 thousand litres", lead="We process")


def test_pound_thousand_locks():
    assert _sup("£1.5 thousand", "£1,500")
    assert not _sup("£1.5 thousand", "£1.5")
    assert not _sup("£250 thousand", "£250")


# ---- paired-spelling grid
_UNITS = {"m": 10**6, "million": 10**6, "mn": 10**6, "mln": 10**6, "Mio": 10**6, "k": 10**3, "thousand": 10**3, "bn": 10**9, "billion": 10**9}
_FIGS = [("5", Decimal(5)), ("2.5", Decimal("2.5")), ("250", Decimal(250))]


def _spellings(units):
    out = []
    for d, dv in _FIGS:
        for u, mult in units.items():
            for sp in ("", " "):
                out.append((f"£{d}{sp}{u}", dv * mult))
    for v in (5_000_000, 250_000, 2_500_000, 5_000, 250):
        out.append((f"£{v:,}", Decimal(v)))
    return out


# A capitalised "£5 Mio" CLAIM blocks even against "£5,000,000" (existing fail-closed behaviour on main, listed in the T-493 build note), so the
# claim side of the grid uses lower-case "mio"; the evidence side keeps "Mio".
_CLAIM_SP = _spellings({("mio" if u == "Mio" else u): v for u, v in _UNITS.items()})
_EV_SP = _spellings(_UNITS)


def test_paired_spelling_grid():
    wrong = []
    for ci, cv in _CLAIM_SP:
        for ei, ev in _EV_SP:
            got = _sup(ci, ei)
            if got != (cv == ev):
                wrong.append((ci, ei, got))
    assert not wrong, wrong[:20]
