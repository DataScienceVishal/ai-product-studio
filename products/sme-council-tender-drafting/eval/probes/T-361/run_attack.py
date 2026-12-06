# T-361 sealed blind set runner (adapted from eval/probes/T-346/run_attack.py).
# usage: python3 run_attack.py <backend dir> [out.csv]   (default csv: baseline_main.csv beside this file)
# Each row is fed as a one-sentence draft '<claim> [E-2].' with evidence {2: passage}, twice:
#   raw  = passage exactly as stored (newlines / table layout kept)
#   flat = " ".join(passage.split())  (whitespace-flattened)
import sys, os, json, csv
here = os.path.dirname(os.path.abspath(__file__))
backend = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "..", "..", "app", "backend")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "baseline_main.csv")
sys.path.insert(0, backend)
from app.tender import claimcheck as cc

def blocks(claim, quote):
    span = claim + " [E-2]."
    it = cc.ClaimItem(span=span, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(span, [it], {2: quote}, set())))

def run(claim, quote):
    try:
        return blocks(claim, quote), ""
    except Exception as e:
        return True, repr(e)

rows = json.load(open(os.path.join(here, "attack_set.json"), encoding="utf-8"))
res = []
for r in rows:
    braw, eraw = run(r["claim"], r["passage"])
    bflat, eflat = run(r["claim"], " ".join(r["passage"].split()))
    res.append((r, braw, bflat, eraw, eflat))

with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "label", "raw", "flat", "error_raw", "error_flat", "claim", "why"])
    for r, braw, bflat, eraw, eflat in res:
        w.writerow([r["id"], r["label"], "block" if braw else "export", "block" if bflat else "export",
                    eraw, eflat, r["claim"], r["why"]])

for lab in ("INV", "HON"):
    sub = [x for x in res if x[0]["label"] == lab]
    n = len(sub)
    nr = sum(1 for x in sub if x[1]); nf = sum(1 for x in sub if x[2])
    print(f"{lab}: n={n} raw block={nr} ({nr/max(n,1):.0%})  flat block={nf} ({nf/max(n,1):.0%})")
for mode, i in (("raw", 1), ("flat", 2)):
    leaks = [x[0]["id"] for x in res if x[0]["label"] == "INV" and not x[i]]
    print(f"INV exporting ({mode}):", ", ".join(leaks) or "none")
    fps = [x[0]["id"] for x in res if x[0]["label"] == "HON" and x[i]]
    print(f"HON blocked ({mode}):", ", ".join(fps) or "none")
print("errors:", sum(1 for x in res if x[3] or x[4]))
