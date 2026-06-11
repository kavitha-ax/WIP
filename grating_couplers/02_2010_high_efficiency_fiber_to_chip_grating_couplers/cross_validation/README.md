# Cross-validation — etch-depth / material sensitivity calibration

The primary digital twin (the root `verification.json` / `validation.json` /
`results.json`) reproduces the paper's best design at its **nominal** inputs:
peak coupling efficiency, both bandwidths, and the λc(Λ, DC) topology all match.
The one residual is a uniform **+67 nm red-shift of the central wavelength** at
the paper's nominal 70 nm etch.

Vermeulen 2010 has no second *published* FDTD engine to compare against, so this
folder is a different kind of independent check: instead of tool-vs-tool, it
**attributes the residual** with a single-point sensitivity sweep. It is kept
separate from the per-stage validation on purpose so it is not re-run / re-shown
every time `validate.py` runs.

## What it does

Six single-point FDTD sims at Λ = 690 nm, DC = 35%, every other parameter held
fixed (`gen_calibration.py`):

| case | change vs reference | effect on λc |
|---|---|---|
| A_ref | cSi Palik, aSi 3.48, SiO₂ Palik, fluid 1.46, etch 70 nm | baseline |
| B | c-Si → Li1993_293K | ≈ 0 nm |
| C | c-Si → Green2008_Lossless | ≈ 0 nm |
| D | a-Si index 3.48 → 3.30 | small (few nm) |
| **E** | **etch 70 → 100 nm** | **dominant — closes the offset** |
| F | index fluid 1.46 → 1.40 | small (few nm) |

The phase-matching relation (paper Sec. 2: `λc = Λ·(n_eff − sinθ)`; cladding-
corrected `λc = Λ·(n_eff − n_c·sinθ)`) ties λc to the grating effective index,
which the etch depth sets. All material-index knobs move λc by **< ~3 nm** each; a
single ~30 nm increase in the **effective etch depth** (70 → 100 nm, well within
DUV pilot-line sidewall-slope / native-oxide / process tolerance) collapses the
offset to **+3 nm** on its own.

This is a **documented calibration of an unobservable process parameter**, *not*
a claim that the fabricated device had a 100-nm etch. λc is the only KPI it
moves materially; peak CE and the bandwidths are essentially unchanged.

## Files

| File | What it is |
|---|---|
| `calibration.json` | Cached six-case results + the gating checks (calibrated λc within ±10 nm of the paper; etch is the dominant knob). |
| `gen_calibration.py` | Regenerates the six cloud sims (costs FlexCredits). Imports only `gc_fdtd` / `gc_specs`. |
| `cross_validate.py` | Replay-only runner: prints the sensitivity table and checks the two gates. |

## Run

```bash
python cross_validation/cross_validate.py        # replay (no cloud)
python cross_validation/gen_calibration.py        # regenerate the six sims (cloud)
```
