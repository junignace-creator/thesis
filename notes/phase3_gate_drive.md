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
