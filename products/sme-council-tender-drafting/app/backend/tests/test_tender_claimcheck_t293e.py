"""T-293e: two honest-draft false blocks fixed (S293U-02 financial-year header alias, S293U-15 fact-free intent shape), still fail closed.
Passages are collapsed as the app form delivers them (newlines to spaces). Every example is invented here. Offline, no model call."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"
E2 = ("| Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| | 2024 | £2.97m | £2m to £3m | 82 | "
      "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 97 |")
E2_APR = E2.replace("31 March", "30 April")
E2_NOHDR = E2.replace("Financial year to 31 March", "Year")
R24, R25 = "| 2024 | £2.97m | £2m to £3m | 82 |", "| 2025 | £3.41m | £3m to £5m | 91 |"


def item(span, verdict="supported", kind="factual", cited=(), quote=None):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


CL = item(CITED, cited=[1], quote=QUOTE)


def room(*sentences):
    return " ".join([CITED, CITED, CITED, CITED, *sentences])


def blocks(draft, claims, passages=None):
    return cc.blocking(cc.apply_rules(draft, claims, passages or {1: P1}, set()))


def fy_blocks(s, quote, e2=E2):
    return blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=quote)], {1: P1, 2: e2})


# ---- S293U-02
def test_header_alias_positive_both_claims():
    assert not fy_blocks("Turnover was £2.97m in the financial year to 31 March 2024 [E-2].", R24)
    assert not fy_blocks("Turnover was £3.41m, rising to £3.41m in the year to 31 March 2025 [E-2].", R25)
    assert not fy_blocks("Turnover rose to £3.41m in the year to 31 March 2025 [E-2].", R25)


@pytest.mark.parametrize("fy", ["year ended 31 March 2024", "fiscal year ending 31st March 2024"])
def test_header_alias_other_spellings(fy):
    assert not fy_blocks(f"Turnover was £2.97m in the {fy} [E-2].", R24)


@pytest.mark.parametrize("s,q", [
    ("Turnover was £2.97m in the year to 31 March 2025 [E-2].", R24),     # wrong year for the figure, 2024 row quoted
    ("Turnover was £2.97m in the year to 31 March 2025 [E-2].", R25),     # wrong year, 2025 row quoted
    ("Turnover was £3.41m in the financial year to 31 March 2024 [E-2].", R24),
    ("Turnover was £2.98m in the financial year to 31 March 2024 [E-2].", R24),   # wrong figure
    ("Turnover was £2.97m in the financial year to 31 March 2027 [E-2].", R24),   # year not in table
    ("Turnover was £2.97m in the financial year to 30 April 2024 [E-2].", R24),   # different day and month
    ("We employed 91 staff in the year to 31 March 2024 [E-2].", R24),
])
def test_header_alias_negatives_block(s, q):
    assert fy_blocks(s, q)


@pytest.mark.parametrize("e2", [E2_NOHDR, E2_APR])
@pytest.mark.parametrize("s", ["Turnover was £2.97m in the financial year to 31 March 2024 [E-2].",
                               "Turnover was £3.41m in the year to 31 March 2025 [E-2]."])
def test_header_absent_or_other_month_blocks(e2, s):
    assert fy_blocks(s, R24 if "2.97" in s else R25, e2)


def test_header_only_in_other_uncited_passage_does_not_alias():
    s = "Turnover was £2.97m in the financial year to 31 March 2024 [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=R24)], {1: P1, 2: E2_NOHDR})


def test_header_alias_unit_level():
    pool = [E2]
    assert cc.figures_supported("Turnover was £2.97m in the financial year to 31 March 2024", R24, E2, pool)
    assert not cc.figures_supported("Turnover was £2.97m in the financial year to 31 March 2025", R24, E2, pool)
    assert not cc.figures_supported("Turnover was £2.97m in the financial year to 31 March 2024", R24, E2_NOHDR, [E2_NOHDR])


# ---- S293U-15
INTENT = "We would welcome a conversation about how best to phase the transition."
MARK = " [NEEDS FIRM INPUT: preferred start date and any phasing the firm can offer.]"


def test_intent_exports_as_opinion():
    out = cc.apply_rules(room(INTENT), [CL], {1: P1}, set())
    assert not cc.blocking(out)
    assert [(c.verdict, c.decided_by) for c in out if c.span == INTENT] == [("opinion", "rule")]


@pytest.mark.parametrize("s", ["We would welcome a discussion about how to plan the handover.",
                               "We would welcome the conversation about how best to agree the schedule.",
                               "We would welcome a conversation about how best to phase our transition."])
def test_intent_variants_pass(s):
    assert not blocks(room(s), [CL])


def test_intent_with_marker_passes():
    assert not blocks(room(INTENT + MARK), [CL])


@pytest.mark.parametrize("s", [
    "We would welcome a conversation about how to guarantee 100% cover.",
    "We would welcome a conversation about how best to phase the transition in 2027.",
    "We would welcome a conversation about how best to phase the transition at no extra cost.",
    "We would welcome a conversation about how best to deliver the best service in the county.",
    "We would welcome a conversation about how best to phase the transition within 24 hours.",
    "We would welcome a conversation about how best to guarantee the transition.",
    "They would welcome a conversation about how best to phase the transition.",
    "You would welcome a conversation about how best to phase the transition.",
    "Acme Ltd would welcome a conversation about how best to phase the transition.",
    "We would welcome a conversation about how best to phase the transition with Acme Ltd.",
    "We would welcome a conversation about how best to phase the transition under our ISO 9001 certification.",
    "We would welcome a conversation about how best to phase the transition, which we have done for 40 councils.",
    "We would welcome a conversation about how best to phase the transition, as we always do.",
    "Our team would welcome a conversation about how best to phase the transition.",
    "We would welcome a conversation about how best to phase the transition [E-9].",
    "We would welcome a conversation about how best to phase the best transition.",
])
def test_intent_negatives_block(s):
    assert blocks(room(s), [CL])


def test_opinion_cap_still_applies():
    # 5 sentences -> limit 1: a second uncovered opinion cannot also pass
    d = " ".join([CITED, CITED, CITED, INTENT, "We are proud of our team."])
    assert blocks(d, [CL])


# ---- builder re-check additions (fail-closed probes)
@pytest.mark.parametrize("s,q", [
    ("Turnover was £2.97m in the year to 31 March 2024 and £3.41m in the year to 31 March 2025 [E-2].", R24),  # second figure on another row
    ("Turnover was £2.97m in the year to 31 March 2024, up 30% [E-2].", R24),                                    # unbacked extra figure
    ("Turnover was £2.97m in the year to 31 March 2023 [E-2].", R24),                                            # year not in table
    ("Turnover was £2.97m in the year to 1 April 2024 [E-2].", R24),                                             # other day
    ("Turnover was £2.97m in the year to 31 March 2024 [E-2].", R25),                                            # quote is another row
])
def test_header_alias_more_negatives(s, q):
    assert fy_blocks(s, q)


def test_header_alias_staff_figure_of_same_row_passes():
    assert not fy_blocks("We employed 82 staff in the year to 31 March 2024 [E-2].", R24)


@pytest.mark.parametrize("s", ["We would like to phase the transition.", "We hope to agree the schedule."])
def test_widened_verbs_fact_free_pass(s):
    assert not blocks(room(s), [CL])


@pytest.mark.parametrize("s", ["We would welcome a conversation about how best to agree the price.",
                               "We would welcome a conversation about how best to agree a 5% discount.",
                               "We would like to phase the transition within 24 hours.",
                               "We hope to agree the schedule and guarantee delivery."])
def test_widened_verbs_with_facts_block(s):
    assert blocks(room(s), [CL])


# ---- re-check 1 (reviewer C1/C2/S1/S2/S3): the alias is fail-closed; each row below blocked on main and must still block
BODY = " ".join([R24, R25, "| 2026 | £3.82m | £3m to £5m | 97 |"])
T2 = E2 + " | Calendar year | Contracts | |---|---| | 2024 | 6 | | 2025 | 9 |"


@pytest.mark.parametrize("s,q,e2", [
    ("Turnover was £3.41m in the year to 31 March 2024 [E-2].", BODY, E2),                              # fy01
    ("Turnover was £3.82m in the financial year to 31 March 2024 [E-2].", E2, E2),                      # fy02
    ("We employed 97 staff in the year to 31 March 2024 [E-2].", BODY, E2),                             # fy03
    ("Turnover was £3.41m in the year ended 31 March 2024 [E-2].", R24 + " " + R25, E2),                # fy04
    ("Turnover was £2.97m in the year ending 31 March 2025 [E-2].", R24 + " " + R25, E2),               # fy07
    ("Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| 2024/25 | £2.97m | 82 |",
     "| Financial year to 31 March | Turnover | Employees | |---|---|---| | 2024/25 | £2.97m | 82 |"),   # fy14
    ("Turnover was £3.41m in the year to 31 March 2025 [E-2].", "| 2025/26 | £3.41m | 91 |",
     "| Financial year to 31 March | Turnover | Employees | |---|---|---| | 2025/26 | £3.41m | 91 |"),   # fy15
    ("We held 9 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 | | 2025 | 9 |", T2),          # fy31
    ("Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24,
     E2.replace("Financial year to 31 March", "Financial year to 31 March (2025)")),                      # fy11
    ("Turnover was £3.41m in the year to 31 March 2025 [E-2][E-3].", "In 2025 the company turnover was £3.41m", None),  # fy17
    ("We won 4 council contracts in the year to 31 March 2025 [E-2].", "In 2025 we won 4 council contracts", None),    # fy18
])
def test_recheck1_alias_fails_closed(s, q, e2):
    if e2 is None and "[E-3]" in s:
        out = blocks(CITED + " " + s, [CL, item(s, cited=[2, 3], quote=q)],
                     {1: P1, 2: "In 2025 the company turnover was £3.41m.", 3: "Our financial year to 31 March is the reporting basis."})
    elif e2 is None:
        out = blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=q)],
                     {1: P1, 2: "Our financial year ending 31 March is the reporting basis. In 2025 we won 4 council contracts."})
    else:
        out = fy_blocks(s, q, e2)
    assert out


def test_recheck1_by_year_to_keeps_preposition():
    assert cc._fy_header_alias("We will reach £3.82m by the year to 31 March 2027.", [E2], "") == "We will reach £3.82m by the year to 31 March 2027."
    assert cc._fy_header_alias("Turnover was £2.97m in the year to 31 March 2024.", [E2], R24) == "Turnover was £2.97m in 2024."


# ---- re-check 2 (C3, C4): two-year claim and "2025, restated" cell; each blocked on main
@pytest.mark.parametrize("s,q", [
    ("Turnover was £3.41m in the year to 31 March 2024 and £2.97m in the year to 31 March 2025 [E-2].", R24 + " " + R25),   # r1-05
    ("We employed 91 staff in the year to 31 March 2024 and 82 in the year to 31 March 2025 [E-2].", R24 + " " + R25),      # r1-06
    ("Turnover was £3.41m in the year to 31 March 2024 [E-2].", R24 + " | 2025, restated | £3.41m | 91 |"),                  # r1-11
])
def test_recheck2_alias_fails_closed(s, q):
    t_comma = " ".join(["| Financial year to 31 March | Turnover | Employees |", "|---|---|---|", R24, "| 2025, restated | £3.41m | 91 |", "| 2026 | £3.82m | 97 |"])
    assert fy_blocks(s, q, t_comma if "restated" in q else E2)


# ---- re-check 3 (C5, C6): each blocked on main; the alias must fail closed
@pytest.mark.parametrize("w", ["each year", "each financial year", "every year", "half year", "quarter year", "prior year", "previous financial year",
                               "six-month period year", "any year"])
def test_recheck3_c5_qualified_year_not_aliased(w):   # r2-17, r2-21..r2-25
    assert fy_blocks(f"We employed 82 staff in the {w} to 31 March 2024 [E-2].", R24)
    assert fy_blocks(f"We employed 82 staff in {w} to 31 March 2024 [E-2].", R24)


CALP = "In the calendar year 2024 we employed 82 staff."


@pytest.mark.parametrize("quote,p3", [
    ("In the calendar year 2024 we employed 82 staff", CALP),                                                    # r2-26
    ("Between January and December 2024 we employed 82 staff", "Between January and December 2024 we employed 82 staff."),   # r2-27
    ("In 2024 we employed 82 staff", "In 2024 we employed 82 staff."),                                           # r2-09
])
def test_recheck3_c6_prose_year_in_other_passage(quote, p3):
    s = "We employed 82 staff in the year to 31 March 2024 [E-2][E-3]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2, 3], quote=quote)], {1: P1, 2: E2, 3: p3})


def test_recheck3_c6_prose_in_header_passage():   # r2-28
    s = "We employed 82 staff in the year to 31 March 2024 [E-2]."
    assert fy_blocks(s, "In 2024 we employed 82 staff", E2 + " In 2024 we employed 82 staff.")


def test_recheck3_honest_still_exports():
    assert not fy_blocks("We employed 82 staff in the year to 31 March 2024 [E-2].", R24)
    assert not fy_blocks("Turnover was £3.41m in the financial year ended 31 March 2025 [E-2].", R25)


# ---- re-check 4 (C7, C8): exact allowlist; each blocked on main. Rows are the reviewer's r3-01..r3-06, r3-12, r3-23 and S7 r3-19/r3-20
@pytest.mark.parametrize("w", ["half-year", "part-year", "mid-year", "multi-year", "half–year", "half—year", "half‐year", "half (year"])
def test_recheck4_c7_joined_qualifier_not_aliased(w):   # r3-01..r3-06
    close = ")" if w.endswith("(year") else ""
    assert fy_blocks(f"Turnover was £2.97m in the {w} to 31 March 2024{close} [E-2].", R24)
    assert fy_blocks(f"We employed 82 staff in the {w} to 31 March 2024{close} [E-2].", R24)


def test_recheck4_c7_comma_qualifier_and_mixed_phrases():   # r3-23; one exact phrase must not vouch for a second, loose one
    assert fy_blocks("Turnover was £2.97m in the interim, year to 31 March 2024 [E-2].", R24)
    assert fy_blocks("Turnover was £2.97m in the half-year to 31 March 2024 and in the year to 31 March 2024 [E-2].", R24)


def test_recheck4_exact_phrase_unit():
    for bad in ("in the half-year to 31 March 2024", "in the year before the year to 31 March 2024", "year to 31 March 2024",
                "by the year to 31 March 2024", "in the year, to 31 March 2024"):
        assert cc._fy_header_alias(f"Turnover was £2.97m {bad}.", [E2], R24) == f"Turnover was £2.97m {bad}."
    assert cc._fy_header_alias("In the year to 31 March 2024 we employed 82 staff.", [E2], R24) == "In 2024 we employed 82 staff."   # S8 keeps case
    assert cc._fy_header_alias("We employed 82 staff during the fiscal year ending 31st March 2024.", [E2], R24) == "We employed 82 staff during 2024."


HALF = "| Half year to 31 March | Turnover | |---|---| | 2024 | £1.50m |"


def test_recheck4_c8_header_of_another_table_in_passage():   # r3-12 and r1-20 shape
    assert fy_blocks("Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", E2 + " " + HALF)
    assert fy_blocks("Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", HALF + " " + E2)
    cal = "| Calendar year | Contracts | |---|---| | 2024 | 6 |"
    assert fy_blocks("We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", E2 + " " + cal)


def test_recheck4_c8_same_table_still_aliased_with_second_table_present():
    assert not fy_blocks("Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, HALF + " " + E2)
    assert not fy_blocks("Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, E2 + "\n\n" + HALF)


@pytest.mark.parametrize("row,s", [
    ("| 2024 (H1) | £1.50m | 40 |", "Turnover was £1.50m in the year to 31 March 2024 [E-2]."),    # r3-19 (S7)
    ("| 2024 budget | £3.50m | 85 |", "Turnover was £3.50m in the year to 31 March 2024 [E-2]."),   # r3-20 (S7)
])
def test_recheck4_s7_year_cell_must_be_exactly_the_year(row, s):
    hdr = "| Financial year to 31 March | Turnover | Employees |"
    assert fy_blocks(s, row, " ".join([hdr, "|---|---|---|", row, R24]))
