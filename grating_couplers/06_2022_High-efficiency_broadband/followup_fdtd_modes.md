# Follow-up register — solver-required outputs

Every paper output marked REPRO=NO in `outputs_inputs_reproducibility.md`. For each,
we list the inputs it consumes and the outputs it unlocks, plus the solver-input
parameter ranges declared in `inventory_tables.md` §4c that the eventual marimo
sweep should cover.

A "solver" here means a Maxwell/mode tool: 2D-FDTD, 3D-FDTD, or a vectorial
eigenmode solver. Algebra-only re-derivations are already done in `reproduce.py`.

## 1. Mode solver — 1D slab TM₀ eigenmodes

Required to back-solve everything else. None of these can be re-derived without
the solver.

### 1.1 HPW-1 unetched 320 nm Si slab (Si sub / Ag 100 / SiO₂ 95 / Si 320 / SiO₂ cladding 1000)

- **Inputs**: layer stack (all explicit in §4c), λ = 1450–1650 nm, polarisation TM₀, complex indices.
- **Outputs unlocked**:
  - `n_eff_unetched_TM0_HPW1` (currently a solver-input with nominal 2.05, range 1.90–2.30).
  - Re-derive first-order Bragg anchor P_u via λ = P (n_eff − n₀ sin θ), and check 725 nm matches.
- **Dispersion**: index of Si, SiO₂ over 1450–1650 nm needed (Palik/Malitson tables) — currently held fixed at 1550-nm values, which biases BW (B3 in `verification_step.md`).

### 1.2 HPW-1 fully etched (153 nm Si remaining)

- **Inputs**: same stack except Si 153 nm.
- **Outputs unlocked**:
  - `n_eff_etched_TM0_HPW1` (currently solver-input, nominal 1.55, range 1.40–1.70).
  - The grating-averaged n_eff_grating = f·n_eff,u + (1−f)·n_eff,e is then a derived quantity that can be cross-checked with the Bragg condition.

### 1.3 HPW-1 100 nm-wide waveguide (2D cross-section)

- **Inputs**: 100 nm Si stripe on the same 95/100 Ag-on-SiO₂ stack.
- **Outputs unlocked**:
  - **A_eff,1 = 0.2668 µm²** (paper §3).
  - **α₁ = 0.10 dB/µm** via α = (2π/λ)·Im{n_eff}·20/ln(10) — currently we set Im{n_eff} = 2.85e-3 (solver-input range 1e-3 to 1e-2) so the algebraic mapping reproduces α₁; the mode solver makes Im{n_eff} an output.

### 1.4 HPW-2, HPW-3, HPW-4 cross-sections

- **HPW-2** stack: SiO₂ clad / Ag cap 94 / SiO₂ 60 / Si stripe 250 / etch depth 68 nm — width 200 nm.
- **HPW-3**: SiO₂ clad / Ag cap 94 / SiO₂ 71 / Si slab 182+rib 68 — width 200 nm.
- **HPW-4**: SiO₂ clad / Ag cap 111 / SiO₂ 84 / Si 296 — width 100 nm, no etch.
- **Outputs unlocked** per HPW: `A_eff,i`, `Im{n_eff,i}` (hence `α_i`), `n_eff,i`. Compare against §4c table.

## 2. 2D-FDTD — HPW-1 grating spectra (Fig 1c)

- **Inputs**:
  - Layer stack from §4c (HPW-1 row).
  - Grating geometry uniform (P = 725 nm, f = 0.80, h = 167 nm, 25 pairs) and apodized (f₁₋₁₀ from 0.98 to 0.80 step −0.02, P₁₋₁₀ from 654 to 695 nm linearly, f₁₁₋₂₅ = 0.78, P₁₁₋₂₅ = 700 nm, h = 167 nm, 25 pairs).
  - Fiber source: Gaussian, MFD ≈ 10.4 µm (implicit), tilt 10°, vertical offset 600 nm, horizontal offset 200 nm.
  - Material dispersion over 1450–1650 nm.
- **Solver inputs to declare**:
  - **MFD** ∈ [10, 11] µm — paper says "standard SMF" but never the exact MFD.
  - **mesh** — paper does not state; recommend λ/20 per Lumerical conventions.
  - **PML** — not stated.
- **Outputs unlocked**:
  - CE_u,2D = 73 %, BW_u,2D = 72 nm.
  - CE_a,2D = 91 %, BW_a,2D = 70 nm.
  - Verifies the Eq. (1)+(2) apodisation rationale against actual FDTD output.

## 3. 3D-FDTD — HPW-1 full coupler (Fig 3a–d)

- **Inputs**:
  - HPW-1 2D grating (apodized) parameters from §2 above.
  - Two-stage taper: W₁ ≈ 7.5 µm, W₂ = 500 nm, W₃ = 100 nm; L₁ = ??? (paper does not state), L₂ = 3000 nm, L_c = 500 nm.
  - Focusing geometry α_f = 45°.
- **Solver inputs to declare**:
  - **L₁** ∈ unknown — sweep 20–80 µm and report the best.
  - **focusing-ellipse parameters** — derived from α_f and W₁ but the explicit ellipse equation is not given.
- **Outputs unlocked**:
  - F3a: CE(W₂) curve with peak 84.3 % at W₂ = 500 nm (also recovers the missing L₁).
  - F3b: η(L₂) with peak 94.9 % at L₂ = 3 µm.
  - F3c: CE(α_f) with peak 79 % at 45°.
  - F3d: CE(λ) one-stage (73 %, BW 71 nm) and two-stage (79 %, BW 73 nm).
  - F3e: field maps + mode profile + A_eff = 0.2668 µm² (cross-check the 1.3 mode-solver result).
  - Loss decomposition into back-scatter / top-reflection / metal-absorption / other-modes / mode-mismatch monitors.

## 4. 3D-FDTD — HPW-2, HPW-3, HPW-4 (Fig 4b, 6b, 7b)

Same shape as §3, with the stack and grating values from §4c.

- **Outputs unlocked**: CE_i, BW_i, λ_center_i, and per-HPW loss decomposition.
- **Special note**: HPW-3 has the most internally inconsistent data — paper text gives both "Si slab 182 nm + rib 68 nm" *and* etch depth 68 nm "in a single step". The 3D model should reproduce that geometry exactly to match the published 47 % CE.

## 5. 3D-FDTD — fabrication tolerance (Fig 8)

A solver pass over the HPW-1 geometry with each of the perturbations listed in §4c
(groove width ±10 / ±20 nm, Si thickness ±20 nm, etch depth ±20 nm, SiO₂ intermediate
±10 nm, SiO₂ cladding ±400 nm). Each row is a separate 3D-FDTD run.

- **Outputs unlocked**: the 7 curves of Fig 8 and the supporting scalars (ΔCE, Δλ).
- **Special note**: only 4 of the 7 curves were recoverable from the extracted plot
  data (Si-thickness branch missing). A solver pass closes that gap and lets us
  re-test the paper's ±30 nm λ shift claim, which is currently unverified.

## 6. Solver-input parameter ranges (for the marimo sweep)

| symbol | nominal | range | unit | rationale |
|---|---|---|---|---|
| `n_eff_unetched_TM0_HPW1` | 2.05 | 1.90 – 2.30 | – | back-solved from Bragg with P=725, f=0.80, θ=10°, n₀=1.445 |
| `n_eff_etched_TM0_HPW1` | 1.55 | 1.40 – 1.70 | – | ≈ 0.5 below unetched value (TM₀ in 153 nm Si is much weaker) |
| `Im_n_eff_HPW1_100nm` | 2.85e-3 | 1e-3 – 1e-2 | – | so that α matches 0.10 dB/µm (HPW-1); 1e-2 covers HPW-2 (0.28 dB/µm) |
| `MFD` | 10.4 | 9.5 – 11.0 | µm | standard SMF-28 |
| `L₁` | 50 | 20 – 80 | µm | not stated; sweep needed |
| `dispersion(λ)` | constant @1550 | full Palik/Malitson over 1450–1650 nm | – | needed for BW |

## 7. What this means for the digital-twin

After Steps 1–8, the algebra side is closed: Eq. (1), Eq. (2), composition arithmetic,
loss-budget arithmetic, dB conversion, indirect-CE bound, material/permittivity
cross-checks, and the mode-area-vs-α ordering all PASS or have a documented
disposition. Everything else needs the Maxwell/mode solver.

The marimo notebook should expose §6's parameter ranges as sliders, run the §1–5
solvers, and emit the same gate table that `verify.py` produces — that is the
end-state of this digital twin.
