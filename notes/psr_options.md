# How to raise PSR with a PMOS pass device: review and options (Opus 5.5 second opinion)

All numbers are estimates from the Phase 2 data (TT/SS, W=2020 um, L=0.5); none of the options below is simulated yet.

## 1. The main flaw in the Phase 2 model
The behavioral EA and buffer are referenced to ground (Voff and Eb have no VIN term), so the pass gate is AC-grounded.
For a PMOS pass that is the WORST case, not the ideal one: the full supply ripple appears as Vsg ripple and enters through gm.
A real "Type-A" EA (output referenced to VIN, e.g. NMOS input pair with PMOS mirror load) plus a VIN-referenced buffer makes the
gate follow VIN, so the gm term cancels and only the gds term remains:
  ground-referenced gate:  PSR ~ (gm+gds)*Zo / (1+T)
  gate tracks VIN (k=1):   PSR ~ gds*Zo / (1+T)        improvement = 1 + gm/gds
On the load-dependent dropout curve gm/gds >= 5 (SS) .. 8 (TT) at 20 mA, ~15-54 elsewhere: +16 to +35 dB.
So "EA has no PSR of its own" was not optimistic; it hid the main PSR mechanism for PMOS LDOs.
Also likely artefacts of this flaw: "stiffer buffer makes 13.56 MHz PSR worse" and "EA covers only ~8 kHz".

## 2. Estimated effect (to verify)
- Mid band: needed loop gain drops by (1+gm/gds), so the 45 dB coverage should move from ~8 kHz to roughly 60 kHz (2.4 V/20 mA) and
  a few hundred kHz at 5 V, with the same E3/E3b EA. That is close to the thesis band split (EA below ~100 kHz).
- 13.56 MHz with Ceq ~4 nF (Zo ~2.8 ohm): gds*Zo ~ -31 dB at 2.4 V/20 mA (gds ~9-10 mS), ~-44 dB at 5 V/20 mA, better at light load.
  With only 100 pF (Zo ~36 ohm): ~-10 dB. So the nF c-multiplier is worth having once the gate tracks.
- The CFFRC then only cancels the gds residual (~13-15 dB needed at the worst point), so it needs ~20% accuracy, not 0.56%.

## 3. Tracking accuracy needed
Residual gm term = gm*|1-k(f)|*Zo. With 4 nF at 13.56 MHz, gm*Zo ~0.2, so |1-k| <= ~1.4% (about 0.8 deg, ~160 ps) to keep that term
6 dB below the target. Hard but far easier than 0.56% with no capacitor.
Design rules for k(f) ~ 1 up to 13.56 MHz:
- Type-A EA (supply-referenced output).
- Reference the EA compensation capacitor and high-impedance node caps to VIN, not ground.
- VIN-referenced buffer, so a low-impedance (stiff) buffer no longer fights tracking.
- Keep ground-referenced cap on the gate small vs. caps to VIN (Cgd goes to VOUT, which is ~AC ground at high frequency).
- Optional over-tracking k = 1 + gds/gm cancels the gds term too, but gds/gm varies ~0.02-0.2 across load/VIN; CFFRC can trim it.

## 4. Other options
- Native NMOS cascode between PMOS pass and VOUT (sky130 has nfet_05v0_nvt / nfet_03v3_nvt): gate held at a clean, low-pass
  filtered VOUT+Vgs bias (no charge pump). Shields VOUT from the PMOS drain: ~1/(gm*rds) isolation at all frequencies.
  Costs ~0.1-0.2 V extra dropout; MUST check body effect (source at 1.8 V on p-substrate raises Vth) and the bias filter
  (corner well below ~10 kHz, e.g. ~10-30 Mohm x 100 pF, or a pseudo-resistor).
- Longer pass L lowers gds (gm/gds 47 -> 221 at L 0.5 -> 1.0, gm/Id 10) at ~2.2x W and ~4-5x Cgg; affordable with 300 uA for the buffer.
- Native NMOS pass without charge pump: gate <= VIN may be enough near our 20 mA dropout (VIN_min 2.4 V), but it breaks
  "PMOS pass" in Table 2 and has the same body-effect question. Advisor decision.
- More EA bandwidth: still useful, but after tracking it is a second-order lever.
- Also check later: VREF/bandgap PSR (VOUT = 2*VREF, so VREF ripple appears x2), c-multiplier powered from VOUT (paper p.8).

## 5. What to simulate first
1. Gate-tracking test in the existing behavioral loop: buffer referenced to VIN with k(s) = k0/(1+s/wt);
   k0 in {0, 0.9, 0.97, 1.0}, ft in {10, 50, 200 MHz}; E3b with Ceq 100 pF and 4 nF; the 7 spec points. (~1 h)
2. If it holds: Phase 3 real Type-A EA + VIN-referenced buffer, measure k(f) to 13.56 MHz.
3. Native NMOS: op check of Vth/Vgs at 1-20 mA with Vsb = 1.8 V.
4. CFFRC sized for the gds residual, with a mismatch sweep.
