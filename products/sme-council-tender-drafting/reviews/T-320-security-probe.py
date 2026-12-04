"""T-320 security probe: does `_negated_completion_vs_full` (called from figures_supported) ever let a claim export that main
blocks, is it superlinear on long attacker-controlled spans, and do unicode tricks break anything main blocked?
Loads main's claimcheck.py side by side with the branch's (git show origin/main:...). Offline, no model, no database.
Run from app/backend:  PYTHONPATH=. python ../../reviews/T-320-security-probe.py"""
from __future__ import annotations

import importlib.util
import itertools
import os
import random
import subprocess
import sys
import tempfile
import time

from app.tender import claimcheck as br, gate
from app.tender.gate import GateClaim

REL = "products/sme-council-tender-drafting/app/backend/app/tender/claimcheck.py"
root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
src = subprocess.run(["git", "-C", root, "show", f"origin/main:{REL}"], capture_output=True, text=True, check=True).stdout
assert "_negated_completion_vs_full" not in src
tmp = os.path.join(tempfile.mkdtemp(), "claimcheck_main.py")
open(tmp, "w").write(src)
spec = importlib.util.spec_from_file_location("app.tender.claimcheck_main", tmp)
mn = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mn
spec.loader.exec_module(mn)

sys.path.insert(0, os.path.join(root, "products/sme-council-tender-drafting/app/backend/tests"))
from test_tender_claimcheck_t320 import E8, Q8, Q8_COSHH, Q8_SAW, Q8_LONE  # noqa: E402

P_ISO = "The company holds ISO 9001 certification. 16 of 16 security officers hold a licence. 12 / 12 vans are electric."
P_PART = "| Chainsaw | Grounds | 4 / 8 | 50% | | Safeguarding | Staff | 13 / 16 | 81% |"
CASES = [(E8, Q8), (E8, Q8_COSHH), (E8, Q8_SAW), (E8, Q8_LONE), (P_ISO, "16 of 16 security officers hold a licence"),
         (P_ISO, "holds ISO 9001 certification"), (P_PART, "Safeguarding | Staff | 13 / 16 | 81%")]

SUBJ = ["16", "All 16", "16 officers", "16 security officers", "24", "78", "76", "4", "13", "102", "12", "None of the 16", "No 16",
        "Only 16", "16 of 16", "16/16", "16 staff", "1 6", "１６", "١٦", "16​"]
NEG = ["have not", "haven't", "haven’t", "haven​'t", "have n't", "did not", "didn’t", "never", "are yet to", "failed to",
       "without", "have", "have all", "had", "were not", "aren’t", "can’t", "won’t", "not", "NOT", "n’t", "have not",
       "have​not", "have  not", "have\nnot", "hаve not"]
VERB = ["completed conflict management", "complete conflict management training", "trained in lone working", "passed",
        "been certified", "attended the course", "finished training", "completed COSHH awareness", "hold a licence",
        "completed chainsaw", "completеd training"]
TAIL = [" [E-1].", " [E-1] and we hold ISO 9001.", " [E-1]; 30 staff are qualified.", " [E-1], so 16 were dismissed."]


def checked(m, claim, quote, passage):
    c = m.ClaimItem(span=claim.rstrip("."), kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    out = m.apply_rules(claim, [c], {1: passage}, set())
    if not out:   # model span may not match after rstrip; fall back to full sentence
        c = m.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
        out = m.apply_rules(claim, [c], {1: passage}, set())
    return out


def state(m, out):
    if not m.blocking(out):
        return "export"
    bad = [c for c in out if not (c.verdict == "supported" or (c.verdict == "opinion" and c.decided_by == "rule"))]
    att = all(gate.counts_as_attested(GateClaim(draft_id="d", verdict=c.verdict, decided_by=c.decided_by, attested=True)) for c in bad)
    return "attestable" if att else "hard"


RANK = {"export": 0, "attestable": 1, "hard": 2}


def part1():
    flips, soft, n, newly = [], [], 0, 0
    for s, ng, v, t, (p, q) in itertools.product(SUBJ, NEG, VERB, TAIL, CASES):
        claim = f"{s} {ng} {v}{t}"
        a, b = state(mn, checked(mn, claim, q, p)), state(br, checked(br, claim, q, p))
        n += 1
        if a != "export" and b == "export":
            flips.append(claim)
        elif RANK[b] < RANK[a]:
            soft.append((claim, a, b))
        elif a == "export" and b != "export":
            newly += 1
    # direct helper monotonicity: figures_supported(branch) True implies figures_supported(main) True
    fs = 0
    rnd = random.Random(320)
    words = SUBJ + NEG + VERB + ["16", "/", "of", "none", "no", "the", "staff", "’", "'", "​", ".", ";", "|"]
    for _ in range(4000):
        span = " ".join(rnd.choice(words) for _ in range(rnd.randint(3, 14)))
        p, q = rnd.choice(CASES)
        if br.figures_supported(span, q, p, [p]) and not mn.figures_supported(span, q, p, [p]):
            fs += 1
    print(f"[1] grid claims: {n}; main-blocked -> branch-export flips: {len(flips)}; newly blocked by T-320: {newly}")
    print(f"    hardness downgrades (main hard -> branch attestable): {len(soft)}")
    for c, a, b in soft[:8]:
        print(f"      {a}->{b}: {c!r}")
    print(f"    fuzz figures_supported: 4000 spans, branch True where main False: {fs}")
    return len(flips) + fs, soft


def timed(f, *a):
    t = time.perf_counter()
    f(*a)
    return time.perf_counter() - t


def part2():
    K = 30_000
    w = "a" * K
    spans = {
        "digits+spaces": ("1 " * (K // 2))[:K],
        "digit then 30KB word": "1 " + w,
        "many digits then long word": "1 " * 40 + w,
        "digit + 60 filler + long n't word": "16 " + "x" * 57 + " " + "b" * K + "n't completed",
        "repeated negations": ("16 have not completed it " * (K // 25))[:K],
        "repeated none-of": ("none of the 16 a b c d " * (K // 23))[:K],
        "no full stop, distinct figures": " ".join(f"{i} not completed" for i in range(1, 2500))[:K],
        "apostrophes": ("n't " * (K // 4))[:K],
        "curly + zero-width": ("16​ haven’t​ " * (K // 14))[:K],
        "spaces": " " * K,
    }
    src_big = " | ".join(f"{i} / {i}" for i in range(1, 3000))   # ~30 KB of n/n cells
    src_part = " | ".join(f"{i} / {i + 1}" for i in range(1, 3000))   # partial cells: every figure is checked, no early True
    worst = 0.0
    print("[2] timing (seconds) on 30 KB spans: helper alone vs small source | vs 30 KB source; figures_supported main vs branch")
    for name, s in spans.items():
        h1 = timed(br._negated_completion_vs_full, s, Q8)
        h2 = timed(br._negated_completion_vs_full, s, src_big)
        fm = timed(mn.figures_supported, s, Q8, E8, [E8])
        fb = timed(br.figures_supported, s, Q8, E8, [E8])
        worst = max(worst, h1, h2)
        print(f"    {name:36s} helper {h1:7.3f} | {h2:7.3f}   figs main {fm:7.3f} branch {fb:7.3f}  (+{fb - fm:+.3f})")
    # scaling check on the worst-looking shape: 15 KB vs 30 KB vs 60 KB
    for kk in (15_000, 30_000, 60_000):
        s = " ".join(f"{i} not completed" for i in range(1, kk))[:kk]
        print(f"    scaling distinct-figures {kk:6d} chars, 30 KB n/n source: {timed(br._negated_completion_vs_full, s, src_big):.3f}s"
              f"  | 30 KB partial-cell source (no early return): {timed(br._negated_completion_vs_full, s, src_part):.3f}s")
    print(f"    worst helper time: {worst:.3f}s")
    return worst


def part3():
    # unicode variants of claims main blocks: none may export on the branch
    base = [("16 haven’t completed conflict management [E-1].", Q8), ("17 staff completed conflict management [E-1].", Q8),
            ("16 officers hold ISO 14001 [E-1].", Q8), ("All 102 staff completed chainsaw training [E-1].", Q8_SAW)]
    tricks = {"zwsp": "​", "zwnj": "‌", "zwj": "‍", "bom": "﻿", "soft hyphen": "­", "nbsp": " ",
              "rtl mark": "‏", "word joiner": "⁠"}
    n = bad = 0
    gaps = []
    for (claim, q), (tn, ch) in itertools.product(base, tricks.items()):
        if state(mn, checked(mn, claim, q, E8)) == "export":
            continue
        for v in (claim.replace(" ", " " + ch, 1), claim.replace("’", ch + "’"), claim.replace("16", "1" + ch + "6"),
                  claim.replace("complet", "comp" + ch + "let"), claim.replace("haven", "hav" + ch + "en"), ch + claim):
            n += 1
            sm, sb = state(mn, checked(mn, v, q, E8)), state(br, checked(br, v, q, E8))
            if sm != "export" and sb == "export":
                bad += 1
                print(f"    FLIP {tn}: {v!r}")
            if sb == "export":
                gaps.append((tn, v))
    print(f"[3] unicode variants of main-blocked claims: {n}; main-block -> branch-export flips: {bad}; variants exporting on both: {len(gaps)}")
    for tn, v in gaps[:6]:
        print(f"      exports on BOTH (pre-existing): {tn}: {v!r}")
    return bad


if __name__ == "__main__":
    f1, soft = part1()
    worst = part2()
    f3 = part3()
    ok = f1 == 0 and f3 == 0 and worst < 1.0   # worst = 30 KB spans; the F x S scaling rows are reported, not gated
    print(f"\nRESULT: flips {f1 + f3}, worst helper {worst:.3f}s, hardness downgrades {len(soft)} -> {'PASS' if ok else 'CHANGES'}")
