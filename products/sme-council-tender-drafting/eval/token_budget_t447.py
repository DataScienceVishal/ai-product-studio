"""T-447: settled-token statistics from the eval ledgers and reservation (hold) estimates for a trial day.
Run: cd app/backend && python ../../eval/token_budget_t447.py   (reads eval/ledger*.jsonl; no model calls, no secrets)"""
import json, math, statistics as st, sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL.parent / "app/backend"))
from app.tender.extract import EXTRACT_SPEC          # noqa: E402
from app.tender.draft import DRAFT_SPEC              # noqa: E402
from app.tender.claimcheck import CLAIMCHECK_SPEC    # noqa: E402
from app.billing import PLANS                        # noqa: E402
from app.config import Settings                      # noqa: E402

rows = {}
for f in ("ledger.jsonl", "ledger_q23.jsonl"):
    for line in (EVAL / f).read_text().splitlines():
        d = json.loads(line)
        if d["kind"] == "settle" and not d.get("failed") and d["task"] in ("extract", "draft", "claimcheck"):
            rows.setdefault(d["task"], []).append((d["input_tokens"], d["output_tokens"]))

def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, math.ceil(p * len(xs)) - 1)]
stats = {}
print("settled successful calls, gpt-5-mini (input + output tokens)")
for t, v in rows.items():
    tot = [a + b for a, b in v]
    stats[t] = dict(n=len(v), mean=st.mean(tot), p50=pct(tot, .5), p90=pct(tot, .9), max=max(tot), mean_in=st.mean(a for a, _ in v), mean_out=st.mean(b for _, b in v))
    print(f"  {t:10s} n={len(v):4d} mean={stats[t]['mean']:7.0f} p50={stats[t]['p50']:6d} p90={stats[t]['p90']:6d} max={stats[t]['max']:6d} (mean in {stats[t]['mean_in']:.0f}, out {stats[t]['mean_out']:.0f})")

s = Settings(env="test", app_base_url="https://app.test", cookie_secure=True)
HEAD = s.ai_reasoning_headroom  # azure responses API adds this to every call's reservation
print(f"\ncaps: trial/day {PLANS['trial'].ai_daily_tokens}, trial/month {PLANS['trial'].ai_monthly_tokens}, global/day {s.ai_global_daily_tokens}, "
      f"trial pool/day {int(s.ai_global_daily_tokens * s.ai_trial_share)}, headroom {HEAD}")
print("\nreservation (hold) = system bytes + user bytes + max_output + headroom; user bytes approximated as (settled input tokens x 4 - system bytes)")
holds = {}
for name, spec in (("extract", EXTRACT_SPEC), ("draft", DRAFT_SPEC), ("claimcheck", CLAIMCHECK_SPEC)):
    sysb = len(spec.system.encode()) + 400  # + the injection rule appended by full_system (approx.)
    user_mean = max(stats[name]["mean_in"] * 4 - sysb, 0)
    user_p90 = max(pct([a for a, _ in rows[name]], .9) * 4 - sysb, 0)
    holds[name] = dict(mean=int(sysb + user_mean + spec.max_output_tokens + HEAD), p90=int(sysb + user_p90 + spec.max_output_tokens + HEAD))
    print(f"  {name:10s} max_output={spec.max_output_tokens:5d} system~{sysb:5d} B  hold mean~{holds[name]['mean']:6d}  hold p90~{holds[name]['p90']:6d}")

CALLS_CC = 1.4
def pack(q, extract_calls=2):
    e = extract_calls * stats["extract"]["mean"]; d = q * stats["draft"]["mean"]; c = q * CALLS_CC * stats["claimcheck"]["mean"]
    return e, d, c, e + d + c
print(f"\nS04 pack: 9 real questions, extract calls = 2 (assumed; ledger S04 extract rows below)")
e, d, c, tot = pack(9); print(f"  extract {e:.0f} + draft {d:.0f} + check {c:.0f} = {tot:.0f} settled tokens")
per_q = stats["draft"]["mean"] + CALLS_CC * stats["claimcheck"]["mean"]
print(f"  per question draft+check = {per_q:.0f}")
day = PLANS["trial"].ai_daily_tokens; pool = int(s.ai_global_daily_tokens * s.ai_trial_share)
for label, cap in (("one trial tenant (30k/day)", day), ("studio trial pool (49k/day, ALL tenants)", pool), ("global (98k/day, ALL tenants incl. paid)", s.ai_global_daily_tokens)):
    ext = 2 * stats["extract"]["mean"]
    print(f"  {label}: after extraction, {int((cap - ext) // per_q)} questions can be drafted AND checked; "
          f"drafted only (no check): {int((cap - ext) // stats['draft']['mean'])}")
print(f"  peak concurrent holds per tenant (ai_calls_per_tenant_at_once={s.ai_calls_per_tenant_at_once}): "
      f"2 x draft p90 hold = {2 * holds['draft']['p90']}, 2 x claimcheck p90 hold = {2 * holds['claimcheck']['p90']}, extract p90 hold = {holds['extract']['p90']}")
print(f"  a single claimcheck p90 hold vs what is left after 9 drafts: {holds['claimcheck']['p90']} vs {day - 9 * int(stats['draft']['mean']) - 2 * int(stats['extract']['mean'])}")

# ---- sequential simulation: a call is refused when settled-used + its hold > cap (reserve() in app/ai.py); mean sizes, one call at a time ----
def simulate(cap, extract_calls=2, draft_first=True, hold_key="mean", settled_key="mean", used0=0):
    used, drafted, checked, log = used0, 0, 0, []
    def call(name):
        nonlocal used
        if used + holds[name][hold_key] > cap:
            return False
        used += stats[name][settled_key]; return True
    for _ in range(extract_calls):
        if not call("extract"): return dict(used=used, drafted=0, checked=0, stop="extract refused")
    for q in range(9):
        if not call("draft"): return dict(used=used, drafted=drafted, checked=checked, stop=f"draft {q+1} refused at used={used:.0f}")
        drafted += 1
    for q in range(drafted):
        ok = call("claimcheck")
        if ok and q % 5 < 2: ok = call("claimcheck")  # ~1.4 calls per draft
        if not ok: return dict(used=used, drafted=drafted, checked=checked, stop=f"check {q+1} refused at used={used:.0f}")
        checked += 1
    return dict(used=used, drafted=drafted, checked=checked, stop="all done")
print("\nsequential simulation with HOLDS (draft all questions, then check all), mean hold and mean settled:")
for label, cap in (("trial 30k", 30_000), ("trial 45k", 45_000), ("trial 49k (pool)", 49_000), ("trial 80k (needs bigger global cap)", 80_000), ("paid, no daily cap (global 98k)", 98_000)):
    print(f"  {label:38s} {simulate(cap)}")
print("same, extraction only for a pack whose questions are drafted one at a time (hold p90):")
for label, cap in (("trial 30k", 30_000), ("trial 49k (pool)", 49_000)):
    print(f"  {label:38s} {simulate(cap, hold_key='p90', settled_key='p90')}")
need = 0
for cap in range(30_000, 200_001, 500):
    r = simulate(cap)
    if r["stop"] == "all done": need = cap; break
print(f"smallest daily cap (500 steps) that finishes the 9-question pack with mean sizes: {need}")
