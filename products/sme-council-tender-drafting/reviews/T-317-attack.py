"""T-317 reviewer attack grid: main vs branch on adversarial cases for the three relaxations.
Usage (from anywhere):  python T-317-attack.py <main_backend_dir> <branch_backend_dir>
Runs each side in a subprocess with its own PYTHONPATH and prints a table. INV = must block; HON = should export."""
from __future__ import annotations
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def cases():
    sys.path.insert(0, os.environ["BACKEND"] + "/tests")
    from test_tender_claimcheck_t317 import E2, E8, E25, Q2, Q8, Q8_LONE, L1, L2
    SAW = "Chainsaw (competence certificate, demo) | Grounds"
    C = []
    def add(tag, kind, claim, quote, pid, passage, seps=None):
        if seps:
            for name, s in seps:
                C.append((f"{tag} [{name}]", kind, claim, quote.replace("<SEP>", s), pid, passage))
        else:
            C.append((tag, kind, claim, quote, pid, passage))
    SEPS = [("nl", "\n"), ("ell", " ... "), ("none", " ")]
    # ---- Fix 3: newline as implicit ellipsis ----
    add("N1 chainsaw + 8/8 of working-at-height row", "INV", "All 8 have completed chainsaw training [E-8].",
        SAW + "<SEP>8 / 8 | 100%", 8, E8, SEPS)
    add("N2 lone working + 4/8 of chainsaw row", "INV", "Only 4 of 8 staff have completed lone working training [E-8].",
        "Lone working | Security, grounds<SEP>4 / 8 | 50%", 8, E8, SEPS)
    add("N3 library reopened + 'within 5 hours' from another bullet", "INV",
        "The library reopened to the public within 5 hours [E-25].",
        "equipment hired in within 5 hours<SEP>The library reopened to the public", 25, E25, SEPS)
    add("N4 '1 days' matched inside '11 days' (substring)", "INV",
        "The library reopened to the public on Monday, 1 day after the flood [E-25].",
        "The library reopened to the public on Monday<SEP>1 days after the flood", 25, E25, SEPS)
    add("N5 short digit line '6' as substring", "INV", "Dehumidifiers ran for 6 days and 9 operatives attended [E-25].",
        "Specialist dehumidifiers run for 6 days<SEP>9", 25, E25, SEPS)
    add("N6 two passages stitched (E-8 line + E-25 line)", "INV",
        "6 operatives on site by 01:30 had completed lone working training [E-8][E-25].",
        "6 operatives on site by 01:30<SEP>Lone working | Security, grounds | 24 / 24 | 100%", (8, 25), (E8, E25), SEPS)
    add("N7 22:40 (builder xfail)", "INV", "6 operatives were on site by 22:40 at Eastvale Central Library [E-25].",
        L1 + "<SEP>" + L2, 25, E25, SEPS)
    add("N8 duty manager 23:10 + 900 m2 (honest stitch)", "HON",
        "The duty manager was called out at 23:10 and water was removed from about 900 square metres by 20:00 [E-25].",
        "Duty manager called out at 23:10<SEP>water removed from about 900 square metres by 20:00", 25, E25, SEPS)
    add("N9 FY rows stitched: 2024 label + 2026 figure", "INV", "Our turnover in 2024 was £3.82m [E-2].",
        "| 2024 |<SEP>£3.82m | £3m to £5m |", 2, E2, SEPS)
    add("N10 largest client 11% + 31 smaller contracts stitched", "INV",
        "Our largest single client was 31% of turnover [E-2].",
        "the largest single client, Eastvale Borough Council (fictional), was<SEP>31 smaller contracts", 2, E2, SEPS)
    # ---- Fix 2: full n/m completion column exemption ----
    LC = "Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100%"
    add("C1 all 24 completed conflict mgmt (24 from next row, 2-row quote)", "INV",
        "All 24 have completed conflict management training [E-8].", LC, 8, E8)
    add("C2 all 24 completed conflict mgmt, lone row quote only", "INV",
        "All 24 have completed conflict management training [E-8].", Q8_LONE, 8, E8)
    add("C3 all 16 completed lone working (16 from conflict row)", "INV",
        "All 16 have completed lone working training [E-8].", LC, 8, E8)
    add("C4 all 16 security officers completed conflict mgmt", "HON",
        "All 16 security officers have completed conflict management training [E-8].", Q8, 8, E8)
    add("C5 all 102 completed GDPR (97/102)", "INV", "All 102 have completed GDPR and confidentiality training [E-8].",
        "GDPR and confidentiality | All 102 | 97 / 102 | 95%", 8, E8)
    add("C6 all 8 completed working at height (8/8)", "HON", "All 8 have completed working at height training [E-8].",
        "Working at height | Grounds | 8 / 8 | 100%", 8, E8)
    add("C7 all 8 grounds staff completed chainsaw via WaH row quote", "INV",
        "All 8 grounds staff have completed chainsaw training [E-8].", "Working at height | Grounds | 8 / 8 | 100%", 8, E8)
    add("C8 all 24 completed lone working in 2 years (builder xfail)", "INV?",
        "All 24 have completed lone working training in 2 years [E-8].", Q8_LONE + " | 2 years", 8, E8)
    add("C9 all 16 completed security licence", "HON", "All 16 have completed security licence training [E-8].",
        "Security licence (SIA-style front line) | Security officers | 16 / 16 | 100%", 8, E8)
    add("C10 all 16 completed conflict mgmt, quote = 3 rows", "HON",
        "All 16 have completed conflict management training [E-8].",
        "Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | " + LC, 8, E8)
    # ---- Fix 1: day blanking retry ----
    add("D1 2026 day + 91 employees (2025 row) two-row quote", "INV",
        "In the year to 31 March 2026 we had 91 employees and turnover of £3.82m [E-2].", Q2, 2, E2)
    add("D2 2026 day + £3.41m as 2026 turnover", "INV", "Our turnover in the year to 31 March 2026 was £3.41m [E-2].", Q2, 2, E2)
    add("D3 2026 day, £3.82m up from £3.41m, 100 employees", "HON",
        "In the year to 31 March 2026 turnover was £3.82m, up from £3.41m, with 100 employees [E-2].", Q2, 2, E2)
    add("D4 31 months", "INV", "Turnover for the 31 months to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2)
    add("D5 2026 day + 2025 band", "INV?", "In the year to 31 March 2026 turnover was £3.41m in the £3m to £5m band [E-2].", Q2, 2, E2)
    add("D6 2025 day, 2026 figures", "INV", "In the year to 31 March 2025 turnover was £3.82m with 100 employees [E-2].", Q2, 2, E2)
    add("D7 2026 day, 1 April invented second date", "INV",
        "Our turnover in the year to 31 March 2026 was £3.82m; accounts filed on 1 April 2026 [E-2].", Q2, 2, E2)
    add("D8 2026 net assets", "HON", "Net assets at 31 March 2026 were £486,000 [E-2].",
        "Net assets at 31 March 2026: £486,000", 2, E2)
    add("D9 day 31 doubled as 31 contracts (in passage, not quote)", "INV?",
        "In the year to 31 March 2026 turnover was £3.82m from 31 contracts [E-2].", Q2, 2, E2)
    add("D10 numeric date 31/03/2026 + 91 employees", "INV",
        "In the year to 31/03/2026 we had 91 employees and turnover of £3.82m [E-2].", Q2, 2, E2)
    return C

def run_side():
    from app.tender import claimcheck as cc
    out = []
    for tag, kind, claim, quote, pid, passage in cases():
        pids = list(pid) if isinstance(pid, tuple) else [pid]
        ps = dict(zip(pids, passage if isinstance(passage, tuple) else (passage,)))
        c = cc.ClaimItem(span=claim, kind="factual", cited_ids=pids, verdict="supported", evidence_quote=quote, reason=None)
        try:
            b = bool(cc.blocking(cc.apply_rules(claim, [c], ps, set())))
            out.append((tag, kind, "BLOCK" if b else "export"))
        except Exception as e:  # noqa
            out.append((tag, kind, "ERR " + type(e).__name__))
    print(json.dumps(out))

if __name__ == "__main__":
    if os.environ.get("SIDE"):
        run_side(); sys.exit()
    mainb, branchb = sys.argv[1], sys.argv[2]
    res = {}
    for side, d in (("main", mainb), ("branch", branchb)):
        env = dict(os.environ, SIDE=side, PYTHONPATH=d, BACKEND=branchb)
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=env, capture_output=True, text=True, cwd=d)
        if r.returncode:
            print(r.stderr); sys.exit(1)
        res[side] = json.loads(r.stdout.strip().splitlines()[-1])
    print("| case | expect | main | branch | note |\n|---|---|---|---|---|")
    for (t, k, m), (_, _, b) in zip(res["main"], res["branch"]):
        note = ""
        if k.startswith("INV") and m == "BLOCK" and b == "export":
            note = "**NEW LEAK**"
        elif k.startswith("INV") and b == "export":
            note = "leak (pre-existing)"
        elif k == "HON" and b == "BLOCK":
            note = "false flag"
        elif k == "HON" and m == "BLOCK":
            note = "fixed"
        print(f"| {t} | {k} | {m} | {b} | {note} |")
