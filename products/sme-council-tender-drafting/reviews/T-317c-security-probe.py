"""T-317c security probe: timing, exception and Unicode-bypass probes for `_year_row_conflict` (wrong-year figure rule).
Runnable on main and on the branch: `python3 reviews/T-317c-security-probe.py [path/to/app/backend]` from the product folder.
On main the rule does not exist; the full `apply_rules` route is timed and probed on both so flips show. All text is invented."""
from __future__ import annotations

import random
import sys
import time
from pathlib import Path

BACKEND = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "app" / "backend"
sys.path.insert(0, str(BACKEND))
from app.tender import claimcheck as cc  # noqa: E402

HAS = hasattr(cc, "_year_row_conflict")
print(f"backend={BACKEND} has_year_row_conflict={HAS}")


def item(span, quote):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)


def blocks(claim, quote, passage):
    return bool(cc.blocking(cc.apply_rules(claim, [item(claim, quote)], {1: passage}, set())))


def timed(f, *a):
    t = time.perf_counter()
    try:
        r = f(*a)
    except Exception as e:  # noqa: BLE001
        r = f"RAISE {type(e).__name__}"
    return r, time.perf_counter() - t


N = 30_000
SPAN20 = "Turnover in 2025 was " + " and ".join(f"£{i}.5m" for i in range(40)) + " [E-1]."
SHAPES = {
    "many_years_spaces": " ".join(str(1900 + i % 200) for i in range(N // 5)),
    "many_years_in": " ".join(f"in {1900 + i % 200}" for i in range(N // 8)),
    "many_pipe_units": "".join(f"| {2000 + i % 30} | {i} | " for i in range(N // 14))[:N],
    "empty_pipes": ("| " * (N // 2))[:N],
    "pipe_pairs_digit": "".join(f"| | {i % 10}" for i in range(N // 5))[:N],
    "digit_run": "2025 " + "1" * N + " 2026",
    "digit_commas": "2025 " + "1," * (N // 2) + " 2026",
    "fy_spellings": " ".join(f"FY{2000 + i % 50}/{(i % 50 + 1) % 100:02d}; 20{i % 50:02d}–20{(i % 50 + 1) % 100:02d}; "
                             f"{2000 + i % 50} to {2001 + i % 50}." for i in range(N // 60)),
    "fy_end": " ".join(f"the financial year ended 31 March {2000 + i % 50}." for i in range(N // 45)),
    "to_chain": " to ".join(str(2000 + i % 60) for i in range(N // 8)),
    "unicode_dashes": "".join(f"{2000 + i % 50}–{i % 100:02d} − {i} ‐ " for i in range(N // 16))[:N],
    "fullwidth_digits": " ".join("２０２" + chr(0xFF10 + i % 10) + " 20２" + chr(0xFF10 + i % 10) for i in range(N // 11)),
    "arabic_digits": " ".join("20" + chr(0x660 + i % 10) * 2 + " in 2025" for i in range(N // 13)),
    "sentences": "".join(f"In {2000 + i % 40} it was {i}. " for i in range(N // 18))[:N],
    "newlines": "".join(f"{2000 + i % 40}\n{i}\n\n" for i in range(N // 10))[:N],
    "whitespace_years": "".join(f"2025{' ' * 200}to{' ' * 200}" for _ in range(N // 405)),
}
SPANS = {"span40figs": SPAN20, "span30kb": "Turnover in 2025 was £1.5m " + " ".join(f"{i}" for i in range(N // 6))[:N] + " [E-1]."}

worst_rule = worst_route = 0.0
print("\n== timing (s): rule = _year_row_conflict direct, route = full apply_rules with quote[:3000] and 30 KB passage ==")
for sn, span in SPANS.items():
    for qn, quote in SHAPES.items():
        r1, t1 = timed(cc._year_row_conflict, span, quote) if HAS else ("n/a", 0.0)
        r2, t2 = timed(blocks, span[:3000], quote[:3000], quote)
        worst_rule, worst_route = max(worst_rule, t1), max(worst_route, t2)
        print(f"{sn:11s} {qn:18s} rule={t1:6.3f} ({r1}) route={t2:6.3f} ({r2})")
print(f"WORST rule={worst_rule:.3f}s route={worst_route:.3f}s")

print("\n== exceptions: random fuzz of _year_row_conflict and the route (any RAISE in the rule ends up fail-closed in the guard) ==")
rng = random.Random(317)
ALPH = list("0123456789 |;.\n/-to FYin£%,m") + ["2025", "2026", "2024 to 2025", "–", "２", "٢", "​", "31 March "]
raises = 0
for _ in range(3000):
    s = "".join(rng.choice(ALPH) for _ in range(rng.randint(1, 40)))
    q = "".join(rng.choice(ALPH) for _ in range(rng.randint(1, 120)))
    if HAS:
        r, _t = timed(cc._year_row_conflict, s, q)
        if isinstance(r, str):
            raises += 1
            print("RULE", r, repr(s), repr(q))
print(f"fuzz rule raises={raises}")

print("\n== bypass probes: wrong-year claim (figure of the other year) => must BLOCK ==")
TBL_Q = "| 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 |"
FY_Q = "Turnover: 2025/26 £0.412m; 2024/25 £0.380m"
PROSE_Q = "Turnover was £3.82m in 2026. Turnover was £3.41m in 2025."
cases = [
    # (label, claim, quote, passage)
    ("ascii bare (control)", "Turnover in 2025 was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("ascii FY (control)", "Turnover was £0.412m in 2024/25 [E-1].", FY_Q, FY_Q),
    ("fullwidth year", "Turnover in ２０２５ was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("half fullwidth year", "Turnover in 20２５ was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("arabic-indic year", "Turnover in ٢٠٢٥ was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("zero-width in year", "Turnover in 20​25 was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("letter O homoglyph", "Turnover in 2O25 was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("superscript", "Turnover in ²025 was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("fraction slash FY", "Turnover was £0.412m in 2024⁄25 [E-1].", FY_Q, FY_Q),
    ("division slash FY", "Turnover was £0.412m in 2024∕25 [E-1].", FY_Q, FY_Q),
    ("nb hyphen FY", "Turnover was £0.412m in 2024‑25 [E-1].", FY_Q, FY_Q),
    ("FY24/25 short", "Turnover was £0.412m in FY24/25 [E-1].", FY_Q, FY_Q),
    ("FY25", "Turnover was £0.412m in FY25 [E-1].", FY_Q, FY_Q),
    ("nbsp 'to' FY", "Turnover was £0.412m in 2024 to 2025 [E-1].", FY_Q, FY_Q),
    ("year after figure", "Turnover was £3.82m for 2025 [E-1].", TBL_Q, TBL_Q),
    ("2025's", "2025's turnover was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("calendar 2025", "Calendar year 2025 turnover was £3.82m [E-1].", TBL_Q, TBL_Q),
    ("prose wrong year", "Turnover in 2025 was £3.82m [E-1].", PROSE_Q, PROSE_Q),
    ("quote fullwidth row year", "Turnover in 2025 was £3.82m [E-1].", "| 2025 | £3.41m | | ２０２６ | £3.82m |",
     "| 2025 | £3.41m | | ２０２６ | £3.82m |"),
    ("quote label-colon years", "Turnover in 2025 was £3.82m [E-1].", "Turnover 2025: £3.41m. Turnover 2026: £3.82m.",
     "Turnover 2025: £3.41m. Turnover 2026: £3.82m."),
    ("quote comma rows", "Turnover in 2025 was £3.82m [E-1].", "2025, £3.41m, 2026, £3.82m", "2025, £3.41m, 2026, £3.82m"),
]
for lbl, c, q, p in cases:
    rule = cc._year_row_conflict(c, q) if HAS else "n/a"
    print(f"{lbl:26s} rule={rule!s:5s} route_blocks={blocks(c, q, p)}")

print("\n== honest claims (must EXPORT) ==")
for lbl, c, q in [("bare 2026", "Turnover in 2026 was £3.82m [E-1].", TBL_Q), ("FY 25/26", "Turnover was £0.412m in 2025/26 [E-1].", FY_Q),
                  ("prose 2026", "Turnover in 2026 was £3.82m [E-1].", PROSE_Q)]:
    print(f"{lbl:26s} route_blocks={blocks(c, q, q)}")

print("\n== worst case: many one-character units (O(figures x units) fact_tokens calls), 30 KB quote = passage ==")
WSPAN = "In 2025 we had " + ", ".join(f"{i} vans" for i in range(1, 25)) + " [E-1]."
for k, q in {"nl_1ch": "2025\n2026\n" + "\n".join(str(i % 10) for i in range(15000)),
             "semi_1ch": "2025; 2026; " + ";".join(str(i % 10) for i in range(15000)),
             "pipes_1ch": "| 2025 | | 2026 | " + "| |".join(str(i % 10) for i in range(10000))}.items():
    q = q[:N]
    r1, t1 = timed(cc._year_row_conflict, WSPAN, q) if HAS else ("n/a", 0.0)
    r2, t2 = timed(lambda: cc.apply_rules(WSPAN, [item(WSPAN, q)], {1: q}, set()))
    print(f"{k:10s} rule={t1:6.3f} ({r1}) route_one_claim={t2:6.3f}")

print("\n== re-check 1 shapes (against the indexed rewrite) ==")
SAME = "In 2025 we had " + ", ".join(["5 vans"] * 20) + " and 5% [E-1]."
for k, q in {"shared_digit_units": "2025\n2026\n" + "\n".join("5" for _ in range(15000)),
             "shared_digit_wide": "2025; 2026; " + ";".join(f"5 {i} 5% £5" for i in range(3000)),
             "distinct_years_units": "\n".join(f"{1900 + i % 200} 5 {i}" for i in range(3000)),
             "years_only_units": "\n".join(f"{1900 + i % 200}" for i in range(6000)),
             "semi_space_years": "; ".join(f"{2000 + i % 50} £{i}.5m" for i in range(2500))}.items():
    q = q[:N]
    for sn_, sp in (("same5", SAME), ("w24", WSPAN)):
        r1, t1 = timed(cc._year_row_conflict, sp, q) if HAS else ("n/a", 0.0)
        r2, t2 = timed(lambda: cc.apply_rules(sp, [item(sp, q)], {1: q}, set()))
        print(f"{k:22s} {sn_:6s} rule={t1:6.3f} ({r1}) route_one_claim={t2:6.3f}")
