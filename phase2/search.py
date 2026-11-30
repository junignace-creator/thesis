#!/usr/bin/env python3 -I
"""Joint search: EA UGB x Ceff x buffer Ib. A0 fixed 66 dB, TT 27C. PM at 5 load/VIN points. Progress -> search.jsonl"""
import os, sys, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
CASES = [(2.0, 1e-3), (2.0, 20e-3), (5.0, 1e-3), (5.0, 5e-3), (5.0, 20e-3)]
UGB = [0.1e6, 0.3e6, 1e6, 3e6]; CEFF = [10e-12, 30e-12, 100e-12]; IB = [1e-6, 2.5e-6, 10e-6]
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "search.jsonl")
jobs = [(u, c, i, v, il) for u in UGB for c in CEFF for i in IB for v, il in CASES]
def work(j):
    u, c, i, v, il = j
    op, f, fb, _, _ = run(vin=v, il=il, a0db=66, ugb=u, ceff=c, ib=i, mode="T")
    t0, ugf, pm = margins(f, fb)
    rec = dict(ugb=u, ceff=c, ib=i, vin=v, il=il, t0=t0, ugf=ugf, pm=pm)
    with open(LOG, "a") as fh: fh.write(json.dumps(rec) + "\n")
    return rec
if __name__ == "__main__":
    open(LOG, "w").close()
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as ex: list(ex.map(work, jobs))
    print("done")
