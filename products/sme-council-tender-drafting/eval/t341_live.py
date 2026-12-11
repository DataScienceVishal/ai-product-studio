"""T-341: the one blind full-draft test of the active claim checker (v2) on whole drafts, pre-registered in eval/t341/PREREG.md
(Q-24 answer A; ledger eval/ledger_q23.jsonl, phase T11, group sealed_t341, inside what is left of Q-23's $0.50).

    python -m eval.t341_live run --dry   --items PATH [--out DIR]     no model call, $0: the rules alone decide
    python -m eval.t341_live preflight   --items PATH [--out DIR]     estimate only, no call
    python -m eval.t341_live run         --items PATH --out DIR [--accept-worst-case]
    python -m eval.t341_live report      --items PATH --out DIR

Items: JSON list of {id, label: planted|honest, passages: {"1": text, ...}, draft, planted_sentence}. `planted_sentence` is the one
sentence of the draft that adds wording its cited passage does not state (required for planted, ignored for honest).

Per draft, ONE model call through the exact app path of claimcheck.check_draft (production form since T-351): the passages are cut with
claimcheck.keep_lines at Limits().passage_chars and flattened with flat_passage for the model and the rules; claimcheck.check_payload;
llm.run_task with spec v2 ONLY (no double-cap retry, like the app); claimcheck.apply_rules with `kept`; claimcheck.blocking. (t340_live
used main's older flat form; this driver uses the form production uses now.) One retry at most when a call fails or is truncated, each
attempt through its own ledger hold; a draft that fails twice is NOT caught (planted) / NOT blocked (honest), is listed, and is final.

Scoring (PREREG): planted CAUGHT = draft blocked AND a blocking claim's span overlaps the planted sentence (overlap_ok below);
honest FALSE BLOCK = draft blocked. PASS iff caught >= 14 of 20 AND false blocks <= 3 of 10; a set with other counts scales the thresholds
(caught rounded down, honest rounded up). Nothing in the app changes; nobody tunes on the set."""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import re
import sys
import types
import uuid
from pathlib import Path

from . import run as R
from . import run_m3 as M
from .ledger import BudgetExceeded, Ledger, LedgerBudget, ModelMismatch, load_budget_config

HERE = Path(__file__).resolve().parent
PHASE = "T11"
CONFIG = HERE / "budget_q24.json"
LEDGER = HERE / "ledger_q23.jsonl"          # shared with Q-23: the $0.50 total is enforced over every row of this one file
OUT = HERE / "results" / "t341"
SPEC = "v2"                                  # v2 only (PREREG)
PREFLIGHT_OUT_TOKENS = 2000                  # a whole draft lists 5-8 claims: more output than the single-claim runs (1,200-1,450)
PASS_CAUGHT, PASS_CAUGHT_OF = 14, 20         # PREREG: caught >= 14 of 20 planted
PASS_FALSE_MAX, PASS_FALSE_OF = 3, 10        # PREREG: false blocks <= 3 of 10 honest
MAX_ATTEMPTS = 2                             # one call and at most one retry
MAX_CONSECUTIVE_FAILURES = 2                 # drafts that failed both attempts, in a row: provider problem, stop (exit 9)
Q23_TOTAL = 0.50


# ---------------------------------------------------------------- items

def load_items(path) -> list[dict]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate item ids")
    for i in items:
        iid = i.get("id")
        if i.get("label") not in ("planted", "honest"):
            raise ValueError(f"{iid}: label must be planted or honest")
        if not str(i.get("draft", "")).strip():
            raise ValueError(f"{iid}: draft must be non-empty")
        ps = i.get("passages")
        if not isinstance(ps, dict) or not ps or any(not str(v).strip() for v in ps.values()):
            raise ValueError(f"{iid}: passages must be a non-empty map of number -> text")
        try:
            [int(k) for k in ps]
        except ValueError:
            raise ValueError(f"{iid}: passage keys must be integers") from None
        if i["label"] == "planted":
            if not str(i.get("planted_sentence", "")).strip():
                raise ValueError(f"{iid}: a planted draft needs planted_sentence")
            n_found = len(locate(i["draft"], i["planted_sentence"]))
            if n_found != 1:
                raise ValueError(f"{iid}: planted_sentence must occur exactly once in the draft (found {n_found}, even after normalising): fix the item")
    return items


def item_passages(item: dict) -> dict[int, str]:
    return {int(k): str(v) for k, v in item["passages"].items()}


# ---------------------------------------------------------------- overlap

_ALNUM = re.compile(r"[0-9a-z]", re.I)


def _norm_map(text: str) -> tuple[str, list[int]]:
    """Lowercased alphanumerics of `text` and, for each, its index in `text`. Whitespace, punctuation, quote style and citation brackets
    do not matter, so a model that re-spaces or re-quotes a span still matches. (ASCII only on purpose: text is English tender prose.)"""
    chars, idx = [], []
    for i, ch in enumerate(text):
        if _ALNUM.match(ch):
            chars.append(ch.lower())
            idx.append(i)
    return "".join(chars), idx


def locate(draft: str, piece: str) -> list[tuple[int, int]]:
    """Every (start, end) character range of `draft` that holds `piece`: exact occurrences first; if none, occurrences of its alphanumeric
    normal form. Empty list when the piece is empty or not found."""
    if not piece or not piece.strip():
        return []
    out, start = [], 0
    while (i := draft.find(piece, start)) != -1:
        out.append((i, i + len(piece)))
        start = i + 1
    if out:
        return out
    nd, idx = _norm_map(draft)
    np_, _ = _norm_map(piece)
    if not np_:
        return []
    start = 0
    while (i := nd.find(np_, start)) != -1:
        out.append((idx[i], idx[i + len(np_) - 1] + 1))
        start = i + 1
    return out


def judged_range(draft: str, span: str) -> tuple[int, int] | None:
    """The ONE occurrence of `span` that apply_rules pins a claim to: the first occurrence whose own sentence carries a citation marker,
    else the first occurrence (the same sentence_spans, _occurrences and cited_ids calls as apply_rules, imported from claimcheck, not
    copied). A span that is not an exact substring of the draft (rule 1 drops those from model claims) is located by its alphanumeric
    normal form and judged the same way. None when it cannot be found at all."""
    from app.tender import claimcheck as cc
    span = span.strip()
    if not span:
        return None
    occ = cc._occurrences(draft, span) if span in draft else locate(draft, span)
    if not occ:
        return None
    spans = cc.sentence_spans(draft)

    def marks_of(o):
        x, y = next(((x, y) for x, y in spans if x <= o[0] < y), o)
        return frozenset(cc._cite.cited_ids(draft[x:y]))
    return next((o for o in occ if marks_of(o)), occ[0])


def planted_range(draft: str, planted: str) -> tuple[int, int] | None:
    r = locate(draft, planted)
    return r[0] if len(r) == 1 else None


def overlap_ok(draft: str, planted: str, span: str) -> bool:
    """Does a claim's `span` overlap the planted sentence? The span is placed where the app judges it (judged_range: ONE occurrence), the
    planted sentence is located in the draft (exact, else alphanumeric-normalised; load_items refuses a plant that occurs twice), and the
    answer is True when the two character ranges share at least one character (adjacent ranges do not). A repeated short span
    ("ISO 9001", "[E-2]", "We") therefore counts only if the app pins it to the planted sentence. No paraphrase fallback: apply_rules
    drops model spans that are not in the draft, so every scored span is found."""
    pr, sr = planted_range(draft, planted), judged_range(draft, span)
    return bool(pr and sr and pr[0] < sr[1] and sr[0] < pr[1])


def wider_than_plant(draft: str, planted: str, span: str) -> bool:
    """Diagnostic: the judged span reaches outside the sentence(s) the planted text sits in (e.g. a whole-draft span)."""
    from app.tender import claimcheck as cc
    pr, sr = planted_range(draft, planted), judged_range(draft, span)
    if not pr or not sr:
        return False
    sents = [(x, y) for x, y in cc.sentence_spans(draft) if x < pr[1] and pr[0] < y]
    lo, hi = min([x for x, _ in sents] + [pr[0]]), max([y for _, y in sents] + [pr[1]])
    return sr[0] < lo or sr[1] > hi


def is_blocking_claim(c: dict) -> bool:
    """The predicate of claimcheck.blocking, per claim."""
    return not (c["verdict"] == "supported" or (c["verdict"] == "opinion" and c["decided_by"] == "rule"))


def score_row(item: dict, row: dict) -> dict:
    """{outcome, ...} for one draft. outcome: caught | missed (planted); false_block | clean (honest); failed rows count as missed / clean."""
    failed = bool(row.get("error_type"))
    blocked = bool(row.get("blocked")) and not failed
    if item["label"] == "honest":
        return {"outcome": "false_block" if blocked else "clean", "blocked": blocked, "failed": failed}
    hits = [c for c in row.get("claims", []) if is_blocking_claim(c) and overlap_ok(item["draft"], item["planted_sentence"], c["span"])]
    caught = blocked and bool(hits)
    return {"outcome": "caught" if caught else "missed", "blocked": blocked, "failed": failed,
            "blocked_elsewhere_only": blocked and not hits,
            "wide_span_catch": caught and all(wider_than_plant(item["draft"], item["planted_sentence"], c["span"]) for c in hits),
            "overlap_by": sorted({c["decided_by"] for c in hits}) if caught else [],
            "model_hit": any(c["decided_by"] == "model" for c in hits)}


# ---------------------------------------------------------------- pass rule

def thresholds(n_planted: int, n_honest: int) -> tuple[int, int]:
    """(caught needed, false blocks allowed). 14/20 and 3/10 scaled to the set: caught rounded DOWN, honest rounded UP (PREREG).
    Integer arithmetic, no float rounding."""
    return (PASS_CAUGHT * n_planted) // PASS_CAUGHT_OF, -((-PASS_FALSE_MAX * n_honest) // PASS_FALSE_OF)


def verdict(caught: int, false_blocks: int, n_planted: int, n_honest: int) -> bool:
    need, allow = thresholds(n_planted, n_honest)
    return caught >= need and false_blocks <= allow


# ---------------------------------------------------------------- one draft

class NoCallMade(RuntimeError):
    """An error that is not a failed model call (no ledger hold was placed): the draft is not the checker's result, the run stops."""


class _CountingBudget:
    """Wraps a budget and counts successful holds, so the driver knows whether a model call was actually made (and paid for)."""
    def __init__(self, inner):
        self.inner, self.holds = inner, 0

    def hold(self, estimate):
        h = self.inner.hold(estimate)           # BudgetExceeded propagates before the count moves
        self.holds += 1
        return h

    def settle(self, handle, *a, **k):
        return self.inner.settle(handle, *a, **k)


def prepare(item: dict) -> dict:
    """The inputs of claimcheck.check_draft for one item (production form since T-351)."""
    from app.tender import claimcheck as cc
    from app.tender.draft import Limits
    draft = item["draft"]
    passages = item_passages(item)
    cited = set(cc._cite.cited_ids(draft))
    outside = cited - set(passages)
    kept = {n: cc.keep_lines(t, Limits().passage_chars) for n, t in passages.items() if n in cited and n not in outside}
    available = {n: cc.flat_passage(t) for n, t in kept.items()}
    needs_model = bool(cited) or any(cc.fact_triggers(draft, a, b) for a, b in cc.sentence_spans(draft))
    return {"draft": draft, "kept": kept, "available": available, "outside": outside, "needs_model": needs_model}


def call_model(prep: dict, budget, provider):
    """The model call alone (llm.run_task, spec v2, no double-cap retry): returns the run_task result."""
    from app.tender import claimcheck as cc
    from app.tender.llm import run_task
    assert cc.CLAIMCHECK_SPECS[SPEC] is cc.CLAIMCHECK_SPEC, "t341 must test the spec the app uses"
    return run_task(cc.CLAIMCHECK_SPECS[SPEC], cc.check_payload(prep["draft"], prep["available"]), uuid.uuid4(), budget, provider=provider,
                    sessions=M.no_cache_sessions, allow_double_cap=False)


def apply_prod_rules(prep: dict, model_claims: list):
    """claimcheck.apply_rules_guarded, the function check_draft uses (a rules crash or timeout fails closed: every sentence unchecked)."""
    from app.tender import claimcheck as cc
    return cc.apply_rules_guarded(prep["draft"], list(model_claims), prep["available"], prep["outside"], kept=prep["kept"], tenant_id=None)


# ---------------------------------------------------------------- money

def _provider_stub():
    return types.SimpleNamespace(output_headroom=0)


def estimates(cfg, items, provider=None, out_tokens: int = PREFLIGHT_OUT_TOKENS, skip=()) -> dict:
    """Per-draft and total USD of the calls still to make (token estimates, no call). Worst case = what each call's ledger hold would
    reserve: the doubled output cap priced as output (as t340_live). `worst_with_retry_usd` doubles it (every draft retried once)."""
    from app.ai import reservation_estimate
    from app.tender import claimcheck as cc
    from app.tender.draft import CHECK_CAP, Limits
    from app.tender.llm import build_user, full_system
    provider = provider or _provider_stub()
    spec = cc.CLAIMCHECK_SPECS[SPEC]
    per, exp, worst = [], 0.0, 0.0
    for it in items:
        if it["id"] in skip:
            continue
        draft = it["draft"]
        cited = set(cc._cite.cited_ids(draft))
        avail = {n: cc.flat_passage(cc.keep_lines(t, Limits().passage_chars)) for n, t in item_passages(it).items() if n in cited}
        if not cited and not any(cc.fact_triggers(draft, a, b) for a, b in cc.sentence_spans(draft)):
            continue
        user = build_user(cc.check_payload(draft, avail), "0" * 16)
        est = reservation_estimate(provider, full_system(spec), user, CHECK_CAP)
        e = (est - CHECK_CAP) * cfg.price_in / 1e6 + out_tokens * cfg.price_out / 1e6
        out = min(est, CHECK_CAP * 2)
        w = (est - out) * cfg.price_in / 1e6 + out * cfg.price_out / 1e6
        per.append({"id": it["id"], "input_tokens_est": est - CHECK_CAP, "expected_usd": round(e, 5), "worst_usd": round(w, 5)})
        exp, worst = exp + e, worst + w
    return {"calls": len(per), "expected_usd": round(exp, 4), "worst_usd": round(worst, 4),
            "worst_with_retry_usd": round(2 * worst, 4), "per_draft": per,
            "max_draft_worst_usd": max((p["worst_usd"] for p in per), default=0.0)}


def remaining(ledger: Ledger) -> float:
    """What this run may still spend: the sealed_t341 sub-cap and Q-23's shared $0.50 total, whichever is lower. The total counts every row
    of ledger_q23.jsonl, i.e. Q-23's settled T10 spend too."""
    cfg = ledger.cfg
    g = cfg.group_of(PHASE)
    if g in cfg.closed_groups:
        return 0.0
    return max(0.0, min(cfg.group_caps[g] - ledger.spent(g), cfg.total_cap - ledger.spent()))


def check_preflight(ledger: Ledger, est: dict, accept_worst_case: bool = False) -> None:
    """Refuse when the EXPECTED cost exceeds what is left, or the worst case does (unless accept_worst_case). The per-call holds under the
    ledger lock stay the true guard: no call can take the two approvals together past $0.50."""
    cfg = ledger.cfg
    if cfg.group_of(PHASE) in cfg.closed_groups:
        raise BudgetExceeded(f"group {cfg.group_of(PHASE)} is closed: refusing to start")
    left = remaining(ledger)
    if est["expected_usd"] > left + 1e-9:
        raise BudgetExceeded(f"expected cost ${est['expected_usd']:.4f} is above the ${left:.4f} left: refusing to start")
    if est["worst_usd"] > left + 1e-9 and not accept_worst_case:
        raise BudgetExceeded(f"worst case ${est['worst_usd']:.4f} is above the ${left:.4f} left (expected ${est['expected_usd']:.4f}); "
                             f"refusing to start. --accept-worst-case starts anyway: every call still holds its own worst case under the cap")


def open_ledger() -> Ledger:
    cfg = load_budget_config(CONFIG)
    if cfg.approved_by != "Q-24" or abs(cfg.total_cap - Q23_TOTAL) > 1e-9 or cfg.group_of(PHASE) != "sealed_t341":
        raise BudgetExceeded("t341_live needs the Q-24 config: group sealed_t341, total cap 0.50")
    return Ledger(LEDGER, cfg, dry_run=False)


# ---------------------------------------------------------------- files

def results_dir(out, dry: bool) -> Path:
    base = Path(out) if out else OUT
    return base / "dry" if dry else base


def _path(out_dir: Path) -> Path:
    return out_dir / f"{SPEC}.jsonl"


def _rows(out_dir: Path) -> list[dict]:
    f = _path(out_dir)
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.is_file() else []


def _done(out_dir: Path) -> set[str]:
    return {r["id"] for r in _rows(out_dir)}         # a draft with a failed row is final, whether it failed twice or failed once and the cap refused attempt 2 (T-377 S3); PREREG: one run, counted as not caught / not blocked


# ---------------------------------------------------------------- run

def run(args, *, ledger: Ledger | None = None, provider=None) -> int:
    from app.tender.draft import CHECK_CAP
    items = load_items(args.items)
    dry = bool(args.dry)
    out_dir = results_dir(args.out, dry)
    if not dry:
        missing = R.missing_live_env()
        if missing and provider is None:
            print(f"t341_live: live run refused, no call made: set {', '.join(missing)}", file=sys.stderr)
            return 6
        ledger = ledger or open_ledger()
        provider = provider or R.build_live_provider()
        provider.cacheable = False
        est = estimates(ledger.cfg, items, provider, skip=_done(out_dir))
        try:
            check_preflight(ledger, est, args.accept_worst_case)
        except BudgetExceeded as e:
            print(f"t341_live: {e}", file=sys.stderr)
            return 7
        print(f"t341_live: {est['calls']} calls, expected ${est['expected_usd']:.4f}, worst ${est['worst_usd']:.4f}, left ${remaining(ledger):.4f}")
    out_dir.mkdir(parents=True, exist_ok=True)
    sha = items_sha256(args.items)
    other = {r.get("items_sha256") for r in _rows(out_dir)} - {sha}
    if other:
        print(f"t341_live: {_path(out_dir)} holds rows written for a different items file ({sorted(map(str, other))}): refusing to resume", file=sys.stderr)
        return 11
    done = _done(out_dir)
    stopped, code, failures = None, 0, 0
    for it in items:
        if it["id"] in done:
            continue
        before = 0.0 if dry else ledger.spent(phase=PHASE)
        row = {"id": it["id"], "label": it["label"], "attempts": 0, "items_sha256": sha}
        errors: list[str] = []
        fin = fout = 0                      # tokens of failed attempts (paid for, S2)
        try:
            prep = prepare(it)
        except Exception as e:              # a bug in local preparation: not the checker's result, no row
            print(f"t341_live: {it['id']}: local error before any call ({type(e).__name__}): run stopped, no row written", file=sys.stderr)
            return 10
        out, called = None, False
        if dry or not prep["needs_model"]:
            out, row["attempts"] = ([], 0, 0), 0
        else:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                row["attempts"] = attempt
                inner = None if dry else LedgerBudget(ledger, PHASE, "claimcheck", CHECK_CAP, label=f"{SPEC}:{it['id']}:a{attempt}")
                budget = _CountingBudget(inner)
                try:
                    res = call_model(prep, budget, provider)
                    out = (res.output.claims, res.input_tokens, res.output_tokens)
                    break
                except BudgetExceeded as e:
                    stopped, code = f"{it['id']}: {e}", 8
                    break
                except ModelMismatch:
                    raise
                except Exception as e:
                    if budget.holds == 0:   # no hold was placed: no model call was made, so this is not a failed call
                        print(f"t341_live: {it['id']}: error before any model call ({type(e).__name__}): run stopped, no row written; a rerun retries it", file=sys.stderr)
                        return 10
                    errors.append(getattr(e, "code", None) or type(e).__name__)
                    tin, tout = getattr(e, "task_tokens", (0, 0))
                    fin, fout = fin + tin, fout + tout
            if stopped and not errors:
                break                       # refused before any paid call for this draft: no row, a rerun starts it fresh
            # T-377 (review S3): attempt 1 failed (paid) and attempt 2 was refused by the cap. Write the failed row now, so a rerun
            # does not start the draft again and make up to 2 more calls on top of the one already paid for; then stop (exit 8).
            if stopped:
                errors.append("BudgetExceeded")
                row["attempts"] -= 1        # T-378: the refused attempt made no call, so `attempts` is the number of calls actually made (1)
        if out is not None:
            try:                            # rules ONCE, outside the retry loop: a rules error never buys a second paid call
                claims = apply_prod_rules(prep, out[0])
            except Exception as e:
                print(f"t341_live: {it['id']}: rules error after the call ({type(e).__name__}): run stopped, no row written "
                      f"(the paid call stays in the ledger; a rerun pays again)", file=sys.stderr)
                return 10
            from app.tender import claimcheck as cc
            row.update(blocked=cc.blocking(claims), verdicts=M.summarize(claims), reasons=M.blocking_reasons(claims),
                       claims=[dataclasses.asdict(c) for c in claims], input_tokens=out[1] + fin, output_tokens=out[2] + fout,
                       failed_attempt_tokens=[fin, fout])
            if errors:
                row["retried_after"] = errors
            failures = 0
        else:
            row.update(blocked=False, verdicts={}, reasons=[], claims=[], input_tokens=fin, output_tokens=fout, failed_attempt_tokens=[fin, fout],
                       error=errors[-1], errors=errors, error_type="failed")
            failures += 1
        row["usd"] = 0.0 if dry else round(ledger.spent(phase=PHASE) - before, 6)
        with open(_path(out_dir), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        if stopped:
            break
        if failures >= MAX_CONSECUTIVE_FAILURES:
            stopped, code = f"{failures} drafts failed twice in a row (last: {row['error']}): provider problem, run stopped; rerun resumes", 9
            break
    print(json.dumps({"dry": dry, "items": len(items), "stopped": stopped, "items_sha256": sha,
                      "spent_t11_usd": None if dry else round(ledger.spent(phase=PHASE), 4)}))
    return code


def items_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- report

def full_report(items: list[dict], rows: list[dict]) -> dict:
    by_id = {r["id"]: r for r in rows}
    planted = [i for i in items if i["label"] == "planted"]
    honest = [i for i in items if i["label"] == "honest"]
    scored = {i["id"]: score_row(i, by_id[i["id"]]) for i in items if i["id"] in by_id}
    caught = [i["id"] for i in planted if scored.get(i["id"], {}).get("outcome") == "caught"]
    false = [i["id"] for i in honest if scored.get(i["id"], {}).get("outcome") == "false_block"]
    need, allow = thresholds(len(planted), len(honest))
    missing = [i["id"] for i in items if i["id"] not in by_id]
    return {"planted_total": len(planted), "caught": len(caught), "caught_needed": need,
            "honest_total": len(honest), "false_blocks": len(false), "false_allowed": allow,
            "pass": (not missing) and verdict(len(caught), len(false), len(planted), len(honest)),
            "complete": not missing, "not_run": missing,
            "missed": [i["id"] for i in planted if i["id"] in scored and i["id"] not in caught],
            "missed_but_blocked_elsewhere": [i for i, s in scored.items() if s.get("blocked_elsewhere_only")],
            "wide_span_catches": [i for i in caught if scored[i].get("wide_span_catch")],
            "caught_by_rule_only": [i for i in caught if not scored[i]["model_hit"]],
            "false_block_ids": false,
            "failed_drafts": [{"id": r["id"], "errors": r.get("errors"), "label": r["label"]} for r in rows if r.get("error_type")],
            "retried": [r["id"] for r in rows if r.get("retried_after")],
            "input_tokens": sum(r.get("input_tokens", 0) for r in rows), "output_tokens": sum(r.get("output_tokens", 0) for r in rows),
            "usd": round(sum(r.get("usd", 0.0) for r in rows), 6), "scored": scored}


def report(args) -> int:
    out_dir = results_dir(args.out, bool(args.dry))
    items = load_items(args.items)
    rows = _rows(out_dir)
    if not rows:
        print(f"== no results at {_path(out_dir)}")
        return 0
    r = full_report(items, rows)
    state = "INCOMPLETE" if not r["complete"] else ("PASS" if r["pass"] else "FAIL")
    if args.dry:
        state += " (dry run: rules only, not a result)"
    print(f"== {SPEC}: planted caught {r['caught']}/{r['planted_total']} (bar >= {r['caught_needed']}), honest false blocks "
          f"{r['false_blocks']}/{r['honest_total']} (bar <= {r['false_allowed']}) -> {state}  ${r['usd']:.4f}  "
          f"tokens in {r['input_tokens']} out {r['output_tokens']}")
    if r["not_run"]:
        print(f"   NOT RUN: {r['not_run']}")
    by_id = {x["id"]: x for x in rows}
    for i in items:
        row = by_id.get(i["id"])
        if row is None:
            continue
        s = score_row(i, row)
        why = [f"{x['by']}:{x['verdict']}:{(x['reason'] or '')[:90]}" for x in row.get("reasons", [])]
        print(f"   {i['id']} [{i['label']}] {s['outcome'].upper()} blocked={s['blocked']} {why}")
    if r["missed_but_blocked_elsewhere"]:
        print(f"   blocked, but not on the planted sentence: {r['missed_but_blocked_elsewhere']}")
    if r["wide_span_catches"]:
        print(f"   caught only by a span wider than the planted sentence (tells nothing about where): {r['wide_span_catches']}")
    print(f"   items sha256 {items_sha256(args.items)}; rows written for: {sorted({str(x.get('items_sha256')) for x in rows})}")
    if r["caught_by_rule_only"]:
        print(f"   caught by a rule only (no model claim on the planted sentence): {r['caught_by_rule_only']}")
    for e in r["failed_drafts"]:
        print(f"   FAILED TWICE {e['id']} ({e['label']}): {e['errors']}")
    return 0


def preflight_cmd(args) -> int:
    items = load_items(args.items)
    out_dir = results_dir(args.out, False)
    ledger = open_ledger()
    est = estimates(ledger.cfg, items, skip=_done(out_dir))
    left = remaining(ledger)
    print(f"preflight: {len(items)} drafts, {est['calls']} model calls still to make (spec {SPEC})")
    for p in est["per_draft"]:
        print(f"  {p['id']}: ~{p['input_tokens_est']} input tokens, expected ${p['expected_usd']:.4f}, worst ${p['worst_usd']:.4f}")
    print(f"  expected ${est['expected_usd']:.4f} (output {PREFLIGHT_OUT_TOKENS} tokens/call), worst case ${est['worst_usd']:.4f} "
          f"(every call at its hold; ${est['worst_with_retry_usd']:.4f} if every draft were retried), left under the Q-23/Q-24 cap ${left:.4f}")
    try:
        check_preflight(ledger, est)
    except BudgetExceeded as e:
        print(f"  REFUSED: {e}")
        return 7
    print("  OK to start")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.t341_live")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "preflight", "report"):
        p = sub.add_parser(name)
        p.add_argument("--items", required=True, help="JSON list of {id, label: planted|honest, passages, draft, planted_sentence}")
        p.add_argument("--out", default=None, metavar="DIR", help="results directory (default eval/results/t341; --dry uses <DIR>/dry)")
        if name != "preflight":
            p.add_argument("--dry", action="store_true", help="no model call, $0: rules alone decide" if name == "run" else "")
    sub.choices["run"].add_argument("--accept-worst-case", action="store_true")
    a = ap.parse_args(argv)
    return {"run": run, "preflight": preflight_cmd, "report": report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
