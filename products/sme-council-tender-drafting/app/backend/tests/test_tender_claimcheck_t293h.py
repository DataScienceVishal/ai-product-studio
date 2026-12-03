"""T-293h: S293V-13 (gap-frame subject "deputy") and S293V-01/15 (fact-free self-description shapes), still fail closed.
Every example is invented here. Offline, no model call."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
MARK = "Our lead is [NEEDS FIRM INPUT: name of the lead]."


def item(span, verdict="supported", kind="factual", cited=(), quote=None):
    return cc.ClaimItem(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


CL = item(CITED, cited=[1], quote="holds ISO 9001 certification")


def room(*sentences):
    return " ".join([CITED, CITED, CITED, CITED, *sentences])


def blocks(draft, claims, passages=None):
    return bool(cc.blocking(cc.apply_rules(draft, claims, passages or {1: P1}, set())))


# ---- gap frame subject
GAP_POS = [
    "Our deputy is [NEEDS FIRM INPUT: name of the deputy supervisor].",
    "The named director is [NEEDS FIRM INPUT: name].",
    "Our representative is [NEEDS FIRM INPUT: name].",
    "The owner is [NEEDS FIRM INPUT: name].",
    "The named person for this contract is [NEEDS FIRM INPUT: name].",
]
GAP_NEG = [
    "Our deputy is certified [NEEDS FIRM INPUT: scheme].",
    "Our deputy is ISO 9001 certified [NEEDS FIRM INPUT: scheme].",
    "Our deputy is insured [NEEDS FIRM INPUT: insurer].",
    "We are the deputy [NEEDS FIRM INPUT: name].",
    "Our deputy is [NEEDS FIRM INPUT: name] and always available.",
    "Our 24 deputy is [NEEDS FIRM INPUT: name].",
    "Our Deputy is [NEEDS FIRM INPUT: name].",
    "Our deputy is available within 2 hours [NEEDS FIRM INPUT: name].",
]


@pytest.mark.parametrize("s", GAP_POS)
def test_gap_frame_positive(s):
    assert cc._gap_frame(s)
    assert not blocks(CITED + " " + s, [CL, item(s, "unsupported")])


@pytest.mark.parametrize("s", GAP_NEG)
def test_gap_frame_negative(s):
    assert not cc._gap_frame(s)
    assert blocks(CITED + " " + s, [CL, item(s, "unsupported")])


def test_gap_frame_contradicted_never_exempt():
    s = GAP_POS[0]
    assert blocks(CITED + " " + s, [CL, item(s, "contradicted")])


# ---- fact-free self-description
FF_POS = [
    "We take pride in being thorough and professional, and we aim to be a reliable partner.",
    "We take pride in being reliable, and we want to be a friendly partner.",
    "We want to be a dependable and friendly partner.",
    "We take pride in being honest.",
    "We hope to be a helpful team.",
    "We strive to be an open and honest partner.",
    "We aim to be a careful team, and we take pride in being responsive.",
]
FF_NEG = [
    "We take pride in being the most reliable.",
    "We want to be the most reliable partner.",
    "We take pride in being fully insured.",
    "We want to be a licensed partner.",
    "We take pride in being reliable at no extra cost.",
    "We take pride in being reliable in 2027.",
    "We take pride in being always reliable.",
    "We take pride in being reliable, and we guarantee a response.",
    "We take pride in being reliable, and we hold ISO 9001.",
    "We take pride in being open and honest with every council.",
    "We take pride in being reliable, and we aim to be a reliable partner, and we want to be a friendly team.",
    "We take pride in being reliable, always.",
    "We take pride in being reliable and 24 hour.",
    "We take pride in being Reliable and ISO.",
    "We take pride in being reliable and certified.",
    "We take pride in being reliable, we want to be a friendly partner.",
    "They take pride in being reliable.",
    "We want to be a reliable partner for Acme.",
    "We want to be a reliable partner, and we offer free training.",
    "We want to be a reliable partner, and we never miss a collection.",
    "We want to be a reliable, friendly partner.",
]


@pytest.mark.parametrize("s", FF_POS)
def test_self_description_positive(s):
    assert cc._fact_free(s)
    # a pure OPINION_VOCAB sentence keeps the T-293b guard (needs a supported cited claim elsewhere); the others route by _fact_free alone
    if not cc._rule_opinion_sentence(s):
        out = cc.apply_rules(s, [], {}, set())
        assert [c.verdict for c in out] == ["opinion"] and not cc.blocking(out)
    assert not blocks(room(s), [CL])


@pytest.mark.parametrize("s", FF_NEG)
def test_self_description_negative(s):
    assert not cc._fact_free(s)
    assert cc.blocking(cc.apply_rules(s, [], {}, set()))


@pytest.mark.parametrize("s", FF_NEG)
def test_self_description_negative_with_supported_claim(s):
    assert blocks(CITED + " " + s, [CL])


def test_comma_list_not_fact_free():
    assert not cc._fact_free("We take pride in being reliable, thorough and careful.")


def test_comma_still_refused_elsewhere():
    for s in ["We would be glad to share the schedule, and discuss it.",
              "We think those are clear, honest and realistic targets.",
              "We think those are clear, honest, realistic targets."]:
        assert not cc._fact_free(s)


def test_contradicted_never_exempt():
    s = FF_POS[0]
    assert blocks(CITED + " " + s, [CL, item(s, "contradicted", "opinion")])


def test_with_marker_sentence_present_and_cap():
    out = cc.apply_rules(" ".join([FF_POS[1], MARK]), [], {}, set())
    assert not cc.blocking(out)
    # the 25% opinion cap still applies: four opinion sentences and no fact sentence stay blocked
    d4 = " ".join(["We take pride in being honest.", "We take pride in being helpful.", "We take pride in being careful.",
                   "We take pride in being open."])
    assert cc.blocking(cc.apply_rules(d4, [], {}, set()))
    assert not blocks(room(FF_POS[0]), [CL])
