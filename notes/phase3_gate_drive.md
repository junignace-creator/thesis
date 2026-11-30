# Phase 3, step 2: gate-drive bench (phase3/gate_drive.py, results_gate_drive.md, gate_drive.json)

Bench: real pass PMOS (W 2020, L 0.5), VOUT held at 1.8 V by an ideal source, ideal Type-A core (VIN - voff, perfect tracking)
drives a candidate buffer into the gate; voff solved for the target load current. TT27. Bias currents are IDEAL sources.
Spec (phase3_spec.md): gate tracking |1-k| <= ~5% at 13.56 MHz; core output must stay inside its own swing (assume >= ~0.2-0.3 V from VIN/ground).

| buffer | |1-k| @13.56 MHz (100 uA) | low-f k | core level needed | verdict |
|---|---|---|---|---|
| direct, 1.4 kohm | 4.9-5.5% | 1.000 | = gate (VIN-0.95..1.42) | reference only |
| NMOS follower, body=source (deep n-well) | 2.6-2.9% (4.4-4.9% at 50 uA) | 1.000 | VIN-0.06 .. VIN-0.59 | best tracking, but core must sit 0.06-0.14 V below VIN at 1 mA: swing infeasible |
| NMOS follower, body=ground | 13.5% | 0.865 | | fails (body effect); infeasible at 3 of 4 points |
| native NMOS (nvt, L 1 um), body=ground | 11-13% | 0.87-0.89 | VIN-0.12..1.04 | fails (body effect) |
| PMOS follower | 4-6% (5 V only) | 0.98 | VIN-2.0..2.4 | infeasible at low VIN (core below ground) |
| complementary: PMOS follower -> NMOS follower (DNW), Ib split 50/50 | 4.7-5.3% (100 uA), 3.3-3.7% (200 uA), 2.9-3.3% (300 uA) | 0.975-0.982 | VIN-1.1 .. VIN-1.64 (0.73-0.77 V at low VIN) | recommended |

Findings:
- Only the complementary buffer meets both tracking and swing at all four points. Low-f tracking floor ~0.977-0.98 (cost ~1-2 dB per tracking test).
- 13.56 MHz error is set mostly by buffer output resistance against the gate's Cgd to VOUT: needs ~100-200 uA for 5% -> 3.5%.
- Budget conflict: 200 uA buffer + EA core ~20 uA + c-multiplier ~160 uA + divider 9 uA ~ 390 uA > 300 uA target. 100 uA buffer (~5%) fits.
- Body effect rules out substrate-body NMOS followers (incl. native): the follower must be in an isolated p-well (deep n-well).
Unverified: real (non-ideal) bias current sources and their VIN coupling; deep n-well availability/rules for nfet_g5v0d10v5; corners; Rout check of the core.

# Phase 3, step 3: EA core tracking bench (phase3/ea_core.py, ea_core.json)
Old NMOS-input folded cascode (wide-swing NMOS mirror, real cascode bias, ideal 1 uA refs), VREF 1.2 V (user OK), Cc = 3 pF at the high-Z
node, complementary buffer 100+100 uA (ideal sources), real pass gate, VOUT held 1.8 V, gate DC forced to the operating level. TT27.
| point | A0 | f-3dB | UGB (to gate) | 1-k at gate, Cc->gnd: 100k / 13.56M | Cc->VIN: 1k / 100k / 1M / 13.56M |
| 2.0 V/1 mA | 65.5 dB | 1.4 kHz | 2.5 MHz | 97% / 96% | 79% / 3.5% / 3.3% / 4.2% |
| 2.4 V/20 mA | 66.5 dB | 1.3 kHz | 2.5 MHz | 97% / 96% | 76% / 3.5% / 3.3% / 4.1% |
| 5.0 V/1 mA | 60.7 dB | 2.5 kHz | 2.5 MHz | 97% / 96% | 79% / 3.6% / 2.9% / 3.8% |
| 5.0 V/20 mA | 64.8 dB | 1.6 kHz | 2.5 MHz | 97% / 96% | 74% / 3.1% / 2.8% / 3.6% |
Iq (core + buffer) 213 uA. Core output (eo) 0.74 V at low VIN, VIN-1.1..1.5 at 5 V: inside the folded cascode swing.
Findings:
- A Type-A topology is not required: referencing the compensation cap to VIN makes the high-Z node (and the gate) track VIN
  above the EA pole (~1-3 kHz), 1-k ~3-4% from 100 kHz to 13.56 MHz, meeting G2 (<= 5%). Below the pole the 60-66 dB loop gain covers PSR.
- With Cc to ground the gate does not track at all (1-k ~96-97%): the old EA's grounded caps would have thrown away the ~20 dB.
- A0 60.7 dB at 5 V (old known issue) is below 66 dB but above the ~52 dB needed at 5 V. UGB 2.5 MHz ~ target 3 MHz.
Not yet: two-path fast path, real reference currents, corners, closed loop with real core.

# Phase 3, step 4: closed loop with the real core (phase3/loop_real.py; rz.log, rz2.log, loop_real_rz*.json)
Real folded cascode (inputs swapped for correct polarity: vfb on M1), Cc 3 pF + series Rz to VIN, complementary buffer 100+100 uA (ideal
sources), real pass, VREF 1.2 V, divider 100k/200k, resistive load, TT27. First run had wrong polarity (VOUT collapsed to 0): discarded.
4 nF c-multiplier model (ESR 1.2 ohm, ESL 0.8 nH, C1 200 pF):
| Rz | PM range | loop UGF | worst in-band PSR | 1 MHz | 13.56 MHz |
| 0 | 0-16 deg | 1.0-2.4 MHz | -3..+2 dB | | |
| 30k | 32-68 | 1.0-3.5 | -18..-28 | -21..-32 | -29..-50 |
| 50k | 48-79 | 1.2-5.2 | -22..-32 | -24..-34 | -28..-48 |
| 80k | 65-79 | 1.5-7.9 | -25..-36 | -26..-37 | -26..-45 |
| 120k | 63-76 | 2.1-11.2 | -25..-39 | -29..-40 | -24..-42 |
All Rz: 1 kHz -58..-62 dB; 45 dB holds to 71-282 kHz (matches behavioral tracking test).
100 pF output cap: 13.56 MHz stays -7..-19 dB and several points lose a defined crossover -> dropped; 4 nF c-multiplier is the choice.
Choice: Rz = 80 kohm (zero ~0.66 MHz): PM 65-79 deg at all 7 points (meets the 60 deg design target), worst in-band -25 dB at 2.2-2.4 V heavy load.
Gap to 45 dB: ~20 dB at heavy load / low VIN between ~200 kHz and 13.56 MHz (gds path + loop rolloff), ~9 dB at 5 V/1 mA.
Behavioral reference (two-path + tracking + 4 nF) was -32 dB worst; the real single-path core is ~7 dB short of that.
Still ideal: 1 uA references, buffer bias sources, Rz/Cc, VREF, c-multiplier. TT only.

# Phase 3, step 5: fast path (phase3/loop_real.py; fast.log = ideal, fastreal.log = transistor)
Ideal fast path (high-passed VCCS into eo, HP 100 kHz), Rz 80k, 4 nF c-mult, TT:
| gf | PM | UGF | 45 dB to | 1 MHz | 13.56 MHz | worst in-band |
| 0 | 65-79 | 1.5-8 MHz | 71-282 kHz | -26..-37 | -26..-45 | -25..-36 |
| 0.3 mS | 78-85 | 8-37 MHz | 0.9-2.5 MHz | -44..-52 | -29..-34 | -30..-34 |
| 1 mS | 52-89 | 21-89 MHz | 2.0 MHz | ~-51 | ~-27 | ~-28 |
| 3 mS | crossover > 100 MHz at 5 of 7 points | | 1.8 MHz | ~-50 | ~-27 | ~-28 |
-> 0.3 mS is the useful amount: 45 dB band x10, worst in-band now at 13.56 MHz (gds path), ~11-15 dB short.
Transistor attempt 1 (second NMOS pair, gates AC-coupled 0.2 pF/50 Mohm, drains into fold nodes f1/f2, top PMOS current raised; tail 20/30/60 uA ideal):
WORSE: T0 dropped 81 -> 58-75 dB, 1 kHz PSR -62 -> -31..-35 dB, a flat ~-24 dB supply path from 10 kHz to 1 MHz appeared, VOUT offset up to +17 mV,
PM 11-63 deg (20/30 uA); 60 uA case broken (UGF 10-40 kHz). Likely causes: extra short-channel drain conductance and higher current at the fold
nodes cut the core gain; the source of the flat supply path is not identified. Approach rejected as-is.
Idea for attempt 2: no separate pair; scale the main core ~4.5x in current (gm1 ~0.385 mS) with Cc x4.5 (~13.5 pF to VIN) and Rz 80k:
same slow-path UGB, mid-band gain gm1*Rz ~30 dB, eo parasitic pole pushed up -> should mimic the ideal 0.3 mS fast path.

# Phase 3, step 6: scaled core instead of a fast pair (phase3/scaled.log, loop_scaled.json)
Whole signal path scaled (same current density), Cc scaled to keep slow UGB, 4 nF c-mult, TT.
| sc / Cc / Rz | PM range | UGF | 45 dB to | 1 MHz | 13.56 MHz | worst in-band |
| 1 / 3 pF / 80k (baseline) | 65-79 | 1.5-8 MHz | 71-282 kHz | -26..-37 | -26..-45 | -25..-36 |
| 3 / 9 pF / 80k | -2..73 | 3.6-17 MHz | 79-794 kHz | -36..-44 | -5..-31 | -12..-31 |
| 4.5 / 13.5 pF / 50k | 0..74 | 3.2-15 MHz | 79-501 kHz | -35..-39 | +6..-29 | -2..-26 |
| 4.5 / 13.5 pF / 80k | 17..61, 4 points no clean crossover | | 89-501 kHz | -37..-39 | 0..-25 | +12..-19 |
| 4.5 / 13.5 pF / 120k | 33..35, 5 points no clean crossover | | 100-501 kHz | -39 | -6..-23 | -3..-11 |
Result: scaling helps 1 MHz (~+8 dB) but the loop crossover at heavy load moves to 10-17 MHz, into poles the ideal fast path did not have
(EA internal poles: NMOS mirror node n1, fold nodes, larger device caps at eo; buffer; c-mult ESL), and PM collapses at 5 V/20 mA and 2.4 V/20 mA.
Rejected. Baseline stays sc 1 / Cc 3 pF to VIN / Rz 80k. A fast path only pays off if the EA's own non-dominant poles are pushed above ~50 MHz.

# Phase 3, step 7: EA internal poles (phase3/ea_poles.py, ea_poles.json), TT, 2.4 V/20 mA and 5 V/20 mA
Node self-poles (1 A AC injected into the node), baseline core (sc 1, Cc 3 pF + Rz 80k to VIN):
  tail 224 MHz | f1 (fold, mirror side) ~100 MHz | n1 (mirror) ~71 MHz | g (gate, buffer out, 725 ohm) ~89 MHz | x1 (PMOS follower out) > 1 GHz
  f2, m2, eo: dominated by the Rz-Cc branch (low-frequency corner ~2 kHz = the EA pole); |Z(eo)| at 10 MHz ~ 78 kohm ~ Rz.
Open-loop vp -> eo vs the ideal gm*(Rz + 1/sCc) shape: excess phase -3 deg @1 MHz, -9 @3 MHz, -27 @10 MHz, -81 @30 MHz (-3 dB @30 MHz);
to the gate: -4 / -11 / -34 / -101 deg (buffer adds ~7 deg at 10 MHz). Same at 2.4 V and 5 V.
Interpretation: the main excess phase is the eo node's own pole, Rz x Cp(eo) with Cp ~0.1 pF -> ~20 MHz (Cp = M7/M9 drain caps + buffer PMOS gate),
then mirror n1 (~71 MHz), gate/buffer (~89 MHz), fold node f1 (~100 MHz). In the 4.5x core all device caps grow (f1 corner collapses to ~2 MHz),
which explains its PM collapse.
Levers: shrink Cp(eo) (narrower M7/M9 cascodes, smaller buffer PMOS input device), keep Rz moderate; then a modest fast path could work.
