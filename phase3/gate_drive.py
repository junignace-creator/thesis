#!/usr/bin/env python3 -I
"""Phase 3 gate-drive bench. Real pass PMOS (W=2020 L=0.5) with VOUT held at 1.8 V by an ideal source.
An ideal Type-A EA core (output = VIN - voff, perfect tracking, 0 ohm) drives a candidate buffer into the pass gate.
voff is solved so the pass carries the target current. Measures tracking k = v(g)/v(vin), buffer gm, gate pole, core level needed."""
import os, sys, math, cmath, json, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
PDK = "/home/johni/.ciel/sky130A/libs.tech/combined/sky130.lib.spice"
HERE = os.path.dirname(os.path.abspath(__file__))
P5 = "sky130_fd_pr__pfet_g5v0d10v5"; N5 = "sky130_fd_pr__nfet_g5v0d10v5"; NV = "sky130_fd_pr__nfet_05v0_nvt"
def buf(name, ib):
    if name == "direct":      # ideal reference: core drives gate through 1.4 kohm
        return "Rb core g 1.4k", None
    if name == "nfol_dnw":    # NMOS follower, body tied to source (isolated p-well, needs deep n-well)
        return f"XB vin core g g {N5} w=10 l=0.5 m=4\nIb g 0 {ib}", f"@m.xb.m{N5}"
    if name == "nfol_sub":    # NMOS follower, body at ground (p-substrate)
        return f"XB vin core g 0 {N5} w=10 l=0.5 m=4\nIb g 0 {ib}", f"@m.xb.m{N5}"
    if name == "native":      # native NMOS follower, body at ground
        return f"XB vin core g 0 {NV} w=10 l=1 m=4\nIb g 0 {ib}", "@m.xb.mnhvnative_model"
    if name == "pfol":        # PMOS follower, body = source, current source from VIN
        return f"XB 0 core g g {P5} w=10 l=0.5 m=4\nIb vin g {ib}", f"@m.xb.m{P5}"
    if name == "comp":        # PMOS follower then NMOS follower (DNW), old-style complementary buffer
        return (f"XP 0 core x1 x1 {P5} w=10 l=0.5 m=4\nIp vin x1 {ib/2}\n"
                f"XB vin x1 g g {N5} w=10 l=0.5 m=4\nIb g 0 {ib/2}"), f"@m.xb.m{N5}"
    raise ValueError(name)
def deck(name, ib, vin, voff, corner, mode):
    b, _ = buf(name, ib)
    ctl = (f"dc Vo 0 {vin} 0.01\nwrdata OUT i(Vout) v(g) v(core)" if mode == "dc" else
           "op\nprint v(g) v(core) i(Vout)\nac dec 20 100 1e9\nwrdata OUT v(g)")
    core = f"Vo vo 0 {voff}\nBcore core 0 V=V(vin)-V(vo)"
    return f"""* gate drive {name}
.lib {PDK} {corner}
.temp 27
Vin vin 0 {vin} ac 1
Vout out 0 1.8
X1 out g vin vin {P5} w=10 l=0.5 m=202
{core}
{b}
.control
set wr_singlescale
set numdgt=8
{ctl}
.endc
.end
"""
def sim(text):
    fd, p = tempfile.mkstemp(suffix=".cir", dir=HERE); os.close(fd); out = p + ".dat"
    open(p, "w").write(text.replace("OUT", out))
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    try: rows = [list(map(float, l.split())) for l in open(out)]
    except FileNotFoundError: rows = None
    for q in (p, out):
        if os.path.exists(q): os.remove(q)
    return r.stdout, rows
def point(j):
    name, ib, vin, il, corner = j
    _, rows = sim(deck(name, ib, vin, 0, corner, "dc"))
    # i(Vout): current into +node of Vout from circuit = pass current (positive when pass sources into out)
    sol = None
    for a, b in zip(rows, rows[1:]):
        ia, ib_ = a[1], b[1]
        if (ia - il) * (ib_ - il) <= 0 and ia != ib_:
            sol = a[0] + (il - ia) * (b[0] - a[0]) / (ib_ - ia); break
    if sol is None: return dict(buf=name, ib=ib, vin=vin, il=il, c=corner, ok=False)
    st, rows = sim(deck(name, ib, vin, sol, corner, "ac"))
    op = {}
    for line in st.splitlines():
        if "=" in line and line.strip().startswith(("v(", "i(")):
            k, v = line.split("="); op[k.strip()] = float(v)
    f = [r[0] for r in rows]; k = [complex(r[1], r[2]) for r in rows]
    def at(ft):
        i = min(range(len(f)), key=lambda q: abs(math.log(f[q] / ft))); return k[i]
    res = dict(buf=name, ib=ib, vin=vin, il=il, c=corner, ok=True, voff=sol, vg=op.get("v(g)"), vcore=op.get("v(core)"))
    for lab, ft in (("1k", 1e3), ("1M", 1e6), ("13M", 13.56e6), ("100M", 1e8)):
        z = at(ft); res["k" + lab] = abs(z); res["ph" + lab] = math.degrees(cmath.phase(z)); res["e" + lab] = abs(1 - z)
    return res
if __name__ == "__main__":
    BUFS = ["direct", "nfol_dnw", "nfol_sub", "native", "pfol", "comp"]
    PTS = [(2.0, 1e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 20e-3)]
    jobs = [(b, ib, v, il, "tt") for b in BUFS for ib in (50e-6, 100e-6) for v, il in PTS]
    with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(point, jobs))
    json.dump(R, open(os.path.join(HERE, "gate_drive.json"), "w"), indent=0)
    print("done")
