"""T-244: offline replay of the figure fallback with REAL-shaped quotes (no model call, no spend).

The recorded E2/E4 claims rarely reach the row/sentence figure fallback, because the model's quote usually holds the figure.
This replay forces it: for every claim of the L3 E2 and E4 results that cites a library passage and holds a figure, the quote
is the longest figure-free run of at least 2 words from the table row or sentence that best overlaps the claim (what a model
quote that names the row but not the figure looks like). It counts the claims that reach the fallback and flags them with
(a) the pre-T-244 rule (any figure of the same row or sentence) and (b) the current rule.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_fallback [--show]
"""
from __future__ import annotations

import argparse
import re

from app.tender import cite, claimcheck as cc
from eval import replay_checker as rc

L3 = rc.ROOT / "eval" / "results" / "L3"
rc.RESULTS = L3


def figure_free_quote(span: str, passages: list[str]) -> tuple[str, str] | None:
    claim = set(cc._content_stems(cc.strip_marks(span)))
    best = None
    for p in passages:
        for u in cc._units(p):
            n = len(claim & {cc._stem(w) for w in cc.match_tokens(u)})
            if n and (best is None or n > best[0]):
                best = (n, u)
    if not best:
        return None
    runs = [r.strip(" |:;,") for r in re.split(r"[\d|][\d,./%£| ]*", best[1])]
    runs = [r for r in runs if len(r.split()) >= 2]
    return (max(runs, key=len), best[1]) if runs else None


def claims() -> list[tuple[str, list[str]]]:
    p = rc.load_passages()
    out = []
    for name in ("E2.jsonl", "E4.jsonl"):
        for r in rc.rows(name):
            res = r["result"]
            for c in res["claims"]:
                ids = [i for i in c.get("cited_ids", []) if i in p]
                if c["verdict"] != "unchecked" and ids and cc.fact_tokens(c["span"])[0]:
                    out.append((c["span"], [p[i] for i in ids]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    reach = old_flag = new_flag = 0
    shown = []
    for span, ps in claims():
        fq = figure_free_quote(span, ps)
        if not fq or not cc.quote_in_any(fq[0], ps) or cc.figures_in(span, fq[0]) or cc._conflicts(span, fq[0]):
            continue
        scope = cc.quote_scope(fq[0], ps) or " ".join(ps)
        reach += 1
        if not cc.figures_in(span, scope):
            continue   # flagged by both rules (figure absent from the row)
        if not cc._missing_in_context(span, fq[0], scope):
            new_flag += 1
            shown.append((span[:110], fq[0][:60]))
    print(f"claims reaching the fallback with a figure-free real quote: {reach}; flagged only by the T-244 neighbour rule: {new_flag}")
    if a.show:
        for s in shown:
            print("  ", s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
