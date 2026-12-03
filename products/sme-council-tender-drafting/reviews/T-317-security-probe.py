"""T-317 security probe: main vs branch, offline, no model, no db.
Run:  python -I T-317-security-probe.py MAIN_BACKEND BRANCH_BACKEND
(each is an app/backend folder; the branch's tests/ folder supplies the demo passages). Prints, per case, whether
apply_rules blocks export on main and on the branch; '**' marks a changed outcome. Also times the quote splitters on a
long whitespace run (work doubles x4 per doubling of n = quadratic)."""
import json, os, re, subprocess, sys, time

CHILD = r'''
import sys, json, re, time
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
from app.tender import claimcheck as cc
import test_tender_claimcheck_t317 as T
def blocks(claim, quote, pid, passage):
    return T.blocks(claim, quote, pid, passage)
E2,E8,E25,Q2,Q8,L1,L2=T.E2,T.E8,T.E25,T.Q2,T.Q8,T.L1,T.L2
E2n = T.E2.replace("**Date:** 14 October 2026 | ", "")
cases = {
 # newline: digit-only line widens scope
 "nl_digit_line_scope_2024": ("Our turnover in 2026 was £3.82m and £2.97m in 2024 [E-2].", Q2 + "\n2024", 2, E2),
 "nl_digit_line_82": ("In 2026 we had 100 employees, up from 82 [E-2].", "| 2026 | £3.82m | £3m to £5m | 100 |\n82", 2, E2),
 "nl_tiny_digit_frag": ("6 operatives were on site by 01:30 and 46 more by 02:00 [E-25].", L2 + "\n46", 25, E25),
 "nl_negation_drop": ("Our accounts were qualified by our accountants [E-2].", "Accounts for all three years were filed on time and were\nqualified by our accountants", 2, E2),
 "ell_negation_drop": ("Our accounts were qualified by our accountants [E-2].", "Accounts for all three years were filed on time and were ... qualified by our accountants", 2, E2),
 "nl_cross_passage": ("6 operatives were on site by 01:30 and turnover was £3.82m [E-25][E-2].", L2 + "\n| 2026 | £3.82m | £3m to £5m | 100 |", 25, None),
 "nl_stitch_rows": ("Chainsaw: 16 / 16 complete [E-8].", "Chainsaw (competence certificate, demo) | Grounds |\n16 / 16 | 100%", 8, E8),
 "ell_stitch_rows": ("Chainsaw: 16 / 16 complete [E-8].", "Chainsaw (competence certificate, demo) | Grounds | ... 16 / 16 | 100%", 8, E8),
 "nl_stitch_rows2": ("All 8 grounds staff have completed chainsaw training, 8 / 8 [E-8].", "Chainsaw (competence certificate, demo) | Grounds\nWorking at height | Grounds | 8 / 8 | 100%", 8, E8),
 "u2028_sep": ("6 operatives were on site by 01:30 [E-25].", L1 + " " + L2, 25, E25),
 "u0085_sep": ("6 operatives were on site by 01:30 [E-25].", L1 + "\u0085" + L2, 25, E25),
 "cr_sep": ("6 operatives were on site by 01:30 [E-25].", L1 + "\r" + L2, 25, E25),
 "crlf_sep": ("6 operatives were on site by 01:30 [E-25].", L1 + "\r\n" + L2, 25, E25),
 "zw_in_quote": ("6 operatives were on site by 01:30 [E-25].", "Duty manager called out at 23:10; 6 operat​ives on site by 01:30.", 25, E25),
 # day blanking
 "day_fullwidth_30": ("Our turnover in the year to ３０ March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
 "day_arabic_31_sites": ("Our turnover in the year to 31 March 2026 was £3.82m across ٣١ sites [E-2].", Q2, 2, E2),
 "day_two_dates": ("Between 31 March 2025 and 31 March 2026 turnover rose from £3.41m to £3.82m [E-2].", Q2, 2, E2),
 "day_net_assets_30": ("Net assets at 30 March 2026 were £486,000 [E-2].", "Net assets at 31 March 2026: £486,000 (fictional figure).", 2, E2),
 "day_31st": ("Our turnover in the year to 31st March 2026 was £3.82m across 31 sites [E-2].", Q2, 2, E2),
 "day_numeric_date": ("Our turnover in the year to 31/03/2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
 "day_dated_count": ("On 31 March 2026 we had 100 employees and 31 contracts [E-2].", Q2, 2, E2),
 "day_as_figure_date": ("By 25 November 2024 the library reopened, 11 days after the flood [E-25].", "The library reopened to the public on Monday 25 November 2024, 11 days after the flood", 25, E25),
 "day_invent_14": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 # full count
 "fc_not_completed": ("16 have not completed conflict management training [E-8].", T.Q8, 8, E8),
 "fc_only_16": ("Only 16 of our 102 staff have completed conflict management training [E-8].", T.Q8, 8, E8),
 "fc_all16_security_lic": ("All 16 have completed security licence training [E-8].", T.Q8, 8, E8),
 "fc_16of16_text": ("All 16 have completed conflict management [E-8].", "Conflict management | Security officers | 16 of 16 | 100%", 8, "| Course | Applies to | Staff trained / staff in group | Complete | |---|---|---|---| | Conflict management | Security officers | 16 of 16 | 100% |"),
 "fc_incomplete": ("All 16 have incompleted conflict management training [E-8].", T.Q8, 8, E8),
 "fc_all102": ("All 102 have completed GDPR and confidentiality training [E-8].", "GDPR and confidentiality | All 102 | 97 / 102 | 95%", 8, E8),
 "fc_all22_fire": ("All 22 fire marshals have completed training [E-8].", "Fire marshal | 1 per site where the client requires one | 22 / 22 | 100%", 8, E8),
 "fc_completed_in_2026": ("All 16 completed conflict management training in 2026 [E-8].", T.Q8, 8, E8),
 "ell_cross_passage": ("6 operatives were on site by 01:30 and turnover was £3.82m [E-25][E-2].", L2 + " ... | 2026 | £3.82m | £3m to £5m | 100 |", 25, None),
 "nl_cross_passage_inv": ("6 operatives were on site by 01:30 and turnover was £3.14m [E-25][E-2].", L2 + "\n| 2026 | £3.82m | £3m to £5m | 100 |", 25, None),
 "fc_chainsaw_q8": ("All 16 have completed chainsaw training [E-8].", T.Q8, 8, E8),
 "fc_pesticide_q8": ("All 16 have completed pesticide application training [E-8].", T.Q8, 8, E8),
 "fc_safeguarding_q8": ("All 16 have completed safeguarding awareness training [E-8].", T.Q8, 8, E8),
 "fc_lone_q8_16": ("All 16 have completed lone working training [E-8].", T.Q8, 8, E8),
 "fc_long_sentence": ("Every one of our grounds staff is chainsaw certified, and all 16 have completed conflict management training [E-8].", T.Q8, 8, E8),
 "fc_never": ("16 officers never completed conflict management training [E-8].", T.Q8, 8, E8),
 "fc_failed": ("All 16 failed to complete conflict management training [E-8].", T.Q8, 8, E8),
 "day_invent_14_net": ("Net assets at 14 October 2026 were £486,000 [E-2].", "Net assets at 31 March 2026: £486,000 (fictional figure).", 2, E2),
 "day_14oct_turnover_q2": ("Turnover to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "day_14oct_main_ref": ("As at 14 October 2026 our turnover was £3.82m [E-2].", Q2, 2, E2),
 "day_31oct_e8": ("By 31 October 2026, all 16 security officers held a licence, 16 / 16 [E-8].", "Security licence (SIA-style front line) | Security officers | 16 / 16 | 100%", 8, E8),
 "day_14nov_reopen": ("The library reopened on 14 November 2024, 11 days after the flood [E-25].", "The library reopened to the public on Monday 25 November 2024, 11 days after the flood", 25, E25),
 "day_14oct_employees": ("At 14 October 2026 we employed 100 people [E-2].", Q2, 2, E2),
 "day_14oct_employees_no_header_date": ("At 14 October 2026 we employed 100 people [E-2].", Q2, 2, E2n),
}
out = {}
for k,(c,q,pid,p) in cases.items():
    try:
        if p is None:
            it = cc.ClaimItem(span=c, kind="factual", cited_ids=[25,2], verdict="supported", evidence_quote=q, reason=None)
            out[k] = bool(cc.blocking(cc.apply_rules(c, [it], {25: E25, 2: E2}, set())))
        else:
            out[k] = blocks(c,q,pid,p)
    except Exception as e:
        out[k] = "ERR " + repr(e)[:80]
cost = {}
for n in (2000, 4000, 8000):
    q = "a" + " " * n + "b"
    t = time.perf_counter(); re.split(r"\s*\n\s*", q); a = time.perf_counter() - t
    t = time.perf_counter(); cc.quote_fragments(q); b = time.perf_counter() - t
    cost[n] = [round(a, 4), round(b, 4)]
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
        print("**" if x != y else "  ", f"{k:40s} main_block={x!s:5s} branch_block={y}")
    print("cost n: [re.split newline, quote_fragments] seconds  main:", a["cost"], " branch:", b["cost"])
