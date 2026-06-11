# Stage 1 — apodization design (analytic seed)

Turn the desired Gaussian output into a concrete grating geometry, analytically: the leakage profile $\alpha(z)$ → period + groove widths. The resulting *seed* is the starting point the genetic algorithm (stage 2) refines; the paper quotes ~75% overlap before optimization.

## Theory & key equations

**Leakage profile (paper Eq. 3).** Energy conservation $\frac{dP}{dz}=-2\alpha(z)P(z)$ with radiated density $2\alpha P = G^2$ and $P(z)=1-\int_0^z G^2$ gives

$$2\alpha(z) = \frac{G^2(z)}{1-\int_0^z G^2(t)\,dt},\qquad \textstyle\int_{-\infty}^{\infty}G^2=1.$$

**Geometry from $\alpha(z)$ — two steps.**

1. *Phase matching (Bragg):* the period sets the output angle $\theta=8^\circ$,
$$\Lambda = \frac{\lambda_0}{\bar n_\mathrm{eff} - n_\mathrm{clad}\sin\theta},\qquad
\bar n_\mathrm{eff}=f_\mathrm{tooth}\,n_\mathrm{unetch}+(1-f_\mathrm{tooth})\,n_\mathrm{etch}.$$
2. *Duty-cycle law:* the 1st Fourier harmonic gives $\alpha(f)=\alpha_\mathrm{max}\sin^2(\pi f)$, inverted to
$$f_\mathrm{groove}(z)=\tfrac1\pi\arcsin\sqrt{\alpha(z)/\alpha_\mathrm{max}}.$$
Note that we clampe the minimal groove width to the **30 nm** minimum groove and quantize all groove widths to **5 nm**.

## What the twin computes

- the apodization demo (sin² law, physical $\alpha(z)$ with $\alpha_\mathrm{max}\approx0.34$, duty $f(z)$);
- the analytic-seed grating (20 grooves, smallest 30 nm) and its as-radiated profile;
- the seed's Gaussian overlap $M$ from one FDTD run (the GA's starting point).

The post-optimization **Fig. 3** reproduction lives in **stage 2** (after the GA).

## Validations *(paper targets; tolerances in `validation.json`)*

| quantity | paper | twin |
|---|---|---|
| smallest groove width | 30 nm | 30 nm |
| analytic-seed Gaussian overlap | ~75% | ~69% |

The seed overlap is **~69%** (paper ~75%): the radiated amplitude is a near-perfect Gaussian (~99.6% amplitude-only overlap), and the whole shortfall is the **curved phase front** of the strongly-coupled short grating — the paper's stated reason. The index-matching layer must reach the top PML; truncating it adds an oxide/vacuum reflection that spuriously inflates this to ~75% while corrupting $D_\mathrm{up}$. The GA (stage 2) corrects the phase front to ~97%.

## Artifacts

- `verification.json` / `validation.json` — V&V rubrics (`builder: apodized_seed`).
- `../results/stage_1_apodized.json` — committed outputs (α/G²/grooves + seed overlap).
- Figures: `../results/apodization_demo.png`, `../results/fig_apod_seed.png` (before optimization).
- Run: `python run_stage.py` (replay) · `--run` (recompute the seed FDTD on the cloud).
