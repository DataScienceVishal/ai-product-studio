"""T-368: the older T-304 prose pair path (claimcheck._t_pair_backs) must (1) read the later figure's own clause as the claim's metric and
(2) refuse a pair with a figure of the same metric for a year strictly between X and Y (the M3 rule of trendparse.backs).
Every example is invented and offline; each case runs raw and flattened (`" ".join(q.split())`), apply_rules + blocking, now_year pinned to 2026."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tender_claimcheck_t346 import blocks, flat  # noqa: E402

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
