# Step 0 — Audit of Existing Artifacts

**Paper:** Alam et al., "Net 220 Gbps/λ IM/DD Transmission in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM," JLT 39(13), Jul 2021.

**Scope (this reproduction effort):** device-only — Sec. II (Figs 1–3, Table I).
Sec. III–V (BER / NGMI / DSP / transmission) is **deferred**.

---

## 1. Image → Figure mapping (all 21 images)

| Image | Figure | Content | In scope? |
|---|---|---|---|
| img-1 | Fig. 1(a) | TW-MZM top-view schematic (S/G electrodes, v_sig, V_bias, 35 Ω OCT, E_in/E_out) | ✅ display only (schematic, no extraction) |
| img-2 | Fig. 1(b) | SPP-MZM cross-section (M1/M2, P++/P+/P/N/N+/N++, BOX, Si sub, vias, SiO₂) | ✅ display only |
| img-3 | Fig. 1(c) | SPP-MZM layout (1.5/2.5 mm, RF pads GS, DC pads, thermal tuners, GC, 35 Ω OCT) | ✅ display only |
| **img-4** | **Fig. 2 top** | **C-band (L) MZM E-O \|S21\| (solid, left axis) + E-E \|S11\| (dashed, right axis) at V_bias = -6/-3/-1 V; S21 normalized to 1.5 GHz** | ✅ **extract** |
| **img-5** | **Fig. 2 bottom** | **O-band (L) MZM \|S21\| + \|S11\| at V_bias = -3/-2/-1 V; S21 normalized to 1.5 GHz** | ✅ **extract** |
| **img-6** | **Fig. 3 (O-band)** | **O-band (L) DC transfer function: Norm. Power vs V_arm1 = -V_arm2, at -3/-2/-1 V reverse bias** | ✅ **extract** |
| **img-7** | **Fig. 3 (C-band)** | **C-band (L) DC transfer function, same axes** | ✅ **extract** |
| img-8 | Fig. 4 | Experimental setup + DSP block diagram | ❌ out of scope |
| img-9..img-21 | Figs 5–16 | BER, NGMI, IBPS, eye diagrams, electrical spectra | ❌ out of scope (Sec IV+) |

**Two more in-scope artifacts** that are not images:
- **Table I** — Phase shifter length, DC Vπ, 3-dB BW, BW/Vπ, optical loss, for {O-band S, O-band L, C-band L}. Already in markdown.
- **Equations in text** — Δφ = 2π·Δn_eff(V)·L/λ ; Vπ = V_TF,max − V_TF,min (differential SPP definition); P_out/P_in = ½(1 + cos Δφ). Will be transcribed in Step 4b.

---

## 2. Existing CSV inventory (all out of scope)

| CSV (`..._img-N_plot_data.csv`) | Figure | Series | Rows | In scope? |
|---|---|---|---|---|
| img-9  | Fig. 5  | PAM4/6/8 BER vs interface rate | 3001 | ❌ |
| img-10 | Fig. 6  | NGMI vs FFE taps | 1509 | ❌ |
| img-11 | Fig. 7  | PAM8 NGMI FFE/VNLE, B2B & 2 km | 2001 | ❌ |
| img-12 | Fig. 8  | NGMI vs ROP (88/90 Gbaud) | 1266 | ❌ |
| img-15 | Fig. 11 | NGMI vs IBPS | 647 | ❌ |
| img-17 | Fig. 13 | 10 km NGMI vs rate | 1074 | ❌ |
| img-19 | Fig. 15 (BER) | C-band PAM4/PAM6 BER | 1225 | ❌ |
| img-20 | Fig. 15 (NGMI) | C-band PAM8 NGMI | 1001 | ❌ |

**Schema (consistent across all 8):** `series_id, x_value, y_value` — rasterized point clouds from AxPlotToData.
**Action:** Move to `legacy_outofscope_csvs/` to keep the workspace clean; do not delete (will be needed if/when BER scope is re-opened). Keep `validate_figures*.py` next to them.

**Missing CSVs for in-scope figures:** img-4, img-5, img-6, img-7. **All four require fresh extraction in Step 2.**

---

## 3. Validation script inventory

| File | Touches | In scope? | Disposition |
|---|---|---|---|
| `validate_figures.py`  | img-9, 10, 12, 17 (Figs 5, 6, 8, 13) | ❌ | Move to `legacy_outofscope_csvs/` |
| `validate_figures2.py` | img-11, 15, 19, 20 (Figs 7, 11, 15) | ❌ | Move to `legacy_outofscope_csvs/` |
| `figure_validation_Alam2021.md` | Figs 2 (visual), 5, 6, 8, 13 | partial | **Keep**: Fig. 2 visual checks (12 GHz peak, ~47 GHz 3-dB, S11 < -10 dB) are useful sanity targets when Step 8 verifies the freshly extracted CSVs. |
| `figure_validation_Alam2021_part2.md` | Figs 7, 9, 10, 11, 12, 14, 15, 16 | ❌ | Keep as-is (read-only legacy) |

Note: the Fig. 2 entry in `figure_validation_Alam2021.md` is **visual only** — explicitly says "This is a visual confirmation, not a numeric extraction (the response is noisy at high frequency)." So it provides ballpark targets (peak ≈ +1 dB at 11–12 GHz, 3-dB ≈ 46–47 GHz, S11 deep null ~17 GHz, S11 elsewhere < -10 dB) but no quantitative reference for the new extractions.

---

## 4. Audit verdicts (action register)

| ID | Item | Verdict | Action |
|---|---|---|---|
| A1 | img-1, img-2, img-3 (Fig. 1 schematics) | usable, display only | embed in Step 3 / marimo Figures tab |
| A2 | img-4 (Fig. 2 C-band L S21/S11) | **needs extraction** | Step 2: 6 traces (3 bias × {S21 solid, S11 dashed}); axes 0–50 GHz × [-5,1] dB (left) / [-50,-10] dB (right) |
| A3 | img-5 (Fig. 2 O-band L S21/S11) | **needs extraction** | Step 2: 6 traces (different bias set: -3/-2/-1 V) |
| A4 | img-6 (Fig. 3 O-band L DC TF) | **needs extraction** | Step 2: 3 traces (-3/-2/-1 V) on Norm. Power vs V_arm1 ∈ [-2.5, 2.5] V |
| A5 | img-7 (Fig. 3 C-band L DC TF) | **needs extraction** | Step 2: 3 traces (-3/-2/-1 V) |
| A6 | Table I | usable as-is | transcribed into `params.yaml` in Step 4c |
| A7 | 8 out-of-scope CSVs + 2 validate scripts | quarantine | move to `legacy_outofscope_csvs/` |
| A8 | `figure_validation_Alam2021.md` Fig. 2 visual targets | useful as sanity checks | reference in Step 8 verification |
| A9 | `figure_validation_Alam2021*.md` (rest) | out of scope, archival | keep at root, do not modify |

---

## 5. Key observations carried forward

- **Multi-bias data is richer than the headline.** Paper text only quotes the -3 V S21 BW (47 GHz) and the -2 V DC TF (Vπ = 5.4 / 7.6 V). But Figs 2–3 contain three bias curves each. **This enables a reproducibility cross-check** of Vπ(V_bias) and BW(V_bias), beyond just the single quoted numbers — and exposes the C(V) / α(V) dependence implicitly.
- **S21 normalization to 1.5 GHz is a paper-specific convention** — must be preserved in any reproduction or `verify.py` will mis-flag DC offset as failure.
- **C-band Fig. 2 spans bias up to -6 V; O-band only to -3 V.** Different range. Param table must note this.
- **DC TF x-axis is V_arm1 = -V_arm2** (differential SPP convention). Single-ended sweeps from a TCAD would not be directly comparable without conversion.
- **No solver inputs needed for Sec II** under the chosen approach: RLGC will be fitted to measured S11 (option (c) from prior discussion), not derived from cross-section geometry.

---

## 6. Folder layout proposed for next steps

```
04_Net 220 Gbps SiPh Traveling wave MZM/
├── audit.md                              # this file
├── params.yaml                           # Step 4c (single source of truth)
├── reproduce/                            # Step 7
│   ├── params.py
│   ├── device_dc.py
│   ├── device_rf.py
│   ├── verify.py
│   └── replot.py
├── extracted/                            # Step 2 outputs
│   ├── img-4_C-band_S21_S11.csv
│   ├── img-5_O-band_S21_S11.csv
│   ├── img-6_O-band_DC_TF.csv
│   └── img-7_C-band_DC_TF.csv
├── figures_out/                          # Step 3 + Step 8 outputs
│   ├── fig2_C_side_by_side.png
│   ├── fig2_O_side_by_side.png
│   ├── fig3_O_side_by_side.png
│   └── fig3_C_side_by_side.png
├── verification_report.md                # Step 8
├── followup_unmodeled.md                 # Step 9
├── notebook.py                           # Step 10 (marimo)
└── legacy_outofscope_csvs/                # quarantined
    ├── ..._img-9_plot_data.csv
    ├── ..._img-10_plot_data.csv
    ├── ..._img-11_plot_data.csv
    ├── ..._img-12_plot_data.csv
    ├── ..._img-15_plot_data.csv
    ├── ..._img-17_plot_data.csv
    ├── ..._img-19_plot_data.csv
    ├── ..._img-20_plot_data.csv
    ├── validate_figures.py
    └── validate_figures2.py
```
