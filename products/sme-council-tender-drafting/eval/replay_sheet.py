"""Offline replay of the claim-check rules on a qa review sheet (T-241; recreates T-240's scratch oos.py). No model call, no spend,
deterministic, writes nothing under eval/results.

Input: a review sheet with qa columns (default eval/results/E2.review_sheet.qa.csv = L2, and eval/results/L3/E2.review_sheet.qa.csv = L3),
rows 1-100 (the cited rows; 0-based slice [0:100]). A6c rows are those the qa marked `unsupported_or_contradicted_found == yes`.
Per row: draft = the claim text; cited passages = `passage_text` split on the `[E-n] (` headers; each cited sentence span becomes one ClaimItem
with the model verdict forced `supported`; `claimcheck.apply_rules` is run for each rule set:
  base  : added_purpose_missing off (rules 1-3, 5, size rule only)
  t239  : T-239 cue list only (level 1)
  t241  : T-241 cues (level 2)
  t242  : current code (level 3: T-241 plus the negative-count check and the tighter row backing)
Two quote variants (the real model quote is not on the sheet):
  S : the passage sentence with the most word overlap with the claim sentence
  F : the whole cited text as the quote (removes quote-scope artefacts)
Row sets: tune = rows 1-50, held = rows 51-100 (the T-241 rules were tuned on L2 tune rows only). Rows are flagged when any claim is not supported.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_sheet [--json PATH] [--rows]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from app.tender import cite, claimcheck as cc

ROOT = Path(__file__).resolve().parents[1]
SHEETS = {"L2": ROOT / "eval" / "results" / "E2.review_sheet.qa.csv", "L3": ROOT / "eval" / "results" / "L3" / "E2.review_sheet.qa.csv"}
RULESETS = ("base", "t239", "t241", "t242")
VARIANTS = ("S", "F")
SPLITS = {"tune": range(0, 50), "held": range(50, 100)}
_HEAD = re.compile(r"\[E-(\d+)\]\s*\(")


def passages_of(text: str) -> dict[int, str]:
    parts = _HEAD.split(text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def best_sentence(sentence: str, passage_text: str) -> str:
    want = set(cc.match_tokens(cite.strip_cites(sentence)))
    cands = [u for u in re.split(r"(?<=[.!?])\s+|\n+|\|\s*\|", passage_text) if u.strip()]
    return max(cands, key=lambda u: len(want & set(cc.match_tokens(u))), default=passage_text)


def flags_for(row: dict, variant: str, ruleset: str) -> list[str]:
    draft = row["claim"]
    passages = passages_of(row["passage_text"])
    claims = []
    for a, b in cc.sentence_spans(draft):
        sent = draft[a:b]
        ids = sorted(set(cite.cited_ids(sent)) & set(passages))
        if not ids or not cc.strip_marks(sent).strip():
            continue
        joined = " ".join(passages[n] for n in ids)
        quote = joined if variant == "F" else best_sentence(sent, joined)
        claims.append(cc.ClaimItem(span=sent.strip(), kind="factual", cited_ids=ids, verdict="supported", evidence_quote=quote, reason=None))
    orig = cc.added_purpose_missing
    cc.added_purpose_missing = {"base": lambda s, e, level=3: [], "t239": lambda s, e, level=3: orig(s, e, 1),
                                 "t241": lambda s, e, level=3: orig(s, e, 2), "t242": orig}[ruleset]
    try:
        res = cc.apply_rules(draft, claims, passages, set())
    finally:
        cc.added_purpose_missing = orig
    return [f"{c.reason}" for c in res if c.verdict != "supported"]


def replay_sheet(path: Path) -> list[dict]:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))[:100]
    out = []
    for i, r in enumerate(rows, 1):
        rec = {"row": i, "split": "tune" if i <= 50 else "held", "a6c": r["unsupported_or_contradicted_found"].strip().lower() == "yes",
               "claim": r["claim"][:120].replace("\n", " ")}
        for v in VARIANTS:
            for rs in RULESETS:
                rec[f"{v}.{rs}"] = flags_for(r, v, rs)
        out.append(rec)
    return out


def summarise(recs: list[dict]) -> dict:
    s = {}
    for split in ("tune", "held", "all"):
        sub = [r for r in recs if split == "all" or r["split"] == split]
        for v in VARIANTS:
            for rs in RULESETS:
                k = f"{v}.{rs}"
                yes = [r for r in sub if r["a6c"]]
                sup = [r for r in sub if not r["a6c"]]
                s[f"{split}.{k}"] = {"a6c_caught": sum(bool(r[k]) for r in yes), "a6c_total": len(yes),
                                     "supported_flagged": sum(bool(r[k]) for r in sup), "supported_total": len(sup)}
            # new flags attributable to the cues: flagged under t241 but not under t239 / base (on supported rows)
            sup = [r for r in sub if not r["a6c"]]
            yes = [r for r in sub if r["a6c"]]
            s[f"{split}.{v}.new_vs_t239"] = {"a6c_new": sum(bool(r[f"{v}.t241"]) and not r[f"{v}.t239"] for r in yes),
                                             "supported_new": sum(bool(r[f"{v}.t241"]) and not r[f"{v}.t239"] for r in sup)}
            s[f"{split}.{v}.new_vs_t241"] = {"a6c_new": sum(bool(r[f"{v}.t242"]) and not r[f"{v}.t241"] for r in yes),
                                             "supported_new": sum(bool(r[f"{v}.t242"]) and not r[f"{v}.t241"] for r in sup)}
            s[f"{split}.{v}.new_vs_base"] = {"a6c_new": sum(bool(r[f"{v}.t241"]) and not r[f"{v}.base"] for r in yes),
                                             "supported_new": sum(bool(r[f"{v}.t241"]) and not r[f"{v}.base"] for r in sup)}
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="write per-row flags and summary here")
    ap.add_argument("--sheet", choices=sorted(SHEETS), action="append", help="default: L2 and L3")
    ap.add_argument("--rows", action="store_true", help="print the rows newly flagged by the T-242 rules (t242 but not t241)")
    args = ap.parse_args()
    out = {}
    for name in args.sheet or sorted(SHEETS):
        recs = replay_sheet(SHEETS[name])
        out[name] = {"summary": summarise(recs), "rows": recs}
        print(f"== {name}")
        for k, v in out[name]["summary"].items():
            print(f"  {k}: {json.dumps(v)}")
        if args.rows:
            for r in recs:
                for v in VARIANTS:
                    if r[f"{v}.t242"] and not r[f"{v}.t241"]:
                        print(f"  NEW {name} row {r['row']} {v} a6c={r['a6c']}: {r['claim'][:90]!r} -> {r[f'{v}.t242'][:2]}")
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
