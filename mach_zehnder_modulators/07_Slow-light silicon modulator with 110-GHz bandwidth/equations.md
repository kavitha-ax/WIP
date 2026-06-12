# Equations inventory — Han et al. 2023  (Step 4b)

Paper-labeled equations are explicit `Eq. 1`, `Eq. 2`, `Eq. 3`. The remaining "support" formulas are stated inline in the text. The `[in reproduce.py]` flag marks formulas that will be implemented as pure functions in Step 7.

## Paper-labeled equations

### Eq. 1 — Combined EO bandwidth

$$\frac{1}{BW_{EO}^{2}} = \frac{1}{BW_{E}^{2}} + \frac{1}{BW_{O}^{2}}$$

- **Source:** Eq. 1, line 32. Attributed to ref. [49] (Jafari et al. 2019).
- **Dimensional check:** all three terms have units [s²·Hz⁻²], LHS = RHS = [Hz⁻²]. ✓
- **Use:** OUTPUT `BW_EO` from INPUT `BW_E`, `BW_O`. `[in reproduce.py]`
- **Limiting cases:**
  - `BW_E → ∞` ⇒ `BW_EO → BW_O` (electrical-pole-dominated removal)
  - `BW_O → ∞` ⇒ `BW_EO → BW_E`
  - `BW_E = BW_O = B` ⇒ `BW_EO = B/√2`

### Eq. 2 — Phase accumulation with slow-light enhancement  *(line 46)*

$$\phi = \Delta n_{eff} \cdot L_{eff} \cdot \frac{2\pi}{\lambda_0} = \eta \cdot n_g \cdot (2 N_r N_p a) \cdot \frac{2\pi}{\lambda_0}$$

where

$$\eta = \eta_0 \left(\sqrt{V + V_{bi}} - \sqrt{V_{bi}}\right)$$

- **Source:** Eq. 2, line 46–47. Slow-light enhancement factor `n_g` per refs. [44], [61]–[64]. Soref–Bennett plasma dispersion per ref. [48].
- **Dimensional check:** `[rad] = [1] · [1] · [m] · [m⁻¹] · [1]` ✓ (`η` and `n_g` dimensionless; `2N_rN_pa` length; `2π/λ₀` inverse length).
- **Use:** OUTPUT `φ(V)` from INPUTs `η₀`, `n_g`, geometry (`N_r`, `N_p`, `a`), bias (`V`, `V_bi`), `λ₀`. The efficiency factor `η_eff = φ/(πV)` follows directly. `[in reproduce.py]`
- **Limiting cases:**
  - `n_g → n_eff` ⇒ standard MZM phase (no slow-light enhancement)
  - `V → 0` ⇒ `η → 0` ⇒ `φ → 0`
  - `V ≫ V_bi` ⇒ `η ∝ √V` (square-root regime)
  - small `V`: `η ≈ η₀ · V/(2√V_bi)` (linear) — useful for Vπ at low bias

### Eq. 3 — Coupling coefficient (tunneling approximation)  *(line 43)*

$$\kappa = \frac{\kappa_0 \, e^{-2 N_p a \cdot \Delta}}{N_p}$$

- **Source:** Eq. 3, line 43, with the integral-form coupling from line 41 reduced via tunneling-WKB.
- **Dimensional check:** Δ has same dimension as `1/a` if the exponent is dimensionless, OR Δ is itself a (frequency-like) bandgap depth with dimensions matched by `2N_p·a·Δ` → check carefully. Paper convention has `Δ` as the gap depth in the *frequency-normalized* units (`a/λ`), in which case `2N_p·a·Δ` is the dimensionless WKB action. **`[check_dim]`** flag: this needs explicit unit annotation in `parameters.csv`.
- **Use:** OUTPUT `κ` from INPUTs `κ₀`, `Δ`, `N_p`, `a`. **Both `κ₀` and `Δ` are `solver-input`** — they come from FDTD/eigenmode of the unit-cell.
- **Consequence (line 43):** `n_g = λ₀ / (4π κ N_p a)` so `n_g = (λ₀/(4π κ₀ a)) · e^{2 N_p a · Δ}`.

## Support equations (stated inline)

### Active length  *(line 45)*

$$L = 2 N_r N_p a$$

- Geometry definition. OUTPUT in the sense that paper compares `L = 120 μm` to fabricated `L_fab = 124 μm`. `[in reproduce.py]`

### Group index from coupling  *(line 43)*

$$n_g = \frac{\lambda_0}{4\pi \kappa N_p a}$$

- OUTPUT `n_g` from `κ`, geometry, `λ₀`. Cross-check against ng at passband center. `[in reproduce.py]`

### Passband spectral width  *(line 41)*

$$\Delta\lambda \approx 2 \kappa \lambda_0$$

- OUTPUT `Δλ` from `κ`, `λ₀`. Or, run backwards: extract κ from measured Δλ. `[in reproduce.py]`

### Optical bandwidth (photon-lifetime limited)  *(line 49)*

$$BW_O = \frac{1}{2\pi\tau} = \frac{c}{\lambda_0 Q}$$

- OUTPUT `BW_O` from `Q`, `λ₀`. `[in reproduce.py]`
- **Dim. check:** `[Hz] = [m/s] / ([m]·[1])` ✓.

### Q-factor decomposition  *(line 49)*

$$\frac{1}{Q} = \frac{1}{Q_{loading}} + \frac{1}{Q_{propagating}}$$

- OUTPUT `Q_total` from `Q_loading`, `Q_propagating`. `Q_propagating ~ 5000` is paper-stated `solver-input`. `Q_loading` from geometry / mode-end leakage (also solver-derivable, but the paper gives a number we can back-derive). `[in reproduce.py]`

### Electrical bandwidth  *(line 100)*

$$BW_E = \frac{1}{2\pi R_j C_j}$$

- OUTPUT `BW_E` from `R_j C_j`. The product `R_j C_j` is the actual paper-stated number (~0.8 ps for the design point). `[in reproduce.py]`
- **Dim. check:** `[Hz] = 1/([Ω]·[F]) = 1/[s]` ✓.

### Efficiency factor (definition)  *(line 47, line 94)*

$$\eta_{eff} \equiv \frac{\phi}{\pi V}$$

- Definitional. Vπ = `1/η_eff` (single-arm). `[in reproduce.py]`

## Not-reproducible without a solver

| Expression | Why solver-only |
|------------|-----------------|
| κ integral form (line 41): `κ = ∫d³r [ε₀(r) − ε(r)] E_O(r)·E_O(r − 2N_p a ê_c)` | needs full mode profiles `E_O(r)` |
| `κ₀` (constant from unit-cell structure) | needs eigenmode of unit cell |
| `Δ` (bandgap depth at X-point) | needs band-structure solver |
| `n_eff(λ)` for the bulk + supercell modes | eigenmode solver |
| `Q_propagating ~ 5000` | FDTD or coupled scattering simulation |
| Mode profiles of Fig. 1C | eigenmode solver |
| Bragg dispersion shape of Fig. 1B / Fig. 1D | band-structure solver |

These belong to the Step 9 follow-up register.
