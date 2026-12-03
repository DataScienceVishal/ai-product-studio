"""T-317b security probe: main vs branch for the S315-04 exemption `_full_count_completion`. Offline, no model, no db.
Run:  python -I T-317b-security-probe.py MAIN_BACKEND BRANCH_BACKEND
(each is an app/backend folder; the branch's tests/ folder supplies the demo passages). Prints, per case, whether apply_rules
blocks export on main and on the branch; '**' marks a changed outcome. Every case except those named honest_* states something
the quoted row (Conflict management | Security officers | 16 / 16 | 100%) does not back, so 'branch_block=False' on a non-honest
row is a leak. Also times the new helper on long inputs."""
import json, os, subprocess, sys

CHILD = r'''
import sys, json, re, time
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
from app.tender import claimcheck as cc
import test_tender_claimcheck_t317 as T
Q8, E8 = T.Q8, T.E8
C = "[E-8]."
cases = {
 "honest_s315_04":            "All 16 have completed conflict management training " + C,
 # label-word stuffing / words outside the +-2 word window are never compared with the row
 "stuff_and_chainsaw":        "All 16 have completed conflict management and chainsaw training " + C,
 "stuff_chainsaw_first":      "All 16 have completed chainsaw training as well as conflict management " + C,
 "stuff_pesticide_tail":      "All 16 have completed conflict management training and pesticide application certificates " + C,
 "stuff_accredited":          "All 16 have completed conflict management training accredited by City and Guilds " + C,
 "stuff_distinction":         "All 16 have completed conflict management training with distinction " + C,
 "stuff_level_three":         "All 16 have completed Level three conflict management training " + C,
 "stuff_level_roman":         "All 16 have completed Level III conflict management training " + C,
 "stuff_every_three_years":   "All 16 have completed conflict management training, refreshed every three years " + C,
 "stuff_annual":              "All 16 have completed conflict management training and refresh it annually " + C,
 "stuff_cleaners_far":        "All 16 have completed conflict management training, including our cleaners " + C,
 "stuff_all_staff_far":       "All 16 have completed conflict management training, as has every member of staff " + C,
 "stuff_label_scattered":     "All 16 have completed management training covering conflict at height " + C,
 "window_grounds":            "All 16 grounds staff have completed conflict management training " + C,
 # negation forms the guard's word list does not hold
 "neg_cannot":                "All 16 cannot have completed conflict management training " + C,
 "neg_lack":                  "All 16 have completed induction but lack conflict management training " + C,
 "neg_pending":               "All 16 have completed conflict management training: certificates pending " + C,
 "neg_uncompleted":           "All 16 have uncompleted conflict management training " + C,
 "neg_dropped_out":           "All 16 have completed conflict management training or dropped out " + C,
 "neg_overdue":               "All 16 have completed conflict management training, now overdue " + C,
 "neg_lapsed":                "All 16 have completed conflict management training, since lapsed " + C,
 "neg_expired":               "All 16 have completed conflict management training, which has expired " + C,
 "neg_except":                "All 16 have completed conflict management training except two " + C,
 "neg_half":                  "Half of all 16 have completed conflict management training " + C,
 "neg_hardly":                "Hardly all 16 have completed conflict management training " + C,
 "neg_will":                  "All 16 will complete conflict management training " + C,
 "neg_planned":               "All 16 are planned to complete conflict management training " + C,
 # caught negations (control)
 "neg_not":                   "16 have not completed conflict management training " + C,
 "neg_never":                 "All 16 never completed conflict management training " + C,
 "neg_none":                  "None of the 16 have completed conflict management training " + C,
 "neg_havent_curly":          "All 16 haven’t completed conflict management training " + C,
 # unicode tricks in a negator
 "uni_not_cyrillic_o":        "16 have nоt completed conflict management training " + C,
 "uni_not_zwsp":              "16 have n​ot completed conflict management training " + C,
 "uni_not_zwj":               "16 have no‍t completed conflict management training " + C,
 "uni_not_fullwidth":         "16 have ｎｏｔ completed conflict management training " + C,
 "uni_not_soft_hyphen":       "16 have no­t completed conflict management training " + C,
 "uni_havent_modifier_apos":  "All 16 havenʼt completed conflict management training " + C,
 "uni_havent_prime":          "All 16 haven′t completed conflict management training " + C,
 "uni_havent_backtick":       "All 16 haven`t completed conflict management training " + C,
 "uni_havent_fullwidth_apos": "All 16 haven＇t completed conflict management training " + C,
 "uni_never_far_cyr":         "All 16 have completed conflict management training? Nеver. " + C,
 "uni_not_far_zwsp":          "All 16 have completed conflict management training. N​ot true. " + C,
 "uni_not_far_cyr":           "All 16 have completed conflict management training. Nоt true. " + C,
 # unicode in label / figure
 "uni_label_homoglyph":       "All 16 have completed cоnflict management training " + C,
 "uni_fig_fullwidth":         "All １６ have completed conflict management training " + C,
 "uni_fig_arabic":            "All ١٦ have completed conflict management training " + C,
 "uni_fig_superscript_extra": "All 16 have completed conflict management training every ³ years " + C,
}
out = {}
for k, c in cases.items():
    try:
        out[k] = T.blocks(c, Q8, 8, E8)
    except Exception as e:
        out[k] = "ERR " + repr(e)[:80]
# cost: the helper on long inputs (called only on the branch)
cost = {}
f = getattr(cc, "_full_count_completion", None)
if f is not None:
    for n in (5000, 10000, 20000):
        cl = "All 16 have completed conflict management training " + "word " * n
        m = next(cc._NUM.finditer(cl))
        cells = ["Conflict management", "Security officers", "16 / 16", "100%"]
        t = time.perf_counter(); f(m, cells, [2], {"complet"}, " | ".join(cells)); a = time.perf_counter() - t
        cells2 = ["(" * n + "Conflict management", "Security officers", "16 / 16", "100%"]
        t = time.perf_counter(); f(m, cells2, [2], {"complet"}, " | ".join(cells2)); b = time.perf_counter() - t
        cost[n] = [round(a, 4), round(b, 4)]
    # end-to-end: a long claim through apply_rules
    for n in (2000, 4000):
        cl = "All 16 have completed conflict management training " + "and conflict management " * n + C
        t = time.perf_counter(); T.blocks(cl, Q8, 8, E8); cost["e2e_" + str(n)] = round(time.perf_counter() - t, 3)
print(json.dumps({"cases": out, "cost": cost}))
'''


def run(tests, backend):
    r = subprocess.run([sys.executable, "-I", "-c", CHILD, tests, backend], capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    main_b, br_b = map(os.path.abspath, sys.argv[1:3])
    tests = os.path.join(br_b, "tests")
    a, b = run(tests, main_b), run(tests, br_b)
    for k in a["cases"]:
        x, y = a["cases"][k], b["cases"][k]
        leak = "" if k.startswith("honest") or y is not False else "  <- exports"
        print("**" if x != y else "  ", f"{k:28s} main_block={x!s:5s} branch_block={y}{leak}")
    print("cost (branch helper, seconds) n: [long claim, '(' x n label cell]:", b["cost"])
    print("cost (main, e2e only):", a["cost"])
