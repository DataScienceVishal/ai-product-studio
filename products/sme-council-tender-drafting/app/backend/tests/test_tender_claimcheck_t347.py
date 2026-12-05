"""T-347 (tightening only): a trend claim's earlier figure must sit in a clause of the claim's own metric (or be a bare continuation), and a pair whose
clause span carries plan/target/forecast wording or a "by <later year>" is not a past trend. Full apply_rules route; every example invented; offline.
m04, f03 and r3x-24 of T-304-r1-attack.py exported on main (6eb17fa9)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402


@pytest.fixture(autouse=True)
def _pin_year(monkeypatch):
    monkeypatch.setattr(cc, "_now_year", lambda: 2026)


def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))


# earlier figure belongs to another metric in another sentence
OTHER_SENTENCE = [
    ("Missed bins fell to 1.2% in 2024 [E-2].", "Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024."),
    ("Fly-tipping incidents fell to 310 in 2024 [E-2].", "Complaints were 410 in 2023. Fly-tipping incidents were 310 in 2024."),
    ("Staff turnover rose to 14% in 2024 [E-2].", "Sickness absence was 9% in 2023. Staff turnover was 14% in 2024."),
    ("Recycling rose to 52% in 2024 [E-2].", "Landfill was 40% in 2023. Recycling was 52% in 2024."),
    ("Complaints fell to 120 in 2024 [E-2].", "Compliments were 200 in 2023. Complaints were 120 in 2024."),
]
# a plan or target read as a past rise
PLAN = [
    ("Turnover rose to £2.97m [E-2].", "We plan to grow turnover from £2.41m in 2023 to £2.97m by 2026."),
    ("Headcount rose to 95 [E-2].", "We aim to grow headcount from 70 in 2023 to 95 by 2027."),
    ("Revenue rose to £5.1m [E-2].", "Revenue will grow from £4.0m in 2023 to £5.1m in 2029."),
    ("Turnover rose to £2.97m [E-2].", "Turnover grew from £2.41m in 2023 to £2.97m by 2030."),
    ("Profit rose to £0.9m [E-2].", "Our target is profit up from £0.6m in 2023 to £0.9m in 2025."),
    ("Sales rose to £4.1m [E-2].", "Sales forecast: £3.0m in 2023 and £4.1m in 2028."),
]
# earlier figure belongs to another label, label-colon form
OTHER_LABEL = [
    ("Turnover rose to £2.97m in 2024 [E-2].", "Costs: £2.41m (2023). Turnover: £2.97m (2024)."),
    ("Profit rose to £0.9m in 2024 [E-2].", "Costs: £0.6m (2023). Profit: £0.9m (2024)."),
    ("Headcount rose to 95 in 2024 [E-2].", "Contractors: 70 (2023). Headcount: 95 (2024)."),
    ("Sales rose to £4.1m in 2024 [E-2].", "Wages: £3.0m (2023). Sales: £4.1m (2024)."),
    ("Recycling rate rose to 52% in 2024 [E-2].", "Landfill rate: 40% (2023). Recycling rate: 52% (2024)."),
]


@pytest.mark.parametrize("claim,quote", OTHER_SENTENCE + PLAN + OTHER_LABEL)
def test_invented_trend_blocks(claim, quote):
    assert blocks(claim, quote)


HON = [
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover 2023: £2.41m; 2024: £2.97m."),   # p08
    ("Headcount rose to 95 in 2024 [E-2].", "Headcount 2023: 70; 2024: 95."),
]


@pytest.mark.parametrize("claim,quote", HON)
def test_same_label_colon_form_still_exports(claim, quote):
    assert not blocks(claim, quote)


def test_pair_route_needs_same_metric_label():
    """The `_t_pair_backs` route fires only when the earlier figure's clause names the metric (or is a bare continuation)."""
    q = cc._quote_cells("Turnover 2023: £2.41m; 2024: £2.97m.")
    assert cc._t_pair_backs("up", 0.0, "£2.97m", q, ["turnover"])
    assert not cc._t_pair_backs("up", 0.0, "£2.97m", q, ["profit"])
    q2 = cc._quote_cells("Costs 2023: £2.41m; Turnover 2024: £2.97m.")
    assert not cc._t_pair_backs("up", 0.0, "£2.97m", q2, ["turnover"])


# round 2: reviewer's fresh invented variants (all must block)
R2_BLOCK = [
    ("Repairs completed rose to 820 in 2024 [E-2].", "Repairs reported were 610 in 2023. Repairs completed were 820 in 2024."),
    ("Response time fell to 3.1 days in 2024 [E-2].", "Resolution time was 4.2 days in 2023. Response time was 3.1 days in 2024."),
    ("Waste tonnage fell to 3,100 in 2024 [E-2].", "Recycled tonnage was 4,000 in 2023. Waste tonnage was 3,100 in 2024."),
    ("Collections rose to 5,400 in 2024 [E-2].", "Missed collections - 4,000 (2023). Collections - 5,400 (2024)."),
    ("Recycling rose to 60% [E-2].", "Recycling should reach 60% in 2027 from 45% in 2023."),
    ("Sites rose to 14 [E-2].", "Sites: 9 in 2023, rising to 14 by 2027 under our growth strategy."),
    ("Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and could reach £2.97m in 2027."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover target: £2.41m (2023). Turnover: £2.97m (2024)."),
]


@pytest.mark.parametrize("claim,quote", R2_BLOCK)
def test_r2_variants_block(claim, quote):
    assert blocks(claim, quote)


# round 2: honest council rows whose metric label holds a future-sounding noun, and a past "by <year>"
R2_HON = [
    ("Planning applications decided rose to 1,200 in 2024 [E-2].", "Planning applications decided rose from 950 in 2023 to 1,200 in 2024."),
    ("Planning applications decided rose to 1,200 in 2024 [E-2].", "Planning applications decided 2023: 950; 2024: 1,200."),
    ("Scheduled collections rose to 5,400 in 2024 [E-2].", "Scheduled collections 2023: 4,000; 2024: 5,400."),
    ("Project pipeline value rose to £3.1m in 2024 [E-2].", "Project pipeline value 2023: £2.2m; 2024: £3.1m."),
    ("Targets met rose to 18 in 2024 [E-2].", "Targets met 2023: 12; 2024: 18."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover: £2.41m in 2023; £2.97m by 2024."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover 2023: £2.41m; 2024: £2.97m (by 2024 year end)."),
    ("Turnover rose to £2.97m in 2024 [E-2].", "Turnover of £2.41m in 2023 rose to £2.97m by 2024."),
]


@pytest.mark.parametrize("claim,quote", R2_HON)
def test_r2_honest_rows_export(claim, quote):
    assert not blocks(claim, quote)


def test_by_year_follows_clock(monkeypatch):
    claim, quote = "Turnover rose to £2.97m [E-2].", "Turnover: £2.41m in 2023; £2.97m by 2024."
    assert not blocks(claim, quote)
    monkeypatch.setattr(cc, "_now_year", lambda: 2024)
    assert blocks(claim, quote)
