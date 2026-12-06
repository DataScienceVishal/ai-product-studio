"""T-357: claim subject must match the table row; multiplier tolerance for k>=3; unlisted from-to verbs. All examples invented here. Offline.
Each case runs in the raw (line-keeping) and the flattened (whitespace-collapsed) form of the passage and quote."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402
from app.tender import trendclaims as tc  # noqa: E402

CAP = 1700
T2 = "| Measure | 2021 | 2022 | 2023 |\n|---|---|---|---|\n| Staff | 20 | 25 | 30 |\n| Budget £k | 100 | 250 | 400 |\n"
T_CREW = "| Measure | 2021 | 2022 | 2023 |\n|---|---|---|---|\n| Crews | 6 | 9 | 12 |\n| Budget £k | 100 | 250 | 400 |\n"
T_ONE = "| Measure | 2021 | 2022 | 2023 |\n|---|---|---|---|\n| Crews | 6 | 9 | 12 |\n"
T_APP = "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 21 |\n"
T_TRI = "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 17 |\n"
T_X = "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 20 |\n"


def run(claim, passage, flat=False, now=2026):
    claim = claim[:-1] + " [E-1]." if claim.endswith(".") else claim + " [E-1]"
    p = " ".join(passage.split()) if flat else passage
    kept = {1: cc.keep_lines(p, CAP)}
    fl = {n: cc.flat_passage(t) for n, t in kept.items()}
    items = [cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(p.split()), reason=None)]
    old = cc._now_year
    cc._now_year = lambda: now
    try:
        return bool(cc.blocking(cc.apply_rules(claim, items, fl, set(), kept)))
    finally:
        cc._now_year = old


FORMS = [False, True]

# ---- item 1: subject / row label
INV1 = [
    ("Staff numbers more than doubled between 2021 and 2023.", T2 + "\n"),   # Staff 20->30 only 1.5x; Budget row is not about staff
    ("Staff numbers doubled between 2021 and 2023.", T_CREW),
    ("Crew numbers doubled from 2021 to 2023.", T_CREW.replace("| Crews | 6 | 9 | 12 |", "| Vans | 6 | 9 | 12 |")),
    ("Budget more than doubled between 2021 and 2023.", T2.replace("| Budget £k | 100 | 250 | 400 |", "| Spend £k | 100 | 250 | 400 |").replace("Staff | 20 | 25 | 30", "Wages | 20 | 25 | 30")),
    ("Vehicle numbers doubled between 2021 and 2023.", T_ONE),   # single row about crews
]
HON1 = [
    ("Crew numbers doubled from 2021 to 2023.", T_CREW),
    ("Crew numbers doubled between 2021 and 2023.", T_ONE),
    ("The number of crews doubled between 2021 and 2023.", T_CREW),
    ("The budget more than doubled between 2021 and 2023.", T_CREW),
    ("Crews doubled between 2021 and 2023.", T_CREW),
]


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("i", range(len(INV1)))
def test_item1_invented_blocks(i, flat):
    assert run(INV1[i][0], INV1[i][1], flat)


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("i", range(len(HON1)))
def test_item1_honest_exports(i, flat):
    if flat and HON1[i][1].count("\n| ") >= 2:   # flat multi-row tables are not read (G9, fail closed, as on main): honest ones block when flattened
        assert run(HON1[i][0], HON1[i][1], flat)
        return
    assert not run(HON1[i][0], HON1[i][1], flat)


def test_subject_unit():
    assert tc._subject("Staff numbers more than doubled between 2021", "up", tc.Decimal(2)) == {"staff"}
    assert tc._row_matches("Crews", {"crew"}) and tc._row_matches("Missed bins", {"missed", "bin"})
    assert not tc._row_matches("Budget £k", {"staff"})


# ---- item 2: k >= 3 tolerance
INV2 = [
    ("Apprentice numbers quadrupled between 2020 and 2024.", T_X.replace("20", "27") if False else "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 14 |\n"),
    ("Apprentice numbers tripled between 2020 and 2024.", "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 19 |\n"),
    ("Apprentice numbers quadrupled between 2020 and 2024.", "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 30 |\n"),
    ("Apprentice numbers doubled between 2020 and 2024.", "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 10.6 |\n"),
]
HON2 = [
    ("Apprentice numbers quadrupled between 2020 and 2024.", T_APP),
    ("Apprentice numbers quadrupled between 2020 and 2024.", T_X),
    ("Apprentice numbers tripled between 2020 and 2024.", "| Measure | 2020 | 2024 |\n|---|---|---|\n| Apprentices | 5 | 15.6 |\n"),
    ("Apprentice numbers more than tripled between 2020 and 2024.", T_TRI),
]


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("i", range(len(INV2)))
def test_item2_invented_blocks(i, flat):
    assert run(INV2[i][0], INV2[i][1], flat)


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("i", range(len(HON2)))
def test_item2_honest_exports(i, flat):
    assert not run(HON2[i][0], HON2[i][1], flat)


# ---- item 3: unlisted from-to verbs
PROSE = "Response times were 30 minutes in 2022 and 41 minutes in 2023. Crews cost £8m in 2022 and £5m in 2023."
VERBS_DOWN = ["plummeted", "contracted", "trimmed", "lowered", "tailed off", "slashed"]
VERBS_UP = ["spiked"]
P_UP = "Response times rose from 30 to 41 minutes between 2022 and 2023."
P_DOWN = "Costs fell from £8m to £5m."


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("v", VERBS_DOWN)
def test_item3_down_verb_wrong_way_blocks(v, flat):
    assert run(f"Response times {v} from 30 to 41.", P_UP, flat)
    assert run(f"Response times {v} to 41, from 30.", P_UP, flat)


@pytest.mark.parametrize("flat", FORMS)
@pytest.mark.parametrize("v", VERBS_DOWN)
def test_item3_down_verb_right_way_exports(v, flat):
    assert not run(f"Costs {v} from £8m to £5m.", P_DOWN, flat)


@pytest.mark.parametrize("flat", FORMS)
def test_item3_up_verb(flat):
    assert run("Costs spiked from £8m to £5m.", P_DOWN, flat)
    assert not run("Response times spiked from 30 to 41 minutes.", P_UP, flat)


def test_item3_unit_self_contradiction():
    assert tc.unbacked("Costs plummeted from 5 to 8.", "x", [])
    assert not tc.unbacked("Costs plummeted from 8 to 5.", "x", [])


# ---- linear time on adversarial input (~5000 chars)
def test_timing_adversarial():
    rows = "".join(f"| Staff group {i} | {i} | {i + 1} | {i + 2} |\n" for i in range(150))
    cases = [
        ("Staff numbers more than doubled between 2021 and 2023. " + "staff " * 600, "| Measure | 2021 | 2022 | 2023 |\n|---|---|---|---|\n" + rows),
        ("Costs plummeted from " + "1 " * 1200 + "to 5.", "x " * 2000),
        ("Numbers quadrupled " + "to 4 from 1, " * 300, "1 " * 2500),
    ]
    for claim, passage in cases:
        for flat in FORMS:
            t = time.perf_counter()
            run(claim, passage, flat)
            assert time.perf_counter() - t < 1.0
