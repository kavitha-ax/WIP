# Step 9 — Follow-up: What Was Not Modeled

Each entry below states **what we couldn't reproduce**, **why** (missing input or required tool), **what would unlock it**, and **the input ranges that an interactive sweep should explore** (per the original plan's "solver-input parameters exposed as top-level constants" rule).

Bucket-C items from `params.yaml` + the FAIL/EXTRACTION-LIMITED items from `verification_report.md` are consolidated here.

---

## 1. TCAD-junction (Δn_eff(V), C_j(V), R_j(V), α(V))

**What's deferred:** Forward prediction of phase efficiency, junction capacitance, junction resistance, and bias-dependent optical loss from the PN-junction physics.

**Why:** Paper §II states "Both the O-band and C-band modulator designs use the same doping densities" but **does not give the doping levels**. Without those, we cannot compute the depletion width vs. bias, the carrier-induced index change (plasma dispersion), or the free-carrier absorption.

**What it unlocks (which OUTPUTs become reproducible):**
- `table_I.Vpi_*` from device physics rather than back-solved from measured TF.
- `table_I.total_optical_loss_*` — the bias-dependent optical loss component (the "layout error" propagation loss the paper mentions is separately a layout issue).
- The TF-normalization convention "max at -3 V" — currently treated as an input, would become an OUTPUT of TCAD.
- Bias-dependent `C_pul` for the RLGC model — letting the S11 null move with bias as observed in Fig. 2.

**Sweep ranges for the marimo notebook:**
| Parameter | Range | Unit | Notes |
|---|---|---|---|
| N⁺/P⁺ background doping | 1e17 – 1e18 | cm⁻³ | typical SiPh foundry |
| N/P implant doping | 5e17 – 5e18 | cm⁻³ | depletion-width control |
| N⁺⁺/P⁺⁺ contact doping | ≥ 1e20 | cm⁻³ | ohmic contact |
| Junction offset from waveguide center | ±50 nm | nm | sets mode/carrier overlap |

**Tool needed:** TCAD (Sentaurus / Lumerical CHARGE / Atlas) or a closed-form depletion-approximation script.

---

## 2. EM-electrode-RLGC from cross-section geometry

**What's deferred:** Forward prediction of the per-unit-length R(f), L(f), G(f), C(f) of the loaded TW electrode from the M1/M2 metal stack + via geometry + SOI substrate stackup.

**Why:** Fig. 1(b) cross-section is qualitative (no metal dimensions, via spacings, oxide thicknesses). The paper does not provide a process-design-kit cross-section.

**Current workaround:** `device_rf.fit_RLGC_to_S11()` fits RLGC to the digitized measured S11. This is option (c) of the three identified during planning: fit instead of forward-solve.

**What it unlocks:**
- Forward-prediction of S11 from geometry instead of fitting it.
- Cross-validation of the EO S21 (Eq. 7) by checking that the fitted RLGC matches the geometry-predicted RLGC.
- Sensitivity of S11 null location to electrode dimensions (currently the null shifts with bias only through C(V) in the loaded line).

**Sweep ranges:**
| Parameter | Range | Unit |
|---|---|---|
| GS pitch | 100 – 200 | µm |
| Signal-line width | 10 – 30 | µm |
| Metal stack thickness (M1 + M2) | 2 – 5 | µm |
| Substrate ε_r | 3.9 (SiO₂) → 11.9 (Si) | — | depends on BOX/SUB stack |

**Tool needed:** 2D quasi-static EM solver (ANSYS Q3D, COMSOL AC/DC, Sonnet) — **not full-wave Maxwell**; the loaded line is sub-wavelength so quasi-static suffices.

---

## 3. Mode-solver inputs (waveguide width, n_g, mode/carrier overlap)

**What's deferred:**
- Single-mode rib waveguide width per band (paper: "A reduced waveguide width is used for the O-band design" — no number).
- Group index n_g (currently fixed = **3.9** per user direction; literature ballpark for both bands).
- Mode-carrier overlap factor Γ — appears in the conversion from junction Δn at the doped region to effective Δn_eff for the propagating mode.

**Why:** Paper does not state these.

**What it unlocks:**
- Forward prediction of Vπ from junction Δn × Γ × L_PS instead of back-solving.
- Velocity-mismatch term Δβ(f) in Eq. 7 becomes calibrated rather than approximated.
- Closing the loop with TCAD (#1): TCAD gives carrier profile; mode solver gives mode profile; their overlap gives Δn_eff(V).

**Sweep ranges:**
| Parameter | Range | Unit |
|---|---|---|
| Waveguide width O-band | 400 – 480 | nm | narrower for single-mode at 1310 nm |
| Waveguide width C-band | 480 – 550 | nm |
| Rib slab height | 70 – 130 | nm |
| Optical n_g | 3.6 – 4.3 | — | per Step 4c's prior range |
| Mode/carrier overlap Γ | 0.10 – 0.35 | — | typical SiPh depletion modulator |

**Tool needed:** Mode solver (Lumerical MODE, COMSOL Wave Optics, Tidy3D EME).

---

## 4. S21 per-bias extraction quality (FAIL from Step 8)

**What's deferred:** Numerical reproduction of the 47 GHz / 46 GHz 3-dB BW values from digitized data — currently EXTRACTION-LIMITED because AxPlotToData's color-clustering merges traces.

**Why:** Three same-color-class traces overlap densely in pixel space; the extractor cannot cleanly separate "red -3 V" from "blue -2 V" from "black -1 V" at frequencies where they cross.

**This is NOT a physics gap** — it's a data-pipeline gap.

**What unlocks it:**
- Re-extract Fig. 2 with a per-color isolation pass before feeding the extractor (analogous to `suppress_solid_traces.py` for S11 but with the inverse target).
- OR fit the paper's *visual anchors* directly: peak at 12 GHz, -3 dB at 47/46 GHz, monotonic decline. The RLGC + n_g parameters in `params.yaml` already define a parametric model that can be fit to these anchors.

**Sweep ranges:** see #2 above (the RLGC parameters are the controls for the S21 shape under the closed-form Chung model).

**Tool needed:** Image-processing pass (PIL + scipy.ndimage) per the `suppress_solid_traces.py` pattern, or a manual digitization of ~10 anchor points per curve using a tool like WebPlotDigitizer.

---

## 5. Process-calibration loss component (the "layout error" in Table I)

**What's deferred:** Decomposition of the total optical propagation loss (4 / 5.4 / 8.4 dB) into:
- Grating-coupler loss × 2 (≈ 7.5 dB O, 9.5 dB C — paper states)
- PN-junction propagation loss (carrier-induced free-carrier absorption) — bucket-1 territory.
- Excess loss from the "layout error: exaggerated proximity of P⁺ and N⁺ doped regions with the optical waveguide" — process-specific, not modeled.

**Why:** The layout error is unique to this tape-out; not a physically modelable input without knowing the actual misalignment.

**What it unlocks:** Cleaner pass on the Total Loss row of Table I if the GC and junction losses are subtracted and the residual is attributed to the layout error.

**Tool needed:** Process documentation or measurement of a separate test structure (a straight rib waveguide of known length on the same chip would give the propagation loss directly).

---

## Cross-reference

| Followup item | Affected verification IDs (Step 8) | Affected params.yaml entries |
|---|---|---|
| 1. TCAD-junction | 12, 15, 16, 17 (DEFERRED loss + Vπ-O-S) | `Vpi_O_S`, `total_optical_loss_*` |
| 2. EM-electrode-RLGC | (none directly; enables forward-prediction of #9, #10) | `R_pul`, `L_pul`, `G_pul`, `C_pul` |
| 3. Mode-solver | (would let `n_g_optical_*` be per-band instead of fixed 3.9) | `n_g_optical_O`, `n_g_optical_C`, the `delta_n_eff_*` nulls in `params.yaml` |
| 4. S21 re-extraction | 8 (FAIL), 9, 10 (EXTRACTION-LIMITED) | `BW_3dB_O_L`, `BW_3dB_C_L`, `S21_peak_freq` |
| 5. Loss decomposition | 15, 16, 17 (DEFERRED loss) | `total_optical_loss_*` |

## Summary

The Sec. II device twin reproduces **all headline Table I claims for the L variants** (Vπ, FOM) and the qualitative S11 picture, **but fails to numerically reproduce the 47/46 GHz BW under the present extraction pipeline**. The failure is a data-pipeline gap (#4), not a physics gap. Five concrete follow-ups documented above; #4 is the highest-impact and lowest-effort to address next.
