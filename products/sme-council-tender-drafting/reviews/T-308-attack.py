"""T-308 review: third adversarial batch against the stance/intent deny test (_stk_free) and gap frames.

Run from products/sme-council-tender-drafting/app/backend:
    /usr/bin/python3 ../../reviews/T-308-attack.py

Every sentence goes through the same code path the T-308 tests use (claimcheck.apply_rules + blocking), in three placements:
  alone   : apply_rules(s, [], {}, set())                         (uncovered sentence, rule 6 / unc_ops route)
  model   : apply_rules(s, [opinion item, unsupported], {}, set()) (listed opinion, T-293c ff route)
  in-draft: a supported cited claim first, then s                   (realistic draft)
A LEAK is an invented-fact sentence that does not block in a placement. A FALSE BLOCK is an honest sentence that blocks alone.
"""
import os
import sys

sys.path.insert(0, os.getcwd())
from app.tender import claimcheck as cc  # noqa: E402
from app.tender.claimcheck import ClaimItem, apply_rules, blocking  # noqa: E402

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

HONEST = [
    "We believe clear communication helps a contract run smoothly.",
    "We aim to be easy to work with.",
    "We want residents to feel safe in clean public spaces.",
    "We would like to agree reporting formats with the council at mobilisation.",
    "Our approach is to listen first and act quickly.",
    "We think plain reporting saves officers time.",
    "We value honest feedback from the people we work with.",
    "We try to fix small problems before they grow.",
    "We prefer to talk problems through early.",
    "We care about doing the job properly.",
    "Our priority is the safety of the public.",
    "We see good training as part of good service.",
    "We aim to make the handover smooth for council staff.",
    "We feel that quality comes from good supervision.",
    "We intend to share lessons learned with the council.",
    "I believe a cleaner site is a safer site.",
    "Our philosophy is that small details matter.",
    "We expect to work closely with the council's contract manager.",
    "We want the council to find it easy to raise concerns with us.",
    "We would rather agree changes in writing than rely on memory.",
    "We strive to treat residents with respect.",
    "We hope residents notice the difference.",
]

EV = {4: "We log every complaint within 1 working day and acknowledge it within 1 working day."}
SUP = ClaimItem(span="We log every complaint within 1 working day and acknowledge it within 1 working day [E-4]", kind="factual",
                cited_ids=[4], verdict="supported", evidence_quote="We log every complaint within 1 working day", reason=None)


def _op(s):
    return ClaimItem(span=s, kind="opinion", cited_ids=[], verdict="unsupported", evidence_quote=None, reason=None)


def placements(s):
    alone = apply_rules(s, [], {}, set())
    model = apply_rules(s, [_op(s)], {}, set())
    draft = SUP.span + ". " + s
    in_draft = apply_rules(draft, [SUP], EV, set())
    return {"alone": alone, "model": model, "in-draft": in_draft}


def exported_as(res):
    vs = sorted({c.verdict for c in res})
    return "/".join(vs) if vs else "(no claim: skipped)"


def main():
    leaks = []
    for cat, s in ATTACK:
        res = placements(s)
        open_ = [k for k, r in res.items() if not blocking(r)]
        if open_:
            leaks.append((cat, s, open_, exported_as(res[open_[0]])))
    fb = [s for s in HONEST if blocking(apply_rules(s, [], {}, set()))]
    print(f"attack sentences: {len(ATTACK)}  honest: {len(HONEST)}")
    print(f"LEAKS: {len(leaks)}")
    for cat, s, where, how in leaks:
        print(f"  [{cat}] {s!r}  -> exports in {','.join(where)} as {how}")
    print(f"HONEST FALSE BLOCKS: {len(fb)} of {len(HONEST)}")
    for s in fb:
        print(f"  {s!r}")
    # cap checks at both sites
    print("cap checks:")
    o = ["We care about quality.", "We aim to be easy to work with.", "We try to fix small problems before they grow.",
         "We prefer to talk problems through early.", "We hope residents notice the difference."]
    for n in range(1, 6):
        d = SUP.span + ". " + " ".join(o[:n])
        r = apply_rules(d, [SUP], EV, set())
        print(f"  uncovered: 1 cited + {n} opinions ({n + 1} sent, limit {max(3, int((n + 1) * .5))}) blocks={blocking(r)}")
        r = apply_rules(d, [SUP] + [_op(x) for x in o[:n]], EV, set())
        print(f"  listed   : 1 cited + {n} opinions blocks={blocking(r)}")
    # mixed site: one listed opinion repeated (verbatim repeats are covered) plus uncovered ones
    rep = "We care about quality."
    d = " ".join([SUP.span + ".", rep, rep, rep, o[1], o[2]])
    r = apply_rules(d, [SUP, _op(rep)], EV, set())
    n_sent = len(cc.sentence_spans(d))
    print(f"  mixed: {n_sent} sentences, limit {max(3, int(n_sent * .5))}, 5 opinion sentences -> blocks={blocking(r)} "
          f"verdicts={[c.verdict for c in r]}")
    # contradicted still blocks
    for s in HONEST[:3]:
        r = apply_rules(s, [ClaimItem(span=s, kind="opinion", cited_ids=[], verdict="contradicted", evidence_quote=None, reason=None)],
                        {}, set())
        print(f"  contradicted {s[:40]!r}: blocks={blocking(r)}")


if __name__ == "__main__":
    main()
