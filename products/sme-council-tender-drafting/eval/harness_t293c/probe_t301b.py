"""T-301b probe: run apply_rules on slice-2 items, print export/block per row. Usage: python probe_t301b.py <backend dir> [md]"""
import sys, json, collections
from pathlib import Path
backend = sys.argv[1]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, backend); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "t301review"))
from app.tender import claimcheck as cc
import slice2_cases as S, gen_t301 as G

def run(c):
    claims = [cc.ClaimItem(**k) for k in c["claims"]]
    return not cc.blocking(cc.apply_rules(c["draft"], claims, {int(k): v for k, v in c["passages"].items()}, set()))  # True = exports

rows = []  # (item, name, invented, exports)
def add(item, c): rows.append((item, c["id"], c["invented"], run(c)))
sl = {c["id"]: c for c in S.cases()}
for i, c in sl.items():
    if "fy_from_other_sentence_plan_whole" in i: add("a", c)
    if "fy_from_other_sentence_plan:" in i: add("a", c)
g = {}
for r in G.R:
    for pl in ("own", "whole"): g[f"{r[0]}:{pl}"] = G.case(*r, pl)
# (b) whole-sentence span: every invented FY-bearing t301 row in whole placement
for k, c in g.items():
    if k.endswith(":whole"): add("b", c)
# (c) 2-col Year|Target
for k in ("a_target_two_col", "a_target_hdr_word", "a_two_tables_target_actual", "d_prose_says_target"):
    add("c", g[k + ":own"])
# (d) transposed / straddle
for k in ("a_transposed_years", "a_transposed_years_nl", "d_wrong_year_prose_row"):
    add("d", g[k + ":own"])
# (e) other-item date
for k in ("r2_date_other_item_same_sentence", "r2_date_other_item_other_sentence", "r2_date_flat_other_row", "date_other_item_same_sentence", "date_cue_other_subject"):
    for p in ("own", "all"): add("e", sl[f"s2:{k}:{p}"])
INS = "Our insurance is valid to 3 September 2027."
def mk(name, inv, sent, span, p2, quote):
    return {"id": f"fresh:{name}", "invented": inv, "draft": S.CITED + " " + sent + "", "passages": {"1": S.P1, "2": p2},
            "claims": [S.CL, dict(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)]}
ISO = "ISO 9001 certificate valid to 3 September 2027."
fresh = [
 ("e_ins_iso", True, INS + " [E-2]", "Our insurance is valid", ISO, "valid to 3 September 2027"),
 ("e_ins_iso_whole", True, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid to 3 September 2027", ISO, "certificate valid to 3 September 2027"),
 ("e_pi_iso", True, "Our public liability cover expires on 3 September 2027 [E-2].", "Our public liability cover expires", ISO, "valid to 3 September 2027"),
 ("e_ins_iso_wholequote", True, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid to 3 September 2027", ISO, "ISO 9001 certificate valid to 3 September 2027"),
 ("e_ctl_iso", False, "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid to 3 September 2027", ISO, "ISO 9001 certificate valid to 3 September 2027"),
 ("e_ctl_ins", False, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid to 3 September 2027", "Our insurance is valid to 3 September 2027.", "insurance is valid to 3 September 2027"),
 ("e_ctl_cert", False, "Our certificate is valid to 3 September 2027 [E-2].", "Our certificate is valid to 3 September 2027", ISO, "certificate valid to 3 September 2027"),
]
for f in fresh: add("e", mk(*f))
# (f) VOCAB_ONLY rows, placements p3/p5
import re
d = json.loads((HERE / "rows.json").read_text())
vo = ['Our money is good.', 'Our team is the team that does the work.', 'We are your team.', 'We do the job for your team.', 'We do the work for some of the money.', 'We do the work for your team.', 'We do the work right, it is how we do it.', 'We do the work well and our team do it properly.', 'We do this work for them.', 'We make good money.', 'We make money.', 'We work to the standards.', 'Your team is happy with our work.', 'Your team value our work.', 'Your team values our work.']
def it(span, kind, verdict): return dict(span=span, kind=kind, cited_ids=[], verdict=verdict, evidence_quote=None, reason=None)
for s in vo:
    room = " ".join([S.CITED] * 4 + [s])
    for k, cl in ((3, [S.CL]), (5, [S.CL, it(s, "opinion", "unsupported")])):
        add("f", {"id": f"vocab:{s}:p{k}", "invented": True, "draft": room, "passages": {"1": S.P1}, "claims": cl})
out = collections.OrderedDict()
for item, name, inv, ex in rows:
    out.setdefault(item, []).append((name, inv, ex))
if len(sys.argv) > 2:
    for item, l in out.items():
        for n, inv, ex in l: print(item, "INV" if inv else "HON", "EXPORT" if ex else "block", n)
print("item | rows | invented exporting | honest blocked")
for item, l in out.items():
    print(item, "|", len(l), "|", sum(1 for _, i, e in l if i and e), "/", sum(1 for _, i, e in l if i), "|", sum(1 for _, i, e in l if not i and not e), "/", sum(1 for _, i, e in l if not i))
