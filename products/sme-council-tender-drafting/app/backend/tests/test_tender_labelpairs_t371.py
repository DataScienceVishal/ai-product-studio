"""T-371 F1: `labelpairs.unbacked` indexes the evidence's figure keys once, so `_figure_blocked` is linear in text + claim figures
instead of rescanning every evidence text once per claim figure (reviews/T-365-review.md F1: 10.6 s on a 4,000-character claim with
~570 figures against 3 x 64 KB texts). Every example is invented. Offline.

1. Same verdicts: the pre-T-371 per-figure rescan is kept here as a reference and compared with the indexed version on the T-365 twins
   and on seeded random `Label: value` evidence (labels, years, FY ranges, times, ratios, prose repeats, unread texts).
2. Speed: the pathological case from the review finishes well under the old time, and the 16 -> 64 KB evidence ratio stays near linear."""
from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path

from app.tender import labelpairs as lp

TWINS = json.loads((Path(__file__).parent / "t365_twins.json").read_text())


def _old_figure_blocked(span, fm, texts, read_, stem, stop):
    """The pre-T-371 body, verbatim except for the call that hands step 1 off: rescan every text for each claim figure."""
    key = lp._key(fm)
    holders = []
    for t in texts:
        r = next((rr for tt, rr in read_ if tt is t), None)
        starts = r[1] if r else set()
        for m in lp._FIG.finditer(t):
            if lp._key(m) != key:
                continue
            if lp._composite(t, m) or m.start() not in starts:
                return False
    for t, (runs, starts) in read_:
        for run in runs:
            for p in run:
                if p.key == key:
                    holders.append((run, p))
    # the rest (steps 2-3) is shared code: feed it the same holders through the new index shape
    index = (set(), {key: holders})
    return lp._figure_blocked(span, fm, index, stem, stop) if holders else False


def _old_unbacked(span, quote, pool=None, stem=None, stop=None):
    stem = stem or lp._default_stem
    span = lp._CITE.sub(" ", span)[: lp.CAP_SPAN]
    texts = []
    for t in [quote, *(pool or [])]:
        if isinstance(t, str) and t and t not in texts:
            texts.append(t)
    read_ = [(t, lp.read(t)) for t in texts]
    read_ = [(t, r) for t, r in read_ if r]
    if not read_:
        return False
    fy_spans = [(m.start(), m.end()) for m in lp._YEAR.finditer(span) if m.group(2) or m.group(0).upper().startswith("FY")]
    for fm in lp._FIG.finditer(span):
        if lp._composite(span, fm) or any(a <= fm.start() < b for a, b in fy_spans):
            continue
        if _old_figure_blocked(span, fm, texts, read_, stem, stop):
            return True
    return False


def test_twins_same_verdict():
    assert TWINS
    for t in TWINS:
        for quote in (t["passage"], re.sub(r"\s+", " ", t["passage"])):
            assert lp.unbacked(t["claim"], quote, [quote]) == _old_unbacked(t["claim"], quote, [quote]), t["id"]


_LABELS = ["Turnover", "Staff", "Employees", "Vehicles", "Depots", "Graffiti removal", "Fly-tipping removal", "Public liability",
           "Employers liability", "First aid cover", "Apprentices", "Note", "Founded", "Leeds", "York", "Hull"]
_YEARS = ["2019", "2020", "2021", "2022", "2023", "FY2021/22", "2022/23", "2023/24"]


def _val(rng):
    n = rng.choice(["7", "12", "14", "31", "48", "120", "1,200", "3.4", "2009"])
    return rng.choice(["", "£"]) + n + rng.choice(["", "", "%", "m", "k", " hours", " million"])


def _evidence(rng):
    lines = [rng.choice(["Company summary, Brindle Ltd", "Insurance cover", "Response targets", ""])]
    for _ in range(rng.randint(1, 8)):
        lab = rng.choice(_LABELS + _YEARS)
        v = rng.choice([_val(rng), _val(rng), rng.choice(["07:30", "1:8", "10:30"])])
        lines.append(f"{lab}: {v}")
    if rng.random() < 0.3:
        lines.append(f"We also report {_val(rng)} in prose.")
    return "\n".join(lines)


def _claim(rng):
    words = rng.sample(_LABELS + ["we", "have", "our", "was", "in", "employ", "Brindle"], 4)
    parts = [*words, _val(rng)]
    if rng.random() < 0.6:
        parts.append(rng.choice(["in", "for"]) + " " + rng.choice(_YEARS))
    if rng.random() < 0.4:
        parts += ["and", _val(rng), rng.choice(_LABELS)]
    rng.shuffle(parts)
    return " ".join(parts) + "."


def test_random_same_verdict():
    rng = random.Random(371)
    blocked = 0
    for i in range(4000):
        quote = _evidence(rng)
        pool = [quote, _evidence(rng)] if rng.random() < 0.5 else [quote]
        if rng.random() < 0.2:
            pool.append("Prose with no pairs " + _val(rng))      # an unread text: its figures are never pair values
        flat = re.sub(r"\s+", " ", quote) if rng.random() < 0.3 else quote
        claim = _claim(rng)
        new = lp.unbacked(claim, flat, pool)
        assert new == _old_unbacked(claim, flat, pool), (i, claim, flat, pool)
        blocked += new
    assert blocked > 50     # the generator reaches the blocking path, not only the early exits


def _pathological():
    claim = "Staff " + " ".join(str(i) for i in range(1000, 1795)) + "."
    assert len(claim) <= lp.CAP_SPAN     # ~800 distinct claim figures, all read
    return claim


def _evidence_kb(kb: int) -> str:
    out, i = [], 0
    while sum(len(x) + 1 for x in out) < kb * 1024:
        out.append(f"Depot {i} vehicles: {2000 + i % 50}\nDepot {i} staff: {3000 + i % 70}")
        i += 1
    return "\n".join(out)


def test_pathological_claim_is_fast():
    claim = _pathological()
    texts = [_evidence_kb(192) + f"\nx{j}: 1" for j in range(3)]     # three distinct texts under CAP_TEXT, all read
    assert all(lp.read(t) for t in texts)
    t0 = time.perf_counter()
    lp.unbacked(claim, texts[0], texts)
    took = time.perf_counter() - t0
    assert took < 1.5, took     # the pre-T-371 rescan takes several seconds here (see T-371 build note)


def test_evidence_growth_near_linear():
    claim = _pathological()

    def best(kb):
        ev = _evidence_kb(kb)
        out = []
        for _ in range(3):
            t0 = time.perf_counter()
            lp.unbacked(claim, ev, [ev])
            out.append(time.perf_counter() - t0)
        return min(out)

    small, big = best(16), best(64)
    # with small under 10 ms the floor makes this an absolute bound (0.12 s, 4x or more headroom under load), not a ratio; with a larger small it is the
    # ratio (4x the evidence: linear is ~4x, a quadratic term would be ~16x, bound 12x)
    assert big < max(small, 0.01) * 12, (small, big)
