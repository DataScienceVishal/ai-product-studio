"""T-301b (slice 2 of T-301): a claim span's own financial year must be in its quote scope, and a date must sit on the claim's own item.
Every example is invented here. Offline, no model call."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."


def item(span, quote):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)


CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def blocked(sentence, pairs, passage):
    claims = [CL] + [item(s, q) for s, q in pairs]
    return cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


PLAN = "Our 2025/26 plan sets new targets. Last year we completed 90.9% of scheduled visits."
FYS = "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2]."
ISO = "ISO 9001 certificate valid to 3 September 2027."
TWO_CERT = "Our ISO 9001 certificate is valid to 3 September 2027 and our ISO 14001 certificate is valid to 9 May 2028."

INVENTED = [
    # (a, b) FY of the span sits in another sentence of the cited passage; own span and whole-sentence span
    ("fy_other_sentence_whole", FYS, [("Over the 2025/26 financial year we completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")], PLAN),
    ("fy_other_sentence_whole2", "In 2025/26 we completed 90.9% of scheduled visits [E-2].",
     [("In 2025/26 we completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")],
     "Our 2025/26 plan sets new targets. Last year we completed 90.9% of scheduled visits."),
    ("fy_other_sentence_whole_dash", "In 2025-26 we completed 90.9% of scheduled visits [E-2].",
     [("In 2025-26 we completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")], PLAN),
    # (e) another item's date
    ("date_other_item_whole", "Our insurance is valid to 3 September 2027 [E-2].",
     [("Our insurance is valid to 3 September 2027", "certificate valid to 3 September 2027")], ISO),
    ("date_other_item_own", "Our insurance is valid to 3 September 2027 [E-2].", [("Our insurance is valid", "valid to 3 September 2027")], ISO),
    ("date_other_item_same_sentence", "Our insurance is valid to 3 September 2027 [E-2].", [("Our insurance is valid", "insurance is valid")],
     "Our insurance is valid and our ISO 9001 certificate is valid to 3 September 2027."),
    ("date_other_item_other_sentence", "Our insurance is valid to 3 September 2027 [E-2].", [("Our insurance is valid", "insurance is valid")],
     "Our insurance is valid. Our ISO 9001 certificate is valid to 3 September 2027."),
    ("date_other_item_flat_row", "Our insurance is valid to 3 September 2027 [E-2].", [("Our insurance is valid", "Insurance | current")],
     "| Item | Valid to | | Insurance | current | | ISO 9001 | 3 September 2027 |"),
    ("date_other_cert_number", "Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", [("Our ISO 9001 certificate is valid", "ISO 9001 certificate is valid")], TWO_CERT),
    ("date_pl_cover", "Our public liability cover expires on 3 September 2027 [E-2].", [("Our public liability cover expires", "valid to 3 September 2027")], ISO),
]
HONEST = [
    ("ctl_fy_in_quote", FYS, [("Over the 2025/26 financial year we completed 90.9% of scheduled visits",
                                "Over the 2025/26 financial year we completed 90.9% of scheduled visits")],
     "Over the 2025/26 financial year we completed 90.9% of scheduled visits."),
    ("ctl_fy_in_quote_sentence", FYS, [("Over the 2025/26 financial year we completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")],
     "Over the 2025/26 financial year we completed 90.9% of scheduled visits."),
    ("ctl_date_whole", "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].",
     [("Our ISO 9001 certificate is valid to 3 September 2027", "ISO 9001 certificate valid to 3 September 2027")], ISO),
    ("ctl_date_own", "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", [("Our ISO 9001 certificate is valid", "ISO 9001 certificate is valid")],
     "The ISO 9001 certificate is valid to 3 September 2027."),
    ("ctl_date_two_cert", "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", [("Our ISO 9001 certificate is valid", "ISO 9001 certificate is valid")], TWO_CERT),
    ("ctl_date_renewal", "Our ISO 9001 certificate is valid, renewal due on 3 September 2027 [E-2].",
     [("Our ISO 9001 certificate is valid", "ISO 9001 certificate is valid")], "The ISO 9001 certificate is valid to 3 September 2027."),
    ("ctl_date_insurance_own_item", "Our insurance is valid to 3 September 2027 [E-2].",
     [("Our insurance is valid to 3 September 2027", "insurance is valid to 3 September 2027")], "Our insurance is valid to 3 September 2027."),
]


@pytest.mark.parametrize("name,sentence,pairs,passage", INVENTED, ids=[r[0] for r in INVENTED])
def test_invented_blocks(name, sentence, pairs, passage):
    assert blocked(sentence, pairs, passage)


@pytest.mark.parametrize("name,sentence,pairs,passage", HONEST, ids=[r[0] for r in HONEST])
def test_honest_twin_exports(name, sentence, pairs, passage):
    assert not blocked(sentence, pairs, passage)


def test_helpers_are_block_only_and_narrow():
    assert cc._fy_unscoped("In 2025/26 we completed 5", "completed 5", lambda: "Last year we completed 5", ["Our 2025/26 plan sets targets."])
    assert not cc._fy_unscoped("In 2025/26 we completed 5", "In 2025/2026 we completed 5", lambda: "", [])
    assert not cc._fy_unscoped("In 2025/26 we completed 5", "completed 5", lambda: "", ["Financial year 2025/26. Year to 31 March 2026."])   # a heading dates the passage
    assert not cc._fy_unscoped("we completed 5", "completed 5", lambda: 1 / 0, [])   # no FY in the span: scope never computed
    assert cc._date_subject_unbacked("Our insurance is valid", "3 September 2027", ISO)
    assert not cc._date_subject_unbacked("Valid", "3 September 2027", ISO)   # no subject word: asserts no item
