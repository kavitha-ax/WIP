# Reproducibility decision gate — Step 6

For each OUTPUT in `parameters.csv` and each non-trivial figure-derived paper claim, assign one of:

- **(1) Reproducible** — closed-form algebra from `parameters.csv` INPUTs only.
- **(2) Reproducible-with-solver-input** — algebra works, but requires at least one `solver-input` parameter (will be swept in marimo notebook).
- **(3) Not-reproducible** — requires Maxwell/mode/band solver. Goes to `followup_fdtd_modes.md`.

Algebraic OUTPUTs in `parameters.csv` are listed first; the second block covers figure-level reproductions.

## Scalar OUTPUTs from `parameters.csv`

| Output | Symbol | Class | Depends on | Note |
|--------|--------|-------|------------|------|
| active length | `L = 2·N_r·N_p·a` | **(1)** | `N_r, N_p, a` (all INPUT) | Compare against `L_fab = 124 μm`; 4 μm gap is tapers (paper-attributed) |
| Vπ single-arm | `V_π = 1/η_eff` | **(1)** | `η_eff` (INPUT from Fig 2E) | direct algebra |
| κ from measured passband | `κ_meas = Δλ_meas/(2·λ₀)` | **(1)** | `Δλ_meas, λ₀` | direct inversion of `Δλ ≈ 2κλ₀` |
| κ from designed passband | `κ_design = Δλ_design/(2·λ₀)` | **(1)** | `Δλ_design, λ₀` | direct inversion |
| Q_total from BW_O | `Q = c/(λ₀·BW_O)` | **(1)** | `BW_O, λ₀, c` | direct |
| Q_loading from Q-decomposition | `1/Q_load = 1/Q_total − 1/Q_prop` | **(2)** | `Q_total` (alg.) + `Q_propagating` (solver-input) | needs `Q_prop ~ 5000` from sim |
| R_j·C_j from BW_E | `R_jC_j = 1/(2π·BW_E)` | **(1)** | `BW_E` (INPUT from Fig 2F) | direct |
| EO bandwidth (Eq. 1) | `BW_EO = (1/BW_E² + 1/BW_O²)^(−1/2)` | **(1)** | `BW_E, BW_O` (INPUTs) | Eq. 1; paper computes 114.7 GHz vs 110 GHz measured (5 GHz to RF probe loss, paper-attributed) |
| Phase-shifter loss per cm | `α_PS_per_cm = α_PS / L_fab` | **(1)** | direct division | |
| Grating coupler efficiency | `GC_eff = 10^(−GC_loss/10)` | **(1)** | direct | paper states 31.6% ⇒ 5 dB |
| SD-FEC overhead | `oh_SD = (R − R_net)/R` | **(1)** | direct | |
| Designed η_eff = 0.013 π/V | from Eq. 2 with `n_g, η₀, V_bi, V` | **(2)** | `η₀` is `solver-input` (carrier-mode overlap). `n_g` plateau value is `solver-input` from Fig 1F. | fit `η₀` once against Fig 2E, then predict at design point |
| Designed BW_O = 140 GHz | `BW_O = c/(λ₀·Q)` with `Q = (1/Q_load + 1/Q_prop)^(−1)` | **(2)** | both `Q_load` and `Q_prop` are `solver-input` | paper's 140 GHz is itself derivative of these |
| Designed BW_E = 200 GHz | `BW_E = 1/(2π·R_j·C_j)` | **(2)** | `R_j(N_d, V, geometry)`, `C_j(N_d, V, geometry)` from PN-junction model → `solver-input` *or* use Fig 2F measurement as INPUT | with Fig 2F as INPUT this drops to **(1)** |
| Designed Δλ = 11 nm | `Δλ = 2·κ·λ₀` with `κ = κ₀·e^(−2N_pa·Δ)/N_p` | **(2)** | `κ₀, Δ` are `solver-input` | with `κ_design` from inverted relation as INPUT, drops to **(1)** |

## Figure-level reproductions

| Figure | What we'd compute | Class | Depends on |
|--------|-------------------|-------|------------|
| Fig. 1B (band structure) | bulk bands near X | **(3)** | requires band-structure solver of unit cell |
| Fig. 1C (mode profiles) | H_z field maps | **(3)** | requires eigenmode solver |
| Fig. 1D (supercell dispersions, λ vs kL/π) | mid-gap + bulk dispersions | **(3)** | band-structure of supercell. *However*, the mid-gap dispersion can be reconstructed from a tight-binding/CROW model given `κ`, `λ₀`, period, but that's basically a 2-parameter fit to the figure, not a derivation |
| Fig. 1E (transmission spectra) | passband shapes | **(2)** | tight-binding CROW with `κ_design`, propagation loss → reproducible up to envelope. Detailed Bragg shape is **(3)**. |
| Fig. 1F (n_g(λ)) | passband n_g vs λ | **(2)** | with `κ(λ)` from a CROW model and `λ₀` → `n_g(λ) = λ²/(2π·c)·dω/dk`. *Note*: paper's "n_g = 6.1" is the plateau **minimum**, while the figure shows the full range up to ng ~ 12 at band edges. Marimo sweep axis. |
| Fig. 2B / 2C / 2D (η, Q, BW_O maps over N_p, N_r) | 2D scalar maps | **(2)** | Eqs. 2/3 + Q-decomp + n_g(N_p, Δ) chain. Each map requires `κ₀, Δ, η₀, Q_prop, V_bi` (all solver-input). Reproducible up to those calibrations. |
| Fig. 2E (η vs V, 3 doping levels) | η_eff(V; doping) | **(2)** | Eq. 2 + Soref–Bennett η₀(N_d). Fit `η₀` per doping level against the figure (3 free params for 3 curves) then read off the value at V = 4 V — circular if we just take the figure at face value. **Treat the measured Fig. 2E curves as INPUT** (per CONVENTIONS.md disposition (d)). |
| Fig. 2F (BW_E vs V, 3 doping levels) | BW_E(V; doping) | **(2)** | Same: BW_E = 1/(2π·R_j(V)·C_j(V)). Requires depletion-width model. Treat as **INPUT**. |
| Fig. 2G (electrode loss S21, 4 lengths) | normalized S21 of CPW lines | **(2)** | transmission-line model with α(f) + reflection loss. Reproducible with sheet resistance and substrate ε_r as `solver-input`. |
| Fig. 4B (broadband transmission 1460–1640 nm) | full Bragg + fiber-coupler envelope | **(3)** | requires full Bragg eigenmode + grating coupler simulation |
| Fig. 4C (passband zoom-in) | 8 nm flat-top + 55 dB sidewall | **(2)** | CROW model with `κ_meas` ⇒ width and Bragg-edge slope. Reproducible up to envelope, not fine ripple. |
| **Fig. 4D (S21 EO bandwidth) — headline figure** | S21(f) with combined RC + photon-lifetime poles | **(1)** *if* we accept `BW_E = 200 GHz` and `BW_O = 140 GHz` as INPUTs from the paper, **(2)** if we derive them. Functional form: `|S21(f)|² = |H_E(f)|² · |H_O(f)|²` with each a first-order pole at its 3-dB. The 110 GHz measured value sits 4.7 GHz below the 114.7 GHz prediction; the gap is paper-attributed to RF probe loss (an unmodeled empirical fit). | |
| Fig. 4E (eye diagrams) | eye-diagram from S21 + driver model | **(3)** | requires time-domain simulation. Not in scope. |
| Fig. 4F (multiwavelength scheme) | schematic only | n/a | not a data figure |
| Fig. 4G/4H (OMA/SNR/ER + BER vs λ) | system-level metrics | **(3)** | end-to-end OOK link simulation; not modulator physics |
| Fig. 4I (BER vs received power) | waterfall curves | **(3)** | same |

## Summary

- **9 OUTPUTs in class (1)** — pure algebra. These form the spine of `reproduce.py` and the Step 8 pass/fail gate. (`L`, `V_π`, `κ_meas`, `κ_design`, `Q_total`, `R_j C_j`, `BW_EO`, `α_PS_per_cm`, `GC_eff`, `oh_SD`.)
- **6+ OUTPUTs in class (2)** — depend on `n_g(λ)`, `η₀`, `Q_prop`, `Q_load`, `κ₀`, `Δ` (each a `solver-input`). These go in the marimo sweep panel with their ranges from `parameters.csv`.
- **~7 figure reproductions in class (3)** — entirely solver-bound (Figs 1B, 1C, 4B, 4E, 4G/H/I, mode profiles). These populate the follow-up register.

**Headline goal for Step 7+8**: get Fig. 4D's 110 GHz result reproducible at class **(1)** by taking measured `BW_E` and `BW_O` as inputs, and demonstrate the 5 GHz gap (probe loss) is consistent with the paper's attribution.

**Make-or-break input for the marimo sweep**: `n_g(λ)` in [5.5, 8.5] over the passband. Everything in class (2) depends on it directly or via `κ`.
