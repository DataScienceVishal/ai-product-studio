"""T-330: T-327 review follow-ups for `purpose_phrase_missing` (modifier side of compounds, purpose-of determiners, lists, conjunction tails)."""
import pytest

from app.tender import claimcheck as cc

EV = ("Spare vans are kept at the depot. Cover is arranged and checks are made weekly. Support, cleaning, reviews, staff and training "
      "are described. Four officers are available at short notice. Low cost vans. Council contracts. Resale of old stock. "
      "Recycling targets are set. Site supervisor reviews complaints. Fire alarm tests.")


def f(span, ev=EV):
    return cc.purpose_phrase_missing(span, ev, ev)


# ---- 1. modifier side: the 8 misses of the T-327 re-check, plus the two vacuous-suffix ones are left alone
@pytest.mark.parametrize("span", [
    "Vans are kept at the depot for VIP-cover. [E-1]",
    "Vans are kept at the depot for emergency-cover. [E-1]",
    "Vans are kept at the depot for fraud-checks. [E-1]",
    "Vans are kept at the depot for counter-terrorism-support. [E-1]",
    "Vans are kept at the depot for infection-control-cleaning. [E-1]",
    "Vans are kept at the depot for ombudsman-reviews. [E-1]",
    "Vans are kept at the depot for anti-bribery-training. [E-1]",
    "Site supervisor reviews complaints to monitor overtime-staff. [E-1]",
])
def test_invented_modifier_before_backed_head_flags(span):
    assert f(span)


@pytest.mark.parametrize("span", [
    "Officers are on call for short-notice. [E-1]",
    "Vans are kept for low-cost. [E-1]",
    "Vans are kept for council-wide. [E-1]",
    "Vans are kept for multi-site cover. [E-1]",
    "Vans are kept for fast-cover. [E-1]",
    "Vans are kept for part-cleaning. [E-1]",
    "Vans are kept for site-support. [E-1]",           # every part backed
])
def test_free_modifiers_and_fully_backed_compounds_pass(span):
    assert not f(span)


# ---- 2. determiners after `purpose(s) of`
@pytest.mark.parametrize("span", [
    "Vans are kept at the depot for the purpose of the council fleet logistics. [E-1]",
    "Vans are kept at the depot for the purposes of an emergency rota. [E-1]",
    "Vans are kept at the depot for the purpose of the council recycling vouchers. [E-1]",
])
def test_purpose_of_with_determiner_is_tested_against_the_noun(span):
    assert f(span)


def test_purpose_of_with_determiner_backed_passes():
    assert not f("Vans are kept at the depot for the purpose of the council recycling targets. [E-1]")
    assert not f("Vans are kept at the depot for the purpose of resale. [E-1]")


# ---- 3. lists
def test_list_items_are_all_tested():
    ev = "Spare vans are kept at the depot. Resale of stock is allowed. Staff attend."
    assert f("Vans are kept at the depot for resale, reuse and repair. [E-1]", ev)
    assert f("Vans are kept at the depot for resale, reuse or repair. [E-1]", ev)
    assert f("Vans are kept at the depot for resale, and reuse. [E-1]", ev)
    assert f("Vans are kept at the depot for resale and repair. [E-1]", ev)   # no comma: already one tail


def test_backed_list_and_clause_after_comma_pass():
    ev = "Vans are kept at the depot. Resale, reuse and repair are covered. Staff attend."
    assert not f("Vans are kept at the depot for resale, reuse and repair. [E-1]", ev)
    # a determiner or a verb after the comma starts a new clause, not a list item
    assert not f("Vans are kept at the depot for resale, and the manager signs off every Monday. [E-1]", ev)
    assert not f("Vans are kept for resale, and staff are vetted. [E-1]", ev)


# ---- 4. `for if/whenever ...`
@pytest.mark.parametrize("span", [
    "Vans are kept at the depot for if. [E-1]",
    "Vans are kept at the depot for whenever. [E-1]",
    "Vans are kept at the depot for whenever, staff attend. [E-1]",
])
def test_bare_conjunction_is_not_a_purpose_noun(span):
    assert not f(span)


def test_conjunction_then_unbacked_words_still_flag_and_backed_pass():
    assert f("Vans are kept at the depot for if floods hit. [E-1]")
    assert not f("Vans are kept at the depot for whenever cover is arranged. [E-1]")
    assert f("Vans are kept at the depot for when emergencies arise. [E-1]")


# ---- honest drafts must not start over-blocking
@pytest.mark.parametrize("span", [
    "Vans are kept at the depot for twelve months. [E-1]",
    "Vans are kept at the depot for many years. [E-1]",
    "Cover is arranged for council contracts. [E-1]",
    "Cover is arranged for short notice. [E-1]",
    "For example, vans are kept. [E-1]",
    "Checks are made weekly for staff, cleaning and training. [E-1]",
])
def test_honest_phrases_still_pass(span):
    assert not f(span)


def test_adversarial_list_and_compound_input_is_linear():
    import time
    n = 6000
    for span in ("for a, " * n, "for a-b-c-d " * n, "for a, b and " * n, "for the purpose of the " * n):
        t = time.process_time()
        f(span)
        assert time.process_time() - t < 3


# ---- review C1: list matcher must be linear on inputs that do not open with determiners
def test_review_c1_crafted_list_inputs_are_fast():
    import time
    ev = "Spare vans are kept at the depot. Cover is arranged weekly."
    n = 30000 // 11
    for span in ("for cover, " * n, "for cover , " * n, "for cover, " * n + " and z.", "for cover, " * n + " and z"):
        t = time.process_time()
        cc.purpose_phrase_missing(span, ev, ev)
        assert time.process_time() - t < 0.5


# ---- review C2: generic head noun after a backed modifier in a list item
def test_review_c2_generic_list_noun_after_backed_modifier_passes():
    ev = "Responsibilities: Payroll, right-to-work, TUPE administration, insurance."
    assert not f("The manager is responsible for payroll, right-to-work checks and TUPE administration. [E-1]", ev)
    assert f("The manager is responsible for payroll, pension advice and TUPE administration. [E-1]", ev)
    assert f("The manager is responsible for payroll, VIP checks and TUPE administration. [E-1]", ev)
