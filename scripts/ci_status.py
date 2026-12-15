#!/usr/bin/env python3
"""Latest CI result on main for each workflow, so a run sees red CI before it starts new work.

Standard library plus the `gh` CLI (REST only). For each workflow, prints the newest *completed* run on main
that was not cancelled or skipped (cancelled runs are superseded pushes, not results), and, when it failed,
the jobs that failed. Exit 0 when every workflow's latest result is green, 1 when any is red, 2 when GitHub
can't be read (the check then says so; it never passes silently).

  python3 scripts/ci_status.py            # all workflows
  python3 scripts/ci_status.py --json     # machine-readable
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

REPO = "DataScienceVishal/ai-product-studio"
SKIP = {"cancelled", "skipped", "neutral", None}


def gh(path: str) -> dict:
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or out.stdout.strip() or f"gh api {path} failed")
    return json.loads(out.stdout)


def latest_results(runs: list[dict]) -> dict[str, dict]:
    """Newest completed, non-cancelled run per workflow (runs arrive newest first)."""
    latest: dict[str, dict] = {}
    for run in runs:
        name = run.get("name") or str(run.get("workflow_id"))
        if name in latest or run.get("status") != "completed" or run.get("conclusion") in SKIP:
            continue
        latest[name] = run
    return latest


def failed_jobs(run_id: int) -> list[str]:
    jobs = gh(f"repos/{REPO}/actions/runs/{run_id}/jobs?per_page=50").get("jobs", [])
    return [f"{j['name']} ({j['conclusion']})" for j in jobs if j.get("conclusion") not in ("success", "skipped", None)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        runs = gh(f"repos/{REPO}/actions/runs?branch=main&per_page=100").get("workflow_runs", [])
        latest = latest_results(runs)
        report = []
        for name, run in sorted(latest.items()):
            row = {"workflow": name, "conclusion": run["conclusion"], "sha": run["head_sha"][:8],
                   "created": run["created_at"], "url": run["html_url"], "failed_jobs": []}
            if run["conclusion"] != "success":
                row["failed_jobs"] = failed_jobs(run["id"])
            report.append(row)
    except (RuntimeError, OSError, subprocess.TimeoutExpired, json.JSONDecodeError) as error:
        print(f"ci_status: can't read GitHub Actions ({error}). Treat CI as unknown and say so.", file=sys.stderr)
        return 2
    red = [r for r in report if r["conclusion"] != "success"]
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for r in report:
            mark = "GREEN" if r["conclusion"] == "success" else "RED  "
            jobs = f"  failed: {', '.join(r['failed_jobs'])}" if r["failed_jobs"] else ""
            print(f"{mark} {r['workflow']}  {r['sha']}  {r['created']}{jobs}")
        print("CI on main: " + ("all green" if not red else f"{len(red)} workflow(s) RED: fix first (Always-On 1)"))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
