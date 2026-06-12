# Figure inventory — Han et al. 2023  (Step 1)

23 raster images (`img-1.png` … `img-23.png`) parsed from the PDF. Below: each image is classified as one of `schematic` | `mode-profile-image` | `1D-trace` | `multi-trace` | `field-snapshot` | `table-like-plot` | `micrograph` | `2D-map` | `eye-diagram`, with paper-figure attribution, a one-line content summary, axes/units (where applicable), and CSV availability.

Attribution for CSV-bearing images is taken from `han2023_figure_analysis.py` (confirmed by CSV column names). Attribution for non-CSV images is inferred from PDF layout order and the Fig. 1/2/3/4 captions in the paper markdown (lines 62, 92, 127, 158); items flagged `[unverified]` need a direct image inspection at Step 2 to confirm.

## Fig. 1 — Slow-light effect in cascade corrugated waveguide

| img | Paper panel | Type | Content | Axes / units | CSV |
|-----|-------------|------|---------|--------------|-----|
| img-1 | Fig. 1A | `schematic` | SOI slow-light modulator: fishbone Bragg gratings + λ/4 phase-shifter regions forming MZI arms. | — | — |
| img-2 | Fig. 1B | `multi-trace` | Bulk band structure near X-point: TE-A, TE-B bulk bands + mid-gap mode, showing bandgap Δ. | `ka/2π` (dimensionless) vs `frequency (a/λ)` (dimensionless) | ✓ `img-2_plot_data.csv` (4 series) |
| img-3 | Fig. 1C | `mode-profile-image` | H_z magnetic field distributions of TE-A (bottom), mid-gap (middle), TE-B (top) supercell modes. | spatial (a.u.) | — |
| img-4 | Fig. 1D | `1D-trace` | Dispersions of three supercell bands (TE-A, mid-gap, TE-B) — folded-zone plot. `[unverified]` | `k` (or normalized k) vs `frequency` | — |
| img-5 | Fig. 1E | `multi-trace` | Transmission spectra of the three supercell bands; mid-gap passband ~11 nm. | `λ` (nm) vs `T` (dB) | ✓ `img-5_plot_data.csv` (4 series) |
| img-6 | Fig. 1F | `1D-trace` | Group index `n_g(λ)` of mid-gap band; plateau `n_g ≈ 6.1` at center. | `λ` (nm) vs `n_g` (dimensionless) | ✓ `img-6_plot_data.csv` |

## Fig. 2 — Design maps

| img | Paper panel | Type | Content | Axes / units | CSV |
|-----|-------------|------|---------|--------------|-----|
| img-7 | Fig. 2A | `schematic` | Device geometry + PN doping configuration (rib waveguide cross-section + electrodes). | — | — |
| img-8 | Fig. 2B | `2D-map` (sampled) | Efficiency-factor map over (N_p, N_r). Star = design point (N_p=20, N_r=10). | `N_p` vs `N_r` (both dimensionless), color = η (π/V) | ✓ `img-8_plot_data.csv` (sampled grid points) |
| img-9 | Fig. 2C | `2D-map` | Q-factor map over (N_p, N_r). | `N_p` vs `N_r`, color = Q (dimensionless) | — |
| img-10 | Fig. 2D | `2D-map` | Optical-bandwidth map BW_O(N_p, N_r). | `N_p` vs `N_r`, color = BW_O (GHz) | — |
| img-11 | Fig. 2E | `multi-trace` | Efficiency factor η vs reverse-bias V at 3 doping levels (low / med / high). | `V` (V) vs `η` (π/V) | ✓ `img-11_plot_data.csv` (3 series) |
| img-12 | Fig. 2F | `multi-trace` | BW_E vs reverse-bias V at 3 doping levels. | `V` (V) vs `BW_E` (GHz) | ✓ `img-12_plot_data.csv` (3 series) |
| img-13 | Fig. 2G | `multi-trace` | Normalized electrode-loss S21 vs frequency for 4 device lengths (~100/150/200/300 μm). | `f` (GHz) vs `S21` (dB) | ✓ `img-13_plot_data.csv` (4 series) |

## Fig. 3 — Fabrication

| img | Paper panel | Type | Content | Axes / units | CSV |
|-----|-------------|------|---------|--------------|-----|
| img-14 | Fig. 3A | `micrograph` | Optical micrograph of fabricated MZI modulator (two 124 μm arms). | scale bar | — |
| img-15 | Fig. 3B | `micrograph` | SEM zoom of corrugated waveguide showing rounded grating teeth + λ/4 phase shifter. | scale bar | — |

## Fig. 4 — Characterization

Fig. 4 has 9 sub-panels (A–I) but only 8 raster images (img-16 … img-23). The most plausible mapping (treating Fig. 4F + 4G as one combined "multiwavelength scheme + per-λ metrics" panel, or 4E top+bottom eye diagrams as one image) is below. The attributions for img-17 / img-19 / img-20 / img-21 are `[unverified]` and need direct inspection at Step 2.

| img | Paper panel | Type | Content | Axes / units | CSV |
|-----|-------------|------|---------|--------------|-----|
| img-16 | Fig. 4A | `schematic` | Measurement system: tunable CW laser + RF + DUT + scope. | — | — |
| img-17 | Fig. 4B | `1D-trace` | Measured + designed transmission spectrum, 1460–1640 nm. `[unverified]` | `λ` (nm) vs `T` (dB) | — |
| img-18 | Fig. 4D | `multi-trace` | Measured (blue) + fitted (red) S21 — the headline 110 GHz EO bandwidth. | `f` (GHz) vs `S21` (dB) | ✓ `img-18_plot_data.csv` (2 series) |
| img-19 | Fig. 4C | `1D-trace` | Mid-gap passband zoom-in, 8 nm flat-top, 55 dB rejection ratio. `[unverified]` | `λ` (nm) vs `T` (dB) | — |
| img-20 | Fig. 4E | `eye-diagram` | DSP-free OOK eye diagrams at 100 Gbps (top) and 112 Gbps (bottom). | scope time × amplitude | — |
| img-21 | Fig. 4F or 4G | `schematic` / `multi-trace` | Multiwavelength data-transmission scheme, possibly with OMA/SNR/ER panel. `[unverified]` | `λ` (nm) vs `OMA / SNR / ER` (dB) | — |
| img-22 | Fig. 4H | `multi-trace` | BER vs wavelength at 4 data rates (70 / 84 / 98 / 112 Gbps), HD-FEC + SD-FEC thresholds. | `λ` (nm) vs `BER` (log) | ✓ `img-22_plot_data.csv` (4 series) |
| img-23 | Fig. 4I | `multi-trace` | BER vs received optical power at 70–112 Gbps. | `P_recv` (dBm) vs `BER` (log) | ✓ `img-23_plot_data.csv` (≥4 series) |

## Summary

- **23 images / 19 sub-panels** (A–F=6 in Fig.1, A–G=7 in Fig.2, A–B=2 in Fig.3, A–I=9 in Fig.4 ⇒ 24 panels claimed). One Fig. 4 panel pair (4F/4G or split 4E) appears combined in the parsed images.
- **10 CSVs** cover the 1D/multi-trace and the (sampled) 2D-map for Fig. 2B: figures 1B, 1E, 1F, 2B, 2E, 2F, 2G, 4D, 4H, 4I.
- **Trace data missing CSVs**: Fig. 1D (dispersion), Fig. 2C / 2D (Q-factor and BW_O maps — both 2D and harder to extract without losing the metric), Fig. 4B (broadband transmission), Fig. 4C (passband zoom), Fig. 4G (per-λ OMA/SNR/ER). Only Fig. 4C is likely worth digitizing for the reproduction (the passband-width number `Δλ = 8 nm` and rejection ratio are useful inputs).
- **Not-digitizable** (excluded by ground rules anyway): all schematics, micrographs, mode-profile images, eye diagrams.
- **4 `[unverified]` attributions** (img-4, img-17, img-19, img-21) — confirm at the head of Step 2.
