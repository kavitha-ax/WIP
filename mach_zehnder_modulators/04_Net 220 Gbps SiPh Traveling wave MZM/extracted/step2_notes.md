# Step 2 — Extraction Notes

## Files produced

| Path | Source figure | Series | Rows after cleanup |
|---|---|---|---|
| `img-4_C-band_S21_S11_raw.json` | Fig. 2 (top) | 3 (S21 only, not 6) | 900 raw |
| `img-5_O-band_S21_S11_raw.json` | Fig. 2 (bottom) | 3 (S21 only, not 6) | 900 raw |
| `img-6_O-band_DC_TF_raw.json`   | Fig. 3 (O-band) | 3 | 500 raw |
| `img-7_C-band_DC_TF_raw.json`   | Fig. 3 (C-band) | 3 | 523 raw |
| `img-4_C-band_S21.csv` | post-processed | -6V/-3V/-1V | 133 |
| `img-5_O-band_S21.csv` | post-processed | -3V/-2V/-1V | 161 |
| `img-6_O-band_DC_TF.csv` | post-processed | -3V/-2V/-1V | 70 |
| `img-7_C-band_DC_TF.csv` | post-processed | -3V/-2V/-1V | 66 |
| `process_raw.py` | post-processing pipeline | — | — |

CSV schema: `bias_V, x, y, kind` where `kind ∈ {S21, TF}`.

## Post-processing pipeline (per series)
1. **Clip** to physical axis range — drops boundary-detection junk (e.g. raw img-5 had points up to 54.9 GHz despite a 50 GHz x-axis).
2. **Sort** by x.
3. **Bin-median** with 60 bins (S21) or 40 bins (TF) — collapses the rasterized point cloud into clean monotonic traces while preserving curve shape.
4. **Tag bias** by shape rule:
   - DC TF: descending peak-y order → [-3 V, -2 V, -1 V] (highest reverse bias → least carrier loss → highest max power).
   - S21: descending f_3dB order → [-3, -2, -1] (O-band) or [-6, -3, -1] (C-band). Higher reverse bias → less capacitance → wider BW.

## Quick Vπ cross-check (vs Table I, -2 V bias)

| MZM | Extracted Vπ | Paper | Rel err | Verdict |
|---|---|---|---|---|
| O-band L | 5.59 V | 5.4 V | **3.5 %** | ✓ within 5 % |
| C-band L | 7.48 V | 7.6 V | **1.6 %** | ✓ within 5 % |

Extra Vπ values (not in Table I) for follow-up cross-checks:
- O-band L @ -3 V: 6.24 V ; @ -1 V: 4.23 V (Vπ grows with depletion — physically consistent with less plasma efficiency at lower bias? actually no, lower bias → more carriers → more refractive-index shift per V → lower Vπ. Trend in extracted data is OPPOSITE. Worth a sanity look at Step 3.)
- C-band L @ -3 V: 7.99 V ; @ -1 V: −6.00 V (anomalous sign — series likely mis-tagged or has axis-crossing artefact; visual confirm at Step 3).

## Known limitations / required fixes

### ⚠️ S11 traces — recovered via solid-trace suppression (Step 2b)
The initial `AxPlotToData` pass on img-4/img-5 returned only 3 series, all on the left-axis (S21) scale, silently dropping the dashed right-axis S11 traces.

**Recovery (Step 2b, completed):** `suppress_solid_traces.py` uses scipy connected-components to detect and erase the solid S21 traces (CC size > 250 px), leaving only the dashed S11 curves visible. Cleaned images saved as `img-{4,5}_S11_only_solidless.png`. Re-extraction succeeded.

Outputs:
- `img-4_C-band_S11.csv` — 148 rows, 3 biases (-6/-3/-1 V). Extractor read y on S21 axis [-5, 1]; remapped algebraically to S11 [-50, -10] via shared pixel range.
- `img-5_O-band_S11.csv` — 129 rows, 3 biases (-3/-2/-1 V). Extractor read y on correct S11 axis directly.
- `process_S11.py` — post-processing pipeline (clip, sort, bin-median, null-depth filter).

**Sanity check (null location vs paper visual target):**

| Trace | Extracted null | Paper visual | Verdict |
|---|---|---|---|
| C-band -6V | 19.0 GHz @ -37.5 dB | ~19 GHz | ✓ |
| C-band -3V | 19.2 GHz @ -37.1 dB | ~19 GHz | ✓ |
| C-band -1V | 14.8 GHz @ -37.0 dB | (lower than higher-bias) | ✓ trend |
| O-band -3V | 12.5 GHz @ -41.4 dB | ~17 GHz | ✗ bias-tag wrong |
| O-band -2V | 13.2 GHz @ -39.0 dB | ~17 GHz | ✗ bias-tag wrong |
| O-band -1V | 17.6 GHz @ -31.6 dB | ~17 GHz | possibly correct |

**Known remaining issue (deferred to Step 3):** The bias-to-series tagging heuristic (deepest null → highest reverse bias) produces wrong assignments for O-band, and the 4th spurious series may have been mixed into the real-S11 filter. Step 3's side-by-side replots will reveal the correct bias mapping visually, and `process_S11.py` will be re-run with the corrected `bias_order`.

### ⚠️ BW criterion is sensitive to S21 tail noise
Current naive rule (`last x with y ≥ -3 dB`) picks up high-f noise excursions and reports ~49 GHz for all biases (paper says 46–47 GHz at -3 V). Fix in `verify.py`: use **first sustained drop below -3 dB** (e.g. drop sustained over a 5 GHz window).

### ⚠️ Series-tagging is heuristic
Shape rules (peak-y for TF, f_3dB for S21) work for clean curves but break when a curve is noisy or partially clipped (see C-band -1 V Vπ sign flip). For Step 3, manually verify the bias→series mapping by overlay on the original image, and codify the corrections in `process_raw.py` if needed.

## Carried-forward facts
- S21 sign convention: 0 dB normalization at f = 1.5 GHz (per Fig. 2 caption — preserved by the extractor's relative reading).
- DC TF x-axis is V_arm1 = -V_arm2; differential V_TF = 2·V_arm1. The Vπ extraction in the cross-check above accounts for this factor of 2.
- All extracted curves bound box: f ∈ [0, 50] GHz for S21; V_arm1 ∈ [-2.5, 2.0] V for TF (O), [-2.9, 2.2] V (C).
