#!/usr/bin/env python3 -I
"""Output-dominant structure: slow high-gain path (A0 66 dB, UGB 3M) + fast flat path (Af, pole 50 MHz) + nF c-multiplier
(Ceq + ESR 1.2 ohm + ESL 0.8 nH, paper-fitted) + load cap C1. PMOS 5V pass, TT27."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
CEQ = [2e-9, 4e-9]; AF = [10, 20]; IB = [25e-6, 100e-6]; C1 = [0, 200e-12]
CASES = [(2.0, 1e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 20e-3)]
def pt(j):
    ceq, af, ib, c1, (v, il) = j
    kw = dict(vin=v, il=il, a0db=66, ugb=3e6, ib=ib, fast_db=af, cm=dict(ceq=ceq, esr=1.2, esl=0.8e-9, c1=c1))
    op, f, fb, _, _ = run(mode="T", **kw); t0, ugf, pm = margins(f, fb)
    _, f2, _, out, _ = run(mode="psr", **kw)
    db = [20 * math.log10(abs(x)) for x in out]
    f45 = next((f2[i] for i in range(len(f2)) if db[i] > -45), None)
    at = lambda ft: db[min(range(len(f2)), key=lambda k: abs(math.log(f2[k] / ft)))]
    return dict(ceq=ceq, af=af, ib=ib, c1=c1, vin=v, il=il, ugf=ugf, pm=pm, f45=f45, p1k=at(1e3), p100k=at(1e5), p1m=at(1e6), p13=at(13.56e6))
jobs = [(a, b, c, d, e) for a in CEQ for b in AF for c in IB for d in C1 for e in CASES]
with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(pt, jobs))
json.dump(R, open("sweep_cm.json", "w"))
print("done")
