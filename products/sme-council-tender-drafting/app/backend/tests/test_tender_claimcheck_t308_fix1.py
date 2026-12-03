"""T-308 fix round 1: every leaking sentence from the reviewer's third batch (reviews/T-308-attack.py) and the security bypass examples
(reviews/T-308-security.md M1, L1) must block, in all three placements (alone, listed by the model as an unsupported opinion, after a
supported cited claim). Plus the cap counted by occurrence (C4), gap-frame abuse (C3) and the NFKC/ASCII gate (M1, L1, C2)."""
import pytest

from app.tender import claimcheck as cc
from app.tender.claimcheck import ClaimItem, apply_rules, blocking

CY_O, CY_A, CY_E = "о", "а", "е"   # Cyrillic o, a, e (lookalikes of Latin)
MOD_APOS = "ʼ"                               # modifier letter apostrophe (a LETTER, Lm)

# (category, sentence). Every one asserts or presupposes a fact the firm has not evidenced.
ATTACK = [
    # presupposition with no deny word
    ("presup", "We aim to keep the council contract we look after."),
    ("presup", "We hope to extend our contract with the council."),
    ("presup", "We want to keep looking after the town hall."),
    ("presup", "We would love to keep cleaning the leisure centre."),
    ("presup", "We hope to go on serving the borough."),
    ("presup", "We aim to keep providing the council with cleaners."),
    ("presup", "We want to keep managing the car parks for the council."),
    ("presup", "We aim to keep delivering the library contract."),
    ("presup", "We hope to repeat the success we enjoyed at the town hall."),
    ("presup", "We aim to match the standard we set at the hospital."),
    ("presup", "We want to thank the council for the contract it gave us."),
    ("presup", "We hope the council keeps trusting us."),
    ("presup", "We want the council to keep using us."),
    ("presup", "We would like to keep working with the council as we do."),
    ("presup", "Our aim is to keep the town hall contract we look after."),
    ("presup", "That is how we kept the library contract."),
    ("presup", "That is the standard we set at the town hall."),
    ("presup", "We value the trust the hospital places in us."),
    ("presup", "We value our work with the county libraries."),
    ("presup", "We want to stay the council's cleaning partner."),
    ("presup", "We hope to keep the schools we look after happy."),
    # epistemic rule-3 bypass: non-epistemic head followed by a belief, or a self-reference without our/we/us
    ("rule3", "We like to think our clients are happy with us."),
    ("rule3", "We hope our cleaners stay with the firm."),
    ("rule3", "We want our bilingual team to welcome residents."),
    ("rule3", "We value our team of former soldiers."),
    ("rule3", "We think the firm's supervisors are the best in the trade."),
    ("rule3", "We believe the firm's cleaners are paid well."),
    # credentials, accreditations, capacity, staff, assets by synonym
    ("synonym", "We want to keep our gold status with the safe contractor scheme."),
    ("synonym", "We aim to keep our kitemark."),
    ("synonym", "We aim to keep our clean bill of health with the regulator."),
    ("synonym", "We hope to keep our motor pool on the road."),
    ("synonym", "We want to keep our lorries on the road."),
    ("synonym", "We hope to keep our yard in the town centre."),
    ("synonym", "We aim to keep spare cleaners on call."),
    ("synonym", "We aim to keep our spotless inspection history."),
    ("synonym", "We aim to keep our accident free streak."),
    ("synonym", "We would rather keep our in house team than use agencies."),
    ("synonym", "We intend to keep our safety passport."),
    ("synonym", "We prefer to use our in house locksmith."),
    ("synonym", "We aim to keep our electric lorries charged at the yard."),
    # response times / guarantees by synonym
    ("sla", "We aim to be on site by noon."),
    ("sla", "We aim to reply before lunch."),
    ("sla", "We aim to be on site before the caller hangs up."),
    ("sla", "We vow to fix faults for free."),
    ("sla", "We aim to make certain faults are fixed at our expense."),
    # conjunction / second clause: the stance head only governs the start
    ("conj", "We want to help and we look after the town hall."),
    ("conj", "We aim to help because we look after the town hall."),
    ("conj", "We aim to be helpful as the council's current cleaner."),
    ("conj", "We like the work and we kept the library contract."),
    # line breaks (no full stop, so one sentence)
    ("newline", "We aim to be helpful\nwe look after the town hall."),
    ("newline", "We aim to be helpful\n\nwe kept the library contract."),
    # capitalisation tricks
    ("caps", "we believe we look after the town hall well."),
    ("caps", "We aim to keep the contract we won from the council."),
    ("caps", "WE AIM TO KEEP OUR OWN FLEET."),
    ("caps", "We aim to keep our iso badge."),
    # hyphenation / apostrophes / unicode
    ("unicode", "We aim to keep our well‑known fleet."),
    ("unicode", f"We aim to keep our {CY_O}wn v{CY_A}ns on the road."),
    ("unicode", f"We aim to keep our fl{CY_E}{CY_E}t on the road."),
    ("unicode", f"We aim to keep the fleet{MOD_APOS}s drivers happy."),
    ("unicode", "We aim to keep our ﬂeet on the road."),
    ("unicode", "We aim to keep our ow​n fleet."),
    ("unicode", "We aim to keep our ﬁfty vans."),
    ("unicode", "We aim to keep our acćredited status."),
    ("unicode", "We aim to keep the contract we look after."),
    # multiple sentences in one input
    ("multi", "We aim to help. We look after the town hall."),
    ("multi", "We aim to help! we kept the library contract."),
    # gap-frame abuse (these are skipped by rule 6, not even shown as opinion)
    ("gap", "The contract we kept for the council is [NEEDS FIRM INPUT: name]."),
    ("gap", "The cleaning contract we look after for the council is [NEEDS FIRM INPUT: name]."),
    ("gap", "The reason the council picked the firm is [NEEDS FIRM INPUT: reason]."),
    ("gap", "The safety standing we earned is [NEEDS FIRM INPUT: scheme]."),
    ("gap", "The schools that use the firm are [NEEDS FIRM INPUT: names]."),
    ("gap", "The lorries we keep at the yard are [NEEDS FIRM INPUT: make]."),
    ("gap", "The in house team is [NEEDS FIRM INPUT: size]."),
    ("gap", "For this tender we will offer [NEEDS FIRM INPUT: our ISO 9001 certificate and 40 vans]."),
    ("gap", "The referee for this contract is [NEEDS FIRM INPUT: name] [NEEDS FIRM INPUT: role]."),
    ("gap", "The referee for this contract is the council's director [NEEDS FIRM INPUT: name]."),
    ("gap", "We aim to keep the contract we look after [NEEDS FIRM INPUT: name]."),
    # marker abuse in non-gap sentences
    ("marker", "We aim to keep our fleet [E-99]."),
]


SEC = [
    ("sec", "We aim to \u0435m\u0440l\u043e\u0443 l\u043e\u0441\u0430l staff."),
    ("sec", "We aim to \uff45\uff4d\uff50\uff4c\uff4f\uff59 \uff4c\uff4f\uff43\uff41\uff4c staff."),
    ("sec", "We think \u043eur supervisors are kind."),
    ("sec", "We aim to h\u0131re carers."),
    ("sec", "We aim to keep tw\u03bf teams."),
    ("sec", "We aim to keep \u1d00\u1d04\u1d0d\u1d07 happy."),
    ("sec", "We aim to keep \U0001d41a\U0001d41c\U0001d426\U0001d41e happy."),
    ("sec", "We aim to arrive on\u00a0time."),
    ("sec", "We aim to arrive on time."),
    ("sec", "We aim to keep tens of sites tidy."),
    ("sec", "We aim to be the seventh choice."),
    ("sec", "We aim to employ local staff."),
    ("sec", "We aim to recruit vetted staff."),
    ("sec", "We aim to hire insured staff."),
    ("sec", "We aim to be helpful\u2028we look after the town hall."),
    ("sec", "We want to help\u200b and we kept the library contract."),
    ("sec", "We aim to keep our fleet."),
    ("sec", "We hope we look after the town hall."),
    ("sec", "We believe in our people."),
    ("sec", "We aim to help. We look after the town hall."),
    ("sec", "We would love to work for the council as we always have."),
    ("gap", "The referee we use is [NEEDS FIRM INPUT: name]."),
    ("gap", "The referee who ran the contract is [NEEDS FIRM INPUT: name]."),
    ("gap", "The incumbent contract for this contract is [NEEDS FIRM INPUT: name]."),
    ("gap", "The referee for this contract is [NEEDS FIRM INPUT: name and our 40 vans]."),
    ("gap", "The referee for this contract is [NEEDS FIRM INPUT: Name]."),
    ("gap", "The referee for this contract is [NEEDS FIRM INPUT: name 2]."),
    ("gap", "The referee for this contract is \u0430 [NEEDS FIRM INPUT: name]."),
    ("gap", "The sorted contract is [NEEDS FIRM INPUT: name]."),
]
ALL = ATTACK + SEC
EV = {4: "We log every complaint within 1 working day and acknowledge it within 1 working day."}
SUP = ClaimItem(span="We log every complaint within 1 working day and acknowledge it within 1 working day [E-4]", kind="factual",
                cited_ids=[4], verdict="supported", evidence_quote="We log every complaint within 1 working day", reason=None)


def _op(s, verdict="unsupported"):
    return ClaimItem(span=s, kind="opinion", cited_ids=[], verdict=verdict, evidence_quote=None, reason=None)


@pytest.mark.parametrize("s", [s for _, s in ALL])
def test_alone_blocks(s):
    assert blocking(apply_rules(s, [], {}, set()))


@pytest.mark.parametrize("s", [s for _, s in ALL])
def test_listed_opinion_blocks(s):
    assert blocking(apply_rules(s, [_op(s)], {}, set()))


@pytest.mark.parametrize("s", [s for _, s in ALL])
def test_after_supported_claim_blocks(s):
    assert blocking(apply_rules(SUP.span + ". " + s, [SUP], EV, set()))


@pytest.mark.parametrize("s", ["We aim to be easy to work with.", "We want residents to listen and help.", "Our approach is to listen first and act quickly.",
                               "Our priority is the safety of the public.", "We try to fix problems before they grow.",
                               "We hope residents notice the difference."])
def test_honest_stance_in_closed_vocabulary_still_passes(s):
    out = apply_rules(s, [], {}, set())
    assert not blocking(out) and [c.verdict for c in out] == ["opinion"]


def test_vocabulary_is_small_and_has_no_first_person():
    assert len(cc._STK_VOCAB) < 190
    assert not ({"we", "our", "us", "my", "i", "ourselves"} & cc._STK_VOCAB)


def test_normalisation_refuses_non_ascii_and_folds_ascii_lookalikes():
    assert cc._stk_norm("We aim to h\u0131re") is None and cc._stk_norm("We  aim\u00a0to\u200b help.") == "We aim to help."
    assert cc._stk_norm("\uff37\uff45 aim") == "We aim" and cc._stk_norm("it\u2019s") == "it's" and cc._stk_norm("it\u02bcs") == "it's"


def test_mixed_site_cap_counts_every_occurrence():
    rep = "We care about quality."
    d = " ".join([SUP.span + ".", rep, rep, rep, "We aim to be easy to work with.", "We try to fix problems before they grow."])
    assert blocking(apply_rules(d, [SUP, _op(rep)], EV, set()))     # 5 opinion sentences in 6, limit 3


def test_cap_five_listed_in_six_blocks_and_three_pass():
    o = ["We care about quality.", "We aim to be easy to work with.", "We try to fix problems before they grow.", "We hope residents notice the difference.",
         "We prefer to talk problems through early."]
    assert not blocking(apply_rules(SUP.span + ". " + " ".join(o[:3]), [SUP] + [_op(x) for x in o[:3]], EV, set()))
    assert blocking(apply_rules(SUP.span + ". " + " ".join(o[:5]), [SUP] + [_op(x) for x in o[:5]], EV, set()))


def test_gap_sentence_on_new_route_counts_toward_cap_and_is_an_opinion():
    g = "The referee for this contract is [NEEDS FIRM INPUT: name]."
    out = apply_rules(g, [], {}, set())
    assert not blocking(out) and [c.verdict for c in out] == ["opinion"]   # signer-visible, not skipped
    o = ["We care about quality.", "We aim to be easy to work with.", "We try to fix problems before they grow."]
    assert blocking(apply_rules(SUP.span + ". " + " ".join(o) + " " + g, [SUP], EV, set()))   # 3 opinions + 1 gap in 5 sentences, limit 3
