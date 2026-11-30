#!/usr/bin/env python3 -I
"""Extended: high-GBW pole-zero EA, Ceff 30 pF, A0 66 dB"""
import os, sys, json, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop import run, margins
from concurrent.futures import ThreadPoolExecutor
CASES = [(2.0, 1e-3), (2.0, 20e-3), (5.0, 1e-3), (5.0, 20e-3)]
UGB = [3e6, 10e6, 30e6, 100e6]; AMID = [-20, -10, 0, 10]; IB = [10e-6, 40e-6]; CEFF = 30e-12
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "search3.jsonl")
jobs = [(u, a, i, v, il) for u in UGB for a in AMID for i in IB for v, il in CASES]
def work(j):
    u, a, i, v, il = j
    op, f, fb, _, _ = run(vin=v, il=il, a0db=66, ugb=u, ceff=CEFF, ib=i, mode="T", amid_db=a)
    t0, ugf, pm = margins(f, fb)
    rec = dict(ugb=u, amid=a, ib=i, vin=v, il=il, t0=t0, ugf=ugf, pm=pm)
    with open(LOG, "a") as fh: fh.write(json.dumps(rec) + "\n")
    return rec
if __name__ == "__main__":
    open(LOG, "w").close()
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as ex: list(ex.map(work, jobs))
    print("done")
