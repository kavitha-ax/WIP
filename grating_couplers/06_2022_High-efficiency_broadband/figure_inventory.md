# Figure inventory — Tan et al. 2022 HPW grating couplers

The PDF parser split each multipanel figure into one PNG per panel. Mapping img-N → paper figure inferred from caption positions in the parsed markdown.

| img | Fig (paper) | Panel | Type | In-plot annotations / readable items | Existing CSV? | Action |
|---|---|---|---|---|---|---|
| 1  | 1  | a | schematic | layer labels, period P, duty cycle f, etch depth, fiber tilt θ=10°, n_Si=3.478, n_SiO2=1.445, n_Ag=0.1453+11.3587i (per text), 320/95/100 nm thicknesses | — | none |
| 2  | 1  | b | schematic | apodized variant; same labels as img-1 plus per-pair f_i, P_i | — | none |
| 3  | 1  | c | 1D-trace (2 curves) | x: λ (nm); y: CE; legend: Uniform (blue), Apodized (red); peaks ≈73% / ≈91% at 1550 nm | yes (img-3_plot_data.csv/json) | reuse |
| 4  | 2  | —  | schematic | 3D layout incl. two-stage taper inset; labels W1,W2,W3, L1,L2,Lc | — | none |
| 5  | 3  | a | 1D-trace (twin-axis, 2 curves) | x: W2 (μm) 0.1–0.7; left-y: CE (74–86%, orange); right-y: L1_opt (μm, 9.4–10.6, blue); peak CE ≈84.3% at W2=0.5 μm | — | digitize |
| 6  | 3  | b | 1D-trace (1 curve) | x: L2 (μm) 0.5–3.5; y: transmission efficiency (88–96%); peak ≈94.9% at L2=3 μm | — | digitize |
| 7  | 3  | c | 1D-trace (1 curve) | x: focusing angle (35°–55°); y: CE (64–80%); peak ≈79% at 45° | — | digitize |
| 8  | 3  | d | 1D-trace (2 curves) | x: λ (nm); y: CE; one-stage (blue) vs two-stage (red); peaks 73% / 79% at 1550 nm; 3-dB BW 71/73 nm | yes (img-8_plot_data.csv/json) | reuse |
| 9  | 3  | e | field-snapshot | x-y field map; insets: y-z mode profile (Si 320 / SiO2 95 / Ag 100 nm) and x-z propagation | spurious CSV exists | discard CSV; ignore for curves |
| 10 | 4  | a | schematic + field insets | HPW-2 (Si stripe + metal cap); A_eff = 0.1291 μm² (per text) | — | none |
| 11 | 4  | b | 1D-trace (1 curve) | x: λ (1450–1650 nm, ×10³ axis); y: CE 0–0.6; peak 0.57 at 1550 nm; 3-dB BW = 57 nm annotated on plot | — | digitize |
| 12 | 5  | a | schematic | fabrication step (Ag patterning, y-z) — **PNG missing from folder** | — | none |
| 13 | 5  | b | schematic | partial Si etch, y-z | — | none |
| 14 | 5  | c | schematic | full Si slab etch, y-z — **PNG missing** | — | none |
| 15 | 5  | d | schematic | Ag patterning, x-z — **PNG missing** | — | none |
| 16 | 5  | e | schematic | partial Si etch, x-z | — | none |
| 17 | 5  | f | schematic | full slab etch, x-z | — | none |
| 18 | 6  | a | schematic + field insets | HPW-3 (Si slab/rib + metal cap); A_eff = 0.1412 μm² (per text) | — | none |
| 19 | 6  | b | 1D-trace (1 curve) | x: λ (1450–1650 nm); y: CE 0–0.5; peak 0.47 at 1550 nm; 3-dB BW = 55 nm annotated | — | digitize |
| 20 | 7  | a | schematic + field insets | HPW-4 (Ag cap only, no Si/SiO2 etch); A_eff = 0.5396 μm² (per text) | — | none |
| 21 | 7  | b | 1D-trace (1 curve) | x: λ (1450–1650 nm); y: CE 0–0.6; peak 0.57 at 1550 nm; 3-dB BW = 51 nm annotated | — | digitize |
| 22 | 8  | — | 1D-trace (multi, ≥5 curves) | x: λ (nm); y: CE; series: nominal (black solid, =Fig 3d apodized), ±10 nm groove width (green), ±20 nm groove width (red), ±20 nm Si thickness (blue), ±20 nm etch depth | yes (img-22_plot_data.csv/json) | reuse |

## Summary
- **Curve figures to reuse from existing CSVs:** img-3 (Fig 1c), img-8 (Fig 3d), img-22 (Fig 8). Sanity-check axis ranges and series count before trusting.
- **Curve figures to digitize new:** img-5 (Fig 3a, two y-axes), img-6 (Fig 3b), img-7 (Fig 3c), img-11 (Fig 4b), img-19 (Fig 6b), img-21 (Fig 7b).
- **Spurious CSV to discard:** img-9 (Fig 3e is a field map, not curves).
- **Pure schematics / fabrication / field maps (no extraction):** img-1, 2, 4, 9, 10, 13, 16, 17, 18, 20 (plus missing img-12, 14, 15).
