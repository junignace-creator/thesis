#!/usr/bin/env python3 -I
"""Pass-device cascode test (PMOS cascode below pass; gate = VIN - vcs). EA: A0 66, UGB .3M, Amid -10 dB, Ib 2.5u, Ceff 30p, TT."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins, psr
from concurrent.futures import ThreadPoolExecutor
EA = dict(a0db=66, ugb=0.3e6, amid_db=-10, ib=2.5e-6, ceff=30e-12)
P = "@m.x1.msky130_fd_pr__pfet_g5v0d10v5"; P2 = "@m.x2.msky130_fd_pr__pfet_g5v0d10v5"
def pt(j):
    vin, il, vcs = j
    kw = dict(vin=vin, il=il, casc_vcs=vcs, **EA)
    op, f, fb, _, _ = run(mode="T", **kw); t0, ugf, pm = margins(f, fb)
    _, f2, _, out, _ = run(mode="psr", **kw)
    return j, op, t0, ugf, pm, psr(f2, out)
jobs = [(v, il, c) for v in (2.0, 2.5, 3.3, 5.0) for il in (20e-3, 1e-3) for c in (None, 1.2, 1.7)]
o = ["| VIN | load | vcs | Vout | Vsd main | Vsd casc | main gm/gds | T0 dB | UGF MHz | PM | PSR 1k/100k/1M/13.56M dB |", "|---|---|---|---|---|---|---|---|---|---|---|"]
with ThreadPoolExecutor(os.cpu_count()) as ex:
    for j, op, t0, ugf, pm, p in ex.map(pt, jobs):
        vin, il, c = j; vo = op["v(out)"]
        vsd1 = (vin - op["v(d1)"]) if c is not None else vin - vo
        vsd2 = (op["v(d1)"] - vo) if c is not None else float("nan")
        o.append(f"| {vin} | {il*1e3:.0f} mA | {c} | {vo:.3f} | {vsd1:.2f} | {vsd2:.2f} | {op[P+'[gm]']/op[P+'[gds]']:.1f} | {t0:.0f} | "
                 f"{(ugf or 0)/1e6:.2f} | {'-' if pm is None else round(pm)} | {' / '.join(f'{x:.0f}' for x in p)} |")
open("results_cascode.md", "w").write("\n".join(o)); print("\n".join(o))
