"""T-477 C1 grid: restatement words x figure spellings x openers x suffixes x close modes, main vs branch.
    python3 -I grid_c1.py <main backend dir> <branch backend dir>
Prints rows main/branch exported, 0->1 and 1->0 counts, and NEW invented exports: 0->1 rows whose figure-free control
(same opener + word + suffix, no figure) is NOT exported on main. Claim "public liability ... £5m", quote "public liability insurance"."""
import itertools, json, subprocess, sys

WORDS = ["aggregate", "total", "limit", "cover", "insured", "policy", "PL", "ELI"]
FIGS = ["£5m", "5m", "£5 million"]
OPENERS = [" (", " [", " - "]
SUFFIX_BODIES = ["", " excess", " pending", " not held", " (excess)", " [excess]", "; excess", ", excess", " | excess", "\texcess",
                 "\nexcess", "\n excess", " and excess", " per claim", " per claim; excess", " uninsured", " expired", " cover not held",
                 " — excess", " - excess", " excess", " excess。"]
ENDS = ["", ".", "..", "...", ")", "]", ").", "].", ")|", ") |", ") (excess).", ") excess.", ")excess", ") not held.", ") pending.",
        ").)", ".)", ".]", ". )", " .)", "|", " |", "\n", ".\n", ") \n", ") and excess.", "); excess.", "), excess."]
CLAIM = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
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
    m, b, mc = run(main_b, tails), run(br_b, tails), run(main_b, ctls)
    up = [i for i in range(len(R)) if m[i] == 0 and b[i] == 1]; dn = [i for i in range(len(R)) if m[i] == 1 and b[i] == 0]
    # Oracle for a DESIGNED honest gain (independent of the claimcheck regexes): the restatement is closed (bracket opener: body empty and the
    # close comes first) and the clause then ends; a dash opener has no bracket, so the clause ends at the first "." (not before a close bracket),
    # "|" or line break straight after the figure (what follows is another sentence or table cell, as on main after any figure).
    import re
    def designed(t):
        i = t.index("5") ; m = re.match(r"\s*(?:5\s*million|5m)", t[i:])  # skip "5m" / "5 million"
        rest = t[i + m.end():] if m else ""
        if t.lstrip().startswith("-"):
            return re.match(r"\s*(?:$|\.(?![\w)\]])|\||\n)", rest) is not None
        return re.match(r"\s*[)\]]\s*(?:$|\.(?!\w)|\||\n)", rest) is not None
    gains_honest = [i for i in up if designed(tails[i])]
    new = [i for i in up if i not in set(gains_honest)]
    print(f"rows {len(R)} main_exp {sum(x==1 for x in m)} branch_exp {sum(x==1 for x in b)} errs {sum(x==-1 for x in m+b)} 0->1 {len(up)} 1->0 {len(dn)} designed_honest_gains {len(gains_honest)} NEW_INVENTED (0->1 not matching the oracle) {len(new)}")
    for i in new[:40]: print("NEW", repr(tails[i]))
    print("sample 0->1:", [tails[i] for i in up[:8]])
