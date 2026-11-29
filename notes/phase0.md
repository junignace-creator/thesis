# Phase 0: setup check

- Tools: ngspice, xschem, python3, git present. PDK at ~/.ciel/sky130A (PDK_ROOT unset; decks use absolute path).
- Baseline reproduced (ea_fc.py 3.3 2.0 tt 27 ac; env IT=6e-6 IPT=5e-6 BUF=1 BW=5 BI=2.5e-6):
  A0 66.0 dB, Iq 18.1 uA, phase@100k -32.4 deg, UGB ~39 MHz. Matches spec 9.1.
- ea_sweep.sh has a stale scratchpad path; call ea_fc.py directly.
- Thesis text: notes/thesis.txt (pypdf, venv ~/.venvs/pdf).
- Thesis checks: Table 2 p.69; bands pp.65-66; C-mult p.67; EA plan p.70; CFFRC pp.70-72
  (-13.6 dB -> -32.67 dB at 13.56 MHz). Figures not viewed.
- NOT in thesis: VIN range, VOUT, VREF, EA numeric targets, "64 mW" (derived: (5-1.8)V*20mA).
