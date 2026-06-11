# Step 2 — Sanity-gate report on existing extractions

Script: `sanity_gate.py` (run with `uv run python sanity_gate.py`).

## Result summary

| extraction | figure                                  | verdict | what's wrong                                                                                                         | action                                                                                  |
|------------|-----------------------------------------|---------|----------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| img-7      | Fig. 2(c) Ctl(f) — CPS, slow-wave, Cpn  | **FAIL** | Three series extracted; **two real curves are present (means 125 and 163 fF/mm)** but the dashed `Cpn ≈ 250 fF/mm` annotation was *not* captured. Series 2 (mean 225, rising) appears spurious — it does not correspond to any visible curve. | Re-extract; capture all 3 visual elements (CPS Ctl, slow-wave Ctl, dashed Cpn line).    |
| img-8      | Fig. 2(d) real(Z) — 4 curves            | **FAIL** | Only **2/4 series extracted** (means 47 Ω and 68 Ω). The 4 visually-distinct curves (CPS bare, CPS + pn loading, slow-wave bare, slow-wave + pn loading) are not all captured. | Re-extract; require 4 series.                                                            |
| img-9      | Fig. 2(e) n_eff — 4 curves              | **FAIL** | Only **2/4 series extracted** (means 3.40 and 6.24). The expected ~2.2 (CPS bare) and ~4.0 / ~4.2 (CPS+pn / slow-wave bare) curves are missing. | Re-extract; require 4 series.                                                            |
| img-15     | Fig. 5(a) optical spectra (Ref GC, Device) | **FAIL** | **`plot_info` reports axes "Frequency 0–20 GHz" / "Ltl 0–2000 nH/m" — those are Fig. 2(b) Ltl axes!** Numerical points are in those bogus coordinates. The PNG itself is correct; the prior extractor confused the metadata. | Re-extract — discard prior JSON entirely.                                                |
| img-16     | Fig. 5(b) π phase shift (3 traces)      | **FAIL** | **`plot_info` reports x="Frequency 0–40 GHz", y="RF Loss -15 to 0 dB" — Fig. 6(b) or Fig. 4(a) axes!** Only 2 series. Numerical points are in bogus coordinates. | Re-extract — discard prior JSON/CSV entirely.                                            |
| img-17     | Fig. 6(a) EO and RF S21 (6 traces)      | **FAIL** | **`plot_info` reports x="Number of delay loops 0–15", y="EO 3-dB Bandwidth 0–30 GHz" — Fig. 4(b) axes!** Six series were extracted but their y-values are in the wrong coordinate frame (and bear the wrong physical meaning). | Re-extract — discard prior JSON/CSV entirely.                                            |
| img-19     | Fig. 7(a) experiment-setup schematic    | **FAIL** | The PNG is a block-diagram schematic, not a plot. The prior extractor was misapplied; the JSON/CSV contain meaningless points. | Drop the file. **Do not** re-extract; img-19 is not a digitizable plot.                  |

## Gates not yet exercised (no prior extraction exists)

| image  | figure                       | reason a digitization is wanted                                                                                            |
|--------|------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| img-5  | Fig. 2(a) Rtl(f)             | Closed-form CPS attenuation needs the CPS Rtl curve as a target / sanity reference.                                       |
| img-6  | Fig. 2(b) Ltl(f)             | Closed-form CPS impedance needs CPS Ltl as the L source; slow-wave Ltl is the FAIL-target solver-input.                   |
| img-13 | Fig. 4(a) RF loss (3 traces) | Direct target for reproduce.py: total RF loss vs frequency. Has independent labeled marker (red dashed at 3-dB BW).        |
| img-14 | Fig. 4(b) EO BW vs N         | Direct target for reproduce.py periodic phase-matching computation. Discrete x-axis (10 integer points + asymptote).      |
| img-18 | Fig. 6(b) RF S11             | Optional secondary cross-check; impedance match.                                                                          |
| img-20 | Fig. 7(b) BER vs OSNR        | Outside no-solver scope (link-level). Extract anyway so the marimo notebook can show original vs replot for completeness. |

## Decomposition check (Step 2(e))

The only figure in this paper that decomposes a quantity into named components
is **Fig. 4(a)**: `Total RF loss = R_tl loss + R_pn loss`. Once img-13 is
re-extracted with three series, the sum of the dashed (R_tl) and circle-marked
(R_pn) curves must equal the thick-solid (Total) curve within ~0.5 dB/cm at
several spot frequencies. This will be verified once img-13 data is available.

## Re-extraction outcomes (best-effort, plot QC deferred per scope decision)

| image  | re-extraction | result                                                                                                                                                                              |
|--------|---------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| img-13 | done          | `img-13_data.json` — 4 returned series. **Caveats**: series 0 has all-x≈25 GHz points, i.e. the *vertical red-dashed marker line* picked up as a series — drop in consumers. Series 1, 2, 3 cover the x-range 0–28 GHz; their content is a mix of the three curves (Rtl, Rpn, Total) and needs curve-by-curve identification at consumption time (e.g. by y-value range or local slope). Coordinate frame (GHz × dB/cm) is correct. |
| img-14 | **failed**    | Extractor returned `series_points: []`. The discrete-integer x-axis of Fig. 4(b) (N = 0,1,…,10) appears to confuse the extractor. Marking as missing — will hand-digitize at Step 7 if needed. |
| img-16 | done          | `img-16_data.json` — 3 returned series. Coordinate frame (nm × dBm) is correct. Series 2 appears truncated (clustered points only near notch-bottom of one of the curves). For Step 7, the actionable quantities are the **notch-x positions** per curve, which are readable. |
| img-17 | done          | `img-17_data.json` — 5 returned series (expected 6). Coordinate frame (GHz × dB) is correct. **Caveat**: one of the "series" (series 4) is a flat horizontal trace at y ≈ -7.7 dB — that is the cyan-dashed 6.4-dB RF-BW marker line, not a real curve. Drop in consumers. Real measured series cover EO and RF S21 at 0 V and -1 V. |

Old `*_plot_data.json/csv` files for img-15, img-16, img-17, img-19 (whose
`plot_info` reported the *wrong figure's axes*) have been moved to
`extracted_legacy_rejected/` and must not be consumed.

For **img-7, img-8, img-9** the original extractions had *correct* coordinate
frames but missed 1–2 of the 4 visible curves. Per the deferred-QC decision,
they are kept as-is and the missing curves are recorded as "known incomplete";
the reproduce.py CPS curves will be computed analytically and the marimo
notebook will overlay extracted + computed with a caveat banner where
applicable.

## Manual check points for orphan / minimal-annotation CSVs

If an extraction has no companion paper-stated point, the plan says to add a
digitized check point manually. After re-extraction, the following manual
check-points will be added:

- **img-7 (Fig 2c Ctl)** — the dashed `Cpn ≈ 250 fF/mm` line is itself the
  paper-stated point (text §II-A: "The junction capacitance C_pn is
  approximately 250 fF/mm at 0 V bias").
- **img-5 (Fig 2a Rtl)** — text-only spot point: at the 3-dB BW frequency the
  paper says the total RF loss is 6.4 dB (Fig 4a marker), so Rtl(f≈26 GHz) +
  Rpn-equivalent(f≈26 GHz) ≈ that value. Use this as an indirect spot check.
- **img-13 (Fig 4a)** — independent spot point at f=26 GHz: total loss = 6.4 dB
  (≈ 18.3 dB/cm for L = 3.5 mm) per the labeled red-dashed marker.
- **img-14 (Fig 4b)** — asymptote (green dashed) at ≈ 24.3 GHz; N=0 value at
  ≈ 11 GHz read from plot (no text-stated value).
- **img-17 (Fig 6a)** — four labeled BW markers (21.5, 27, 21, 26 GHz) are
  themselves the spot-check points; the corresponding y-values are -3 dB (EO)
  or -6.4 dB (RF). After re-extraction, those must lie within tolerance.
