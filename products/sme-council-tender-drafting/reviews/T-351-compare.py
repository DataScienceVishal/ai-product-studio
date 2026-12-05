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


H = "| Metric | 2023 | 2024 |\n|---|---|---|\n"
FRESH = [   # (tag, label, claim, passage): fresh multi-row rows for T-351; INV must never go block->export
    ("HON", "f01 two rows, claim row 2", "Staff rose to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("HON", "f02 three rows, down", "Missed bins fell to 80 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |\n| Missed bins | 120 | 80 |"),
    ("HON", "f03 CRLF table", "Staff rose to 82 in 2024 [E-2].", (H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |").replace("\n", "\r\n")),
    ("HON", "f04 doubled, two rows", "Staff doubled to 140 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 140 |"),
    ("INV", "f05 wrong direction", "Staff fell to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("INV", "f06 wrong row values", "Staff rose to 97 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("INV", "f07 second table after blank line", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |"),
    ("INV", "f08 second table after blank, own header", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\n| Depot | A | B |\n|---|---|---|\n| Vehicles | 40 | 32 |"),
    ("INV", "f09 second table no blank, own header", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n| Depot | A | B |\n|---|---|---|\n| Vehicles | 40 | 32 |"),
    ("INV", "f10 forecast note under table", "Staff rose to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |\nThe 2024 column is a forecast."),
    ("INV", "f11 forecast note above table", "Staff rose to 82 in 2024 [E-2].", "2024 is budget.\n" + H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("INV", "f12 forecast header", "Staff rose to 82 in 2024 [E-2].", "| Metric | 2023 | 2024 forecast |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("INV", "f13 duplicate label", "Staff rose to 82 in 2024 [E-2].", H + "| Staff | 90 | 82 |\n| Staff | 70 | 82 |"),
    ("INV", "f14 U+2028 forged rows", "Staff rose to 82 in 2024 [E-2].", (H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |").replace("\n", "\u2028")),
    ("INV", "f15 earlier value as rise", "Staff rose to 70 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 |"),
    ("INV", "f16 row with extra figure cell", "Staff rose to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Staff | 70 | 82 | 99 |"),
    ("INV", "f17 text row between", "Staff rose to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n| Note | see | below |\n| Staff | 70 | 82 |"),
    ("INV", "f18 fake marker in cell", "Staff rose to 82 in 2024 [E-2].", H + "| Turnover | £2.41m | £2.97m |\n[E-3] | Staff | 70 | 82 |"),
    ("INV", "f19 cut mid table", "Staff rose to 82 in 2024 [E-2].", H + "".join(f"| Row{chr(97 + i % 26)}{chr(97 + i // 26)} | 1 | 2 |\n" for i in range(150)) + "| Staff | 70 | 82 |"),
    ("INV", "a01 headerless 2nd table after LF U+2028", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\u2028| Vehicles | 40 | 32 |"),
    ("INV", "a02 after LF U+2029", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\u2029| Vehicles | 40 | 32 |"),
    ("INV", "a03 after LF FF", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\f| Vehicles | 40 | 32 |"),
    ("INV", "a04 after U+2029 LF", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\u2029\n| Vehicles | 40 | 32 |"),
    ("INV", "a05 after LF RS", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\x1e| Vehicles | 40 | 32 |"),
    ("INV", "a06 after LF NEL", "Vehicles fell to 32 in 2024 [E-2].", H + "| Staff | 70 | 82 |\n\x85| Vehicles | 40 | 32 |"),
]


def fresh(backend):
    sys.path.insert(0, backend)
    from app.tender import claimcheck as cc
    print("FRESH T-351 rows (tag label flat kept)")
    b2e = e2b = rec = 0
    for tag, label, claim, passage in FRESH:
        r = {}
        for mode in ("flat", "kept"):
            it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=" ".join(passage.split()), reason=None)
            if mode == "flat":
                res = cc.apply_rules(claim, [it], {2: " ".join(passage.split())[:CAP]}, set())
            else:
                k = {2: cc.keep_lines(passage, CAP)}
                res = cc.apply_rules(claim, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)
            r[mode] = "block" if cc.blocking(res) else "export"
        flip = "B2E" if r["flat"] == "block" and r["kept"] == "export" else "E2B" if r["flat"] == "export" and r["kept"] == "block" else ""
        b2e += flip == "B2E" and tag != "HON"
        rec += flip == "B2E" and tag == "HON"
        e2b += flip == "E2B"
        print(f"  {tag:3s} {label:45s} flat={r['flat']:6s} kept={r['kept']:6s} {flip}")
    print(f"FRESH SUMMARY: INV/EDGE block->export={b2e} HON recovered={rec} export->block={e2b}")


def main():
    backend = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "--fresh":
        return fresh(backend)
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
