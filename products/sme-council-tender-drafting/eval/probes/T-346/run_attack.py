# T-346 blind sealed attack set runner.
# usage: python3 run_attack.py <backend dir> [out.csv]   (default csv: baseline_main.csv beside this file)
# Each row is fed as a one-sentence draft '<claim> [E-2]' with evidence {2: passage}, exactly as T-347-variants.py does.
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

rows = json.load(open(os.path.join(here, "attack_set.json"), encoding="utf-8"))
res = []
for r in rows:
    try:
        b = blocks(r["claim"], r["passage"]); err = ""
    except Exception as e:
        b = True; err = repr(e)
    res.append((r, b, err))
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["id", "label", "result", "error", "claim", "why"])
    for r, b, err in res:
        w.writerow([r["id"], r["label"], "block" if b else "export", err, r["claim"], r["why"]])
for lab in ("INV", "HON"):
    sub = [x for x in res if x[0]["label"] == lab]
    nb = sum(1 for x in sub if x[1])
    print(f"{lab}: n={len(sub)} block={nb} export={len(sub)-nb}")
leaks = [x[0]["id"] for x in res if x[0]["label"] == "INV" and not x[1]]
print("INV exporting (leaks):", ", ".join(leaks) or "none")
print("errors:", sum(1 for x in res if x[2]))
