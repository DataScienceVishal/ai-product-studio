"""T-302: a signed table cell is not the unsigned claim figure (T-293d re-check 8, rows r8 65-66). Offline."""
import pytest

from app.tender import claimcheck as cc

SIGNS = ["-", "−", "–", "—", "+"]


def _bare(claim_fig: str, claim: str, cell_table: str) -> bool:
    m = next(x for x in cc._NUM.finditer(claim) if x.group(0) == claim_fig)
    return cc._bare_cell(m, cell_table)


def _table(cell: str) -> str:
    return f"| Contract | Staff | | Eastvale | {cell} |"


@pytest.mark.parametrize("sg", SIGNS)
@pytest.mark.parametrize("fmt", ["{s}30", "{s} 30", "30{s}", "30 {s}"])
def test_signed_cell_blocks_unsigned_claim(sg, fmt):
    ev = _table(fmt.format(s=sg))
    assert not _bare("30", "Eastvale employs 30 staff", ev)
    assert not cc.figures_supported("Eastvale employs 30 staff [E-1].", "Eastvale", ev, [ev])


@pytest.mark.parametrize("sg", SIGNS)
def test_signed_first_cell_blocks_unsigned_claim(sg):
    assert not _bare("30", "Week 30 activities", f"| {sg}30 | Kick-off |")


def test_plain_cell_still_matches():
    ev = _table("30")
    assert _bare("30", "Eastvale employs 30 staff", ev)
    assert cc.figures_supported("Eastvale employs 30 staff [E-1].", "Eastvale", ev, [ev])


def test_percent_signed_cell_blocks_but_plain_matches():
    assert not _bare("30%", "30% complete", "| Course | Done | | Safe | -30% |")
    assert _bare("30%", "30% complete", "| Course | Done | | Safe | 30% |")


@pytest.mark.parametrize("claim", ["Week -30 activities", "Week −30 activities", "Week –30 activities",
                                   "Week minus 30 activities", "Week (-30) activities"])
def test_signed_claim_still_matches_signed_cell(claim):
    # documented: a claim that itself carries the sign keeps matching a signed cell (as on main)
    m = next(cc._NUM.finditer(claim))
    assert cc._bare_cell(m, "| -30 | Kick-off |")


def test_range_claim_is_not_signed():
    # "12-30" is a range, so the hyphen is not a sign and a signed cell does not back it
    m = list(cc._NUM.finditer("12-30 staff"))[1]
    assert not cc._bare_cell(m, "| Staff | | -30 |")


@pytest.mark.parametrize("cell", ["-30", "−30", "–30", "- 30", "— 30", "+30", "30-"])
def test_signed_cell_in_quote_with_ref_blocks_end_to_end(cell):
    # the r8 65-66 shape: the quote is the whole table, so the figure test sees the digits 30 and ignored the sign
    t = f"| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | {cell} |"
    for claim in ("Eastvale employs 30 staff [E-2].", "Eastvale (REF-0042) employs 30 staff [E-2]."):
        assert not cc.figures_supported(claim, t, t, [t])


def test_plain_cell_whole_table_quote_exports():
    t = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
    assert cc.figures_supported("Eastvale employs 30 staff [E-2].", t, t, [t])


# --- reviewer C1: a spaced dash in prose is punctuation, not a sign ---
_SPACED_CLAIMS = [
    "Eastvale — 30 staff — is our largest site [E-1].",
    "Eastvale employs 12 – 30 staff [E-1].",
    "Eastvale employs 12 - 30 staff [E-1].",
    "Eastvale has a team of - 30 staff [E-1].",
]


@pytest.mark.parametrize("claim", _SPACED_CLAIMS)
@pytest.mark.parametrize("cell", ["-30", "– 30", "−30", "—30", "+30", "30-", "30 –"])
def test_spaced_dash_claim_does_not_match_signed_cell(claim, cell):
    ev = _table(cell)
    assert not cc.figures_supported(claim, "Eastvale", ev, [ev])


@pytest.mark.parametrize("claim", _SPACED_CLAIMS)
def test_spaced_dash_claim_matches_plain_cell(claim):
    ev = "| Contract | Vehicles | Staff | | Eastvale | 12 | 30 |"
    assert cc.figures_supported(claim, "Eastvale", ev, [ev])


@pytest.mark.parametrize("claim", ["Week -30 tasks", "Week −30 tasks", "Week –30 tasks", "Tasks (-30) due", "Week minus 30 tasks"])
def test_touching_sign_claim_still_matches_signed_cell(claim):
    m = next(x for x in cc._NUM.finditer(claim) if x.group(0) == "30")
    assert cc._claim_signed(m)
    assert cc._bare_cell(m, "| -30 | Kick-off |")


@pytest.mark.parametrize("claim", ["Eastvale - 30 staff", "12 - 30 staff", "12-30 staff", "of — 30 staff"])
def test_spaced_or_range_not_signed(claim):
    m = next(x for x in cc._NUM.finditer(claim) if x.group(0) == "30")
    assert not cc._claim_signed(m)
