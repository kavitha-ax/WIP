# Taillaert 2004 — compact broadband SOI grating coupler (digital twin)

Digital-twin reproduction of

> D. Taillaert, P. Bienstman, R. Baets, **"Compact efficient broadband grating
> coupler for silicon-on-insulator waveguides,"** *Opt. Lett.* **29**(23),
> 2749–2751 (2004).

A 220-nm SOI surface grating coupler that, with an apodized non-uniform grating and a two-pair bottom DBR, reaches **92%** fiber coupling (61% on plain SOI). This twin reproduces the paper's design recipe and FDTD numbers across four stages and validates them against the paper with explicit, gated tolerances.

## Contents

- [Taillaert 2004 — compact broadband SOI grating coupler (digital twin)](#taillaert-2004--compact-broadband-soi-grating-coupler-digital-twin)
  - [Contents](#contents)
  - [Method (decoupled 2-D)](#method-decoupled-2-d)
  - [Verification vs validation](#verification-vs-validation)
  - [Stages](#stages)
  - [Layout](#layout)
  - [Environment](#environment)
  - [Running it](#running-it)
  - [Validation status](#validation-status)
  - [Known limitations](#known-limitations)
  - [Explicit modeling assumptions](#explicit-modeling-assumptions)

## Method (decoupled 2-D)

The reported efficiencies are **not** a single 3-D number — they follow the paper's decoupled 2-D workflow (axes: `y` = vertical stack, `z` = propagation, `x` = invariant). The fiber coupling factorises into three **independent** terms:

```
eta_fiber = D_up · M · xi
  M    = overlap of the upward near field with the tilted fiber Gaussian (z only)
  D_up = P_up / (P_up + P_dn)            upward directionality (y)
  xi   = 0.97                            lateral 3D->2D correction, 12 µm strip (x)
```

## Verification vs validation

Following the repository's V&V split:

- **`stage_*/verification.json`** — *source-to-code*: every geometry / material / source input from the paper (tagged with a source), plus a machine-usable `sim_params` block the runner rebuilds the simulation from.
- **`stage_*/validation.json`** — *code-to-reality*: the expected outputs ($M$, $D_{\rm{up}}$, $\eta$, $n_{\rm{eff}}$, the ceilings…) with paper values and tolerances. Every quantity is **gated** and its paper-vs-twin Δ reported.

## Stages

Each stage folder has its own `README.md` with the theory, equations, and validations.

| stage | contribution | headline check (paper) |
|---|---|---|
| [`stage_0_uniform`](stage_0_uniform/) | slab nₑff, 3-D→2-D reduction, ~80% ceiling | uniform overlap ~80% |
| [`stage_1_apodized`](stage_1_apodized/) | apodization α(z) → period + groove synthesis | seed overlap ~75% |
| [`stage_2_plain_soi`](stage_2_plain_soi/) | GA-optimized plain SOI | M ~97%, η ~61% |
| [`stage_3_dbr`](stage_3_dbr/) | + 2-pair Si/SiO₂ DBR | D_up ~98%, η ~92% |

## Layout

```
01_2004_taillaert/
├── digital_twin.py          # marimo notebook (summary + verification + validation + figures)
├── validate.py              # all-stage validator (replay; --run recomputes)
├── requirements.txt  README.md  .env  .env.secrets.example
├── codes/                   # shared modules (each docstring names the stage(s) it serves)
│   ├── gc_specs.py          #   single source of truth: constants, targets, apodization math
│   │                        #   + stage-0 analytic/ModeSolver n_eff compute() (tidy3d lazy)
│   ├── common.py            #   generic stage runner + validation scorecard
│   ├── gc_fdtd.py           #   tidy3d FDTD engine (ONLY cloud-touching file; lazy import)
│   ├── gc_figures.py        #   twin figure generators (-> results/*.png)
│   ├── gc_schematic.py      #   annotated device schematic
│   └── gc_results.py        #   loads committed results -> notebook tables
├── stage_0_uniform/  stage_1_apodized/  stage_2_plain_soi/  stage_3_dbr/
│   ├── verification.json    #   paper inputs (source-to-code)
│   ├── validation.json      #   expected outputs + tolerances (code-to-reality)
│   ├── run_stage.py         #   replay/recompute -> validate -> (re)draw figures
│   └── README.md            #   stage theory + validations
├── results/                 # ALL reproduced outputs: <stage>.json + figures (fig2..fig6)
│   └── data/                # preserved raw FDTD HDF5 (field/spectrum/etch sweep)
├── extras/                  # paper-parsing results: extracted text + figure crops (Fig 1-6)
└── cross_validation/        # see its README (no second engine in this reproduction)
```

## Environment

Create a Python environment with [uv](https://docs.astral.sh/uv/)

```bash
uv venv --python 3.13                   # create .venv with uv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt      # install the dependencies
```

`requirements.txt` is split in two: the **replay / validation / notebook** block (`numpy`, `scipy`, `matplotlib`, `marimo`) is all you need for the default workflow; `tidy3d` + `xarray` are required **only** for `--run` (cloud FDTD / local ModeSolver). 

To install just the lightweight replay deps instead:

```bash
uv pip install numpy scipy matplotlib marimo      # then add: tidy3d xarray  (for --run)
```

Only for `--run`, provide your cloud key by copying the template and editing it:

```bash
cp .env.secrets.example .env.secrets    # then set TIDY3D_API_KEY=...
```

Alternatively, reuse an existing interpreter instead of creating a new venv — either build the venv from it (`uv venv --python /path/to/python`) or call that interpreter directly, as in the commands below.

## Running it

All commands use the project env (no installs):

```bash
/path/to/python validate.py              # replay-validate all stages (no cloud)
/path/to/python validate.py --run        # FULL re-validation: recompute then validate
/path/to/python stage_3_dbr/run_stage.py # one stage: replay + validate + figures
/path/to/marimo run digital_twin.py      # the notebook
```

`--run` (here and in each `run_stage.py`) recomputes a stage from its
`verification.json`: stage 0 = local tidy3d ModeSolver; stages 1–3 = cloud FDTD
(needs `TIDY3D_API_KEY`, costs FlexCredits). The default replay path needs none of that.

## Validation status

- **All 14 gating checks pass.** Slab $n_{\rm{eff}}$, the 80% uniform and ~75% apodization ceilings, the overlap $M$, the directionality $D_{\rm{up}}$ (plain **and** DBR), the DBR $\eta$, etch tolerance and bandwidth are each within their stated tolerance, with the paper-vs-twin Δ reported.

## Known limitations

- **Apodization seed (stage 1).** The Eq. 3 analytic seed reaches **~69%** overlap on rigorous FDTD (paper ~75%). Its radiated *amplitude* is a near-perfect Gaussian (~99.6% amplitude-only overlap); the shortfall from 100% is the **curved phase front** of the short, strongly-coupled grating — exactly the paper's stated reason. The ~6 pp gap to 75% is FDTD-vs-eigenmode-expansion for this deliberately-approximate starting point; the GA (stage 2) corrects the phase front to ~97%.
- **The index-matching layer must reach the PML.** The `n = 1.46` layer fills from the Si surface up through the top boundary. If it stops short, the resulting oxide/vacuum interface reflects the upward beam and **spuriously** flatters the seed overlap (69% → 75%) while corrupting directionality ($D_{\rm{up}}$ 67% → 58%, plain-SOI $\eta$ 64% → 55%). An earlier set of committed results had exactly this defect — the source of the previously-flagged "$D_{\rm{up}}\approx58\%$" gap (and a red-herring `n_Si 3.458` explanation). With the layer correctly placed the twin reproduces the paper's $D_{\rm{up}}\approx65\%$ (twin 67%) and plain-SOI $\eta\approx61\%$ (twin 64%).
- **Bandwidth.** The 2-D decoupled model gives a somewhat wider 1 dB band (~42 nm) than the paper's 35 nm.
- **Replay only.** Cloud re-runs / GA re-optimization are out of scope for the committed results; `validate.py --run` re-simulates the cached GA winners.


## Explicit modeling assumptions

- **Optimization settings.** During the genetic optimization of the groove widths and the etch widths, there are in total 20 parameters to optimize since they are all allowed to vary (though in a 5 nm step). To reduce the parameter space, we considered the linearly-chirped periods over the grating, which boils down to two optimization parameters, i.e., the period and the chirp. 
- $\xi=0.97.$ We directly applied the referred value of $\xi=0.97$ by the paper across our calculation so we perform the simulation and focus on the results in the 2D case.
- **DBR placement.**. The original paper did not specify how the DBR is placed below the Si core. We consider a standard quater-wavelength rule for this. 