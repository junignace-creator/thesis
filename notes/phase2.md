# Phase 2: loop model, EA requirements

Setup: phase2/loop.py (real pfet_g5v0d10v5 pass, W=2020 um L=0.5, sized for 20 mA at VIN_min 2.0 V worst PVT),
behavioral EA = gm stage (A0, UGB) + buffer (Rb=1/(15*Ib)), ideal Ceff at VOUT, VOUT 1.8 V, VREF 0.9 V (beta 0.5),
100k/100k divider. Results: results_s1.md (VIN x load), results_s2.md (corners), results_s3.md (single-knob sweeps),
results_search.md (joint UGB x Ceff x Ib, A0 66 dB, TT27).
Decisions (user): VIN 2.0-5.0 V, dropout 200 mV at VIN_min.

## Assumptions (mine, not thesis)
Ceff ideal (stand-in for C-multiplier, value unknown); EA has no PSR of its own and a single pole; TT27 for the search;
VREF 0.9 V; gate floor 0.2 V. Thesis +13 dB gate-fixed PSR (Fig 11) not checked (figure not viewable).

## Hand model (verified in ngspice within ~0.5 dB)
T0 = A0*beta*gm/(gds+GL),  PSR_lf = 20log[(gm+gds)/(gds+GL)] - 20log(1+T0).
VIN 2 V/20 mA: gm 30 mS, gds 80 mS (triode, gm/gds 0.38), GL 11 mS -> T0 = 0.167*A0 (44 dB at A0 60 dB).
VIN 5 V/1 mA: gm 15 mS, gds 0.28 mS -> T0 79 dB at A0 60 dB.

## Findings
1. A0 sets only low-frequency PSR (1 dB per dB) and does not change UGF or PM (S3, fixed numerics).
   For -45 dB at 1 kHz: A0 >= ~63.5 dB (TT) / ~66 dB (SS 85C) at VIN 2 V, 20 mA; ~51 dB at VIN 5 V.
2. PM is set by pole placement. EA gm-stage and output node act as two integrators at crossover; the buffer's gate
   pole (1/(2 pi Rb Cgg), Cgg 1.2-2.2 pF) adds more. Worst case is light load, high VIN (5 V/1 mA), then 2 V/1 mA.
3. Joint search (PM >= 45 deg at all 5 points, TT): only UGB 0.1 MHz (Ceff 10/30/100 pF) or 0.3 MHz (Ceff 10 pF)
   WITH buffer Ib = 10 uA pass. At Ib 2.5 uA best is 43 deg (0.1 MHz, 10 pF). UGB >= 1 MHz never passes.
   Ceff matters little (10 pF vs 100 pF: ~15-20 deg); Ib and UGB dominate.
4. Consequence for the thesis band split: the EA with PM >= 45 deg everywhere has loop gain ~UGB/f.
   45 dB PSR holds only below ~UGB/A_req: ~80 Hz at VIN 2 V/20 mA, ~270 Hz at VIN 5 V (UGB 0.1 MHz).
   The thesis assumption that the EA covers < 100 kHz does not hold; the C-multiplier would have to
   cover ~0.1-1 kHz upward, which is a very large ask. Needs advisor discussion or a different
   compensation (pole-zero / adaptive / two-stage) to get more loop bandwidth at light load.
5. 13.56 MHz PSR (-1 to -6 dB in all EA settings) is set by the pass source path (gm+gds ~0.11 S at 20 mA);
   only the gate-coupling/CFFRC path can reach 45 dB. A stiff buffer (high Ib) worsens it (+19 dB at 40 uA).
6. 1 mA / 5 V PM falls sharply with Ceff-independent buffer pole: buffer current vs HF PSR is a direct trade.

## EA requirements (first pass; optimistic since EA is single-pole in the model)
- A0 >= ~66 dB (worst corner, VIN 2 V/20 mA); ~52 dB suffices at VIN 5 V.
- UGB (gm-stage, before buffer): ~0.1-0.3 MHz at Ib 10 uA; loop UGF is then a few hundred kHz.
- Buffer: Ib ~10 uA (gm ~150 uS) into 1.2-2.2 pF, or an adaptive buffer (more current at light load / high VIN).
- Output swing: gate 0.2-0.35 V (VIN 2 V, 20 mA) up to ~3.7-4.1 V (VIN 5 V); tracks VIN - ~1.3 V.
- Quiescent: EA ~6-8 uA + buffer ~10 uA + divider (200k -> 9 uA at 1.8 V) is already ~25-27 uA; old 20 uA budget is unconfirmed
  and likely too tight with a 100k+100k divider.
## Not done
SS/FF corners for the search; PSR second pass on passing combos; real EA instead of behavioral; C-multiplier and CFFRC.

## Addendum: pass-device map and load-dependent dropout (phase2/pass_map.py, results_passmap.md)
Pass W=2020 um L=0.5 (sized for 20 mA at VIN 2.0 V worst PVT). gm/gds >= 5 (SS 85C, worst) needs dropout:
<=2 mA 0.2 V; 5 mA 0.3 V; 10 mA 0.4 V; 15 mA 0.5 V; 20 mA 0.6 V  ~ Vdo(I) = 0.2 V + 0.02 V/mA * I.
gm/gds >= 10 needs ~0.1-0.2 V more. At 0.2 V dropout: 20 mA gm/gds 0.4 (TT) / 0.3 (SS) -> triode.
Along the gm/gds=5 curve K=beta*gm/(gds+GL) spans ~1.5 (20 mA) to ~4.3 (1 mA) at VIN_min, plus up to ~9 at 5 V/1 mA:
spread ~15 dB instead of ~35 dB. Proposed spec change (needs user/advisor OK): load-dependent dropout instead of 200 mV at all loads.
Limits: TT27 and SS85 only; W fixed; gain criterion is mine. phase2/search3 (high-GBW pole-zero) stopped at 120/128 runs.

## Addendum 2: re-evaluation on the load-dependent dropout spec (phase2/redo_spec.py, results_redo_spec.md)
Spec adopted (user, from SS85 gm/gds>=5): VIN_min = 2.0 V (1-2 mA), 2.1 V (5 mA), 2.2 V (10 mA), 2.3 V (15 mA), 2.4 V (20 mA); VIN_max 5 V.
Behavioral EA, A0 66 dB, Ceff 30 pF; SS85 and TT at the 4 VIN_min points, TT at 5 V (1/5/20 mA).
| EA | PM range | loop UGF | f where PSR rises above -45 dB | PSR 100 kHz | PSR 13.56 MHz |
| E1 plain UGB 0.1M, Ib 10u | 63-89 deg | 0.15-0.8 MHz | 0.25-0.29 kHz | +6 dB | +4..+9 dB |
| E2 PZ UGB 0.3M Amid -10, Ib 2.5u | 75-100 deg | 0.5-1.7 MHz | 0.74-0.86 kHz | -3 dB | -3..0 dB |
| E3 PZ UGB 3M Amid 0, Ib 10u | 55-102 deg | 7.5-17 MHz | 7.4-8.6 kHz | -22 dB | +2..+7 dB |
Findings: loop UGF now varies ~3x across load at VIN_min (was ~40x), so PM is fine for all three.
EA coverage of 45 dB PSR scales with UGB: ~0.3 kHz, ~0.8 kHz, ~8 kHz. Reaching 100 kHz needs UGB ~40 MHz (not shown feasible).
E3 needs a loop UGF of 8-17 MHz, i.e. a real EA with >30-50 MHz mid-band bandwidth and a 10 uA buffer: optimistic for 20 uA.
A stiffer buffer (10 uA) raises 13.56 MHz PSR by ~5-8 dB (gate no longer follows VIN ripple): CFFRC then needs ~50 dB, not ~45 dB.
Revised EA requirements: A0 >= 66 dB; PZ-type compensation (zero near crossover, Amid ~0 dB); UGB 1-3 MHz; buffer 2.5-10 uA;
gate swing 0.2-4.1 V; this still leaves the C-multiplier covering ~1-10 kHz up to ~MHz, and CFFRC from MHz to 13.56 MHz.
Not run: real EA, C-multiplier, CFFRC, other corners for E2/E3; search3 stopped at 30/32 combos (partial).

## Addendum 3: ideal output capacitor sweep with E3 (phase2/ceff_target.py, results_ceff_target.md)
E3 (PZ UGB 3M, Amid 0, Ib 10u, A0 66), TT27, cases 2.4 V/20 mA, 2.0 V/1 mA, 5.0 V/20 mA.
- PM: fine for Ceff <= 300 pF (44-98 deg; 44 deg at 2.0 V/1 mA, 300 pF); breaks at >= 3 nF (6-46 deg).
- PSR at 13.56 MHz (20 mA, 2.4 V): +3 dB (30 pF), +2 (300 pF), -14 (3 nF), -35 (30 nF), -55 (300 nF) -> needs ~100 nF alone for -45 dB.
- PSR at 100 kHz stays ~-22 dB for every Ceff up to 300 nF; at 1 MHz: needs > 300 nF for -27 dB.
- f(PSR<-45 dB) does not move with Ceff (stays 7.4-8.6 kHz): mid-band 8 kHz-10 MHz is not helped by a shunt capacitor.
Conclusion (model-limited, CFFRC/gate tracking not modeled): a shunt C-multiplier cannot supply the 45 dB mid-band rejection at 20 mA
(needs ~0.1-1 uF); a realistic effective Ceff target for stabilization is 30-300 pF. Mid/high band must come from gate tracking / CFFRC.

## Decision log
- Working Iq budget: ~40 uA total (user: current is not a hard limit; efficiency at 1 mA load is the real cost). Target EA: UGB ~3 MHz, PZ comp, buffer 10-25 uA.
- Dropout: load-dependent (user decision), see addendum above.

## Addendum 4: re-run with output capacitor (phase2/redo2.py, results_redo2.md, redo2.json)
Load-dependent dropout points (SS85/TT) + TT at 5 V; A0 66 dB; PZ UGB 3 MHz Amid 0 dB.
| EA | Ceff | PM range | worst PM at | loop UGF | f(PSR<-45) | PSR 100k | PSR 13.56M |
| E3 Ib 10u | 30 pF | 55-102 | TT 5V/1mA | 7.6-17 MHz | 7.4-8.6 kHz | -22..-23 | +2..+7 |
| E3 Ib 10u | 100 pF | 48-96 | TT 5V/1mA | 6.6-13 | same | same | +1..+7 |
| E3 Ib 10u | 300 pF | 40-84 | TT 5V/1mA | 3.5-9 | same | same | -9..+4 |
| E3b Ib 25u | 30 pF | 56-110 | TT 5V/1mA | 16-34 | same | same | +3..+7 |
| E3b Ib 25u | 100 pF | 59-102 | TT 5V/5mA | 8-24 | same | same | +3..+6 |
| E3b Ib 25u | 300 pF | 51-94 | TT 5V/1mA | 4-14 | same | same | -6..+5 |
Findings: Ceff changes PM (E3 falls to 40 deg at 300 pF; E3b keeps >= 51 deg) but does not move the 8 kHz PSR coverage or 100 kHz PSR;
13.56 MHz PSR improves only ~10 dB at 300 pF. Working point: E3b + Ceff ~100 pF (PM >= 59 deg). Loop UGF of 8-24 MHz still needs a
real EA with >50 MHz mid-band bandwidth (unproven). Model remains ideal EA/buffer/Ceff; CFFRC and gate tracking not modeled.
- Budget update (user): total Iq up to ~300 uA is acceptable for now (no hard limit). Reference: Zarate-Roldan 2016 uses ~270 uA (derived from 97.4% at 10 mA).

## Addendum 5: Zarate-Roldan 2016 structure on a PMOS pass device (phase2/sweep_cm.py, results_sweep_cm.md, sweep_cm.json)
Paper (notes/zarate-roldan2016.txt): NMOS pass + charge pump, c-multiplier ~4 nF (40 pF x MF 100, ESR 1.2 ohm, ESL 0.8 nH, SRF ~37 MHz),
EA with deliberately low DC gain, UGF 20 MHz PM 106 deg, PSR -39 dB to 20 MHz measured (not 45), Iq ~270 uA (derived), needs C1 >= ~200 pF.
Model: slow path (A0 66 dB, UGB 3 MHz) + fast flat path Af (pole 50 MHz) + Ceq/ESR/ESL + C1; PMOS 5 V pass, TT27.
Results (16 combos x 4 load/VIN points): PM 44-85 deg (Ceq 4 nF, Af 20 dB, Ib 100 uA: 85 deg), loop UGF 1-29 MHz, stable with C1=0 (real c-mult parasitics not modeled).
PSR did NOT improve: f(PSR<-45 dB) stays ~9 kHz; worst-case PSR 100 kHz -23 dB; 1 MHz -4 (Af 10) / -14 dB (Af 20); 13.56 MHz -6..-16 dB.
ESR test (4 nF, ESR 1.2 -> 0.01 ohm): PSR unchanged, so ESR is NOT the floor; Zc(13.56 MHz, 4 nF) = 2.9 ohm and PSR ~ (gm+gds)*Zc = 0.08 S * 2.9 ohm = -13 dB.
Needed for -45 dB at 13.56 MHz, 20 mA PMOS: Zc <= ~0.07 ohm -> Ceq >= ~170 nF (MF ~ 4000 from 40 pF): not practical.
Why the paper works and we don't: NMOS follower pass makes the supply path 1/(gm*rds), not gm; PMOS ripple enters through gm (~0 dB), so only
gate tracking / CFFRC cancellation (or an NMOS pass + charge pump, excluded by thesis Table 2) can reach 45 dB.
