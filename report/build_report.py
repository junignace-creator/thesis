#!/usr/bin/env python3 -I
"""Builds report/ea_report.html (single self-contained page) from the simulation data in phase2/ and phase3/."""
import json, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FD = json.load(open(os.path.join(ROOT, "phase3", "fig_data.json")))
PM = json.load(open(os.path.join(ROOT, "phase2", "passmap.json")))

# ---------------------------------------------------------------- charts
SER = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)", "var(--s5)", "var(--s6)", "var(--s7)"]
def fmt_f(v):
    if v >= 1e6: return f"{v/1e6:g}M"
    if v >= 1e3: return f"{v/1e3:g}k"
    return f"{v:g}"
def chart(series, w=640, h=300, xlog=True, ylog=False, xlim=(10, 1e8), ylim=(0, 1), xticks=None, yticks=None, xlabel="", ylabel="",
          hlines=(), vlines=(), legend=True, title="", legend_cols=1, fmt_y=lambda v: f"{v:g}"):
    ml, mr, mt, mb = 54, 14, 26 if title else 12, 42
    pw, ph = w - ml - mr, h - mt - mb
    def X(v):
        v = max(v, xlim[0])
        return ml + (math.log10(v) - math.log10(xlim[0])) / (math.log10(xlim[1]) - math.log10(xlim[0])) * pw if xlog else ml + (v - xlim[0]) / (xlim[1] - xlim[0]) * pw
    def Y(v):
        if ylog: return mt + ph - (math.log10(max(v, 1e-9)) - math.log10(ylim[0])) / (math.log10(ylim[1]) - math.log10(ylim[0])) * ph
        return mt + ph - (v - ylim[0]) / (ylim[1] - ylim[0]) * ph
    o = [f'<svg viewBox="0 0 {w} {h}" role="img" class="chart" xmlns="http://www.w3.org/2000/svg">']
    if title: o.append(f'<text x="{ml}" y="15" class="ct">{title}</text>')
    for t in (xticks or []):
        o.append(f'<line x1="{X(t):.1f}" y1="{mt}" x2="{X(t):.1f}" y2="{mt+ph}" class="grid"/><text x="{X(t):.1f}" y="{mt+ph+15}" class="tick" text-anchor="middle">{fmt_f(t)}</text>')
    for t in (yticks or []):
        o.append(f'<line x1="{ml}" y1="{Y(t):.1f}" x2="{ml+pw}" y2="{Y(t):.1f}" class="grid"/><text x="{ml-6}" y="{Y(t)+3:.1f}" class="tick" text-anchor="end">{fmt_y(t)}</text>')
    o.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" class="frame"/>')
    for (val, lab, cls) in hlines:
        o.append(f'<line x1="{ml}" y1="{Y(val):.1f}" x2="{ml+pw}" y2="{Y(val):.1f}" class="{cls}"/><text x="{ml+pw-4}" y="{Y(val)-4:.1f}" class="tick" text-anchor="end">{lab}</text>')
    for (val, lab, cls) in vlines:
        o.append(f'<line x1="{X(val):.1f}" y1="{mt}" x2="{X(val):.1f}" y2="{mt+ph}" class="{cls}"/><text x="{X(val)+4:.1f}" y="{mt+12}" class="tick">{lab}</text>')
    for i, s in enumerate(series):
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(s["x"], s["y"]) if xlim[0] <= x <= xlim[1] and ylim[0] - 1e-9 <= y <= ylim[1] + 1e-9)
        dash = ' stroke-dasharray="5 3"' if s.get("dash") else ""
        o.append(f'<polyline points="{pts}" fill="none" stroke="{s["c"]}" stroke-width="{s.get("sw", 1.8)}"{dash}/>')
    if xlabel: o.append(f'<text x="{ml+pw/2}" y="{h-5}" class="lab" text-anchor="middle">{xlabel}</text>')
    if ylabel: o.append(f'<text x="12" y="{mt+ph/2}" class="lab" text-anchor="middle" transform="rotate(-90 12 {mt+ph/2})">{ylabel}</text>')
    o.append("</svg>")
    leg = ""
    if legend:
        leg = '<div class="legend" style="grid-template-columns:repeat(%d,minmax(0,1fr))">' % legend_cols + "".join(
            f'<span><i style="background:{s["c"]};{"opacity:.55;" if s.get("dash") else ""}"></i>{s["n"]}</span>' for s in series) + "</div>"
    return "".join(o) + leg

# ---------------------------------------------------------------- circuit drawings
def mos(x, y, kind, name, sub="", gate="left", flip=False):
    """channel centred at (x,y); drain top, source bottom (PMOS source top). Returns svg group."""
    p = kind == "p"
    d = f'<g class="dev">'
    d += f'<line x1="{x+6}" y1="{y-18}" x2="{x+6}" y2="{y+18}" class="w2"/>'          # channel
    d += f'<line x1="{x}" y1="{y-12}" x2="{x}" y2="{y+12}" class="w2"/>'              # gate plate
    d += f'<line x1="{x+6}" y1="{y-14}" x2="{x+26}" y2="{y-14}" class="w"/><line x1="{x+26}" y1="{y-14}" x2="{x+26}" y2="{y-30}" class="w"/>'
    d += f'<line x1="{x+6}" y1="{y+14}" x2="{x+26}" y2="{y+14}" class="w"/><line x1="{x+26}" y1="{y+14}" x2="{x+26}" y2="{y+30}" class="w"/>'
    d += f'<line x1="{x}" y1="{y}" x2="{x-16}" y2="{y}" class="w"/>'
    # arrow on source side
    ay = y + 14 if not p else y - 14
    if p: d += f'<polygon points="{x+16},{ay} {x+10},{ay-3} {x+10},{ay+3}" class="fillw"/>'
    else: d += f'<polygon points="{x+10},{ay} {x+16},{ay-3} {x+16},{ay+3}" class="fillw"/>'
    d += f'<text x="{x+34}" y="{y-2}" class="dn">{name}</text>'
    if sub: d += f'<text x="{x+34}" y="{y+10}" class="ds">{sub}</text>'
    return d + "</g>"
def isrc(x, y, label):
    return (f'<circle cx="{x}" cy="{y}" r="10" class="w"/><line x1="{x}" y1="{y+6}" x2="{x}" y2="{y-6}" class="w"/>'
            f'<polygon points="{x},{y-7} {x-3},{y-1} {x+3},{y-1}" class="fillw"/><text x="{x+14}" y="{y+4}" class="ds">{label}</text>')
def res(x, y, label, horiz=True):
    if horiz:
        return (f'<polyline points="{x},{y} {x+6},{y} {x+9},{y-6} {x+15},{y+6} {x+21},{y-6} {x+27},{y+6} {x+30},{y} {x+36},{y}" class="w" fill="none"/>'
                f'<text x="{x+18}" y="{y-12}" class="ds" text-anchor="middle">{label}</text>')
    return (f'<polyline points="{x},{y} {x},{y+6} {x-6},{y+9} {x+6},{y+15} {x-6},{y+21} {x+6},{y+27} {x},{y+30} {x},{y+36}" class="w" fill="none"/>'
            f'<text x="{x+12}" y="{y+22}" class="ds">{label}</text>')
def cap(x, y, label, horiz=False):
    if horiz:
        return (f'<line x1="{x}" y1="{y}" x2="{x+10}" y2="{y}" class="w"/><line x1="{x+10}" y1="{y-9}" x2="{x+10}" y2="{y+9}" class="w2"/>'
                f'<line x1="{x+16}" y1="{y-9}" x2="{x+16}" y2="{y+9}" class="w2"/><line x1="{x+16}" y1="{y}" x2="{x+26}" y2="{y}" class="w"/>'
                f'<text x="{x+13}" y="{y-14}" class="ds" text-anchor="middle">{label}</text>')
    return (f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+10}" class="w"/><line x1="{x-9}" y1="{y+10}" x2="{x+9}" y2="{y+10}" class="w2"/>'
            f'<line x1="{x-9}" y1="{y+16}" x2="{x+9}" y2="{y+16}" class="w2"/><line x1="{x}" y1="{y+16}" x2="{x}" y2="{y+26}" class="w"/>'
            f'<text x="{x+14}" y="{y+17}" class="ds">{label}</text>')
def dot(x, y): return f'<circle cx="{x}" cy="{y}" r="2.6" class="fillw"/>'
def tag(x, y, t, anchor="start"): return f'<text x="{x}" y="{y}" class="tg" text-anchor="{anchor}">{t}</text>'
def ln(*pts, cls="w"): return f'<polyline points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="none" class="{cls}"/>'

def ea_schematic():
    s = ['<svg viewBox="0 0 1180 640" role="img" class="circuit" xmlns="http://www.w3.org/2000/svg">']
    VIN, GND = 40, 590
    s.append(ln((20, VIN), (1160, VIN), cls="rail")); s.append(tag(24, VIN - 8, "VIN (2.0 - 5.0 V)"))
    s.append(ln((20, GND), (1160, GND), cls="rail")); s.append(tag(24, GND + 16, "GND"))
    # top PMOS sources M3/M4 (source up)
    for cx, nm in ((230, "M3"), (520, "M4")):
        s.append(ln((cx + 26, VIN), (cx + 26, 96)))
        s.append(mos(cx, 126, "p", nm, "10u/1u x10"))
        s.append(ln((cx - 16, 126), (cx - 40, 126))); s.append(tag(cx - 44, 130, "Vbp", "end"))
        s.append(ln((cx + 26, 156), (cx + 26, 190)))
    s.append(dot(256, 190)); s.append(tag(262, 186, "f1")); s.append(dot(546, 190)); s.append(tag(552, 186, "f2"))
    # PMOS cascodes M6/M7
    for cx, nm in ((230, "M6"), (520, "M7")):
        s.append(ln((cx + 26, 190), (cx + 26, 222)))
        s.append(mos(cx, 252, "p", nm, "10u/0.8u x3"))
        s.append(ln((cx - 16, 252), (cx - 40, 252))); s.append(tag(cx - 44, 256, "Vbpc", "end"))
        s.append(ln((cx + 26, 282), (cx + 26, 320)))
    s.append(dot(256, 320)); s.append(tag(262, 316, "n1")); s.append(dot(546, 320)); s.append(tag(552, 316, "eo"))
    # NMOS cascodes M8/M9
    for cx, nm in ((230, "M8"), (520, "M9")):
        s.append(ln((cx + 26, 320), (cx + 26, 352)))
        s.append(mos(cx, 382, "n", nm, "10u/0.8u x3"))
        s.append(ln((cx - 16, 382), (cx - 40, 382))); s.append(tag(cx - 44, 386, "Vbnc", "end"))
        s.append(ln((cx + 26, 412), (cx + 26, 440)))
    # mirror M10/M11, gates tied to n1
    for cx, nm in ((230, "M10"), (520, "M11")):
        s.append(mos(cx, 470, "n", nm, "10u/1u x2"))
        s.append(ln((cx + 26, 500), (cx + 26, GND)))
    s.append(ln((256, 320), (180, 320), (180, 470), (214, 470))); s.append(dot(180, 470))
    s.append(ln((180, 470), (180, 540), (470, 540), (470, 470), (504, 470)))
    s.append(tag(190, 556, "M10 and M11 gates tied to n1 (wide-swing mirror)"))
    # input pair M1/M2 in the middle (drain top, source bottom)
    s.append(ln((256, 190), (368, 190), (368, 262)))
    s.append(mos(342, 292, "n", "M1", "10u/1u x2"))
    s.append(ln((326, 292), (300, 292))); s.append(tag(296, 296, "VFB", "end"))
    s.append(ln((546, 190), (460, 190), (460, 262)))
    s.append(mos(434, 292, "n", "M2", "10u/1u x2"))
    s.append(ln((418, 292), (396, 292))); s.append(tag(392, 296, "VREF 1.2 V", "end"))
    s.append(ln((368, 322), (368, 350), (460, 350), (460, 322))); s.append(dot(414, 350))
    s.append(ln((414, 350), (414, 420)))
    s.append(mos(388, 450, "n", "M5 tail", "10u/1u x12"))
    s.append(ln((372, 450), (352, 450))); s.append(tag(348, 454, "Vbt", "end"))
    s.append(ln((414, 480), (414, GND)))
    # Rz / Cc to VIN at eo
    s.append(ln((546, 320), (610, 320)))
    s.append(res(610, 320, "Rz 80k"))
    s.append(ln((646, 320), (672, 320), (672, 156)))
    s.append(cap(672, 130, "Cc 3p")); s.append(ln((672, 130), (672, VIN)))
    # eo to PMOS follower gate
    s.append(dot(546, 340)); s.append(ln((546, 320), (546, 340), (700, 340), (700, 252)))
    s.append(tag(552, 358, "eo to buffer"))
    s.append(isrc(826, 120, "100 uA")); s.append(ln((826, VIN), (826, 110)))
    s.append(ln((826, 130), (826, 222))); s.append(dot(826, 205)); s.append(tag(834, 201, "x1"))
    s.append(mos(800, 252, "p", "Mpf", "10u/0.5u x4"))
    s.append(ln((784, 252), (700, 252)))
    s.append(ln((826, 282), (826, 300), (846, 300), (846, GND)))
    # NMOS follower
    s.append(ln((826, 205), (884, 205), (884, 330)))
    s.append(mos(900, 330, "n", "Mnf", "10u/0.5u x4"))
    s.append(tag(930, 392, "body = source (deep n-well)"))
    s.append(ln((926, 300), (926, VIN)))
    s.append(ln((926, 360), (926, 430))); s.append(dot(926, 430)); s.append(tag(934, 426, "g"))
    s.append(isrc(926, 480, "100 uA")); s.append(ln((926, 430), (926, 470))); s.append(ln((926, 490), (926, GND)))
    # pass device
    s.append(ln((926, 430), (970, 430), (970, 280), (984, 280)))
    s.append(mos(1000, 280, "p", "Mmain", "10u/0.5u x202"))
    s.append(ln((1026, 250), (1026, VIN)))
    s.append(ln((1026, 310), (1026, 360))); s.append(dot(1026, 360)); s.append(tag(1034, 356, "VOUT 1.8 V"))
    # load and c-multiplier model
    s.append(ln((1026, 360), (1026, 400))); s.append(res(1026, 400, "RL", horiz=False)); s.append(ln((1026, 436), (1026, GND)))
    s.append(ln((1026, 370), (1100, 370), (1100, 384))); s.append(cap(1100, 384, "Ccm 4n (model)")); s.append(ln((1100, 410), (1100, GND)))
    s.append(f'<rect x="566" y="372" width="250" height="44" rx="4" class="hl"/><text x="574" y="389" class="hlt">Rz and Cc go to VIN (not GND):</text><text x="574" y="406" class="hlt">sets the zero, makes eo follow VIN ripple</text>')
    s.append("</svg>")
    return "".join(s)

def system_diagram():
    s = ['<svg viewBox="0 0 1000 360" role="img" class="circuit" xmlns="http://www.w3.org/2000/svg">']
    def box(x, y, w, h, t1, t2="", cls="bx"):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" class="{cls}"/><text x="{x+w/2}" y="{y+h/2-(4 if t2 else -4)}" class="bt" text-anchor="middle">{t1}</text>' + (f'<text x="{x+w/2}" y="{y+h/2+13}" class="ds" text-anchor="middle">{t2}</text>' if t2 else "")
    s.append(ln((20, 40), (980, 40), cls="rail")); s.append(tag(24, 32, "VIN  2.0 - 5.0 V  (rectifier output, ripple at 13.56 MHz)"))
    s.append(ln((20, 330), (980, 330), cls="rail")); s.append(tag(24, 346, "GND"))
    s.append(box(380, 90, 150, 52, "Folded-cascode EA", "A0 66 dB, UGB 2.5 MHz", "bx acc"))
    s.append(box(590, 90, 150, 52, "Gate buffer", "PMOS then NMOS follower"))
    s.append(box(790, 150, 150, 70, "Pass PMOS", "5 V, 2020 um / 0.5 um"))
    s.append(box(560, 255, 150, 50, "C-multiplier", "about 4 nF equivalent"))
    s.append(box(40, 170, 130, 50, "VREF", "1.2 V"))
    s.append(box(250, 255, 150, 50, "Divider", "100k / 200k, beta 0.667"))
    s.append(box(800, 255, 130, 50, "Load", "1 - 20 mA"))
    s.append(ln((170, 195), (300, 195), (300, 116), (380, 116))); s.append(tag(176, 188, "VREF"))
    s.append(ln((530, 116), (590, 116))); s.append(ln((740, 116), (865, 116), (865, 150))); s.append(tag(745, 108, "gate"))
    s.append(ln((865, 40), (865, 150), cls="w")); s.append(tag(871, 90, "source = VIN"))
    s.append(ln((865, 220), (865, 255)))
    s.append(dot(865, 237)); s.append(tag(871, 241, "VOUT 1.8 V"))
    s.append(ln((865, 237), (710, 237), (710, 280), (710, 280)))
    s.append(ln((560, 280), (520, 280), (520, 237), (865, 237)))
    s.append(ln((520, 237), (325, 237), (325, 255))); s.append(ln((325, 255), (325, 255)))
    s.append(ln((250, 280), (215, 280), (215, 132), (380, 132))); s.append(tag(222, 148, "VFB"))
    s.append(f'<rect x="372" y="50" width="170" height="30" rx="4" class="hl"/><text x="380" y="69" class="hlt">Cc 3 pF + Rz 80 k to VIN</text>')
    s.append(ln((460, 40), (460, 50))); s.append(ln((460, 80), (460, 90)))
    s.append(f'<text x="24" y="86" class="ds">Cc and Rz reference VIN, not GND.</text><text x="24" y="99" class="ds">Divider feeds VFB back to the EA.</text>')
    s.append("</svg>")
    return "".join(s)

# ---------------------------------------------------------------- figures from data
def fig_gain_map():
    loads = [1e-3, 2e-3, 5e-3, 10e-3, 15e-3, 20e-3]; ser = []
    for i, il in enumerate(loads):
        pts = sorted([(r["vin"], r["gain"]) for r in PM if r["c"] == "tt" and abs(r["il"] - il) < 1e-9])
        ser.append(dict(n=f"{il*1e3:g} mA", x=[p[0] for p in pts], y=[p[1] for p in pts], c=SER[i]))
    return chart(ser, xlog=False, ylog=True, xlim=(2.0, 3.0), ylim=(0.1, 100), xticks=[2.0, 2.2, 2.4, 2.6, 2.8, 3.0], yticks=[0.1, 1, 5, 10, 100],
                 xlabel="VIN (V), VOUT = 1.8 V", ylabel="pass gm/gds (TT 27C)", hlines=[(5, "gm/gds = 5", "ref"), (1, "gm/gds = 1", "ref2")], legend_cols=3,
                 fmt_y=lambda v: f"{v:g}")
def fig_bode(vin, il):
    sel = [b for b in FD["B"] if b["vin"] == vin and abs(b["il"] - il) < 1e-9]
    a = [b for b in sel if b["rz"] == 0][0]; b = [b for b in sel if b["rz"] > 0][0]
    mag = chart([dict(n="Rz = 0", x=a["f"], y=a["mag"], c="var(--bad)"), dict(n="Rz = 80 k", x=b["f"], y=b["mag"], c="var(--accent)")],
                w=520, h=250, xlim=(1e3, 1e8), ylim=(-60, 90), xticks=[1e3, 1e4, 1e5, 1e6, 1e7, 1e8], yticks=[-60, -30, 0, 30, 60, 90],
                xlabel="frequency (Hz)", ylabel="loop gain (dB)", hlines=[(0, "0 dB", "ref")], title=f"Loop gain, {vin} V / {il*1e3:g} mA", legend=False,
                vlines=[(a["ugf"], f"UGF {a['ugf']/1e6:.1f}M", "refv"), (b["ugf"], f"{b['ugf']/1e6:.1f}M", "refv")])
    ph = chart([dict(n="Rz = 0", x=a["f"], y=a["ph"], c="var(--bad)"), dict(n="Rz = 80 k", x=b["f"], y=b["ph"], c="var(--accent)")],
               w=520, h=250, xlim=(1e3, 1e8), ylim=(-270, 0), xticks=[1e3, 1e4, 1e5, 1e6, 1e7, 1e8], yticks=[-270, -225, -180, -135, -90, -45, 0],
               xlabel="frequency (Hz)", ylabel="loop phase (deg)", hlines=[(-180, "-180 deg", "ref")], title=f"PM: Rz=0 {a['pm']:.0f} deg, Rz=80k {b['pm']:.0f} deg", legend=False)
    leg = '<div class="legend row"><span><i style="background:var(--bad)"></i>Rz = 0</span><span><i style="background:var(--accent)"></i>Rz = 80 k</span></div>'
    return f'<div class="pair"><div>{mag}</div><div>{ph}</div></div>{leg}'
def fig_psr(ccref="vin"):
    ser = []; i = 0
    for p in FD["P"]:
        if p["ccref"] != "vin": continue
        ser.append(dict(n=f"{p['vin']} V / {p['il']*1e3:g} mA", x=p["f"], y=p["db"], c=SER[i])); i += 1
    return chart(ser, xlim=(10, 2e7), ylim=(-90, 10), xticks=[10, 100, 1e3, 1e4, 1e5, 1e6, 1e7], yticks=[-90, -75, -60, -45, -30, -15, 0],
                 xlabel="ripple frequency (Hz)", ylabel="PSR (dB)", hlines=[(-45, "target -45 dB", "target")], vlines=[(13.56e6, "13.56 MHz", "refv")], legend_cols=4)
def fig_track():
    ser = []
    for p, nm, c in ((None, None, None),):
        pass
    sel = [("vin", 2.4, 20e-3, "Cc to VIN, 2.4 V/20 mA", "var(--accent)", False), ("gnd", 2.4, 20e-3, "Cc to GND, 2.4 V/20 mA", "var(--bad)", False),
           ("vin", 5.0, 1e-3, "Cc to VIN, 5 V/1 mA", "var(--s5)", True), ("gnd", 5.0, 1e-3, "Cc to GND, 5 V/1 mA", "var(--warn)", True)]
    for ref, v, il, nm, c, d in sel:
        p = [q for q in FD["P"] if q["ccref"] == ref and q["vin"] == v and abs(q["il"] - il) < 1e-9][0]
        ser.append(dict(n=nm, x=p["f"], y=p["db"], c=c, dash=d))
    return chart(ser, xlim=(10, 2e7), ylim=(-90, 20), xticks=[10, 100, 1e3, 1e4, 1e5, 1e6, 1e7], yticks=[-90, -60, -45, -30, -15, 0, 15],
                 xlabel="ripple frequency (Hz)", ylabel="PSR (dB)", hlines=[(-45, "target -45 dB", "target")], legend_cols=2)

def psr_table():
    rows = []
    for p in FD["P"]:
        if p["ccref"] != "vin": continue
        f, db = p["f"], p["db"]
        at = lambda ft: db[min(range(len(f)), key=lambda q: abs(math.log(f[q] / ft)))]
        f45 = next((f[i] for i in range(len(f)) if db[i] > -45), None)
        worst = max(d for fr, d in zip(f, db) if fr <= 13.6e6)
        fs = ">13.56 MHz" if f45 is None else (f"{f45/1e3:.0f} kHz" if f45 < 1e6 else f"{f45/1e6:.1f} MHz")
        rows.append(f"<tr><td>{p['vin']} V / {p['il']*1e3:g} mA</td><td>{at(1e3):.0f}</td><td>{at(1e5):.0f}</td><td>{at(1e6):.0f}</td><td>{at(13.56e6):.0f}</td><td>{worst:.0f}</td><td>{fs}</td></tr>")
    return "".join(rows)

def parse_rz():
    out = {}
    for fn in ("rz.log", "rz2.log"):
        for line in open(os.path.join(ROOT, "phase3", fn)):
            m = re.match(r"Rz (\d+)k cm4n\s+([\d.]+)V/(\d+)mA .* UGF ([\d.]+)M PM (\S+) \| PSR [^|]*\| worst (-?\d+)", line)
            if m: out.setdefault(int(m.group(1)), []).append((float(m.group(2)), int(m.group(3)), float(m.group(4)), None if m.group(5) == "None" else int(m.group(5)), int(m.group(6))))
    return out
RZ = parse_rz()
def rz_table():
    zero = {0: [2, 6, 11, 16, 0, 2, 8]}
    rows = [f"<tr><td>0 (none)</td><td>-</td><td>{min(zero[0])} to {max(zero[0])} deg</td><td>2, 6, 11, 16, 0, 2, 8</td><td>about -3 to +2 dB</td></tr>"]
    for rz in sorted(RZ):
        pms = [r[3] for r in RZ[rz] if r[3] is not None]; w = [r[4] for r in RZ[rz]]
        f0 = 1 / (2 * math.pi * rz * 1e3 * 3e-12) / 1e6
        rows.append(f"<tr><td>{rz} k</td><td>{f0:.2f} MHz</td><td>{min(pms)} to {max(pms)} deg</td><td>{', '.join(str(r[3]) for r in RZ[rz])}</td><td>{min(w)} to {max(w)} dB</td></tr>")
    return "".join(rows)

def dropout_table():
    rows = []
    for il, vin in ((1e-3, 2.0), (2e-3, 2.0), (5e-3, 2.1), (10e-3, 2.2), (15e-3, 2.3), (20e-3, 2.4)):
        r = {c: [x for x in PM if x["c"] == c and abs(x["il"] - il) < 1e-9 and abs(x["vin"] - vin) < 1e-9][0] for c in ("tt", "ss")}
        lo = [x for x in PM if x["c"] == "ss" and abs(x["il"] - il) < 1e-9 and abs(x["vin"] - 2.0) < 1e-9][0]
        rows.append(f"<tr><td>{il*1e3:g} mA</td><td>{vin:.1f} V ({vin-1.8:.1f} V)</td><td>{r['tt']['gain']:.1f} / {r['ss']['gain']:.1f}</td><td>{r['ss']['K']:.2f}</td>"
                    f"<td>{lo['gain']:.2f}</td></tr>")
    return "".join(rows)

# ---------------------------------------------------------------- page
CSS = open(os.path.join(HERE, "report.css")).read()
BODY = open(os.path.join(HERE, "report_body.html")).read()
subs = {"{{GAINMAP}}": fig_gain_map(), "{{BODE_LIGHT}}": fig_bode(2.0, 1e-3), "{{BODE_HEAVY}}": fig_bode(2.4, 20e-3), "{{BODE_5V}}": fig_bode(5.0, 20e-3),
        "{{PSR}}": fig_psr(), "{{TRACK}}": fig_track(), "{{PSRTABLE}}": psr_table(), "{{RZTABLE}}": rz_table(), "{{DROPTABLE}}": dropout_table(),
        "{{SYSTEM}}": system_diagram(), "{{EASCH}}": ea_schematic()}
for k, v in subs.items(): BODY = BODY.replace(k, v)
html = ('<title>Capless LDO Error Amplifier Report</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">\n'
        f"<style>{CSS}</style>\n{BODY}")
open(os.path.join(HERE, "ea_report.html"), "w").write(html)
print("wrote", len(html), "bytes")
