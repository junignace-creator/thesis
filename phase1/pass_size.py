#!/usr/bin/env python3 -I
"""Pass PMOS sizing from the char data. Assumptions (NOT from thesis): VOUT 1.8 V, EA can pull gate to VGMIN."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import load, CORNERS, TEMPS  # noqa (analyze prints on import; fine)
VGMIN = 0.2; IMAX = 20e-3; LOADS = [1e-3, 5e-3, 20e-3]
def id_at(rows, vsg):
    p = None
    for r in rows:
        if r["vgs"] >= vsg:
            if p is None: return r
            a = (vsg - p["vgs"]) / (r["vgs"] - p["vgs"]); return {k: p[k] + a * (r[k] - p[k]) for k in r}
        p = r
def vsg_for(rows, idw):
    p = None
    for r in rows:
        if r["id"] >= idw:
            if p is None: return r
            a = (idw - p["id"]) / (r["id"] - p["id"]); return {k: p[k] + a * (r[k] - p[k]) for k in r}
        p = r
o = []; P = o.append
P("# Pass PMOS sizing (assumptions: VOUT=1.8 V, gate floor %.1f V, Imax 20 mA; W from worst of 15 PVT)\n" % VGMIN)
P("| device | L um | Vsd V (VIN) | Vsg max V | W worst um | W TT um | worst PVT | TT27 @W worst: Vg at 1/5/20 mA (V) | gm 1/5/20 mA (mS) | gm*ro 1/5/20 | Cgg 1/5/20 mA (pF) |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
cases = [("pfet_01v8", [0.15, 0.25, 0.5]), ("pfet_g5v0d10v5", [0.5, 1.0])]
for dev, Ls in cases:
    for L in Ls:
        for vsd in (0.1, 0.2):
            vin = 1.8 + vsd; vsg = vin - VGMIN
            res = {}
            for c in CORNERS:
                for t in TEMPS:
                    r = id_at(load(dev, c, t)[(L, vsd)], vsg); res[(c, t)] = r["id"] / 10  # A per um
            worst = min(res, key=res.get); Ww = IMAX / res[worst]; Wtt = IMAX / res[("tt", 27)]
            rows = load(dev, "tt", 27)[(L, vsd)]
            vg, gm, ga, cg = [], [], [], []
            for I in LOADS:
                r = vsg_for(rows, I / Ww * 10)
                vg.append(f"{vin - r['vgs']:.2f}"); s = Ww / 10
                gm.append(f"{r['gm']*s*1e3:.1f}"); ga.append(f"{r['gm']/r['gds']:.0f}"); cg.append(f"{r['cgg']*s*1e12:.2f}")
            P(f"| {dev} | {L} | {vsd} ({vin:.1f}) | {vsg:.2f} | {Ww:.0f} | {Wtt:.0f} | {worst[0]}/{worst[1]}C | {'/'.join(vg)} | {'/'.join(gm)} | {'/'.join(ga)} | {'/'.join(cg)} |")
P("")
P("Note: Cgg here is the op-point total gate cap of the whole pass device (sim at W=10 um, scaled linearly). gm*ro is the intrinsic gain gm/gds at that bias.")
open("results_pass.md", "w").write("\n".join(o)); print("\n".join(o))
