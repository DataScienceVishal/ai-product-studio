"""T-496 (T-495 review F-1..F-4): scale-like words after a pound figure fail closed whatever the whitespace run (incl. NBSP) or bracket/dash
separator; plurals (blns, tns); honest "£5m bill", "£5m grand total", "£5 Grand Prix", "£5m mi" export; the extra-figure check knows the new
words. All examples are invented. True = exported. `grid_pairs()` / `report()` also run against a main checkout (see T-496-build.md)."""
from __future__ import annotations

import itertools

import pytest

from app.tender import claimcheck as cc


def _sup(claim_fig: str, ev: str, lead: str = "We hold insurance of", tail: str = "") -> bool:
    claim = f"{lead} {claim_fig}{tail} [E-1]."
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=f"{lead} {ev}{tail}.", reason=None)
    out = cc.apply_rules(claim, [c], {1: f"{lead} {ev}{tail}."}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"


# word x spacing x separator x pound-prefix: every one is an INVENTED pair against the bare "£5" (claim carries the word, or evidence does).
WORDS = ["bln", "blns", "bil", "bns", "mrd", "mrds", "grand", "grands", "thou", "lakh", "lakhs", "crore", "crores", "tn", "tns", "b",
         "mil", "mill", "mils", "mln", "mlns", "mn", "mns", "mio", "mios", "mm", "trillion", "bn", "m", "k", "million", "billion", "thousand"]
SPACINGS = ["", " ", "  ", "   ", "\t", " ", "  ", "  ", "\n"]
SEPS = [("", ""), ("(", ")"), ("(", ""), ("[", "]"), ("- ", ""), ("-", ""), ("–", ""), ("— ", ""), (" ( ", " )")]
PREFIXES = ["£", "£ ", "£ "]
# glued with no separator and no space is "£5bn", "£5m", "£5k", "£5million": the honest, read spellings; they are not invented pairs
_READ = {"bn", "m", "k", "million", "billion", "thousand"}


def grid_pairs():
    """(claim_figure, evidence_figure) pairs that must all block."""
    out = []
    for w, sp, (o, c), pre in itertools.product(WORDS, SPACINGS, SEPS, PREFIXES):
        fig = f"{pre}5{sp}{o}{w}{c}"
        if w in _READ and sp == "" and o == "" and c == "":
            continue                                   # "£5bn" glued: read, honest
        if w in _READ and o == "" and sp.strip() == "" and sp != "" and c == "":
            continue                                   # "£5 bn", "£5  m": whitespace-separated read word: read as the scale (honest if evidence agrees)
        out.append((fig, "\u00a35"))
        out.append(("\u00a35", fig))
    return out


def report() -> None:
    pairs = grid_pairs()
    exported = [p for p in pairs if _sup(*p)]
    print(f"grid pairs {len(pairs)}, exported {len(exported)}, blocked {len(pairs) - len(exported)}")
    for p in exported[:15]:
        print("  EXPORTED", repr(p))


def test_grid_every_invented_pair_blocks():
    leaks = [p for p in grid_pairs() if _sup(*p)]
    assert not leaks, f"{len(leaks)} leaked, e.g. {leaks[:10]!r}"


@pytest.mark.parametrize("claim,ev", [("£5  bln", "£5"), ("£5 (bln)", "£5"), ("£5 - bln", "£5"), ("£ 5 bln", "£5"),
                                      ("£5  mil", "£5"), ("£5 blns", "£5"), ("£5 tns", "£5"), ("£5  m", "£5"),
                                      ("£5 (m)", "£5"), ("£5  bln", "£5"), ("£5m  bln", "£5m"), ("£5m (bln)", "£5m")])
def test_review_f2_f3_examples_block_both_ways(claim, ev):
    assert not _sup(claim, ev)
    assert not _sup(ev, claim)


# ---- F-1: after a READ scale word, bill / grand / mi do not make the figure unreadable (the figure is the scaled value)
@pytest.mark.parametrize("fig", ["£5m bill", "£2 million bill", "£5bn bill", "£5k bill", "£5m grand total", "£5,000 grand total".replace("5,000 grand", "5m grand"),
                                 "£5 million grand prize", "£5m mi", "£5m bill-paying", "£5  m bill"])
def test_f1_honest_after_read_scale_exports(fig):
    assert _sup(fig, fig)


@pytest.mark.parametrize("fig,other", [("£5m bill", "£5"), ("£5m bill", "£5bn"), ("£5m grand total", "£5,000"),
                                       ("£5m mi", "£5 million bln"), ("£5m bill", "£5m bln"), ("£5m thou", "£5m"),
                                       ("£5m bln", "£5m"), ("£5m bil", "£5m"), ("£5m mrd", "£5m")])
def test_f1_invented_still_block(fig, other):
    assert not _sup(fig, other)
    assert not _sup(other, fig)


def test_f1_grand_prix_exports():
    assert _sup("£5 Grand Prix", "£5 Grand Prix")


# plain-pound "bill"/"grand"/"mi" stay declared honest blocks (T-495): "£5 bill" could be £5 bill or a bill of £5
@pytest.mark.parametrize("fig", ["£5 bill", "£5 mi", "£5 grand", "£5 grand total", "£5 b/f", "£5 b"])
def test_plain_pound_accepted_blocks_unchanged(fig):
    assert not _sup(fig, fig)


# ---- word boundaries and honest text stay exporting
@pytest.mark.parametrize("fig", ["£5 per hour", "£5m of turnover", "£5 miles", "£5 billing", "£5 bills", "£5 bonds", "£5 grandparents",
                                 "£5 thousand", "£5 million", "£5 bn", "£5  bn", "£5  million", "£5 -per hour", "£5 (per hour)",
                                 "£5 (approx)", "£5 - bonus", "£5 (monthly)", "£5-month", "£5 (milestone)", "£5 - tnt", "£5 (mind)"])
def test_honest_text_exports(fig):
    assert _sup(fig, fig)


def test_whitespace_run_read_scales_agree():
    assert _sup("£5  m", "£5m")
    assert _sup("£5 million", "£5,000,000")
    assert not _sup("£5 \n million", "£5m")      # T-496 C-1: a line break is never a scale gap (fail closed)


# ---- F-4: the extra-figure check knows the new words ("(excess £5 bln)" is a different figure, not a restatement of £5 limit)
@pytest.mark.parametrize("w", ["bln", "blns", "bns", "bil", "grand", "grands", "thou", "mrd", "tn", "lakh", "crore"])
def test_f4_extra_figure_with_new_word_blocks_cover_binding(w):
    txt = f" (excess \u00a35 {w})"
    assert cc._same_fig_other_role(cc._AFTER_WORD_FIG.match(txt), ("\u00a3", "5"), txt) is True
    # and a known read unit keeps its meaning (value differs: not the cited figure)
    assert cc._same_fig_other_role(cc._AFTER_WORD_FIG.match(" (excess \u00a35 million)"), ("\u00a3", "5"), " (excess \u00a35 million)") is False


# ---- re-check 1 (reviewer T-496): C-1 a line break or a capital initial is never a scale; C-2 a scale word behind bill/grand/mi is seen;
# S-1 "(b)" list marker before another figure is not a unit
@pytest.mark.parametrize("ev", ["£5\n\nM. Smith signed", "£5\n\nM&S stores", "£5  M&S stores", "£5 M&S stores", "£5\nM&S stores",
                                "£5 M. Smith signed", "£5  M. Smith signed", "£5\r\n\r\nK. Jones", "£5\n\nk. Jones"])
def test_c1_next_line_or_initial_never_scales_evidence(ev):
    assert not _sup("£5m", ev)
    assert not _sup("£5m", ev, lead="Turnover")


@pytest.mark.parametrize("claim,ev", [("£5m grand k", "£5m"), ("£5m bill bn", "£5m"), ("£5m bill bln", "£5m"), ("£5m grand thousand", "£5m"),
                                      ("£5k grand", "£5,000"), ("£5 thousand grand", "£5,000"), ("£5m bill m", "£5m"), ("£5m mi bn", "£5m"),
                                      ("£5m bill grand k", "£5m"), ("£5m bill (bn)", "£5m")])
def test_c2_scale_behind_bill_grand_mi_blocks_both_ways(claim, ev):
    assert not _sup(claim, ev)
    assert not _sup(ev, claim)
    assert not _sup(claim, claim)


def test_c1_c2_honest_forms_still_export():
    assert _sup("£5m grand total", "£5m grand total")
    assert _sup("£5m bill", "£5,000,000")
    assert not _sup("£5 M. Smith", "£5 M. Smith")   # declared honest block: a spaced capital initial after a figure is unreadable
    assert _sup("£5m.", "£5m.")


@pytest.mark.parametrize("fig", ["Rates are (a) £5,000 (b) £6,000", "Fees: (a) £5,000, (b) £6,000", "(a) £5 (b) £6 (c) £7", "[a] £5 [b] £6"])
def test_s1_list_marker_before_next_figure_exports_identical_text(fig):
    assert cc.apply_rules(fig + " [E-1].", [cc.ClaimItem(span=fig + " [E-1].", kind="factual", cited_ids=[1], verdict="supported", evidence_quote=fig + ".", reason=None)],
                          {1: fig + "."}, set())[0].verdict == "supported"


@pytest.mark.parametrize("fig", ["£5 (b)", "£5 (m) £6", "£5 (k) £6", "£5 (bn) £6"])
def test_s1_real_units_and_trailing_letter_still_block(fig):
    assert not _sup(fig, "£5")


# ---- re-check 1 R1-1: the initial/name refusal applies to a single-letter scale only; a scale word ending a sentence stays read
@pytest.mark.parametrize("fig,ev", [
    ("£5 million", "£5 million. Employers' liability cover is £10 million."),
    ("£10 million", "£10 million. This meets the council requirement."),
    ("£5 million", "£5 million. The firm grew."),
    ("£5 bn", "£5 bn. The firm grew."),
    ("£5 m", "£5 m. The firm grew."),
    ("£5,000", "£5 thousand. Staff grew."),
    ("£5 million", "£5 million & rising."),
    ("£5 billion", "£5 billion. The firm grew."),
    ("£5 mn", "£5 mn. The firm grew."),
])
def test_r1_1_scale_word_ending_sentence_exports(fig, ev):
    assert _sup(fig, ev)
    assert _sup(fig, ev, lead="Turnover was")


@pytest.mark.parametrize("ev", ["£5 M. Smith signed", "£5 M&S stores", "£5 m&s stores", "£5 K. Jones", "£5  M&S stores"])
def test_r1_1_single_letter_initial_still_refused(ev):
    assert not _sup("£5m", ev)
