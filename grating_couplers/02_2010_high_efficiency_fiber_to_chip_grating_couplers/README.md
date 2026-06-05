# Vermeulen 2010 — high-efficiency a-Si-overlay grating coupler (digital twin)

Digital-twin reproduction of

> D. Vermeulen, S. Selvaraja, P. Verheyen, G. Lepage, W. Bogaerts, P. Absil,
> D. Van Thourhout, G. Roelkens, **"High-efficiency fiber-to-chip grating
> couplers realized using an advanced CMOS-compatible Silicon-On-Insulator
> platform,"** *Opt. Express* **18**(17), 18278 (2010).
> DOI [10.1364/OE.18.018278](https://doi.org/10.1364/OE.18.018278).

A *uniform* 1-D silicon grating coupler on the standard 220-nm SOI platform with
a **160-nm amorphous-Si overlay**. The overlay plus a 70-nm c-Si etch create a
constructive π-phase-shifted up-emission → high upward directionality → a
measured **−1.6 dB** fiber–chip coupling efficiency with an **80 nm** 3-dB
bandwidth, the highest reported for a CMOS-pilot-line grating coupler at the time.

## The device (paper Fig. 2(d))

```
           index-matching fluid (assumed n≈1.46) ┌── single-mode fiber, θ = 13°, TE
   ┌──────┐        ┌──────┐        ┌──────┐      │
   │ a-Si │160 nm  │ a-Si │        │ a-Si │   ◤  ┘
 ──┴──────┴────────┴──────┴────────┴──────┴──   220 nm c-Si  (tooth: 220 + 160 = 380 nm)
   ▓▓▓▓▓▓▓▓ 150 nm c-Si everywhere ▓▓▓▓▓▓▓▓▓     (trench: etch removes a-Si + 70 nm c-Si)
 ════════════════════════════════════════════   2 µm buried oxide
 ░░░░░░░░░░░░░░░░ c-Si substrate ░░░░░░░░░░░░░
        ←  Λ = 690 nm,  DC = 35 % (Si tooth)  →
```

* **tooth** (unetched): 220 nm c-Si + 160 nm a-Si overlay = 380 nm stack
* **trench** (etched): 150 nm c-Si only (a-Si fully removed, 70 nm into the c-Si)

## The method (load-bearing)

A **2-D FDTD** in (x = propagation, z = vertical), y invariant. The slab TE0 mode
is *emitted* by a `ModeSource` (output-coupling configuration); the upward near
field is overlapped analytically with a **tilted Gaussian fiber mode**
(Snyder & Love overlap integral) in post — a tilted Gaussian *input* is
impossible in 2-D, so the twin emits + overlaps instead. The 2-D reduction is
justified because the width (15 µm) ≫ height (~0.4 µm)/λ (cf. Taillaert et al.
[ref 2]); a small **applied finite-width mode-overlap correction ξ ≈ 0.97**
(~0.13 dB) approximates the residual finite-width effect — this is a *modeling*
factor, **not** a paper-reported value. (The paper does **not** state which
numerical method or tool it used; it reports "around 80 % coupling efficiency
according to simulations", Sec. 2 / ref [9].)

The paper writes the first-order Bragg / phase-matching condition (Sec. 2) as
`β − K = k_z` with `k_z = (2π/λ)·sinθ`, giving `λc = Λ·(n_eff − sinθ)`; the
physically complete projected wavevector in the superstrate of index `n_c` is
`n_c·(2π/λ)·sinθ` (the form the FDTD fiber overlap uses, `n_c ≈ 1.46`). Either
way, λc scales almost linearly with Λ.

## Verification vs validation

Following the repository's V&V split (this paper is a single design — one best
operating point + the Fig. 4 parameter sweeps — so the twin is a **single
stage**, with its rubric files at the folder root):

- **`verification.json`** — the *source-to-code* rubric: every geometry /
  material / source input from the paper, plus a machine-usable `sim_params`
  block the runner rebuilds the simulation from.
- **`validation.json`** — the *code-to-reality* rubric: the paper-reported
  outputs (peak CE, bandwidths, λc, directionality) with values and tolerances.

## Layout

```
02_2010_high_efficiency_fiber_to_chip_grating_couplers/
├── README.md
├── digital_twin.py          # overall marimo notebook (summary + verification + validation + paper figures)
├── validate.py              # fast validator (no cloud, no rendering)
├── verification.json        # paper inputs (source-to-code) + sim_params
├── validation.json          # expected outputs + tolerances (code-to-reality)
├── results.json             # stored twin outputs (replayed by default)
├── run_stage.py             # loads verification -> replays/recomputes -> validates
├── requirements.txt  .env  .env.secrets.example
├── codes/                   # shared Python modules
│   ├── gc_specs.py          #   single source of truth: every paper parameter + spec tables
│   ├── gc_fdtd.py           #   the tidy3d engine (ONLY file that touches the cloud)
│   ├── gc_schematic.py      #   annotated matplotlib device schematic
│   ├── gc_results.py        #   loads committed results -> notebook comparison tables
│   └── common.py            #   shared runner + validation-comparison helpers
├── extras/                  # paper-parsing results: extracted text + figure crops + digitized Fig. 4
├── figures/                 # cached result figures (PNG) + sweep data + the gen_*.py generators
└── cross_validation/        # etch-depth / material sensitivity calibration (explains the λc offset)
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

# 4) Regenerate the figures (cloud for the Fig. 4 sweep; replay for the spectrum):
python figures/gen_fig4.py --run          # 2 x 30 sims -> sweep_results.json + PNGs
python figures/gen_fig4.py                # re-plot from the committed sweep data
python figures/gen_baseline_spectrum.py   # spectrum from results.json (no cloud)

# 5) Etch-depth / material calibration (explains the central-wavelength offset):
python cross_validation/cross_validate.py        # replay (no cloud)
python cross_validation/gen_calibration.py        # regenerate the six sims (cloud)

# 6) Open the overall notebook (or render headless):
marimo edit digital_twin.py
marimo export html digital_twin.py -o /tmp/dt.html
```

**Replay by default, `--run` to recompute.** The committed `results.json` /
`sweep_results.json` / `calibration.json` let everything validate and render
instantly with no cloud access; `--run` (and the `gen_*.py` generators) are the
only paths that import `tidy3d` / need the API key.

## Results (paper → twin)

Best design Λ = 690 nm, DC = 35 %, h = 220 nm c-Si, e = 70 nm etch,
o = 160 nm a-Si overlay, θ = 13°, TE, n_fluid = 1.46:

| metric | paper | twin (etch 70 nm) | twin (etch 100 nm) |
|---|---|---|---|
| peak CE | −1.6 dB (measured); ~80 % ≈ −1.0 dB (paper's own sim) | −1.17 dB | −1.25 dB |
| 1-dB BW | 44 nm | 47.9 nm | 43.8 nm |
| 3-dB BW | 80 nm | 83.3 nm | 75.8 nm |
| central λc | 1530 nm | 1596.7 nm (+67) | 1532.9 nm (+3) |
| optimal DC | 35 % | 0.30–0.35 (flat) | 0.30 (best); DC=35% within ≤0.04 dB |

(etch=70 nm column from `results.json`, spectral window 250 nm; etch=100 nm
column from `cross_validation/calibration.json` case E, window 350 nm to keep all
six calibration peaks on-band. The two windows differ in spectral sampling, so the
bandwidth values carry a ~1–2 nm sampling difference — not a physical one; at a
matched 350 nm window the etch=70 baseline is 46.7/81.7 nm, so the
etch=70 → 100 narrowing trend holds either way.)

Peak CE and both bandwidths pass at the paper's nominal inputs (**3/3 gating
checks**). λc is informational at the nominal etch and gated at the calibrated
etch in `cross_validation/`. The twin's peak CE (76.5 %) sits between the paper's
measured −1.6 dB (69 %) and its own simulated upper limit (~80 %, Sec. 2). The
twin's duty-cycle optimum sits at DC ≈ 0.30 — one step below the paper's 0.35 —
on a flat plateau (DC = 35 % is within ≤0.04 dB of the best point); see the known
limitation below.

## Known limitations (understood, not mysterious)

- **Central wavelength.** The +67 nm shift at the nominal 70 nm etch is set by
  the grating effective index, which depends on the etch depth — unobservable
  from the paper. A single-point sensitivity sweep shows every material-index
  knob moves λc by **≤ ~3 nm**, while opening the etch to **100 nm** (within DUV
  pilot-line process tolerance) closes the offset to **+3 nm**. Documented as a
  calibration of an unobservable parameter, *not* a claim about the fabricated
  device's etch (`cross_validation/`).
- **Peak CE.** The paper's −1.6 dB is a *measured* per-coupler insertion loss
  (carries fabrication / un-annealed-a-Si / sidewall-scattering loss). The
  lossless-material twin (−1.17 dB / 76.5 %) sits between that and the paper's
  *own* simulated upper limit (~80 %, ≈ −1.0 dB, Sec. 2), within ±0.5 dB of the
  measured value.
- **Duty-cycle optimum (Fig. 4(b)).** The paper's CE(DC) curves peak at
  **DC = 35 %**; the twin's peak sits one duty-cycle step lower, at **DC = 0.30**
  (calibrated etch, every period) or flat across 0.30–0.35 (nominal etch). The
  maximum is very flat — CE at DC = 35 % is within **≤ 0.04 dB** of the twin's best
  point — so the location is poorly constrained by the lossless model. The ~0.05
  shift is the same lossless/idealized-material limitation as the peak-CE offset
  (the duty cycle tunes the directionality balance, shifted slightly by the assumed
  a-Si index / lossless c-Si / etch depth). It is **not** a duty-cycle-convention
  error (the twin's DC is the unetched-Si tooth fraction, as in the paper) and not
  a fit. The sweep is run down to DC = 0.25 so the turnover is visible.
- **Bandwidth.** FDTD is a touch wider than the measured device (a generic,
  expected difference), within 15 %.

## Explicit modeling assumptions (paper does not specify)

- **Material indices.** The paper names the materials but gives **no** index
  values. The twin uses standard telecom values: c-Si / SiO₂ via the dispersive
  tidy3d Palik library (refs 3.476 / 1.444 @1530 nm), a-Si a constant n = 3.48,
  and the index-matching fluid an **assumed** n ≈ 1.46. The material/etch
  calibration shows every index knob moves λc by < ~3 nm.
- **ξ ≈ 0.97.** An applied finite-width lateral mode-overlap correction (~0.13 dB),
  not a paper value. The bare 2-D efficiency (~79 %, −1.03 dB) already matches the
  paper's ~80 % simulation; ξ brings it toward the measured value.
- **Fiber MFD = 10.4 µm.** Assumed standard SMF-28; the paper says only
  "single-mode fiber".
- **Number of periods = 22** (modeling choice; 15.18 µm grating > the ~10 µm fiber
  footprint). The paper does not state a period count.
- **Uniform teeth.** The paper deliberately narrows the *first* tooth for
  mask-misalignment robustness and states it does **not** affect coupling
  efficiency if narrower than the rest (Sec. 3); the twin models a uniform grating.
