# Follow-up register — solver-bound work  (Step 9)

Every item below is either **class-(3)** (cannot be reproduced without a Maxwell
/ FEM / band-structure solver under our no-Maxwell ground rule) or **class-(2)
with a solver-input** whose figure is missing from the main paper (cf.
`solver_inputs_audit.md`).

Each entry lists:
- **Target outputs** the solver would unlock
- **Solver type** required
- **Input parameters** with their ranges from `parameters.csv` / `reproduce.py::SOLVER_INPUTS`
- **What the solver replaces** in the current reproduction

Items split into two tiers: hard-blocked (no figure, no derivation possible) and
nice-to-have (figure exists but is partial or noisy).

---

## Tier A — hard-blocked class-(3) items

### A.1 Bulk band structure (Fig. 1B reproduction)

- **Outputs unlocked:** TE-A / TE-B bands `ω(k)` near X-point; bandgap depth `Δ` in physical units
- **Solver:** plane-wave or FDTD eigenmode of the unit cell (period `a = 300 nm`, corrugation 190 nm, Si on SiO₂)
- **Inputs:** geometry (paper-stated: `a, w_corr, w_core, slab thickness, SiO₂ thickness`); material indices for Si and SiO₂ at λ=1550 nm
- **Replaces:** the qualitative bandgap visible in Fig. 1B; gives the actual `Δ` needed for Eq. 3

### A.2 Supercell mode profiles (Fig. 1C reproduction)

- **Outputs unlocked:** `|E|²(r)`, `|H_z|²(r)` for TE-A, mid-gap, TE-B supercell modes; mode area `A_eff`; carrier–mode overlap integral
- **Solver:** finite-element or FDTD eigenmode of the full supercell (2N_p · a = 12 μm × cross-section)
- **Inputs:** supercell geometry; phase-shifter region width; PN-doped region location
- **Replaces:** qualitative image-only mode profiles; gives `η₀` (carrier-mode overlap) from first principles instead of back-fitting Fig. 2E

### A.3 Supercell dispersions (Fig. 1D, full)

- **Outputs unlocked:** smooth `λ(kL/π)` for all three supercell bands; `n_g(λ) = (λ²/2π·c)·dω/dk` from first principles
- **Solver:** band-structure solver applied to supercell
- **Inputs:** supercell geometry
- **Replaces:** image-only Fig. 1D; gives `n_g(λ)` directly (currently sweep from `img-6_FIXED` digitization)
- **Cross-check:** must match the digitized Fig. 1F `n_g ∈ [5.5, 8.5]` over the passband, with the plateau minimum near `n_g ≈ 6.1`

### A.4 Coupling coefficient `κ₀` and tunneling rate `Δ` (Eq. 3 inputs)

- **Outputs unlocked:** `κ₀` (unit-cell prefactor); `Δ` in inverse-length units
- **Solver:** unit-cell eigenmode + overlap-integral of mid-gap mode tails
- **Inputs:** unit-cell geometry; phase-shifter geometry; period count `N_p` for the tunneling-decay measurement
- **Replaces:** entirely; currently only `κ_meas = Δλ/(2λ₀)` is available (algebra), but `κ₀` and `Δ` independently are not
- **Sensitivity:** `n_g` is exponential in `2 N_p · a · Δ`, so a ±20% error in `Δ` ⇒ ±factor-of-2 in `n_g`

### A.5 PN-junction R_j(V), C_j(V) — Fig. 2E/2F first-principles

- **Outputs unlocked:** `R_j(V; N_d)`, `C_j(V; N_d)` per doping level; `BW_E(V; N_d) = 1/(2π R_j C_j)`; `η₀(N_d)` per doping
- **Solver:** TCAD device simulator (Sentaurus / Atlas / Lumerical CHARGE) of the PN-junction cross-section
- **Inputs:** doping profile per level (`5×10¹⁷, 1.5×10¹⁸, 2.5×10¹⁸ /cm³`); junction depth; contact placement; bias range 0–10 V; `V_bi(N_d)`
- **Replaces:** the entire Fig. 2E/2F reproduction. Currently treated as measured INPUT; with a solver, becomes derived OUTPUT.

### A.6 Broadband transmission spectrum (Fig. 4B reproduction)

- **Outputs unlocked:** transmission(λ) from 1460 to 1640 nm, including all three supercell windows + bulk-band attenuation + grating-coupler envelope
- **Solver:** full transfer-matrix or FDTD propagation across the slow-light waveguide + grating-coupler model
- **Inputs:** supercell mode dispersions (from A.3); grating-coupler S21 envelope; routing loss
- **Replaces:** the broadband shape entirely. The 8 nm passband width is already in reproduce.py via `Δλ = 2κλ₀`; the broadband shape requires A.3.

### A.7 Electrode-loss S21 vs device length (Fig. 2G reproduction)

- **Outputs unlocked:** normalized electrode S21 for `L ∈ {100, 150, 200, 300} μm`; loss roll-off vs frequency
- **Solver:** RF transmission-line solver (HFSS / CST / 2.5D MoM) for coplanar electrodes on slow-light waveguide
- **Inputs:** electrode geometry; substrate ε_r; conductor sheet resistance; modal optical refractive index for velocity-match calculation
- **Replaces:** the curves are currently in `parameters.csv` only as a paper-stated bound ("loss markedly increases for L > 200 μm at 200 GHz"). Full reproduction would let us optimize L for the modulator.

---

## Tier B — partial / nice-to-have

### B.1 `Q_propagating` decomposition (scattering + absorption)

- **Outputs unlocked:** `Q_propagating(λ)`; breakdown into scattering vs free-carrier absorption vs material absorption
- **Solver:** FDTD with measured Si loss + sidewall-roughness scattering model
- **Inputs:** sidewall RMS roughness (typical fab: ~2 nm); Si waveguide loss (~3 dB/cm); `n_g(λ)` from A.3 to convert group-velocity loss to Q
- **Replaces:** the paper-stated estimate `Q_prop ~ 5000` with a wavelength-dependent function. Currently a `solver-input` with range `[3000, 8000]`.

### B.2 `Q_loading(N_r)` end-leakage scaling

- **Outputs unlocked:** `Q_loading` as a function of `N_r` (number of resonators)
- **Solver:** S-parameter calculation of the slow-light section terminated by the bulk-mode wavefunction match
- **Inputs:** mid-gap mode envelope from A.2; bulk-mode acceptance from A.1
- **Replaces:** the back-derived single value `Q_loading ≈ 1911` for the design point

### B.3 `V_bi(N_d)` — junction built-in voltage

- **Outputs unlocked:** `V_bi` per doping level
- **Solver:** any PN-junction-physics calculator (Poisson + statistics) or `V_bi = (kT/q) · ln(N_a·N_d/n_i²)`
- **Inputs:** doping concentrations; T = 300 K
- **Replaces:** the assumed `V_bi = 0.7 V`. Trivial to evaluate analytically; flagged here for completeness.

### B.4 Re-digitize Fig. 4B broadband transmission

- **Outputs unlocked:** measured broadband transmission for cross-checking A.6
- **Tool:** alternate extractor (manual digitization or DigitizeIt) — the axiomatic MCP failed on this plot due to dense overlays (`csv_audit.md` notes empty extraction)
- **Replaces:** missing CSV for img-17

### B.5 Re-extract Fig. 4G (OMA/SNR/ER per wavelength)

- **Outputs unlocked:** system-level per-λ link metrics
- **Tool:** `mcp__axiomatic-plots__split_multi_plot` on the combined img-22 panel, then per-sub-panel extraction
- **Replaces:** the broken img-22 CSV (currently mixes Fig. 4G + 4H values)
- **Note:** not modulator physics; useful only if the marimo notebook needs to render the OOK transmission tab.

### B.6 Re-digitize Fig. 4I BER vs received power

- **Outputs unlocked:** measured BER waterfall curves for 70–112 Gbps
- **Tool:** axiomatic MCP with explicit X-axis hint (currently mis-identifies dBm axis as wavelength)
- **Replaces:** broken img-23 CSV
- **Note:** not modulator physics; useful only for an end-to-end OOK link analysis tab.

---

## Recommended order of attack

1. **A.4** (`κ₀`, `Δ`) — unblocks everything else in Tier A and removes the largest sensitivity in the marimo sweep
2. **A.3** (supercell dispersions) — gives `n_g(λ)` from first principles, the make-or-break input
3. **A.5** (PN-junction TCAD) — turns Figs 2E/2F from measured INPUT into derived OUTPUT; resolves `η₀` per doping
4. **A.1 + A.2** (unit-cell band structure + mode profiles) — feeds A.4 and A.3
5. **A.6 + A.7** (broadband transmission + electrode loss) — completes Fig. 4B and Fig. 2G reproductions
6. **B.x items** — opportunistic, do as the marimo notebook needs them

---

## Summary

- **7 Tier-A items** require a real Maxwell / FEM / TCAD run.
- **6 Tier-B items** are partial — figures or analytic shortcuts get us part of the way.
- **Acquiring sections S1–S4 of the paper supplementary** (cf. `solver_inputs_audit.md`) would collapse Tier-A items A.4 and A.5 without running any new solver.

Solver-input parameter ranges currently in `parameters.csv`:

| Solver-input | Nominal | Range | Why ranged |
|---|---|---|---|
| `n_g` | 6.1 | [5.5, 8.5] | Fig. 1F passband variability |
| `η₀` | 4.135e-5 V⁻¹ᐟ² | [2e-5, 8e-5] | brackets low/med/high doping in Fig. 2E |
| `V_bi` | 0.7 V | [0.5, 1.0] | Si PN typical range |
| `Q_propagating` | 5000 | [3000, 8000] | paper "estimate from simulation" w/o error bars |
| `κ₀` | unset | — | needs A.4 to set |
| `Δ` (Eq. 3) | unset | — | needs A.4 to set |
