#!/usr/bin/env python3 -I
"""Pass-device map: gm/gds and K=beta*gm/(gds+GL) vs VIN and load, W=2020 um L=0.5. TT27 and SS85."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run
from concurrent.futures import ThreadPoolExecutor
G = "@m.x1.msky130_fd_pr__pfet_g5v0d10v5"
LOADS = [1e-3, 2e-3, 5e-3, 10e-3, 15e-3, 20e-3]; VINS = [2.0, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 3.0]
CORN = [("tt", 27), ("ss", 85)]
jobs = [(c, t, v, il) for c, t in CORN for v in VINS for il in LOADS]
def w(j):
    c, t, v, il = j
    op, *_ = run(vin=v, il=il, corner=c, temp=t, mode="T", fmax=1e3)
    gm, gd, vo = op[G + "[gm]"], op[G + "[gds]"], op["v(out)"]
    return dict(c=c, t=t, vin=v, il=il, vsd=v - vo, vg=op["v(g)"], gm=gm, gds=gd, gain=gm / gd, K=0.5 * gm / (gd + il / 1.8))
with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(w, jobs))
json.dump(R, open("passmap.json", "w"))
o = []
for c, t in CORN:
    o.append(f"\n### {c.upper()} {t}C: gm/gds (K) per cell, W=2020 um\n")
    o.append("| VIN \\ load | " + " | ".join(f"{il*1e3:g} mA" for il in LOADS) + " |"); o.append("|---|" + "---|" * len(LOADS))
    for v in VINS:
        cells = []
        for il in LOADS:
            r = next(x for x in R if x["c"] == c and x["vin"] == v and x["il"] == il)
            cells.append(f"{r['gain']:.1f} ({r['K']:.2f})")
        o.append(f"| {v} | " + " | ".join(cells) + " |")
    o.append("\nLowest VIN (dropout = VIN-1.8) with gm/gds >= threshold:\n")
    o.append("| load | >=3 | >=5 | >=10 |"); o.append("|---|---|---|---|")
    for il in LOADS:
        row = []
        for th in (3, 5, 10):
            ok = [x["vin"] for x in R if x["c"] == c and x["il"] == il and x["gain"] >= th]
            row.append(f"{min(ok):.1f} V ({min(ok)-1.8:.1f})" if ok else ">3.0 V")
        o.append(f"| {il*1e3:g} mA | " + " | ".join(row) + " |")
open("results_passmap.md", "w").write("\n".join(o)); print("\n".join(o))
