#!/usr/bin/env python3 -I
"""Data for the report figures: Bode (T) before/after Rz, PSR vs f baseline, PSR with Cc to VIN vs ground."""
import os, sys, json, math, cmath
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop_real as L
from concurrent.futures import ThreadPoolExecutor
COUT = L.COUT["cm4n"]
def bode(j):
    vin, il, rz = j
    op, rows = L.run(vin=vin, il=il, mode="T", cout=COUT, rz=rz)
    f = [r[0] for r in rows]; T = [-complex(r[1], r[2]) / complex(r[3], r[4]) for r in rows]
    ph = []; prev = None; off = 0
    for x in T:
        a = math.degrees(cmath.phase(x))
        if prev is not None:
            while a + off - prev > 180: off -= 360
            while a + off - prev < -180: off += 360
        prev = a + off; ph.append(prev)
    t0, ugf, pm = L.margins(f, T)
    return dict(vin=vin, il=il, rz=rz, f=f, mag=[20 * math.log10(abs(x)) for x in T], ph=ph, ugf=ugf, pm=pm)
def psr(j):
    vin, il, ccref = j
    op, rows = L.run(vin=vin, il=il, mode="psr", cout=COUT, rz=80e3, ccref=ccref)
    f = [r[0] for r in rows]; db = [20 * math.log10(abs(complex(r[5], r[6]))) for r in rows]
    return dict(vin=vin, il=il, ccref=ccref, f=f, db=db)
PTS = [(2.0, 1e-3), (2.1, 5e-3), (2.2, 10e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 5e-3), (5.0, 20e-3)]
with ThreadPoolExecutor(os.cpu_count()) as ex:
    B = list(ex.map(bode, [(v, il, rz) for v, il in ((2.0, 1e-3), (2.4, 20e-3), (5.0, 20e-3)) for rz in (0, 80e3)]))
    P = list(ex.map(psr, [(v, il, "vin") for v, il in PTS] + [(v, il, "gnd") for v, il in ((2.4, 20e-3), (5.0, 1e-3))]))
json.dump(dict(B=B, P=P), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig_data.json"), "w"))
print("done")
