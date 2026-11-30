#!/usr/bin/env python3 -I
"""Phase 3 EA core bench: old NMOS-input folded cascode (wide-swing NMOS mirror, real cascode bias, ideal 1 uA refs), VREF 1.2 V,
compensation cap Cc at the high-Z node 'eo' referenced to ground or to VIN, driving the complementary buffer (100+100 uA, ideal sources)
into the real pass gate (VOUT held 1.8 V). DC: gate forced to the target level by a DC-only feedback (L/C), AC open loop.
mode gain: VREF ac 1 -> v(g) (A0, UGB).  mode track: VIN ac 1, inputs AC-grounded -> k = v(g)/v(vin) and v(eo)/v(vin)."""
import os, sys, math, cmath, json, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
PDK = "/home/johni/.ciel/sky130A/libs.tech/combined/sky130.lib.spice"
HERE = os.path.dirname(os.path.abspath(__file__))
N = "sky130_fd_pr__nfet_g5v0d10v5"; P = "sky130_fd_pr__pfet_g5v0d10v5"
VREF = 1.2
def core(it=6e-6, ipt=5e-6, casl=0.8, sc=1):
    mt = int(round(2 * it / 1e-6)); mp = int(round(2 * ipt / 1e-6)); mc = int(round(4 * casl * sc)); mi = int(round(2 * sc))
    return f"""Iref1 vin vbt 1e-6
XMb1 vbt vbt 0 0 {N} w=10 l=1.0 m=2
XM5 tail vbt 0 0 {N} w=10 l=1.0 m={mt}
XMbp vbp vbp vin vin {P} w=10 l=1.0 m=2
Iref2 vbp 0 1e-6
Xmbp2 vbnc vbp vin vin {P} w=10 l=1.0 m=2
XmbN vbnc vbnc 0 0 {N} w=10 l=20 m=1
Xmb4n vbpc vbt 0 0 {N} w=10 l=1.0 m=2
XmbP4 vbpc vbpc vin vin {P} w=10 l=16 m=1
XM1 f1 vp tail 0 {N} w=10 l=1.0 m={mi}
XM2 f2 vfb tail 0 {N} w=10 l=1.0 m={mi}
XM3 f1 vbp vin vin {P} w=10 l=1.0 m={mp}
XM4 f2 vbp vin vin {P} w=10 l=1.0 m={mp}
XM6 n1 vbpc f1 vin {P} w=10 l={casl} m={mc}
XM7 eo vbpc f2 vin {P} w=10 l={casl} m={mc}
XM8 n1 vbnc m1 0 {N} w=10 l={casl} m={mc}
XM9 eo vbnc m2 0 {N} w=10 l={casl} m={mc}
XM10 m1 n1 0 0 {N} w=10 l=1.0 m={mi}
XM11 m2 n1 0 0 {N} w=10 l=1.0 m={mi}
"""
def deck(vin, vg, mode, cc=3e-12, ccref="gnd", ib=100e-6, corner="tt", temp=27):
    ccn = "0" if ccref == "gnd" else "vin"
    vin_ac = "ac 1" if mode == "track" else ""
    vp_ac = "ac 1" if mode == "gain" else ""
    return f"""* EA core bench
.lib {PDK} {corner}
.temp {temp}
Vin vin 0 {vin} {vin_ac}
Vref vp 0 {VREF} {vp_ac}
{core()}
Cc eo {ccn} {cc}
XP 0 eo x1 x1 {P} w=10 l=0.5 m=4
Ip vin x1 {ib}
XB vin x1 g g {N} w=10 l=0.5 m=4
Ib g 0 {ib}
X1 out g vin vin {P} w=10 l=0.5 m=202
Vout out 0 1.8
Lfb g xfb 1e9
Vos vfb xfb {-(vg - VREF)}
Cfb vfb 0 1e3
.control
set wr_singlescale
set numdgt=8
op
print v(g) v(eo) v(x1) v(f1) v(f2) v(n1) v(m2) v(tail) i(Vin) i(Vout)
ac dec 20 10 1e9
wrdata OUT v(g) v(eo)
.endc
.end
"""
def run(**kw):
    fd, p = tempfile.mkstemp(suffix=".cir", dir=HERE); os.close(fd); out = p + ".dat"
    open(p, "w").write(deck(**kw).replace("OUT", out))
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    op = {}
    for line in r.stdout.splitlines():
        if "=" in line and line.strip().startswith(("v(", "i(")):
            k, v = line.split("="); op[k.strip()] = float(v)
    rows = [list(map(float, l.split())) for l in open(out)]
    os.remove(p); os.remove(out)
    f = [x[0] for x in rows]; g = [complex(x[1], x[2]) for x in rows]; eo = [complex(x[3], x[4]) for x in rows]
    return op, f, g, eo
def at(f, h, ft): return h[min(range(len(f)), key=lambda q: abs(math.log(f[q] / ft)))]
def point(j):
    vin, il, vg, ccref, cc = j
    op, f, g, _ = run(vin=vin, vg=vg, mode="gain", ccref=ccref, cc=cc)
    mag = [20 * math.log10(abs(x)) for x in g]
    ugb = None
    for i in range(len(f) - 1):
        if mag[i] >= 0 > mag[i + 1]: ugb = f[i]; break
    f3 = next((f[i] for i in range(len(f)) if mag[i] < mag[0] - 3), None)
    _, f2, g2, eo2 = run(vin=vin, vg=vg, mode="track", ccref=ccref, cc=cc)
    res = dict(vin=vin, il=il, ccref=ccref, cc=cc, a0=mag[0], f3=f3, ugb=ugb, vg=op.get("v(g)"), veo=op.get("v(eo)"),
               iq=-op.get("i(vin)", 0) - op.get("i(vout)", 0), m2=op.get("v(m2)"), f2=op.get("v(f2)"), ipass=op.get("i(vout)"))
    for lab, ft in (("1k", 1e3), ("100k", 1e5), ("1M", 1e6), ("13M", 13.56e6)):
        res["kg" + lab] = abs(1 - at(f2, g2, ft)); res["keo" + lab] = abs(1 - at(f2, eo2, ft))
    return res
if __name__ == "__main__":
    PTS = [(2.0, 1e-3, 0.971), (2.4, 20e-3, 0.984), (5.0, 1e-3, 4.05), (5.0, 20e-3, 3.70)]
    J = [(v, il, vg, ref, 3e-12) for v, il, vg in PTS for ref in ("gnd", "vin")]
    with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(point, J))
    json.dump(R, open(os.path.join(HERE, "ea_core.json"), "w"), indent=0)
    for r in R:
        print(f"{r['vin']}V/{r['il']*1e3:g}mA Cc->{r['ccref']}: A0 {r['a0']:.1f} dB f3 {r['f3']} UGB {r['ugb']} | g {r['vg']:.3f} eo {r['veo']:.3f} "
              f"Iq {r['iq']*1e6:.0f}uA ipass {r['ipass']*1e3:.2f}mA | 1-k(g) 1k {r['kg1k']*100:.1f}% 100k {r['kg100k']*100:.1f}% "
              f"1M {r['kg1M']*100:.1f}% 13.56M {r['kg13M']*100:.1f}% | 1-k(eo) 1k {r['keo1k']*100:.1f}% 13.56M {r['keo13M']*100:.1f}%")
