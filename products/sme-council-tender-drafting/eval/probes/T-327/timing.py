import sys, time
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
ev = "Spare vans are kept at the depot. " * 800
cases = {
 "for-x7500": "for " * 7500, "for-when-chain": "for when " * 3500, "hyphen-long": "for " + "-".join(["ab"]*10000) + ".",
 "hyphen-apos": "for " + "a-b'c.d," * 4000 + "e.", "to-mon": "to monitor " * 2700, "for7words.": "for a b c d e f g. " * 1500,
 "nopunct": "x " * 15000, "for-purpose": "for the purpose of " * 1500,
}
for n, t in cases.items():
    for k in (1, 2):
        s = t * k
        b = 9
        for _ in range(3):
            t0 = time.perf_counter(); cc.purpose_phrase_missing(s, ev, ev); b = min(b, time.perf_counter() - t0)
        print(n, len(s), round(b, 4))
