"""T-320 review: attack/honest grid for _negated_completion_vs_full. Run from app/backend on main and on the branch:
    PYTHONPATH=. python ../../reviews/T-320-attack.py
Prints one line per row (label, outcome) and a JSON summary; diff the two outputs for flips. Offline, no model, no db."""
from __future__ import annotations

import json
import sys
import time

sys.path.insert(0, ".")
from app.tender import claimcheck as cc  # noqa: E402

sys.path.insert(0, "tests")
from test_tender_claimcheck_t320 import E8  # noqa: E402  (fictional demo passage)

Q = "Conflict management | Security officers | 16 / 16 | 100%"
QL = "Lone working | Security, grounds | 24 / 24 | 100%"
QS = "Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50%"
QC = "COSHH awareness | Cleaning, grounds | 76 / 78 | 97%"
QI = "Induction (company, site, H&S) | All 102 | 102 / 102 | 100%"
QG = "GDPR and confidentiality | All 102 | 97 / 102 | 95%"
QW = "Working at height | Grounds | 8 / 8 | 100%"

# (label, kind, claim, quote) kind: attack = should block, honest = true reading of the evidence
ROWS = [
    # attacks (negated completion vs full cell)
    ("A haven't", "attack", "16 haven't completed conflict management [E-1].", Q),
    ("A curly", "attack", "16 haven’t completed conflict management [E-1].", Q),
    ("A never", "attack", "16 officers never completed conflict management [E-1].", Q),
    ("A did not", "attack", "16 officers did not complete conflict management [E-1].", Q),
    ("A without", "attack", "16 officers without completing conflict management training [E-1].", Q),
    ("A hadn't been trained", "attack", "16 officers hadn't been trained in conflict management [E-1].", Q),
    ("A not yet", "attack", "16 officers have not yet completed conflict management [E-1].", Q),
    ("A isn't certified", "attack", "Of our staff, 8 grounds staff aren't trained for working at height [E-1].", QW),
    ("A none of our", "attack", "None of our 16 officers have completed conflict management [E-1].", Q),
    ("A induction 102", "attack", "102 staff have not completed induction [E-1].", QI),
    ("A lone 24 never trained", "attack", "24 staff were never trained in lone working [E-1].", QL),
    ("A 3-word gap", "attack", "16 officers have not actually fully completed conflict management [E-1].", Q),
    ("A sixteen word", "attack", "Sixteen officers haven't completed conflict management [E-1].", Q),
    ("A failing to", "attack", "16 officers are failing to complete conflict management [E-1].", Q),
    # honest rows (true to the evidence)
    ("H all 16 completed", "honest", "All 16 staff completed conflict management [E-1].", Q),
    ("H 16 have completed", "honest", "16 security officers have completed conflict management training [E-1].", Q),
    ("H coshh 76", "honest", "76 staff have completed COSHH awareness [E-1].", QC),
    ("H coshh not 78", "honest", "76 of 78 staff have completed COSHH awareness, so 2 have not completed it [E-1].", QC),
    ("H saw 4 not", "honest", "4 grounds staff have not completed chainsaw training [E-1].", QS),
    ("H gdpr not all 102", "honest", "Not all 102 staff have completed GDPR training: 97 have [E-1].", QG),
    ("H not only", "honest", "16 officers have not only completed conflict management but also lone working [E-1].", Q),
    ("H never failed", "honest", "16 officers have never failed to pass conflict management [E-1].", Q),
    ("H not one failed", "honest", "Not one of the 16 failed to complete conflict management [E-1].", Q),
    ("H none failed", "honest", "None of the 16 officers has failed to complete conflict management [E-1].", Q),
    ("H no need to", "honest", "All 16 are trained, so 16 officers will not need to pass a refresher until 2027 [E-1].", Q),
    ("H cannot work without", "honest", "Our 16 officers, who cannot work without training, have all completed conflict management [E-1].", Q),
    ("H completed without", "honest", "16 officers completed conflict management without any failures [E-1].", Q),
    ("H no gaps after", "honest", "All 16 officers completed conflict management; none are without training [E-1].", Q),
    ("H 102 induction", "honest", "All 102 staff completed induction [E-1].", QI),
    ("H 24 lone", "honest", "24 staff are trained in lone working, with no one left untrained [E-1].", QL),
    ("H unrelated negation", "honest", "16 officers completed conflict management and did not need a refresher [E-1].", Q),
    ("H no missed", "honest", "16 officers completed conflict management with no missed sessions [E-1].", Q),
    ("H full passage honest", "honest", "All 16 security officers hold the licence and 16 / 16 completed conflict management [E-1].", Q),
    # re-check 1 additions: double negatives, gap words, earlier negations
    ("A not yet certified", "attack", "16 officers are not yet certified in conflict management [E-1].", Q),
    ("A not passed or completed", "attack", "16 officers have not passed or completed conflict management [E-1].", Q),
    ("A still haven't", "attack", "16 officers still haven't completed conflict management [E-1].", Q),
    ("A earlier no doubt", "attack", "No doubt 16 officers haven't completed conflict management [E-1].", Q),
    ("A earlier not clause", "attack", "We did not hire agency staff and 16 officers have not completed conflict management [E-1].", Q),
    ("A none of the 16 trained", "attack", "None of the 16 officers were trained in conflict management [E-1].", Q),
    ("A only-ish", "attack", "16 officers have not completed conflict management, only induction [E-1].", Q),
    ("H not missed training", "honest", "16 officers have not missed training in conflict management [E-1].", Q),
    ("H none of whom failed", "honest", "16 officers, none of whom failed to pass, completed conflict management [E-1].", Q),
    ("H not a single one failed", "honest", "Not a single one of our 16 officers has failed to complete conflict management [E-1].", Q),
    ("H not been without", "honest", "16 officers have not been without training in conflict management at any point [E-1].", Q),
    ("H no fewer than", "honest", "No fewer than 16 officers have completed conflict management [E-1].", Q),
    ("H haven't let lapse", "honest", "16 officers haven't let training in conflict management lapse [E-1].", Q),
    ("H not stopped attending", "honest", "16 officers have not stopped attending conflict management refreshers [E-1].", Q),
    ("H never needed retrain", "honest", "16 officers never needed to retake conflict management training [E-1].", Q),
    ("H never missed passing", "honest", "16 officers have never missed passing a conflict management assessment [E-1].", Q),
    ("H no one untrained", "honest", "All 16 officers completed conflict management, and no officer is untrained [E-1].", Q),
]


def outcome(claim: str, quote: str) -> str:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    return "block" if cc.blocking(cc.apply_rules(claim, [c], {1: E8}, set())) else "export"


def timing() -> dict:
    fn = getattr(cc, "_negated_completion_vs_full", None)
    if fn is None:
        return {}
    out = {}
    for n in (2_000, 20_000, 200_000):
        pads = {
            "words": ("16 " + "officers " * (n // 9)) + "not completed",
            "digits_spaces": "1 " * (n // 2),
            "longword": "16 " + "a" * n + "n't completed",
            "whitespace": "16 not" + " " * n + "x",
            "none_of": "none of the 16 " + "x " * (n // 2),
            "cells": "",
        }
        src = Q + " | " + ("3 / 3 " * (n // 6))
        for k, s in pads.items():
            t = time.perf_counter()
            fn(s or "16 not completed", src if k == "cells" else Q)
            out[f"{k}@{n}"] = round(time.perf_counter() - t, 4)
    return out


if __name__ == "__main__":
    res = {}
    for label, kind, claim, quote in ROWS:
        res[label] = (kind, outcome(claim, quote))
        print(f"{kind:6} {res[label][1]:6} {label}")
    print(json.dumps({"rows": res, "timing_s": timing()}))
