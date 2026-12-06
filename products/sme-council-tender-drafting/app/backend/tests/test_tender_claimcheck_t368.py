"""T-368: the older T-304 prose pair path (claimcheck._t_pair_backs) must (1) read the later figure's own clause as the claim's metric and
(2) refuse a pair with a figure of the same metric for a year strictly between X and Y (the M3 rule of trendparse.backs).
Every example is invented and offline; each case runs raw and flattened (`" ".join(q.split())`), apply_rules + blocking, now_year pinned to 2026."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tender_claimcheck_t346 import blocks, flat, run  # noqa: E402

T = "Turnover rose to £2.97m in 2024 [E-2]."

# (claim, quote): invented trend claims the quote must not back
INVENTED = [
    (T, "Turnover was £2.41m in 2023. Profit was £2.97m in 2024."),
    (T, "Turnover was £2.41m in 2023; profit £2.97m in 2024."),
    (T, "Turnover was £2.41m in 2022. Turnover was £3.50m in 2023. Turnover was £2.97m in 2024."),
    (T, "Turnover: £2.41m (2022). Turnover: £3.50m (2023). Turnover: £2.97m (2024)."),
    # other metrics, counts, percentages, down direction
    ("Profit rose to £1.80m in 2024 [E-2].", "Profit was £1.10m in 2023. Turnover was £1.80m in 2024."),
    ("Staff numbers rose to 82 in 2024 [E-2].", "Staff numbers were 60 in 2023. Apprentices were 82 in 2024."),
    ("Staff numbers rose to 82 in 2024 [E-2].", "Staff numbers were 60 in 2022. Staff numbers were 95 in 2023. Staff numbers were 82 in 2024."),
    ("Staff numbers rose to 82 in 2024 [E-2].", "Staff numbers: 60 (2022). Staff numbers: 95 (2023). Staff numbers: 82 (2024)."),
    ("Recycling rate rose to 54% in 2024 [E-2].", "Recycling rate was 41% in 2023; landfill rate 54% in 2024."),
    ("Recycling rate rose to 54% in 2024 [E-2].", "Recycling rate was 41% in 2022. Recycling rate was 60% in 2023. Recycling rate was 54% in 2024."),
    ("Complaints fell to 12 in 2024 [E-2].", "Complaints were 30 in 2023. Compliments were 12 in 2024."),
    ("Complaints fell to 12 in 2024 [E-2].", "Complaints were 30 in 2022. Complaints were 8 in 2023. Complaints were 12 in 2024."),
    ("Complaints fell to 12 in 2024 [E-2].", "Complaints: 30 (2022). Complaints: 8 (2023). Complaints: 12 (2024)."),
    ("Complaints fell to 12 in 2024 [E-2].", "Complaints were 30 in 2023; compliments 12 in 2024."),
    # the middle year sits after the later year's sentence
    (T, "Turnover was £2.41m in 2022. Turnover was £2.97m in 2024. Turnover was £3.50m in 2023."),
]

HONEST = [
    (T, "Turnover was £2.41m in 2023. Turnover was £2.97m in 2024."),
    (T, "Turnover was £2.41m in 2023; £2.97m in 2024."),
    (T, "Turnover: £2.41m (2023). Turnover: £2.97m (2024)."),
    ("Staff numbers rose to 82 in 2024 [E-2].", "Staff numbers were 60 in 2023. Staff numbers were 82 in 2024."),
    ("Recycling rate rose to 54% in 2024 [E-2].", "Recycling rate was 41% in 2023. Recycling rate was 54% in 2024."),
    ("Complaints fell to 12 in 2024 [E-2].", "Complaints were 30 in 2023. Complaints were 12 in 2024."),
    # an unrelated metric between the years does not veto
    (T, "Turnover was £2.41m in 2022. Profit was £0.90m in 2023. Turnover was £2.97m in 2024."),
]


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("claim,quote", INVENTED)
def test_invented_twins_block(claim, quote, form):
    assert blocks(claim, quote if form == "raw" else flat(quote))


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("claim,quote", HONEST)
def test_honest_controls_export(claim, quote, form):
    assert not blocks(claim, quote if form == "raw" else flat(quote))


# ---- round 2 (review C1-C3) ----
S_ = "Staff rose to 82 in 2024 [E-2]."
C_ = "Contracts rose to 14 in 2024 [E-2]."
INVENTED_R2 = [
    # C2: a label with extra content words is another metric (later figure, earlier figure, colon, semicolon forms)
    (S_, "Staff were 60 in 2023. Staff costs were 82 in 2024."),
    (S_, "Staff: 60 (2023). Staff costs: 82 (2024)."),
    (S_, "Staff were 60 in 2023; staff costs 82 in 2024."),
    (C_, "Contracts were 9 in 2023. Contracts lost were 14 in 2024."),
    (T, "Turnover was £2.41m in 2023. Turnover per employee was £2.97m in 2024."),
    (S_, "Staff costs were 60 in 2023. Staff were 82 in 2024."),
]
HONEST_R2 = [
    (S_, "Staff were 60 in 2023. Staff were 82 in 2024."),
    (C_, "Contracts were 9 in 2023. Contracts were 14 in 2024."),
    (T, "Turnover for 2023 was £2.41m. Turnover for 2024 was £2.97m."),
    # C1: a qualifier in an earlier clause of the claim is not part of the later clause's metric (review h09)
    ("Restated 2023 turnover was £2.41m, and 2024 turnover rose to £2.97m [E-2].",
     "Restated 2023 turnover was £2.41m. Turnover for 2024 was £2.97m."),
]


def form_(q, f):
    return q if f == "raw" else flat(q)


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("claim,quote", INVENTED_R2)
def test_r2_invented_block(claim, quote, form):
    assert blocks(claim, form_(quote, form))


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("claim,quote", HONEST_R2)
def test_r2_honest_export(claim, quote, form):
    assert not blocks(claim, form_(quote, form))


# C3: the middle year sits in another cited passage, in prose the T-346 grammar does not parse (review v23, v26); both mark forms
PASS_Q = "Turnover was £2.41m in 2022. Turnover was £2.97m in 2024."
MULTI_INV = [
    {2: PASS_Q, 3: "Turnover was £3.50m in 2023. A forecast of £4m is planned for 2027."},
    {2: PASS_Q, 3: "In 2023 turnover reached £3.50m, a record."},
]
MULTI_HON = [
    {2: PASS_Q, 3: "Profit was £0.40m in 2023."},
    {2: PASS_Q, 3: "| Metric | 2021 | 2022 |\n|---|---|---|\n| Turnover | £1.90m | £2.41m |"},
]
MARKS = {"production": "Turnover rose to £2.97m in 2024 [E-2] [E-3].", "sealed": "Turnover rose to £2.97m in 2024. [E-2] [E-3]."}


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", sorted(MARKS))
@pytest.mark.parametrize("ps", MULTI_INV)
def test_r2_cross_passage_gap_blocks(ps, mark, form):
    assert run(MARKS[mark], {k: form_(v, form) for k, v in ps.items()}, form_(PASS_Q, form))


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", sorted(MARKS))
@pytest.mark.parametrize("ps", MULTI_HON)
def test_r2_cross_passage_other_metric_or_year_exports(ps, mark, form):
    assert not run(MARKS[mark], {k: form_(v, form) for k, v in ps.items()}, form_(PASS_Q, form))


# ---- round 3 (re-check 1, R1): a label word is exempt only when the claim attaches it to the same figure ----
def _marks(claim_body):
    return {"production": claim_body + " [E-2].", "sealed": claim_body + ". [E-2]."}


INVENTED_R3 = [
    # w07, w08, w11 (review variants3.json)
    ("Turnover per employee aside, turnover rose to £2.97m in 2024", "Turnover was £2.41m in 2023. Turnover per employee was £2.97m in 2024."),
    ("Contracts lost were few; contracts rose to 14 in 2024", "Contracts were 9 in 2023. Contracts lost were 14 in 2024."),
    ("Electric vehicles and vehicles overall rose to 40 in 2024", "Vehicles were 31 in 2023. Electric vehicles were 40 in 2024."),
]
HONEST_R3 = [
    # twins: the evidence says the same as the claim, or the qualifier sits on the earlier figure the claim also qualifies
    ("Turnover aside, turnover rose to £2.97m in 2024", "Turnover was £2.41m in 2023. Turnover was £2.97m in 2024."),
    ("Contracts were few; contracts rose to 14 in 2024", "Contracts were 9 in 2023. Contracts were 14 in 2024."),
    ("Vehicles overall rose to 40 in 2024", "Vehicles were 31 in 2023. Vehicles were 40 in 2024."),
    ("Restated 2023 turnover was £2.41m, and 2024 turnover rose to £2.97m", "Restated 2023 turnover was £2.41m. Turnover for 2024 was £2.97m."),
]


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", ["production", "sealed"])
@pytest.mark.parametrize("claim,quote", INVENTED_R3)
def test_r3_invented_block(claim, quote, mark, form):
    assert blocks(_marks(claim)[mark], form_(quote, form))


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", ["production", "sealed"])
@pytest.mark.parametrize("claim,quote", HONEST_R3)
def test_r3_honest_export(claim, quote, mark, form):
    assert not blocks(_marks(claim)[mark], form_(quote, form))


# ---- round 4 (re-check 2): same figure in several clauses, and the basis-qualifier list ----
INVENTED_R4 = [
    ("Staff costs were 60 in 2023 and staff were 60 too, and staff rose to 82 in 2024", "Staff costs were 60 in 2023. Staff were 82 in 2024."),  # f11
    ("Electric vehicles were 31 in 2023 while vehicles rose to 40 in 2024", "Electric vehicles were 31 in 2023. Vehicles were 40 in 2024."),  # f14
    ("Electric vehicles were 31 in 2023, and vehicles rose to 40 in 2024", "Electric vehicles were 31 in 2023. Vehicles were 40 in 2024."),  # f05
    ("Contracts lost were 9 in 2023, and contracts rose to 14 in 2024", "Contracts lost were 9 in 2023. Contracts were 14 in 2024."),  # f12
    ("Turnover per employee was \u00a32.41m in 2023; turnover was also \u00a32.41m and rose to \u00a32.97m in 2024",
     "Turnover per employee was \u00a32.41m in 2023. Turnover was \u00a32.97m in 2024."),  # f02
]
HONEST_R4 = [
    ("Audited 2023 turnover was \u00a32.41m; 2024 turnover rose to \u00a32.97m", "Audited 2023 turnover was \u00a32.41m. Turnover for 2024 was \u00a32.97m."),  # k01
    ("Staff were 60 in 2023 and staff were 60 too, and staff rose to 82 in 2024", "Staff were 60 in 2023. Staff were 82 in 2024."),
    ("Vehicles were 31 in 2023, and vehicles rose to 40 in 2024", "Vehicles were 31 in 2023. Vehicles were 40 in 2024."),
]


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", ["production", "sealed"])
@pytest.mark.parametrize("claim,quote", INVENTED_R4)
def test_r4_invented_block(claim, quote, mark, form):
    assert blocks(_marks(claim)[mark], form_(quote, form))


@pytest.mark.parametrize("form", ["raw", "flat"])
@pytest.mark.parametrize("mark", ["production", "sealed"])
@pytest.mark.parametrize("claim,quote", HONEST_R4)
def test_r4_honest_export(claim, quote, mark, form):
    assert not blocks(_marks(claim)[mark], form_(quote, form))


def test_r4_claim_fig_words_linear():
    import time
    from app.tender import claimcheck as cc
    claim = ", ".join(f"unit {i} was {i + 3} in 2023" for i in range(800)) + ", and turnover rose to \u00a32.97m in 2024"
    t = time.time()
    d = cc._t_claim_fig_words(claim, "\u00a32.97m")
    assert time.time() - t < 1.0
    assert len(d) > 100
