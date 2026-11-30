#!/usr/bin/env python3 -I
"""Ideal output Ceff sweep with E3 (PZ UGB 3M Amid 0 Ib 10u, A0 66): what capacitance does PSR need? TT27."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
E3 = dict(a0db=66, ugb=3e6, ib=10e-6, amid_db=0)
CEFF = [30e-12, 300e-12, 3e-9, 30e-9, 300e-9]; CASES = [(2.4, 20e-3), (2.0, 1e-3), (5.0, 20e-3)]
def pt(j):
    c, (v, il) = j
    kw = dict(vin=v, il=il, ceff=c, **E3)
    op, f, fb, _, _ = run(mode="T", **kw); t0, ugf, pm = margins(f, fb)
    _, f2, _, out, _ = run(mode="psr", **kw)
    db = [20 * math.log10(abs(x)) for x in out]
    f45 = next((f2[i] for i in range(len(f2)) if db[i] > -45), None)
    at = lambda ft: db[min(range(len(f2)), key=lambda k: abs(math.log(f2[k] / ft)))]
    return c, v, il, ugf, pm, f45, at(1e5), at(1e6), at(13.56e6), op["@m.x1.msky130_fd_pr__pfet_g5v0d10v5[gm]"]
with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(pt, [(c, k) for c in CEFF for k in CASES]))
o = ["| Ceff | VIN/load | UGF MHz | PM | f(PSR<-45) | PSR 100k | PSR 1M | PSR 13.56M | pass gm mS |", "|---|---|---|---|---|---|---|---|---|"]
for c, v, il, ugf, pm, f45, a, b, d, gm in R:
    fs = ">100 MHz" if f45 is None else f"{f45/1e3:.2f} kHz"
    o.append(f"| {c*1e12:g} pF | {v} V/{il*1e3:g} mA | {(ugf or 0)/1e6:.2f} | {'-' if pm is None else round(pm)} | {fs} | {a:.0f} | {b:.0f} | {d:.0f} | {gm*1e3:.0f} |")
open("results_ceff_target.md", "w").write("\n".join(o)); print("\n".join(o))
