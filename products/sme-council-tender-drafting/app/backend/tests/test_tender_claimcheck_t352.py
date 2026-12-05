"""T-352: unbacked ratio / forecast / second-metric tails after a trend clause. Invented examples. Offline. Probes: eval/probes/T-352-dev/probes.py."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import tailclaims as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[3] / "eval" / "probes" / "T-352-dev" / "probes.py"
ns: dict = {}
exec(compile(ROOT.read_text(), str(ROOT), "exec"), ns)
ROWS = ns["ROWS"]
CAP = 1700


def run(claim, passage, quote, flat=False):
    if flat:
        passage, quote = " ".join(passage.split()), " ".join(quote.split())
    kept = {1: cc.keep_lines(passage, CAP)}
    fl = {n: cc.flat_passage(t) for n, t in kept.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: 2026
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, fl, set(), kept)))
    finally:
        cc._now_year = old


@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("row", ROWS, ids=[r[0] for r in ROWS])
def test_probe(row, flat):
    name, claim, passage, quote, expect = row
    assert run(claim, passage, quote, flat) == (expect == "block"), name


def test_unit_honest_and_invented():
    assert tl.unbacked("Staff rose to 82, a tenfold increase", "Staff tenfold", [])
    assert not tl.unbacked("Staff rose to 82 in 2024.", "Staff rose to 82", [])
    assert not tl.unbacked("Sales rose, a tenfold increase", "Sales rose, a tenfold increase", [])


def test_linear_time():
    import time
    s = "Staff rose to 82, " + "a, " * 1000
    t = time.time()
    tl.unbacked(s * 3, "Staff rose", [])
    assert time.time() - t < 1.0


# round 2: tailclaims unit rows that main's other rules already block end to end, so only the tail module is asserted here
@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("span,quote,blocks", [
    ("Turnover rose to \u00a32.9m in 2024, up from \u00a32.4m in 2023.", "Turnover was 2.4m in 2023 and 2.9m in 2024.", False),
    ("Complaints fell to 27 in 2024, down from 33 in 2023.", "Complaints were 33 in 2023 and 27 in 2024.", False),
    ("Staff rose to 82 in 2024 (up from 70 in 2023).", "Staff 70 in 2023, 82 in 2024.", False),
    ("Energy use fell from 1,420 thousand kWh in 2023 to 1,310 thousand kWh in 2024.", "Energy use 1,420 (000) kWh in 2023 and 1,310 (000) kWh in 2024.", False),
    ("Energy use fell to 1,310 thousand kWh in 2024, from 1,420 thousand kWh in 2023.", "Energy use: 1,420 (000) kWh in 2023, 1,310 (000) kWh in 2024.", False),
    ("Energy use fell in 2024, to 1,310 million kWh.", "Energy use 1,310 m kWh in 2024.", False),
    ("Turnover rose in 2024, while costs were cut to 1.2m.", "Turnover rose in 2024. Costs were 1.5m in 2024 and 1.2m in 2025.", False),
    # invented tails stay blocked
    ("Turnover rose in 2024, while costs were cut.", "Turnover rose in 2024.", True),
    ("Turnover rose in 2024, while costs were cut to 0.2m.", "Turnover rose in 2024.", True),
    ("Staff rose to 82 in 2024, up from 70 and will double next year.", "Staff 70 in 2023, 82 in 2024.", True),
    ("Energy use fell to 1,310 in 2024, a tenfold fall.", "Energy use 1,420 in 2023 and 1,310 in 2024.", True),
    ("Energy use fell from 1,420 in 2023 to 1,310 in 2024, forecast to halve.", "Energy use 1,420 in 2023 and 1,310 in 2024.", True),
    ("Energy use fell, 1,310 thousand kWh in 2024.", "Energy use 1,310 kWh in 2024.", True),
    ("Staff rose to 82 in 2024, while turnover halved.", "Staff rose to 82 in 2024.", True),
    ("Staff rose to 82 in 2024, and we also won 14 contracts.", "Staff rose to 82 in 2024 and we won contracts.", True),
    ("Staff rose to 82 in 2024, due to 30 new bids.", "Staff rose to 82 in 2024.", True),
    ("Staff rose to 82 in 2024, and margins improved as well.", "Staff rose to 82 in 2024.", True),
    ("Staff rose to 82 in 2024, and we opened two depots.", "Staff rose to 82 in 2024 and opened a depot.", True),
    ("Staff rose to 82 in 2024, with 10 per cent apprentices.", "Staff rose to 82 in 2024.", True),
])
def test_tail_unit_round2(span, quote, blocks, flat):
    if flat:
        span = " ".join(span.split())
    assert tl.unbacked(span, quote, []) == blocks


def test_thousands_comma_not_a_break():
    assert tl._tails("Energy use fell to 1,420 thousand kWh in 2024.") == []
    assert tl._tails("Energy use fell, a tenfold fall.") == [" a tenfold fall."]


@pytest.mark.parametrize("flat", [False, True])
@pytest.mark.parametrize("span,quote", [
    ("Staff rose to 82 in 2024, while complaints fell in 2024.", "In 2024 we employed 82 staff."),
    ("Staff rose to 82 in 2024, while turnover also rose in 2024.", "In 2024 we employed 82 staff."),
    ("Staff rose to 82 in 2024; turnover also increased over 2023 and 2024.", "In 2023 and 2024 we employed 82 staff."),
    ("Staff rose to 82 [E-1] and will double next year.", "Staff rose to 82."),
    ("Staff rose to 82 in 2024 [E-1] as did turnover.", "Staff rose to 82 in 2024."),
    ("Staff rose to 82 [E-1] and complaints fell.", "Staff rose to 82."),
    ("Staff rose to 82 [E-1] and we expect more next year.", "Staff rose to 82."),
])
def test_round3_must_block(span, quote, flat):
    if flat:
        span = " ".join(span.split())
    assert tl.unbacked(span, quote, [])


def test_scale_linear_ratio():
    import time
    q = "1" * 8000
    def t(x):
        s = time.perf_counter(); tl._SCALE.search(x); return time.perf_counter() - s
    base = t("1" * 800 + " ")
    big = t(q + " ")
    assert big < max(base * 60, 0.05)
