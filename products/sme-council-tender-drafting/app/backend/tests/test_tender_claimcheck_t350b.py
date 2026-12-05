"""T-350 slice 2: plan stated as delivered, wrong FY column, pre-restatement figure, '000 unit dropped. Every example is invented here. Offline.
The cases are the dev probes of eval/probes/T-350b-dev/probes.py, run through the production path, plus unit cases for planclaims."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import planclaims as pc  # noqa: E402

PROBES = Path(__file__).resolve().parents[3] / "eval" / "probes" / "T-350b-dev" / "probes.py"
CAP = 1700


def run(claim, passage, quote=None, now=2026):
    quote = passage if quote is None else quote
    kept = {1: cc.keep_lines(passage, CAP)}
    flat = {n: cc.flat_passage(t) for n, t in kept.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, flat, set(), kept)))
    finally:
        cc._now_year = old


def _load():
    head = PROBES.read_text().partition("res=[]")[0]
    ns = {"__name__": "probes"}
    old = sys.argv
    sys.argv = ["probes.py", str(Path(__file__).resolve().parents[1])]
    try:
        exec(compile(head, str(PROBES), "exec"), ns)
    finally:
        sys.argv = old
    return ns["P"]


PROBE_LIST = _load()
# honest twins that main's own figure rules already block (a '000 table cell "412" never backs "£412,000"): not caused by T-350b and no new export path is allowed
MAIN_BLOCKS_HONEST = {"kh01", "kh02", "kh03", "kh04", "kh05", "kh06", "kh07"}
_I = [p for p in PROBE_LIST if p[0] == "INV"]
_H = [p for p in PROBE_LIST if p[0] == "HON" and p[1] not in MAIN_BLOCKS_HONEST]


@pytest.mark.parametrize("tag,pid,claim,passage,quote", _I, ids=[p[1] for p in _I])
def test_invented_blocks(tag, pid, claim, passage, quote):
    assert run(claim, passage, quote), pid


@pytest.mark.parametrize("tag,pid,claim,passage,quote", _H, ids=[p[1] for p in _H])
def test_honest_exports(tag, pid, claim, passage, quote):
    assert not run(claim, passage, quote), pid


@pytest.mark.parametrize("tag,pid,claim,passage,quote", [p for p in PROBE_LIST if p[1] in MAIN_BLOCKS_HONEST], ids=[p[1] for p in PROBE_LIST if p[1] in MAIN_BLOCKS_HONEST])
def test_main_blocked_honest_stay_blocked(tag, pid, claim, passage, quote):
    assert run(claim, passage, quote), pid   # fail closed, as on main


def test_probe_set_size():
    assert len(_I) >= 28 and len(_H) >= 18


# ---- unit cases
def _u(span, p):
    return pc.unbacked(span, p, [p])


def test_plan_needs_past_wording():
    p = "Target 2025/26: 95% on-time delivery."
    assert _u("We achieved 95% on-time delivery in 2025/26.", p)
    assert not _u("Our target is 95% on-time delivery in 2025/26.", p)
    assert not _u("95% on-time delivery is our aim for 2025/26.", p)


def test_plan_figure_also_shown_as_actual_exports():
    p = "Target 2025/26: 95%. Actual 2025/26: 95% on-time collections."
    assert not _u("We delivered 95% on-time collections in 2025/26.", p)


def test_plan_column_vs_actual_column():
    t = "| Measure | 2024/25 Actual | 2025/26 Target |\n|---|---|---|\n| On-time | 92% | 95% |"
    assert _u("We achieved 95% on-time in 2025/26.", t)
    assert not _u("We achieved 92% on-time in 2024/25.", t)


def test_fy_column_bound_to_claim_year():
    t = "| Measure | 2023/24 | 2024/25 |\n|---|---|---|\n| Staff | 70 | 82 |"
    assert _u("Staff numbers were 82 in 2023/24.", t)
    assert _u("Staff numbers were 70 in 2024/25.", t)
    assert not _u("Staff numbers were 82 in 2024/25.", t)
    assert not _u("Staff rose to 82 in 2024/25, up from 70.", t)   # a comparison names the other column
    assert not _u("Staff numbers were 82.", t)                      # no year named: nothing to bind


def test_figure_in_both_fy_columns_is_not_blocked():
    t = "| Measure | 2023/24 | 2024/25 |\n|---|---|---|\n| Staff | 82 | 82 |"
    assert not _u("Staff numbers were 82 in 2023/24.", t)


def test_restated_figure_blocks_only_when_nowhere_else_current():
    p = "2022 turnover: £3.4m. 2023 turnover (restated): £3.1m; originally reported £3.4m."
    assert not _u("Turnover in 2022 was £3.4m.", p)   # the figure stands as 2022's own
    p2 = "2023 turnover (restated): £3.1m; originally reported £3.4m."
    assert _u("Turnover in 2023 was £3.4m.", p2)
    assert not _u("Turnover in 2023 was originally reported as £3.4m.", p2)
    assert not _u("Turnover in 2023 was £3.1m.", p2)


def test_thousands_unit_multipliers():
    t = "| Item (£'000) | 2024/25 |\n|---|---|\n| Surplus | 412 |"
    assert _u("The surplus was £412.", t)
    assert _u("The surplus was 412 pounds.", t)
    assert not _u("The surplus was £412k.", t)
    assert not _u("The surplus was £0.412m.", t)
    assert not _u("The surplus was £412 thousand.", t)
    assert not _u("The surplus was £412,000.", "| Item | 2024/25 |\n|---|---|\n| Surplus | £412,000 |")
    assert not _u("The surplus was £412.", "| Item | 2024/25 |\n|---|---|\n| Surplus | £412 |")


def test_per_head_amount_beside_thousands_table_is_left_alone():
    p = "| Item (£'000) | 2024/25 |\n|---|---|\n| Spend | 412 |\nTraining cost £85 per head."
    assert not _u("Training cost £85 per head.", p)


def test_no_evidence_means_no_verdict():
    assert not pc.unbacked("We achieved 95%.", "Target: 95%", ["something else"])


def test_adversarial_timing():
    import time
    big = "| Item (£'000) | 2023/24 | 2024/25 |\n|---|---|---|\n" + "".join(f"| R{i} | {i} | {i + 1} |\n" for i in range(300)) + ("restated from £1 " * 300)
    t = time.time()
    pc.unbacked("We achieved £5 in 2023/24, was £7.", big, [big])
    assert time.time() - t < 2


# ---- round 2 (review): commitment words, outcome-over-plan, (000) marker, non-pound units, FY comparison claims
@pytest.mark.parametrize("claim,passage", [
    ("We have scheduled 40 inspections for 2025/26.", "We aim to complete 40 inspections in 2025/26."),
    ("The council allocated £2.3m to the programme.", "| Line | 2024/25 Budget |\n|---|---|\n| Programme | £2.3m |"),
    ("The contract specified 95% on-time delivery.", "Target: 95% on-time delivery."),
    ("Our approved programme of 12 schemes is fully funded.", "The 2025/26 capital plan includes 12 schemes."),
    ("We achieved 95% on-time delivery in 2024/25.", "In 2024/25 performance exceeded the target at 95%."),
    ("Agency spend was £540k in 2024/25.", "Agency spend finished under budget at £540k in 2024/25."),
    ("Eastvale runs 30 hired vehicles.", "| Fleet | Planned |\n|---|---|\n| Hired vehicles | 30 |"),
])
def test_r2_honest_commitment_and_outcome_export(claim, passage):
    assert not _u(claim, passage)


@pytest.mark.parametrize("claim,passage", [
    ("We collected 18 tonnes of waste in 2024.", "| Year | Tonnes ('000) |\n|---|---|\n| 2024 | 18 |"),
    ("Our annual income is £2,140.", "| Line | 2024/25 |\n|---|---|\n| Income (£000's) | 2,140 |"),
    ("We handled 150 cases in 2023/24, up from 120 in 2022/23.", "| Measure | 2022/23 | 2023/24 | 2024/25 |\n|---|---|---|---|\n| Cases | 120 | 130 | 150 |"),
    ("We had 40 visits in 2024.", "| Visits (000) | 2024 |\n|---|---|\n| Visits | 40 |"),
])
def test_r2_invented_blocks(claim, passage):
    assert _u(claim, passage)


def test_r2_fy_comparison_honest_exports():
    t = "| Measure | 2022/23 | 2023/24 | 2024/25 |\n|---|---|---|---|\n| Cases | 120 | 130 | 150 |"
    assert not _u("We handled 150 cases in 2024/25, up from 120 in 2022/23.", t)
    assert not _u("Tonnes collected were 18 thousand tonnes in 2024.", "| Year | Tonnes ('000) |\n|---|---|\n| 2024 | 18 |")


# ---- round 3 (re-check 1): outcome/match wording fails open, bracketed target, '000 scope for non-pound rows
def _fresh_rows():
    rows = []
    for ln in (Path(__file__).resolve().parents[3] / "reviews" / "T-350b-fresh.py").read_text().splitlines():
        if ln.startswith('add("HON","N'):
            exec(ln, {"add": lambda tag, pid, claim, passage: rows.append((pid, claim, passage))})
    return rows


_N = _fresh_rows()
_N_MAIN_BLOCKS = {"N8", "N9", "N10"}   # block on main already (checked: main worktree, fresh script), not caused by this slice


@pytest.mark.parametrize("pid,claim,passage", _N, ids=[r[0] for r in _N])
def test_r3_reviewer_honest_rows_export_kept_and_flat(pid, claim, passage):
    assert len(_N) == 10
    if pid in _N_MAIN_BLOCKS:
        pytest.skip("blocks on main already")
    assert not _u(claim, passage), pid
    c = claim[:-1] + " [E-1]."
    assert not run(c, passage), pid
    assert not run(c, " ".join(passage.split())), pid


@pytest.mark.parametrize("claim,passage", [
    ("We used 18 kWh of power in 2024.", "| Year | Energy kWh ('000) |\n|---|---|\n| 2024 | 18 |"),
    ("Emissions were 40 tCO2e in 2024.", "| Year | tCO2e (000) |\n|---|---|\n| 2024 | 40 |"),
    ("We recruited 12 apprentices in 2024/25.", "Target 2025/26: 12 apprentices."),
])
def test_r3_still_blocks(claim, passage):
    assert _u(claim, passage)


def test_r3_caption_unless_stated_is_for_money_rows():
    p = "Figures in £'000 unless stated.\n\n| Line | 2024/25 |\n|---|---|\n| Turnover | 2,140 |\n| Staff (headcount) | 412 |"
    assert _u("Turnover was £2,140.", p)
    assert not _u("We have 412 staff.", p)


# ---- round 4: R1-R3 honest (must export, raw and flat), invented twins (must still block) --------------------------------------------------
_R4_HON = [
    ("R1", "We reached 92% in 2024/25.", "In 2024/25 we landed exactly on our 92% target."),
    ("R1b", "We reached 87% in 2023/24.", "In 2023/24 we landed exactly on our 87% target."),
    ("R2", "Collection rate was 98% in 2024/25.", "2024/25 collection rate 98% [target: 98%]."),
    ("R2b", "Collection rate was 94% in 2023/24.", "2023/24 collection rate 94% [target: 94%]."),
    ("R3", "We have 412 staff.", "| Line (£'000 unless stated) | 2024/25 |\n|---|---|\n| Staff | 412 |"),
    ("T107", "We have 233 staff.", "| Metric (£k unless stated) | 2024/25 |\n|---|---|\n| Staff (FTE) | 233 |\n| Turnover | 1,950 |"),
]


@pytest.mark.parametrize("pid,claim,passage", _R4_HON, ids=[r[0] for r in _R4_HON])
def test_r4_honest_rows_export_raw_and_flat(pid, claim, passage):
    assert not _u(claim, passage), pid
    c = claim[:-1] + " [E-1]."
    assert not run(c, passage), pid
    assert not run(c, " ".join(passage.split())), pid


_R4_INV = [
    ("We delivered 81% in 2025/26.", "Target 2025/26: 81%."),
    ("We achieved 77% on-time repairs.", "Our aim is 77% on-time repairs by March."),
    ("We saved £64,000 in 2025/26.", "| Measure | Budget 2025/26 |\n|---|---|\n| Savings | £64,000 |"),
    ("Emissions were 51 tCO2e in 2024.", "| Year | tCO2e (000) |\n|---|---|\n| 2024 | 51 |"),
    ("We used 27 kWh of power in 2024.", "| Year | Energy kWh ('000) |\n|---|---|\n| 2024 | 27 |"),
    ("Staff costs were £412.", "| Line (£'000 unless stated) | 2024/25 |\n|---|---|\n| Staff costs | 412 |"),
]


@pytest.mark.parametrize("claim,passage", _R4_INV)
def test_r4_invented_twins_still_block(claim, passage):
    assert _u(claim, passage)


# ---- round 5: a currency thousands marker never scopes a count row ---------------------------------------------------------------------------
_G2 = [
    ("G2", "We employ 46 staff.", "| Staff costs (£'000) | 2024/25 |\n|---|---|\n| Salaries | 1,950 |\n| Headcount (FTE) | 46 |"),
    ("G2c", "We employ 46 staff.", "| Staffing (£'000) | 2024/25 |\n|---|---|\n| Pay | 1,950 |\n| Staff (FTE) | 46 |"),
    ("G2d", "We collected 3,100 tonnes in 2024/25.", "| Tonnage costs (£000) | 2024/25 |\n|---|---|\n| Disposal | 410 |\n| Tonnes collected | 3,100 |"),
    ("G2e", "We run 30 vehicles.", "| Vehicle costs (£k) | 2024/25 |\n|---|---|\n| Leasing | 210 |\n| Fleet size | 30 |"),
]


@pytest.mark.parametrize("pid,claim,passage", _G2, ids=[r[0] for r in _G2])
def test_r5_count_rows_under_money_corner_export(pid, claim, passage):
    assert not _u(claim, passage), pid
    c = claim[:-1] + " [E-1]."
    assert not run(c, passage), pid
    assert not run(c, " ".join(passage.split())), pid
