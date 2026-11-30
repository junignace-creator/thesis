# Restart prompt: capless LDO error amplifier redesign

Paste this into a new session together with the thesis PDF (Tabor_TW1.pdf).

---

I am doing an MSEE thesis: "On-Chip Capacitor-Less LDO for WPT-Powered Implantable Biosensors" (SKY130, xschem + ngspice).
I attached my thesis proposal. Read it first, then help me redesign the **error amplifier (EA)** from the start, as a
**plan-first, brainstorm-with-me** collaboration. Do not reuse earlier numbers without checking them.

## Repo and tools
- GitHub: `junignace-creator/thesis` (private, branch `main`). Read `README.md` and `error_amplifier_spec.md` section 9 for the previous design.
- The previous EA (folded cascode + class-A follower buffer, 5 V devices, ~18 uA) is a starting reference only. Its assumptions were never confirmed.
- ngspice, xschem and the SKY130 PDK are on my laptop (Ubuntu/WSL, PDK at `~/.ciel`, `PDK_ROOT` env var). The cloud session may not have them.
  Check with `which ngspice`. If missing: either I share the repo folder via Remote Control, or you write ngspice decks, push them, and I run them and push results back. Ask before installing anything.

## What the thesis fixes (verify against the PDF)
- Table 2 (p. 69): PSR >= 45 dB at all frequencies up to 13.56 MHz; phase margin >= 45 deg over 1-20 mA; PMOS pass device, no charge pump; SKY130.
- Three-band strategy (pp. 65-66): EA loop covers < 100 kHz; C-multiplier covers mid band and sets/stabilizes the output pole (p. 67); current-mode CFFRC with a split pass transistor (Mmain + Mffrc) covers up to 13.56 MHz.
- Block plan (p. 70): characterize the EA for DC gain, UGB, output impedance and phase in the low-frequency PSR region.
- The thesis does NOT give VIN range, VOUT, VREF or numeric EA targets. Its literature review says nothing about EA topology or 5 V vs 1.8 V devices.
- Fig. 10 (p. 70) CFFRC bench appears to use a 1.8 V supply and `pfet_01v8`. Open-loop PSR without CFFRC is about +13 dB at low frequency (Fig. 11) and about -13.6 dB at 13.56 MHz; with CFFRC about -32.7 dB. Check.

## Decisions so far
- VOUT = 1.8 V is required (my decision).
- The rectifier output range is unknown, so VIN is unknown. I lean toward 5 V devices to be safe, but want the trade-off checked: heat in tissue (about 64 mW at VIN = 5 V, 20 mA, thesis pp. 35-36, 44), pass-device size and gate capacitance, headroom, speed.
- Earlier, unconfirmed assumptions to re-examine: VREF (0.9 V and 1.2 V both appear in the spec; with VOUT = 1.8 V the divider ratio is 0.5 or 0.67), EA targets (60 dB, 5 MHz, <= 20 uA), 100 mV dropout, EA PSR to 100 kHz.
- The earlier 5 V EA runs used a 1.3 pF load, which matches the 1.8 V pass device (about 1.2 pF). A 3000 um, L = 0.5 um 5 V pass device likely loads the EA with several pF (unverified). Re-check.
- A quick Python loop model was tried and discarded (wrong phase math, unrealistic EA bandwidth). Do the loop analysis in ngspice with real devices, plus hand derivation.

## Plan (do in this order, confirm with me between phases)
**Phase 0. Setup check.** Clone the repo, confirm the tools, reproduce the old baseline (A0 near 66 dB at VIN = 3.3 V, TT) to prove the flow works.

**Phase 1. Characterize the transistors first.** For `nfet/pfet_01v8`, `nfet/pfet_g5v0d10v5` (and LVT variants if useful), at TT/SS/FF/FS/SF and 0/27/85 C:
- Vth, gm/Id, gm/gds (intrinsic gain), fT, Cgs, Cgd, Cdb versus L, Vov and Vds.
- Current density (uA/um) at the bias points we need (1 uA to 20 mA).
- Pass PMOS sizing for 20 mA at the chosen dropout: W, gate capacitance (1/5/20 mA), gm and gds versus load, intrinsic gain at low headroom, and the gate-voltage range the EA must produce.
- Output a short table and a decision on 5 V vs 1.8 V vs mixed, stated with the open VIN-range question.

**Phase 2. Loop model.** Derive by hand, then verify in ngspice:
- VIN-to-VOUT: vout/vin = Zo(gm+gds)/(1+T), T = Zo * gm * A(s) * beta, Zo = RL || ro || 1/(s*Ceff). Open-loop gate-fixed gain is about +13 dB (matches thesis Fig. 11), so -45 dB needs loop gain of about 58 dB at that frequency.
- Gate pole = gm_buf / (2 pi Cg): the non-dominant pole set by the EA output impedance and the pass-device gate capacitance, paid for with quiescent current.
- Which pole is dominant (EA output vs. C-multiplier output) given the thesis architecture.
- Sweep 1-20 mA. Answer: what do higher EA gain and higher UGB buy (PSR at low and mid frequency, regulation) and cost (phase margin at light load, current, gate pole)?
- Derive real EA requirements: A0, UGB, output impedance, output swing, quiescent current.

**Phase 3. EA topology and design.** Compare folded cascode + buffer, single-stage cascode + follower, two-stage, and adaptive biasing (see thesis pp. 58-61). Design the winner with a real bias circuit, then PVT, offset, EA PSR.

**Phase 4+.** Close the loop with the pass device, add the C-multiplier and CFFRC, verify PSR to 13.56 MHz and PM over 1-20 mA, then the xschem schematic.

## How to work with me
- Brainstorm and give a recommendation at each phase; do not just execute.
- Cite the thesis page for every thesis claim and mark anything assumed.
- Save scripts, results tables and notes in the repo, and commit and push to a branch named `redesign`.
