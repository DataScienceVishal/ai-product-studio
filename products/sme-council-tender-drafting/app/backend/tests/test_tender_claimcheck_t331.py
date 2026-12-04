"""T-331: T-330 review follow-ups for `purpose_phrase_missing` (list end, scope word + generic noun, short verb clause after `and`)."""
import time

import pytest

from app.tender import claimcheck as cc

RUV = "Old stock is sent to resale. Reuse schemes run at the depot. Repair of vans is done in house."
E32 = "Responsibilities: Payroll, right-to-work, TUPE administration, insurance."
CLAUSE_EV = "Old stock is sent to resale."


def f(span, ev):
    return cc.purpose_phrase_missing(span, ev, ev)


# ---- 1. list end: a comma after the list, or a cite before `as needed`, must not drop the list
@pytest.mark.parametrize("span", [
    "Stock is held for resale, emergency fleet cover and repair. [E-1]",
    "Stock is held for resale, VIP cover and repair, as set out in our policy. [E-1]",
    "Stock is held for resale, VIP cover and repair [E-1] as needed.",
    "Stock is held for resale, VIP cover and repair, which we review. [E-1]",
    "Stock is held for resale, reuse and emergency fleet cover, while stocks last. [E-1]",
    "Stock is held for resale and VIP fleet cover. [E-1]",
])
def test_list_leaks_now_flag(span):
    assert f(span, RUV)


@pytest.mark.parametrize("span", [
    "Stock is held for resale, reuse and repair, as set out in our policy. [E-1]",
    "Stock is held for resale, reuse and repair [E-1] as needed.",
    "Stock is held for resale, reuse and repair. [E-1]",
    "Stock is held for resale, reuse or repair, which we review. [E-1]",
])
def test_honest_lists_pass(span):
    assert not f(span, RUV)


# ---- 2. scope word before a generic noun does not hide the item
@pytest.mark.parametrize("item", ["site management", "contract management", "staff support", "client support", "service management"])
def test_scope_word_plus_generic_noun_flags(item):
    assert f(f"The manager is responsible for payroll, {item} and TUPE administration. [E-1]", E32)


@pytest.mark.parametrize("item", ["right-to-work checks", "TUPE administration", "insurance"])
def test_backed_word_plus_generic_noun_passes(item):
    assert not f(f"The manager is responsible for payroll, {item} and TUPE administration. [E-1]", E32)


@pytest.mark.parametrize("item", ["VIP checks", "pension advice", "fraud checks", "pension work"])
def test_invented_modifier_still_flags(item):
    assert f(f"The manager is responsible for payroll, {item} and TUPE administration. [E-1]", E32)


# ---- 3. short verb clause after and/or is not a list item
@pytest.mark.parametrize("span", [
    "Stock is held for resale, or we hire locally. [E-1]",
    "Stock is held for resale, so staff attend. [E-1]",
    "Stock is held for resale and crews collect weekly. [E-1]",
    "Stock is held for resale, and we collect weekly. [E-1]",
    "Stock is held for resale and they are trained. [E-1]",
    "Stock is held for resale and staff are trained. [E-1]",
])
def test_verb_clause_after_and_is_not_an_item(span):
    assert not f(span, CLAUSE_EV)


# no safe generic rule: "staff attend" (noun + bare verb) has the same shape as "staff rotation"; a scope word plus any
# other word cannot be told from a noun phrase without a verb lexicon, and exempting it would let invented items through
@pytest.mark.xfail(strict=True, reason="noun + bare verb is indistinguishable from a noun phrase without POS tagging")
@pytest.mark.parametrize("span", ["Stock is held for resale and staff attend. [E-1]", "Stock is held for resale, and staff attend. [E-1]"])
def test_noun_plus_bare_verb_after_and_xfail(span):
    assert not f(span, CLAUSE_EV)


# ---- T-330 review probe table rows (outcomes kept)
@pytest.mark.parametrize("span,ev,expect", [
    ("for resale, VIP cover and repair.", RUV, True),
    ("responsible for payroll, pension advice and TUPE administration. [E-32]", E32, True),
    ("responsible for pensions, payroll and TUPE administration.", E32, True),
    ("responsible for payroll, right-to-work and TUPE administration.", E32, False),
    ("responsible for payroll, right-to-work checks and TUPE administration.", E32, False),
    ("for resale and VIP fleet cover.", RUV, True),
    ("Staff are vetted for high-security sites.", "Vetting covers security sites.", False),
    ("for resale, and staff attend.", "Old stock is sent to resale. Staff attend.", False),
    ("for resale, so staff attend.", CLAUSE_EV, False),
    ("for resale, or we hire locally.", CLAUSE_EV, False),
])
def test_review_probe_table(span, ev, expect):
    assert bool(f(span, ev)) is expect


# ---- linear time on crafted 30 KB inputs
def _crafted():
    n = 30000
    return [
        "for cover, " * (n // 11),
        "for cover , " * (n // 12),
        "for cover, " * (n // 11) + " and z.",
        "for cover, vans and z, " * (n // 23),
        "for cover, vans, as " * (n // 20),
        "for cover, as " * (n // 14),
        "for cover, vans and z, as " * (n // 26),
        "for cover vans x, cover vans y and z w v, " * (n // 42),
        "for cover vans x, cover vans y and z w v [E-1] as needed. " * (n // 58),
        "for cover and we, " * (n // 18),
        "for cover and crews collect weekly " * (n // 35),
    ]


def test_t331_crafted_list_inputs_are_linear():
    ev = "Spare vans are kept at the depot. Cover is arranged weekly."
    for span in _crafted():
        t = time.process_time()
        cc.purpose_phrase_missing(span, ev, ev)
        assert time.process_time() - t < 0.5, span[:30]
