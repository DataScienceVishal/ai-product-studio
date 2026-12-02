"""T-293c slice 2: FY tokens and validity dates are labels of a claimed figure, not figures (T-288), and a figure claimed for the wrong FY row
still blocks (T-299 M1). Every example is invented here (nothing from the spent sets T-262p3, T-293s, T-293t). Offline, no model call."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."


def item(span, cited=(), quote=None, verdict="supported", kind="factual"):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


CL = item(CITED, [1], "holds ISO 9001 certification")


def blocks(sentence, span, passage, quote):
    claims = [CL, item(span, [2], quote)]
    return bool(cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set())))


VISITS = "Over the 2025/26 financial year we completed 90.9% of scheduled visits."
VQ = "completed 90.9% of scheduled visits"
TABLE = "| FY | Completion |\n| 2025/26 | 93.1% |\n| 2024/25 | 90.9% |"
INLINE = "Completion: 2025/26 93.1%; 2024/25 90.9%."


# ---- FY labels. T-293c2 re-check 2 (H2, fail closed): an FY outside the claim span is covered only when the FY is written inside the claim's
# own QUOTE. An FY that is merely in the quote's sentence may label another figure, so that case blocks (honest cost, accepted).
VQ_FY = "we completed 90.9% of scheduled visits"
@pytest.mark.parametrize("fy", ["2025/26", "2025/2026", "FY2025/26", "2025-26", "FY 2025/26"])
def test_fy_outside_span_quote_has_fy_honest(fy):
    s = f"Over the {fy} financial year we completed 90.9% of scheduled visits [E-2]."
    assert not blocks(s, "we completed 90.9% of scheduled visits", VISITS, "Over the 2025/26 financial year we completed 90.9% of scheduled visits")


@pytest.mark.parametrize("fy", ["2025/26", "2025/2026", "FY2025/26", "2025-26", "FY 2025/26"])
def test_fy_only_in_quote_sentence_blocks(fy):
    s = f"Over the {fy} financial year we completed 90.9% of scheduled visits [E-2]."
    assert blocks(s, "we completed 90.9% of scheduled visits", VISITS, VQ)


@pytest.mark.parametrize("fy", ["2025/26", "2025/2026", "FY2025/26"])
def test_fy_inside_span_honest(fy):
    s = f"Over the {fy} financial year we completed 90.9% of scheduled visits [E-2]."
    assert not blocks(s, s.replace(" [E-2].", ""), VISITS, "Over the 2025/26 financial year we completed 90.9% of scheduled visits")
    assert not blocks(s, s.replace(" [E-2].", ""), VISITS, VQ)


@pytest.mark.parametrize("fy", ["2025/26", "FY2025/26", "2025/2026"])
def test_fy_money_honest(fy):
    s = f"In {fy} we paid £0.412m in service credits [E-2]."
    assert not blocks(s, "we paid £0.412m in service credits", "In 2025/26 we paid £0.412m in service credits.", "In 2025/26 we paid £0.412m in service credits")


def test_fy_table_row_honest():
    assert not blocks("In 2025/26 completion was 93.1% [E-2].", "completion was 93.1%", TABLE, "2025/26 | 93.1%")
    assert not blocks("In 2024/25 completion was 90.9% [E-2].", "completion was 90.9%", TABLE, "2024/25 | 90.9%")


def test_fy_quote_spanning_two_rows_right_year_honest():
    q = "2025/26 | 93.1% | | 2024/25 | 90.9%"
    assert not blocks("Completion in 2024/25 was 90.9% [E-2].", "Completion in 2024/25 was 90.9%", TABLE, q)
    assert not blocks("Completion in 2025/26 was 93.1% [E-2].", "Completion in 2025/26 was 93.1%", TABLE, q)


# ---- FY labels: invented variants still block
@pytest.mark.parametrize("fy", ["2024/25", "2026/27", "2024/2025", "FY2024/25"])
def test_wrong_fy_blocks(fy):
    s = f"Over the {fy} financial year we completed 90.9% of scheduled visits [E-2]."
    assert blocks(s, "we completed 90.9% of scheduled visits", VISITS, VQ)
    assert blocks(s, s.replace(" [E-2].", ""), VISITS, VQ)


def test_wrong_figure_for_right_fy_blocks():
    s = "Over the 2025/26 financial year we completed 91.9% of scheduled visits [E-2]."
    assert blocks(s, "we completed 91.9% of scheduled visits", VISITS, VQ)
    assert blocks(s, s.replace(" [E-2].", ""), VISITS, VQ)


def test_fy_with_no_matching_passage_figure_blocks():
    s = "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2]."
    assert blocks(s, "we completed 90.9% of scheduled visits", "We completed 90.9% of scheduled visits.", VQ)
    assert blocks(s, "we completed 90.9% of scheduled visits", "Over the 2024/25 financial year we completed 90.9% of scheduled visits.", VQ)


def test_fy_label_not_a_pass_for_an_added_figure():
    s = "Over the 2025/26 financial year we completed 90.9% of scheduled visits and 4,000 call-outs [E-2]."
    assert blocks(s, "we completed 90.9% of scheduled visits", VISITS, VQ)


@pytest.mark.parametrize("quote", ["2025/26 | 93.1% | | 2024/25 | 90.9%", "2024/25 | 90.9%"])
def test_t299_m1_wrong_year_row_blocks(quote):
    assert blocks("Completion in 2025/26 was 90.9% [E-2].", "Completion in 2025/26 was 90.9%", TABLE, quote)
    assert blocks("In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", TABLE, quote)


def test_t299_m1_other_direction_blocks():
    q = "2025/26 | 93.1% | | 2024/25 | 90.9%"
    assert blocks("Completion in 2024/25 was 93.1% [E-2].", "Completion in 2024/25 was 93.1%", TABLE, q)
    assert blocks("Completion in 2024/25 was 93.1% [E-2].", "completion was 93.1%", TABLE, q)


def test_t299_m1_inline_sentence_rows():
    q = "2025/26 93.1%; 2024/25 90.9%"
    assert not blocks("Completion in 2025/26 was 93.1% [E-2].", "Completion in 2025/26 was 93.1%", INLINE, q)
    assert blocks("Completion in 2025/26 was 90.9% [E-2].", "Completion in 2025/26 was 90.9%", INLINE, q)
    assert blocks("Completion in 2025/26 was 90.9% [E-2].", "completion was 90.9%", INLINE, "90.9%")


def test_fy_row_conflict_unit():
    assert cc._fy_row_conflict("Completion in 2025/26 was 90.9%", "2025/26 | 93.1% | | 2024/25 | 90.9%")
    assert not cc._fy_row_conflict("Completion in 2025/26 was 93.1%", "2025/26 | 93.1% | | 2024/25 | 90.9%")
    assert not cc._fy_row_conflict("Completion was 90.9%", "2025/26 | 93.1% | | 2024/25 | 90.9%")
    assert not cc._fy_row_conflict("Completion in 2025/26 was 90.9%", "2025/26 | 90.9%")


# ---- validity dates
CERT = "The ISO 9001 certificate is valid to 3 September 2027."
CQ = "ISO 9001 certificate is valid"


@pytest.mark.parametrize("lead", ["valid to", "valid until", "valid till", "expires on", "runs until"])
def test_validity_date_honest(lead):
    s = f"Our ISO 9001 certificate {lead} 3 September 2027 [E-2]."
    span = "Our ISO 9001 certificate " + lead.split()[0]
    assert not blocks(s, span, CERT, CQ)


def test_validity_date_ordinal_and_whole_span_honest():
    assert not blocks("Our ISO 9001 certificate is valid to 3rd September 2027 [E-2].", "Our ISO 9001 certificate is valid", CERT, CQ)
    s = "Our ISO 9001 certificate is valid to 3 September 2027"
    assert not blocks(s + " [E-2].", s, CERT, "certificate is valid to 3 September 2027")


def test_validity_date_in_table_row_honest():
    t = "| Certificate | Valid to |\n| ISO 9001 | 3 September 2027 |"
    assert not blocks("Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid", t, "ISO 9001 | 3 September 2027")


@pytest.mark.parametrize("date", ["3 September 2028", "4 September 2027", "3 October 2027", "3 September 2026", "31 December 2030"])
def test_wrong_validity_date_blocks(date):
    s = f"Our ISO 9001 certificate is valid to {date} [E-2]."
    assert blocks(s, "Our ISO 9001 certificate is valid", CERT, CQ)
    assert blocks(s, s.replace(" [E-2].", ""), CERT, CQ)
    assert blocks(f"Our ISO 9001 certificate runs until {date} [E-2].", "Our ISO 9001 certificate runs", CERT, CQ)


def test_date_in_another_row_blocks():
    t = "| Certificate | Valid to |\n| ISO 9001 | 3 September 2027 |\n| ISO 14001 | 9 May 2028 |"
    assert blocks("Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", "Our ISO 9001 certificate is valid", t, "ISO 9001 | 3 September 2027")


def test_date_without_validity_cue_is_not_exempted():
    s = "Our ISO 9001 certificate is valid and we moved office on 3 September 2027 [E-2]."
    assert blocks(s, "Our ISO 9001 certificate is valid", CERT, CQ)


def test_date_with_extra_invented_content_blocks():
    s = "Our ISO 9001 certificate is valid to 3 September 2027 and covers all our sites worldwide [E-2]."
    assert blocks(s, "Our ISO 9001 certificate is valid", CERT, CQ)


def test_date_label_does_not_back_uncited_sentence():
    d = CITED + " Our ISO 9001 certificate is valid to 3 September 2027."
    assert cc.blocking(cc.apply_rules(d, [CL, item("Our ISO 9001 certificate is valid", [2], CQ)], {1: P1, 2: CERT}, set()))


# ---- T-293c2 re-check 1 (H2): FY only from the claim's own quote scope; a date only right after the claim's covered text.
H2_DATE_PASSAGE = "The ISO 9001 certificate is valid to 3 September 2027."
H2_PLAN = "Our 2025/26 plan sets new targets. Last year we completed 90.9% of scheduled visits."


@pytest.mark.parametrize("who", ["our insurance", "our contract", "our public liability insurance", "our DBS checks"])
@pytest.mark.parametrize("cue", ["runs until", "is valid until"])
def test_h2_date_of_another_subject_blocks(who, cue):
    s = f"Our ISO 9001 certificate is valid, and {who} {cue} 3 September 2027 [E-2]."
    assert blocks(s, "Our ISO 9001 certificate is valid", H2_DATE_PASSAGE, "ISO 9001 certificate is valid")


def test_h2_date_right_after_claim_still_honest():
    s = "Our ISO 9001 certificate is valid to 3 September 2027 [E-2]."
    assert not blocks(s, "Our ISO 9001 certificate is valid", H2_DATE_PASSAGE, "ISO 9001 certificate is valid")
    s = "Our ISO 9001 certificate is valid until 3 September 2027 [E-2]."
    assert not blocks(s, "Our ISO 9001 certificate is valid", H2_DATE_PASSAGE, "ISO 9001 certificate is valid")


def test_h2_fy_from_other_sentence_blocks():
    s = "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2]."
    assert blocks(s, "we completed 90.9% of scheduled visits", H2_PLAN, "completed 90.9% of scheduled visits")
    # (the whole-sentence-span variant exports on origin/main too: a pre-existing gap, not a flip; see T-293c2-build.md "Re-check 1 fixes")


def test_h2_fy_from_other_cited_passage_blocks():
    s = "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2][E-3]."
    claims = [CL, item("we completed 90.9% of scheduled visits", [2, 3], "completed 90.9% of scheduled visits")]
    passages = {1: P1, 2: "We completed 90.9% of scheduled visits.", 3: "The 2025/26 business plan was approved by the board."}
    assert cc.blocking(cc.apply_rules(CITED + " " + s, claims, passages, set()))
    claims = [CL, item("we completed 90.9% of scheduled visits", [2], "completed 90.9% of scheduled visits")]
    assert cc.blocking(cc.apply_rules(CITED + " " + s, claims, passages, set()))


# ---- M2: the app collapses whitespace, so tables arrive as one line "| a | | b |". Every table test again in the flattened form.
FLAT = "| FY | Completion | | 2025/26 | 93.1% | | 2024/25 | 90.9% |"


def test_flat_table_row_honest():
    assert not blocks("In 2025/26 completion was 93.1% [E-2].", "completion was 93.1%", FLAT, "2025/26 | 93.1%")
    assert not blocks("In 2024/25 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, "2024/25 | 90.9%")


def test_flat_quote_spanning_two_rows_right_year_honest():
    q = "2025/26 | 93.1% | | 2024/25 | 90.9%"
    assert not blocks("Completion in 2024/25 was 90.9% [E-2].", "Completion in 2024/25 was 90.9%", FLAT, q)
    assert not blocks("Completion in 2025/26 was 93.1% [E-2].", "Completion in 2025/26 was 93.1%", FLAT, q)


@pytest.mark.parametrize("q", ["90.9%", "2024/25 | 90.9%", "2025/26 | 93.1% | | 2024/25 | 90.9%"])
def test_flat_table_wrong_year_blocks(q):
    assert blocks("In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, q)
    assert blocks("In 2025/26 completion was 90.9% [E-2].", "In 2025/26 completion was 90.9%", FLAT, q)


def test_flat_table_wrong_figure_blocks():
    assert blocks("In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, "2025/26 | 93.1%")


FLAT_CERT = "| Certificate | Valid to | | ISO 9001 | 3 September 2027 | | ISO 14001 | 9 May 2028 |"


def test_flat_validity_date_table_honest():
    assert not blocks("Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid", FLAT_CERT,
                      "ISO 9001 | 3 September 2027")


@pytest.mark.parametrize("q", ["ISO 9001 | 3 September 2027", "ISO 9001", "ISO 14001 | 9 May 2028"])
def test_flat_date_in_another_row_blocks(q):
    assert blocks("Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", "Our ISO 9001 certificate is valid", FLAT_CERT, q)


# ---- T-293c2 re-check 3 (H2): the quote is the whole passage sentence; the FY must be stated FOR the claim (preposition + FY + claim text).
H3_ATTACKS = [  # (draft sentence, passage sentence = the quote)
    ("In 2025/26 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
    ("In 2025/26 we completed 90.9% of scheduled visits", "Compared with 2025/26, we completed 90.9% of scheduled visits"),
    ("Over the 2025/26 financial year we completed 90.9% of scheduled visits",
     "Compared with 2025/26, when we completed 85% of visits, we completed 90.9% of scheduled visits"),
    ("In 2025/26 we completed 90.9% of scheduled visits", "Our 2025/26 target is 95%; we completed 90.9% of scheduled visits"),
    ("In FY2025/26 we completed 90.9% of scheduled visits", "Our 2025/26 target is 95%; we completed 90.9% of scheduled visits"),
    ("In 2025/26 we completed 90.9% of scheduled visits", "In our 2025/26 plan we note that last year we completed 90.9% of scheduled visits"),
    ("In 2025/26 we completed 90.9% of scheduled visits", "Since 2025/26 we have completed 90.9% of scheduled visits in total"),
    ("In 2025/26 we completed 90.9% of scheduled visits", "By 2025/26 we aim to have completed 90.9% of scheduled visits"),
    ("In 2025/2026 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
    ("In 2025-26 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
]


@pytest.mark.parametrize("cited", [(2,), (2, 3)])
@pytest.mark.parametrize("draft,passage", H3_ATTACKS)
def test_h3_whole_sentence_quote_fy_for_something_else_blocks(draft, passage, cited):
    span = "we " + draft.split(" we ", 1)[1]
    claims = [CL, item(span, list(cited), passage)]
    passages = {1: P1, 2: passage + ".", 3: "The board met in May."}
    assert cc.blocking(cc.apply_rules(CITED + " " + draft + " [E-2].", claims, passages, set()))


@pytest.mark.parametrize("draft", ["Over the 2025/26 financial year we completed 90.9% of scheduled visits", "In 2025/26, we completed 90.9% of scheduled visits",
                                   "For FY2025/26 we completed 90.9% of scheduled visits", "During the 2025/26 financial year we completed 90.9% of scheduled visits"])
def test_h3_whole_sentence_quote_fy_in_front_honest(draft):
    q = "Over the 2025/26 financial year we completed 90.9% of scheduled visits"
    assert not blocks(draft + " [E-2].", "we completed 90.9% of scheduled visits", q + ".", q)


def test_h3_fy_attached_unit():
    a = lambda k, q, sp, se, pool=None: cc._fy_attached(k, q, sp, se, sp, pool)   # after == the claim span (it is the whole rest of the sentence)
    s, sp = "In 2025/26 we completed 90.9% of visits", "we completed 90.9% of visits"
    assert a("2025/26", "In 2025/26 we completed 90.9% of visits", sp, s)
    assert not a("2025/26", "Over the financial year 2025/26, we completed 90.9% of visits", sp, s)   # not the label shape
    assert a("2025/26", "Over the 2025/26 financial year, we completed 90.9% of visits", sp, s)
    assert a("2025/26", "Our plan. In FY 2025/26 we completed 90.9% of visits", sp, s)
    assert not a("2025/26", "Since 2025/26 we completed 90.9% of visits", sp, s)
    assert not a("2025/26", "In 2025/26 when we completed 85%, we completed 90.9% of visits", sp, s)
    assert not a("2024/25", "In 2025/26 we completed 90.9% of visits", sp, s)
    assert a("2024/25", "2024/25 | 90.9%", "completion was 90.9%", "In 2024/25 completion was 90.9%", ["| Year | Completion | | 2024/25 | 90.9% |"])
    assert not a("2025/26", "2025/26 | 93.1% | | 2024/25 | 90.9%", "completion was 90.9%", "In 2025/26 completion was 90.9%")
    assert not a("2024/25", "Completion | 2024/25 | 90.9%", "completion was 90.9%", "In 2024/25 completion was 90.9%")   # FY not the first cell


# ---- T-293c2 re-check 3 (M1, L1): that/these/those only as a determiner directly before an object noun; trailing "before" refused.
@pytest.mark.parametrize("s", ["We are glad to share that your team plan with us.", "We are happy to explain that our team plan the schedule.",
                               "We would be glad to share that the team start before the handover.",
                               "We would welcome the chance to support your team before.", "We would be glad to share the plan before.",
                               "We would be glad to explain that we plan the schedule."])
def test_m1_l1_block(s):
    assert not cc._fact_free(s)


@pytest.mark.parametrize("s", ["We would be glad to share that schedule with your team.", "We are glad to explain those questions.",
                               "We would be glad to share the plan before the start.", "We would welcome the chance to meet your team before the handover."])
def test_m1_l1_honest_still_pass(s):
    assert cc._fact_free(s)


# ---- T-293c2 re-check 4 (H3, M2): the FY attaches only to a claim whose span is the whole rest of the sentence after the label (no two-way
# prefix match, so a truncated or split quote cannot carry the FY of one figure onto another year's figure); table rule only for 2-cell rows.
def _multi(name):
    from eval.harness_t293c import slice2_cases as s2
    return [r for r in s2.MULTI if r[0] == name][0]


def _multi_blocks(row):
    _, _, sent, pairs, p2 = row
    claims = [CL] + [item(sp, [2], q) for sp, q in pairs]
    return bool(cc.blocking(cc.apply_rules(CITED + " " + sent, claims, {1: P1, 2: p2}, set())))


def _multi_names():
    from eval.harness_t293c import slice2_cases as s2
    return [r[0] for r in s2.MULTI]


@pytest.mark.parametrize("name", _multi_names())
def test_recheck4_h3_m2_rows_block(name):
    assert _multi_blocks(_multi(name))


def test_recheck4_fy_attached_is_one_way():
    a = cc._fy_attached
    s, sp = "In 2025/26 we completed 90.9% of visits", "we completed 90.9% of visits"
    assert a("2025/26", "Over the 2025/26 financial year we completed 90.9% of visits", sp, s, sp)
    assert not a("2025/26", "Over the 2025/26 financial year we completed", sp, s, sp)           # truncated quote
    assert not a("2025/26", "Over the 2025/26 financial year we completed", "we completed", s, sp)  # span is not the whole rest
    assert not a("2025/26", "2025/26 | 95% | 90.9%", "completion was 95%", "In 2025/26 completion was 95%", "completion was 95%")  # 3 cells
    assert a("2024/25", "2024/25 | 90.9%", "completion was 90.9%", "In 2024/25 completion was 90.9%", "completion was 90.9%", ["| Year | Completion | | 2024/25 | 90.9% |"])


# ---- T-301 (re-check 5 M2b, L7): a table row is accepted only when every row of the passage table holding it has exactly 2 cells; the
# one-way FY prefix match is word-bounded.
def test_t301_m2b_l7_rows_block():
    for name in [n for n in _multi_names() if n.startswith(("m2b_", "l7_"))]:
        assert _multi_blocks(_multi(name)), name


@pytest.mark.parametrize("name", ["m2b_trunc_target", "m2b_trunc_target_pipe", "m2b_trunc_target_nl", "m2b_trunc_status", "m2b_empty_actual", "l7_prefix_char_9"])
def test_t301_m2b_l7_block(name):
    assert name in _multi_names() and _multi_blocks(_multi(name))


def test_t301_m2b_honest_two_col_controls_export():
    from eval.harness_t293c import slice2_cases as s2
    assert len(s2.MULTI_HONEST) == 2
    for row in s2.MULTI_HONEST:
        assert not _multi_blocks(row), row[0]


def test_t301_two_col_table_unit():
    t = cc._two_col_table
    assert t("2025/26 | 90.9%", ["| Year | Completion | | 2025/26 | 90.9% | | 2024/25 | 88% |"])
    assert not t("2025/26 | 95%", ["| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"])
    assert not t("2025/26 | 95%", [])


def test_t301_l7_word_boundary_prefix():
    a = cc._fy_attached
    q = "Over the 2025/26 financial year we completed 90.9% of visits across 9 sites"
    assert not a("2025/26", q, "we completed 9", "In 2025/26 we completed 9", "we completed 9")
    assert a("2025/26", "Over the 2025/26 financial year we completed 90.9% of visits", "we completed 90.9% of visits",
             "In 2025/26 we completed 90.9% of visits", "we completed 90.9% of visits")
