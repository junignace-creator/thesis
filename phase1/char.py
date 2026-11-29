#!/usr/bin/env python3 -I
"""Phase 1: transistor characterization. Generates ngspice decks, runs them, saves CSV.
usage: python3 -I char.py   (writes data/*.csv)"""
import subprocess, os, sys, csv
PDK = "/home/johni/.ciel/sky130A/libs.tech/combined/sky130.lib.spice"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data"); os.makedirs(OUT, exist_ok=True)
DEVS = {  # name: (polarity, vmax, Ls, Vds list)
 "nfet_01v8":       (+1, 1.8, [0.15, 0.25, 0.5, 1.0, 2.0], [0.1, 0.2, 0.9]),
 "pfet_01v8":       (-1, 1.8, [0.15, 0.25, 0.5, 1.0, 2.0], [0.1, 0.2, 0.9]),
 "nfet_g5v0d10v5":  (+1, 5.0, [0.5, 1.0, 2.0], [0.1, 0.2, 2.5]),
 "pfet_g5v0d10v5":  (-1, 5.0, [0.5, 1.0, 2.0], [0.1, 0.2, 2.5]),
}
CORNERS = ["tt", "ss", "ff", "fs", "sf"]; TEMPS = [0, 27, 85]
PARS = ["id", "gm", "gds", "vth", "vdsat", "cgg", "cgs", "cgd", "cdb"]

def run(dev, corner, temp):
    pol, vmax, Ls, vds = DEVS[dev]
    mod = f"sky130_fd_pr__{dev}"
    insts = [(i, L, v) for i, (L, v) in enumerate((L, v) for L in Ls for v in vds)]
    lines = [f"* {dev} {corner} {temp}", f".lib {PDK} {corner}", f".temp {temp}", "Vg g 0 0"]
    for i, L, v in insts:
        lines += [f"Vd{i} d{i} 0 {pol*v}", f"X{i} d{i} g 0 0 {mod} w=10 l={L}"]
        for p in PARS: lines.append(f".save @m.x{i}.m{mod}[{p}]")
    names = " ".join(f"@m.x{i}.m{mod}[{p}]" for i, _, _ in insts for p in PARS)
    f = os.path.join(OUT, f"{dev}_{corner}_{temp}.raw.txt")
    lines += [".control", "set wr_singlescale", "set wr_vecnames", "set numdgt=7",
              f"dc Vg 0 {pol*vmax} {pol*0.01}", f"wrdata {f} {names}", ".endc", ".end"]
    deck = os.path.join(OUT, f"{dev}_{corner}_{temp}.cir")
    open(deck, "w").write("\n".join(lines))
    r = subprocess.run(["ngspice", "-b", deck], capture_output=True, text=True)
    if not os.path.exists(f): print(r.stdout[-800:], r.stderr[-800:]); sys.exit(1)
    rows = [l.split() for l in open(f)]
    hdr, data = rows[0], [[float(x) for x in r] for r in rows[1:]]
    out = os.path.join(OUT, f"{dev}_{corner}_{temp}.csv")
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["L", "vds", "vgs"] + PARS)
        k = 1
        for i, L, v in insts:
            for row in data:
                w.writerow([L, v, abs(row[0])] + [row[k + j] for j in range(len(PARS))])
            k += len(PARS)
    os.remove(f); os.remove(deck)

if __name__ == "__main__":
    for d in DEVS:
        for c in CORNERS:
            for t in TEMPS:
                run(d, c, t)
        print("done", d, flush=True)
