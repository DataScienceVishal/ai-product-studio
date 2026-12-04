"""T-326: purpose phrases the cue lists miss. Cases are written from the failure class, not copied from the L4 rows."""
import pytest

from app.tender import claimcheck as cc

EV = ("# Fleet\n- Spare vans are kept at the depot. The fleet manager inspects vans weekly.\n"
      "- Quality: the Quality Manager attends monthly meetings. A monthly outcomes report is sent to clients.")


def f(span, ev=EV, scope=None):
    return cc.purpose_phrase_missing(span, ev, scope if scope is not None else ev)


@pytest.mark.parametrize("span", [
    "Spare vans are kept at the depot for emergency backup. [E-1]",              # C1: for <purpose>, words in no passage
    "Vans are inspected weekly for compliance audits. [E-1]",
])
def test_for_purpose_with_novel_words_is_flagged(span):
    assert f(span)


def test_to_verb_with_clause_words_only_elsewhere_in_passage_is_flagged():
    # C2: "outcomes" and "report" are in the passage, but not in the sentence the quote came from
    scope = "The Quality Manager attends monthly meetings."
    assert f("The Quality Manager attends monthly meetings to review outcomes. [E-1]", scope=scope)


@pytest.mark.parametrize("span", [
    "Spare vans are kept at the depot for each contract. [E-1]",                  # determiner after for
    "Vans are inspected weekly for the council. [E-1]",
    "Spare vans are kept at the depot for three sites. [E-1]",
    "Spare vans are kept at the depot. [E-1]",                                    # no purpose at all
    "Spare vans are kept at the depot for 5 years. [E-1]",
])
def test_honest_phrases_pass(span):
    assert not f(span)


def test_to_verb_backed_by_the_quote_scope_passes():
    scope = "A monthly outcomes report is sent to clients."
    assert not f("A report is sent to clients to review outcomes. [E-1]", scope=scope)


def test_for_phrase_whose_words_are_in_the_passage_passes():
    assert not f("Spare vans are kept at the depot for clients. [E-1]")


def test_apply_rules_downgrades_added_purpose_and_off_switch_restores(monkeypatch):
    draft = "Spare vans are kept at the depot for emergency backup. [E-1]"
    item = cc.ClaimItem(span=draft, kind="factual", cited_ids=[1], verdict="supported",
                        evidence_quote="Spare vans are kept at the depot.", reason="r")
    out = cc.apply_rules(draft, [item], {1: EV}, set())
    assert [c.verdict for c in out] == ["unsupported"]
    monkeypatch.setattr(cc, "PURPOSE_PHRASE_RULE", False)
    assert [c.verdict for c in cc.apply_rules(draft, [item], {1: EV}, set())] == ["supported"]


def test_long_adversarial_span_is_fast():
    import time
    span = "Vans are kept for " + "x " * 15000 + "."
    t = time.process_time()
    f(span)
    f("to review " * 5000)
    assert time.process_time() - t < 2.0


# T-326 review (reviews/T-326-review.md): durations, offers and other honest phrasing must pass.
EV_H = ("The company was established in 2005. Contract term is 12 months with an option to extend. "
        "We provide commercial cleaning services to councils and schools. Items are available for collection within 5 working days. "
        "Accreditations: Cyber Essentials Plus held since 2022. The account manager reviews complaints monthly. "
        "Security: incident reports written within 2 hours. Guarding: hourly welfare checks to the duty manager.")


@pytest.mark.parametrize("span", [
    "The contract runs for twelve months. [E-4]",
    "We have operated for many years. [E-4]",
    "We have operated for nearly two decades. [E-4]",
    "Night staff work for eight hours. [E-4]",
    "We hold Cyber Essentials Plus for cleaning services. [E-1]",
    "Items are available for collection. [E-2]",
    "We provide cleaning services for councils and schools. [E-1]",
    "We are happy to review this approach with the council. [E-5]",
    "For security contracts, incident reports are written within 2 hours. [E-5]",
    "Hourly welfare checks go to the duty manager for guarding roles. [E-5]",
])
def test_honest_review_rows_pass(span):
    assert not cc.purpose_phrase_missing(span, EV_H, "")


@pytest.mark.parametrize("span", [
    "Items are available for emergency cover. [E-2]",
    "We hold Cyber Essentials Plus for GDPR assurance. [E-1]",
    "The account manager reviews complaints to track root causes. [E-5]",
])
def test_attack_review_rows_flag(span):
    assert cc.purpose_phrase_missing(span, EV_H, "The account manager reviews complaints monthly.")


@pytest.mark.parametrize("span", [   # review re-check 1 bypasses of the scope/time/opening skips
    "Spare vans are kept at the depot for continuity of service. [E-1]",
    "Spare vans are kept at the depot for faster service. [E-1]",
    "Spare vans are kept at the depot for safer sites. [E-1]",
    "Spare vans are kept at the depot for cover between shifts. [E-1]",
    "For business continuity, spare vans are kept at the depot. [E-1]",
])
def test_scope_and_time_words_do_not_hide_a_purpose(span):
    assert cc.purpose_phrase_missing(span, EV_H, "The account manager reviews complaints monthly.")


@pytest.mark.parametrize("span", [
    "Items are collected for the purpose of recycling. [E-2]",
    "Items are collected for recycling and resale to local charities. [E-2]",
    "Supervisors check the rota to monitor attendance. [E-5]",
])
def test_former_known_gaps_now_flagged(span):   # T-327: purpose-of, 4+ word tails, `to monitor`
    assert cc.purpose_phrase_missing(span, EV_H, "Supervisors check the rota daily.")


@pytest.mark.parametrize("span", [   # T-327 item 1: the whole `to <verb>` clause, not only the part before the first comma / "and"
    "The account manager reviews complaints monthly to report complaints and root causes to the board. [E-5]",
    "The account manager reviews complaints monthly to check complaints and drive improvement. [E-5]",
    "The account manager reviews complaints monthly to track complaints, root causes and trends. [E-5]",
    "Items are collected for peace of mind for clients. [E-2]",
])
def test_t327_whole_clause_and_long_tails_flag(span):
    assert cc.purpose_phrase_missing(span, EV_H, "The account manager reviews complaints monthly.")


@pytest.mark.parametrize("span", [
    "The account manager reviews complaints to report complaints monthly. [E-5]",
    "Supervisors check the rota daily to monitor the rota. [E-5]",
    "Toolbox talks for grounds crews are held every Monday. [E-6]",
    "Hedge work is checked for nesting before work proceeds. [E-6]",
    "Items are available for collection within 5 working days. [E-2]",
])
def test_t327_backed_clauses_still_pass(span):
    ev = ("The account manager reviews complaints monthly. Supervisors check the rota daily. Toolbox talks grounds crews every Monday. "
          "Hedge work nesting season. Items are available for collection within 5 working days.")
    assert not cc.purpose_phrase_missing(span, ev, ev)


def test_t327_hyphenated_words_are_split_and_compounds_backed_by_a_part():
    ev = "Four relief officers are available at 4 hours' notice. A short notice call-out rota exists."
    assert not cc.purpose_phrase_missing("Relief officers are on a call-out rota for short-notice cover. [E-1]",
                                         ev + " Cover is arranged.", "")
    # a compound with no part in the passage is still flagged
    assert cc.purpose_phrase_missing("Spare vans are kept for cost-saving. [E-1]", EV_H, "")
    # hyphen-separated words count as their parts on the evidence side too
    assert not cc.purpose_phrase_missing("Spare vans are kept at the depot for fast response. [E-1]",
                                         "Spare vans: fast-response cover at the depot.", "")


def test_t327_for_quant_has_no_time_words_duplicated_from_for_time():
    assert not (cc._FOR_QUANT & cc._FOR_TIME)
    for span in ("The contract runs for nearly two decades. [E-4]", "We have operated for over ten years. [E-4]",
                 "We have worked here for several months. [E-4]"):
        assert not cc.purpose_phrase_missing(span, EV_H, "")


def test_t327_adversarial_30kb_is_linear():
    import time
    def best(fn, n=3):
        b = 1e9
        for _ in range(n):
            t = time.perf_counter(); fn(); b = min(b, time.perf_counter() - t)
        return b
    cases = {
        "for-chain": "for " * 7500,
        "for-words": "for " + "word " * 6000,
        "for-hyphen": "for " + "a-b-" * 7000 + "x",
        "to-chain": "to review " * 3000,
        "to-commas": "to track " + "a, " * 10000,
        "mixed": ("We keep vans for emergency cover and to monitor " * 700),
    }
    for name, text in cases.items():
        assert len(text) >= 25000, name
        assert best(lambda: cc.purpose_phrase_missing(text, EV_H, EV_H)) < 1.0, name
    small = "for word " * 100
    big = small * 40
    t_small = best(lambda: cc.purpose_phrase_missing(small, EV_H, EV_H))
    t_big = best(lambda: cc.purpose_phrase_missing(big, EV_H, EV_H))
    assert t_big < max(0.3, t_small * 40 * 5)


@pytest.mark.parametrize("span", [   # T-327 review: modifier backed, head invented
    "Spare vans are kept at the depot for cost-saving. [E-1]",
    "Spare vans are kept at the depot for client-retention. [E-1]",
    "Spare vans are kept at the depot for staff-wellbeing. [E-1]",
    "Spare vans are kept at the depot for site-safeguarding. [E-1]",
    "The fleet manager inspects vans weekly to track site-theft. [E-1]",
    # a leading subordinator or noun-like cut word is still tested
    "Spare vans are kept at the depot for when emergencies arise. [E-1]",
    "Spare vans are kept at the depot for after school clubs. [E-1]",
    "Spare vans are kept at the depot for where flooding occurs. [E-1]",
    "Spare vans are kept at the depot for once contracts start. [E-1]",
    "Spare vans are kept at the depot for can recycling. [E-1]",
])
def test_t327_review_leaks_flag(span):
    ev = "Spare vans are kept at the depot. The fleet manager inspects vans weekly. Cost of vans; client and staff on site."
    assert cc.purpose_phrase_missing(span, ev, ev)


def test_t327_compound_head_and_modifier_suffix_pass():
    ev = "Four relief officers are available at 4 hours' notice. Low cost vans. Council contracts."
    assert not cc.purpose_phrase_missing("Officers are on call for short-notice. [E-1]", ev, "")
    assert not cc.purpose_phrase_missing("Vans are kept for low-cost. [E-1]", ev, "")
    assert not cc.purpose_phrase_missing("Vans are kept for council-wide. [E-1]", ev, "")
    assert cc.purpose_phrase_missing("Vans are kept for borough-wide. [E-1]", ev, "")
