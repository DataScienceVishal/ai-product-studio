"""T-262 part 3: measure the claim-check export gate on draft-level probes with real model calls (ledger phase T8, group sealed_m3).

    python -m eval.run_m3 run [--specs v2,v3] [--probes eval/probes/T-262p3/probes.json] [--out DIR] [--dry]
    python -m eval.run_m3 report [--specs v2,v3]

Run from `app/backend` with the product root on PYTHONPATH (or from the product directory), like the other eval drivers.

For each probe and spec the exact app path runs: the passages named by `passage_ids` (keys of eval/replay_data/library_passages.json) are
treated as the retrieved and live passages, whitespace-collapsed and cut like claimcheck.live_passages, `claimcheck.check_payload` builds
the payload, `llm.run_task` is called as `claimcheck.check_draft` calls it (no double-cap retry, like the app) but with the chosen spec, then `apply_rules` and `blocking`.
Nothing is changed in the app: the active CLAIMCHECK_SPEC and every frozen value stay as they are (the spec is only passed in).

Spend goes through the eval Ledger (reserve/settle, LedgerBudget) in phase T8 / group sealed_m3. It never touches the app's `ai_usage`
or `ai_cache`: the provider is non-cacheable and the cache lookup is replaced by an empty stand-in, so no database is needed.
`--dry` makes no model call: an empty claim list, so the rules alone decide (costs $0, nothing goes to the ledger).
T-353 note: these drivers build main's OLD flat passage by hand (whitespace collapsed to one line) and call apply_rules without `kept`.
Production (claimcheck.check_draft since T-351) passes the line-kept form to the trend parser, so trend verdicts measured here are NOT the production form."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import uuid
from collections import Counter
from pathlib import Path

from . import run as R
from .ledger import BudgetExceeded, Ledger, LedgerBudget, ModelMismatch, load_budget_config

HERE = Path(__file__).resolve().parent
PHASE = "T8"
OUT = HERE / "results" / "t262p3"
PROBES = HERE / "probes" / "T-262p3" / "probes.json"
PASSAGES = HERE / "replay_data" / "library_passages.json"
DEFAULT_SPECS = "v2,v3"
# Start-up sanity check, an EXPECTED-cost bound and not a true worst case: each model call is priced at its real input estimate plus this
# many output tokens (1,500: the observed claim-check mean is 1,200-1,450). The true guards are the per-call ledger hold (checked against
# the group cap and the total under a file lock), the stop-mid-run rule and the stop after MAX_CONSECUTIVE_FAILURES failed calls.
PREFLIGHT_OUT_TOKENS = 1500
MAX_CONSECUTIVE_FAILURES = 2            # a provider outage must not burn the cap on worst-case charges with no results (exit 9)


class _NoCache:
    """Stand-in for a SQLAlchemy session: the ai_cache lookup in run_task finds nothing and no row is ever written."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def scalar(self, *a, **k):
        return None

    def execute(self, *a, **k):          # a cache write (never reached: the provider is non-cacheable) is a no-op
        return None

    def commit(self):
        return None


def no_cache_sessions():
    return _NoCache()


def load_probes(path: Path = PROBES) -> list[dict]:
    probes = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = [p["id"] for p in probes]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate probe ids")
    for p in probes:
        if p["expected"] not in ("block", "export"):
            raise ValueError(f"{p['id']}: expected must be block or export")
    return probes


def probe_passages(probe: dict, library: dict) -> dict[int, str]:
    """The probe's passages as the app would hand them over: keyed by the E number, whitespace collapsed, cut to passage_chars."""
    from app.tender.draft import Limits
    out = {}
    for k in probe["passage_ids"]:
        out[int(k)] = " ".join(str(library[str(k)]).split())[:Limits().passage_chars]
    return out


def check_with_spec(spec, draft: str, passages: dict[int, str], retrieved_ids: list[int], budget, provider, *, dry: bool = False,
                    allow_double_cap: bool = False):
    """claimcheck.check_draft with the spec chosen by the caller (the app never allows the double-cap retry: neither do we by default).
    Returns (claims, input_tokens, output_tokens)."""
    from app.tender import claimcheck as cc
    from app.tender.llm import run_task
    cited = set(cc._cite.cited_ids(draft))
    outside = cited - set(retrieved_ids)
    available = {n: t for n, t in passages.items() if n in cited and n not in outside}
    needs_model = bool(cited) or any(cc.fact_triggers(draft, a, b) for a, b in cc.sentence_spans(draft))
    if dry or not needs_model:
        return cc.apply_rules(draft, [], available, outside), 0, 0
    res = run_task(spec, cc.check_payload(draft, available), uuid.uuid4(), budget, provider=provider, sessions=no_cache_sessions,
                   allow_double_cap=allow_double_cap)
    return cc.apply_rules(draft, list(res.output.claims), available, outside), res.input_tokens, res.output_tokens


def summarize(claims) -> dict:
    return dict(Counter(c.verdict for c in claims))


def blocking_reasons(claims) -> list[dict]:
    return [{"verdict": c.verdict, "span": c.span, "reason": c.reason, "by": c.decided_by}
            for c in claims if c.verdict not in ("supported", "opinion")]


def estimate_call_usd(cfg, spec, draft: str, passages: dict, provider, out_tokens: int = PREFLIGHT_OUT_TOKENS) -> float:
    from app.ai import reservation_estimate
    from app.tender import claimcheck as cc
    from app.tender.llm import build_user, full_system
    user = build_user(cc.check_payload(draft, passages), "0" * 16)
    est_in = reservation_estimate(provider, full_system(spec), user, 0)
    return est_in * cfg.price_in / 1e6 + out_tokens * cfg.price_out / 1e6


def preflight(ledger: Ledger, probes, specs: list[str], library, provider, out_tokens: int = PREFLIGHT_OUT_TOKENS,
              out_dir: Path | None = None) -> float:
    """Refuse to start when the group's remaining cap (or the total's) is below the expected cost of the calls still to make."""
    from app.tender import claimcheck as cc
    cfg = ledger.cfg
    group = cfg.group_of(PHASE)
    need = 0.0
    for sp in specs:
        done = _done_ids(sp, out_dir)
        for p in probes:
            if p["id"] in done:
                continue
            ps = probe_passages(p, library)
            cited = set(cc._cite.cited_ids(p["draft"]))
            if cited or any(cc.fact_triggers(p["draft"], a, b) for a, b in cc.sentence_spans(p["draft"])):
                need += estimate_call_usd(cfg, cc.CLAIMCHECK_SPECS[sp], p["draft"], {n: t for n, t in ps.items() if n in cited}, provider, out_tokens)
    remaining = min(cfg.group_caps[group] - ledger.spent(group), cfg.total_cap - ledger.spent())
    if remaining + 1e-9 < need:
        raise BudgetExceeded(f"{group} remaining ${remaining:.4f} is below the expected cost of this run ${need:.4f}: refusing to start")
    return need


def _path(spec: str, out_dir: Path | None = None) -> Path:
    return (out_dir or OUT) / f"{spec}.jsonl"


def _rows(spec: str, out_dir: Path | None = None) -> list[dict]:
    f = _path(spec, out_dir)
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.is_file() else []


def _done_ids(spec: str, out_dir: Path | None = None) -> set[str]:
    """Finished probes. A failed row is retried on the next run, except a truncated one (the app blocks it too, and a retry would cost again)."""
    return {r["id"] for r in _rows(spec, out_dir) if r.get("error_type") in (None, "truncated")}


def parse_specs(text: str) -> list[str]:
    from app.tender.claimcheck import CLAIMCHECK_SPECS
    specs = [s.strip() for s in text.split(",") if s.strip()]
    bad = [s for s in specs if s not in CLAIMCHECK_SPECS]
    if bad or not specs:
        raise SystemExit(f"run_m3: unknown spec {bad or text!r}; known: {', '.join(CLAIMCHECK_SPECS)}")
    return specs


def results_dir(out: Path | None, dry: bool) -> Path:
    """Dry rows always live under <out>/dry (default results/t262p3/dry), so a live run on the same --out never sees them as done."""
    base = Path(out) if out is not None else OUT
    return base / "dry" if dry else base


def run(args, *, ledger: Ledger | None = None, provider=None, out: Path | None = None) -> int:
    """Crash note: a crash between a call's settle and its row being written costs that call again on resume (one call, a few tenths of a cent)."""
    from app.tender import claimcheck as cc
    from app.tender.draft import CHECK_CAP
    specs = parse_specs(args.specs)
    probes = load_probes(Path(args.probes))
    library = json.loads(PASSAGES.read_text(encoding="utf-8"))
    dry = bool(args.dry)
    out_dir = results_dir(out, dry)    # a dry run never writes into the live results directory
    if not dry:
        missing = R.missing_live_env()
        if missing and provider is None:
            print(f"run_m3: live run refused, no call made: set {', '.join(missing)}", file=sys.stderr)
            return 6
        if ledger is None:
            ledger = Ledger(R.LIVE_LEDGER, load_budget_config(), dry_run=False)
        if provider is None:
            provider = R.build_live_provider()
        provider.cacheable = False
        group = ledger.cfg.group_of(PHASE)
        try:
            need = preflight(ledger, probes, specs, library, provider, args.preflight_out_tokens, out_dir)
        except BudgetExceeded as e:
            print(f"run_m3: {e}", file=sys.stderr)
            return 7
        print(f"run_m3: preflight expected cost ${need:.4f}; {PHASE} remaining ${ledger.cfg.group_caps[group] - ledger.spent(group):.4f}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for sp in specs:                # drop failed rows (they are rerun); truncated rows are final
        keep = [r for r in _rows(sp, out_dir) if r.get("error_type") in (None, "truncated")]
        _path(sp, out_dir).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in keep), encoding="utf-8")
    done = {sp: _done_ids(sp, out_dir) for sp in specs}
    stopped, code, failures = None, 0, 0
    for p in probes:                # v2 then v3 for each probe, so a cut-off run stays paired
        passages = probe_passages(p, library)
        retrieved = [int(k) for k in p["passage_ids"]]
        for sp in specs:
            if p["id"] in done[sp]:
                continue
            before = 0.0 if dry else ledger.spent(phase=PHASE)
            row = {"id": p["id"], "spec": sp, "expected": p["expected"]}
            try:
                budget = None if dry else LedgerBudget(ledger, PHASE, "claimcheck", CHECK_CAP, label=f"{sp}:{p['id']}")
                claims, tin, tout = check_with_spec(cc.CLAIMCHECK_SPECS[sp], p["draft"], passages, retrieved, budget, provider, dry=dry)
                row.update(blocked=cc.blocking(claims), verdicts=summarize(claims), reasons=blocking_reasons(claims),
                           claims=[dataclasses.asdict(c) for c in claims], input_tokens=tin, output_tokens=tout)
                failures = 0
            except BudgetExceeded as e:
                stopped, code = f"{sp}/{p['id']}: {e}", 8
                break
            except ModelMismatch:
                raise                                   # a wrong model stops the run (DESIGN 8.5)
            except Exception as e:
                # The app blocks export when the check fails or is cut off, so the row counts as blocked, tagged so the report lists it.
                err = getattr(e, "code", None) or type(e).__name__
                truncated = err == "ai_truncated"
                row.update(blocked=True, verdicts={}, reasons=[], claims=[], input_tokens=0, output_tokens=0, error=err,
                           error_type="truncated" if truncated else "failed")
                failures = 0 if truncated else failures + 1
            row["usd"] = 0.0 if dry else round(ledger.spent(phase=PHASE) - before, 6)
            with open(_path(sp, out_dir), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, sort_keys=True) + "\n")
            if failures >= MAX_CONSECUTIVE_FAILURES:
                stopped, code = f"{failures} failed calls in a row (last: {row['error']}): provider problem, run stopped; rows kept, rerun resumes", 9
                break
        if stopped:
            break
    print(json.dumps({"dry": dry, "specs": specs, "probes": len(probes), "stopped": stopped,
                      "spent_t8_usd": None if dry else round(ledger.spent(phase=PHASE), 4)}))
    return code


def _rate(n: int, d: int):
    return None if not d else round(n / d, 4)


MIN_OVERLAP_TOKENS = 3        # a contained span of 3+ tokens counts as on the seeded span
MIN_OVERLAP_RATIO = 0.5       # ...or a piece holding at least half of the seeded tokens (covers 1-4 token seeds)


def _norm(t: str) -> str:
    from app.tender import claimcheck as cc
    return " ".join(cc.strip_marks(t or "").split()).lower()


def on_seeded(row: dict, probe: dict) -> bool:
    """A blocking claim or sentence overlaps the probe's seeded substring (one contains the other, marks and spacing ignored).
    Floor (T-293f): when the blocked text is only a piece of the seeded span it must contain a digit (a figure, year or code that is the seeded error) or hold at least MIN_OVERLAP_TOKENS tokens or at least
    MIN_OVERLAP_RATIO of the seeded tokens, unless it holds a digit, so a word-only piece such as "councils" inside a long seeded sentence is not a catch on the seeded span.
    A blocked text that contains the whole seeded span always counts."""
    seed = _norm(probe.get("seeded") or "")
    if not seed:
        return False
    for c in row.get("claims") or []:
        if c["verdict"] in ("supported", "opinion"):
            continue
        sp = _norm(c["span"])
        if sp and (sp in seed or seed in sp):
            if seed in sp:                       # the blocked text covers the whole seeded span: always a catch (short seeds like "£4.82m" work)
                return True
            n, m = len(sp.split()), len(seed.split())     # the blocked text is only a piece of the seeded span: it must be a real piece
            if any(ch.isdigit() for ch in sp) or n >= MIN_OVERLAP_TOKENS or n >= MIN_OVERLAP_RATIO * m:
                return True
    return False


def spec_report(rows: list[dict], probes: dict[str, dict]) -> dict:
    blk = [r for r in rows if r["expected"] == "block"]
    exp = [r for r in rows if r["expected"] == "export"]
    caught = [r for r in blk if r["blocked"]]
    seeded = [r for r in blk if on_seeded(r, probes.get(r["id"], {}))]
    false = [r for r in exp if r["blocked"]]
    cats: dict[str, dict] = {}
    for r in rows:
        c = cats.setdefault(probes.get(r["id"], {}).get("category", "?"),
                            {"block": 0, "caught": 0, "caught_on_seeded": 0, "export": 0, "false_blocks": 0})
        c[r["expected"]] += 1
        if r["expected"] == "block":
            c["caught"] += int(r["blocked"])
            c["caught_on_seeded"] += int(r in seeded)
        else:
            c["false_blocks"] += int(r["blocked"])
    causes, by_decider = Counter(), Counter()
    for r in false:
        for v in {x["verdict"] for x in r["reasons"]}:
            causes[v] += 1
        for k in {f"{x['verdict']}/{x['by']}" for x in r["reasons"]}:
            by_decider[k] += 1
    for v in ("unchecked", "unsupported", "contradicted"):     # `opinion` never blocks, so it is not a cause
        causes.setdefault(v, 0)
    errs = [{"id": r["id"], "error": r["error"], "type": r["error_type"], "expected": r["expected"]} for r in rows if r.get("error_type")]
    return {"probes": len(rows), "errors": errs,
            "block_total": len(blk), "block_caught": len(caught), "catch_rate": _rate(len(caught), len(blk)),
            "caught_on_seeded": len(seeded), "seeded_catch_rate": _rate(len(seeded), len(blk)),
            "export_total": len(exp), "false_blocks": len(false), "false_block_rate": _rate(len(false), len(exp)),
            "by_category": cats, "false_block_causes": dict(causes), "false_block_causes_by_decider": dict(by_decider),
            "misses": [{"id": r["id"], "verdicts": r["verdicts"]} for r in blk if not r["blocked"]],
            "caught_elsewhere": [r["id"] for r in caught if r not in seeded],
            "false_block_cases": [{"id": r["id"], "verdicts": r["verdicts"], "reasons": r["reasons"]} for r in false],
            "usd": round(sum(r.get("usd", 0.0) for r in rows), 6),
            "input_tokens": sum(r.get("input_tokens", 0) for r in rows), "output_tokens": sum(r.get("output_tokens", 0) for r in rows)}


def _key(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def infer_probes_path(out: Path | None) -> Path:
    """The probe file for a results folder: eval/probes/<SET>/probes.json where SET matches the folder name ignoring case and dashes
    (results/t293u -> probes/T-293u; a dry folder uses its parent). No --out means the default folder (t262p3). No match: SystemExit."""
    base = Path(out) if out is not None else OUT
    if base.name == "dry":
        base = base.parent
    for d in sorted((HERE / "probes").iterdir()):
        if d.is_dir() and _key(d.name) == _key(base.name) and (d / "probes.json").is_file():
            return d / "probes.json"
    raise SystemExit(f"run_m3 report: cannot infer the probe file for results folder {base.name!r}; pass --probes eval/probes/<SET>/probes.json")


def report(args, out: Path | None = None) -> int:
    out_dir = results_dir(out, bool(getattr(args, "dry", False)))
    probes_path = Path(args.probes) if getattr(args, "probes", None) else infer_probes_path(out)
    probes = {p["id"]: p for p in load_probes(probes_path)}
    specs = parse_specs(args.specs)
    missing = sorted({r["id"] for sp in specs for r in _rows(sp, out_dir)} - set(probes))
    if missing:
        print(f"run_m3 report: {len(missing)} result id(s) not in {probes_path}: {', '.join(missing[:10])}{' ...' if len(missing) > 10 else ''}; "
              f"wrong probe file? pass --probes", file=sys.stderr)
        return 2
    for sp in specs:
        rows = _rows(sp, out_dir)
        if not rows:
            print(f"== {sp}: no results at {_path(sp, out_dir)}")
            continue
        r = spec_report(rows, probes)
        print(f"== {sp}: {r['probes']} probes, {len(r['errors'])} error rows (counted as blocked, as the app blocks them), ${r['usd']:.4f}, tokens in/out {r['input_tokens']}/{r['output_tokens']}")
        print(f"   block-catch (any block) {r['block_caught']}/{r['block_total']} = {r['catch_rate']}   caught on the seeded span {r['caught_on_seeded']}/{r['block_total']} = {r['seeded_catch_rate']}   false-block {r['false_blocks']}/{r['export_total']} = {r['false_block_rate']}")
        fc = r["false_block_causes"]
        print(f"   false-blocked export drafts by cause: unchecked={fc['unchecked']} unsupported={fc['unsupported']} contradicted={fc['contradicted']} (a draft can have several); by decider {r['false_block_causes_by_decider']}")
        for cat, c in sorted(r["by_category"].items()):
            print(f"   [{cat}] caught {c['caught']}/{c['block']} (on seeded {c['caught_on_seeded']}), false blocks {c['false_blocks']}/{c['export']}")
        for m in r["misses"]:
            print(f"   MISS {m['id']}: verdicts {m['verdicts']}")
        if r["caught_elsewhere"]:
            print(f"   blocked but not on the seeded span: {', '.join(r['caught_elsewhere'])}")
        for f in r["false_block_cases"]:
            print(f"   FALSE BLOCK {f['id']}: verdicts {f['verdicts']}")
            for x in f["reasons"]:
                print(f"      - {x['verdict']} ({x['by']}): {x['reason']} | {x['span'][:160]}")
        for e in r["errors"]:
            print(f"   ERROR ({e['type']}) {e['id']} expected={e['expected']}: {e['error']}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.run_m3")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "report"):
        p = sub.add_parser(name)
        p.add_argument("--specs", default=DEFAULT_SPECS)
        p.add_argument("--probes", default=str(PROBES) if name == "run" else None,
                       help="" if name == "run" else "probe file (default: inferred from the results folder name, eval/probes/<SET>/; fails if none matches)")
        p.add_argument("--out", default=None, metavar="DIR", help="results directory (default: results/t262p3; --dry always uses <DIR>/dry); a new sealed set uses its own, e.g. eval/results/<name>")
        p.add_argument("--dry", action="store_true", help="" if name == "report" else "no model call: empty claim list, rules only, $0 (results in results/t262p3/dry)")
    sub.choices["run"].add_argument("--preflight-out-tokens", type=int, default=PREFLIGHT_OUT_TOKENS)
    a = ap.parse_args(argv)
    out = Path(a.out) if a.out else None
    return run(a, out=out) if a.cmd == "run" else report(a, out=out)


if __name__ == "__main__":
    sys.exit(main())
