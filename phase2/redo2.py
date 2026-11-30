#!/usr/bin/env python3 -I
"""Re-evaluate 3 candidate behavioral EAs on the load-dependent dropout spec. A0 66 dB, Ceff 30 pF."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
EAS = {"E3 PZ 3M Amid0 Ib10u": dict(ugb=3e6, ib=10e-6, amid_db=0),
       "E3b PZ 3M Amid0 Ib25u": dict(ugb=3e6, ib=25e-6, amid_db=0)}
CEFFS = [30e-12, 100e-12, 300e-12]
LOW = [(2.0, 1e-3), (2.1, 5e-3), (2.2, 10e-3), (2.4, 20e-3)]
CASES = [("ss", 85, v, il) for v, il in LOW] + [("tt", 27, v, il) for v, il in LOW] + [("tt", 27, 5.0, il) for il in (1e-3, 5e-3, 20e-3)]
def pt(j):
    name, ce, (c, t, v, il) = j
    kw = dict(vin=v, il=il, corner=c, temp=t, a0db=66, ceff=ce, **EAS[name])
    op, f, fb, _, _ = run(mode="T", **kw); t0, ugf, pm = margins(f, fb)
    _, f2, _, out, _ = run(mode="psr", **kw)
    db = [20 * math.log10(abs(x)) for x in out]
    f45 = next((f2[i] for i in range(len(f2)) if db[i] > -45), None)
    at = lambda ft: db[min(range(len(f2)), key=lambda k: abs(math.log(f2[k] / ft)))]
    return dict(ea=name, ceff=ce, c=c, t=t, vin=v, il=il, t0=t0, ugf=ugf, pm=pm, f45=f45, p10=at(1e3), p100k=at(1e5), p13=at(13.56e6))
jobs = [(n, ce, c) for n in EAS for ce in CEFFS for c in CASES]
with ThreadPoolExecutor(os.cpu_count()) as ex: R = list(ex.map(pt, jobs))
json.dump(R, open("redo2.json", "w"))
o = ["| EA | Ceff pF | corner | VIN/load | T0 dB | UGF MHz | PM | PSR@1k | f(PSR<-45dB) | PSR@100k | PSR@13.56M |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in R:
    o.append(f"| {r['ea']} | {r['ceff']*1e12:g} | {r['c']}{r['t']} | {r['vin']} V/{r['il']*1e3:g} mA | {r['t0']:.0f} | {(r['ugf'] or 0)/1e6:.2f} | "
             f"{'-' if r['pm'] is None else round(r['pm'])} | {r['p10']:.0f} | {'<10 Hz' if r['f45'] is not None and r['f45'] <= 10 else ('>100 MHz' if r['f45'] is None else f'{r[chr(102)+chr(52)+chr(53)]/1e3:.2f} kHz')} | {r['p100k']:.0f} | {r['p13']:.0f} |")
open("results_redo2.md", "w").write("\n".join(o)); print("\n".join(o))
