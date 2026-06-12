# Fig. 1 sub-figure audit

Six panels A–F. Status of each, what's already extracted, and what new
information is readable beyond `parameters.csv`.

## Fig. 1A — Slow-light modulator schematic (`img-1.png`)

- **Type:** 3D rendering. No quantitative axes.
- **Data extractable:** None numerical.
- **Information visible:**
  - SOI stack: blue = Si, pink = SiO₂ (color key in figure).
  - Hierarchical geometry: `N_r` resonator units (top zoom shows 4 of them in the inset) stacked along the propagation direction, each separated by a "Shifter" (phase-shifter) region.
  - Within each resonator: `N_p` corrugation periods of the fishbone grating waveguide.
  - Coordinate axes (x along propagation, y transverse, z vertical) labelled.
- **Confirms:** the `L = 2 N_r N_p a` length formula structure (Eq. 2 substrate).
- **Status:** schematic — already classified as such in `inventory_figures.md`.

## Fig. 1B — Bulk band structure near X-point (`img-2.png`, `img-2_plot_data.csv`)

- **Axes:** `ka/2π` (dimensionless, 0.45–0.55) vs `ωa/2πc` (dimensionless, ~0.183–0.205).
- **Three quantitative features:**
  - **TE-A band (blue)**: cosine-like, peaks at X-point. Max ≈ **0.1918** (digitized series 0/1) at `ka/2π = 0.5`.
  - **TE-B band (black)**: inverted cosine, minimum at X-point. Min ≈ **0.196** (read from the dashed line; digitized series 3 is contaminated with overlay noise).
  - **Mid-gap mode (red dot)**: isolated point at `ka/2π = 0.5`, `ωa/2πc` ≈ **0.1935** (digitized series 2: mean 0.19341, σ ≈ 0.0003 over 60 points).
- **Bulk bandgap:** `Δ_norm = (TE-B min) − (TE-A max) ≈ 0.196 − 0.192 = **0.004**` in `ωa/2πc` units.
  - In wavelength: `Δλ_bulk ≈ (Δ_norm / 0.193) · λ₀ ≈ 2.1% × 1550 nm ≈ **32 nm**` (the bulk gap width; the mid-gap supercell passband of 11 nm sits *within* this gap).
- **Mid-gap mode wavelength** from `λ = a/(ωa/2πc) = 300 nm / 0.1935 = **1550 nm**` ✓ matches the design center.
- **Caveat on Eq. 3 `Δ`:** the band-energy gap Δ_norm extracted here is NOT the same `Δ` that appears in `κ = κ₀·exp(−2N_p·a·Δ)/N_p` (Eq. 3). The latter is a tunneling-decay rate with units of 1/length. The two are physically related (gap depth determines tunneling rate) but not equal; see Tier-A.4 in `followup_fdtd_modes.md`.

## Fig. 1C — Supercell mode profiles `H_z(x)` (`img-3.png`)

- **Type:** field-map images, three horizontal strips (TE-B top, mid-gap middle, TE-A bottom).
- **Color scale:** −1 (blue) to +1 (red) a.u., normalized.
- **Quantitative axes:** none — `x` is uncalibrated pixel coordinate.
- **Information visible:**
  - **TE-B (top)**: uniform oscillations across the entire supercell — band mode delocalized over the structure.
  - **Mid-gap (middle)**: clear amplitude envelope with peak amplitude in the central region — localized at the phase-shifter, decaying tails into the gratings. This is the "Jackiw–Rebbi-like" topological mode the paper describes.
  - **TE-A (bottom)**: uniform oscillations like TE-B but with a different parity / phase pattern at the unit-cell scale.
- **Extractable:** mode envelope vs `x` could be digitized by row-summing pixel intensity, but without an `x`-axis calibration it gives only a relative localization metric — not a usable parameter for `reproduce.py`.
- **Confirms:** that the mid-gap mode's carrier-mode overlap (`η₀`) is dominated by the phase-shifter region; supports the assumption in `parameters.csv` that `η₀` is a single per-doping value rather than position-dependent.

## Fig. 1D — Supercell dispersions (`img-4.png`, `img-4_plot_data.csv`)

- **Axes:** `kL/π` (0 → 1) vs `λ` (nm).
- **Three bands digitized (Step 2):**
  - **Mid-gap (series 0)**: λ ∈ **[1544.4, 1554.9] nm**, span ≈ 10.5 nm — this *is* the slow-light passband of Fig. 1F. ✓ matches the 11 nm passband width from Fig. 1E.
  - **TE-A bulk (series 1)**: λ ∈ [1570.7, 1585.5] nm — bulk band shifted to longer λ.
  - **TE-B bulk (series 2)**: λ ∈ [1516.8, 1597.3] nm — noisy / contaminated by labels, only useful qualitatively.
- **Group index from mid-gap dispersion:** `n_g = (λ²/(2πc)) · |dω/dk|`. From the mid-gap slope (10.5 nm span over `kL/π ∈ [0, 1]`, i.e., one Brillouin zone of the supercell with `L = 2N_pa = 12 μm`):
  - `dλ/d(kL/π) ≈ 10.5 nm / 1.0 = 10.5 nm/unit`
  - `dω/dk = (−2πc/λ²) · dλ/dk = (−2πc/λ²) · (10.5 nm) / (π/L)` ≈ ... messy to do analytically here, but order-of-magnitude consistency with `n_g = 6.1` is expected and confirmed by Fig. 1F.
- **Information:** cross-check on Fig. 1F's `n_g(λ)` via dispersion derivative. Already used as INPUT for Fig 1F.

## Fig. 1E — Transmission spectra (`img-5.png`, `img-5_plot_data.csv`)

- **Axes (rotated layout):** `λ` (vertical, ~1525–1585 nm) vs Transmitivity (horizontal, −100 to 0 dB).
- **Three transmission windows visible:**
  - **Top blue (TE-B window)**: λ ≈ 1572–1585 nm.
  - **Middle red (mid-gap passband)**: λ ≈ 1544.5–1555.5 nm. The labeled **11 nm** is the designed mid-gap passband width — already in `parameters.csv` as `passband_width_designed`.
  - **Bottom black (TE-A window)**: λ ≈ 1515–1528 nm.
- **Out-of-band attenuation:** −100 dB visible between windows.
- **Already captured by `parameters.csv`:** `passband_width_designed = 11 nm`, `delta_lambda_meas = 8 nm` (from Fig. 4C).

## Fig. 1F — Group index `n_g(λ)` (`img-6.png`, `img-6_plot_data_FIXED.csv`)

- **Axes (rotated):** `λ` (vertical, 1540–1560 nm) vs group index (horizontal, 0–21).
- **Status:** previously broken (columns swapped); FIXED in Step 2.
- **Key reading from digitized data:**
  - **Plateau minimum** at λ ≈ 1549–1551 nm: `n_g ≈ 6.1` (matches paper).
  - **Band-edge peaks** at λ ≈ 1544.5 nm and λ ≈ 1554.5 nm: `n_g → 12–20+`.
  - **Outside the passband** (λ < 1544 nm or > 1556 nm): `n_g → 0–2` (light decouples from the supercell band).
- **Already in `parameters.csv`:** `n_g = 6.1` (nominal), range `[5.5, 8.5]` for the marimo sweep.

## What's new from Fig 1 vs. existing `parameters.csv`

Three pieces of information that **were not previously captured** in scalars:

1. **Bulk bandgap Δλ ≈ 32 nm** (from Fig. 1B). The mid-gap passband (11 nm) and the bulk gap (32 nm) together set how isolated the slow-light mode is from the bulk bands.
2. **Mid-gap mode normalized frequency `ωa/2πc = 0.1935`** (from Fig. 1B series 2) — this confirms the design center wavelength independently of the text-stated 1550 nm.
3. **Mode-profile envelope decay length** (qualitative, from Fig. 1C) — the mid-gap mode's amplitude falls off into the grating regions on a scale of ~3–5 unit cells, consistent with the WKB tunneling assumption behind Eq. 3.

These three items could be added to `parameters.csv` as additional rows for completeness, though none of them currently feed `reproduce.py`. Items 1 and 2 should be added with `source = implicit-from-figure` and `role = INPUT (cross-check)`.

## What's still missing

Per `solver_inputs_audit.md`, the following are not extractable from Fig. 1 (or any other figure in the main paper):

- `κ₀` (unit-cell coupling prefactor)
- `Δ` in Eq. 3 (tunneling decay rate — different from the band-energy gap Δλ above)
- `n_eff(λ)` for the physical TE-A/TE-B bulk modes
- `A_eff`
- `Q_propagating` decomposition
- `V_bi(N_d)`

All of these would require either supplementary sections S1–S4 of the paper or fresh FDTD/FEM/TCAD runs (per `followup_fdtd_modes.md`).
