import json, sys, itertools
figs = ["£5m", "£10m", "£5,000,000", "£2.5m"]
claims = ["We have public liability insurance with a limit of indemnity of {f} [E-1].", "Our public liability cover is {f} [E-1].",
          "We hold employers liability insurance of {f} [E-1]."]
passages = ["We hold public liability insurance of {f}{t}", "Public liability insurance: {f}{t}", "We carry public liability cover at {f}{t}",
            "| public liability insurance | {f}{t} |", "We hold employers liability insurance with a limit of {f}{t}"]
words = ["excess", "deductible", "expired", "lapsed", "pending", "sought", "aggregate", "limit", "cover", "renewed", "from", "approx", "per", "Aviva"]
vals = ["{f}", "£250", "250k", "2m", "2023", "£5 m", "5m", "{f} per claim", "1 April 2024", ""]
opens = [" (", " [", " - ", " – ", " —", " ((", " ( "]
closes = [").", "]", ".", ") (excess).", "; excess).", ") and excess.", ""]
quals = ["any one claim", "per occurrence", "aggregate", "cover", "limit", "per claim; excess", "excess", "cover not held"]
tails = set()
for o, w, v, c in itertools.product(opens, words, vals, closes):
    tails.add(f"{o}{w} {v}".rstrip() + c)
for o, q, c in itertools.product(opens, quals, closes):
    tails.add(f"{o}{q}{c}")
for o, v, c in itertools.product(opens, vals, closes):
    tails.add(f"{o}{v}{c}")
tails |= {".", "", " , excess.", ", excess £250."}
with open(sys.argv[1], "w") as fh:
    n = 0
    for f, cl, p, t in itertools.product(figs, claims, passages, sorted(tails)):
        q = "public liability insurance" if "public" in cl else "employers liability"
        fig_t = t.replace("{f}", f)
        fh.write(json.dumps({"d": cl.format(f=f), "q": q, "p": p.format(f=f, t=fig_t), "t": fig_t}) + "\n"); n += 1
print(n)
