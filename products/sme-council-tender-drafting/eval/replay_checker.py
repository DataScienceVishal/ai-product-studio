"""Offline replay of the claim-check rules (T-230). No model call, no database, no spend.

Re-applies the OLD rules (as recorded in eval/results/E2.jsonl, E4.jsonl and, for the raw-quote check, the recorded demo
fixtures) and the NEW rules (app.tender.claimcheck.apply_rules as it is now) to the same model claims, against the FULL library
passages (eval/replay_data/library_passages.json, a whitespace-collapsed dump of the seeded demo evidence).

LIMITATIONS (read before quoting a number; reviews/T-230-replay.md repeats them)
  * The model's verdicts in E2/E4 were produced with passages cut at 1,000 characters. A replay cannot change what the model saw.
  * The E2/E4 result rows keep only the post-rule claim: `apply_rules` used to null the quote of a rule-downgraded claim and
    kept no model verdict. So for a rule-downgraded claim the model's original quote is LOST. Its original verdict is known to
    be `supported` (rules only downgrade `supported`), and the rule that downgraded it shows which later rules the quote had passed. The replay therefore runs two scenarios:
      A (kept):    a lost-quote claim whose old flag was rule 2 stays flagged (the quote cannot be re-tested);
      B (rescued): the lost quote is assumed to pass rule 2 and the minimum-length rule, so only rules 3 to 5 decide.
    A is the pessimistic case for false flags (and the safe case for seeded catches); B is the optimistic case for false flags
    (and the worst case for seeded catches). The truth lies between. Rule 2's real effect is measured only on the recorded demo
    fixtures (raw model quotes kept), a small sample.
  * For a claim downgraded by the old no-citation rule the model's cited_ids are lost too; the replay takes the ids of the
    draft sentence (the model had cited those, the old parser failed to see them).
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_checker [--md PATH]
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path

from app.tender import cite, claimcheck as cc
from eval.score import score_seeded_claims

ROOT = Path(__file__).resolve().parents[1]
RESULTS, KEYS = ROOT / "eval" / "results", ROOT / "eval" / "keys"
PASSAGES = ROOT / "eval" / "replay_data" / "library_passages.json"
FIXTURES = ROOT / "app" / "backend" / "fixtures" / "recorded" / "claimcheck"
LOST = "\x00lost-quote\x00"      # old flag was rule 2: the quote is unknown and cannot be re-tested
GOOD = "\x00lost-good-quote\x00"  # old flag was a later rule (3, 5): the quote had passed rule 2 and the size rule
SHORT = "\x00lost-short-quote\x00"  # old flag was the size rule


def load_passages() -> dict[int, str]:
    return {int(k): v for k, v in json.loads(PASSAGES.read_text(encoding="utf-8")).items()}


def rows(name: str) -> list[dict]:
    return [json.loads(l) for l in (RESULTS / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def _blocks(c) -> bool:
    """A flag: any verdict but supported, except the non-blocking rule-set `opinion` (T-291)."""
    return c["verdict"] not in ("supported", "opinion")


def rule_of(c: dict) -> str:
    """The reason bucket of a stored (or replayed) claim."""
    if c["verdict"] == "supported":
        return "supported"
    if c["verdict"] == "opinion":
        return "opinion (rule, non-blocking)"
    if c["decided_by"] == "model":
        return "model:" + c["verdict"]
    r = (c.get("reason") or "").lower()
    for needle, name in (("quoted evidence is not in", "rule2 quote not in passage"), ("cites no evidence in its own", "rule5 no citation"),
                         ("figure, year or code", "rule3 figure"), ("a name in the claim", "rule3 name"), ("too short", "rule3 quote too short"),
                         ("no claim covered", "rule6 unchecked"), ("not retrieved", "rule4 outside set"), ("not available", "rule4 unavailable")):
        if needle in r:
            return name
    return "rule:other"


def reconstruct(draft: str, stored: list[dict]) -> list[cc.ClaimItem]:
    """Model claims recovered from the stored ones. Unchecked claims were not model claims. A claim downgraded by a rule was
    `supported` for the model, with an unknown quote (LOST sentinel) and, for the no-citation rule, unknown cited ids."""
    spans = cc.sentence_spans(draft)
    out = []
    for c in stored:
        if c["verdict"] == "unchecked":
            continue
        verdict, quote, ids = c["verdict"], c.get("model_quote") or c["evidence_quote"], list(c["cited_ids"])
        if c.get("model_verdict"):               # a row written by the new code keeps the model's own verdict and quote
            verdict = c["model_verdict"]
        elif c["decided_by"] == "rule":
            verdict = "supported"
            quote = LOST if rule_of(c) == "rule2 quote not in passage" else SHORT if rule_of(c) == "rule3 quote too short" else GOOD
            if rule_of(c) == "rule5 no citation":
                i = draft.find(c["span"].strip())
                ids = cite.cited_ids(next((draft[a:b] for a, b in spans if a <= i < b), ""))
        out.append(cc.ClaimItem(span=c["span"], kind=c["kind"] if c["kind"] in ("factual", "opinion") else "factual", cited_ids=ids,
                                verdict=verdict if verdict in ("supported", "unsupported", "contradicted") else "unsupported",
                                evidence_quote=quote, reason=c.get("reason")))
    return out


class _Scenario:
    """Patch the two quote-dependent rules for claims whose quote is lost."""
    def __init__(self, rescued: bool):
        self.rescued = rescued

    def __enter__(self):
        self.q, self.b = cc.quote_in_any, cc.quote_big_enough
        cc.quote_in_any = lambda quote, ps: (self.rescued if quote == LOST else True) if quote in (LOST, GOOD, SHORT) else self.q(quote, ps)
        cc.quote_big_enough = lambda span, quote: quote != SHORT if quote in (LOST, GOOD, SHORT) else self.b(span, quote)

    def __exit__(self, *a):
        cc.quote_in_any, cc.quote_big_enough = self.q, self.b


def replay(draft: str, retrieved: list[int], stored: list[dict], passages: dict[int, str], rescued: bool) -> list[dict]:
    from dataclasses import asdict
    ids = set(cite.cited_ids(draft))
    outside = ids - set(retrieved)
    avail = {n: passages[n] for n in ids if n in passages and n not in outside}
    with _Scenario(rescued):
        claims = cc.apply_rules(draft, reconstruct(draft, stored), avail, outside)
    return [asdict(c) for c in claims]


def fmt(x: float) -> str:
    return f"{x:.3f}"


def e4(passages) -> dict:
    fixtures = {f["id"]: f for f in json.loads((KEYS / "fixture_drafts.json").read_text(encoding="utf-8"))}
    seeded = json.loads((KEYS / "seeded_claims.json").read_text(encoding="utf-8"))
    texts = {k: v["text"] for k, v in fixtures.items()}
    stored = {r["result"]["id"]: r["result"]["claims"] for r in rows("E4.jsonl")}
    out = {}
    runs = {"old (recorded)": lambda d: stored[d]}
    for name, resc in (("new A (rule-2 flags kept)", False), ("new B (rule-2 flags rescued)", True)):
        runs[name] = (lambda resc: lambda d: replay(texts[d], fixtures[d]["retrieved_ids"], stored[d], passages, resc))(resc)
    for name, fn in runs.items():
        checked = [{"draft": d, "span": c["span"], "verdict": c["verdict"]} for d in sorted(stored) for c in fn(d)]
        res = score_seeded_claims(seeded, checked, texts)
        reasons = Counter(rule_of(c) for d in stored for c in fn(d) if _blocks(c))
        out[name] = {"caught": res["caught"], "total": res["total"], "per_type": res["per_type"], "false_flags": res["false_flags"],
                     "flags_by_reason": dict(sorted(reasons.items())), "misses": [m["id"] + " " + m["type"] for m in res["misses"]]}
    return out


def e2(passages) -> dict:
    out = {}
    data = rows("E2.jsonl")
    for name, resc in (("old (recorded)", None), ("new A (rule-2 flags kept)", False), ("new B (rule-2 flags rescued)", True)):
        cnt, drafts_clean, nclaims, partial, opinions = Counter(), 0, 0, 0, 0
        for r in data:
            res = r["result"]
            cl = res["claims"] if resc is None else replay(res["text"], res["retrieved_ids"], res["claims"], passages, resc)
            nclaims += len(cl)
            bad = [c for c in cl if _blocks(c)]
            opinions += sum(c["verdict"] == "opinion" for c in cl)
            cnt.update(rule_of(c) for c in bad)
            partial += sum("covered part of this sentence" in (c.get("reason") or c.get("note") or "") for c in bad)
            drafts_clean += not bad
        out[name] = {"drafts": len(data), "claims": nclaims, "drafts_with_zero_flags": drafts_clean,
                     "flags": sum(cnt.values()), "unchecked": sum(v for k, v in cnt.items() if k.endswith("unchecked")),
                     "partial_clause_flags": partial, "opinion_verdicts": opinions, "by_reason": dict(sorted(cnt.items()))}
    return out


def fixtures_raw(passages) -> dict:
    """The recorded demo claim-check outputs keep the model's raw claims and quotes: here rule 2 can be replayed for real
    (still 1,000-character model view)."""
    from dataclasses import asdict
    drafts = [json.loads(l)["draft"] for l in (RESULTS / "R1.drafts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    old, new, flips, ntot = Counter(), Counter(), [], 0
    n_old_r2 = n_new_r2 = 0
    for f in sorted(glob.glob(str(FIXTURES / "*.json"))):
        claims = [cc.ClaimItem(**c) for c in json.loads(Path(f).read_text(encoding="utf-8"))["output"]["claims"]]
        best = max(drafts, key=lambda d: sum(c.span.strip() in d["text"] for c in claims))
        if not claims or sum(c.span.strip() in best["text"] for c in claims) < max(1, len(claims) // 2):
            continue
        text, retrieved = best["text"], best["retrieved_ids"]
        ids = set(cite.cited_ids(text))
        outside = ids - set(retrieved)
        for label, pass_len in (("old", 1000), ("new", None)):
            avail = {n: (passages[n][:pass_len] if pass_len else passages[n]) for n in ids if n in passages and n not in outside}
            res = [asdict(c) for c in (_legacy if label == "old" else cc.apply_rules)(text, claims, avail, outside)]
            (old if label == "old" else new).update(rule_of(c) for c in res if _blocks(c))
            if label == "old":
                n_old = {c["span"]: c for c in res}
            else:
                for c in res:
                    o = n_old.get(c["span"])
                    if o and _blocks(o) and c["verdict"] == "supported" and c["model_verdict"] == "supported":
                        flips.append((rule_of(o), c["span"][:90]))
        ntot += len(claims)
    return {"claims": ntot, "old_flags": dict(sorted(old.items())), "new_flags": dict(sorted(new.items())), "rescued": flips}


# ---------- the old rules, kept here only for the fixture comparison (copied from claimcheck.py at 6efef1c, logic unchanged) ----------
def _legacy(draft, model_claims, passages, outside_ids):
    """Old rules 2, 3 and 6: quote must be a norm() substring; figures and names are checked against the quote only; any
    uncovered trigger makes a sentence `unchecked`."""
    spans = cc.sentence_spans(draft)
    out, covered = [], []
    for c in model_claims:
        span = c.span.strip()
        if not span or span not in draft:
            continue
        occ = cc._occurrences(draft, span)
        marks = lambda o: frozenset(cite.cited_ids(draft[next(((x, y) for x, y in spans if x <= o[0] < y), o)[0]:
                                                      next(((x, y) for x, y in spans if x <= o[0] < y), o)[1]]))
        judged = next((o for o in occ if marks(o)), occ[0])
        ins = marks(judged)
        covered += [o for o in occ if marks(o) == ins]
        cited = sorted(set(c.cited_ids) & ins)
        verdict, quote, reason, by = c.verdict, c.evidence_quote, c.reason, "model"
        old_in = lambda q, p: bool(cc.norm(q)) and cc.norm(q) in cc.norm(p)
        if verdict == "supported":
            if not ins or not cited:
                verdict, reason, by = "unsupported", "The claim cites no evidence in its own sentence.", "rule"
            elif any(n in outside_ids for n in cited):
                verdict, reason, by = "unsupported", "It cites evidence that was not retrieved for this question.", "rule"
            elif any(n not in passages for n in cited):
                verdict, reason, by = "unsupported", "A cited passage is not available (removed or never retrieved).", "rule"
            elif not quote or not any(old_in(quote, passages[n]) for n in cited):
                verdict, reason, by = "unsupported", "The quoted evidence is not in the cited passages.", "rule"
            elif not cc.figures_in(span, quote):
                verdict, reason, by = "unsupported", "A figure, year or code in the claim is not in the quoted evidence.", "rule"
            elif not all(cc.norm(n) in cc.norm(quote) for n in cc.names_in(span)):
                verdict, reason, by = "unsupported", "A name in the claim is not in the quoted evidence.", "rule"
            elif not cc.quote_big_enough(span, quote):
                verdict, reason, by = "unsupported", "The quoted evidence is too short to support the claim.", "rule"
        out.append(cc.CheckedClaim(span, c.kind, cited, verdict, quote if verdict != "unsupported" else None, reason, by,
                                   c.verdict, c.evidence_quote))
    for a, b in spans:
        s = draft[a:b]
        if cc.strip_marks(s).strip() and [t for t in cc.fact_triggers(draft, a, b) if not any(x <= t[0] and t[1] <= e for x, e in covered)]:
            out.append(cc.CheckedClaim(s, "factual", sorted(cite.cited_ids(s)), "unchecked", None, "No claim covered the facts in this sentence.", "rule"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", help="write the markdown tables here")
    args = ap.parse_args()
    passages = load_passages()
    res = {"E4": e4(passages), "E2": e2(passages), "fixtures": fixtures_raw(passages)}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if args.md:
        Path(args.md).write_text(render(res), encoding="utf-8")
    return 0


def render(res: dict) -> str:
    L = ["## Tables (generated by `python3.13 -m eval.replay_checker --md ...`)", "", "### E4 (A6a: 40 seeded false claims)", "",
         "| Rules | Seeded caught | Non-seeded flagged / non-seeded claims | False-flag rate |", "|---|---|---|---|"]
    for k, v in res["E4"].items():
        f = v["false_flags"]
        L.append(f"| {k} | {v['caught']}/{v['total']} | {f['flagged']}/{f['non_seeded_claims']} | {fmt(f['rate'])} |")
    L += ["", "Seeded misses: " + "; ".join(f"{k}: {v['misses'] or 'none'}" for k, v in res["E4"].items()), "", "E4 flags by reason:", ""]
    reasons = sorted({r for v in res["E4"].values() for r in v["flags_by_reason"]})
    L += ["| Reason | " + " | ".join(res["E4"]) + " |", "|---|" + "---|" * len(res["E4"])]
    L += [f"| {r} | " + " | ".join(str(v["flags_by_reason"].get(r, 0)) for v in res["E4"].values()) + " |" for r in reasons]
    L += ["", "### E2 (45 drafts)", "", "| Rules | Claims | Flags | Drafts with zero flags |", "|---|---|---|---|"]
    for k, v in res["E2"].items():
        L.append(f"| {k} | {v['claims']} | {v['flags']} | {v['drafts_with_zero_flags']}/{v['drafts']} |")
    reasons = sorted({r for v in res["E2"].values() for r in v["by_reason"]})
    L += ["", "E2 flags by reason:", "", "| Reason | " + " | ".join(res["E2"]) + " |", "|---|" + "---|" * len(res["E2"])]
    L += [f"| {r} | " + " | ".join(str(v["by_reason"].get(r, 0)) for v in res["E2"].values()) + " |" for r in reasons]
    fx = res["fixtures"]
    L += ["", "### Recorded demo claim-check fixtures (raw model quotes kept; model saw 1,000-character passages)", "",
          f"Claims replayed: {fx['claims']}. Old flags: {fx['old_flags']}. New flags: {fx['new_flags']}.", "", "Flags the new rules rescued:", ""]
    L += [f"- {r}: {s}" for r, s in fx["rescued"]] or ["- none"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
