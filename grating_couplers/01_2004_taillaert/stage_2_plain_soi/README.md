# Stage 2 — plain-SOI coupler (genetic-algorithm optimization)

Refine the stage-1 seed with a genetic algorithm to maximize the fiber coupling of the **plain-SOI** coupler (bare-Si substrate, optimized BOX), and reproduce the paper's Fig. 3 (after optimization) and Fig. 4 (dashed).

## What the twin computes

The GA maximizes the 2-D coupling $\eta_{2D}=D_\mathrm{up}\,M$ at $\lambda_0$ over **five** parameters — period, **linear chirp**, $\alpha_\mathrm{max}$, beam center $z_0$, design waist $w_{0d}$ — with the **etch depth (100 nm)** and **BOX thickness (925 nm)** held fixed. Assuming a *linearly chirped* period (instead of the paper's 20 independent groove + 19 spacing widths) shrinks the search space; the chirp supplies the phase-front correction that lifts the overlap 75% → 97%.

**Efficiency decomposition** (independent factors): $\eta_\mathrm{fiber}=D_\mathrm{up}\cdot M\cdot\xi$, with $\xi=0.97$. Paper: $61\% = 97\%\,(M)\times 65\%\,(D_\mathrm{up})\times 0.97\,(\xi)$.

## Validations *(paper targets; tolerances in `validation.json`)*

| quantity | paper | twin | note |
|---|---|---|---|
| Gaussian overlap $M$ | 97% | 97.7% | GA reaches the paper's overlap |
| upward directionality $D_\mathrm{up}$ | 65% | 67.2% | matches once the index-matching layer reaches the PML |
| fiber efficiency $\eta$ (peak) | 61% | 63.7% | $=D_\mathrm{up}\cdot M\cdot\xi$ |

All three pass. The previously-flagged $D_\mathrm{up}\approx58\%$ gap was an artifact of an index-matching layer that stopped short of the top PML: the oxide/vacuum interface reflected the upward beam, sending extra power downward ($P_\mathrm{dn}$ 0.31→0.41) and dropping $D_\mathrm{up}$ to ~58% / $\eta$ to ~55%. Extending the layer through the PML (the paper's physical structure) restores $D_\mathrm{up}\approx67\%$; the "n_Si 3.458 ceiling" explanation was a red herring.

## Artifacts

- `verification.json` / `validation.json` — V&V rubrics (`builder: plain_soi`).
- `../results/stage_2_plain_soi.json` — committed outputs (best params, KPIs, spectrum, optimized α/G²/as-radiated).
- Figures: `../results/fig3_apodization.png` (Fig. 3, after optimization), `../results/fig4_plain_spectrum.png` (Fig. 4 dashed + 1 dB BW).
- Run: `python run_stage.py` (replay) · `--run` (re-simulate the GA winner on the cloud).
