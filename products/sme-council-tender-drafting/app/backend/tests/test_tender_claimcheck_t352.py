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
