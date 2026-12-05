"""T-351: run the claim-check attack scripts with passages in main's production form (flattened) and in the new production form (line-keeping).
Every apply_rules call a script makes is intercepted: the passages are first put through the production path (live_passages' normaliser, then
check_draft's split into a flat dict for the rules and the line-keeping dict for the trend parser only). Block/export is recorded per call.

Usage (from anywhere):
  python3 -I T-351-compare.py <backend dir>            run every script in both forms, print flips (JSON lines + summary)
  python3 -I T-351-compare.py <backend dir> --child <script> <flat|kept> <out.json>    (internal)
A flip is `block->export` (flat blocked, kept exports: INV/EDGE rows must be 0) or `export->block` (a row newly blocked).
Rows are classified by reading the printed draft and passage; the script's own tag is in its stdout when it prints one."""
import json, os, runpy, subprocess, sys, io, contextlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = ["T-293d-attack.py"] + [f"T-293d-attack-r{i}.py" for i in range(1, 11)] + [
    "T-293e-attack.py", "T-303-attack.py", "T-304-r1-attack.py", "T-316-attack.py", "T-317c-attack.py", "T-318-attack.py", "T-320-attack.py",
    "T-347-variants.py", "T-347-r1-fresh.py", "T-347-byyear-clock.py"]
CAP = 1700


def child(backend, script, mode, out_path):
    sys.path.insert(0, backend)
    from app.tender import claimcheck as cc
    real = cc.apply_rules
    log = []

    def wrapped(draft, claims, passages, outside, kept=None):
        if mode == "flat":
            ps = {n: " ".join(t.split())[:CAP] for n, t in passages.items()}   # main's live_passages
            res = real(draft, claims, ps, outside)
        else:
            k = {n: cc.keep_lines(t, CAP) for n, t in passages.items()}        # the new live_passages
            res = real(draft, claims, {n: cc.flat_passage(t) for n, t in k.items()}, outside, k)   # check_draft
        log.append({"i": len(log), "draft": draft[:160], "passages": {str(n): t[:400] for n, t in passages.items()},
                    "blocked": bool(cc.blocking(res))})
        return res
    cc.apply_rules = wrapped
    sys.argv = [script, backend]
    path = HERE / script
    sink = io.StringIO()
    try:
        with contextlib.redirect_stdout(sink):
            runpy.run_path(str(path), run_name="__main__")
    except SystemExit:
        pass
    Path(out_path).write_text(json.dumps({"log": log, "stdout": sink.getvalue()[-200000:]}))


def main():
    backend = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "--child":
        return child(backend, sys.argv[3], sys.argv[4], sys.argv[5])
    tmp = Path(os.environ.get("T351_TMP", "/tmp")) / "t351cmp"
    tmp.mkdir(parents=True, exist_ok=True)
    tot = {"calls": 0, "b2e": 0, "e2b": 0}
    for s in SCRIPTS:
        if not (HERE / s).exists():
            continue
        res = {}
        for mode in ("flat", "kept"):
            o = tmp / f"{s}.{mode}.json"
            subprocess.run([sys.executable, "-I", str(Path(__file__)), backend, "--child", s, mode, str(o)], check=True, cwd=backend,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3000)
            res[mode] = json.loads(o.read_text())["log"]
        a, b = res["flat"], res["kept"]
        assert len(a) == len(b), (s, len(a), len(b))
        b2e = [(x, y) for x, y in zip(a, b) if x["blocked"] and not y["blocked"]]
        e2b = [(x, y) for x, y in zip(a, b) if not x["blocked"] and y["blocked"]]
        tot["calls"] += len(a); tot["b2e"] += len(b2e); tot["e2b"] += len(e2b)
        print(f"{s}: calls={len(a)} block->export={len(b2e)} export->block={len(e2b)}")
        for kind, lst in (("B2E", b2e), ("E2B", e2b)):
            for x, y in lst:
                print("  ", kind, json.dumps({"i": x["i"], "draft": x["draft"], "passages": x["passages"]}, ensure_ascii=False))
    print("TOTAL", json.dumps(tot))


if __name__ == "__main__":
    main()
