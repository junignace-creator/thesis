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
