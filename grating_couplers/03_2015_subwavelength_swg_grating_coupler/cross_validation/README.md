# Cross-validation — a second, independent solver

The primary digital twin (`stage_0 … stage_4`) is built in **tidy3d**. This
folder holds an **independent** reproduction in **fdtdx** (a JAX/GPU,
uniform-grid FDTD) plus an explicit-microstructure method check. The point is to
guard against engine-specific bugs in the primary twin: a different solver, a
different mesh strategy, and a separate code path should land on the same
physics.

It is kept **separate from the per-stage validation on purpose** — the fdtdx run
needs a GPU pod, so re-running it with every `validate.py` would be slow and
wasteful. The numbers are cached and checked here.

## Files

| File | What it is |
|---|---|
| `cross_validation.json` | Cached fdtdx efficiencies per stage + the tidy3d/paper references and the agreement tolerance. |
| `cross_validate.py` | Replay-only runner: checks `|fdtdx − tidy3d|` and `|fdtdx − paper|` ≤ 0.5 dB per stage (pulls the tidy3d value live from `../stage_*/results.json`). |
| `swg_gc_fdtdx.py` | The full, parametrized fdtdx marimo notebook that produced the numbers (build a scene per stage, run KPIs, sweep figures). Needs a GPU pod / fdtdx install to run live. |
| `explicit_microstructure_result.json` | Full explicit (non-homogenized) FDTD of the uniform-10° stage — a *method* check, not the paper's method. |

## Run

```bash
python cross_validate.py
```

## Result

fdtdx reproduces all four stages within **±0.3 dB of the tidy3d twin** and within
**±0.5 dB of the paper** (CE −4.82 / −2.61 / −2.04 / −0.93 dB at voxel = 20 nm).

The explicit-microstructure run is a deliberate *negative* control: it shows that
Λ_SWG = 450 nm is **above** the back-reflection Bragg bound (~323 nm), so the real
SWG is not deeply subwavelength and exhibits strong back-reflection (~36 %) — a
physical effect that the isotropic scalar `n_SWG` homogenization (the paper's
method **and** the twin) cannot capture, and a likely contributor to the paper's
measured-vs-FDTD differences.
