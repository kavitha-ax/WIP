# CSV audit — Step 2

Status of every `*_plot_data*.csv` file in the folder. The 4 unverified image-to-figure attributions from Step 1 (img-4, img-17, img-19, img-21) are now resolved (img-21 reclassified to schematic; Fig. 4G appears to be missing from the parsed images and merged into img-22).

## Existing CSVs

| File | Paper figure | Status | Action |
|------|--------------|--------|--------|
| `img-2_plot_data.csv` | Fig. 1B band structure | ✅ OK — `ka/2π ∈ [0.45, 0.55]`, `freq(a/λ) ∈ [0.18, 0.21]` consistent with X-point neighborhood | use as-is |
| `img-5_plot_data.csv` | Fig. 1E transmission | ✅ OK — `λ ∈ [1528, 1585] nm`, `T ∈ [-59, -0.76] dB` | use as-is |
| `img-6_plot_data.csv` | Fig. 1F group index | ❌ **Columns swapped.** Column labeled `wavelength` actually holds `ng` values (0.28–20.9); column labeled `group_index_ng` holds wavelengths (1539–1561 nm). | **fixed** → `img-6_plot_data_FIXED.csv` (rename only, no re-extraction) |
| `img-8_plot_data.csv` | Fig. 2B η map (Np, Nr) | ❌ `Nr` column has nonsensical negative range [-0.35, -0.003] (should be 5–20); extracted color-encoded values instead. `Np` column is OK. | **skip** — Fig. 2B is a 2D color map; paper text gives design-point η directly, so re-extraction is not blocking. Logged for follow-up. |
| `img-11_plot_data.csv` | Fig. 2E η vs V | ✅ OK — V ∈ [0.02, 6.0] V, η ∈ [0.003, 0.108] π/V, 3 series | use as-is |
| `img-12_plot_data.csv` | Fig. 2F BW_E vs V | ✅ OK — V ∈ [0.07, 6.0] V, BW_E ∈ [54, 308] GHz, 3 series | use as-is |
| `img-13_plot_data.csv` | Fig. 2G electrode loss | ✅ OK — f ∈ [1.6, 198.8] GHz, S21 ∈ [-5.8, -0.6] dB, 4 series | use as-is |
| `img-18_plot_data.csv` | Fig. 4D S21 EO bandwidth | ✅ OK — f ∈ [0.17, 109.7] GHz, S21 ∈ [-9.96, -0.13] dB, 2 series (Measured + Fitted) | use as-is |
| `img-22_plot_data.csv` | Fig. 4G + Fig. 4H **mixed** | ❌ The parsed image contains the OMA/SNR/ER bar charts (Fig. 4G) *plus* the BER vs λ scatter (Fig. 4H) in one block. CSV mixes both: `wavelength` column has values [-14.5, 1539] (probably OMA bar heights ∪ wavelengths). | **skip** — Fig. 4G/4H are downstream OOK transmission metrics, not modulator physics. Not blocking reproduction. Logged for follow-up. |
| `img-23_plot_data.csv` | Fig. 4I BER vs received optical power | ❌ Column labeled `received_optical_power` actually contains wavelengths (1548–1556 nm). The image clearly shows X = received power in dBm (−26 to −16). Extraction landed on the wrong panel or got the axis wrong. | **skip** — Fig. 4I is downstream OOK BER characterization. Not blocking. Logged for follow-up. |

## New digitizations (this step)

| File | Paper figure | Status |
|------|--------------|--------|
| `img-4_plot_data.csv` | Fig. 1D supercell dispersions | ✅ 3 series @ 80 pts each. Series 0 (λ ∈ [1544.4, 1554.9] nm) = mid-gap mode; series 1 (λ ∈ [1570.7, 1585.5] nm) = TE-A; series 2 (λ ∈ [1516.8, 1597.3] nm, noisy) = TE-B with scattered outliers. Usable for sanity-check only. |
| `img-19_plot_data.csv` | Fig. 4C passband zoom | ✅ 2 series, λ ∈ [1542.5, 1556.6] nm, T ∈ [-56.7, -4.6] dB. Peak transmission digitized at ~-4.6 dB instead of the figure's ~-3 dB reference line — known ~1-2 dB y-axis offset in the extractor on plots with overlaid annotations; the passband **width** (the relevant quantity) is preserved. |
| `img-17_plot_data.csv` | Fig. 4B broadband transmission | ❌ Extractor returned empty (`series_points: []`). Plot has dense oscillating data with multiple overlays (shaded regions, dashed fiber-coupler spectrum, labeled bands) — too much for the tool. Not critical for reproduction (passband width is captured by img-19; broadband Bragg shape requires a Maxwell solver anyway). Logged for follow-up. |

## Quantitative cross-check on the fixed img-6

After the column swap fix, in the passband window 1545 ≤ λ ≤ 1556 nm with 4 ≤ ng ≤ 10:

- **Mean ng = 7.53**, not 6.1.

Inspection of the original image shows ng is strongly wavelength-dependent across the passband: ~12 at the band edges (1544.5, 1554.5 nm), with a noisy plateau averaging 6–8 at the center. The paper's "ng = 6.1" is the **flat-plateau minimum** near the band center (~1549–1551 nm), labeled with an arrow in Fig. 1F. The mean over the full 1545–1556 nm window is closer to 7–8.

**Consequence for the reproduction**: ng cannot be treated as a single point estimate. It is the make-or-break solver-input parameter and will be **swept** in Step 10's marimo notebook (Step 6 disposition (2)). Suggested range for the sweep, read off Fig. 1F: `ng ∈ [5.5, 8.5]`, nominal **ng = 6.1** (paper's design value at the plateau minimum).

## Items deferred to follow-up

These are not blocking Step 4+ but should be re-extracted if needed for the final notebook:

1. **img-8** (Fig. 2B η map) — needs proper 2D-map extraction or contour-level digitization.
2. **img-17** (Fig. 4B broadband transmission) — needs an extractor that handles overlay annotations, or manual digitization.
3. **img-22** (Fig. 4G + 4H combined) — needs `split_multi_plot` then per-panel extraction.
4. **img-23** (Fig. 4I BER vs Prec) — needs re-extraction with correct X-axis identification.

Items 3 and 4 only matter if the marimo notebook needs to show experimental OOK BER curves; they are not modulator-physics outputs.

## Step 3a (digitized vs original) findings

Side-by-side replots in `replot_3a_img-*.png` confirm:

- **img-6 (Fig 1F)** after column-swap fix: matches the original — band-edge peaks at λ ≈ 1544.5 and 1554.5 nm, plateau at n_g ≈ 6 in between.
- **img-18 (Fig 4D)**: `series_id=0` ("Measured") matches the original blue trace. **`series_id=1` ("Fitted") is garbage** — the extractor picked up scattered annotation points instead of the smooth red fitted curve. Step 8 must use only `series_id=0` from this CSV.
- **img-4 (Fig 1D)**: `series_id=0` (mid-gap) is clean; `series_id=1` (TE-A) reasonably matches the upper bulk band; `series_id=2` (TE-B) is contaminated by stray points around λ ≈ 1544 nm (extractor picked up legend/label text). Bulk bands are not used downstream, so this is acceptable.
- **img-19 (Fig 4C)**: shape matches; the peak transmission digitizes at ~−5 dB instead of the figure's 0/−3 dB reference — known ~3 dB systematic y-axis offset on plots with overlaid annotations. The passband **width** (the relevant quantity) is preserved.
- **img-2, img-5, img-11, img-12, img-13**: visual match between original and replot. No further fixes needed.
