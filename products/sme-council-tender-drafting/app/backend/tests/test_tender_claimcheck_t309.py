"""T-309: a parsed-table financial-year model. (a) a table whose TITLE states one FY backs "in 2025/26" claims on its rows; (b) "year to 31 March
YYYY" on a row keyed YYYY under a "Financial year to 31 March" header. Fail closed: every attack shape below must keep blocking. Offline."""
import pytest

from app.tender import claimcheck as cc

KPI = ("# Contract performance summary, financial year 2025/26 **Document ref:** HF-KPI-26 | **Date:** 22 April 2026 | Contract | Audit score | "
       "Complaints | Contract value | |---|---|---|---| | Eastvale offices | 93.1% | 16 | £412,000 | | Marlowe Fen leisure centre | 91.0% | 0 | £168,000 | "
       "| Tarn Valley parks | 89.8% | 2 | £146,000 | | Last row | 80.0% | 1 | £1,000 | - All complaints in 2025/26: 37 across all contracts. - Contract lost in 2023.")
ROW_M = "Marlowe Fen leisure centre | 91.0% | 0 | £168,000"
ROW_E = "Eastvale offices | 93.1% | 16 | £412,000"

FINYR = ("# Financial standing **Document ref:** HF-FIN-02 | **Date:** 14 October 2026 | Financial year to 31 March | Turnover | Employees | "
         "|---|---|---| | 2024 | £2.97m | 82 | | 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 | - Accounts were filed on time.")


def _blocked(claim: str, quote: str, passages: dict[int, str] | str, ids=(1,)) -> bool:
    if isinstance(passages, str):
        passages = {1: passages}
    item = cc.ClaimItem(span=claim, kind="factual", cited_ids=list(ids), verdict="supported", evidence_quote=quote, reason=None)
    return cc.blocking(cc.apply_rules(claim, [item], passages, set()))


def _ok(claim, quote, passages, ids=(1,)):
    return not _blocked(claim, quote, passages, ids)


# ---- (a) title FY -------------------------------------------------------------------------------------------------------------------
def test_title_fy_backs_row_claim():
    assert _ok("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, KPI)
    assert _ok("In 2025/26 the Tarn Valley parks contract had 2 complaints [E-1].", "Tarn Valley parks | 89.8% | 2 | £146,000", KPI)


@pytest.mark.parametrize("claim", [
    "Marlowe Fen leisure centre scored 91.0% in 2024/25 [E-1].",            # wrong FY
    "Marlowe Fen leisure centre scored 91.0% in 2026/27 [E-1].",
    "Marlowe Fen leisure centre scored 91.0% in 2023 [E-1].",               # a plain year the title does not state
    "Marlowe Fen leisure centre scored 91.0% in 2026 [E-1].",
    "Marlowe Fen leisure centre scored 91.0% in 2024/25 and 2025/26 [E-1].",
    "Marlowe Fen leisure centre scored 93.1% in 2025/26 [E-1].",            # figure of another row
    "Marlowe Fen leisure centre scored 16 complaints in 2025/26 [E-1].",
    "Marlowe Fen leisure centre scored 99.0% in 2025/26 [E-1].",            # invented figure
])
def test_title_fy_attacks_block(claim):
    assert _blocked(claim, ROW_M, KPI)


def test_wrong_column_same_row_blocks():
    assert _blocked("Marlowe Fen leisure centre had 91 complaints in 2025/26 [E-1].", ROW_M, KPI)
    assert _blocked("Marlowe Fen leisure centre contract value was £91.0% in 2025/26 [E-1].", ROW_M, KPI)


def test_title_with_two_fys_blocks():
    two = KPI.replace("financial year 2025/26", "financial year 2025/26 compared with 2024/25")
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, two)
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2024/25 [E-1].", ROW_M, two)


def test_title_with_extra_plain_year_blocks():
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, KPI.replace("2025/26 **Doc", "2025/26, since 2023 **Doc"))


def test_fy_in_prose_outside_the_table_blocks():
    no_title = KPI.replace("financial year 2025/26", "performance")     # the FY now only appears in bullets after the table
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, no_title)
    before = "# Notes. Everything here is for 2025/26. A second sentence follows. " + no_title.split("**Document", 1)[1]
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, "**Document" + before)


def test_figure_from_a_different_table_blocks():
    other = "# Staffing, 2024/25 **Date:** 1 May 2025 | Contract | Score | |---|---| | Marlowe Fen leisure centre | 91.0% | | Other | 50% |"
    claim = "Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-2]."
    # the quoted row is in the table titled 2024/25 (E-2), the claim says 2025/26
    assert _blocked(claim, "Marlowe Fen leisure centre | 91.0%", {1: KPI, 2: other}, ids=(2,))
    # an untitled second table in the same passage as the 2025/26 table: its row does not take the first table's title
    untitled = KPI.replace("| Last row |", "| Contract | Score | |---|---| | Marlowe Fen leisure centre | 77.7% | | Other | 50% | | Last row |")
    assert _blocked("Marlowe Fen leisure centre scored 77.7% in 2025/26 [E-1].", "Marlowe Fen leisure centre | 77.7%", untitled)
    # the same row text in two titled tables: ambiguous
    assert _blocked("Eastvale offices scored 93.1% in 2025/26 [E-1].", "Eastvale offices | 93.1% | 16 | £412,000", {1: KPI + " " + KPI}) 


def test_year_columns_in_table_disable_title_fy():
    t = KPI.replace("| Contract | Audit score |", "| Contract | 2024/25 | Audit score |").replace("| Marlowe Fen leisure centre | 91.0% |", "| Marlowe Fen leisure centre | 80% | 91.0% |")
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", "Marlowe Fen leisure centre | 80% | 91.0%", t)


# ---- (b) year to 31 March -----------------------------------------------------------------------------------------------------------
def test_year_to_31_march_row_key():
    assert _ok("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", FINYR)
    assert _ok("Turnover for the financial year ended 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", FINYR)


@pytest.mark.parametrize("claim,quote", [
    ("Turnover for the year to 31 March 2026 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |"),    # wrong year
    ("Turnover for the year to 31 March 2024 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |"),
    ("Turnover for the year to 31 March 2025 was £3.82m [E-1].", "| 2026 | £3.82m | 100 |"),    # figure of the next row
    ("Turnover for the year to 31 March 2025 was £3.82m [E-1].", "| 2025 | £3.41m | 91 |"),    # invented
    ("Turnover for the year to 30 June 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |"),      # another year end
    ("Turnover for the year to 31 March 2025 and 2026 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |"),
    ("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "Financial year to 31 March | Turnover | Employees |"),   # header-only quote
])
def test_year_to_31_march_attacks_block(claim, quote):
    assert _blocked(claim, quote, FINYR)


def test_year_to_31_march_needs_the_header():
    other = FINYR.replace("Financial year to 31 March", "Calendar year")
    assert _blocked("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", other)
    dup = FINYR.replace("| 2026 | £3.82m", "| 2025 | £3.82m")
    assert _blocked("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", dup)


def test_header_companion_quote():
    item1 = cc.ClaimItem(span="Turnover for the year to 31 March 2025 was £3.41m [E-1].", kind="factual", cited_ids=[1], verdict="supported",
                         evidence_quote="| 2025 | £3.41m | 91 |", reason=None)
    item2 = item1.model_copy(update={"evidence_quote": "Financial year to 31 March | Turnover | Employees |"})
    assert not cc.blocking(cc.apply_rules(item1.span, [item1, item2], {1: FINYR}, set()))
    bad = item1.model_copy(update={"evidence_quote": "| 2026 | £3.82m | 100 |"})
    assert cc.blocking(cc.apply_rules(item1.span, [bad, item2], {1: FINYR}, set()))   # the sibling fails, so the companion does not rescue it
    assert cc.blocking(cc.apply_rules(item1.span, [item2], {1: FINYR}, set()))        # header alone never backs a figure


# ---- qualified periods: the FY must be named plainly (the four earlier regex attempts leaked on these shapes) -------------------------------
@pytest.mark.parametrize("claim", [
    "Marlowe Fen leisure centre scored 91.0% in the first half of 2025/26 [E-1].",
    "Marlowe Fen leisure centre scored 91.0% in 2025/26 Q3 [E-1].",
    "Marlowe Fen leisure centre scored 91.0% in 2025/26 so far [E-1].",
    "Marlowe Fen leisure centre scored 91.0% by 2025/26 [E-1].",
    "Marlowe Fen leisure centre scored 91.0% in 2025/26's first half [E-1].",
    "Marlowe Fen leisure centre scored 91.0% (2025/26) [E-1].",
    "2025/26 saw Marlowe Fen leisure centre score 91.0% [E-1].",
])
def test_title_fy_qualified_period_blocks(claim):
    assert _blocked(claim, ROW_M, KPI)


@pytest.mark.parametrize("w", ["half year", "half-year", "each year", "every year", "prior year", "previous financial year", "quarter year",
                               "mid-year", "multi-year", "interim, year"])
def test_year_to_31_march_qualified_blocks(w):
    assert _blocked(f"Turnover in the {w} to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", FINYR)
