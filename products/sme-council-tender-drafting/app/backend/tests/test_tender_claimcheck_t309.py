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


# ---- review fixes: C1 (qualified / non-actual title), C2 (tail and pre-context of "year to 31 March"), S1/S2 (work bound) --------------------
def _kpi_titled(title: str, newline: bool) -> str:
    t = (f"# {title} **Document ref:** HF-KPI-26 | **Date:** 22 April 2026\n| Contract | Audit score | Complaints | Contract value |\n|---|---|---|---|\n"
         "| Eastvale offices | 93.1% | 16 | £412,000 |\n| Marlowe Fen leisure centre | 91.0% | 0 | £168,000 |\n| Tarn Valley parks | 89.8% | 2 | £146,000 |\n| Last row | 80.0% | 1 | £1,000 |\n- end")
    return t if newline else t.replace("\n", " ")


@pytest.mark.parametrize("newline", [False, True])
@pytest.mark.parametrize("title", [
    "Contract performance, first half of 2025/26", "Contract performance Q1 2025/26", "Contract performance 2025/26 year to date",
    "Contract performance 2025/26 to September", "Contract performance 2025/26, six months to 30 September 2025",
    "Contract performance targets 2025/26", "Budgeted performance 2025/26", "Forecast performance 2025/26", "Planned contract performance 2025/26",
    "Contract performance 2025/26 (restated)", "Contract performance 2025/26 excluding Marlowe Fen", "Contract performance 2025/26 (draft, unaudited)",
    "Contract performance 2025/26 compared with prior year", "Contract performance 2025/26 and 2026/27", "Contract performance 2025/26 v 2024/25",
    "Contract performance for the year to 31 March 2027 (budget)", "Projected performance for 2025/26", "Contract performance from 2025/26 onwards",
    "Contract performance 2025/26 to 2027/28", "Contract performance 2025/26: Q3 only", "Contract performance up to 2025/26",
    "Contract performance before 2025/26", "Contract performance after 2025/26", "Contract performance since 2025/26",
    "The 2025/26 targets are below", "Targets for 2025/26", "We aim to reach these in 2025/26"])
def test_c1_qualified_title_blocks(title, newline):
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, _kpi_titled(title, newline))


@pytest.mark.parametrize("newline", [False])   # newline form with "|" metadata in the title still over-blocks (known gap, fail closed)
@pytest.mark.parametrize("title", ["Contract performance summary, financial year 2025/26", "Contract performance for 2025/26", "Contract performance FY2025/26"])
def test_c1_plain_title_still_exports(title, newline):
    assert _ok("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, _kpi_titled(title, newline))


@pytest.mark.parametrize("claim", [
    "Turnover in the year to 31 March 2025's first half was £3.41m [E-1].", "Turnover in the year to 31 March 2025, first half, was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 so far was £3.41m [E-1].", "Turnover in the year to 31 March 2025 to date was £3.41m [E-1].",
    "Turnover for the month of March in the year to 31 March 2025 was £3.41m [E-1]."])
def test_c2_year_to_31_march_period_qualifiers_block(claim):
    assert _blocked(claim, "| 2025 | £3.41m | 91 |", FINYR)
    assert _ok("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", FINYR)


def test_s1_tables_parsed_once_per_passage_not_per_claim():
    passages = {i: KPI.replace("2025/26", f"2025/26 v{i}") if False else KPI + f" - note {i}" for i in range(1, 7)}
    items = [cc.ClaimItem(span="Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", kind="factual", cited_ids=[1], verdict="supported",
                          evidence_quote=q, reason=None) for q in [ROW_M, ROW_E] * 75]
    cc._passage_tables.cache_clear()
    before = cc._TABLE_PARSES[0]
    cc.apply_rules(items[0].span, items, passages, set())
    assert cc._TABLE_PARSES[0] - before <= len(passages)   # 150 claims, 6 passages: at most one parse per passage


# ---- fix round 2 (re-check 1): allowlist titles, period words near the table, strict "year to 31 March" alias ------------------------
_RC1_TITLES = [
    "Halfyear contract performance 2025/26", "Half-yearly contract performance 2025/26", "Monthly contract performance 2025/26",
    "Quarterly contract performance 2025/26", "Midyear contract performance 2025/26", "Interim-period contract performance 2025/26",
    "Anticipated contract performance 2025/26", "Predicted contract performance 2025/26", "Indicative contract performance 2025/26",
    "Proposed contract performance 2025/26", "Modelled contract performance 2025/26", "Preliminary contract performance 2025/26",
    "Pre-audit contract performance 2025/26", "Unverified contract performance 2025/26", "Pro forma contract performance 2025/26",
    "Hypothetical contract performance 2025/26", "Pilot contract performance 2025/26", "Spring term contract performance 2025/26",
    "Winter contract performance 2025/26", "Rolling contract performance 2025/26", "Sector benchmark scores 2025/26",
    "Bid model assumptions 2025/26", "Aspirational scores 2025/26", "Contract performance, financial year 2025/26 to 2026/27",
    "Contract performance 2024/25 and 2025/26", "Contract performance 2025/26/27", "Contract performance 2025-2026",
    "Contract performance 2025/26 Q", "Contract performance FY2025/26 H", "Contract performance in 2025/26 (part)",
    "Contract performance ex. Marlowe 2025/26", "Contract performance, YTD: 2025/26", "Contract performance, H1: 2025/26",
    "Contract performance (six months) 2025/26", "Contract performance, April-September 2025/26", "Contract performance Apr–Sep 2025/26",
    "Contract performance Sept 2025/26", "Contract performance, period 6, 2025/26", "Contract performance, P6 2025/26",
    "Contract performance, wk 26 2025/26",
    # lookalikes and zero-width characters inside an otherwise allowed title
    "Contract performance summary, financial year 2025/26 Н1", "Cоntract performance 2025/26", "Contract perfor​mance, Q​1 2025/26",
    "Contract performance, Ｈ１ 2025/26"]


@pytest.mark.parametrize("newline", [False, True])
@pytest.mark.parametrize("title", _RC1_TITLES)
def test_fix2_titles_not_on_allowlist_block(title, newline):
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, _kpi_titled(title, newline))


def _kpi_plain(header=None, rows=None, tail="- Accounts filed on time.", pre="", newline=False):
    header = header or ["Contract", "Audit score", "Complaints", "Contract value"]
    rows = rows or [["Eastvale offices", "93.1%", "16", "£412,000"], ["Marlowe Fen leisure centre", "91.0%", "0", "£168,000"],
                    ["Tarn Valley parks", "89.8%", "2", "£146,000"], ["Last row", "80.0%", "1", "£1,000"]]
    t = (pre + "# Contract performance 2025/26 **Document ref:** HF-KPI-26 | **Date:** 22 April 2026\n| " + " | ".join(header) + " |\n|" + "---|" * len(header)
         + "\n" + "".join("| " + " | ".join(r) + " |\n" for r in rows) + tail)
    return t if newline else t.replace("\n", " ")


@pytest.mark.parametrize("newline", [False, True])
@pytest.mark.parametrize("kw", [
    dict(pre="Half-year report, six months to 30 September 2025\n"), dict(pre="# Interim report H1\n"),
    dict(tail="Figures cover the first half of the year only.\n"), dict(tail="* Forecast figures, not actuals.\n"),
    dict(header=["Contract", "H1 audit score", "Complaints", "Contract value"]), dict(header=["Contract", "Audit score (YTD)", "Complaints", "Contract value"]),
    dict(header=["Contract", "Target audit score", "Complaints", "Contract value"]),
    dict(header=["Contract", "Period", "Audit score", "Complaints"], rows=[["Eastvale offices", "H1", "93.1%", "16"], ["Marlowe Fen leisure centre", "H1", "91.0%", "0"], ["Tarn", "H1", "1%", "2"]]),
    dict(rows=[["Eastvale offices", "93.1%", "16", "£412,000"], ["Marlowe Fen leisure centre", "91.0%", "0", "£168,000"], ["Tarn Valley parks", "Q3", "2", "£146,000"], ["Last row", "80.0%", "1", "£1,000"]]),
    dict(tail="- Spring term only.\n"), dict(tail="- Figures to date.\n"), dict(tail="- Pilot sites.\n"),
])
def test_fix2_period_or_non_actual_word_near_table_blocks(kw, newline):
    quote = "Marlowe Fen leisure centre | H1 | 91.0% | 0" if "Period" in kw.get("header", []) else ROW_M
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", quote, _kpi_plain(newline=newline, **kw))


@pytest.mark.parametrize("newline", [False, True])
def test_fix2_claim_period_word_and_title_lookalike_block(newline):
    p = _kpi_plain(newline=newline)
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26, every month [E-1].", ROW_M, p)
    assert _blocked("Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1].", ROW_M, p.replace("Contract performance 2025/26", "Contract performance Monthly 2025/26"))




@pytest.mark.parametrize("claim", [
    "Monthly turnover in the year to 31 March 2025 was £3.41m [E-1].", "Quarterly turnover in the year to 31 March 2025 was £3.41m [E-1].",
    "Average weekly turnover in the year to 31 March 2025 was £3.41m [E-1].", "Turnover in the year to 31 March 2025 in the final quarter was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 during its first half was £3.41m [E-1].", "Turnover in the year to 31 March 2025 per month was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 each month was £3.41m [E-1].", "Turnover in the year to 31 March 2025 for the six months was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 – first half – was £3.41m [E-1].", "Turnover in the year to 31 March 2025 through September was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 in H1 was £3.41m [E-1].", "Turnover in the year to 31 March 2025 (Q4) was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025; H2 was £3.41m [E-1].", "Turnover in the year to 31 March 2025 YTD was £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 thus far was £3.41m [E-1].", "Turnover in the year to 31 March 2025 up to September was £3.41m [E-1].",
    "Interim turnover in the year to 31 March 2025 was £3.41m [E-1].", "Provisional turnover in the year to 31 March 2025 was £3.41m [E-1].",
    "Projected turnover in the year to 31 March 2025 was £3.41m [E-1].", "Turnover in the year to 31 March 2025 was not £3.41m [E-1].",
    "Turnover in the year to 31 March 2025 was forecast at £3.41m [E-1].", "Turnover in the year to 31 March 2025 was £3.41m, excluding grants [E-1].",
    "Turnover in the year to 31 March 2025 was a restated £3.41m [E-1].", "Turnover in the year to 31 March 2025 was then £3.41m in May [E-1].",
    "Turnover in the year to 31 March 2025 in the North region was £3.41m [E-1].", "Turnover in the year to 31 March 2025 in the North was С£3.41m [E-1].",
])
def test_fix2_alias_tails_and_period_words_block(claim):
    assert _blocked(claim, "| 2025 | £3.41m | 91 |", FINYR)


@pytest.mark.parametrize("repl", [("# Financial standing", "# Five-year forecast"), ("# Financial standing", "# Figures for the year to 30 June"),
                                  ("Employees |", "Employees (forecast) |"), ("- Accounts were filed on time.", "- In 2025 we restated the figures.")])
def test_fix2_alias_table_context_period_words_block(repl):
    assert _blocked("Turnover for the year to 31 March 2025 was £3.41m [E-1].", "| 2025 | £3.41m | 91 |", FINYR.replace(*repl, 1))


def test_fix2_honest_alias_still_exports():
    for c in ["Turnover for the year to 31 March 2025 was £3.41m [E-1].",
              "Turnover was £3.41m in the year to 31 March 2025 [E-1]."]:
        assert _ok(c, "| 2025 | £3.41m | 91 |", FINYR)


# ---- fix round 2b: the claim must name the row key of the row that holds the figure, and no other row's key ----------------------------
@pytest.mark.parametrize("claim,quote", [
    ("Eastvale offices scored 91.0% in 2025/26 [E-1].", ROW_M),                                   # probe row 111: other row's name
    ("Tarn Valley parks scored 91.0% in 2025/26 [E-1].", ROW_M),
    ("Marlowe Fen leisure centre and Eastvale offices scored 91.0% in 2025/26 [E-1].", ROW_M),    # two row names
    ("Eastvale offices and Tarn Valley parks scored 93.1% in 2025/26 [E-1].", ROW_E),
    ("Marlowe Fen leisure centre scored 93.1% in 2025/26 [E-1].", ROW_E),                          # name of one row, figure of another
])
def test_fix2b_row_key_must_match_row_of_figure(claim, quote):
    assert _blocked(claim, quote, KPI)


def test_fix2b_header_companion_other_row_blocks():   # probe row 297
    ids = (1,)
    mk = lambda span, q: cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    span = "Marlowe Fen leisure centre scored 93.1% in 2025/26 [E-1]."
    out = cc.apply_rules(span, [mk(span, "Contract | Audit score"), mk(span, ROW_E)], {1: KPI}, set())
    assert cc.blocking(out)
    span = "Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-1]."
    assert not cc.blocking(cc.apply_rules(span, [mk(span, "Contract | Audit score"), mk(span, ROW_M)], {1: KPI}, set()))
