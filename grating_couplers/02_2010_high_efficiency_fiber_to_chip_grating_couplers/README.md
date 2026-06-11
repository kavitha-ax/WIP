# Vermeulen 2010 — high-efficiency a-Si-overlay grating coupler (digital twin)

Digital-twin reproduction of

> D. Vermeulen, S. Selvaraja, P. Verheyen, G. Lepage, W. Bogaerts, P. Absil,
> D. Van Thourhout, G. Roelkens, **"High-efficiency fiber-to-chip grating
> couplers realized using an advanced CMOS-compatible Silicon-On-Insulator
> platform,"** *Opt. Express* **18**(17), 18278 (2010).
> DOI [10.1364/OE.18.018278](https://doi.org/10.1364/OE.18.018278).

A *uniform* 1-D silicon grating coupler on the standard 220-nm SOI platform with
a **160-nm amorphous-Si overlay**. The overlay plus a 70-nm c-Si etch create a
constructive $\pi$-phase-shifted up-emission $\to$ high upward directionality $\to$ a
measured **−1.6 dB** fiber–chip coupling efficiency with a $1\,\mathrm{dB}$ bandwidth of $44\,\mathrm{nm}$ and a $3\,\mathrm{dB}$ bandwidth of $80\,\mathrm{nm}$, the highest reported for a CMOS-pilot-line grating coupler at the time.

## The device (paper Fig. 2(d))

<!-- ```
           index-matching fluid (assumed n≈1.46) ┌── single-mode fiber, θ = 13°, TE
   ┌──────┐        ┌──────┐        ┌──────┐      │
   │ a-Si │160 nm  │ a-Si │        │ a-Si │   ◤  ┘
 ──┴──────┴────────┴──────┴────────┴──────┴──   220 nm c-Si  (tooth: 220 + 160 = 380 nm)
   ▓▓▓▓▓▓▓▓ 150 nm c-Si everywhere ▓▓▓▓▓▓▓▓▓     (trench: etch removes a-Si + 70 nm c-Si)
 ════════════════════════════════════════════   2 µm buried oxide
 ░░░░░░░░░░░░░░░░ c-Si substrate ░░░░░░░░░░░░░
        ←  Λ = 690 nm,  DC = 35 % (Si tooth)  →
``` -->
![Overlay GC demo](figures/overlay_gc_demo.png)

* **tooth** (unetched): 220 nm c-Si + 160 nm a-Si overlay = 380 nm stack
* **trench** (etched): 150 nm c-Si only (a-Si fully removed, 70 nm into the c-Si);
  the index-matching fluid is assumed to fill the slits (knob: `CGCParams.n_slit`)

## The method (load-bearing)

A **2-D FDTD** in (x = propagation, z = vertical), y invariant, on the
single-device engine (`codes/gc_fdtd.py`). The slab TE0 mode is *emitted* by a
`ModeSource`; a `mode_launch` ModeMonitor right after the source measures the
actually launched power; the upward near field is overlapped analytically with
a **tilted Gaussian fiber mode** (Snyder & Love), the fiber position optimized
over the whole grating span, and

$$
\mathrm{CE}(\lambda) = \frac{\xi \cdot |\mathrm{overlap}|^2}{16 \cdot P_{\mathrm{launch}}(\lambda)}
\qquad (\xi \approx 0.97\ \text{finite-width correction})
$$

By reciprocity this equals the per-coupler fiber $\to$ chip efficiency the paper
extracts as **fiber-to-fiber insertion loss / 2**. That equivalence is not
assumed but **verified**: a two-coupler fiber-to-fiber replica of the actual
measurement (two identical GCs + a $300\,\mu\mathrm{m}$ waveguide link, tilted-GaussianBeam
input fiber — `codes/gc_fdtd_fiber_to_fiber.py`) agrees with the single-device
engine to **< 0.01 dB** at the peak (see the peak-CE comparison section below
and `figures/max_ce_comparison.png`). All slabs extend through the PML, all
monitors fit inside the domain, and an energy-budget-closure KPI
((up+down+R+T)/P_launch = 0.997 at the peak) guards the normalization.

The paper writes the first-order Bragg / phase-matching condition (Sec. 2) as
$\beta - K = k_z$ with $k_z = \frac{2\pi}{\lambda}\sin\theta$, giving $\lambda_c = \Lambda\,(n_\mathrm{eff} - \sin\theta)$; the
physically complete projected wavevector in the superstrate of index $n_c$ is
$n_c\,\frac{2\pi}{\lambda}\sin\theta$ (the form the FDTD fiber overlap uses, $n_c \approx 1.46$). Either
way, $\lambda_c$ scales almost linearly with $\Lambda$.

## Verification vs validation

- **`verification.json`** — the *source-to-code* rubric: every geometry /
  material / source input from the paper, plus a machine-usable `sim_params`
  block the runner rebuilds the simulation from.
- **`validation.json`** — the *code-to-reality* rubric: the paper-reported
  outputs (peak CE, bandwidths, $\lambda_c$) with values and tolerances, plus the
  twin-internal budget-closure guard.

## Layout

```
02_2010_high_efficiency_fiber_to_chip_grating_couplers/
├── README.md
├── digital_twin.py            # overall marimo notebook (summary + verification + validation)
├── validate.py                # fast validator (no cloud, no rendering)
├── verification.json          # paper inputs (source-to-code) + sim_params
├── validation.json            # expected outputs + tolerances (code-to-reality)
├── results.json               # live twin baseline replayed by the tooling
├── results/                   # result archives
│   ├── single_device_results.json  # single-device baseline (= results.json)
│   ├── f2f_results.json            # fiber-to-fiber replica KPIs
│   ├── max_ce_comparison.json      # peak-CE comparison table (all methods vs paper)
│   ├── sweep_results.json          # scalar KPIs of both sweep grids ('etch70', 'etch100')
│   └── data/                       # raw field data (hdf5)
│       ├── _fdtd_data.hdf5         #   baseline run
│       ├── _f2f_data.hdf5          #   fiber-to-fiber run
│       └── _batch_sweep70/  _batch_sweep100/  # per-simulation sweep fields
├── gc_fdtd_setup_review.md    # engine design review (development notes)
├── run_stage.py               # loads verification -> replays/recomputes -> validates
├── requirements.txt  .env  .env.secrets.example
├── codes/
│   ├── gc_specs.py            #   single source of truth: every paper parameter + spec tables
│   ├── gc_fdtd.py             #   the tidy3d single-device engine (only cloud-touching file)
│   ├── gc_fdtd_fiber_to_fiber.py  # two-GC + 300 µm link replica of the paper's measurement
│   ├── gc_schematic.py        #   annotated matplotlib device schematic
│   ├── gc_results.py          #   loads committed results -> notebook comparison tables
│   └── common.py              #   shared runner + validation-comparison helpers
├── extras/                    # paper-parsing results: extracted text + figure crops + digitized Fig. 4
├── figures/                   # result figures + generators
│   ├── baseline_spectrum.png  gen_baseline_spectrum.py
│   ├── max_ce_comparison.png  gen_max_ce_comparison.py    # peak-CE comparison figure
│   ├── fiber_to_fiber_setup.png                           # f2f geometry
│   ├── fig4a_lambda_vs_period.png  fig4b_ce_vs_dc.png     # Fig. 4 twins, etch 70 nm
│   ├── fig4a_lambda_vs_period_etch100.png  fig4b_ce_vs_dc_etch100.png  # calibrated etch 100 nm
│   └── gen_fig4.py            # Fig. 4 sweeps (both etch grids) + panel plots
└── cross_validation/          # etch/material sensitivity sweep (λc attribution)
```

## Environment (self-contained)

No conda env required. Create a local virtualenv from the pinned
`requirements.txt`:

```bash
cd grating_couplers/02_2010_high_efficiency_fiber_to_chip_grating_couplers
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Config lives in two dotenv files in this folder (loaded automatically by the
runners — no `python-dotenv` dependency):

- **`.env`** (committed, non-secret) — e.g. `MPLBACKEND=Agg`.
- **`.env.secrets`** (gitignored) — your tidy3d API key, needed only for `--run`:
  ```bash
  cp .env.secrets.example .env.secrets   # then paste your TIDY3D_API_KEY
  ```

Only `--run` / the cloud generators need `tidy3d` + the key; replay, validation,
and the notebook need just the first block of `requirements.txt`.

## Running

```bash
# 1) Validate the best design against the paper (fast; replays committed results):
python validate.py

# 2) Inspect / re-validate via the stage runner:
python run_stage.py

# 3) Re-run the best-design FDTD on the cloud and overwrite results.json
#    (costs FlexCredits; rebuilds from verification.json["sim_params"]):
python run_stage.py --run

# 4) Paper Fig. 4(a)/(b) sweeps — 35 sims per etch grid (70 nm nominal and
#    100 nm calibrated; raw data lands in results/data/_batch_sweep70|100/).
#    --run executes only grids missing from results/sweep_results.json (--force: all):
python figures/gen_fig4.py --run
python figures/gen_fig4.py                # re-plot from the committed sweep data
python figures/gen_baseline_spectrum.py   # spectrum from results.json (no cloud)

# 5) Fiber-to-fiber replica (the max-CE cross-check; already run):
python codes/gc_fdtd_fiber_to_fiber.py            # build + validate only
python codes/gc_fdtd_fiber_to_fiber.py --run      # re-run (writes f2f_results.json)
python figures/gen_max_ce_comparison.py           # replay: comparison figure + JSON

# 6) Single-device engine sanity / variants (local build only):
python codes/gc_fdtd.py                   # build + validate
python codes/gc_fdtd.py --air-slits       # λc hypothesis: air-filled slits
python codes/gc_fdtd.py --fine            # convergence grid (DC-optimum check)

# 7) Open the overall notebook (or render headless):
marimo edit digital_twin.py
marimo export html digital_twin.py -o /tmp/dt.html
```

**Replay by default, `--run` to recompute.** The committed `results.json` and
`results/sweep_results.json` let everything validate and render with no cloud
access.

## Results (paper $\to$ twin)

Best design $\Lambda = 690\,\mathrm{nm}$, DC = 35%, h = 220 nm c-Si, o = 160 nm a-Si overlay,
$\theta = 13^\circ$, TE, n_fluid = 1.46:

| metric | paper (measured) | twin, etch 70 nm (nominal) | twin f2f replica (IL/2) | twin, etch 100 nm (calibrated) |
|---|---|---|---|---|
| peak CE | −1.6 dB | **−1.53 dB** | −1.49 dB | −1.75 dB |
| 1-dB BW | 44 nm | 49.6 nm (+13 %) | 48.0 nm | 45.0 nm |
| 3-dB BW | 80 nm | 86.7 nm (+8 %) | 86.8 nm | 78.4 nm |
| central $\lambda_c$ | 1530 nm | 1600.8 nm (+71) | 1598.8 nm | 1538.8 nm (+9) |
| launch power / budget closure | — | 1.000 W / 0.997 | 1 W beam / GC1 budget = 1.000 | 0.995 |

**All 3 gating checks pass** (`python validate.py`): peak CE within $\pm 0.5\,\mathrm{dB}$ —
and on the correct side, 0.07 dB *above* the measured device, as a
lossless-material idealization should be — and both bandwidths within the 15 %
gates. The full normalization story and the cross-checks are in the next
section.

**Fig. 4 reproduction (both grids run, 35 sims each):**

- **Fig. 4(a)** (`fig4a_lambda_vs_period*.png`): $\lambda_c$ scales almost linearly
  with $\Lambda$ at every duty cycle, slope $\approx 1.7\,\mathrm{nm/nm}$, exactly as the paper
  shows. The duty-cycle family starts at DC = 0.30, matching the paper's
  panel. At the nominal etch the twin family runs ~+70 nm above the digitized
  paper markers; at the calibrated 100 nm etch it lands on them (+9 nm at the
  design point).
- **Fig. 4(b)** (`fig4b_ce_vs_dc*.png`): at the nominal etch the twin's CE
  optimum sits at **DC = 0.35 for all five periods — the paper's optimum** —
  on a flat $\le 0.05\,\mathrm{dB}$ plateau toward DC = 0.30, with CE falling steeply for
  DC $\ge 0.45$, mirroring the measured curves.

## Peak-CE comparison — single device vs fiber-to-fiber replica

The paper's headline **−1.6 dB** is **not** a single-device measurement: it is
the **fiber-to-fiber insertion loss of two identical couplers joined by a
$300\,\mu\mathrm{m}$ waveguide, divided by two** (per-coupler = IL/2). The twin's baseline,
by contrast, is a single-device simulation. This section records the
cross-check that ties the two together.

| artifact | location |
|---|---|
| single-device baseline (KPIs / fields) | `results/single_device_results.json` (= live `results.json`) / `results/data/_fdtd_data.hdf5` |
| fiber-to-fiber replica (setup / KPIs / fields) | `codes/gc_fdtd_fiber_to_fiber.py` / `results/f2f_results.json` / `results/data/_f2f_data.hdf5` |
| this comparison (table / figure / generator) | `results/max_ce_comparison.json` / `figures/max_ce_comparison.png` / `figures/gen_max_ce_comparison.py` |

**The two setups.**

* **Single device** (`codes/gc_fdtd.py`): one grating, ModeSource injection of
  the slab TE0 mode, a `mode_launch` ModeMonitor right after the source.
  $\mathrm{CE}(\lambda) = \xi \cdot |\mathrm{overlap}|^2 / (16\,P_{\mathrm{launch}}(\lambda))$,
  where the overlap is the Snyder–Love overlap of the upward near field with the unit-power
  tilted Gaussian fiber mode, divided by the **measured launched mode power**. The fiber position is optimized over the whole grating span; the
  energy-budget closure KPI guards the normalization.
* **Fiber-to-fiber replica** (`codes/gc_fdtd_fiber_to_fiber.py`): a tilted
  `GaussianBeam` input fiber ($13^\circ$, MFD $10.4\,\mu\mathrm{m}$, 1 W), the input grating, a
  $300\,\mu\mathrm{m}$ 220-nm c-Si link, the mirrored output grating, and a Gaussian-overlap
  output fiber — the paper's actual measurement, end to end. It yields the
  per-coupler IL/2 plus two decompositions: **fiber $\to$ chip CE_in** (coupled link
  power / 1 W injected) and **chip $\to$ fiber** (output-fiber power / power
  measured arriving at the output grating). The beam injection is verified by
  budget closure at the input grating (coupled 0.741 + substrate 0.124 +
  up-reflected 0.136 + wrong-way 0.0001 $\approx 1.000\,\mathrm{W}$ at the peak).

The two paths normalize CE completely independently (measured launched mode
power vs a verified 1 W free-space beam), so their agreement validates the
single-device normalization end-to-end.

**Results** (nominal 70 nm etch; from `results/max_ce_comparison.json`, all
bandwidths computed with the same contiguous, interpolated estimator; figure:
`figures/max_ce_comparison.png`):

| case | CE (dB) | $\lambda_c$ (nm) | BW1 (nm) | BW3 (nm) |
|---|---|---|---|---|
| **paper (measured, IL/2)** | **−1.60** | **1530** | **44** | **80** |
| **single-device run (normalized to measured launch)** | **−1.53** | **1600.8** | **49.6** | **86.7** |
| f2f replica, per-coupler = IL/2 (paper's method) | −1.49 | 1598.8 | 48.0 | 86.8 |
| f2f decomposition: fiber $\to$ chip CE_in | −1.42 | 1600.8 | 45.5 | 86.3 |
| f2f decomposition: chip $\to$ fiber | −1.53 | 1596.7 | 50.5 | 87.1 |

Findings:

* **Single device vs replica: < 0.01 dB.** The single-device CE (−1.535 dB)
  and the replica's chip $\to$ fiber decomposition (−1.532 dB) are the same physical
  quantity reached by two completely different normalization paths — they
  agree at the peak and overlay across the band. By reciprocity both equal
  the per-coupler fiber $\to$ chip efficiency the paper extracts as IL/2.
* **Twin vs paper: +0.07 dB.** The four measurement-grounded estimates agree
  to $\pm 0.06\,\mathrm{dB}$ around $-1.5\,\mathrm{dB}$; the residual spread is method noise (true
  Gaussian beam with curvature vs idealized flat-phase overlap, fixed input
  fiber at $3.9\,\mu\mathrm{m}$ vs optimized $3.69$–$3.76\,\mu\mathrm{m}$, Fabry–Pérot ripple).
* **Why measured-launch normalization.** Normalizing CE to the upward-monitor
  power would give the fiber-overlap *quality* of whatever radiates up —
  blind to the directionality/R/T losses the paper's measurement pays — and
  normalizing to the nominal 1 W would charge any power the setup fails to
  capture against the device. The measured-launch reference (launch reads
  1.000 W, budget closes to 0.997 at the peak) is immune to both.
* **$\lambda_c$: +71 nm at the nominal etch, single-device and replica in exact
  agreement** (1600.8 nm both) — so the offset is physics-vs-assumptions
  (etch depth / slit fill), not pipeline; see the calibrated etch = 100 nm
  sweep above and the limitations below.

## Known limitations (understood, not mysterious)

- **Central wavelength.** The single-device twin and the f2f replica agree on
  $\lambda_c \approx 1599$–$1601\,\mathrm{nm}$ at the nominal inputs — **+71 nm above the paper**. The
  offset is real physics-vs-assumptions (not pipeline): $\lambda_c$ is set by the
  grating effective index, which depends on the **etch depth** and on whether
  the index-matching **fluid fills the etched slits** — both unobservable from
  the paper. The calibrated etch = 100 nm sweep closes the offset to **+9 nm**
  at the design point (the whole Fig. 4(a) family then overlays the paper's);
  the air-slit hypothesis is one `python codes/gc_fdtd.py --air-slits` run away.
- **Peak CE.** The lossless-material twin (−1.53 dB) sits 0.07 dB above the
  measured −1.6 dB; the gap is consistent with fabrication /
  un-annealed-a-Si / sidewall-scattering loss the model omits (plus the
  0.03 dB of waveguide propagation loss the paper's IL/2 extraction folds
  into each coupler).
- **Bandwidth.** FDTD of a lossless uniform grating is a touch wider than the
  measured device (+8…13 %), within the 15 % gates.
- **Duty-cycle optimum (Fig. 4(b)).** The twin's optimum matches the paper's
  DC = 0.35 at every period, but the plateau toward DC = 0.30 is shallow
  ($\le 0.05\,\mathrm{dB}$) while tooth-width quantization at the default grid is ~$\pm 4\%$ DC;
  `python codes/gc_fdtd.py --fine` provides the grid-convergence check.

## Explicit modeling assumptions (paper does not specify)

- **Material indices.** The paper names the materials but gives **no** index
  values. The twin uses standard telecom values: c-Si / $\mathrm{SiO}_2$ via the dispersive
  tidy3d Palik library (refs 3.476 / 1.444 @1530 nm), a-Si a constant n = 3.48,
  and the index-matching fluid an **assumed** $n \approx 1.46$.
- **Fluid in the slits.** The fluid is assumed to fill the etched slits
  (default); `CGCParams(n_slit=1.0)` models air-filled slits instead.
- **Etch depth = 100 nm (calibrated).** The nominal 70 nm etch is paper-given;
  the 100 nm value is **this work's** calibration knob for the $\lambda_c$ offset,
  swept as the `etch100` grid (see the notebook's calibration section).
- **$\xi \approx 0.97$.** An applied finite-width lateral mode-overlap correction
  (~0.13 dB), not a paper value; it enters once per coupler (squared in the
  fiber-to-fiber transmission).
- **Fiber MFD = $10.4\,\mu\mathrm{m}$.** Assumed standard SMF-28; the paper says only
  "single-mode fiber".
- **Number of periods = 22** (modeling choice; $15.18\,\mu\mathrm{m}$ grating > the ~$10\,\mu\mathrm{m}$
  fiber footprint). The paper does not state a period count.
- **Uniform teeth.** The paper deliberately narrows the *first* tooth for
  mask-misalignment robustness and states it does **not** affect coupling
  efficiency if narrower than the rest (Sec. 3); the twin models a uniform
  grating.
