#!/usr/bin/env python3 -I
"""CFFRC model on top of config B + ideal gate tracking (k0 1, 200 MHz). Mffrc PMOS 5V W=200um, Vsg 1.1 V (0.3-0.57 mA),
gate ripple = kf*vin (HP 1 kHz, LP 200 MHz). TT27, 7 spec points. Sweep kf."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
BASE = dict(a0db=66, ugb=3e6, ib=100e-6, fast_db=20, cm=dict(ceq=4e-9, esr=1.2, esl=0.8e-9, c1=200e-12), track_k=1.0, track_f=200e6)
PTS = [(2.0, 1e-3), (2.1, 5e-3), (2.2, 10e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 5e-3), (5.0, 20e-3)]
KF = [None, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0]
FS = (1e3, 1e4, 1e5, 1e6, 13.56e6)
def job(j):
    (v, il), kf = j
    kw = dict(vin=v, il=il, **BASE)
    if kf is not None: kw["ffrc"] = dict(m=20, vsg=1.1, kf=kf)
    op, f, _, out, _ = run(mode="psr", **kw)
    db = [20 * math.log10(abs(x)) for x in out]
    band = [d for fr, d in zip(f, db) if fr <= 13.6e6]
    f45 = next((f[i] for i in range(len(f)) if db[i] > -45), None)
    at = [db[min(range(len(f)), key=lambda q: abs(math.log(f[q] / x)))] for x in FS]
    return dict(vin=v, il=il, kf=kf, at=at, worst=max(band), f45=f45, vout=op["v(out)"])
def tjob(p):
    v, il = p
    _, f, fb, _, _ = run(mode="T", vin=v, il=il, ffrc=dict(m=20, vsg=1.1, kf=1.0), **BASE)
    t0, ugf, pm = margins(f, fb); return dict(vin=v, il=il, ugf=ugf, pm=pm)
with ThreadPoolExecutor(os.cpu_count()) as ex:
    R = list(ex.map(job, [(p, k) for p in PTS for k in KF])); T = list(ex.map(tjob, PTS))
json.dump(dict(R=R, T=T), open("ffrc_sweep.json", "w")); print("done")
