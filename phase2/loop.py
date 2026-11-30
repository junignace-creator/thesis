#!/usr/bin/env python3 -I
"""Phase 2: LDO loop with REAL 5 V pass PMOS + BEHAVIORAL EA (gm stage + buffer) + ideal Ceff at output.
Assumptions (mine): VOUT 1.8, VREF 0.9 (beta .5), Ceff = ideal C at VOUT (stands in for C-multiplier), EA has no own PSR."""
import subprocess, os, math, cmath, tempfile
PDK = "/home/johni/.ciel/sky130A/libs.tech/combined/sky130.lib.spice"
PASSM = "sky130_fd_pr__pfet_g5v0d10v5"
def deck(vin, il, corner="tt", temp=27, a0db=60, ugb=5e6, ib=2.5e-6, ceff=100e-12, mode="T",
         w_m=202, l=0.5, goff=None, fmax=1e8, amid_db=None, cp=100e-15, casc_vcs=None, fast_db=None, fast_pole=50e6, cm=None, track_k=None, track_f=50e6, ffrc=None):
    gm1 = 100e-6; A0 = 10 ** (a0db / 20); R1 = A0 / gm1; C1 = gm1 / (2 * math.pi * ugb)
    rb = 1.0 / (15 * ib); rl = 1.8 / il
    # DC gate level guess for the bias battery (tracks nothing: ac 0)
    if goff is None: goff = vin - 1.3
    Lfb = "Vt vfb fbd dc 0 ac 1" if mode == "T" else "Rfb fbd vfb 1m"
    OP2 = '' if casc_vcs is None else f'print v(d1) @m.x2.m{PASSM}[gm] @m.x2.m{PASSM}[gds]'
    vin_ac = "ac 1" if mode == "psr" else ""
    if cm is None: CEFFLINE = f"Ceff out 0 {ceff}"
    else:
        CEFFLINE = (f"Lcm out ncl {cm['esl']}\nRcm ncl ncr {cm['esr']}\nCcm ncr 0 {cm['ceq']}\nC1l out 0 {cm['c1']}")
    if ffrc is None: FFRC = ""
    else:
        fr = ffrc
        FFRC = (f"X3 out gf vin vin {PASSM} w=10 l={l} m={fr['m']}\n"
                f"Efa nfa 0 vin 0 1\nCfh nfa nfb 1n\nRfh nfb 0 {1 / (2 * math.pi * fr.get('fhp', 1e3) * 1e-9)}\n"
                f"Efl nfc 0 nfb 0 1\nRfl nfc nfd 1k\nCfl nfd 0 {1 / (2 * math.pi * fr.get('flp', 200e6) * 1e3)}\n"
                f"Bgf gf 0 V=V(vin)-{fr['vsg']}+{fr['kf'] - 1}*V(nfd)")
    if track_k is None: BUF = "Eb nb 0 n1b 0 1"
    else:
        # gate tracking: buffer output = EA output + k0*vin, single-pole tracking bandwidth track_f; DC kept unchanged
        goff = goff - track_k * vin
        BUF = (f"Etk nk 0 vin 0 {track_k}\nRtk nk nkf 1k\nCtk nkf 0 {1 / (2 * math.pi * track_f * 1e3)}\n"
               f"Bb nb 0 V=V(n1b)+V(nkf)")
    if fast_db is None: FAST = ""; VN = "n1"
    else:
        af = 10 ** (fast_db / 20); rf = af / gm1; cf = 1 / (2 * math.pi * fast_pole * rf)
        FAST = f"G2 0 n2 vfb vp {gm1}\nR2 n2 0 {rf}\nC2 n2 0 {cf}\nBs n3 0 V=V(n1)+V(n2)"; VN = "n3"
    if casc_vcs is None: PASSDEV = f"X1 out g vin vin {PASSM} w=10 l={l} m={w_m}"
    else: PASSDEV = (f"X1 d1 g vin vin {PASSM} w=10 l={l} m={w_m}\nX2 out vc d1 vin {PASSM} w=10 l={l} m={w_m}\n"
                     f"Vc vin vc {casc_vcs}")
    if amid_db is None: CZ = f"C1 n1 0 {C1}"
    else: CZ = f"Rz n1 nz {10 ** (amid_db / 20) / gm1}\nC1 nz 0 {C1}\nCp n1 0 {cp}"
    return f"""* ldo loop {mode}
.lib {PDK} {corner}
.temp {temp}
Vin vin 0 {vin} {vin_ac}
Vref vp 0 0.9
{PASSDEV}
{FFRC}
RL out 0 {rl}
{CEFFLINE}
Rd1 out fbd 100k
Rd2 fbd 0 100k
{Lfb}
G1 0 n1 vfb vp {gm1}
R1 n1 0 {R1}
{CZ}
{FAST}
Voff n1b {VN} {goff}
{BUF}
Rb nb g {rb}
.control
set wr_singlescale
set numdgt=8
op
print v(out) v(g) v(fbd) v(vfb) i(Vin)
print @m.x1.m{PASSM}[gm] @m.x1.m{PASSM}[gds] @m.x1.m{PASSM}[id] @m.x1.m{PASSM}[cgg]
{OP2}
ac dec 15 10 {fmax}
wrdata OUTFILE v(fbd) v(vfb) v(out) v(g)
.endc
.end
"""
def run(**kw):
    d = deck(**kw); fd, p = tempfile.mkstemp(suffix=".cir", dir=os.path.dirname(os.path.abspath(__file__)))
    outf = p + ".dat"; open(p, "w").write(d.replace("OUTFILE", outf)); os.close(fd)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    op = {}
    for line in r.stdout.splitlines():
        if "=" in line and (line.strip().startswith(("v(", "i(", "@m"))):
            k, v = line.split("="); op[k.strip()] = float(v)
    try:
        rows = [list(map(float, x.split())) for x in open(outf)]
    except FileNotFoundError:
        print(r.stdout[-1500:]); raise
    os.remove(p); os.remove(outf)
    f = [r_[0] for r_ in rows]
    cx = lambda r_, k: complex(r_[k], r_[k + 1])
    fb = [cx(r_, 1) / cx(r_, 3) for r_ in rows]; out = [cx(r_, 5) for r_ in rows]; g = [cx(r_, 7) for r_ in rows]
    return op, f, fb, out, g
def margins(f, T):
    """T = -v(fbd)/1. returns dc dB, ugf Hz, PM deg (None if never crosses)"""
    T = [-x for x in T]
    mag = [abs(x) for x in T]; ph = []
    prev = None; off = 0
    for x in T:  # unwrap
        a = math.degrees(cmath.phase(x))
        if prev is not None:
            while a + off - prev > 180: off -= 360
            while a + off - prev < -180: off += 360
        prev = a + off; ph.append(prev)
    ugf = pm = None
    for i in range(1, len(f)):
        if mag[i - 1] >= 1 > mag[i]:
            a = (math.log(mag[i - 1])) / (math.log(mag[i - 1]) - math.log(mag[i]))
            ugf = f[i - 1] * (f[i] / f[i - 1]) ** a
            pm = 180 + ph[i - 1] + a * (ph[i] - ph[i - 1]); break
    return 20 * math.log10(mag[0]), ugf, pm
def psr(f, out, fs=(1e3, 1e5, 1e6, 13.56e6)):
    res = []
    for ft in fs:
        i = min(range(len(f)), key=lambda k: abs(math.log(f[k] / ft))); res.append(20 * math.log10(abs(out[i])))
    return res
if __name__ == "__main__":
    op, f, fb, out, g = run(vin=2.0, il=20e-3, mode="T")
    print(op); print(margins(f, fb))
