#!/usr/bin/env python3 -I
"""Find the EA's internal poles. Same core/buffer/pass as ea_core.py (Cc 3 pF + Rz 80k to VIN, gate DC forced).
(1) Node self-impedance: inject 1 A AC into a node (all sources AC-quiet), find where |Z| falls 3 dB -> that node's pole.
(2) Open-loop transfer vp -> eo, x1, g: excess phase vs the ideal gm*(Rz + 1/sCc) shape."""
import os, sys, math, cmath, json, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ea_core import core, PDK, N, P, VREF
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
NODES = ["tail", "f1", "f2", "n1", "m1", "m2", "eo", "x1", "g"]
def deck(vin, vg, inj=None, sc=1, rz=80e3, cc=3e-12, ib=100e-6):
    src = f"Iinj 0 {inj} dc 0 ac 1" if inj else ""
    vpac = "" if inj else "ac 1"
    return f"""* EA poles
.lib {PDK} tt
.temp 27
Vin vin 0 {vin}
Vref vp 0 {VREF} {vpac}
{core(it=6e-6 * sc, ipt=5e-6 * sc, sc=sc)}
Rz eo ncz {rz}
Cc ncz vin {cc}
XP 0 eo x1 x1 {P} w=10 l=0.5 m=4
Ip vin x1 {ib}
XB vin x1 g g {N} w=10 l=0.5 m=4
Ib g 0 {ib}
X1 out g vin vin {P} w=10 l=0.5 m=202
Vout out 0 1.8
Lfb g xfb 1e9
Vos vfb xfb {-(vg - VREF)}
Cfb vfb 0 1e3
{src}
.control
set wr_singlescale
set numdgt=8
op
ac dec 20 10 1e9
wrdata OUT {'v(' + inj + ')' if inj else 'v(eo) v(x1) v(g) v(n1) v(f1) v(f2)'}
.endc
.end
"""
def sim(text):
    fd, p = tempfile.mkstemp(suffix=".cir", dir=HERE); os.close(fd); out = p + ".dat"
    open(p, "w").write(text.replace("OUT", out))
    subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    rows = [list(map(float, l.split())) for l in open(out)]
    os.remove(p); os.remove(out)
    return rows
def node_pole(j):
    vin, vg, nd, sc = j
    rows = sim(deck(vin, vg, inj=nd, sc=sc))
    f = [r[0] for r in rows]; z = [abs(complex(r[1], r[2])) for r in rows]
    # reference: |Z| at the low-frequency plateau = max over first decade above 1 kHz (nodes with Cc may be capacitive already)
    i0 = min(range(len(f)), key=lambda q: abs(math.log(f[q] / 1e3)))
    z0 = z[i0]; f3 = next((f[i] for i in range(i0, len(f)) if z[i] < z0 / math.sqrt(2)), None)
    return dict(vin=vin, node=nd, sc=sc, z1k=z0, f3=f3, z10M=z[min(range(len(f)), key=lambda q: abs(math.log(f[q] / 1e7)))])
def transfer(j):
    vin, vg, sc = j
    rows = sim(deck(vin, vg, sc=sc))
    f = [r[0] for r in rows]
    H = {k: [complex(r[1 + 2 * i], r[2 + 2 * i]) for r in rows] for i, k in enumerate(["eo", "x1", "g", "n1", "f1", "f2"])}
    # ideal shape for eo: K*(1 + s*Rz*Cc)/(s*Cc) ; fit K at 100 kHz
    rz, cc = 80e3, 3e-12 * sc
    ideal = [(1 + 2j * math.pi * x * rz * cc) / (2j * math.pi * x * cc) for x in f]
    i1 = min(range(len(f)), key=lambda q: abs(math.log(f[q] / 1e5)))
    K = H["eo"][i1] / ideal[i1]
    out = dict(vin=vin, sc=sc, gm_eff=abs(K))
    for ft in (1e6, 3e6, 1e7, 3e7, 1e8):
        i = min(range(len(f)), key=lambda q: abs(math.log(f[q] / ft)))
        r = H["eo"][i] / (K * ideal[i]); rg = H["g"][i] / (K * ideal[i])
        out[f"eo@{ft:g}"] = (round(20 * math.log10(abs(r)), 1), round(math.degrees(cmath.phase(r)), 1))
        out[f"g@{ft:g}"] = (round(20 * math.log10(abs(rg)), 1), round(math.degrees(cmath.phase(rg)), 1))
    return out
if __name__ == "__main__":
    PTS = [(2.4, 0.984), (5.0, 3.70)]
    SC = [float(x) for x in os.environ.get("SC", "1,4.5").split(",")]
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        NP = list(ex.map(node_pole, [(v, g, nd, s) for v, g in PTS for s in SC for nd in NODES]))
        TR = list(ex.map(transfer, [(v, g, s) for v, g in PTS for s in SC]))
    json.dump(dict(NP=NP, TR=TR), open(os.path.join(HERE, "ea_poles.json"), "w"), indent=0)
    for r in NP: print(f"node {r['node']:5s} VIN {r['vin']} sc {r['sc']:g}: |Z|1k {r['z1k']:.3g} ohm, -3dB at {r['f3'] if r['f3'] is None else '%.3g Hz' % r['f3']}, |Z|10M {r['z10M']:.3g}")
    for r in TR: print(r)
