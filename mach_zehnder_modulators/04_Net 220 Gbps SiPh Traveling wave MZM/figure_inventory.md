# Step 1 — Figure Inventory (in-scope figures only)

Paper: Alam et al., JLT 39(13), 2021. In-scope = Sec. II = Figs 1–3 + Table I.

Type tags: `schematic` | `mode-profile-image` | `1D-trace` | `multi-trace` | `field-snapshot` | `table-like-plot`.

---

## Fig. 1 — Modulator architecture (3 panels)

### Fig. 1(a) — img-1.png — `schematic`
- **Content:** TW-MZM top-view: two waveguide arms (red), S and G electrodes (black), v_sig RF source, V_bias DC source applied between arms via a common N++ region with a feed inductor (white block), 35 Ω on-chip termination at the far end, optical input E_in,opt and output E_out,opt.
- **Annotations:** "S" (signal), "G" (ground), "v_sig", "V_bias", "35 Ω", "E_in,opt", "E_out,opt", "(a)".
- **No data to extract.** Use for display + as visual reference for the RF circuit topology that motivates the S11/S21 reflection model.

### Fig. 1(b) — img-2.png — `schematic`
- **Content:** SPP-MZM cross-section. Two PN junctions (P++/P+/P/N/N+/N++) sit symmetrically about a central N++ DC bias contact. M1/M2 metal layers via vias (left and right), SiO₂ cladding, BOX (buried oxide), Si substrate.
- **Annotations:** "M1", "M2", "DC bias", "SiO₂", "P++", "P+", "P", "N", "N+", "N++", "Vias", "BOX", "Si substrate", "(b)".
- **No data to extract.** Reference for: (i) doping profile that sets the depletion physics, (ii) Series push-pull topology (PN junctions back-to-back) that halves capacitance and doubles junction resistance per arm.

### Fig. 1(c) — img-3.png — `schematic`
- **Content:** Layout of one MZM: RF GS pads (left) → traveling-wave electrode of length 1.5 or 2.5 mm → 35 Ω OCT (right). Grating couplers at top-right for I/O. Thermo-optic phase tuners and DC pads at bottom.
- **Annotations:** "RF Pads (GS)", "1.5 mm/2.5 mm" (electrode length L_RF; also = phase shifter length L_PS), "Thermo optic phase tuners", "DC Pads", "Grating Coupler", "35 Ω OCT", "(c)".
- **No data to extract.** Provides the geometric length input for the RF + EO models.

---

## Fig. 2 — Small-signal response (2 panels)

Caption verbatim: *"Measured small-signal response of the MZMs (E-O |S21| is normalized to 1.5 GHz): C-band (L) MZM (top), and O-band (L) MZM (bottom)."*

### Fig. 2 (top) — img-4.png — `multi-trace` (dual y-axis)
- **Content:** 3 solid (S21) + 3 dashed (S11) curves for the C-band L MZM (2.5 mm).
- **Left y-axis:** "Rel. E-O |S21| [dB]", range ≈ [-5, 1] dB. **Normalized to 1.5 GHz.**
- **Right y-axis:** "E-E |S11| [dB]", range [-50, -10] dB.
- **x-axis:** "Frequency [GHz]", 0–50 GHz (LCA limit).
- **Legend (bias):** -6 V, -3 V, -1 V. Colors: -6V red, -3V blue, -1V black (solid for S21, dashed-same-color for S11).
- **Annotations on-figure:** "-3 dB" horizontal dashed line at the S21 -3 dB level; arrow callouts (left↑) on S21 trio and (right↑) on S11 trio identifying which axis they belong to.
- **Data to extract:** 6 curves total (3 biases × {S21 solid, S11 dashed}).
- **Conventions to preserve:**
  - S21 is **relative**, not absolute (renormalized to 0 dB at 1.5 GHz).
  - S11 is on a right axis; reading both from one PNG requires careful axis tagging in the CSV.

### Fig. 2 (bottom) — img-5.png — `multi-trace` (dual y-axis)
- **Content:** 3 solid (S21) + 3 dashed (S11) curves for the O-band L MZM (2.5 mm).
- **Axes & ranges:** same as img-4.
- **Legend (bias):** **-3 V, -2 V, -1 V** (NOTE: O-band only sweeps to -3 V; C-band reaches -6 V — asymmetric sweep range).
- **Colors:** -3V red, -2V blue, -1V black.
- **Annotations:** same "-3 dB" horizontal reference; same left↑ / right↑ callouts.
- **Data to extract:** 6 curves total (3 biases × {S21, S11}).

**Common notes for Fig. 2 extractions:**
- S11 has a deep null near ~17 GHz (O-band) / ~19 GHz (C-band) — a real feature of the loaded-line resonance, not a digitization artifact.
- S21 has gain peaking near ~12 GHz (from impedance mismatch Z₀ = 50 Ω vs Z_OCT = 35 Ω) — preserved in extracted curves.
- Both curves are noisy at f > 35 GHz; noise floor is part of the measurement, not extraction error.

---

## Fig. 3 — DC transfer function (2 panels)

Caption verbatim: *"Measured MZM DC transfer function at different DC bias voltage for the O- and C-band (L) MZM."*

### Fig. 3 (O-band) — img-6.png — `multi-trace`
- **Content:** 3 DC TF curves at different reverse bias.
- **y-axis:** "Norm. Power", range [0, 1] (normalized to max at -3 V reverse bias per paper text).
- **x-axis:** "V_arm1 = -V_arm2 [V]", range ≈ [-2.2, 2.0] V (differential push-pull sweep).
- **Legend (bias):** -3 V (red), -2 V (blue), -1 V (black).
- **In-figure label:** "O-band, L".
- **Conventions:**
  - Power normalization done w.r.t. **maximum at -3 V reverse bias** (paper §II, last paragraph before Table I) — so the -2 V and -1 V curves do not reach 1.0 (smaller max). This is a real physical effect (less depletion → more carrier-induced absorption → lower throughput).
  - Vπ extraction (per paper): Vπ = V_TF,max − V_TF,min using **differential** V_arm1 sweep. Paper-specific definition: for O-band L at -2 V bias, P_max at V_arm1 = +1.35 V, P_min at V_arm1 = -1.35 V → Vπ = 2 × 1.35 = 2.7 V?? **(No — paper says Vπ = 5.4 V for O-band L at -2 V.)** Reading the definition: V_TF,max is the **total** bias difference V_arm1 − V_arm2 = +1.35 − (−1.35) = 2.7 V; V_TF,min = −2.7 V; Vπ = V_TF,max − V_TF,min = 2.7 − (−2.7) = 5.4 V. ✓ Will encode this exactly in `device_dc.py`.

### Fig. 3 (C-band) — img-7.png — `multi-trace`
- **Content:** Same axes and 3-bias structure as img-6.
- **x-axis range:** ≈ [-2.5, 2.2] V (slightly wider than O-band because Vπ is larger — needs more swing to hit P_min).
- **In-figure label:** "C-band, L".
- **Vπ from paper:** 7.6 V at -2 V bias.

---

## Table I (parameters, transcribed)

| Metric | O-band MZM (S, 1.5 mm) | O-band MZM (L, 2.5 mm) | C-band MZM (L, 2.5 mm) |
|---|---|---|---|
| Phase shifter length L_PS (mm) | 1.5 | 2.5 | 2.5 |
| DC Vπ (V), at -2 V bias | 6.6 | 5.4 | 7.6 |
| 3-dB E-O BW (GHz), at -3 V bias | > 50 | 47 | 46 |
| BW / Vπ (GHz/V) | > 7.5 | 8.7 | 5.9 |
| Total optical propagation loss (dB) | 4 | 5.4 | 8.4 |

- The S-modulator's Fig. 2 S21 is **not shown** in the paper (text says so).
- Vπ·L FOM: 5.4 V × 2.5 mm = 13.5 V·mm (O-band L); 7.6 × 2.5 = 19 V·mm (C-band L); 6.6 × 1.5 = 9.9 V·mm (O-band S) — informative cross-check but **not** a Table I row.
- BW/Vπ values are computed from the BW and Vπ columns: 47/5.4 = **8.70** GHz/V ✓ ; 46/7.6 = **6.05** GHz/V (paper says 5.9 — small rounding discrepancy worth verifying in Step 8).

---

## Conventions register (to enforce in `params.yaml`)

| Convention | Value / rule | Source |
|---|---|---|
| S21 normalization | 0 dB at f = 1.5 GHz | Fig. 2 caption |
| Vπ definition | Differential SPP: Vπ = V_TF,max − V_TF,min with V_TF = V_arm1 − V_arm2 = 2·V_arm1 | Paper §II |
| Reverse bias sign | Paper labels bias as negative (e.g., "-3 V") meaning a 3 V reverse bias | Throughout |
| Power normalization in Fig. 3 | Max power at -3 V reverse bias = 1.0 | Paper §II |
| Source impedance | 50 Ω | Fig. 1(a) + text |
| Termination impedance Z_OCT | 35 Ω | Table II of Sec II, also Fig. 1(a) |
| Phase shifter length L_PS | 1.5 mm (S) or 2.5 mm (L) | Fig. 1(c), Table I |
| Operating wavelength | λ_O = 1302.8 nm, λ_C = 1550 nm | Sec. III, used here for Δφ |

---

## Output of this step
- This file (`figure_inventory.md`) — formal type-tagged inventory.
- Confirmed list of extractions for Step 2: `img-4.png`, `img-5.png`, `img-6.png`, `img-7.png`.
- All conventions captured for the `params.yaml` (Step 4c) and `verify.py` (Step 7).
