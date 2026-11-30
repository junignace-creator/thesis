#!/usr/bin/env python3 -I
"""Closed loop with the REAL folded-cascode core (Cc 3 pF to VIN) + complementary buffer (100+100 uA, ideal sources) + real pass.
VREF 1.2 V, divider 100k/200k (beta 0.667), resistive load, output cap: ideal 100 pF or c-mult model (4 nF, ESR 1.2, ESL 0.8 nH, C1 200 pF).
mode T: series injection at the EA feedback input; mode psr: VIN ac 1."""
import os, sys, math, cmath, json, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ea_core import core, PDK, N, P
HERE = os.path.dirname(os.path.abspath(__file__))
def deck(vin, il, mode, cout, corner="tt", temp=27, ib=100e-6, cc=3e-12, rz=0, gf=0, fhp=100e3, ftail=0, fm=4, cin=0.2e-12, rbf=50e6, sc=1, ccref="vin"):
    CCN = 'vin' if ccref == 'vin' else '0'
    capl = (f"Cout out 0 {cout['c']}" if cout["type"] == "ideal" else
            f"Lcm out ncl {cout['esl']}\nRcm ncl ncr {cout['esr']}\nCcm ncr 0 {cout['ceq']}\nC1l out 0 {cout['c1']}")
    FASTP = "" if not gf else (f"Efd nfd 0 vfb vp 1\nCfd nfd nhp 1n\nRfd nhp 0 {1 / (2 * math.pi * fhp * 1e-9)}\n"
                                f"Gf 0 eo nhp 0 {gf}\n")
    if ftail:
        FASTP += (f"Cfi vfb gfa {cin}\nRbfa gfa vp {rbf}\n"
                  f"XF1 f1 gfa ftl 0 {N} w=10 l=0.5 m={fm}\nXF2 f2 vp ftl 0 {N} w=10 l=0.5 m={fm}\nIft ftl 0 {ftail}\n")
    brk = "Vt vfb fbd dc 0 ac 1" if mode == "T" else "Rfb vfb fbd 1m"
    return f"""* real loop
.lib {PDK} {corner}
.temp {temp}
Vin vin 0 {vin} {'ac 1' if mode == 'psr' else ''}
Vref vp 0 1.2
{core(it=6e-6 * sc, ipt=5e-6 * sc + ftail / 2, sc=sc).replace('XM1 f1 vp ', 'XM1 f1 VFBX ').replace('XM2 f2 vfb ', 'XM2 f2 vp ').replace('VFBX', 'vfb')}
{(f'Rz eo ncz {rz}' + chr(10) + f'Cc ncz {CCN} {cc}') if rz else f'Cc eo {CCN} {cc}'}
{FASTP}XP 0 eo x1 x1 {P} w=10 l=0.5 m=4
Ip vin x1 {ib}
XB vin x1 g g {N} w=10 l=0.5 m=4
Ib g 0 {ib}
X1 out g vin vin {P} w=10 l=0.5 m=202
RL out 0 {1.8 / il}
{capl}
Rd1 out fbd 100k
Rd2 fbd 0 200k
{brk}
.nodeset v(out)=1.8 v(g)={vin - 1.2} v(eo)={min(vin - 1.2, 0.75 + (vin - 2.0) * 0.9)}
.control
set wr_singlescale
set numdgt=8
op
print v(out) v(g) v(eo) i(Vin)
ac dec 20 10 1e8
wrdata OUT v(fbd) v(vfb) v(out)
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
    try: rows = [list(map(float, l.split())) for l in open(out)]
    except FileNotFoundError: rows = None
    for q in (p, out):
        if os.path.exists(q): os.remove(q)
    return op, rows
def margins(f, T):
    mag = [abs(x) for x in T]; ph = []; prev = None; off = 0
    for x in T:
        a = math.degrees(cmath.phase(x))
        if prev is not None:
            while a + off - prev > 180: off -= 360
            while a + off - prev < -180: off += 360
        prev = a + off; ph.append(prev)
    for i in range(1, len(f)):
        if mag[i - 1] >= 1 > mag[i]:
            a = math.log(mag[i - 1]) / (math.log(mag[i - 1]) - math.log(mag[i]))
            return 20 * math.log10(mag[0]), f[i - 1] * (f[i] / f[i - 1]) ** a, 180 + ph[i - 1] + a * (ph[i] - ph[i - 1])
    return 20 * math.log10(mag[0]), None, None
COUT = {"100p": dict(type="ideal", c=100e-12), "cm4n": dict(type="cm", ceq=4e-9, esr=1.2, esl=0.8e-9, c1=200e-12)}
def point(j):
    vin, il, cn, rz = j[:4]; gf = j[4] if len(j) > 4 else 0; ft = j[5] if len(j) > 5 else 0
    sc = j[6] if len(j) > 6 else 1; cc = j[7] if len(j) > 7 else 3e-12
    op, rows = run(vin=vin, il=il, mode="T", cout=COUT[cn], rz=rz, gf=gf, ftail=ft, sc=sc, cc=cc)
    f = [r[0] for r in rows]; T = [-complex(r[1], r[2]) / complex(r[3], r[4]) for r in rows]
    t0, ugf, pm = margins(f, T)
    op2, rows2 = run(vin=vin, il=il, mode="psr", cout=COUT[cn], rz=rz, gf=gf, ftail=ft, sc=sc, cc=cc)
    f2 = [r[0] for r in rows2]; db = [20 * math.log10(abs(complex(r[5], r[6]))) for r in rows2]
    band = [d for fr, d in zip(f2, db) if fr <= 13.6e6]
    f45 = next((f2[i] for i in range(len(f2)) if db[i] > -45), None)
    at = lambda ft: db[min(range(len(f2)), key=lambda q: abs(math.log(f2[q] / ft)))]
    return dict(vin=vin, il=il, cout=cn, rz=rz, gf=gf, ftail=ft, sc=sc, cc=cc, vout=op2.get("v(out)"), vg=op2.get("v(g)"), t0=t0, ugf=ugf, pm=pm,
                worst=max(band), f45=f45, p=[at(x) for x in (1e3, 1e4, 1e5, 1e6, 13.56e6)])
if __name__ == "__main__":
    RZ = [float(x) for x in (sys.argv[1:] or ['17e3'])]
    CFGS = [tuple(float(y) for y in c.split(':')) for c in os.environ['CFGS'].split(';')] if os.environ.get('CFGS') else [(1, 3e-12, r) for r in RZ]
    PTS = [(2.0, 1e-3), (2.1, 5e-3), (2.2, 10e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 5e-3), (5.0, 20e-3)]
    with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(point, [(v, il, c, rz, gf, ft, sc, cc) for (sc, cc, rz) in CFGS for ft in [float(x) for x in os.environ.get('FT', '0').split(',')] for gf in [float(x) for x in os.environ.get('GF', '0').split(',')] for c in os.environ.get("COUTS", "100p,cm4n").split(",") for v, il in PTS]))
    json.dump(R, open(os.path.join(HERE, os.environ.get("OUTJ", "loop_real_rz.json")), "w"), indent=0)
    for r in R:
        f45 = r["f45"]; fs = ">13.56M" if (f45 is None or f45 > 1.4e7) else (f"{f45/1e3:.0f}k" if f45 < 1e6 else f"{f45/1e6:.1f}M")
        print(f"sc {r['sc']:g} Cc {r['cc']*1e12:g}p ft {r['ftail']*1e6:g}uA gf {r['gf']*1e3:g}mS Rz {r['rz']/1e3:g}k {r['cout']:5s} {r['vin']}V/{r['il']*1e3:g}mA vout {r['vout']:.3f} T0 {r['t0']:.0f} UGF {(r['ugf'] or 0)/1e6:.2f}M PM {r['pm'] if r['pm'] is None else round(r['pm'])} "
              f"| PSR 1k/10k/100k/1M/13.56M {' / '.join(f'{x:.0f}' for x in r['p'])} | worst {r['worst']:.0f} | 45dB to {fs}")
