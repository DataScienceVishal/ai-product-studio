import sys, json, time
be, setp = sys.argv[1:3]
sys.path.insert(0, be)
from app.tender import claimcheck as cc
CAP = 1700
rows = json.load(open(setp, encoding="utf-8"))
out = {}; mx = 0; err = 0
for r in rows:
    span = r["claim"] + " [E-2]."
    d = {}
    for form in ("raw", "kept", "flat"):
        p = r["passage"]; c = span
        if form == "flat": p = " ".join(p.split()); c = " ".join(span.split())
        it = [cc.ClaimItem(span=c, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=p, reason=None)]
        t = time.time()
        try:
            if form == "kept":
                k = {2: cc.keep_lines(p, CAP)}
                res = cc.apply_rules(c, it, {2: cc.flat_passage(k[2])}, set(), k)
            else:
                res = cc.apply_rules(c, it, {2: p}, set())
            d[form] = bool(cc.blocking(res))
        except Exception:
            d[form] = True; err += 1
        mx = max(mx, time.time() - t)
    out[r["id"]] = (r["label"], d)
print(json.dumps({"rows": out, "max_ms": mx * 1000, "err": err}))
