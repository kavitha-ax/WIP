# Stage 2 — plain-SOI coupler (genetic-algorithm optimization)

Refine the stage-1 seed with a genetic algorithm to maximize the fiber coupling of the **plain-SOI** coupler (bare-Si substrate, optimized BOX), and reproduce the paper's Fig. 3 (after optimization) and Fig. 4 (dashed).

## What the twin computes

The GA maximizes the 2-D coupling $\eta_{2D}=D_\mathrm{up}\,M$ at $\lambda_0$ over **five** parameters — period, **linear chirp**, $\alpha_\mathrm{max}$, beam center $z_0$, design waist $w_{0d}$ — with the **etch depth (100 nm)** and **BOX thickness (925 nm)** held fixed. Assuming a *linearly chirped* period (instead of the paper's 20 independent groove + 19 spacing widths) shrinks the search space; the chirp supplies the phase-front correction that lifts the overlap 75% → 97%.

**Efficiency decomposition** (independent factors): $\eta_\mathrm{fiber}=D_\mathrm{up}\cdot M\cdot\xi$, with $\xi=0.97$. Paper: $61\% = 97\%\,(M)\times 65\%\,(D_\mathrm{up})\times 0.97\,(\xi)$.

## Validations *(paper targets; tolerances in `validation.json`)*

| quantity | paper | twin | note |
|---|---|---|---|
| Gaussian overlap $M$ | 97% | 96.8% | GA reaches the paper's overlap |
| upward directionality $D_\mathrm{up}$ | 65% | 58.3% | **flagged** — 2-D bare-Si ceiling (n_Si 3.476 vs paper-implied ~3.458) |
| fiber efficiency $\eta$ (peak) | 61% | 54.8% | follows the $D_\mathrm{up}$ gap (~0.6 dB) |

The $D_\mathrm{up}$ check is the one genuine paper-vs-twin gap; it is **reported and gated** (it falls outside its tolerance) rather than hidden — the headline 92% is recovered by the DBR in stage 3.

## Artifacts

- `verification.json` / `validation.json` — V&V rubrics (`builder: plain_soi`).
- `../results/stage_2_plain_soi.json` — committed outputs (best params, KPIs, spectrum, optimized α/G²/as-radiated).
- Figures: `../results/fig3_apodization.png` (Fig. 3, after optimization), `../results/fig4_plain_spectrum.png` (Fig. 4 dashed + 1 dB BW).
- Run: `python run_stage.py` (replay) · `--run` (re-simulate the GA winner on the cloud).
