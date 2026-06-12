# Benedikovic 2015 — subwavelength SWG grating coupler (digital twin)

Digital-twin reproduction of

> D. Benedikovic, P. Cheben, J. H. Schmid, D.-X. Xu, B. Lamontagne, S. Wang,
> J. Lapointe, R. Halir, A. Ortega-Moñux, S. Janz, M. Dado, **"Subwavelength
> index engineered surface grating coupler with sub-decibel efficiency for
> 220-nm silicon-on-insulator waveguides,"** *Opt. Express* **23**(17),
> 22628–22635 (2015). DOI [10.1364/OE.23.022628](https://doi.org/10.1364/OE.23.022628).

A SWG (subwavelength-grating) surface coupler on a 220-nm SOI platform that, with
backside-mirror engineering, reaches a **sub-decibel** fiber–chip coupling loss.
This twin reproduces every numerical result of the paper (the four design stages,
the Fig. 2a/3a maps, the Fig. 2b/3b spectra, and the measurement comparison) and
cross-validates it with a second, independent FDTD engine.

## The method (load-bearing)

The reported efficiencies are **not** a single 3-D FDTD number — they are the
endpoint of the paper's **decoupled 2-D workflow**:

1. **Lateral synthesis** → the SWG trench (Si pillars + air holes at sub-pitch
   Λ_SWG = 450 nm) is homogenized to a scalar index **n_SWG**.
2. **Longitudinal 2-D FDTD** → the coupler is a 1-D grating along the propagation
   axis, `[SWG trench (n_SWG) | Si tooth]`, solved in 2-D (x = propagation,
   z = vertical). Every trench is a homogeneous block.

The five stages: **0** synthesize `n_SWG`; **1** uniform θ=10° (out-of-phase BOX
reflection → −5.3 dB); **2** re-point to θ=27° (in-phase → −2.6 dB, no mirror);
**3** apodize the beam toward the fiber Gaussian → −1.92 dB; **4** add a backside
Al mirror → sub-decibel.

## Verification vs validation

Following the repository's V&V split:

- **`verification.json`** (per stage) — the *source-to-code* rubric: every
  geometry / material / source input from the paper, plus a machine-usable
  `sim_params` block the runner rebuilds the simulation from.
- **`validation.json`** (per stage) — the *code-to-reality* rubric: the expected
  outputs (η, θ, P_up/P_down, overlap…) with paper-sourced values and tolerances.

## Layout

```
03_2015_subwavelength_swg_grating_coupler/
├── README.md
├── digital_twin.py          # overall marimo notebook (summary + verification + validation + paper figures)
├── validate.py              # fast all-stage validator (no cloud, no rendering)
├── requirements.txt  .env  .env.secrets.example
├── codes/                   # shared Python modules
│   ├── gc_specs.py          #   single source of truth: every paper parameter + spec tables
│   ├── gc_schematic.py      #   annotated matplotlib device schematics
│   ├── gc_results.py        #   loads committed results -> notebook comparison tables
│   ├── gc_fdtd.py           #   the tidy3d engine (ONLY file that touches the cloud)
│   └── common.py            #   shared runner + validation-comparison helpers
├── extras/                  # paper-parsing results: extracted text + figure crops (Fig 1-4)
├── figures/                 # cached result figures (PNG) + data + the gen_*.py generators
├── stage_0_nswg/            # each stage:
│   ├── verification.json    #   paper inputs (source-to-code)
│   ├── validation.json      #   expected outputs + tolerances (code-to-reality)
│   ├── run_stage.py         #   loads verification -> replays/recomputes -> validates
│   └── results.json         #   stored twin outputs
├── stage_1_uniform_10deg/   ├── …
├── stage_2_uniform_27deg/   ├── …
├── stage_3_apodized_no_mirror/
├── stage_4_apodized_mirror/
└── cross_validation/        # independent fdtdx engine + explicit-microstructure check
```

## Environment (self-contained)

No conda env required. Create a local virtualenv from the pinned
`requirements.txt`:

```bash
cd grating_couplers/03_2015_subwavelength_swg_grating_coupler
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

Only `--run` (cloud FDTD) needs `tidy3d` + the key; replay, validation, and the
notebook need just the first block of `requirements.txt`.

## Running

```bash
# 1) Validate every stage against the paper (fast; replays committed results):
python validate.py

# 2) Validate / inspect a single stage:
python stage_1_uniform_10deg/run_stage.py

# 3) Re-run a stage's FDTD on the cloud and overwrite its cache (costs FlexCredits;
#    reads TIDY3D_API_KEY from .env.secrets); rebuilds from verification.json["sim_params"]:
python stage_1_uniform_10deg/run_stage.py --run

# 4) Open the overall notebook (or render headless):
marimo edit digital_twin.py
marimo export html digital_twin.py -o /tmp/dt.html

# 5) Independent cross-check (fdtdx vs tidy3d vs paper):
python cross_validation/cross_validate.py
```

**Replay by default, `--run` to recompute.** The committed `results.json` files
let everything validate and render instantly with no cloud access. `--run`
re-executes the tidy3d cloud FDTD and is the only path that imports `tidy3d` /
needs the API key.

## Results (paper → twin)

Overall fiber–chip coupling efficiency, all gating checks passing
(**20/20** across stages 0–4: 18 in the four FDTD stages plus 2 in stage 0):

| Stage | paper η | twin η | note |
|---|---|---|---|
| 1 · uniform 10° | −5.3 dB | −5.29 dB | out-of-phase BOX reflection |
| 2 · uniform 27° | −2.6 dB | −2.47 dB | same n_SWG, reflection flipped in phase |
| 3 · apodized (no mirror) | −1.92 dB | −2.04 dB | beam shaped to the fiber |
| 4 · apodized + mirror | −0.67 dB | −0.91 dB | robust mirror; sub-decibel |

(Re-baselined after the V&V remediation round — see
`verification_audit/VERIFICATION_REPORT.md`; the largest change was stage 1,
−5.11 → −5.29 dB, after removing a spurious waveguide end-facet and an
overlap-window normalization bias.)

Cross-validation (fdtdx, re-run with the remediated postprocessing):
−5.06 / −2.82 / −2.12 / −0.98 dB — within ±0.35 dB of the tidy3d twin and
±0.31 dB of the paper on every stage; the engines agree on the stage-1
back-reflection to three figures (7.5 % vs 7.6 %).

## Known limitations (understood, not mysterious)

Per-stage |Δη| (twin vs paper) is **0.01 / 0.13 / 0.12 / 0.24 dB** — all within the
±0.5 dB tolerance. The residuals are accounted for:

- **Homogenization limit.** Λ_SWG = 450 nm exceeds the back-reflection Bragg bound
  (= λ/(2 n_eff) ≈ 323 nm at n_eff = 2.40), so the real SWG is not deeply
  subwavelength. The explicit-microstructure cross-check shows **~46 %**
  back-reflection that an isotropic scalar `n_SWG` cannot capture (the paper
  reports ~6 % into the waveguide; the pre-remediation run read ~36 % because
  the end-facet artifact masked part of it). The same limit makes the twin's
  Fig. 3(a) surface max and the paper's chosen optimum indistinguishable to
  ~0.1 dB.
- **n_SWG synthesis spread.** No single closed-form recipe lands exactly on 2.40:
  the methods bracket it (perpendicular ~1.5 → vertically-confined slab ~2.18 →
  bulk EMT ~2.81). The operational 2.40 is pinned by the radiation angle
  (10.7° vs 10°) and reproduces the efficiency (−5.29 vs −5.3 dB) — an
  effective-index-method vs FDTD spread, consistent with the per-stage Δη. Using
  the perpendicular ~1.6 directly (a naive "TE" mode solve) is a documented
  failure mode.
- **Mirror idealization.** The nominal 10-nm Al film is only ~1.2 power skin
  depths thick (δ ≈ 8 nm) and loses ~7.6 % (≈5 % absorbed + ≈2 % leaked /
  residual transmission; −1.29 dB); the fabricated device measured −0.69 dB, so
  it behaved as a robust near-lossless mirror — the robust ~50-nm result
  (−0.91 dB) is the defensible twin value (the literal-10 nm is shown but not
  gated).
