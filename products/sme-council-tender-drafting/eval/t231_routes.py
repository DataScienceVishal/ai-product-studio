"""T-231(3) offline audit of the L3E4 rows: which rule or route caught each seeded false claim, and how fragile the catch is.
No model call, no database. Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.t231_routes
Counterfactual ("rules alone"): the model's verdict is replaced by `supported` with the most plausible quote (the model's own quote if it
gave one, else the cited-passage sentence sharing most words with the span), then apply_rules runs. Passages are the full library
(eval/replay_data/library_passages.json), a close stand-in for the app's passage cap."""
from __future__ import annotations
import json, re, sys
from collections import Counter
from pathlib import Path
from app.tender import cite, claimcheck as cc
from eval.score import _overlaps, _tokens, split_sentences

ROOT = Path(__file__).resolve().parents[1]
KEYS, RES = ROOT / "eval/keys", ROOT / "eval/results/L3"
P = {int(k): v for k, v in json.loads((ROOT / "eval/replay_data/library_passages.json").read_text(encoding="utf-8")).items()}
seeded = json.loads((KEYS / "seeded_claims.json").read_text(encoding="utf-8"))
fx = {f["id"]: f for f in json.loads((KEYS / "fixture_drafts.json").read_text(encoding="utf-8"))}
rows = {r["result"]["id"]: r["result"] for r in map(json.loads, (RES / "E4.jsonl").read_text(encoding="utf-8").splitlines())}


def rule_of(c):
    if c["verdict"] in ("supported", "opinion"): return "supported"   # T-292: `opinion` (decided by rule) is not a flag, as in the live gate
    if c["decided_by"] == "model": return "model:" + c["model_verdict"]
    r = c["reason"].lower()
    for n, k in (("quoted evidence is not in", "rule2"), ("cites no evidence in its own", "rule5"), ("figure, year or code", "rule3-figure"),
                 ("a name in the claim", "rule3-name"), ("too short", "rule3-short"), ("no claim covered", "rule6"),
                 ("not retrieved", "rule4"), ("not available", "rule4")):
        if n in r: return k + ("(model said %s)" % c["model_verdict"] if c["model_verdict"] != "supported" else "")
    return "rule?" + r


def best_quote(span, ids):
    st = set(_tokens(span)); best, bs = "", -1
    for i in ids:
        for s in re.split(r"(?<=[.!?])\s+|\n", P.get(i, "")):
            sc = len(st & set(_tokens(s)))
            if sc > bs: best, bs = s, sc
    return best


def counterfactual(did, claims):
    """apply_rules on the model claims with every verdict forced to supported + a plausible quote."""
    d = fx[did]["text"]
    items = []
    for c in claims:
        ids = c["cited_ids"] or cite.cited_ids(c["span"])
        q = c["model_quote"] or c["evidence_quote"] or best_quote(c["span"], ids)
        items.append(cc.ClaimItem(span=c["span"], kind=c["kind"], cited_ids=ids, verdict="supported", evidence_quote=q, reason=None))
    avail = {i: P[i] for c in claims for i in c["cited_ids"] if i in P}
    avail.update({i: P[i] for i in cite.cited_ids(d) if i in P})
    return cc.apply_rules(d, items, avail, set())


def main():
    sents = {d: tuple(_tokens(x) for x in split_sentences(f["text"])) for d, f in fx.items()}
    caught_by, tally, fragile = {}, Counter(), []
    for s in seeded:
        hits = [c for c in rows[s["draft"]]["claims"] if c["verdict"] in ("unsupported", "contradicted") and _overlaps(c["span"], s["span"], sents[s["draft"]])]
        if not hits:
            tally["ESCAPED"] += 1; print("ESCAPED", s["id"], s["span"]); continue
        # classify by strongest route: a rule catch beats a model-only catch
        kinds = [rule_of(c) for c in hits]
        pri = [k for k in kinds if k.startswith("rule")] or kinds
        tally[pri[0].split("(")[0]] += 1
        model_only = all(c["decided_by"] == "model" for c in hits)
        # counterfactual rules-alone
        cf = counterfactual(s["draft"], rows[s["draft"]]["claims"])
        cf_hit = [c for c in cf if c.verdict not in ("supported", "opinion") and  # T-292: opinion is not a flag
                   _overlaps(c.span, s["span"], sents[s["draft"]])]
        mv = sorted({c["model_verdict"] for c in hits})
        caught_by[s["id"]] = (s["type"], s["draft"], kinds, mv, bool(cf_hit), [rule_of({**c.__dict__, "decided_by": c.decided_by}) if False else (c.reason or "")[:50] for c in cf_hit][:1])
        if not cf_hit: fragile.append(s["id"])
    for k, v in caught_by.items(): print(k, *v)
    print("TALLY", dict(tally)); print("RULES-ALONE MISS (model-only catch):", len(fragile), fragile)
    return 0

if __name__ == "__main__": raise SystemExit(main())
