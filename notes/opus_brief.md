# Brief for a second opinion: how to raise PSR (read notes/phase0.md, phase1.md, phase2.md first)

Project: MSEE thesis, capless LDO for WPT implants, SKY130, PMOS pass, no charge pump (thesis Table 2 p.69).
Targets: PSR >= 45 dB up to 13.56 MHz, PM >= 45 deg over 1-20 mA. VOUT 1.8 V, VIN 2.0-5.0 V, load-dependent dropout
(0.2 V <=2 mA ... 0.6 V at 20 mA, i.e. VIN_min 2.0/2.1/2.2/2.4 V at 1/5/10/20 mA). Pass: pfet_g5v0d10v5 W=2020 um L=0.5.
Iq budget: up to ~300 uA (user: not a hard limit).

## What we found (behavioral EA, ideal parts; all in phase2/)
- PMOS ripple enters through gm of the pass device: PSR ~ (gm+gds)*Zo/(1+T). Below crossover PSR ~ 1/(A(f)*beta), set by EA gain
  at that frequency; above crossover PSR ~ (gm+gds)*Zc. Shunt capacitance cancels out of the loop below crossover.
- EA with PM >= 45 deg everywhere: 45 dB PSR only up to ~8-9 kHz (UGB 3 MHz, PZ comp). Not 100 kHz.
- Output cap: -45 dB at 13.56 MHz alone needs ~170 nF (Zc <= 0.07 ohm); 4 nF c-multiplier gives ~-13 dB there. ESR is not the limit.
- Two-path EA (slow 66 dB + fast flat 10-20 dB to 50 MHz) + 2-4 nF c-multiplier: PM 44-85 deg, but PSR 100 kHz -23 dB, 1 MHz -4..-14 dB,
  13.56 MHz -6..-16 dB.
- Paper studied: Zarate-Roldan 2016 (notes/zarate-roldan2016.txt) gets -39 dB to 20 MHz with NMOS pass + charge pump (supply path 1/(gm*rds)),
  4 nF c-multiplier, low-DC-gain wideband EA, ~270 uA. Not directly transferable to PMOS.
- CFFRC / gate tracking NOT modeled yet. Thesis p.72: -32.7 dB at 13.56 MHz open loop (one bias point). Needs ~0.56% gain match and ~0.3 deg
  phase match at 13.56 MHz for 45 dB; gds path needs cancelling gain ~1+gds/gm.

## Question
Given the above, what are the best ways to raise PSR across 10 kHz - 13.56 MHz with a PMOS pass device and ~300 uA? Consider:
gate-tracking/feedforward at the gate, replica-based cancellation, cascoded or cascaded pass stages, two-pass-device schemes,
loop-gain-boost in mid-band, NMOS or hybrid pass options and their thesis implications, and what to simulate first.
Point out errors in the reasoning above if you see any (e.g. the model is ideal; thesis Fig. 9-12 were not viewable).
