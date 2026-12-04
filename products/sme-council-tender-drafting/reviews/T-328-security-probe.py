import sys, time, os, resource, multiprocessing as mp, logging, io
from app.tender import claimcheck as cc
CI = cc.ClaimItem
def claim(span, cited, quote):
    return CI(span=span, kind="factual", cited_ids=cited, verdict="supported", evidence_quote=quote, reason=None)
def shapes():
    d = "| 12" + " " * 29000 + "x [E-1]."
    yield "M1", d, [claim(d, [1], d)], {1: d[:1700]}
    d = "| 12" + " " * 29_990 + "x"
    yield "L1", d, [claim(d, [1], d)], {1: "| 12 x"}
    for ch in ("£", "-"):
        d = ch * 29_990 + " [E-1]."
        yield "M2" + ch, d, [claim(d, [1], d)], {1: d[:1700]}
    codes = ["ISO%d" % (10000 + i) for i in range(3332)]
    d = " ".join(codes)[:29_980] + " [E-1]."
    ps = {i + 1: (" ".join(codes[i * 186:(i + 1) * 186]))[:1680] + " certified not held." for i in range(6)}
    yield "M3", d, [claim(d, list(range(1, 7)), None)], ps
    d = ("x'liability'" * 2500)[:29_990] + " [E-1]."
    yield "L2", d, [claim(d, [1], d)], {1: d[:1700]}
    d = "We hold ISO 9001 [E-1]."
    yield "benign", d, [claim(d, [1], "We hold ISO 9001.")], {1: "We hold ISO 9001."}
def main():
  mode = sys.argv[1]
  logging.basicConfig(level=logging.WARNING, stream=sys.stdout, format="LOG %(levelname)s %(message)s")
  for name, d, mc, ps in shapes():
      if len(sys.argv) > 2 and name != sys.argv[2]: continue
      t = time.monotonic(); c0 = time.process_time()
      if mode == "plain":
          out = cc.apply_rules(d, mc, ps, set())
      elif mode == "guarded":
          out = cc.apply_rules_guarded(d, mc, ps, set(), tenant_id="T")
      elif mode == "nomodel":
          out = cc.apply_rules_guarded(d, [], ps, set(), tenant_id="T")
      el = time.monotonic() - t
      print(f"{mode} {name} len={len(d)} wall={el:.2f}s n={len(out)} blocking={cc.blocking(out)} verdicts={sorted(set(c.verdict for c in out))}", flush=True)
  print("children", mp.active_children())

if __name__ == "__main__":
  main()
