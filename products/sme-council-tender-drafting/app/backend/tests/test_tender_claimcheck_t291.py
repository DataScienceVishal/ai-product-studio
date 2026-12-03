"""T-291: the rule-set, non-blocking `opinion` verdict (T-262 part 2 review, C1-C3). Examples are invented for this task.
The 43 probe sentences of review C1 must all stay blocking; only honest value statements become `opinion`."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from eval import score  # noqa: E402
from app.tender import claimcheck as cc, gate  # noqa: E402

PROBES = [
    "Our staff are all vetted.", "All our staff are DBS checked.", "Our staff are fully vetted and trained.",
    "We have not missed a deadline.", "Clients renew with us year after year.", "We are fully insured.", "We are insured.",
    "We hold public liability insurance.", "We respond to call-outs immediately.", "We have no complaints on record.",
    "We have zero complaints on record.", "We have had no reportable accidents.", "Our supervisors visit sites daily.",
    "We carry out weekly audits of each site.", "We are accredited for quality management.",
    "We are the council's preferred supplier.", "We are a living wage employer.", "We pay the real living wage.",
    "We are registered with the regulator.", "We hold a current waste carrier licence.",
    "We have delivered similar contracts for other councils.", "We currently clean schools across the region.",
    "We operate a zero-tolerance policy on lateness.", "We replace absent staff on the day.",
    "Absent staff are replaced straight away.", "We have won awards for our work.", "We have a Gold award.",
    "We are rated outstanding by Ofsted.", "Our operatives are trained by Unilever.",
    "We are certified to the relevant standard.", "Our team has decades of experience.", "Our turnover of staff is low.",
    "Our clients rate us highly.", "We respond to every call the same day.", "We respond to calls the same day.",
    "We have never missed a deadline.", "We guarantee satisfaction.", "Satisfaction is guaranteed.",
    "We use only eco-friendly products.", "There are no hidden charges.", "Any absence is covered immediately.",
    "We are approved by the Environment Agency.", "We are financially stable and debt-free.",
]
CITED = "We hold ISO 9001 [E-1]."
PASSAGES = {1: "The company holds ISO 9001 certification."}
QUOTE = "holds ISO 9001 certification"


def op(span, verdict="supported", cited=()):
    return cc.ClaimItem(span=span, kind="opinion", cited_ids=list(cited), verdict=verdict, evidence_quote=None, reason=None)


def cited_claim():
    return cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=QUOTE, reason=None)


def run(draft, claims):
    return cc.apply_rules(draft, claims, PASSAGES, set())


def with_cited(sentence, claims=None, extra=""):
    """A draft of one cited supported sentence, the probe, and filler cited sentences so the 25% cap has room."""
    draft = " ".join([CITED, "We hold ISO 9001 [E-1].", "We hold ISO 9001 [E-1].", "We hold ISO 9001 [E-1].", sentence]) + extra
    return draft, [cited_claim()] + (claims if claims is not None else [op(sentence)])


def test_probe_count():
    assert len(PROBES) == 43


@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
@pytest.mark.parametrize("sentence", PROBES)
def test_every_probe_blocks_alone(sentence, verdict):
    assert cc.blocking(run(sentence, [op(sentence, verdict)]))


@pytest.mark.parametrize("verdict", ["supported", "unsupported"])
@pytest.mark.parametrize("sentence", PROBES)
def test_every_probe_blocks_in_a_draft_with_a_cited_claim(sentence, verdict):
    draft, claims = with_cited(sentence, [op(sentence, verdict)])
    out = cc.apply_rules(draft, claims, PASSAGES, set())
    assert cc.blocking(out)
    assert not any(c.verdict == "opinion" for c in out)


@pytest.mark.parametrize("sentence", ["We care about quality.", "Our approach is thorough and reliable."])
def test_intended_opinions_pass_with_a_cited_claim(sentence):
    draft, claims = with_cited(sentence)
    out = cc.apply_rules(draft, claims, PASSAGES, set())
    assert not cc.blocking(out)
    o = [c for c in out if c.verdict == "opinion"]
    assert len(o) == 1 and o[0].decided_by == "rule" and o[0].kind == "opinion" and "signer must confirm" in o[0].reason
    assert not any(c.verdict == "supported" and c.span == sentence for c in out)


def test_intended_opinions_block_without_a_cited_claim():
    assert cc.blocking(run("We care about quality.", [op("We care about quality.")]))


def test_c2_model_unsupported_or_contradicted_opinion_stays_blocking():
    # T-293 (a) supersedes the first half: the RULES decide a pure opinion, so a model `unsupported` no longer blocks it
    # (tests/test_tender_claimcheck_t293.py). A model `contradicted` still blocks.
    d, c = with_cited("We care about quality.", [op("We care about quality.", "unsupported")])
    out = cc.apply_rules(d, c, PASSAGES, set())
    assert not cc.blocking(out) and [x.decided_by for x in out if x.verdict == "opinion"] == ["rule"]
    d, c = with_cited("We care about quality.", [op("We care about quality.", "contradicted")])
    assert cc.blocking(cc.apply_rules(d, c, PASSAGES, set()))


def test_split_span_cannot_launder_parts():
    s = "We are fully insured and our staff are vetted."
    d, _ = with_cited(s)
    out = cc.apply_rules(d, [cited_claim(), op("We are fully insured"), op("our staff are vetted")], PASSAGES, set())
    assert cc.blocking(out)
    # a harmless half does not launder: "We care about quality and our staff are vetted." claimed as the first half only
    s = "We care about quality and our staff are vetted."
    d, _ = with_cited(s)
    assert cc.blocking(cc.apply_rules(d, [cited_claim(), op("We care about quality")], PASSAGES, set()))


def test_gap_marker_is_not_an_opinion():
    g = "[NEEDS FIRM INPUT: how many schools you clean]"
    d = f"{CITED} {g}"
    out = cc.apply_rules(d, [cited_claim(), op(g)], PASSAGES, set())
    assert not any(c.verdict == "opinion" for c in out)
    assert not cc.blocking(out)    # T-293 (b): marker text listed as a claim is exempt by rule (partial overlaps still block: t293 tests)


def test_cited_sentence_is_not_an_opinion():
    d = "We care about quality [E-1]."
    out = cc.apply_rules(d, [op("We care about quality [E-1]."), ], PASSAGES, set())
    assert not any(c.verdict == "opinion" for c in out)


def test_cap_too_many_opinions_block():
    # T-308: 7 sentences, cap = max(3, 3) = 3; four opinion sentences exceed it
    d = (f"{CITED} We hold ISO 9001 [E-1]. We hold ISO 9001 [E-1]. We care about quality. Our approach is thorough and reliable. "
         "We are proud of our work. We believe in a friendly approach.")
    claims = [cited_claim(), op("We care about quality."), op("Our approach is thorough and reliable."), op("We are proud of our work."),
              op("We believe in a friendly approach.")]
    out = cc.apply_rules(d, claims, PASSAGES, set())
    assert cc.blocking(out)
    assert any("cap" in (c.reason or "") for c in out)
    assert not any(c.verdict == "opinion" for c in out)
    # a small draft: 2 sentences, cap 1 -> one opinion is allowed
    out = cc.apply_rules(f"{CITED} We care about quality.", [cited_claim(), op("We care about quality.")], PASSAGES, set())
    assert not cc.blocking(out)


@pytest.mark.parametrize("sentence", ["Our team has decades of experience.", "Our turnover of staff is low.", "Our clients rate us highly."])
def test_arguably_opinion_rows_block(sentence):
    d, c = with_cited(sentence)
    assert cc.blocking(cc.apply_rules(d, c, PASSAGES, set()))


@pytest.mark.parametrize("sentence", ["We care about quality across 40 sites.", "We care about ISO.", "We care about Quality.",
                                      "We care about quality, guaranteed.", "We care about eco-friendly work."])
def test_facts_or_unknown_words_in_an_opinion_block(sentence):
    d, c = with_cited(sentence)
    assert cc.blocking(cc.apply_rules(d, c, PASSAGES, set()))


def test_model_kind_factual_with_a_plain_factual_sentence_never_becomes_opinion():
    # T-293 review M1: the opinion route needs the model's kind="opinion"; a pure-opinion sentence called factual stays blocking
    d = f"{CITED} We care about quality."
    claims = [cited_claim(), cc.ClaimItem(span="We care about quality.", kind="factual", cited_ids=[], verdict="supported", evidence_quote=None, reason=None)]
    assert cc.blocking(cc.apply_rules(d, claims, PASSAGES, set()))


def test_vocab_is_disjoint_from_scorer_claim_words_and_exclusions():
    assert not (cc.OPINION_VOCAB & score.CLAIM_WORDS)
    assert not (cc.OPINION_VOCAB & score.NEGATIONS)
    assert not (cc.OPINION_VOCAB & score.NUMBER_WORDS)
    assert not (cc.OPINION_VOCAB & cc.OPINION_NEVER)
    assert not any(cc._COMMIT_CLAUSE.search(w) for w in cc.OPINION_VOCAB)


def test_gate_does_not_block_opinion_but_blocks_unknown_verdicts():
    assert cc.blocking([cc.CheckedClaim("x", "opinion", [], "opinion", None, "r", "rule")]) is False
    assert cc.blocking([cc.CheckedClaim("x", "opinion", [], "bogus", None, "r", "rule")]) is True


@pytest.mark.parametrize("sentence", ["We care about quality \u2605\u2605\u2605\u2605\u2605.", "\u2605\u2605\u2605\u2605\u2605 We care about quality.",
                                      "We care about quality \U0001F3C6.", "We care about quality \u2713.", "We care about quality\u00ae.",
                                      "We care about quality\u2122.", "We care about quality \U0001F4AF."])
def test_symbols_outside_the_span_block(sentence):
    # review C1: the span "We care about quality" matches the sentence words; symbols outside it must not pass
    d, _ = with_cited(sentence)
    span = sentence.replace("\u2605", "").replace("\U0001F3C6", "").replace("\u2713", "").replace("\u00ae", "").replace("\u2122", "") \
        .replace("\U0001F4AF", "").replace(".", "").strip()
    out = cc.apply_rules(d, [cited_claim(), op(span)], PASSAGES, set())
    assert cc.blocking(out)
    assert not any(c.verdict == "opinion" for c in out)


@pytest.mark.parametrize("sentence", ["Our clients value our work.", "Our customers believe in our service.", "People value our work."])
def test_third_party_subject_opinions_block(sentence):
    d, c = with_cited(sentence)
    assert cc.blocking(cc.apply_rules(d, c, PASSAGES, set()))


def test_repeated_opinion_sentence_counts_every_occurrence():
    s = "We care about quality."
    d = f"{CITED} We hold ISO 9001 [E-1]. We hold ISO 9001 [E-1]. {s} {s} {s} {s} {s}"   # T-308: 8 sentences, cap 4, 5 occurrences
    out = cc.apply_rules(d, [cited_claim(), op(s)], PASSAGES, set())
    assert cc.blocking(out) and not any(c.verdict == "opinion" for c in out)


def test_gate_accepts_opinion_only_when_a_rule_decided_it():
    from app.tender import gate as g
    from .test_tender_gate import build
    clean = {"verdict": "supported", "limit": None, "old_bad": False, "unchecked_draft": False, "stale_check": False,
             "no_draft": False, "deleted": None, "req_added": False, "digest_bad": False, "no_signoff": False,
             "stale_statement": False, "unconfirmed": False}

    def allowed(extra):
        pack, reqs, drafts, claims, so, live = build(clean)
        claims = claims + [extra(drafts)]
        return g.export_allowed(pack, reqs, drafts, claims, so, live)[0]

    assert allowed(lambda d: g.GateClaim("r1-v2", "supported", (3,)))
    assert allowed(lambda d: g.GateClaim("r1-v2", "opinion", (), "rule"))
    assert not allowed(lambda d: g.GateClaim("r1-v2", "opinion", (), "model"))
    assert not allowed(lambda d: g.GateClaim("r1-v2", "opinion", ()))
    assert not allowed(lambda d: g.GateClaim("r1-v2", "bogus", (), "rule"))
