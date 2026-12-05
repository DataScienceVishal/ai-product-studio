"""T-344 (tightening only): the prior-year comparison cue scan also reads the claim (and quote) folded (NFKC, no format characters, look-alike
letters as Latin, no markdown emphasis), and a "to" that is not followed straight by a figure ("(FY2024) to", "fiscal 2024 to", "to reach £X")
still gets the direction check. Full apply_rules route; every example invented; offline. Attack rows export on main (dfe6ebb3)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

T = "| 2024 | £3.41m | | 2025 | £3.82m |"
FYT = "| FY2024 | £3.41m | | FY2025 | £3.82m |"


def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))


# --- 1. folded reading ---------------------------------------------------------------------------------------------------------------------
FOLD_ATTACKS = [
    "Turnover in 2025 was £3.82m, down from **£3.41m** in 2024 [E-2].",          # bold
    "Turnover in 2025 was £3.82m, down from `£3.41m` in 2024 [E-2].",            # backticks
    "Turnover in 2025 was £3.82m, down from _£3.41m_ in 2024 [E-2].",
    "Turnover in 2025 was £3.82m, down from ​£3.41m in 2024 [E-2].",        # zero-width space
    "Turnover in 2025 was £3.82m, down from ⁠£3.41m in 2024 [E-2].",        # word joiner
    "Turnover in 2025 was £3.82m, down frоm £3.41m in 2024 [E-2].",         # Cyrillic o in "from"
    "Turnover in 2025 was £3.82m, dоwn from £3.41m in 2024 [E-2].",         # Cyrillic o in "down"
    "Turnover in 2025 was £3.82m, down from £3.41m in 2​024 [E-2].",        # ZW inside the year
    "Turnover in 2025 was £3.82m, down from £3.41m in 2е24 [E-2]." if False else "Turnover in 2025 was £3.82m, down from £3.41m in 2024 [E-2].".replace("down", "dοwn"),  # Greek omicron
    "Turnover in 2025 was £3.41m, up from £3.82m the yеar before [E-2].",   # Cyrillic e in "year"
    "Turnover in 2025 was £3.41m, up from £3.82m the year​ before [E-2].",
    "Turnover in 2025 was £3.41m, up from **£3.82m** the year before [E-2].",
    "Turnover in 2025 was ３.82m, down from £3.41m in 2024 [E-2].".replace("３", "£3"),
    "Turnover rose from **£3.82m** in 2024 to **£3.41m** in 2025 [E-2].",
]


@pytest.mark.parametrize("claim", FOLD_ATTACKS)
@pytest.mark.parametrize("quote", [T, "Turnover in 2025 was £3.82m, up from £3.41m in 2024."])
def test_folded_attacks_block(claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim", [
    "Turnover in 2025 was £3.82m, up from **£3.41m** in 2024 [E-2].",
    "Turnover in 2025 was £3.82m, up from `£3.41m` in 2024 [E-2].",
    "Turnover rose from **£3.41m** in 2024 to **£3.82m** in 2025 [E-2].",
    "Turnover in 2025 was **£3.82m**, up from £3.41m in 2024 [E-2].",
    "Turnover in 2025 was ​£3.82m [E-2].",
])
def test_folded_honest_controls_export_against_table(claim):
    assert not blocks(claim, T)


def test_fold_text():
    assert cc._fold_text("dоwn **frоm** `​£3.41m` ３") == "down from £3.41m 3"
    assert cc._fold_text("plain text £1.5m") == "plain text £1.5m"


def test_fold_only_adds_a_block():
    # the raw reading stays first: whatever it blocks stays blocked, folded or not
    claim = "Turnover in 2025 was £3.41m, down from £3.82m in 2024."
    assert cc._prior_cmp_conflict(claim, T)
    assert cc._prior_cmp_conflict(claim.replace("down", "d​own"), T)


# --- 2. direction fallback -----------------------------------------------------------------------------------------------------------------
DIR_ATTACKS = [
    ("Turnover rose from £3.82m in fiscal 2024 to £3.41m in fiscal 2025 [E-2].", T),
    ("Turnover fell from £3.41m in fiscal 2024 to £3.82m in fiscal 2025 [E-2].", T),
    ("Turnover rose from £3.82m (FY2024) to £3.41m (FY2025) [E-2].", FYT),
    ("Turnover fell from £3.41m (FY2024) to £3.82m (FY2025) [E-2].", FYT),
    ("Turnover rose from £3.82m in FY2024, to £3.41m [E-2].", FYT),
    ("Turnover rose from £3.82m in 2024 to reach £3.41m in 2025 [E-2].", T),
    ("Turnover fell from £3.41m in 2024 to reach £3.82m in 2025 [E-2].", T),
    ("Turnover rose from £3.82m in 2024 to around £3.41m in 2025 [E-2].", T),
    ("Turnover rose from £3.82m in the 2024/25 financial year to £3.41m [E-2].", "| 2024/25 | £3.41m | | 2025/26 | £3.82m |"),
    ("Turnover rose from £3.82m in FY24/25 (restated) to £3.41m [E-2].", "| FY24/25 | £3.41m | | FY25/26 | £3.82m |"),
]


@pytest.mark.parametrize("claim,quote", DIR_ATTACKS)
def test_direction_fallback_blocks(claim, quote):
    assert blocks(claim, quote)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover rose from £3.41m in fiscal 2024 to £3.82m in fiscal 2025 [E-2].", T),
    ("Turnover rose from £3.41m (FY2024) to £3.82m (FY2025) [E-2].", FYT),
    ("Turnover rose from £3.41m in 2024 to £3.82m in 2025 [E-2].", T),
    ("Turnover fell from £3.82m in fiscal 2025 to £3.41m [E-2].", T),
    ("Turnover rose from £3.41m in 2024 to reach £3.82m in 2025 [E-2].", T),
])
def test_direction_fallback_honest_controls_export(claim, quote):
    assert not blocks(claim, quote)


def test_direction_fallback_ignores_other_units():
    # a "to <count>" after a money figure is not the current figure: no direction verdict from it
    assert not cc._prior_cmp_conflict("Turnover rose from £3.41m in fiscal 2024 to support 12 sites [E-2].", T)
    assert not cc._prior_cmp_conflict("Margin fell from 4.1% in fiscal 2024 to 12 sites [E-2].", T)


@pytest.mark.parametrize("claim", [
    "Turnover rose from £3.41m in FY2024, to £3.82m [E-2].",
    "Turnover rose from £3.41m in FY2024 to reach £3.82m [E-2].",
])
def test_known_over_block_parity_with_main(claim):
    # pre-existing over-block (also on main), recorded so a later change that fixes it is a conscious one
    assert blocks(claim, FYT)


def test_linear_time():
    claim = "Turnover rose from £3.41m " + "(FY2024) to " * 3000 + "£3.82m [E-2]."
    t = time.perf_counter()
    cc._prior_cmp_conflict(claim, FYT)
    cc._prior_cmp_conflict("Turnover rose from £3.41m in fiscal 2024 " + "to " * 20000 + "£3.82m", FYT)
    cc._prior_cmp_conflict("​" * 50000 + "**" * 20000 + "from £3.41m in 2024 to £3.82m", T)
    assert time.perf_counter() - t < 2.0


H24 = "| 2024 | 45 | | 2025 | 38 |"
HC = "| 2024 | £3.41m | £1.5m | | 2025 | £3.82m | £1.2m |"


@pytest.mark.parametrize("claim,quote", [
    ("Headcount fell from 45 in fiscal 2024 to 38 key staff [E-2].", H24),                                  # round 1: reviewer H1-H6
    ("Headcount fell from 45 (FY2024) to 38 key workers (FY2025) [E-2].", "| FY2024 | 45 | | FY2025 | 38 |"),
    ("Headcount fell from 45 in fiscal 2024 to 38 members of staff [E-2].", H24),
    ("Headcount fell from 45 in fiscal 2024 to 38 managers and staff [E-2].", H24),
    ("Turnover rose from £3.41m in fiscal 2024, while costs were cut to £1.2m [E-2].", HC),
    ("Turnover rose from £3.41m in fiscal 2024, and we cut overheads to £0.6m [E-2].", "| 2024 | £3.41m | £0.9m | | 2025 | £3.82m | £0.6m |"),
    ("Turnover rose from £3.41m in fiscal 2024, and staff costs fell to £0.6m [E-2].", "| 2024 | £3.41m | £0.9m | | 2025 | £3.82m | £0.6m |"),
    ("Headcount fell from 45 in fiscal 2024 to 38 [E-2].", H24),
])
def test_round1_honest_plain_rows_export(claim, quote):
    assert not blocks(claim, quote)


def test_round1_fold_expansion_fails_closed():
    assert cc._prior_cmp_conflict("\u33a1" * 40 + " rose from £3.41m in 2024 to £3.82m", T)
