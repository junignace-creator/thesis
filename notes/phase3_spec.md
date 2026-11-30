# Phase 3: frozen EA / gate-drive target (v1, 2026-11-30)

Sources: thesis Table 2 (p. 69), user decisions, Phase 1-2 notes. "A" = assumption (mine, revisit), "D" = user decision, "T" = thesis.

## System context (fixed)
| item | value | basis |
|---|---|---|
| VOUT | 1.8 V | D |
| VIN | 2.0-5.0 V; VIN_min(I) = 2.0 V (1-2 mA), 2.1 (5), 2.2 (10), 2.3 (15), 2.4 V (20 mA) | D (load-dependent dropout) |
| Load | 1-20 mA (resistive in sims so far) | T |
| Pass device | pfet_g5v0d10v5, W = 2020 um (10 um x 202), L = 0.5 um, no charge pump | T, Phase 1 |
| PSR target | >= 45 dB, 10 Hz-13.56 MHz, all loads on/above the dropout curve | T (conditions: A) |
| PM target | >= 45 deg over 1-20 mA (design target >= 60 deg) | T (60 deg: A) |
| Total Iq | ~400 uA accepted (user, 2026-11-30): buffer ~200 uA, EA core ~20-30 uA, c-multiplier ~160 uA, divider 9 uA | D (split: A) |
| Gate buffer | complementary: PMOS follower -> NMOS follower in deep n-well, ~100 + 100 uA (|1-k| ~3.5% @13.56 MHz) | gate-drive bench |
| VREF | 0.9 V, divider ratio 0.5 (100k + 100k) | A, open: user to confirm or allow 1.2 V |
| Devices | 5 V (g5v0d10v5); native/LVT and deep-n-well isolated NMOS allowed if they help | A |

## Pass-gate facts the EA must live with (TT/SS/FF, Phase 2 data)
- Gate DC: VIN - 0.86 V ... VIN - 1.43 V. On the dropout curve the gate sits at 0.92-1.01 V absolute; at VIN 5 V, 3.60-4.14 V.
- Gate capacitance Cgg: 1.2-2.2 pF (1.7 pF at 2.4 V/20 mA).

## EA + gate-drive requirements
| # | parameter | target | why |
|---|---|---|---|
| G1 | Gate drive output range | VIN-1.45 V ... VIN-0.85 V at every VIN 2.0-5.0 V | gate DC above, + small margin |
| G2 | Supply tracking at the pass gate, k = vgate/vin | |k| >= 0.97, |1-k| <= ~5% at 13.56 MHz (tracking bandwidth >= ~200 MHz) | tracking test: 0.97/200 MHz -> -31 dB; 10 MHz bw loses ~15 dB |
| G3 | Gate pole | >= 50 MHz into 2.2 pF -> buffer Rout <= ~1.4 kohm (gm >= 0.7 mS) | loop UGF up to ~17 MHz (config B) |
| E1 | Low-frequency loop gain from EA | A0 >= 66 dB (design 70 dB) | -45 dB at 1 kHz at 2.4 V/20 mA, SS 85 C |
| E2 | Compensation | two-path / pole-zero: slow path UGB ~3 MHz + fast flat path ~20 dB to >= 50 MHz | config B: PM 85-90 deg |
| E3 | Input common mode | VREF (0.9 V provisional), works at VIN = 2.0 V | |
| E4 | Offset (3 sigma, input-referred) | <= 9 mV (VOUT +-1%) | A |
| E5 | Corners | TT/SS/FF/SF/FS, 0/27/85 C | |
| E6 | Current | EA core + buffer <= ~120 uA | budget split A |

## Expected system result if met (behavioral, TT)
Config B + tracking: PSR worst -32 dB in band, >= 45 dB up to ~74 kHz on the dropout curve, to 1.8 MHz-13.56 MHz at 5 V. The remaining
gap (gds path, low VIN/high load) is outside the EA's control and is parked (CFFRC/lower-gds options).

## Not frozen / open
VREF value; PSR conditions exactly on vs. above the dropout curve; ripple amplitude; load model (current-source load, load capacitance).
