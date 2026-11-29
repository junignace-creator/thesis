# Phase 1: transistor characterization and 5 V vs 1.8 V decision

Data: phase1/data/*.csv (60 PVT runs). Scripts: phase1/char.py, analyze.py, pass_size.py.
Tables: phase1/results_tables.md (per-um metrics, PVT), phase1/results_pass.md (pass sizing).
Assumptions (mine, not thesis): VOUT 1.8 V, EA can pull gate to 0.2 V, dropout 0.1 or 0.2 V, Imax 20 mA.

## Findings
1. Heat is set by VIN, not by device type: P_pass = (VIN-1.8 V)*20 mA = 4 mW at VIN 2 V, 64 mW at 5 V.
   "64 mW" is derived, not a thesis number. 5 V devices do not add heat; a wide VIN range does.
2. At min VIN (1.9-2.0 V) the pass PMOS for 20 mA is in triode: gm/gds rounds to ~0 at 20 mA for
   every option. A 0.1-0.2 V dropout at full load means loop gain collapses there. Dropout/VIN_min is a
   spec we must fix before the PM/PSR numbers mean anything at 20 mA.
3. Pass size for 20 mA, worst of 15 PVT (SF/85C or SS/85C worst):
   - 1.8 V, L 0.25: 634 um (VIN 2.0) / 1316 um (1.9); Cgg 0.85-2.5 pF
   - 1.8 V, L 0.5: 1216 / 2526 um; Cgg 3-9 pF
   - 5 V,   L 0.5: 2018 / 4169 um; Cgg 1.3-4.5 pF
   - 5 V,   L 1.0: 4535 / 9473 um; Cgg 6.5-22 pF
   5 V thick-oxide has ~3.7x lower Cgg/um (0.7 vs 2.6 fF/um at L 0.5) but needs ~1.7x the width at equal L.
   Net gate load: 5 V L 0.5 is ~1.3-2x of 1.8 V L 0.25, and about half of 1.8 V L 0.5.
4. gm/gds at gm/Id=10, TT27, Vds=half supply: 1.8 V L 0.25 pfet 40, L 0.5 pfet 114; 5 V L 0.5 pfet 47, L 1.0 pfet 221.
   5 V devices are not better in intrinsic gain at equal L (pfet 47 vs 114 at L 0.5).
5. Vth (TT27, L 0.5): n 1.8V 0.62, p 1.8V 0.99, n 5V 0.83, p 5V 0.92 (|V|). Gate for 20 mA at VIN 1.9 V sits at 0.3-0.35 V,
   at 1 mA about 0.9 V, so the EA must reach ~0.3 V output: strongly limits EA topology (NMOS-input
   folded cascode + follower must have a low-side swing to ~0.3 V).
6. The 1.8 V devices cannot be the pass device if VIN can rise above ~2 V (Vsd up to 3.2 V and Vsg up to 5 V
   exceed the 1.8 V rating; rating limit not verified in the PDK docs here).

## Recommendation (conditional on the open VIN question)
- VIN max ~2 V or less: all-1.8 V design, pass L 0.25-0.5, smallest pass cap.
- VIN range reaching 3.3-5 V (rectifier output unknown): 5 V pass device (L 0.5, ~2000-4000 um) is required;
  EA can still be 1.8 V devices only if its supply is a separate low rail (not available) -> otherwise 5 V EA.
  Mixed (5 V pass, 5 V EA input stage with 1.8 V devices only where Vds is protected) is a Phase 3 topic.
- Decision needed from user: VIN_min and VIN_max, and the dropout target.

## Limits of this phase
- Cgd from ngspice reads ~0 fF/um (parameter sign/definition suspect): do not use it. Cgg, Cdb used.
- LVT variants not run. Vds sampled at 0.1/0.2/half-supply only (no mid-Vsd pass cases for VIN 2.5-3.3 V).
- Cgg at 20 mA is op-point cap in triode; moves with bias. Linear W scaling not checked with m=100.
