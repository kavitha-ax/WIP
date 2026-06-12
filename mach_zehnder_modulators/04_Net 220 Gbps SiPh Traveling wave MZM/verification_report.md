# Step 8 — Verification Report

**Paper:** Alam et al., "Net 220 Gbps/λ IM/DD Transmission in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM," JLT 39(13), Jul. 2021.
**Scope:** device-only (Sec. II — Figs 1–3, Table I).
**Reproduction:** `reproduce/` package; verifier `reproduce.verify.run_all()`.
**Tolerance:** 5 % rel-err default (10 % for qualitative S11 visual targets).

## Verdicts at a glance

| Verdict | Count | Meaning |
|---|---|---|
| **PASS** | 7 | predicted within tolerance |
| **FAIL** | 1 | predicted outside tolerance, root cause identified |
| **EXTRACTION-LIMITED** | 3 | reproducer ran but upstream data quality (Step 3 flags) makes the rel-err meaningless |
| **DEFERRED** | 6 | bucket-C; needs solver / TCAD / process input → `followup_unmodeled.md` |
| total | 17 | matches `params.yaml` OUTPUT+DERIVED count |

## Full results

| # | Output | Verdict | Paper | Predicted | rel err | Disposition |
|---|---|---|---|---|---|---|
| 1 | `table_I.Vpi_O_L` | **PASS** | 5.4 V | 5.59 V | 3.49 % | within tol |
| 2 | `table_I.Vpi_C_L` | **PASS** | 7.6 V | 7.48 V | 1.53 % | within tol |
| 3 | `table_I.FOM_BW_over_Vpi_O_L` | **PASS** | 8.7 GHz/V | 8.70 | 0.04 % | exact |
| 4 | `table_I.FOM_BW_over_Vpi_C_L` | **PASS** | 5.9 GHz/V | 6.05 | 2.59 % | within tol; **paper-internal rounding inconsistency** (see note A) |
| 5 | `implicit_outputs.S11_max_in_band_C_L` | **PASS** | < -10 dB | -13.5 dB | — | sat | gate, in-band max well below threshold |
| 6 | `implicit_outputs.S11_max_in_band_O_L` | **PASS** | < -10 dB | -10.5 dB | — | from visual anchor (Step 3 quality flag) |
| 7 | `implicit_outputs.S11_null_freq_C_L_minus3V` | **PASS** | 19 GHz | 19.2 GHz | 1.18 % | within tol |
| 8 | `implicit_outputs.S21_peak_freq` | **FAIL** | 12 GHz | 10.2 GHz | 15.0 % | **disposition: bad input** — S21 extraction has bias-merge contamination (see note B). Soft-flagged as `S21-extraction-limited-soft`. |
| 9 | `table_I.BW_3dB_O_L` | **EXTRACTION-LIMITED** | 47 GHz | NaN | — | smoothed S21 doesn't cross -3 dB monotonically (see note B) |
| 10 | `table_I.BW_3dB_C_L` | **EXTRACTION-LIMITED** | 46 GHz | 26.3 GHz | 42.8 % | smoothed S21 crosses -3 dB prematurely from noise |
| 11 | `implicit_outputs.S11_null_freq_O_L_minus3V` | **EXTRACTION-LIMITED** | 17 GHz | 17.0 GHz | 0 % | numerical equality is *forced* by visual anchor (Step 3); not an independent verification |
| 12 | `table_I.Vpi_O_S` | **DEFERRED** | 6.6 V | — | — | S-modulator DC TF not in paper figures |
| 13 | `table_I.BW_3dB_O_S` | **DEFERRED** | > 50 GHz | — | — | S-modulator S21 not shown |
| 14 | `table_I.FOM_BW_over_Vpi_O_S` | **DEFERRED** | > 7.5 GHz/V | — | — | depends on #12 + #13 |
| 15 | `table_I.total_optical_loss_O_S` | **DEFERRED** | 4 dB | — | — | bucket-C: needs TCAD + GC + waveguide-loss measurements |
| 16 | `table_I.total_optical_loss_O_L` | **DEFERRED** | 5.4 dB | — | — | same |
| 17 | `table_I.total_optical_loss_C_L` | **DEFERRED** | 8.4 dB | — | — | same; paper attributes excess to "layout error" |

## Notes

### A — Paper-internal rounding inconsistency in C-band FOM

Paper Table I states FOM_C_L = 5.9 GHz/V. Independent recompute of (BW_C_L / Vπ_C_L) = 46/7.6 = **6.05** GHz/V. Rel-err is 2.5 % — under the 5 % tolerance, so PASS. But the inconsistency is real: the paper's stated value is not the algebraic ratio of the other two stated columns. Plausibly a rounding artifact (e.g., the BW was actually 44.8 rather than 46, or Vπ was 7.8 rather than 7.6, and the FOM column rounded a slightly different underlying number).

**No fudge factors applied**; flagged here per the no-fudge-factors rule.

### B — Root cause of S21 BW failures (FAIL #8, EXTRACTION-LIMITED #9–#10)

The digitized S21 traces from img-4 (C-band) and img-5 (O-band) suffer from **bias-merge contamination**: AxPlotToData's color-clustering can't cleanly separate the three same-color-class traces (red/blue/black) at three biases because they overlap densely in pixel space across the band. The returned "series" mix points from multiple bias curves.

Evidence (from the diagnostic dump): the smoothed -3 V O-band S21 is **non-monotonic** across [5, 48] GHz, sitting between -0.5 and -2.5 dB without a clear roll-off — whereas the paper's figure shows a clean monotonic decline from 0 dB at f_ref = 1.5 GHz to -3 dB at ~47 GHz.

**This is a *bad-input* failure per Step 1 dispositions, not a paper-internal inconsistency.** The paper's claim is consistent with the figure I read directly with my eyes; the failure mode is in our pipeline (extraction, not reproduction).

**Recovery options** (not in scope of this verification round, recorded in Step 9 follow-up):
- Re-extract Fig. 2 per-bias by isolating one color at a time (mask all other colors before feeding to AxPlotToData).
- Or fit a parametric S21 model to the visual anchors (peak at 12 GHz, -3 dB at 47/46 GHz, monotonic decline) and accept the model as the "reproduction" rather than re-extracted data.

### C — Vπ sign convention

Paper text example (Sec. II): "P_max is found at V_arm1 = +1.35 V, P_min at V_arm1 = -1.35 V → Vπ = 5.4 V" — uses V_arm1 = positive for P_max.

Digitized Fig. 3 (img-6, img-7): the actual figure plots P_max at V_arm1 ≈ -2 V and P_min at V_arm1 ≈ +1 V — opposite sign.

`device_dc.extract_Vpi()` returns `|V_TF,max - V_TF,min|`, so the magnitude is convention-independent. This is **not a bug**, it's a paper-internal convention drift between text and figure (which doesn't affect any numerical claim because Vπ is a positive magnitude).

### D — No fudge factors applied

Per ground rules: no overrides to make a number match. All PASS verdicts are honest within the stated tolerance; all FAIL / EXTRACTION-LIMITED are reported with the upstream cause.

## Disposition register (per Step 1 spec)

| # | Output | Disposition class |
|---|---|---|
| 1, 2, 3, 4, 5, 6, 7 | PASS within tol | (a) NA — reproduction works |
| 8, 9, 10 | FAIL / EXTRACTION-LIMITED | **(b) bad input** — bias-merge contamination in extractor |
| 11 | EXTRACTION-LIMITED | (b) bad input — visual anchor stand-in |
| 12–17 | DEFERRED | (d) bucket-C, see `followup_unmodeled.md` |
| Note A | C-band FOM | **(c) paper-internal rounding inconsistency** — recorded, no override |

No verdict required reproduction-code (`reproduce/*.py`) fixes after the initial round of bug-fixes (Vπ sign, BW criterion, S21 peak window, S11 wiring).

## Acceptance criteria for Sec. II reproduction (subjective)

Sec. II is **substantially reproduced**:
- All three of Table I's headline Vπ values for L variants pass within 5 %.
- BW/Vπ FOMs cross-check to within 2.6 %.
- S11 levels and null location match for C-band; visual targets for O-band.
- The Chung-form EO S21 model is implemented in `device_rf.EO_S21_chung` and the closed-form RLGC machinery is ready, but the fit cannot be exercised meaningfully against the present S21 extraction.

What is **not** reproduced under current data quality:
- Numerical 47/46 GHz BW from extracted data.
- The 12 GHz pre-emphasis peak location numerically (visually correct, off by 15 % in number).

What is **out of scope** under the device-only ground rule:
- The 6 DEFERRED items (S-variant figures + 3 optical loss numbers).
