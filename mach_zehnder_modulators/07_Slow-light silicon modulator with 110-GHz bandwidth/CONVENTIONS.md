# Conventions — Han et al. 2023 reproduction

Pin these down before Steps 1–10. Update with **date + reason** every change.

> **Status legend:**
> `[FIXED]` = locked, used by `reproduce.py`.
> `[TENTATIVE]` = working assumption, revisit at Step 5.
> `[TBD]` = not yet decided — must be resolved before the dependent step.

## Independent variables

- Working spectral axis: **wavelength λ in nm** for spectra (Figs. 1F, 4B, 4C, 4G), **frequency in GHz** for RF response (Fig. 4D, Fig. 2F). Frequency `f = c/λ` is derived only where formulae require it (e.g., `BW_O = c/(λ₀Q)`). `[FIXED]`
- `λ₀ = 1550 nm` reference. `[FIXED]`

## Phase / index sign

- `Δn_eff > 0` for depletion (reverse bias removes carriers ⇒ index goes up). Paper-consistent. `[FIXED]`
- Phase `φ = Δn_eff · L_eff · 2π/λ₀`; positive `φ` lags. `[FIXED]`

## Bandwidth

- `BW_E` — electrical (RC) −3 dB of the electrical transfer function (|H_E|² = 1/2 at the PN-junction node). `[FIXED]`
- `BW_O` — optical/photon-lifetime −3 dB of the optical-intensity response (|H_O|² = 1/2). `[FIXED]`
- `BW_EO` — combined small-signal **EO** −3 dB, electrical-input → optical-output. Read from the S21 fit (Fig. 4D, line 116/158). `[FIXED]`
- Paper's "110 GHz" is **EO-referred 3-dB** from a fitted S21 curve, *not* EE. The ~5 GHz gap from the 114.7 GHz Eq. 1 prediction is paper-attributed to RF probe loss (not part of the modulator model). `[FIXED] — resolved 2026-06-12 from paper §Results, line 116 & Fig. 4D caption (line 158).`
- Quadrature combination (Eq. 1) is valid because all three are −3 dB in the *power* sense of their respective transfer functions (electrical power for BW_E, optical intensity for BW_O and BW_EO). `[FIXED]`

## Vπ / efficiency

- `η_eff = φ/(π·V)` per single arm, as printed on Fig 2E. Vπ (single-arm) = 1/`η_eff`. `[FIXED]`
- Vπ (push-pull) = Vπ(single-arm) / 2. Use only when comparing to push-pull-quoted numbers. `[TENTATIVE]`
- Voltage convention: `V > 0` is **reverse bias magnitude**. `η₀(√(V+V_bi) − √V_bi)` with `V_bi > 0`. `[FIXED]`

## Loss

- Phase-shifter loss in **dB/cm** for cross-paper comparison; **dB/device** for paper-internal checks. Report both. `[FIXED]`
- Grating-coupler loss is **per coupler** (one side), unless flagged "per link" / "two-coupler total". `[FIXED]`

## Coupling / slow-light

- `κ`, `κ₀` — coupled-mode coupling per unit cell (dimensionless), passband Δλ ≈ 2κ·λ₀. `[FIXED]`
- `n_g` — passband group index, treated as `solver-input` with nominal **6.1** and range read from Fig 1F. `[TENTATIVE]`
- `L_eff = 2 N_r N_p a` — active grating length, **excludes tapers and PN-junction terminators**. Paper-fabricated 124 μm vs. nominal 120 μm — the 4 μm gap is in `INPUT`, not an error. `[FIXED]`

## Empirical-fit policy (Step 8 disposition (d))

Policy resolved 2026-06-12 by inspection of Figs. 2E/2F, 4B/4C/4D, which all carry paired *measured* + *designed/fitted* curves:

- **Measured curves** (blue traces, `n_g(λ)` from Fig 1F, measured S21 in Fig 4D, measured spectra in Fig 4B/4C, measured efficiency Fig 2E, measured BW_E Fig 2F) are **`INPUT`** — ground truth that `reproduce.py` is checked *against*, never derived. They are not themselves reproduced. `[FIXED]`
- **Designed / fitted curves** (red traces — the model predictions the paper itself prints alongside the data) are **`OUTPUT`** — `reproduce.py` should compute these from `INPUT`s in `parameters.csv` and the algebraic relations in `equations.md`. `[FIXED]`
- A measured value used as an `INPUT` to compute a downstream `OUTPUT` (e.g., measured BW_E used in Eq. 1 to predict BW_EO) is allowed, but the dependency must be recorded in `parameters.csv` so Step 8 doesn't double-count it. `[FIXED]`

## Units used in `reproduce.py`

- Length: SI (m). Plot in μm or nm.
- Frequency: Hz. Plot in GHz / THz.
- Wavelength: m. Plot in nm.
- Voltage: V. Capacitance: F. Resistance: Ω.
- Avoid mixed units inside expressions; convert at the function boundary.
