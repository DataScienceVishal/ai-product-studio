"""T-305: sign polarity (F2), exotic signed cells (F3) and sloppy-range signs (F1) in the claim checker. Offline.
Every block case here EXPORTED on main before T-305; the honest cases passed before and must still pass."""
import pytest

from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"
MINUS = ["-", "−", "–", "—", "‒", "‐", "﹣", "－"]


def _item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def _blocks_a(claim, passage):
    items = [_item(CITED, [1], QUOTE), _item(claim, [2], passage)]
    return bool(cc.blocking(cc.apply_rules(CITED + " " + claim, items, {1: P1, 2: passage}, set())))


def _blocks_b(claim, passage):
    c1 = claim.replace("[E-2]", "[E-1]")
    return bool(cc.blocking(cc.apply_rules(c1, [_item(c1, [1], passage)], {1: passage}, set())))


def _tab(cell, head="Staff"):
    return f"| Contract | Ref | Vehicles | {head} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |"


def _both(claim, table):
    return _blocks_a(claim, table), _blocks_b(claim, table)


# ---- F2: polarity ----
@pytest.mark.parametrize("sg", MINUS)
def test_f2_plus_claim_not_backed_by_minus_cell(sg):
    for cell in (f"{sg}30", f"{sg} 30", "30-"):
        assert _both("Eastvale staffing changed by +30 [E-2].", _tab(cell, "Change")) == (True, True)


@pytest.mark.parametrize("sg", MINUS + ["minus"])
def test_f2_minus_claim_not_backed_by_plus_cell(sg):
    claim = "Eastvale staffing changed by minus 30 [E-2]." if sg == "minus" else f"Eastvale staffing changed by {sg}30 [E-2]."
    for cell in ("+30", "+ 30", "30+", "30 +"):
        assert _both(claim, _tab(cell, "Change")) == (True, True)


@pytest.mark.parametrize("claim,cell", [
    ("Eastvale staffing changed by -30 [E-2].", "-30"),
    ("Eastvale staffing changed by +30 [E-2].", "+30"),
    ("Eastvale staffing changed by −30 [E-2].", "-30"),      # minus-like signs are one class
    ("Eastvale staffing changed by -30 [E-2].", "– 30"),
    ("Eastvale staffing changed by minus 30 [E-2].", "-30"),
    ("Eastvale employs 30 staff [E-2].", "30"),
    ("Eastvale employs 12-30 staff [E-2].", "12-30"),
])
def test_f2_honest_cases_still_pass(claim, cell):
    assert _both(claim, _tab(cell, "Change" if "changed" in claim else "Staff")) == (False, False)


def test_f2_sign_classes():
    def cls(text, fig="30"):
        return cc._claim_sign_class(next(m for m in cc._NUM.finditer(text) if m.group(2) == fig))
    assert cls("changed by -30") == "-" and cls("changed by −30") == "-" and cls("changed by +30") == "+"
    assert cls("changed by minus 30") == "-" and cls("employs 30") is None and cls("12-30", "30") is None


# ---- F3: exotic signed cells vs unsigned claim figures ----
@pytest.mark.parametrize("cell", ["±30", "± 30", "(30)", "( 30 )", "-£30", "£-30", "£ -30", "−£30", "£−30", "(-30)", "(£30)"])
@pytest.mark.parametrize("claim,head", [
    ("Eastvale employs 30 staff [E-2].", "Staff"),
    ("Eastvale costs £30 per visit [E-2].", "Cost"),
])
def test_f3_exotic_signed_cell_does_not_back_unsigned_claim(cell, claim, head):
    assert _both(claim, _tab(cell, head)) == (True, True)


@pytest.mark.parametrize("claim,cell,head", [
    ("Eastvale costs £30 per visit [E-2].", "£30", "Cost"),
    ("Eastvale employs 30 staff [E-2].", "30", "Staff"),
])
def test_f3_plain_cells_still_pass(claim, cell, head):
    assert _both(claim, _tab(cell, head)) == (False, False)


@pytest.mark.parametrize("cell,cls", [
    ("-30", "-"), ("+30", "+"), ("30-", "-"), ("±30", "x"), ("(30)", "x"), ("-£30", "-"), ("£-30", "-"), ("30", None), ("£30", None),
    ("12-30", None), ("minus 30", "-"),
])
def test_f3_cell_class(cell, cls):
    text = f"| Item | Val |\n| --- | --- |\n| A | {cell} |"
    ms = [m for m in cc._NUM.finditer(text) if m.group(2) == "30"]
    assert len(ms) == 1
    assert cc._signed_cell_class(text, ms[0]) == cls


# ---- F1: a sign after a number and a space is a sloppy range, not the figure's sign ----
@pytest.mark.parametrize("sg", ["-", "–", "−"])
def test_f1_sloppy_range_does_not_match_minus_cell(sg):
    for claim in (f"Eastvale employs 12 {sg}30 staff [E-2].", f"12 {sg}30 staff at Eastvale [E-2]."):
        assert _both(claim, _tab("-30")) == (True, True)


def test_f1_signed_claims_unchanged():
    def signed(text):
        return cc._claim_signed(next(m for m in cc._NUM.finditer(text) if m.group(2) in ("6", "30")))
    assert signed("Week -6 is kick-off") and signed("fell by (-30)") and signed("changed by -30") and signed("minus 30")
    assert not signed("employs 12 -30 staff") and not signed("employs 12 –30 staff") and not signed("12-30")


def test_signed_cells_only_signed_claim_vs_other_class():
    assert cc._signed_cells_only("staffing rose by +30", "| Contract | Change |\n| --- | --- |\n| Eastvale | -30 |")
    assert not cc._signed_cells_only("staffing fell by -30", "| Contract | Change |\n| --- | --- |\n| Eastvale | -30 |")
    assert not cc._signed_cells_only("staffing fell by -30", "The temperature fell to -30 degrees.")


# ---- review C1: every same-figure candidate dropped by sign class must block, not skip (an FY span hid the plain 30 from `_signed_cells_only`) ----
@pytest.mark.parametrize("extra", ["In FY29/30 the total was 12.", "FY2029/30 budget.", "The year 2029/30 closed.", "2029-30 accounts."])
@pytest.mark.parametrize("claim,cell", [
    ("Eastvale employs £-30 staff [E-2].", "minus 30"),
    ("Eastvale employs £-30 staff [E-2].", "Minus 30"),
    ("Eastvale employs £-30 staff [E-2].", "minus 30"),
    ("Week £-30 is Eastvale kick-off [E-2].", "Minus   30"),
    ("(-30) staff work at Eastvale [E-2].", "( Minus   30 )"),
    ("Eastvale employs 30 staff [E-2].", "(30)"),
    ("Eastvale employs 30 staff [E-2].", "±30"),
    ("Eastvale employs +30 staff [E-2].", "-30"),
    ("Eastvale employs -30 staff [E-2].", "+30"),
    ("Eastvale employs 30 staff [E-2].", "−30"),
])
def test_c1_all_candidates_dropped_by_sign_class_block(claim, cell, extra):
    assert _both(claim, _tab(cell) + "\n" + extra) == (True, True)
