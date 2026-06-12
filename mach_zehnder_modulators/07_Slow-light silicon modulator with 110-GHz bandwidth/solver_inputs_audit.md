# Solver-input availability audit

For every class-(2) `solver-input` parameter we declared in `parameters.csv` /
`reproduce.py::SOLVER_INPUTS`, this audit answers three questions:

1. **Shown in any paper figure?** Where.
2. **Extractable from the figure?** Yes / partial / no.
3. **Missing figure that would help?** What a supplementary figure (or solver
   run) would need to provide.

This drives the Step 9 follow-up register: items whose figure exists but is
hard to extract get "improve digitization"; items with no figure go on the
FDTD/FEM follow-up list.

## Audit table

| Solver-input | Used in | Shown in figure? | Extractable from figure? | Missing figure or solver output |
|--------------|---------|------------------|--------------------------|---------------------------------|
| `n_g(λ)` (passband group index) | Eq. 2, `n_g_from_kappa`, marimo sweep | **Yes — Fig. 1F** (`img-6_plot_data_FIXED.csv`) | **Yes**, fully. Range across passband 5–12; plateau minimum ≈ 6.1 near λ ≈ 1549–1551 nm. | Nothing for the main paper. (Per-wavelength uncertainty bars would help.) |
| `η₀` (Soref–Bennett carrier-mode coefficient) | Eq. 2, `eta_voltage` | **Yes (indirectly) — Fig. 2E** (`img-11_plot_data.csv`, 3 series for low/med/high doping) | **Yes via back-fit**. For each doping curve, fit `η_eff(V) = (η₀/π) · (√(V+V_bi) − √V_bi) · n_g · L · 2π/(πV λ₀)` and read off η₀. Already done for low-doping: η₀ ≈ 4.135×10⁻⁵ V⁻¹ᐟ². | Direct tabulated `η₀` per doping in the main paper. The paper attributes this to **section S2** (supplementary), which we don't have. |
| `V_bi` (built-in voltage of PN junction) | Eq. 2, `eta_voltage` | **No figure.** Paper does not plot a C–V curve nor list V_bi. | **No.** Fitting Fig. 2E with both `η₀` and `V_bi` free is under-determined (only 1 curve shape per doping; 2 fit params for that shape). | C–V characterization or `V_bi(N_d)` plot. Typical Si PN: V_bi ≈ 0.6–0.8 V. Likely in **section S2** of the supplementary. |
| `Q_propagating` | Q-decomposition (line 49) | **No figure.** Paper states "we estimate Q_propagating ~ 5000 from simulation" — no plot. | **No.** | A propagation-Q-vs-wavelength curve from FDTD (or scattering-loss vs material-absorption decomposition). Likely in **section S3**. |
| `Q_loading` | Q-decomposition | **No direct figure.** Back-derived from `Q_total = c/(λ₀ BW_O)` with measured `BW_O` (= 140 GHz from Fig. 2D maps + paper text) and assumed `Q_prop = 5000`. | **Indirectly**, with circular dependence on `Q_prop`. Sensitivity: if `Q_prop ∈ [3000, 8000]`, then `Q_loading ∈ [1840, 1985]` — narrow because loading dominates. | A Q_loading-vs-`N_r` plot showing the geometric end-leakage trend. Paper section S3 reference is likely. |
| `κ₀` (Eq. 3 prefactor) | Eq. 3, `n_g_from_kappa` chain | **No figure.** Paper states it as "a constant determined by the unit cell structure". | **No.** Cannot be back-derived from Fig. 1E either, because Eq. 3 collapses (κ₀, Δ, N_p) → κ — degenerate in κ₀·exp(N_p·a·Δ). | A κ₀-vs-corrugation-depth or κ₀-vs-period plot. Paper section **S1**. |
| `Δ` (bandgap-depth tunneling rate in Eq. 3) | Eq. 3 | **Partial — Fig. 1B** (`img-2_plot_data.csv`) shows the X-point bandgap visually: TE-A and TE-B separation Δ_norm ≈ 0.001 in `a/λ` units. **But Eq. 3's Δ is a tunneling decay rate with units of 1/length**, so the band-energy gap is *not* a direct extraction of the Eq. 3 Δ. | **Partial / qualitative only**. The band-energy gap confirms a Bragg gap exists at X but does not pin the tunneling rate without a separate WKB derivation. | A direct Δ-vs-corrugation-depth plot, or a derivation linking the energy gap to the tunneling rate. Paper section **S1**. |
| `n_eff(λ)` (effective index of supercell modes) | Not used in any class-(1) output directly; needed if we want to predict κ from physical k-space | **No direct figure.** Fig. 1D plots `λ vs kL/π`, but `kL` here is the *Bloch wavenumber over the supercell*, not the physical waveguide `β`. The implied "supercell n_eff" (~0.03) is geometric, not the Si-mode `n_eff` (~2.5–3.4). | **No** for physical `n_eff`; **Yes** for supercell-Bloch n_eff via `n_eff_Bloch = k·λ/(2π)` from img-4. | A physical-mode `n_eff(λ)` curve for the bulk TE-A/TE-B modes. Section **S1**. |
| `A_eff` (effective mode area) | Not used in any class-(1)/(2) output we compute; would matter for absolute κ₀ derivation. | **No figure.** Fig. 1C shows mode-profile images but no quantitative `A_eff`. | **No** — Fig. 1C is unitless field-color image, no numerical extraction possible. | A_eff-vs-λ for each mode. Section **S1**. |
| Mode profiles `E_O(r)` / `H_z(r)` | Eq. 3 integral form (line 41) — not used in any closed-form output, but conceptually backs Eq. 3 | **Yes (qualitative) — Fig. 1C** (`img-3.png`). | **Visual only**. Confirms mid-gap mode is localized in the phase-shifter region; bulk modes localize in grating teeth. Not numerically usable for the κ integral. | Quantitative 2D `|E|²` map with axis scale (or an importable field file). |

## What's missing — supplementary materials gap

The paper cross-references its own supplementary materials throughout the main text:

- **section S1**: detailed coupling-coefficient derivation (line 43) — would contain `κ₀`, `Δ` (tunneling form), and the WKB derivation. Also likely contains `n_eff(λ)` and `A_eff`.
- **section S2**: nonlinear voltage-phase derivation (line 47) — would contain `η₀` per doping, `V_bi`, and the Soref-Bennett fit.
- **section S3**: design maps over (N_p, N_r) (line 94, mentioned with Figs 2B–D) — would contain the per-grid-point computation of `Q_loading`, `Q_propagating`, and the maps used for the contour plots.
- **section S4**: electrode loss analysis (line 102) — would contain `R_j(V)`, `C_j(V)`, and the sheet-resistance + dielectric-loss model behind Fig. 2G.
- **section S7–S9**: measurement details (line 112).

**None of these supplementary documents are present in this folder.** Acquiring section S1–S4 would resolve `κ₀`, `Δ`, `V_bi`, `η₀(N_d)`, `Q_prop`, and `R_j C_j(V, N_d)` — collapsing essentially every class-(2) item except `n_g(λ)` (already in Fig. 1F).

## Bottom line for the reproduction

- **One solver-input is fully extractable** from the main paper's figures: `n_g(λ)`.
- **Two solver-inputs are partially extractable** via back-fitting an existing figure: `η₀` (from Fig 2E) and `R_j C_j` (from Fig 2F via `BW_E = 1/(2π R_j C_j)`).
- **Five solver-inputs require external information** that the main paper defers to a supplementary doc not in this folder: `V_bi`, `Q_propagating`, `κ₀`, `Δ` (Eq. 3 form), `A_eff`.
- **No figures are missing from the main paper's PDF parse** beyond what was already flagged for Fig. 4G (merged into img-22).

These five items become the Step 9 follow-up register, tagged either "needs supplementary materials" or "needs a fresh FDTD/eigenmode run".
