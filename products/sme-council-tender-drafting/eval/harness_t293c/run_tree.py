"""Run apply_rules + blocking for every case on ONE tree (no model call).

    python3 -I run_tree.py <backend dir of the tree> <cases.jsonl> <out.jsonl>

A case: {"id", "draft", "claims": [ClaimItem fields], "passages": {"1": text}, "outside": [ints], ...}.
Output, one line per case: {"id", "block": bool, "verdicts": [...], "err": str|null}. Run it once per tree (main worktree, branch
worktree) and compare with compare.py."""
import json
import sys

backend, cases_path, out_path = sys.argv[1:4]
sys.path.insert(0, backend)
from app.tender import claimcheck as cc  # noqa: E402

with open(cases_path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as out:
    for line in f:
        c = json.loads(line)
        try:
            claims = [cc.ClaimItem(**k) for k in c["claims"]]
            res = cc.apply_rules(c["draft"], claims, {int(k): v for k, v in c["passages"].items()}, set(c.get("outside", [])))
            rec = {"id": c["id"], "block": bool(cc.blocking(res)), "verdicts": [r.verdict for r in res], "err": None}
        except Exception as e:  # a crash is reported, never counted as an export
            rec = {"id": c["id"], "block": True, "verdicts": [], "err": f"{type(e).__name__}: {e}"}
        out.write(json.dumps(rec) + "\n")
