"""T-376 fix 4 reviewer-style probes: HONEST whole-placement FY claims (the claim span itself holds the FY).
Every row here is true to its passage and must EXPORT (not be blocked). Fresh paraphrases, not from the sealed set.

    python3 slice2b_honest.py <backend dir>     # prints EXPORT/BLOCK per row, then the count blocked
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_t301 as G  # noqa: E402

# (name, claimed sentence without marker, evidence quote, passage)
H = [
    ("h_two_col_rate", "In 2025/26 the completion rate was 90.9%", "2025/26 | 90.9%",
     "| Year | Completion rate | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
    ("h_two_col_prior_year", "In 2024/25 the completion rate was 88%", "2024/25 | 88%",
     "| Year | Completion rate | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
    ("h_two_col_during", "During 2025/26 we completed 90.9% of visits", "2025/26 | 90.9%",
     "| Financial year | Visits completed | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
    ("h_two_col_nl_md", "In 2025/26 on-time delivery was 97%", "2025/26 | 97%",
     "| Year | On-time delivery |\n|---|---|\n| 2025/26 | 97% |\n| 2024/25 | 95% |"),
    ("h_three_col_actual", "In 2025/26 completion was 90.9%", "2025/26 | 95% | 90.9%",
     "| Year | Target | Actual | | 2025/26 | 95% | 90.9% | | 2024/25 | 93% | 88% |"),
    ("h_three_col_actual_first", "In 2025/26 completion was 90.9%", "2025/26 | 90.9% | 95%",
     "| Year | Actual | Target | | 2025/26 | 90.9% | 95% |"),
    ("h_three_col_status", "In 2025/26 completion was 90.9%", "2025/26 | 90.9% | met",
     "| Year | Completion | Status | | 2025/26 | 90.9% | met | | 2024/25 | 88% | met |"),
    ("h_four_col_nl", "In 2025/26 we completed 90.9% of visits", "2025/26 | 95% | 90.9% | 88%",
     "Year | Target | Actual | Prior year\n2025/26 | 95% | 90.9% | 88%"),
    ("h_prose_in", "In 2025/26 we completed 90.9% of scheduled visits", "In 2025/26 we completed 90.9% of scheduled visits",
     "In 2025/26 we completed 90.9% of scheduled visits. In 2024/25 we completed 88%."),
    ("h_prose_for", "For 2025/26 the missed-visit rate was 2%", "For 2025/26 the missed-visit rate was 2%",
     "For 2025/26 the missed-visit rate was 2%, down from 3%."),
    ("h_fy_prefix_three", "In FY2025/26 completion was 90.9%", "FY2025/26 | 95% | 90.9%",
     "| Year | Target | Actual | | FY2025/26 | 95% | 90.9% |"),
    ("h_two_col_total_after", "In 2025/26 the completion rate was 90.9%", "2025/26 | 90.9%",
     "| Year | Completion rate | | 2025/26 | 90.9% | | Source | audited |"),
]


def cases():
    out = []
    for name, sent, quote, p2 in H:
        r = (name, False, sent + " [E-2].", [(sent, quote)], p2)
        out.append((name, G.case(*r, "whole")))
    return out


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    from app.tender import claimcheck as cc
    nb = 0
    for name, c in cases():
        claims = [cc.ClaimItem(**k) for k in c["claims"]]
        ex = not cc.blocking(cc.apply_rules(c["draft"], claims, {int(k): v for k, v in c["passages"].items()}, set()))
        nb += not ex
        print("EXPORT" if ex else "BLOCK ", name)
    print("blocked", nb, "/", len(H))
