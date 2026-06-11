# Cross-validation — a second, independent solver

The primary digital twin (`stage_0 … stage_3`) is built in **tidy3d** on a non-uniform mesh. This folder holds an **independent** reproduction in **fdtdx** (a JAX, uniform-grid FDTD) of the two stages where coupling efficiency matters most: **stage 2** (plain SOI) and **stage 3** (SOI + 2-pair DBR). The point is to guard against engine-specific artifacts in the primary twin — different solver, different mesh, different mode-overlap convention — that should still land on the same physics.

It is kept **separate from the per-stage validation on purpose** — the fine-grid fdtdx run is heavy, so re-running it with every `validate.py` would be slow. The numbers are cached and checked here.

Replay-only, at the twin's optimized design points (`gc_specs.BEST_PLAIN`, `gc_specs.BEST_DBR`). A live genetic re-optimization in fdtdx — over the same 7-parameter bounds declared in `../grating_couplers/01_2004_taillaert/codes/gc_fdtd.py` — is **deferred**: it adds little once the design points themselves are cross-validated, and a full GA (≈60 sims/stage) is GPU-scale.  

## Setup

Identical in `cv_fdtdx.py` (fdtdx) and `codes/gc_fdtd.py` (twin), bottom→top:

- **Si substrate, semi-infinite** — runs into the bottom PML (the real substrate
  is thick/absorbing, so semi-infinite is exact there).
- **BOX** at its real thickness (925 nm; the substrate Fabry–Pérot that sets
  plain-SOI directionality).
- *(stage 3: a 2-pair $\mathrm{Si}/\mathrm{SiO}_2$ quarter-wave DBR just under the BOX.)*
- **220 nm Si core** with the oxide-filled etched grooves.
- **Finite 1 µm index-matching oxide** sitting on the grating — a *finite* layer,
  it does **not** reach the PML.
- **Index-matched superstrate ($n = 1.46$)** above the oxide, extending **into the top
  PML** — this is the semi-infinite medium the fiber sits in (the paper's
  index-matching layer, $n_{\mathrm{fib}} = 1.46$). The **up flux + field monitors sit here,
  above the oxide** — what the fiber actually captures, after the oxide-top
  interface has acted. The **down-flux monitor** sits in the Si substrate.

Because the superstrate is index-matched to the oxide, there is **no spurious
reflecting interface** near the device, so the measured directionality is the
physical one. (An earlier twin build left tidy3d's *default vacuum* background
above a 1 µm oxide, creating an oxide/vacuum interface 0.2 µm above an in-oxide
monitor; that reflected upward power and pinned stage-2 $D_{\mathrm{up}}$ at
$\sim 0.58$. Removing it lifts $D_{\mathrm{up}}$ to $\sim 0.67$ — the paper's
$0.65$ — in **both** engines. Set `N_SUPER = 1.0`
in either file to model a bare-chip air measurement instead.)

## Files

| File | What it is |
|---|---|
| `cv_fdtdx.py` | fdtdx scene builder + runner (plain importable module, CPU-runnable). Builds the 2-D scene above and returns $M / D_{\mathrm{up}} / \eta$. `python cv_fdtdx.py <stage>` is a headless CPU smoke test; `python cv_fdtdx.py --write` regenerates `cross_validation.json` at the 20 nm / 2 ps publication grid (no GPU/notebook needed). |
| `taillaert_fdtdx.py` | marimo notebook over `cv_fdtdx` — runs both stages, shows geometry/KPIs, writes `cross_validation.json` (same numbers as `--write`, interactive). |
| `cross_validation.json` | Cached fdtdx KPIs per stage + tolerances + method (solver, voxel, boundaries). |
| `cross_validate.py` | Replay-only checker: per-stage scorecard of fdtdx vs the **live** tidy3d twin (read from the twin's `results/stage_*.json`). Standard-library only — no fdtdx, no numpy, no GPU. |
| `cv_loader.py` | `importlib` shim that loads `gc_specs.py` from the twin (the package folder starts with a digit). Walks up to the twin root; `gc_specs` is loaded lazily so `cross_validate.py` stays dependency-free. |
| `requirements.txt` | Pinned fdtdx + JAX stack for the notebook (not needed by the checker). |

## Reference targets (tidy3d twin)

The twin's **live committed results** (`../results/stage_*.json`, the same files
`cross_validate.py` reads); the values below mirror them exactly. Stage 2 is the
re-optimized committed design (etch 100 nm), re-run with the corrected top boundary
($D_{\mathrm{up}}$ $0.58 \to 0.67$, $\eta$ $0.55 \to 0.64$ — now on the paper's
$0.65 / 61\%$).

| KPI | stage 2 (plain SOI) | stage 3 (DBR) |
|---|---:|---:|
| $M$ (Gaussian overlap) | 0.9767 | 0.9752 |
| $D_{\mathrm{up}}$ (directionality) | 0.6722 | 0.9863 |
| $\eta_{\mathrm{fiber}} = M \cdot D_{\mathrm{up}} \cdot \xi$ ($\xi = 0.97$) | 0.6369 | 0.9330 |
| Peak $\lambda$ | 1.5500 µm | 1.5500 µm |
| 1 dB BW | 42.9 nm | 42.2 nm |

## Tolerance

$\eta_{\mathrm{fiber}}$ is the **gated** cross-validation KPI — matching the reference
benedikovic cross-check, which gates efficiency only:

| Check | Gate |
|---|---|
| $\eta_{\mathrm{fiber}}$ | $10 \cdot \log_{10}(\mathrm{fdtdx} / \mathrm{twin})\leq \mathbf{0.5\,dB}$|
| $M$, $D_{\mathrm{up}}$ | reported with $\Delta$ vs a reference $\pm 0.02 / \pm 0.05$|
| Peak $\lambda$, 1 dB BW | reported only (broadband sweep; single-$\lambda$ run leaves blank) |

With both engines on the same vertical stack, **directionality now agrees to $\le \pm 0.004$** (stage 2: fdtdx 0.6761 vs twin 0.6722; stage 3 to $\pm 0.0003$). The residual **$M$** gap (stage 3 $-0.037$, exceeding the $\pm 0.02$ reference) is the only real solver difference: fdtdx's staircased grid quantizes each groove width to the voxel ($\pm 20\,\mathrm{nm}$), under-rendering the chirped grooves where tidy3d's subpixel meshing does not. The effect is largest for the DBR stage's narrower grooves (median $\sim 85\,\mathrm{nm}$); it does not affect the gated $\eta$, which passes both stages.

## Run

```bash
python cross_validate.py          # replay-only scorecard
```

Reproduce the cached fdtdx numbers (CPU):

```bash
python cv_fdtdx.py --write                          # regenerate cross_validation.json at 20 nm / 2 ps (~4 min/stage)
python cv_fdtdx.py stage_2_plain_soi stage_3_dbr    # quick smoke test, no JSON write (coarse 30 nm default)
marimo edit taillaert_fdtdx.py                      # interactive notebook (fine grid on GPU)
```

## CPU cross-check (20 nm / 2 ps, cached in `cross_validation.json`)

Both stages run on CPU (JAX backend):

| KPI | stage 2 | | stage 3 | |
|---|---:|---|---:|---|
| | fdtdx | $\Delta$ vs twin | fdtdx | $\Delta$ vs twin |
| **$\eta_{\mathrm{fiber}}$** (gated) | 0.6289 | **$0.05\,\mathrm{dB}$** | 0.8977 | **$0.17\,\mathrm{dB}$**|
| $M$ | 0.9590 | $-0.018$ | 0.9381 | $-0.037$ |
| $D_{\mathrm{up}}$ | 0.6761 | $+0.004$ | 0.9866 | $+0.000$ |

Both stages pass (all 20 grooves resolved at 20 nm). Stage-2: **$D_{\mathrm{up}}$ matches to $+0.004$** and $\eta$ to $0.05\,\mathrm{dB}$. The only residual is $M$ (groove-width staircasing, $-0.037$ at stage 3), which leaves $\eta$ well within the gate.

## Limitations

- **2-D simulation** matches the twin: lateral is periodic (true-2D), the 12 µm strip's    lateral $3\mathrm{D} \to 2\mathrm{D}$ correction $\xi = 0.97$ is applied identically.
- **Voxel** — a coarse CPU run skips grooves narrower than one voxel (logged via `n_skipped`); the publication-grade run is 20 nm (220 nm Si = 11 cells), where the 30 nm minimum groove survives. fdtdx has no subpixel averaging, so prefer a grating-commensurate voxel (`commensurate_check`): 20/10/5 nm render Si + etch exactly; 15/25/30 nm staircase them and scatter $D_{\mathrm{up}} / M$.
- **Single wavelength** ($1.55\,\mathrm{\mu m}$) by default $\to$ `peak_wl` / `1 dB BW` are left blank. The broadband sweep (twin uses 81 pts over 1.50–1.60 µm) is GPU-scale.
- **Materials and fiber match the twin** via `cv_loader.py` — same $n_{\mathrm{Si}} = 3.476$, $n_{\mathrm{box}} = 1.444$, $n_{\mathrm{top}} = 1.46$, $\lambda_0 = 1.55\,\mathrm{\mu m}$, $\theta = 8^\circ$, $w_0 = 5.2\,\mathrm{\mu m}$ and the same `gc_specs.grooves_from_params()` (5 nm quantized, 30 nm minimum). The fiber overlap $M$ reuses the twin's own `gc_specs.overlap_M()`.
