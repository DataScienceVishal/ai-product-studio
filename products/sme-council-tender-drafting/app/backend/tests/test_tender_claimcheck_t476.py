"""T-476: the sign-handling grid at `apply_rules` level, and the known limits of T-305 (S5). Offline, fast.
The grid pins the outcome of every claim-sign x cell-sign pair as it was on main at T-476 (after T-305), so a refactor of the sign
code cannot move a block to an export. It also states the rules the outcomes must obey, so a wrong pin is caught by reading."""
import pytest

from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
QUOTE = "holds ISO 9001 certification"
MINUS_LIKE = "-−–—‒‐﹣－"
READ_AS_SIGN = "-−–—"   # what the claim side reads as a minus sign (`_SIGNED_PRE`)


def _item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def _blocks_a(claim, passage):   # placement A: a second claim cites E-2
    items = [_item(CITED, [1], QUOTE), _item(claim, [2], passage)]
    return bool(cc.blocking(cc.apply_rules(CITED + " " + claim, items, {1: P1, 2: passage}, set())))


def _blocks_b(claim, passage):   # placement B: a single claim cites E-1
    c1 = claim.replace("[E-2]", "[E-1]")
    return bool(cc.blocking(cc.apply_rules(c1, [_item(c1, [1], passage)], {1: passage}, set())))


def _tab(cell, head="Change"):
    return f"| Contract | Ref | Vehicles | {head} |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |"


def _both(claim, table):
    return _blocks_a(claim, table), _blocks_b(claim, table)


CLAIMS = {"none": "Eastvale staffing changed by 30 [E-2].", "+": "Eastvale staffing changed by +30 [E-2].",
          "minus": "Eastvale staffing changed by minus 30 [E-2].", "down": "Eastvale staffing is down 30 [E-2]."}
CLAIMS.update({s: f"Eastvale staffing changed by {s}30 [E-2]." for s in MINUS_LIKE})
CELLS = {"none": "30", "+": "+30", "minus": "minus 30", "trail-": "30-"}
CELLS.update({s: f"{s}30" for s in MINUS_LIKE})

# Pairs (claim sign | cell sign) that export on main at T-476 (both placements). Every other pair blocks.
_EXPORTS = ['+|+', '+|none', '-|-', '-|minus', '-|none', '-|trail-', '-|‐', '-|‒', '-|–', '-|—', '-|−', '-|﹣', '-|－', 'minus|-', 'minus|minus', 'minus|none', 'minus|trail-', 'minus|‐', 'minus|‒', 'minus|–', 'minus|—', 'minus|−', 'minus|﹣', 'minus|－', 'none|none', '‐|none', '‒|none', '–|-', '–|minus', '–|none', '–|trail-', '–|‐', '–|‒', '–|–', '–|—', '–|−', '–|﹣', '–|－', '—|-', '—|minus', '—|none', '—|trail-', '—|‐', '—|‒', '—|–', '—|—', '—|−', '—|﹣', '—|－', '−|-', '−|minus', '−|none', '−|trail-', '−|‐', '−|‒', '−|–', '−|—', '−|−', '−|﹣', '−|－', '﹣|none', '－|none']
EXPORTS = set(_EXPORTS)
GRID = [(c, e) for c in CLAIMS for e in CELLS]


def _class(sign):
    if sign in ("none", "down"):
        return None
    return "+" if sign == "+" else "-"


def _cell_class(sign):
    return None if sign == "none" else _class(sign) if sign != "trail-" else "-"


def test_grid_is_complete():
    assert len(GRID) == 144 and EXPORTS <= {f"{c}|{e}" for c, e in GRID}


@pytest.fixture(scope="module")
def outcomes():
    """Both placements of every grid pair, computed once (about 288 `apply_rules` calls)."""
    return {(c, e): _both(CLAIMS[c], _tab(CELLS[e])) for c, e in GRID}


@pytest.mark.parametrize("csign,esign", GRID)
def test_sign_grid_matches_main(outcomes, csign, esign):
    got = outcomes[(csign, esign)]
    assert got[0] == got[1], "placements A and B must agree"
    assert got[0] == (f"{csign}|{esign}" not in EXPORTS)


@pytest.mark.parametrize("csign,esign", GRID)
def test_sign_grid_rules(outcomes, csign, esign):
    """The rules behind the pins. No invented signed claim exports, and an honest same-sign claim is not newly blocked."""
    exported = not outcomes[(csign, esign)][0]
    cc_cls, cell_cls = _class(csign), _cell_class(esign)
    if cc_cls == "+" and cell_cls == "-":
        assert not exported, "a plus claim is never backed by a minus cell"
    if cc_cls == "-" and csign in READ_AS_SIGN and csign != "minus" and cell_cls == "+":
        assert not exported, "a minus claim is never backed by a plus cell"
    if cc_cls is None and csign == "none" and esign != "none":
        assert not exported, "T-302: an unsigned claim is not backed by a signed cell"
    if cc_cls == "+" and esign == "+":
        assert exported, "honest: +30 against +30"
    if csign in READ_AS_SIGN and esign in READ_AS_SIGN:
        assert exported, "honest: a minus claim against a minus cell of the same class"
    if csign == "none" and esign == "none":
        assert exported, "honest: 30 against 30"


# ---- S5: known limits of T-305 (not regressions: they behave the same on main) ----
def test_known_dash_before_figure_reads_signed():
    """'Eastvale —30 staff' (a dash with a space before and none after) reads as a minus sign, so a '-30' cell backs it. It cannot be
    told from 'Week -6'. A plain '30' cell also backs it; a '+30' cell does not."""
    claim = "Eastvale —30 staff [E-2]."
    assert _both(claim, _tab("-30", "Staff")) == (False, False)
    assert _both(claim, _tab("30", "Staff")) == (False, False)
    assert _both(claim, _tab("+30", "Staff")) == (True, True)


@pytest.mark.xfail(strict=True, reason="T-305 known limit: an honest '30+' claim against a '| 30+ |' cell blocks, as on main; a trailing plus is a signed cell")
def test_known_30_plus_blocks_against_30_plus_cell():
    table = "| Contract | Staff |\n| --- | --- |\n| Eastvale | 30+ |"
    assert _both("Eastvale employs 30+ staff [E-2].", table) == (False, False)


@pytest.mark.xfail(strict=True, reason="T-305 known limit: 'minus 30' against a '-30' cell under a column that is not the claim's blocks, as on main")
def test_known_minus_word_blocks_under_mismatched_column():
    assert _both("Eastvale staffing fell by minus 30 [E-2].", _tab("-30", "Staff")) == (False, False)


# ---- S4 (T-476 review): ref-code claims against every minus-like cell block, as on main ----
# Narrowing the cell minus set in `_bare_cell` to the four claim-side signs moved these (U+2012, U+2010, U+FE63, U+FF0D cells) from
# block to export, because `_counts_ok_in` uses that cell test to mark the figure weak. Main blocks all 264 placements below.
REF_CLAIMS = ["REF-0042 changed by {s}30 [E-2].", "REF-0042 staffing {s}30 [E-2].", "Eastvale REF-0042 changed by {s}30 [E-2]."]
REF_CELLS = [f"{e}30" for e in MINUS_LIKE] + ["30", "+30", "30-"]
REF_GRID = [(c.format(s=s), cell, h) for c in REF_CLAIMS for s in READ_AS_SIGN for cell in REF_CELLS for h in ("Change", "Staff")]


def test_ref_grid_size():
    assert len(REF_GRID) == 264


@pytest.mark.parametrize("claim,cell,head", REF_GRID)
def test_ref_code_claims_block_against_minus_cells(claim, cell, head):
    assert _both(claim, _tab(cell, head)) == (True, True)
