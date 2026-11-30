#!/usr/bin/env python3 -I
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins, psr
from concurrent.futures import ThreadPoolExecutor
G = "@m.x1.msky130_fd_pr__pfet_g5v0d10v5"
def point(**kw):
    op, f, fb, _, _ = run(mode="T", **kw)
    dc, ugf, pm = margins(f, fb)
    _, f2, _, out, _ = run(mode="psr", **kw)
    p = psr(f2, out)
    return dict(vout=op["v(out)"], vg=op["v(g)"], gm=op[G + "[gm]"], gds=op[G + "[gds]"], cgg=op[G + "[cgg]"], t0=dc, ugf=ugf, pm=pm, psr=p)
def pmap(items):
    with ThreadPoolExecutor(max_workers=NW) as ex:
        return list(ex.map(lambda it: (it[0], point(**it[1])), items))
NW = os.cpu_count() or 2
def fmt(x, n=1): return "-" if x is None else f"{x:.{n}f}"
def row(tag, r):
    return (f"| {tag} | {r['vg']:.2f} | {r['gm']*1e3:.1f} | {r['gm']/r['gds']:.2f} | {r['cgg']*1e12:.2f} | {r['t0']:.0f} | "
            f"{fmt(r['ugf']/1e6 if r['ugf'] else None,2)} | {fmt(r['pm'],0)} | " + " / ".join(f"{x:.0f}" for x in r["psr"]) + " |")
HDR = "| case | Vg V | gm mS | gm/gds | Cgg pF | T0 dB | UGF MHz | PM deg | PSR dB @1k/100k/1M/13.56M |\n|---|---|---|---|---|---|---|---|---|"
o = []; P = o.append
which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("all", "s1"):
    P("## S1. Baseline EA (A0 60 dB, EA UGB 5 MHz, buffer Ib 2.5 uA, Ceff 100 pF), TT 27C\n"); P(HDR)
    for tag, r in pmap([(f"VIN {vin} / {il*1e3:.0f} mA", dict(vin=vin, il=il)) for vin in (2.0, 3.3, 5.0) for il in (1e-3, 5e-3, 20e-3)]): P(row(tag, r))
    P("")
if which in ("all", "s2"):
    P("## S2. Corners, baseline EA, VIN 2.0 and 5.0, 1 and 20 mA\n"); P(HDR)
    for tag, r in pmap([(f"{c}/{t}C VIN {vin} / {il*1e3:.0f} mA", dict(vin=vin, il=il, corner=c, temp=t)) for c, t in (("tt", 27), ("ss", 85), ("ff", 0), ("fs", 27), ("sf", 27)) for vin in (2.0, 5.0) for il in (1e-3, 20e-3)]): P(row(tag, r))
    P("")
if which in ("all", "s3"):
    for name, key, vals in (("A0 (dB)", "a0db", (40, 50, 60, 70, 80)), ("EA UGB (Hz)", "ugb", (1e6, 5e6, 20e6, 50e6)),
                            ("buffer Ib (A)", "ib", (1e-6, 2.5e-6, 10e-6, 40e-6)), ("Ceff (F)", "ceff", (10e-12, 100e-12, 1e-9))):
        P(f"## S3. Sweep {name}; other params baseline; VIN 5.0 and 2.0; 1 and 20 mA; TT 27C\n"); P(HDR)
        for tag, r in pmap([(f"{key}={v:g} | VIN {vin} / {il*1e3:.0f} mA", dict(vin=vin, il=il, **{key: v})) for v in vals for vin, il in ((2.0, 20e-3), (5.0, 1e-3), (5.0, 20e-3))]): P(row(tag, r))
        P("")
open(f"results_{which}.md", "w").write("\n".join(o)); print("\n".join(o))
