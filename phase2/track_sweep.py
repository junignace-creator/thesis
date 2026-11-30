#!/usr/bin/env python3 -I
"""Gate-tracking test: buffer output = EA + k0*vin (single pole ft). TT27, 7 spec points, two loop configs."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
CFG = {"A: E3b + 100 pF": dict(a0db=66, ugb=3e6, amid_db=0, ib=25e-6, ceff=100e-12),
       "B: 2-path Af20 + 4 nF cmult": dict(a0db=66, ugb=3e6, ib=100e-6, fast_db=20,
                                           cm=dict(ceq=4e-9, esr=1.2, esl=0.8e-9, c1=200e-12))}
PTS = [(2.0, 1e-3), (2.1, 5e-3), (2.2, 10e-3), (2.4, 20e-3), (5.0, 1e-3), (5.0, 5e-3), (5.0, 20e-3)]
TRK = [(None, None)] + [(k, ft) for k in (0.9, 0.97, 1.0) for ft in (10e6, 50e6, 200e6)]
FS = (1e3, 1e4, 1e5, 1e6, 13.56e6)
def psr_job(j):
    c, (v, il), (k, ft) = j
    kw = dict(vin=v, il=il, **CFG[c])
    if k is not None: kw.update(track_k=k, track_f=ft)
    _, f, _, out, _ = run(mode="psr", **kw)
    db = [20 * math.log10(abs(x)) for x in out]
    band = [d for fr, d in zip(f, db) if fr <= 13.6e6]
    f45 = next((f[i] for i in range(len(f)) if db[i] > -45), None)
    at = [db[min(range(len(f)), key=lambda q: abs(math.log(f[q] / x)))] for x in FS]
    return dict(cfg=c, vin=v, il=il, k=k, ft=ft, at=at, worst=max(band), f45=f45)
def t_job(j):
    c, (v, il) = j
    _, f, fb, _, _ = run(mode="T", vin=v, il=il, **CFG[c]); t0, ugf, pm = margins(f, fb)
    return dict(cfg=c, vin=v, il=il, ugf=ugf, pm=pm)
with ThreadPoolExecutor(os.cpu_count()) as ex:
    T = list(ex.map(t_job, [(c, p) for c in CFG for p in PTS]))
    R = list(ex.map(psr_job, [(c, p, t) for c in CFG for p in PTS for t in TRK]))
json.dump(dict(T=T, R=R), open("track_sweep.json", "w"))
print("done")
