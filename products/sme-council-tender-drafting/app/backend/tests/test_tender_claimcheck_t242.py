"""T-242: negative-count check (an absolute claim whose cited row or sentence gives a partial count is unsupported) and the tighter
table-row backing (a partial count never backs "all")."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

MATRIX = (
    "| Course | Applies to | Staff trained / staff in group | Complete | Refresher | "
    "| Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | "
    "| Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | "
    "| COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | "
    "| Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | "
    "| Fire marshal | 1 per site | 22 / 22 | 100% | 3 years | "
    "| Conflict management | Security officers | 16 / 16 | 100% | 2 years | "
    "| Lone working | Security, grounds | 24 / 24 | 100% | 2 years |"
)


def flags(claim: str, evidence: str, level: int = 3) -> list[str]:
    return cc.added_purpose_missing(claim, evidence, level)


@pytest.mark.parametrize("claim,evidence", [
    ("All cleaning staff completed COSHH awareness [E-1].", "| COSHH awareness | Cleaning | 76/78 | | 2 years |"),
    ("Every cleaner has completed COSHH awareness [E-1].", "COSHH awareness: 76 of 78 cleaners are trained."),
    ("All cleaners are COSHH trained [E-1].", "COSHH awareness cleaners trained: 97% of the group."),
    ("Everyone completed the safeguarding course [E-1].", "Safeguarding course: 98 out of 102 staff completed it."),
    ("No one missed COSHH training [E-1].", "COSHH training complete for 76 / 78 staff."),
    ("Training is complete for all grounds staff [E-1].", "Grounds chainsaw competence: 4 / 8 staff."),
    ("Chainsaw competence is fully in place across grounds [E-1].", "Chainsaw competence grounds 50%."),
])
def test_partial_count_flags(claim, evidence):
    out = flags(claim, evidence)
    assert any("partial count" in r for r in out), out


def test_partial_count_reason_names_count():
    out = cc.partial_count_missing("All cleaning staff completed COSHH awareness [E-1].", MATRIX)
    assert len(out) == 1 and "76 / 78" in out[0]


def test_l2_row_98_claim_flagged():
    claim = "All supervisors and site staff complete induction and required safety training per our training matrix [E-8]."
    out = flags(claim, MATRIX)
    assert any("30 / 32" in r for r in out), out
    assert not any("partial" in r for r in flags(claim, MATRIX, level=2))   # T-241 rules alone missed it


@pytest.mark.parametrize("claim,evidence", [
    ("All operatives receive induction [E-1].", MATRIX),                          # full row 102/102
    ("All cleaning staff completed manual handling [E-1].", MATRIX),               # COSHH 76/78 is a different row
    ("All security officers hold a conflict management certificate [E-1].", MATRIX),
    ("We review COSHH every 6 months [E-1].", MATRIX),                             # frequency, not absolute
    ("Refresher training is every six months [E-1].", MATRIX),
    ("76 of 78 cleaners completed COSHH awareness; none of the rest has lapsed [E-1].", MATRIX),   # states the partial itself
    ("All 102 staff completed induction [E-1].", "| Induction | All 102 | 102 / 102 | 100% |"),
    ("Cleaners completed COSHH awareness (97%) [E-1].", MATRIX),                   # no absolute
])
def test_partial_count_negatives(claim, evidence):
    assert not any("partial count" in r for r in flags(claim, evidence)), flags(claim, evidence)


def test_full_count_backs_all():
    assert flags("All operatives receive induction [E-1].", "| Induction | All 102 | 102 / 102 | 100% |") == []


def test_partial_in_unrelated_row_does_not_block():
    ev = "| Induction | 102 / 102 | 100% | | COSHH awareness | 76 / 78 | 97% |"
    assert flags("All operatives complete induction [E-1].", ev) == []


def test_row_backed_partial_never_backs():
    stems = {cc._stem("coshh"), cc._stem("cleaner")}
    assert cc._row_backed(stems, "| COSHH cleaners | All cleaners | 76 / 78 | 97% |", level=2)       # T-241: "All" word backed it
    assert not cc._row_backed(stems, "| COSHH cleaners | All cleaners | 76 / 78 | 97% |")
    assert not cc._row_backed(stems, "COSHH cleaners trained 76 of 78, all 8 grounds staff 8/8.")   # another full count in the row
    assert cc._row_backed(stems, "| COSHH cleaners | 78 / 78 | 100% |")


def test_partial_counts_syntaxes():
    assert cc.partial_counts("76/78") == ["76 / 78"]
    assert cc.partial_counts("76 of 78") == ["76 / 78"]
    assert cc.partial_counts("98 out of 102") == ["98 / 102"]
    assert cc.partial_counts("97%") == ["97%"]
    assert cc.partial_counts("102/102, 100%, 2025/26, 12 of 12") == []


@pytest.mark.parametrize("claim,evidence", [
    ("All operatives hold a licence [E-1].", "All 40 operatives hold an SIA licence; 25% of operatives are women."),
    ("Every complaint was resolved [E-1].", "3 complaints in 2025/26, all resolved. 1 of 3 complaints related to bins."),
    ("All vans are Euro 6 compliant [E-1].", "Fleet: 14 vans, all Euro 6; 4 of 14 vans are electric."),
])
def test_best_match_all_unit_beats_weak_partial(claim, evidence):
    assert cc.partial_count_missing(claim, evidence) == []
    assert not any("partial count" in r for r in flags(claim, evidence))


def test_the_of_syntax():
    assert cc.partial_counts("76 of the 78 cleaners") == ["76 / 78"]
    assert cc.partial_counts("76 of our 78") == ["76 / 78"]
    assert any("76 / 78" in r for r in flags("All cleaners completed COSHH [E-1].", "COSHH: 76 of the 78 cleaners trained."))


def test_apply_rules_gives_specific_reason():
    ev = "COSHH awareness: 76 of 78 cleaners trained."
    item = cc.ClaimItem(span="All cleaners completed COSHH awareness [E-1].", kind="factual", cited_ids=[1], verdict="supported",
                        evidence_quote="76 of 78 cleaners trained", reason=None)
    res = cc.apply_rules(item.span, [item], {1: ev}, set())
    assert res[0].verdict == "unsupported"
    assert "partial count (76 / 78)" in res[0].reason and "purpose" not in res[0].reason


@pytest.mark.parametrize("claim", [
    "All cleaning and grounds staff completed manual handling [E-1].",
    "All cleaning staff and grounds staff completed manual handling [E-1].",
    "All cleaning, grounds and security staff completed lone working or manual handling [E-1].",
])
def test_c2_shared_predicate_counts_true_claim_not_flagged(claim):
    # T-242 C2: the predicate ("manual handling") is part of the match, so the 78/78 row wins over COSHH 76/78
    assert cc.partial_count_missing(claim, MATRIX) == []


@pytest.mark.parametrize("claim", [
    "All cleaning and grounds staff completed COSHH awareness [E-1].",
    "All cleaning staff and grounds staff completed COSHH awareness [E-1].",
])
def test_c2_coshh_conjunct_claim_flagged_by_design(claim):
    out = cc.partial_count_missing(claim, MATRIX)
    assert len(out) == 1 and "76 / 78" in out[0], out


def test_c2_unrelated_conjunct_word_does_not_match():
    ev = "Office and depot electricity: 100% renewable tariff. 61% of office waste is recycled."
    assert cc.partial_count_missing("Our office and depot run on a 100% renewable tariff [E-1].", ev) == []


ENV = "Office and depot electricity: 100% renewable tariff. 61% of office waste is recycled."
FLEET = "Fleet: 14 vans, all Euro 6; 4 of 14 vans are electric."


@pytest.mark.parametrize("claim,evidence", [
    ("All cleaning staff completed manual handling and cleaning staff also attend COSHH awareness refreshers [E-1].", MATRIX),
    ("All cleaners completed manual handling and our COSHH awareness covers cleaning and grounds [E-1].", MATRIX),
    ("All cleaning staff completed manual handling; COSHH awareness refreshers for cleaning and grounds teams run every 2 years [E-1].", MATRIX),
])
def test_c3_clause_without_absolute_does_not_pick_row(claim, evidence):
    # T-242 C3: overlap with the absolute-carrying conjunct ranks first; the whole claim only breaks ties
    assert cc.partial_count_missing(claim, evidence) == []


@pytest.mark.parametrize("claim,evidence,count", [
    ("All office waste is recycled and our depot runs on a renewable tariff [E-1].", ENV, "61%"),
    ("Our depot runs on a renewable tariff and all office waste is recycled [E-1].", ENV, "61%"),
    ("All staff, including cleaners, completed COSHH awareness [E-1].", MATRIX, "76 / 78"),
])
def test_c3_absolute_clause_still_caught(claim, evidence, count):
    out = cc.partial_count_missing(claim, evidence)
    assert len(out) == 1 and count in out[0], out
