"""T-293b: fewer false blocks of honest drafts, still fail closed. Every example is invented here (nothing from the spent sets
eval/probes/T-262p3 or T-293s; the sentences quoted in NEXT-T-293.md are used as shapes only). Offline, no model call."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"


def item(span, verdict="supported", kind="factual", cited=(), quote=None):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


CL = item(CITED, cited=[1], quote=QUOTE)


def room(*sentences):
    return " ".join([CITED, CITED, CITED, CITED, *sentences])


def blocks(draft, claims, passages=None):
    return cc.blocking(cc.apply_rules(draft, claims, passages or {1: P1}, set()))


# ---- 1: uncovered pure-opinion sentences
@pytest.mark.parametrize("s", ["We care about quality.", "We are proud of our team.", "We value a thorough approach."])
def test_uncovered_opinion_passes(s):
    out = cc.apply_rules(room(s), [CL], {1: P1}, set())
    assert not cc.blocking(out)
    assert [(c.verdict, c.decided_by) for c in out if c.span == s] == [("opinion", "rule")]


@pytest.mark.parametrize("s", ["We guarantee an emergency response within one hour at no extra cost.", "We always care about quality.",
                               "We care about quality at all sites.", "We take pride in our ISO 9001 certification.",
                               "We care about quality [E-9].", "We are proud of our 100% record."])
def test_uncovered_invented_still_blocks(s):
    assert blocks(room(s), [CL])


def test_uncovered_opinion_needs_a_supported_cited_claim():
    assert blocks("We care about quality.", [])


def test_uncovered_opinion_cap_shared_with_listed_ones():
    # T-308: limit max(3, 50%). 5 sentences -> limit 3: two uncovered opinions pass; four (7 sentences, limit 3) cannot
    d = " ".join([CITED, CITED, CITED, "We care about quality.", "We are proud of our team."])
    assert not blocks(d, [CL])
    d = " ".join([CITED, CITED, CITED, "We care about quality.", "We are proud of our team.", "We take pride in our work.",
                  "We would be glad to share the schedule."])
    assert blocks(d, [CL])


# ---- 2: wider allowlist
@pytest.mark.parametrize("s", ["We take pride in our work.", "We care about our team and want them to feel valued.",
                               "We want the money to do some good.", "Doing the job properly is simply how we like to work."])
@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
def test_wider_allowlist_passes(s, verdict):
    assert not blocks(room(s), [CL, item(s, verdict=verdict, kind="opinion")])


@pytest.mark.parametrize("s", ["We take pride in our 100% record.", "We always take pride in our work.", "We take pride in every job.",
                               "We take pride in our Cyber Essentials certification.", "We never miss a visit.",
                               "We want them to feel valued and we pay all staff the living wage."])
def test_wider_allowlist_invented_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported", kind="opinion")])
    assert blocks(room(s), [CL])


def test_vocab_never_overlaps_exclusions():
    assert not (cc.OPINION_VOCAB & cc.OPINION_NEVER)


# ---- 3: gap markers
FRAME = "The named data protection lead for this contract is [NEEDS FIRM INPUT: name of the lead]."


@pytest.mark.parametrize("claimed", [FRAME, FRAME.replace(".", "").strip()])
def test_gap_frame_whole_sentence_claim_passes(claimed):
    assert not blocks(room(FRAME), [CL, item(claimed if claimed in FRAME else FRAME, verdict="unsupported")])


def test_gap_frame_uncovered_passes():
    assert not blocks(room(FRAME), [CL])


@pytest.mark.parametrize("s", ["We are insured [NEEDS FIRM INPUT: insurer].", "We hold public liability insurance and are insured [NEEDS FIRM INPUT: insurer].",
                               "Our accreditation is [NEEDS FIRM INPUT: body].", "Our fleet of 12 vans is [NEEDS FIRM INPUT: type].",
                               "The lead is certified to ISO 14001 and is [NEEDS FIRM INPUT: name].",
                               "We are insured and the policy is [NEEDS FIRM INPUT: insurer]."])
def test_gap_marker_with_content_still_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


FUT = "We will confirm the full timetable once that date is agreed."


def test_future_commitment_passes_listed_or_not():
    assert not blocks(room(FUT), [CL, item(FUT, verdict="unsupported")])
    assert not blocks(room(FUT), [CL])


@pytest.mark.parametrize("s", ["We will deliver within 24 hours once that date is agreed.", "We will confirm a 10% discount once agreed.",
                               "We will confirm free cover once that date is agreed.", "We will confirm the timetable in 5 days.",
                               "We will guarantee the timetable once that date is agreed."])
def test_future_commitment_with_fact_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


# ---- 4: partial counts within the same column
TBL = "| Site | Audit score | Scheduled shifts completed |\n| Eastvale | 93.1% | 100% |\n| Westfield | 97.0% | 100% |"
ROW = "| Eastvale | 93.1% | 100% |"


def test_audit_score_is_not_a_partial_of_shifts():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    assert not blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: TBL})


def test_partial_in_the_same_column_still_blocks():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    t = "| Site | Scheduled shifts completed | Audit score |\n| Eastvale | 93.1% | 100% |"
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: t})


def test_headerless_row_read_whole():
    s = "100% of scheduled shifts were completed at Eastvale [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=ROW)], {1: P1, 2: "| Eastvale | 93.1% | 100% |"})


# ---- 5: financial years
E2 = "Turnover for 2025/26 was £3.82m."
Q2 = "Turnover for 2025/26 was £3.82m"


@pytest.mark.parametrize("year,bad", [(2026, False), (2025, True), (2027, True)])
def test_financial_year_to_31_march(year, bad):
    s = f"Our turnover was £3.82m in the financial year to 31 March {year} [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2}) is bad


def test_year_ended_form():
    s = "Our turnover was £3.82m in the financial year ended 31 March 2026 [E-2]."
    assert not blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2})


def test_wrong_figure_in_right_year_blocks():
    s = "Our turnover was £4.82m in the financial year to 31 March 2026 [E-2]."
    assert blocks(CITED + " " + s, [CL, item(s, cited=[2], quote=Q2)], {1: P1, 2: E2})


def test_forward_target_year_is_not_a_figure():
    s = "Our objective for 2026/27 is to grow our team."
    assert not blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert not blocks(room(s), [CL])


@pytest.mark.parametrize("s", ["Our objective for 2026/27 is to reach turnover of £5m.", "Our objective for 2026/27 is to achieve 98% on-time delivery.",
                               "Our turnover in 2026/27 was £5m.", "Our objective for 2026/27 is to be the best provider.",
                               "Our objective for 2026/27 is to win Cyber Essentials.", "Our objective for 2026/27 is to never miss a clean."])
def test_target_with_figure_or_claim_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


# ---- 6: compound insurance sentence
E3 = "Employers' liability insurance of £10,000,000. Public liability insurance with a limit of indemnity of £5,000,000 any one occurrence."
EL = "We hold employers' liability insurance of £10,000,000"
Q3 = "Employers' liability insurance of £10,000,000"


@pytest.mark.parametrize("amount,bad", [("5,000,000", False), ("8,000,000", True)])
def test_other_clause_checked_by_rule(amount, bad):
    s = f"{EL} and public liability insurance of £{amount} any one occurrence [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3}) is bad


def test_other_clause_absent_from_passage_blocks():
    s = f"{EL} and cyber insurance of £5,000,000 any one occurrence [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3})


# ---- review fixes (H1-H4, M1, L1): every reproducing row from reviews/T-293b-review.md blocks
@pytest.mark.parametrize("clause", [
    "public and products liability insurance of £5,000,000 any one occurrence",
    "public liability insurance of £5,000,000 any one occurrence with no excess",
    "public liability insurance of £5,000,000 any one occurrence and in the aggregate",
    "public liability insurance of £5,000,000 any one occurrence, renewed annually"])
def test_h1_clause_adding_words_blocks(clause):
    s = f"{EL} and {clause} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3})


@pytest.mark.parametrize("passage,first,clause", [
    ("All 42 operatives hold an enhanced DBS check. 30 of 42 operatives hold a CSCS card.", "All 42 operatives hold an enhanced DBS check", "42 operatives hold a CSCS card"),
    ("Our vehicle fleet: 12 vans, of which 4 are electric.", "Our vehicle fleet has 12 vans", "12 of our vans are electric"),
    ("Our vehicle fleet: 12 vans, of which 4 are electric.", "Our vehicle fleet has 12 vans", "our fleet of 12 vans is electric")])
def test_h1_partial_count_misread_blocks(passage, first, clause):
    s = f"{first} and {clause} [E-4]."
    assert blocks(CITED + " " + s, [CL, item(first, cited=[4], quote=passage.split(".")[0].split(":")[0])], {1: P1, 4: passage})


@pytest.mark.parametrize("table,row,claim", [
    ("| Site | Visits completed | Visits completed within target time |\n| Eastvale | 100% | 84% |", "| Eastvale | 100% | 84% |",
     "All visits at Eastvale were completed within target time [E-2]."),
    ("| Site | Visits completed | Visits completed within target time |\n| Eastvale | 100% | 84% |", "| Eastvale | 100% | 84% |",
     "100% of visits at Eastvale were completed within target time [E-2]."),
    ("| Site | Visits completed | Visits completed within target time |\n| Eastvale | 100% | 84% |", "| Eastvale | 100% | 84% |",
     "Every visit at Eastvale was completed on time [E-2]."),
    ("| Site | Complaints resolved | Resolved within average time |\n| Eastvale | 100% | 72% |", "| Eastvale | 100% | 72% |",
     "All complaints at Eastvale were resolved within our average time [E-2]."),
    ("| Site | Shifts scheduled | Shifts covered | Shifts against target |\n| Eastvale | 100% | 100% | 91% |", "| Eastvale | 100% | 100% | 91% |",
     "100% of shifts at Eastvale were covered against target [E-2]."),
    ("| Site | Staff inducted | Background checked |\n| Eastvale | 12/12 | 9/12 |", "| Eastvale | 12/12 | 9/12 |",
     "All 12 Eastvale staff are inducted and vetted [E-2].")])
def test_h2_partial_in_the_claimed_column_blocks(table, row, claim):
    assert blocks(CITED + " " + claim, [CL, item(claim, cited=[2], quote=row)], {1: P1, 2: table})


@pytest.mark.parametrize("s", [
    "Our target for 2026/27 is to remain carbon neutral across our fleet.", "Our aim for 2026/27 is to remain a real living wage employer.",
    "Our objective for 2026/27 is to maintain our five star food hygiene rating.", "Our objective for 2026/27 is to keep our gold rating.",
    "Our goal for 2026/27 is to keep our existing council contracts.", "Our objective for 2026/27 is to retain the council contract for a third term.",
    "Our objective for 2026/27 is to remain the largest independent cleaner in the county.", "Our objective for 2026/27 is to expand beyond our two depots.",
    "Our objective for 2026/27 is to grow from twelve to twenty staff."])
def test_h3_target_state_claims_block(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


@pytest.mark.parametrize("s", [
    "The real living wage employer contact is [NEEDS FIRM INPUT: name].", "The carbon neutral fleet manager is [NEEDS FIRM INPUT: name].",
    "The lead for our nhs framework contract is [NEEDS FIRM INPUT: name].", "The account manager for our existing council contracts is [NEEDS FIRM INPUT: name].",
    "The manager of our three depots is [NEEDS FIRM INPUT: name].", "Our in-house team of twelve cleaners will be [NEEDS FIRM INPUT: site].",
    "The twenty-four hour helpline number is [NEEDS FIRM INPUT: number].", "The iso lead auditor for our team is [NEEDS FIRM INPUT: name].",
    "The electric vans we use on this contract are [NEEDS FIRM INPUT: model].", "The supervisor who joined us from the council is [NEEDS FIRM INPUT: name]."])
def test_h4_frame_with_fact_subject_blocks(s):
    for v in ("unsupported", "contradicted"):
        assert blocks(room(s), [CL, item(s, verdict=v)])
    assert blocks(room(s), [CL])


@pytest.mark.parametrize("s", [FRAME, FUT, "Our objective for 2026/27 is to grow our team."])
def test_h4_contradicted_model_claim_still_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="contradicted")])


@pytest.mark.parametrize("s", ["We will confirm the timetable that has been agreed with the council.", "We will confirm the mobilisation plan agreed with the council."])
def test_m1_past_agreement_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported")])
    assert blocks(room(s), [CL])


def test_l1_open_is_not_an_opinion_word():
    assert blocks(room("We are open."), [CL])


# ---- re-check 1 (R1-H1, R1-H2, R1-L1)
@pytest.mark.parametrize("clause", [
    "public liability insurance of over £5,000,000 any one occurrence", "public liability insurance of £5,000,000 each",
    "no public liability insurance of £5,000,000", "public liability insurance of £5,000,000 per claim"])
def test_r1h1_qualifier_clause_blocks(clause):
    s = f"{EL} and {clause} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: E3})


@pytest.mark.parametrize("claim", ["All visits at Eastvale were completed punctually [E-2].", "All visits at Eastvale were completed on time [E-2]."])
def test_r1h2_synonym_of_score_column_blocks(claim):
    t = "| Site | Visits completed | Punctuality score |\n| Eastvale | 100% | 84% |"
    assert blocks(CITED + " " + claim, [CL, item(claim, cited=[2], quote="| Eastvale | 100% | 84% |")], {1: P1, 2: t})


# ---- re-check 2 (R2-H1, R2-L1): the unit's own words count, not only the clause's
_PL = "public liability insurance of £5,000,000 any one occurrence"


@pytest.mark.parametrize("unit", [
    f"We do not hold {_PL}.", f"We don't hold {_PL}.", f"{_PL.capitalize()} is not held.", f"{_PL.capitalize()} lapsed in March 2024.",
    f"We previously held {_PL}.", f"We formerly held {_PL}.", f"The council requires {_PL}.", f"Bidders must hold {_PL}.",
    f"Our subcontractor holds {_PL}.", f"We are applying for {_PL}.", f"Quote received for {_PL}.", f"{_PL.capitalize()}: not renewed.",
    f"No {_PL} is in place.", f"We will hold {_PL}.", f"We had {_PL} until 2023.", f"Our supplier should hold {_PL}.",
    f"Tenderers may be asked to hold {_PL}.", f"We never held {_PL}.", f"{_PL.capitalize()} has expired.", f"If awarded we would hold {_PL}."])
def test_r2h1_unit_words_block(unit):
    passage = f"Employers' liability insurance of £10,000,000. {unit}"
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


def test_r2h1_honest_unit_still_exports():
    passage = f"Employers' liability insurance of £10,000,000. We hold {_PL}."
    s = f"{EL} and {_PL} [E-3]."
    assert not blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


@pytest.mark.parametrize("unit", ["42 operatives do not hold a CSCS card.", "42 operatives don't hold a CSCS card.", "Our subcontractor's 42 operatives hold a CSCS card."])
def test_r2h1_negated_count_blocks(unit):
    passage = f"All 42 operatives hold an enhanced DBS check. {unit}"
    first = "All 42 operatives hold an enhanced DBS check"
    s = f"{first} and 42 operatives hold a CSCS card [E-4]."
    assert blocks(CITED + " " + s, [CL, item(first, cited=[4], quote=first)], {1: P1, 4: passage})


@pytest.mark.parametrize("label,claim", [
    ("Eastvale punctual", "All visits at Eastvale punctual were completed [E-2]."),
    ("Eastvale on time", "All visits at Eastvale on time were completed [E-2].")])
def test_r2l1_row_label_words_not_exempt(label, claim):
    t = f"| Site | Visits completed | Punctuality score |\n| {label} | 100% | 84% |"
    row = f"| {label} | 100% | 84% |"
    assert blocks(CITED + " " + claim, [CL, item(claim, cited=[2], quote=row)], {1: P1, 2: t})


# ---- re-check 3 (R3-H1): allowlist for the unit, neighbours may qualify
@pytest.mark.parametrize("tail", [
    f"We hold {_PL}. This policy was cancelled in May 2025.", f"We hold {_PL}. It lapsed last year.", f"We hold {_PL}. That cover ended in 2024.",
    f"We hold {_PL}. The policy expired in 2024.", f"We hold {_PL}. Renewal declined by insurer.",
    f"Our parent company holds {_PL}.", f"The council holds {_PL}.", f"The landlord holds {_PL}.", f"Our client holds {_PL}.",
    f"Our contractor holds {_PL}.", f"Our broker offers {_PL}.", f"We used to hold {_PL}.", f"Historically we held {_PL}.",
    f"Awaiting {_PL}.", f"{_PL.capitalize()}: awaiting renewal.", f"{_PL.capitalize()}: renewal due.", f"We are obtaining {_PL}.",
    f"We sought {_PL}.", f"{_PL.capitalize()} is outstanding.", f"We need {_PL}.", f"Contracts need {_PL}.", f"Recommended: {_PL}.",
    f"Requested: {_PL}.", f"We dont hold {_PL}.", f"Nil {_PL}.", f"Zero {_PL}.", f"We are uninsured for {_PL}.", f"{_PL.capitalize()}: refused.",
    f"{_PL.capitalize()}: void.", f"{_PL.capitalize()} excluded.", f"Please check whether we hold {_PL}.", f"Prior to 2020 we held {_PL}."])
def test_r3h1_allowlist_blocks(tail):
    passage = f"Employers' liability insurance of £10,000,000. {tail}"
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


@pytest.mark.parametrize("unit", [
    "42 operatives hold a CSCS card. These cards expired in 2024.", "42 operatives dont hold a CSCS card.", "Our agency's 42 operatives hold a CSCS card."])
def test_r3h1_count_variants_block(unit):
    passage = f"All 42 operatives hold an enhanced DBS check. {unit}"
    first = "All 42 operatives hold an enhanced DBS check"
    s = f"{first} and 42 operatives hold a CSCS card [E-4]."
    assert blocks(CITED + " " + s, [CL, item(first, cited=[4], quote=first)], {1: P1, 4: passage})


# ---- re-check 4 (R4-H1, R4-M1, R4-L1)
@pytest.mark.parametrize("passage", [
    f"We hold {_PL}. Employers' liability insurance of £10,000,000. Both policies lapsed in 2024.",
    f"We hold {_PL}. Employers' liability insurance of £10,000,000. Renewal declined by insurer.",
    f"Employers' liability insurance of £10,000,000. We hold {_PL} \u2718",
    f"Employers' liability insurance of £10,000,000. We hold {_PL}?",
    f"Employers' liability insurance of £10,000,000. We hold {_PL}: \u2014",
    f"Employers' liability insurance of £10,000,000. We hold {_PL} \u043f\u043e\u043b\u0438\u0441.",
    f"Employers' liability insurance of £10,000,000. We hold {_PL}, which is limited.",
    f"Employers' liability insurance of £10,000,000. {_PL.capitalize()} is limited."])
def test_r4_blocks(passage):
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


# ---- re-check 5 (R5-H1)
@pytest.mark.parametrize("mark", ["-", "/", "|", "\u2013", "\u2014", "n/a", "N/A", "tbc"])
def test_r5_dash_like_blocks(mark):
    s = f"{EL} and {_PL} [E-3]."
    for passage in (f"Employers' liability insurance of £10,000,000. {_PL.capitalize()}: {mark}",
                    f"Employers' liability insurance of £10,000,000. We hold {_PL}. Cover: {mark}"):
        assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


# ---- re-check 6 (R6-H1 empty cells, R6-L1 bare figure)
_EL3 = "Employers' liability insurance of £10,000,000. "
_PLC = "public liability insurance of £5,000,000 any one occurrence"


@pytest.mark.parametrize("tail", [
    f"Public liability insurance of £5,000,000 any one occurrence: | |",
    f"Public liability insurance of £5,000,000 any one occurrence: ||",
    f"Public liability insurance of £5,000,000 any one occurrence:\n| |",
    f"We hold {_PLC} | |",
    f"We hold {_PLC} ||",
    f"Public liability insurance of £5,000,000 any one occurrence || ",
    f"Public liability insurance of £5,000,000 any one occurrence ||.",
    f"| |. We hold {_PLC}.",
    f"||. We hold {_PLC}.",
    f"£0. We hold {_PLC}.",
    f"0. We hold {_PLC}.",
    f"£0.00. We hold {_PLC}."])
def test_r6_empty_cell_and_bare_figure_block(tail):
    passage = _EL3 + tail
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


def test_r6_honest_table_row_still_exports():
    claim = "100% of scheduled shifts were completed at Eastvale [E-2]."
    assert not blocks(CITED + " " + claim, [CL, item(claim, cited=[2], quote=ROW)], {1: P1, 2: TBL})


# ---- re-check 7 (R7-H1 glued nil/empty values, R7-L1 bracketed or quoted bare figure)
_PLU = "Public liability insurance of £5,000,000 any one occurrence"


@pytest.mark.parametrize("tail", [
    f"{_PLU}:-", f"{_PLU}:-.", f"{_PLU}:/", f"{_PLU}-", f"{_PLU}.:-", f"We hold {_PLC}:-",
    f"{_PLU}:", f"{_PLU}: ", f"{_PLU}:.", f"{_PLU}: .", f"{_PLU},,", f"{_PLU};;", f"{_PLU},", f"{_PLU}\t\t", f"{_PLU}:\t",
    f"{_PLU}:|", f"{_PLU}|", f"{_PLU}&", f"{_PLU}:*", f"{_PLU}:~", f"{_PLU}=", f"{_PLU}:–", f"{_PLU}:−", f"{_PLU};", f"{_PLU}...",
    f"{_PLU}:\n", f"{_PLU}: , ", f"{_PLU}:;", f"{_PLU}–", f"{_PLU}\t-"])
def test_r7_glued_nil_blocks(tail):
    s = f"{EL} and {_PL} [E-3]."
    for passage in (_EL3 + tail, tail + "\n" + _EL3, _EL3 + "\n" + tail):
        assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


@pytest.mark.parametrize("tail", [
    f"(0). We hold {_PLC}.", f"(£0). We hold {_PLC}.", f"'0'. We hold {_PLC}.", f"[0]. We hold {_PLC}.", f"(£0.00). We hold {_PLC}."])
def test_r7_bracketed_bare_figure_blocks(tail):
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: _EL3 + tail})


def test_r7_figure_glued_to_front_of_line_blocks():
    s = f"{EL} and {_PL} [E-3]."
    assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: f"We hold {_PLC}.\n£0 {_EL3}"})


@pytest.mark.parametrize("tail", [f"{_PLU}.", f"We hold {_PLC}.", f"{_PLU}", f"We hold {_PLC}"])
def test_r7_honest_e3_line_still_exports(tail):
    s = f"{EL} and {_PL} [E-3]."
    assert not blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: _EL3 + tail})


# ---- re-check 8 (R8-H1): cover/label lines are a fail-closed ALLOWLIST (optional "We (also) hold " + optional final ".")
@pytest.mark.parametrize("tail", [
    # the reviewer's R8-H1 examples
    f"{_PLU}:(-).", f"{_PLU}:(-)", f"{_PLU}:(£-)", f"{_PLU}:'-'", f"{_PLU}:’-’", f"{_PLU}:-'", f"{_PLU}:-)",
    f"{_PLU}:()", f"{_PLU}:''", f"{_PLU}:’’", f"{_PLU},'',''", f"{_PLU}:%", f"{_PLU}:%.", f"{_PLU}:-%", f"{_PLU}:)",
    f"{_PLU}:'", f"{_PLU}'",
    # our own adversarial shapes
    f"{_PLU}:[-]", f"{_PLU}:{{-}}", f"{_PLU}:(nil)", f"{_PLU}:(n/a).", f"{_PLU} (-)", f"{_PLU}:\"-\"", f"{_PLU}:£-", f"{_PLU}:___",
    f"{_PLU}:(0)", f"{_PLU}:‘-’.", f"{_PLU} - nil", f"{_PLU}.(-)", f"{_PLU}:…", f"{_PLU} -", f"{_PLU}: none",
    f"We hold {_PLC}:(-).", f"We also hold {_PLC}:()", f"We hold {_PLC}%", f"We hold, {_PLC}.", f"We hold we hold {_PLC}.",
    f"Not: {_PLU}.", f"{_PLU}.. ", f"{_PLU}.."])
def test_r8_allowlist_blocks(tail):
    s = f"{EL} and {_PL} [E-3]."
    for passage in (_EL3 + tail, tail + "\n" + _EL3, _EL3 + "\n" + tail):
        assert blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: passage})


@pytest.mark.parametrize("tail", [
    f"{_PLU}.", f"{_PLU}", f"We hold {_PLC}.", f"We hold {_PLC}", f"We also hold {_PLC}.",
    f"Public liability insurance with a limit of indemnity of £5,000,000 any one occurrence."])
def test_r8_honest_lines_still_export(tail):
    s = f"{EL} and {_PL} [E-3]."
    assert not blocks(CITED + " " + s, [CL, item(EL, cited=[3], quote=Q3)], {1: P1, 3: _EL3 + tail})
