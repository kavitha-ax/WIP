# Stage 0 — uniform grating: slab nₑff, 3-D→2-D reduction, and the ~80% ceiling

We validate the three points *before* any apodization: the slab effective index, the field separability that justifies the 2-D treatment, and the efficiency ceiling of a *uniform* grating that motivates apodization.

## Theory & key equations

**Slab effective index (dispersion relation).** The fundamental TE mode of the three-layer asymmetric slab (Si core between the top index-matching oxide and the BOX) satisfies

$$\kappa\,d = m\pi + \arctan\frac{\gamma_\mathrm{top}}{\kappa} + \arctan\frac{\gamma_\mathrm{box}}{\kappa},\qquad \kappa = k_0\sqrt{n_\mathrm{core}^2-n_\mathrm{eff}^2},\;\; \gamma_i = k_0\sqrt{n_\mathrm{eff}^2-n_i^2},\;\; k_0=\tfrac{2\pi}{\lambda}.$$

It gives both the unetched ($d=t_\mathrm{Si}$) and etched ($d=t_\mathrm{Si}-\text{etch}$) indices that set the grating-region average index used downstream.

**Uniform-grating ceiling.** A uniform grating leaks a constant $\alpha$, so its radiated field is a one-sided exponential $f(z)=\sqrt{2\alpha}\,e^{-\alpha z}$, which cannot perfectly match the fiber **Gaussian** $G(z)$. The best power overlap ($z$-direction only, paper Eq. 2) is $\eta=\big|\int_0^\infty f\,G\,dz\big|^2$, maximized over $\alpha$ and the beam center — it tops out at **~80%** near $\alpha w_0\approx0.69$.

## What the twin computes

- analytic vs vectorial-ModeSolver slab $n_\mathrm{eff}$ over the etch range;
- the 12-µm strip quasi-TE₀ index → 3-D→2-D reduction $\psi(x,y)\approx\psi_1(x)\psi_2(y)$;
- the exp-vs-Gaussian overlap ceiling (pure numpy).

All in `codes/gc_specs.compute()` (the stage-0 local-compute entry point; its ModeSolver helpers import tidy3d lazily, only under `--run`).

## Validations *(paper targets; tolerances live in `validation.json`)*

| quantity | paper | twin |
|---|---|---|
| strip vs slab $n_\mathrm{eff}$ (reduction) | Δ ≈ 0.0007 | Δ ≈ 0.001 |
| unetched slab $n_\mathrm{eff}$ | 2.8309 | ≈ 2.849 (n_Si 3.476 vs ~3.458) |
| uniform-grating Gaussian overlap | ~80% | 80.1% |

## Artifacts

- `verification.json` — source-to-code inputs + `sim_params` (`builder: modesolver`).
- `validation.json` — code-to-reality checks + tolerances.
- `../results/stage_0_uniform.json` — committed outputs; `../results/stage0_strip_field.npz` — Fig. 2 field.
- Figures: `../results/fig_neff.png`, `fig2_strip_mode.png`, `fig_uniform_ceiling.png`.
- Run: `python run_stage.py` (replay) · `python run_stage.py --run` (recompute, local).
