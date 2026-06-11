# Stage 3 — SOI + 2-pair DBR (flagship)

Recover the substrate leakage of the plain-SOI coupler with a bottom reflector, reaching the paper's sub-decibel headline (~92%), and check the device's etch-depth tolerance.

## Theory & key equations

**Efficiency calculation** (independent factors):

$$\eta_\mathrm{fiber} = D_\mathrm{up}\cdot M\cdot\xi,\qquad
D_\mathrm{up}=\frac{P_\mathrm{up}}{P_\mathrm{up}+P_\mathrm{down}},\quad \xi=0.97.$$

Paper: $0.92 = 0.98\,(D_\mathrm{up})\times 0.97\,(\xi)\times M$.

**DBR placement (quarter-wave rule).** A 2-pair Si/SiO₂ distributed Bragg reflector is inserted below the BOX; each layer is a quarter wave thick — Si $\lambda_0/4n_\mathrm{Si}\approx111$ nm, SiO₂ $\lambda_0/4n_\mathrm{box}\approx268$ nm — so the downward lobe is reflected back **in phase**, with the BOX acting as a phase spacer. This lifts $D_\mathrm{up}$ from ~67% (plain SOI) to ~98%.

## What the twin computes

The same 5-parameter design is re-optimized with the reflector (`with_dbr=True`); the full spectrum gives the peak η and 1 dB bandwidth, a 2-D field monitor gives the $E_x$ map (Fig. 5), and the design is re-simulated at **90 / 100 / 110 nm** etch with all other parameters fixed (Fig. 6).

## Validations *(paper targets; tolerances in `validation.json`)*

| quantity | paper | twin |
|---|---|---|
| Gaussian overlap $M$ | 97% | 97.8% |
| upward directionality $D_\mathrm{up}$ | 98% | 98.0% |
| fiber efficiency $\eta$ (peak) | 92% | 92.9% |
| peak η at 90 / 110 nm etch | ~92% | 92.5% / 92.9% |
| 1 dB bandwidth | 35 nm | ~42 nm |

## Artifacts

- `verification.json` / `validation.json` — V&V rubrics (`builder: dbr`).
- `../results/stage_3_dbr.json` — committed outputs; `../results/stage3_field.npz` — Fig. 5 field slice.
- Figures: `../results/fig4_dbr_spectrum.png` (Fig. 4 solid + 1 dB BW), `fig5_field.png` (Fig. 5), `fig6_etch_tolerance.png` (Fig. 6).
- Run: `python run_stage.py` (replay) · `--run` (re-simulate DBR + the etch sweep on the cloud).
