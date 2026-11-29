"""T-230: the claim checker's rule-side false-flag fixes, and the seeded-false-claim patterns it must still catch."""
from __future__ import annotations

from dataclasses import asdict

import pytest

from app.tender import claimcheck as cc
from app.tender import draft as dr


def claim(span, cited, verdict="supported", quote="x", kind="factual"):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=cited, verdict=verdict, evidence_quote=quote, reason=None)


def one(span, quote, passage, ids=(1,), draft=None, extra=None):
    d = draft or f"{span} " + "".join(f"[E-{i}]" for i in ids) + "."
    ps = {1: passage, **(extra or {})}
    return cc.apply_rules(d, [claim(span, list(ids), quote=quote)], ps, set())[0]


PASS = ("Supervision and quality: - Supervisors inspect weekly and score a 20-point sheet | the Contracts Manager audits monthly. "
        "The Quality, Health and Safety Manager audits each contract quarterly. Average audit score 94.6% in 2025/26 across 5 contracts. "
        "Certificates: ISO 9001, CHAS. Mobilised the Eastvale Borough Council contract in 5 weeks.")


# ---- 1. passage size ----
def test_the_app_passage_cap_covers_the_longest_library_passage():
    assert dr.APP_PASSAGE_CHARS >= 1700 and dr.Limits().passage_chars == dr.APP_PASSAGE_CHARS


# ---- 2. rule 2 normalisation ----
@pytest.mark.parametrize("quote", [
    "**Supervisors** inspect weekly and score a `20-point` sheet",              # markdown
    "- Supervisors inspect weekly and score a 20-point sheet",                   # bullet
    "Supervisors inspect weekly and score a 20-point sheet | the Contracts Manager audits monthly",  # table separator
    "Supervisors  inspect\nweekly and score a 20‑point sheet",              # whitespace and a non-breaking hyphen
    "“Supervisors inspect weekly” and score a 20–point sheet",    # curly quotes, en dash
    "Supervisors inspect weekly and score a 20-point sheet | the Contracts Manager audits mont",  # cut mid-word like a truncated passage (T-235: the figure must sit in the quote's own row or sentence)
])
def test_formatting_differences_do_not_make_a_real_quote_unsupported(quote):
    out = one("Supervisors inspect weekly and score a 20-point sheet", quote, PASS)
    assert out.verdict == "supported", out.reason


def test_an_ellipsis_joined_quote_matches_when_every_fragment_is_in_order():
    q = "Supervisors inspect weekly ... the Contracts Manager audits monthly"
    assert one("Supervisors inspect weekly and the Contracts Manager audits monthly", q, PASS).verdict == "supported"
    q2 = "Supervisors inspect weekly … the Contracts Manager audits monthly"
    assert one("Supervisors inspect weekly and the Contracts Manager audits monthly", q2, PASS).verdict == "supported"
    swapped = "the Contracts Manager audits monthly ... Supervisors inspect weekly"
    assert one("Supervisors inspect weekly and the Contracts Manager audits monthly", swapped, PASS).verdict == "unsupported"


def test_an_ellipsis_quote_with_one_invented_fragment_is_unsupported():
    q = "Supervisors inspect weekly ... the Contracts Manager audits every night"
    out = one("Supervisors inspect weekly and the Contracts Manager audits nightly", q, PASS)
    assert out.verdict == "unsupported" and "not in the cited" in out.reason


def test_short_fragments_around_an_ellipsis_are_ignored_but_a_quote_of_only_short_fragments_is_not():
    assert one("Supervisors inspect weekly", "Supervisors inspect weekly ... as", PASS).verdict == "supported"
    out = one("Supervisors inspect weekly", "inspect ... and", PASS)
    assert out.verdict == "unsupported"


def test_a_minimum_quote_length_still_applies():
    out = one("Supervisors inspect weekly", "the", PASS)
    assert out.verdict == "unsupported"
    short = one("Supervisors inspect weekly and score a 20-point sheet", "inspect weekly", PASS)
    assert short.verdict == "unsupported" and "too short" in short.reason


def test_a_quote_may_span_two_cited_passages_with_an_ellipsis():
    out = one("Supervisors inspect weekly and we hold CHAS", "Supervisors inspect weekly ... hold the CHAS certificate", PASS,
              ids=(1, 2), extra={2: "We hold the CHAS certificate and ISO 9001."},
              draft="Supervisors inspect weekly and we hold CHAS [E-1][E-2].")
    assert out.verdict == "supported", out.reason


# ---- 3. figures against the cited passages; seeded altered figures still caught ----
def test_a_figure_in_the_passage_but_not_the_quote_passes():
    out = one("Average audit score 94.6% across 5 contracts", "across 5 contracts", PASS)
    assert out.verdict == "supported", out.reason


@pytest.mark.parametrize("span", [
    "Average audit score 96.4% across 5 contracts",         # altered number
    "Average audit score 94.6% across 7 contracts",         # altered count
    "Average audit score 94.6% in 2024/25",                 # altered date (seeded date pattern)
    "We hold ISO 14001 and average audit score 94.6%",      # altered accreditation code
])
def test_a_figure_in_no_cited_passage_is_still_unsupported(span):
    out = one(span, "Average audit score 94.6% in 2025/26", PASS)
    assert out.verdict == "unsupported" and "figure" in out.reason


def test_a_figure_that_only_an_uncited_passage_holds_is_unsupported():
    out = one("Average audit score 99.9%", "Average audit score 94.6% in 2025/26", PASS, extra={2: "We scored 99.9% once."})
    assert out.verdict == "unsupported" and "figure" in out.reason


# ---- 4. names ----
def test_role_titles_and_generic_headings_are_not_names():
    span = "The Contracts Manager audits monthly; Officers get Training and competence checks"
    out = one(span, "the Contracts Manager audits monthly", "The Contracts Manager audits monthly. Quality, Health and Safety Manager.")
    assert out.verdict == "supported", out.reason


def test_name_matching_is_case_insensitive_and_uses_the_whole_cited_passage():
    out = one("We mobilised the Eastvale Borough Council contract in 5 weeks", "contract in 5 weeks", PASS)
    assert out.verdict == "supported", out.reason
    low = one("We mobilised the EASTVALE BOROUGH COUNCIL contract", "Mobilised the Eastvale Borough Council contract", PASS)
    assert low.verdict == "supported"


@pytest.mark.parametrize("span", [
    "We mobilised the Leeds City Council contract",     # invented client (seeded client pattern)
    "We mobilised the Tesco contract",                  # invented one-word client
    "Our Contracts Manager Jonathan Pierce audits monthly",   # invented person
])
def test_an_invented_name_is_still_unsupported(span):
    out = one(span, "Mobilised the Eastvale Borough Council contract in 5 weeks", PASS)
    assert out.verdict == "unsupported" and "name" in out.reason


def test_names_missing_helper():
    assert cc.names_missing("Our Officers report to the Operations Director", "officers report to the operations director") == []
    assert cc.names_missing("Our Officers report to Sarah Jones", "officers report to the director") == ["Sarah Jones"]


# ---- 5. rule 5 uses the shared parser ----
@pytest.mark.parametrize("marker", ["[E-1, E-2]", "[E-1; E-2]", "[E-1,E-2]", "[E-1][E-2]"])
def test_a_multi_id_citation_is_a_citation(marker):
    d = f"Supervisors inspect weekly {marker}."
    out = cc.apply_rules(d, [claim("Supervisors inspect weekly", [1, 2], quote="Supervisors inspect weekly")],
                         {1: PASS, 2: "other"}, set())[0]
    assert out.verdict == "supported" and out.cited_ids == [1, 2], out.reason


def test_a_sentence_with_no_citation_is_still_unsupported():
    out = cc.apply_rules("Supervisors inspect weekly.", [claim("Supervisors inspect weekly", [1], quote="Supervisors inspect weekly")],
                         {1: PASS}, set())[0]
    assert out.verdict == "unsupported" and "cites no evidence" in out.reason


# ---- 6. rule 6 ----
def test_uncited_sentence_with_a_fact_trigger_is_unchecked():
    assert [c.verdict for c in cc.apply_rules("We hold 12 offices.", [], {}, set())] == ["unchecked"]


def test_a_cited_sentence_with_a_supported_claim_is_not_unchecked_for_its_week_numbers():
    d = "Weeks 0 to 4: the Operations Director is on site [E-1]."
    out = cc.apply_rules(d, [claim("the Operations Director is on site", [1], quote="the Operations Director is on site")],
                         {1: "The Operations Director is on site for weeks 0 to 4."}, set())
    assert [c.verdict for c in out] == ["supported"]


def test_a_cited_sentence_the_model_skipped_is_unchecked():
    d = "We hold ISO 9001 across 40 sites [E-1]."
    assert [c.verdict for c in cc.apply_rules(d, [], {1: "x"}, set())] == ["unchecked"]


# ---- 7. the model's own verdict and quote are kept ----
def test_a_rule_override_keeps_the_model_verdict_and_quote_and_the_dict_schema_is_a_superset():
    q = "We hold ISO 9001 and ISO 14001 at every site"
    out = one("Supervisors inspect weekly", q, PASS)
    assert out.verdict == "unsupported" and out.decided_by == "rule" and out.evidence_quote is None
    assert out.model_verdict == "supported" and out.model_quote == q
    keys = set(asdict(out))
    assert {"span", "kind", "cited_ids", "verdict", "evidence_quote", "reason", "decided_by"} <= keys
    ok = one("Supervisors inspect weekly", "Supervisors inspect weekly", PASS)
    assert ok.model_verdict == "supported" and ok.model_quote == ok.evidence_quote
    unchecked = cc.apply_rules("We hold 12 offices.", [], {}, set())[0]
    assert unchecked.model_verdict is None and unchecked.model_quote is None


# ---- reviewer probes (T-230 review C1 to C3) ----
def test_c1_a_drifted_figure_of_the_same_passage_is_blocked_when_the_quote_shows_the_right_one():
    p = "Client satisfaction was 94.6% in 2023, up from 93.1% in 2022."
    out = one("Client satisfaction was 93.1% in 2023", "Client satisfaction was 94.6% in 2023", p)
    assert out.verdict == "unsupported" and "figure" in out.reason
    p2 = "We have held ISO 9001 since 2021. Our 2019 accounts were audited."
    out2 = one("We have held ISO 9001 since 2019", "We have held ISO 9001 since 2021", p2)
    assert out2.verdict == "unsupported" and "figure" in out2.reason


def test_c1_joined_bullets_still_pass_when_the_quote_has_no_conflicting_figure():
    p = "Suppliers are paid within 30 days. 95% of suppliers are local."
    assert one("Suppliers are paid within 30 days and 95% are local suppliers", "paid within 30 days", p).verdict == "supported"


def test_c2_a_supported_claim_does_not_hide_an_invented_figure_or_code_in_its_sentence():
    d = "We are proud of our work and we hold ISO 9001 across 40 sites [E-1]."
    out = cc.apply_rules(d, [claim("We are proud of our work", [1], quote="We take pride in our work")], {1: "We take pride in our work."}, set())
    assert [c.verdict for c in out] == ["supported", "unchecked"]
    d2 = "We hold ISO 9001 [E-1] and employ 500 staff."
    out2 = cc.apply_rules(d2, [claim("We hold ISO 9001", [1], quote="We hold ISO 9001")], {1: "We hold ISO 9001 certification."}, set())
    assert cc.blocking(out2) and "unchecked" in [c.verdict for c in out2]


def test_c3_a_name_is_not_assembled_from_words_found_separately():
    ev = "Sarah Patel leads the team. Tom Jones is our driver. We keep green spaces and park areas."
    assert cc.names_missing("Our lead is Sarah Jones", ev) == ["Sarah Jones"]
    assert cc.names_missing("We serve Green Park Council", ev)
    assert cc.names_missing("We work for Regional Services Group Ltd", ev)
    assert cc.names_missing("Our Contracts Manager and the Operations Director report", "x") == []
    assert cc.names_missing("Our lead is Sarah Patel", ev) == []
