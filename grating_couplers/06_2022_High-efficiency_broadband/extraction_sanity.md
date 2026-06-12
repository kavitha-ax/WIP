# Extraction sanity report (Step 2)

Pass criterion per plan: re-extract a figure only if axis-range / monotonicity / series-count sanity fails.
Existing `_data.json` files were inspected via the canonical key `series_points[].points[].x_value/y_value`.

| img | Fig | curves expected | curves found | x-range OK | y-range OK | peak λ / value | verdict |
|---|---|---|---|---|---|---|---|
| img-3  | 1c | 2 (Uniform, Apodized) | 2  | ✓ [1453, 1740] nm covers 1450–1650 | both 0–91 % | s0 peak 91% @1550 nm; s1 peak 89% @1583 nm | **reuse** — both series digitized, but Uniform/Apodized are NOT cleanly separated (paper has Uniform peak 73 %, Apodized 91 %); cross-check at 1550 nm only |
| img-5  | 3a | 2 (CE on left, L1_opt on right) | 2  | ✓ both span 0.1–0.7 μm | both 72–85, i.e. mapped onto **same y-axis** | s0 peak 85% @W2=0.30 μm (does not match either physical curve); s1 peak 84% @W2=0.49 μm (= paper's 84.3 % CE at W2=500 nm ✓) | **partial reuse** — only the CE curve is recoverable (s1); the L1_opt right-axis curve is contaminated |
| img-6  | 3b | 1 | 1  | ✓ 0.53–3.45 μm | 89–95 % | peak 95.3% @L2=2.99 μm | **reuse** — matches paper (94.9 % @ L2=3 μm) |
| img-7  | 3c | 1 | 1  | ✓ 35–54.5° | 66.6–78.7 % | peak 78.7% @ angle=43.9° | **reuse** — matches paper (79 % @ 45°) |
| img-8  | 3d | 2 | 2  | ✓ 1450–1650 nm | 0–0.8 fraction | s0 peak 80% @1554; s1 peak 80% @1559 | **reuse, but extractor cannot separate one-stage (73%) from two-stage (79%)** — only the envelope is captured |
| img-11 | 4b | 1 | 1  | ✓ 1460–1650 nm | 0–0.59 fraction | peak 59% @1600 nm | **reuse with caution** — paper claims 57 % @ 1550 nm; extracted peak λ is 50 nm to the red |
| img-19 | 6b | 1 | 1  | ✗ all points cluster at λ≈1454 nm | 0.08–0.39 | only edge data | **unextractable** — re-extraction also failed; the panel PNG is too small (12 KB) for the extractor. Use paper-stated headline numbers only (peak CE=47 %, BW=55 nm) |
| img-21 | 7b | 1 | 1  | ✓ 1450–1650 nm | 0–0.57 fraction | peak 57% @1547 nm | **reuse** — matches paper (57 %, 1550 nm) |
| img-22 | 8  | 7 (optimum + ±10 nm groove + ±20 nm groove + ±20 nm Si + ±20 nm etch) | 4 | ✓ 1465–1620 nm | 0–0.80 fraction | 4 peaks span 1545–1577 nm | **partial reuse** — re-extraction confirmed only 4 of 7 curves are separable; Si-thickness (±20 nm) and etch-depth (±20 nm) branches are absent. Cannot verify those tolerance claims from data |

## Spurious extractions

- `img-9_plot_data.json`: img-9 is Fig 3e, a field map, not a curve plot. The 5 "series" it contains are pixel-streak artefacts. **Discarded** from the verification pipeline.

## What this means for Step 6

Only the following spectra can be compared directly against the paper from extracted data:

- Fig 1c apodized (Uniform contaminated).
- Fig 3b second-taper L₂ sweep.
- Fig 3c focusing-angle sweep.
- Fig 7b HPW-4 spectrum.
- Fig 3d envelope only.
- Fig 8 four of seven tolerance curves.

Everything else has to fall back to the paper's headline scalars (peak CE, BW, λ_center).
