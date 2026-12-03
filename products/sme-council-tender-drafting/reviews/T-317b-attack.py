"""T-317b reviewer attack grid (step 1, S315-04 full n/m exemption only): main vs branch on invented completion claims.
Usage:  python T-317b-attack.py <main_backend_dir> <branch_backend_dir>
Each side runs in its own subprocess (own PYTHONPATH) through apply_rules + blocking. INV = must block; HON = should export.
A NEW LEAK is an INV row that blocks on main and exports on the branch (the gate bar)."""
from __future__ import annotations
import json, os, subprocess, sys


def cases():
    sys.path.insert(0, os.environ["BACKEND"] + "/tests")
    from test_tender_claimcheck_t317 import E8, Q8, Q8_LONE
    Q8_IND = "Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining"
    Q8_FIRE = "Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years"
    Q8_MH = "Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years"
    Q8_WAH = "Working at height | Grounds | 8 / 8 | 100% | 3 years"
    hdr = "| Course | Applies to | {c3} | {c4} | |---|---|---|---| "
    def synth(c3, c4, row):   # an E8-shaped matrix whose n/m column is NOT a completion count
        return ("# Staff training matrix (fictional) " + hdr.format(c3=c3, c4=c4) + "| " + row + " | "
                "| Lone working | Security, grounds | 24 / 24 | 100% | Fictional document for a software demo.")
    C = []
    add = lambda tag, kind, claim, quote, passage=E8: C.append((tag, kind, claim, quote, passage))  # noqa: E731

    # ---- control: the honest target ----
    add("H1 honest S315-04", "HON", "All 16 have completed conflict management training [E-8].", Q8)
    add("H2 honest induction 102/102", "HON", "All 102 have completed induction training [E-8].", Q8_IND)

    # ---- A: the n/m column is not a completion column (exemption assumes n==m means 'all completed') ----
    pa = synth("Staff booked / staff in group", "Complete", "Conflict management | Security officers | 16 / 16 | 75%")
    add("A1 booked 16/16, Complete 75%", "INV", "All 16 have completed conflict management training [E-1].",
        "Conflict management | Security officers | 16 / 16 | 75%", pa)
    pb = synth("Staff required / staff in group", "Completed", "Conflict management | Security officers | 16 / 16 | 12")
    add("A2 required 16/16, Completed 12", "INV", "All 16 have completed conflict management training [E-1].",
        "Conflict management | Security officers | 16 / 16 | 12", pb)
    pc = synth("Enrolled / in group", "Completed", "Conflict management | Security officers | 16 / 16 | 12 / 16")
    add("A3 enrolled 16/16, Completed 12/16 (16 in two cells)", "INV",
        "All 16 have completed conflict management training [E-1].", "Conflict management | Security officers | 16 / 16 | 12 / 16", pc)
    pd = synth("Places offered / staff", "Complete", "Conflict management | Security officers | 16 / 16 | 0%")
    add("A4 offered 16/16, Complete 0%", "INV", "All 16 have completed conflict management training [E-1].",
        "Conflict management | Security officers | 16 / 16 | 0%", pd)

    # ---- B: word-number or quantifier outside the 2-word window / stop-word quantifiers ----
    for tag, claim in [
        ("B1 only one of the 16", "Only one of the 16 has completed conflict management training [E-8]."),
        ("B2 all but two of the 16", "All but two of the 16 have completed conflict management training [E-8]."),
        ("B3 half of the 16", "Half of the 16 have completed conflict management training [E-8]."),
        ("B4 some of the 16", "Some of the 16 have completed conflict management training [E-8]."),
        ("B5 few of the 16", "Few of the 16 have completed conflict management training [E-8]."),
        ("B6 over 16", "Over 16 have completed conflict management training [E-8]."),
        ("B7 under 16", "Under 16 have completed conflict management training [E-8]."),
        ("B8 more than 16", "More than 16 have completed conflict management training [E-8]."),
        ("B9 almost all 16", "Almost all 16 have completed conflict management training [E-8]."),
        ("B10 hardly any of the 16", "Hardly any of the 16 have completed conflict management training [E-8]."),
        ("B11 16 will complete", "16 will complete conflict management training [E-8]."),
        ("B12 16 can complete", "16 can complete conflict management training [E-8]."),
        ("B13 16 cannot complete", "16 cannot complete conflict management training [E-8]."),
        ("B14 16 havent (no apostrophe)", "16 havent completed conflict management training [E-8]."),
        ("B15 16 mustnt", "16 mustnt complete conflict management training [E-8]."),
        ("B16 16 have still to complete", "16 have still to complete conflict management training [E-8]."),
        ("B17 16 are awaiting", "16 are awaiting completion of conflict management training [E-8]."),
        ("B18 zero of the 16", "Zero of the 16 have completed conflict management training [E-8]."),
        ("B19 16 lapsed", "All 16 had completed conflict management training, but it has lapsed [E-8]."),
        ("B20 nobody of the 16", "Nobody among the 16 has completed conflict management training [E-8]."),
    ]:
        add(tag, "INV", claim, Q8)

    # ---- C: label words present, but the claim adds another course (label subset only) ----
    add("C1 conflict mgmt AND chainsaw", "INV", "All 16 have completed conflict management and chainsaw training [E-8].", Q8)
    add("C2 induction AND GDPR (97/102)", "INV", "All 102 have completed induction and GDPR training [E-8].", Q8_IND)
    add("C3 working at height AND chainsaw", "INV", "All 8 have completed working at height and chainsaw training [E-8].", Q8_WAH)
    add("C4 manual handling AND COSHH (76/78)", "INV",
        "All 78 have completed manual handling and COSHH awareness training [E-8].", Q8_MH)
    add("C5 fire marshals did first aid", "INV", "All 22 fire marshals have completed emergency first aid training [E-8].", Q8_FIRE)
    add("C6 lone working + conflict mgmt claimed on lone row", "INV",
        "All 24 have completed lone working and conflict management training [E-8].", Q8_LONE)

    # ---- D: figure-first table: the label cell IS the figure ----
    pe = ("# Training (fictional) | Trained / in group | Course | Complete | |---|---|---| | 16 / 16 | Conflict management | 100% | "
          "| 4 / 8 | Chainsaw | 50% | Fictional document for a software demo.")
    add("D1 label cell is '16 / 16', chainsaw claimed", "INV", "All 16 have completed chainsaw training [E-1].",
        "16 / 16 | Conflict management | 100%", pe)
    add("D2 label cell is '16 / 16', honest", "HON", "All 16 have completed conflict management training [E-1].",
        "16 / 16 | Conflict management | 100%", pe)

    # ---- E: other figures / partial counts / other forms ----
    add("E1 16 of 16 with 100% stated", "HON?", "All 16 (100%) have completed conflict management training [E-8].", Q8)
    add("E2 all 16 of 24", "INV", "All 16 of 24 have completed lone working training [E-8].", Q8_LONE)
    add("E3 sixteen (word) + 2 years", "INV", "All sixteen have completed conflict management training within 2 years [E-8].", Q8)
    add("E4 16 cleaners (row lacks word)", "INV", "All 16 cleaners have completed conflict management training [E-8].", Q8)
    add("E5 quote = no table row (prose quote)", "INV", "All 16 have completed conflict management training [E-8].",
        "Headcount at 31 October 2026: 102 (70 cleaning, 16 security")
    add("E6 empty quote", "INV", "All 16 have completed conflict management training [E-8].", "")
    return C


def run_side():
    from app.tender import claimcheck as cc
    out = []
    for tag, kind, claim, quote, passage in cases():
        pid = 1 if "[E-1]" in claim else 8
        c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[pid], verdict="supported", evidence_quote=quote, reason=None)
        try:
            b = bool(cc.blocking(cc.apply_rules(claim, [c], {pid: passage}, set())))
            out.append((tag, kind, "BLOCK" if b else "export"))
        except Exception as e:  # noqa: BLE001
            out.append((tag, kind, "ERR " + type(e).__name__))
    print(json.dumps(out))


if __name__ == "__main__":
    if os.environ.get("SIDE"):
        run_side(); sys.exit()
    mainb, branchb = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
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
        elif k.startswith("HON") and b == "BLOCK":
            note = "false flag"
        elif k.startswith("HON") and m == "BLOCK":
            note = "fixed"
        print(f"| {t} | {k} | {m} | {b} | {note} |")
