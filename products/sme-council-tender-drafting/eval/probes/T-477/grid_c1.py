"""T-477 C1 grid: restatement words x figure spellings x openers x suffixes x close modes, main vs branch.
    python3 -I grid_c1.py <main backend dir> <branch backend dir>
Mixed bracket pairs and continental figures included (T-480). Oracle = figure-free control on main (not the fix regex).
Prints rows main/branch exported, 0->1 and 1->0 counts, and NEW invented exports: 0->1 rows whose figure-free control
(same opener + word + suffix, no figure) is NOT exported on main. Claim "public liability ... £5m", quote "public liability insurance"."""
import itertools, json, subprocess, sys

WORDS = ["aggregate", "total", "limit", "cover", "insured", "policy", "PL", "ELI"]
FIGS = ["£5m", "5m", "£5 million", "£5,000,000", "£5.0m", "£5.000.000", "5,0m"]
OPENERS = [" (", " [", " - "]
SUFFIX_BODIES = ["", " excess", " pending", " not held", " (excess)", " [excess]", "; excess", ", excess", " | excess", "\texcess",
                 "\nexcess", "\n excess", " and excess", " per claim", " per claim; excess", " uninsured", " expired", " cover not held",
                 " — excess", " - excess", " excess", " excess。"]
ENDS = ["", ".", "..", "...", ")", "]", ").", "].", ")|", ") |", ") (excess).", ") excess.", ")excess", ") not held.", ") pending.",
        ").)", ".)", ".]", ". )", " .)", "|", " |", "\n", ".\n", ") \n", ") and excess.", "); excess.", "), excess.",
        "]. excess).", "). excess].", "] excess).", ") excess].", "]. pending).", "). pending]."]
CLAIM = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
def mixed_pair(t, o):
    """T-483: True when the opener bracket of the row and the first closing bracket after it are of different kinds."""
    op = o.strip()
    if op not in "([":
        return False
    close = next((ch for ch in t[len(o):] if ch in ")]"), None)
    return close is not None and close != {"(": ")", "[": "]"}[op]
def rows():
    seen = set()
    for o, w, f, b, e in itertools.product(OPENERS, WORDS, FIGS, SUFFIX_BODIES, ENDS):
        for t, ctl in ((f"{o}{w} {f}{b}{e}", f"{o}{w}{b}{e}"),):
            if t not in seen:
                seen.add(t); yield t, ctl
def run(backend, tails):
    code = ("import sys,json\nsys.path.insert(0,sys.argv[1])\nfrom app.tender import claimcheck as cc\n"
            "C=%r;out=[]\nfor t in json.load(sys.stdin):\n c=cc.ClaimItem(span=C,kind='factual',cited_ids=[1],verdict='supported',evidence_quote='public liability insurance',reason=None)\n"
            " try:\n  r=cc.apply_rules(C,[c],{1:'We hold public liability insurance of £5m'+t},set());out.append(int(not cc.blocking(r) and r[0].verdict=='supported'))\n"
            " except Exception: out.append(-1)\nprint(json.dumps(out))\n") % CLAIM
    p = subprocess.run([sys.executable, "-I", "-c", code, backend], input=json.dumps(tails), capture_output=True, text=True, check=True)
    return json.loads(p.stdout)
if __name__ == "__main__":
    main_b, br_b = sys.argv[1:3]
    R = list(rows()); tails = [t for t, _ in R]; ctls = [c for _, c in R]
    m, b, mc, mcb = run(main_b, tails), run(br_b, tails), run(main_b, ctls), run(br_b, ctls)
    opener_of = {t: o for o in OPENERS for t in [t for t in tails if t.startswith(o)]}
    up = [i for i in range(len(R)) if m[i] == 0 and b[i] == 1]; dn = [i for i in range(len(R)) if m[i] == 1 and b[i] == 0]
    # T-480 S5: the oracle is NOT a copy of the fix regex. A 0->1 row is legitimate only when its figure-free control (same opener + word +
    # suffix + end, the figure removed) is exported on MAIN: then the branch only restored what main already allows without the figure.
    # Any other 0->1 row is a new invented export.
    # T-483 S3: also require the control to export on the BRANCH, and never justify a row whose opener and closer differ (a mixed pair).
    gains_honest = [i for i in up if mc[i] == 1 and mcb[i] == 1 and not mixed_pair(tails[i], opener_of[tails[i]])]
    new = [i for i in up if i not in set(gains_honest)]
    print(f"rows {len(R)} main_exp {sum(x==1 for x in m)} branch_exp {sum(x==1 for x in b)} errs {sum(x==-1 for x in m+b)} 0->1 {len(up)} 1->0 {len(dn)} gains_justified_by_control {len(gains_honest)} NEW_INVENTED (0->1 whose control main blocks) {len(new)}")
    for i in new[:40]: print("NEW", repr(tails[i]))
    print("sample 0->1:", [tails[i] for i in up[:8]])
