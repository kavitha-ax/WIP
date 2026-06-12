# Steps 5 + 6 — Outputs vs inputs, and reproducibility decision gate

For every row in §4c (parameters & variables) we label:
- **I/O**: **OUTPUT** if it is a paper claim the authors arrive at; **INPUT** if it is assumed/specified up front.
- **REPRO**: **YES** if reproducible under the no-solver constraint (algebra / finite-differences / quadrature only); **NO** otherwise. A one-line reason is given.

A few entries in §4c are not classifiable as I/O (e.g. layer thicknesses are inputs by construction); those that are inputs and that we treat as solver-derived are listed separately at the bottom.

## Reproducibility gate — outputs

| row | output (paper value) | I/O | REPRO | reason |
|---|---|---|---|---|
| ΔP per pair, apodized HPW-1 | OUTPUT | YES | Eq. (1) is plain algebra in (n_eff, n_eff′, n₀, θ, P). Compute step-wise once {n_eff,EMT}(f) is taken from Eq. (2). Sanity: residual vs direct Bragg <2 %. |
| Apodized P_i sequence 654 → 695 nm, given a starting P₁ | OUTPUT | PARTIAL | The *increments* are reproducible from Eq. (1)+(2). The *anchor* P₁ = 654 nm is a PSO output of the FDTD optimisation — so the absolute sequence cannot be reproduced without the solver. We reproduce the increments and compare. |
| Uniform 2D CE = 73 %, BW = 72 nm | OUTPUT | NO | Requires 2D FDTD. |
| Apodized 2D CE = 91 %, BW = 70 nm | OUTPUT | NO | Requires 2D FDTD. |
| One-stage 3D CE = 73 %, BW = 71 nm | OUTPUT | NO | Requires 3D FDTD. |
| Two-stage 3D CE = 79 %, BW = 73 nm | OUTPUT | NO | Requires 3D FDTD. |
| Two-stage 3D CE in dB = −1.03 dB | OUTPUT | YES | Pure −10 log₁₀(0.79) = −1.024 dB ≈ −1.03 dB. |
| Indirect-coupling bound 81.3 % × 78 % = 63.4 % | OUTPUT | YES | Exact arithmetic. |
| Two-stage composition 84.3 % × 94.9 % | OUTPUT (internal cross-check, not independent) | YES | Exact arithmetic (gives 80.0 % vs reported 79 %). |
| F3a peak (CE = 84.3 % @W2=500 nm) | OUTPUT | NO (paper); YES (extracted) | The extracted CE curve in img-5 has peak 84 % @W2 ≈ 490 nm → confirms the *location* of the maximum and the peak value, but the curve itself is still a 3D-FDTD output. We verify only that the digitized curve is consistent with the paper's number. |
| F3b peak (η = 94.9 % @L2=3 µm) | OUTPUT | NO (paper); YES (extracted) | Same logic. Extracted peak 95.3 % @L2=2.99 µm. |
| F3c peak (CE = 79 % @45°) | OUTPUT | NO (paper); YES (extracted) | Same. Extracted peak 78.7 % @43.9°. |
| F1c apodized peak (CE = 91 % @1550 nm) | OUTPUT | NO (paper); YES (extracted) | Extracted peak 91 % @1550 nm. |
| F1c uniform peak (CE = 73 %) | OUTPUT | NO | Cannot reproduce *and* the extractor cannot separate it from the apodized curve, so even the curve-vs-curve check is unavailable. |
| F3d one-stage peak 73 %, BW 71 nm | OUTPUT | NO | Same: requires 3D FDTD; also extractor cannot separate the two F3d curves. |
| F3d two-stage peak 79 %, BW 73 nm | OUTPUT | NO | Same. |
| F4b peak 57 %, BW 57 nm (HPW-2) | OUTPUT | NO | 3D FDTD; extractor peak λ is off the paper's value (~1600 nm vs 1550 nm). |
| F6b peak 47 %, BW 55 nm (HPW-3) | OUTPUT | NO | 3D FDTD; extracted data unusable (img-19 cluster artefact). |
| F7b peak 57 %, BW 51 nm (HPW-4) | OUTPUT | NO | 3D FDTD; extracted spectrum agrees on peak and λ but original number still requires solver. |
| HPW-1 A_eff = 0.2668 µm² | OUTPUT | NO | Defined by an integral over the TM₀ field, which requires the mode solver. |
| HPW-1 α = 0.1 dB/µm | OUTPUT | NO | α = (2π/λ)·Im{n_eff}; needs the complex mode index, not given. |
| HPW-2 A_eff = 0.1291 µm², α = 0.28 dB/µm | OUTPUT | NO | Same — mode solver needed. |
| HPW-3 A_eff = 0.1412 µm², α = 0.24 dB/µm | OUTPUT | NO | Same. |
| HPW-4 A_eff = 0.5396 µm², α = 0.09 dB/µm | OUTPUT | NO | Same. |
| Mode-area vs propagation-loss ordering monotonic across HPW-1…4 | OUTPUT (informal) | YES | Sort tabulated (A_eff, α) pairs — pure data check, no solver. |
| Loss-budget sum ↔ reported CE per HPW | OUTPUT (cross-check) | YES | Pure arithmetic on the loss tables. HPW-1 uniform sum=37.3 % → implies CE=62.7 %, which is **not** the reported 73 % — flag as paper-internal inconsistency for the verification report. HPW-1 apodized sum=21.5 % → 78.5 % ≈ 79 % (the 3D two-stage). HPW-2 sum=43.7 % → 56.3 % ≈ 57 %. |
| n_Si = 3.478, n_SiO2 = 1.445, n_Ag = 0.1453 + 11.3587 i @1550 nm vs literature | OUTPUT (claim of inputs) | YES | Pure table lookup against Palik / Malitson / Johnson & Christy. |
| Ag permittivity ε = n_Ag² (≈ −128 + 3.3 i) | OUTPUT | YES | Pure arithmetic. |
| Apodized period sequence — uniform-step (linear) variant | OUTPUT | PARTIAL | Reproduce as a linear interpolation between 654 → 695 nm over 10 pairs. Compare against the algebra-derived sequence from Eq. 1+2; should agree to within the first-order residual. |
| Per-HPW grating period sequences (HPW-2, 3, 4) | OUTPUT | PARTIAL | Same logic as HPW-1: increments reproducible via E1; anchor P₁ is a PSO output. |
| Fabrication-tolerance ΔCE, Δλ scalars | OUTPUT | NO | Each row is a separate 3D-FDTD sweep result. We can replot the four extracted Fig 8 curves for cross-check, but the numeric tolerance scalars are simulator outputs. |

## Inputs

Already classified in §4c. Mode-derived quantities flagged "SI" (solver-input) are inputs from this script's perspective; the marimo notebook will sweep them over the ranges specified.

## Summary — reproducible vs not

**REPRO YES (algebra only):**
1. Eq. (1) ΔP formula vs direct Bragg differencing.
2. dB conversion of 79 %.
3. Indirect-coupling bound 81.3 % × 78 %.
4. Two-stage composition 84.3 % × 94.9 %.
5. Loss-budget sums vs reported CE per HPW.
6. Material-index comparison vs Palik/Malitson/J&C tables.
7. Ag permittivity from n².
8. Mode-area vs propagation-loss ordering across HPW-1…4.
9. Extracted-curve peak vs paper claim (where extraction is sound: F3a CE, F3b, F3c, F1c apodized, F7b, four of Fig 8).

**REPRO PARTIAL:**
10. Apodized period sequence 654 → 695 nm — increments yes, anchor no.
11. Per-HPW grating period sequences (HPW-2/3/4) — same.

**REPRO NO (require Maxwell/mode solver, register in Step 9):**
- All peak-CE and BW numbers (2D and 3D).
- All A_eff and α values.
- All mode profiles.
- Fabrication-tolerance ΔCE and Δλ scalars.
- Anchor periods P₁ for each HPW.
- Per-channel loss decomposition (the *values*, not their sum).
