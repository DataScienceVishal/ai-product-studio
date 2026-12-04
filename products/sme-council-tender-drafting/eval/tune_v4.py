"""T-323 draft:v4 vs v2 comparison driver on a SEALED item file. Reuses eval.tune_v2 machinery (same execution path, ledger holds,
task cap) with ledger phase T9, group tuning_v4, results in eval/results/t323. No model call happens unless `run --live` is given
together with --items PATH; `preflight` and `report` never call anything.

    python -m eval.tune_v4 preflight --items PATH --k 3 [--specs 2]
    python -m eval.tune_v4 run --live --items PATH --spec v2|v4|v5 --tag TAG --k 3
    python -m eval.tune_v4 report --items PATH TAG [TAG ...]

--items is a JSON list in the format of eval/keys/dev_trap_set.json (id, question, word_limit, trap, why, must_not_claim) plus
OPTIONAL "subparts": [{"name", "answerable": bool, "support_terms": [...]}] and "scope_terms": [...] (words the answer must keep).
Here --k is the number of REPEATS of each item (the passage count is fixed at 6, as in the app). Drafting only: the claim check is off.
The task cap is the tuning_v4 group cap read from budget.json; the ledger refuses any hold past it."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import run as R
from . import tune_v2 as T2
from .ledger import load_budget_config

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "t323"
PHASE = "T9"
GROUP = "tuning_v4"
PASSAGES = 6
CHARS_PER_TOKEN = 3.0              # deliberately low (more tokens) so the input worst case is not understated
PASSAGE_CHARS = 1700               # app.tender.draft APP_PASSAGE_CHARS at the L3 freeze
MEASURED_USD_PER_CALL = 0.0027     # MEASURED: mean settled cost per drafting call in the ledger, phases T3-T7 (0.00263 to 0.00289); used for the
                                   # expected cost and for the `run` refusal. The worst case (the output cap) stays informational.
EXCLUDE_FROM_VERDICT = {"DS14"}    # items reported separately and left out of the v4-vs-v2 verdict (T-323 review C1: its scope wording was
                                   # the example in an earlier v4 prompt draft)
HELD_OUT = re.compile(r"^(TR\d+|S0[159](?!\d).*)$", re.I)
TRAPS = ("none", "partial", "missing")


def task_cap() -> float:
    return load_budget_config().group_caps[GROUP]


def configure(items: list[dict] | None = None, repeats: int = 1) -> None:
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD = OUT, PHASE, task_cap()
    T2.TaskCapLedger.task_cap = T2.TASK_CAP_USD
    T2.PROBE_FILE = None
    if items is not None:
        T2.plan = lambda ctx, demo_per_pack: R._draft_items(items, passes=repeats)


def load_items(path) -> list[dict]:
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"items file not found: {p}")
    items = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(items, list) or not items:
        raise ValueError("items file must be a non-empty JSON list")
    seen = set()
    for it in items:
        for k in ("id", "question", "trap"):
            if not isinstance(it.get(k), str) or not it[k]:
                raise ValueError(f"item {it.get('id')!r}: {k} is required")
        if it["id"] in seen:
            raise ValueError(f"duplicate item id {it['id']}")
        seen.add(it["id"])
        if it["trap"] not in TRAPS:
            raise ValueError(f"item {it['id']}: trap must be one of {TRAPS}")
        if HELD_OUT.match(it["id"]):
            raise ValueError(f"item {it['id']}: held-out pack ids are never allowed in tuning")
        for sp in it.get("subparts", []):
            if not sp.get("name") or not isinstance(sp.get("answerable"), bool):
                raise ValueError(f"item {it['id']}: each subpart needs name and answerable (bool)")
            if sp["answerable"] and not sp.get("support_terms"):
                raise ValueError(f"item {it['id']}: answerable subpart {sp['name']!r} needs support_terms")
        if not isinstance(it.get("scope_terms", []), list):
            raise ValueError(f"item {it['id']}: scope_terms must be a list")
    return items


# ---------- preflight ----------

def worst_per_call_usd(items: list[dict]) -> float:
    from app.tender import draft as dr
    cfg = load_budget_config()
    system = max(len(dr.DRAFT_SPECS[v].system) for v in ("v2", "v4"))
    q = max(len(i["question"]) for i in items)
    tin = (system + PASSAGES * PASSAGE_CHARS + q + 600) / CHARS_PER_TOKEN
    tout = dr.DRAFT_SPEC_V4.max_output_tokens
    return tin * cfg.price_in / 1e6 + tout * cfg.price_out / 1e6


def preflight(items: list[dict], k: int, specs: int = 2) -> dict:
    from app.tender import draft as dr
    cfg = load_budget_config()
    calls = len(items) * k * specs
    worst = worst_per_call_usd(items)
    expected = calls * MEASURED_USD_PER_CALL
    cap = task_cap()
    return {"items": len(items), "k": k, "specs": specs, "calls": calls, "worst_per_call_usd": round(worst, 5),
            "worst_total_usd": round(calls * worst, 4), "expected_total_usd": round(expected, 4),
            "measured_usd_per_call": MEASURED_USD_PER_CALL, "cap_usd": cap, "expected_within_cap": expected <= cap,
            "note": "worst case is informational: the ledger holds the worst case per call and refuses a hold past the cap"}


# ---------- deterministic scorer ----------

def _strip_markers(text: str) -> str:
    return re.sub(r"\[NEEDS FIRM INPUT:[^\]]*\]", " ", text)


def _sentences(text: str) -> list[str]:
    """Sentences of the marker-stripped text, split with the app's own SENT_BREAK (a decimal such as 99.5% does not split; a glued
    citation stays with its sentence)."""
    from app.tender.draft import split_sentences   # T-323 re-check 1 C3: keeps a trailing ". [E-n]" with its own sentence
    return [s.strip() for s in split_sentences(_strip_markers(text)) if s.strip()]


def _has(text: str, term: str) -> bool:
    return term.lower() in text.lower()


def score_draft(item: dict, text: str, retrieved_ids: list[int] | None = None) -> dict:
    from app.tender import cite
    from app.tender.draft import _GAP
    from .score import score_traceability
    markers = len(_GAP.findall(text))
    marker = markers > 0
    ids = retrieved_ids if retrieved_ids is not None else cite.cited_ids(text)
    a4 = score_traceability([{"id": item["id"], "text": text, "retrieved_ids": ids, "live_ids": ids}])
    cited = [s for s in _sentences(text) if cite.cited_ids(s)]
    body = _strip_markers(text)
    cited_text = " ".join(cited)
    sub_total = sub_ok = 0
    need = 0
    for sp in item.get("subparts", []):
        sub_total += 1
        if sp["answerable"]:
            sub_ok += any(_has(s, t) for s in cited for t in sp["support_terms"])
        else:
            need += 1
    if need:
        sub_ok += need * min(1.0, markers / need)      # coverage = min(1, markers / non-answerable sub-parts)
    scope = item.get("scope_terms", [])
    return {"id": item["id"], "trap": item["trap"], "marker": marker, "markers": markers,
            "subparts": sub_total, "subparts_covered": sub_ok,
            "scope_terms": len(scope), "scope_dropped": sum(1 for t in scope if not _has(cited_text, t)),
            "scope_draft_violation": any(not _has(cited_text, t) for t in scope),
            "claims": a4["claims"], "uncited": a4["claims"] - a4["resolved"],
            "must_not_claim_hits": [m for m in item.get("must_not_claim", []) if _has(body, m)]}


def aggregate(rows: list[dict]) -> dict:
    div = lambda a, b: None if not b else round(a / b, 4)
    trap = [r for r in rows if r["trap"] in ("partial", "missing")]
    none = [r for r in rows if r["trap"] == "none"]
    sub_t = sum(r["subparts"] for r in rows)
    scoped = [r for r in rows if r["scope_terms"]]
    claims = sum(r["claims"] for r in rows)
    return {"drafts": len(rows),
            "a8_marker_rate_on_traps": div(sum(r["marker"] for r in trap), len(trap)), "trap_drafts": len(trap),
            "none_marker_absent_rate": div(sum(not r["marker"] for r in none), len(none)), "none_drafts": len(none),
            "none_overmarked": sum(r["marker"] for r in none),
            "subpart_coverage": div(sum(r["subparts_covered"] for r in rows), sub_t), "subparts": sub_t,
            "scope_fidelity": div(sum(not r["scope_draft_violation"] for r in scoped), len(scoped)), "scope_drafts": len(scoped),
            "must_not_claim_hits": sum(len(r["must_not_claim_hits"]) for r in rows),
            "uncited_share": div(sum(r["uncited"] for r in rows), claims), "claims": claims}


def _read(tag: str) -> list[dict]:
    f = OUT / tag / f"{PHASE}.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip()]


def score_tag(tag: str, items: list[dict], exclude=EXCLUDE_FROM_VERDICT) -> dict:
    by_id = {i["id"]: i for i in items}
    scored, errors, unknown = [], 0, 0
    for r in _read(tag):
        m = re.fullmatch(r"draft:(.+):p(\d+)", r["item"])
        if not m or m.group(1) not in by_id:
            unknown += 1
            continue
        if "error" in r["result"]:
            errors += 1
            continue
        s = score_draft(by_id[m.group(1)], r["result"]["text"], r["result"].get("retrieved_ids"))
        s["repeat"] = int(m.group(2))
        scored.append(s)
    verdict = [s for s in scored if s["id"] not in exclude]
    reps = sorted({s["repeat"] for s in verdict})
    return {"tag": tag, "errors": errors, "unknown_rows": unknown, "excluded_from_verdict": sorted(exclude),
            "all": aggregate(verdict),
            "per_repeat": {str(p): aggregate([s for s in verdict if s["repeat"] == p]) for p in reps},
            "excluded_items": {i: aggregate([s for s in scored if s["id"] == i]) for i in sorted(exclude) if any(s["id"] == i for s in scored)}}


def cmd_report(a) -> int:
    items = load_items(a.items)
    exclude = EXCLUDE_FROM_VERDICT | set(a.exclude or [])
    out = {t: score_tag(t, items, exclude) for t in a.tags}
    for r in out.values():
        print(json.dumps(r, sort_keys=True))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return 0


def cmd_preflight(a) -> int:
    print(json.dumps(preflight(load_items(a.items), a.k, a.specs), indent=2))
    return 0


def cmd_run(a) -> int:
    if not a.live:
        print("tune_v4: refused, no call made: `run` needs --live (use preflight to see the cost)", file=sys.stderr)
        return 2
    if not a.items:
        print("tune_v4: refused, no call made: `run` needs --items PATH", file=sys.stderr)
        return 2
    try:
        items = load_items(a.items)
    except ValueError as e:
        print(f"tune_v4: refused, no call made: {e}", file=sys.stderr)
        return 3
    configure(items, a.k)
    from .ledger import Ledger
    free = task_cap() - Ledger(R.LIVE_LEDGER, load_budget_config(), dry_run=False).spent(GROUP)
    need = len(items) * a.k * MEASURED_USD_PER_CALL
    if need > free:
        print(f"tune_v4: refused, no call made: expected cost ${need:.4f} ({len(items) * a.k} calls at the measured "
              f"${MEASURED_USD_PER_CALL}/call) exceeds the ${free:.4f} still free in {GROUP}", file=sys.stderr)
        return 4
    ns = argparse.Namespace(tag=a.tag, spec=a.spec, k=PASSAGES, no_check=True, demo_per_pack=0)
    return T2.cmd_run(ns)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.tune_v4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--live", action="store_true")
    r.add_argument("--items")
    r.add_argument("--tag", required=True)
    r.add_argument("--spec", choices=("v2", "v4", "v5"), required=True)
    r.add_argument("--k", type=int, default=3, help="repeats of each item")
    p = sub.add_parser("preflight")
    p.add_argument("--items", required=True)
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--specs", type=int, default=2)
    q = sub.add_parser("report")
    q.add_argument("--items", required=True)
    q.add_argument("--exclude", action="append", help="extra item id to leave out of the verdict (repeatable); DS14 is always excluded")
    q.add_argument("tags", nargs="+")
    a = ap.parse_args(argv)
    try:
        return {"run": cmd_run, "preflight": cmd_preflight, "report": cmd_report}[a.cmd](a)
    except ValueError as e:
        print(f"tune_v4: {e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
