# Figure inventory — Ding 2014 (JLT 32:12)

Paper: R. Ding *et al.*, "High-Speed Silicon Modulator With Slow-Wave Electrodes
and Fully Independent Differential Drive," J. Lightwave Technol. 32 (12),
2240–2247, 15 June 2014.

This file is the Step-1 inventory. No extraction has been done here; we only
classify each PNG, list in-plot annotations / legends / axes / markers, and map
each image to a paper figure id.

Convention used in `type`:
- `schematic` — line-art device sketch, equivalent circuit, block diagram.
- `mode-profile-image` — 2-D color image of an optical/RF mode profile.
- `1D-trace` — single curve `y(x)`.
- `multi-trace` — multiple curves sharing axes (with legend).
- `field-snapshot` — pixel image of a field / eye / micrograph (not a trace).
- `table-like-plot` — bar / discrete-categorical chart.

`extracted` column: filename in this folder if a prior digitization exists,
`-` if none. CSV/JSON files inherited from the import are *candidates* for
re-use; their validity is decided in Step 2.

---

## Fig. 1 — Device building-blocks (schematic, 4 panels)

Caption (paper, line 48): "Fig. 1. (a) Coplanar strip transmission line.
(b) Slow-wave transmission line. (c) Simplified equivalent circuit model of
p-n junction loaded transmission line electrode. (d) Simplified cross
sectional diagram of the phase shifter, not to scale."

| img    | panel | type      | content / annotations                                                                                                    | extracted |
|--------|-------|-----------|--------------------------------------------------------------------------------------------------------------------------|-----------|
| img-1  | (a)   | schematic | CPS top-view: "Ground", "Signal" blocks. Dimension arrows `g`, `s`, `d`.                                                 | –         |
| img-2  | (b)   | schematic | Slow-wave TL top-view: lateral electrode fingers. Dimension arrows `g`, `s`, `d`, `w`, `p`, `D`.                         | –         |
| img-3  | (c)   | schematic | Lumped equivalent circuit per unit length: series `Ltl`–`Rtl`; shunt branch `Rpn`–`Cpn` in series, in parallel with `Ctl`. | –         |
| img-4  | (d)   | schematic | Cross-section. Labels: Al, Air, Oxide, BOX, Metal2, Metal1, Via1, Via2; doping regions `p++`/`p+`/`p`/`n`/`n+`/`n++`. Annotated dimensions: 2 µm (oxide), 500 nm (p–n core), 120 nm (p+ offset), 140 nm (n+ offset), 950 nm (p++ and n++ extents). Substrate annotation "High-resistivity silicon substrate (750 Ohm·cm)". | – |

Cross-section dimensions in img-4 are *the* source of geometry; record them
verbatim in `parameters.csv` (Step 4c).

---

## Fig. 2 — Simulated TL parameters: CPS vs slow-wave (5 plot panels + legend)

Caption (paper, line 61): "Fig. 2. Comparison of simulated transmission line
parameters. Coplanar GS strip line parameters: g = 50 µm, s = 50 µm, d = 5 µm.
Slow-wave transmission line parameters: g = 30 µm, s = 10 µm, d = 6 µm,
w = 5 µm, p = 14 µm, D = 100 µm."

Common legend (img-10): four entries, color-coded:
- blue solid : coplanar GS strip TLine
- blue solid with circular markers : pn-junction loaded coplanar GS strip TLine
- red solid : slow-wave TLine
- red solid with circular markers : pn-junction loaded slow-wave TLine

| img    | panel | type        | y-axis (unit)     | x-axis (unit) | x-range  | y-range (visual) | series visible            | annotations / labeled markers                                                                | extracted (existing) |
|--------|-------|-------------|-------------------|---------------|----------|------------------|---------------------------|----------------------------------------------------------------------------------------------|----------------------|
| img-5  | (a)   | multi-trace | Rtl (Ω/mm)        | Freq (GHz)    | 2–20     | 0–10             | 2 (CPS red, slow-wave blue) — note: at this panel the marker-decorated curves coincide with the line curves; only the bare TL is plotted | none                                                                                          | –                    |
| img-6  | (b)   | multi-trace | Ltl (nH/mm)       | Freq (GHz)    | 2–20     | 0–1.5            | 2 (CPS red top, slow-wave blue lower) | none                                                                                          | –                    |
| img-7  | (c)   | multi-trace | Ctl (fF/mm)       | Freq (GHz)    | 2–20     | 100–300          | 2 (CPS red, slow-wave blue) + dashed black line annotated "pn junction capacitance" at ~250 fF/mm | dashed line marker is the paper's stated Cpn (≈250 fF/mm) — independent ground-truth point.  | img-7_plot_data.json |
| img-8  | (d)   | multi-trace | real(Z) (Ω)       | Freq (GHz)    | 2–20     | 30–95            | 4 (CPS bare, CPS + pn loading; slow-wave bare, slow-wave + pn loading — bare on top, loaded with markers on bottom) | none                                                                                          | img-8_plot_data.json |
| img-9  | (e)   | multi-trace | n_eff             | Freq (GHz)    | 2–20     | 2–8              | 4 (CPS bare blue ~2.2; CPS+pn blue marked ~4; slow-wave bare red ~4.2; slow-wave+pn red marked ~6.7) | The y-axis is the *RF* TL refractive index, not optical.                                       | img-9_plot_data.json |
| img-10 | –     | legend      | –                 | –             | –        | –                | –                                                                                              | Color/marker key shared by (a)–(e). Not a plot.                                                | –                    |

Note: The MD ingest gave Fig. 1 caption *after* img-5 because the OCR flowed
the page layout left-to-right; img-5 visually belongs to Fig. 2 (its y-axis is
"Rtl (Ω/mm)" and x-axis is "Frequency (GHz)").

---

## Fig. 3 — Fabricated device images (2 panels)

Caption (paper, line 74): "Fig. 3. (a) Fabricated device under probed
testing: GSGSG probe on the right is for driving, and GSGSG probe on the
left is for providing 50-Ω termination to each device arm, and
(b) microphotograph of a section of the device, mainly top metal (Metal2)
is visible. Inset (not-to-scale): details near a ground-plane lateral
connection (G-tie) and the optical delay loop for re-aligning optical and
RF phase."

| img    | panel | type            | content / annotations                                                                                                  | extracted |
|--------|-------|-----------------|------------------------------------------------------------------------------------------------------------------------|-----------|
| img-11 | (a)   | field-snapshot  | Optical-microscope photograph of the chip under two GSGSG probes. Scale bar "1mm" lower-right. No numeric reproduction target. | –         |
| img-12 | (b)   | field-snapshot  | Microphotograph + inset close-ups labelling: "G-tie", "Optical delay loop", "pn phase shifter", "Lateral electrodes", "Metal1", "Metal2"; 100 µm scale bar in main panel. | – |

No 1-D traces in Fig. 3 — no extraction targets.

---

## Fig. 4 — RF / EO simulation results (2 panels)

Caption (paper, line 104): "Fig. 4. (a) Simulated RF loss due to p-n junction
series resistance R_pn and transmission line metal resistance R_tl, red
dashed line marks the 3-dB bandwidth location, and (b) Simulated EO
bandwidth versus numbers of optical delay loops, the green dashed line
marks the 3-dB bandwidth of a continuously velocity matched modulator that
has the same RF loss."

| img    | panel | type        | y-axis (unit)              | x-axis (unit)             | x-range | y-range (visual) | series visible                                                                                  | annotations / labeled markers                                                                                                                         | extracted |
|--------|-------|-------------|----------------------------|---------------------------|---------|------------------|--------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|-----------|
| img-13 | (a)   | multi-trace | RF loss due to Rtl, Rpn (dB/cm) | Freq (GHz)            | 0–30    | 0–30             | 3 — `R_tl` loss (dashed), `R_pn` loss (line with open-circle markers), total loss (thick solid)  | Red dashed vertical at ~26 GHz, captioned as marking the 3-dB BW location. (The dashed line should land at a frequency where total loss ≈ 6.4 dB, i.e. 3 dB EO. ⇒ paper-internal cross-check possible.) | –         |
| img-14 | (b)   | 1D-trace    | EO Bandwidth (GHz)         | Number of optical delay loops | 0–10 | 10–25            | 1 — solid black with dot markers (periodical phase matched), + green dashed horizontal asymptote (continuously velocity matched) | Asymptote near 24.3 GHz. Curve plateaus by N ≈ 6–8. Discrete x-axis (integers).                                                                       | –         |

---

## Fig. 5 — DC optical and Vπ characterization (2 panels)

Caption (paper, line 106): "Fig. 5. (a) Optical spectra: device versus
reference grating coupler (GC). (b) π phase shift under 5.5 V voltage on
each arm."

| img    | panel | type        | y-axis (unit)         | x-axis (unit)        | x-range   | y-range (visual) | series visible                                                                                  | annotations / labeled markers                                                                                                                                      | extracted (existing)              |
|--------|-------|-------------|-----------------------|----------------------|-----------|------------------|--------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------|
| img-15 | (a)   | multi-trace | Optical power (dBm)   | Wavelength (nm)      | 1520–1580 | -80 to 0         | 2 — "Ref. GC" (blue, smooth envelope) and "Device" (magenta, MZM transmission with deep notches) | Envelope of the Device curve coincides with the Ref. GC curve away from notches (Step 2 sanity check).                                                              | img-15_plot_data.json             |
| img-16 | (b)   | multi-trace | Power (dBm)           | Wavelength (nm)      | 1549–1555 | -60 to -20       | 3 — "no voltage" (black), "bottom arm 5.5 V" (blue), "top arm 5.5 V" (red); each shows one notch  | Notch position of "no voltage" lies *between* the two shifted notches (one to shorter λ, one to longer λ). Half-FSR shift maps to π under 5.5 V.                    | img-16_plot_data.csv + .json      |

---

## Fig. 6 — Small-signal EO/RF S-parameters (2 panels)

Caption (paper, line 121): "Fig. 6. EO and RF S-parameters at 0 and –1 V
bias. (a) EO and RF S21. (b) RF S11."

| img    | panel | type        | y-axis (unit)    | x-axis (unit) | x-range | y-range (visual) | series visible                                                                                                                                                     | annotations / labeled markers                                                                                                                                                                                 | extracted (existing)         |
|--------|-------|-------------|------------------|---------------|---------|------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------|
| img-17 | (a)   | multi-trace | EO and RF S21 (dB) | Freq (GHz)  | 0–50    | -15 to 0         | 6 measured: EO S21 @ 0 V true-diff (blue), EO S21 @ -1 V true-diff (red), EO S21 @ 0 V single-ended (yellow), EO S21 @ -1 V single-ended (green), RF S21 @ 0 V (blue solid), RF S21 @ -1 V (red solid) | Four labeled BW markers: ▽ EO 3-dB BW = 21.5 GHz @ 0 V; △ EO 3-dB BW = 27 GHz @ -1 V; ▽ RF 6.4-dB BW = 21 GHz @ 0 V; △ RF 6.4-dB BW = 26 GHz @ -1 V. The 6.4-dB RF level = 2× 3.2-dB-electrical = electrical-to-optical 3 dB.                              | img-17_plot_data.csv + .json |
| img-18 | (b)   | multi-trace | RF S11 (dB)      | Freq (GHz)    | 0–40    | -40 to -10       | 2 — RF S11 @ 0 V (blue dashed), RF S11 @ -1 V (red dashed)                                                                                                       | Notch near 7 GHz reaches ~-35 dB on both curves.                                                                                                                                                              | –                            |

---

## Fig. 7 — Data-link setup and BER (2 panels)

Caption (paper, line 146): "Fig. 7. (a) Experiment setup for BER and
eye-diagram measurements (PPG: pulse pattern generator, OSA: optical
spectrum analyzer, VOA: variable optical attenuator, ASE: amplified
spontaneous emission). (b) BER versus OSNR."

| img    | panel | type        | y-axis (unit) | x-axis (unit) | x-range | y-range (visual) | series visible                                                                                                                                          | annotations / labeled markers                                                                                                                                                                                     | extracted (existing)                                                                                                |
|--------|-------|-------------|---------------|---------------|---------|------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|
| img-19 | (a)   | schematic   | –             | –             | –       | –                | Block-diagram of BER setup: 10 G PPG → 1:4 splitter+delay → 4:1 MUX, 40 G diff out → DUT; tap (90/10), EDFA, ASE+VOA, OSA, BERT/Selector/SHF deMUX, Agilent DCA, u2t DPRV 2022A Rx. | The previously generated `img-19_plot_data.csv` / `.json` are SPURIOUS — they were produced by the extractor as if this were a plot, but it is a schematic. They will fail Step 2 sanity gating and must be discarded. | img-19_plot_data.csv + .json (BOGUS — will be rejected in Step 2; do *not* use)                                     |
| img-20 | (b)   | multi-trace | BER (log)     | OSNR (dB)     | 20–35   | 1e-12 – 1e-3     | 3 — Si TWMZ 4.8 Vpp dual-drive @ 40 Gb/s (blue ▲), Si TWMZ 1.6 Vpp dual-drive @ 40 Gb/s (green ■), LiNbO3 5.4 Vpp drive @ 40 Gb/s (red ●)                | All three are roughly parallel straight lines in log-BER vs OSNR space. The 1.6-Vpp curve is right-shifted (more OSNR needed) relative to the others by ~1.5 dB; the 4.8-Vpp and LiNbO3 curves overlap closely. | –                                                                                                                  |

---

## Fig. 8 — 40 Gb/s eye diagrams (3 panels)

Caption (paper, line 164): "Fig. 8. Error-free (BER < 1e-12) 40 Gb/s eye
diagrams taken during the BER measurement: (a) Lithium Niobate modulator
under 5.4 Vpp drive. (b) Si TWMZ modulator under 4.8 Vpp differential
drive. (c) Si TWMZ modulator under 1.6 Vpp differential drive."

| img    | panel | type            | content / annotations                                                            | extracted |
|--------|-------|-----------------|----------------------------------------------------------------------------------|-----------|
| img-21 | (a)   | field-snapshot  | Eye diagram — LiNbO3 @ 5.4 Vpp, 40 Gb/s. "1 Level" / "0 Level" annotations.       | –         |
| img-22 | (b)   | field-snapshot  | Eye diagram — Si TWMZ @ 4.8 Vpp diff, 40 Gb/s. "1 Level" / "0 Level" annotations. | –         |
| img-23 | (c)   | field-snapshot  | Eye diagram — Si TWMZ @ 1.6 Vpp diff, 40 Gb/s. "1 Level" / "0 Level" annotations. | –         |

No 1-D traces. Eye-diagram visual quality is not a reproducible-with-no-solver
target — these only contribute the qualitative claim "error-free @ 40 Gb/s".

---

## Fig. 9 — Extinction-ratio eye diagrams (2 panels)

Caption (paper, line 185): "Fig. 9. Si TWMZ extinction measurement:
(a) 12.4 dB extinction at 28 Gb/s and (b) 10 dB extinction at 40 Gb/s."

| img    | panel | type            | content / annotations                                                                            | extracted |
|--------|-------|-----------------|--------------------------------------------------------------------------------------------------|-----------|
| img-24 | (a)   | field-snapshot  | Eye diagram with on-screen oscilloscope measurement panel (numerical values not OCR-quality).    | –         |
| img-25 | (b)   | field-snapshot  | Eye diagram + on-screen measurements (40 Gb/s, 10 dB extinction).                                | –         |

The numerical extinction-ratio claims (12.4 dB, 10 dB) live in the caption,
not in extractable pixel data.

---

## Cross-reference summary (image → reproducibility relevance)

| img    | figure id | reproducibility role                                                                                                | requires Maxwell/mode solver? |
|--------|-----------|----------------------------------------------------------------------------------------------------------------------|-------------------------------|
| 1–4    | Fig. 1    | Defines geometry and circuit topology used everywhere downstream.                                                    | n/a (schematic)               |
| 5–10   | Fig. 2    | Simulated CPS-vs-slow-wave TL parameters; closed-form CPS/CPW formulas can reproduce CPS curves; slow-wave curves are an explicit FAIL (mode solver / 3-D EM). | partial (slow-wave only)      |
| 11–12  | Fig. 3    | Photographs — no numeric reproduction target.                                                                        | n/a                           |
| 13     | Fig. 4(a) | Closed-form attenuation α_pn(f) + α_tl(f) given Rpn, Cpn, Z, Rtl(f) → likely reproducible.                            | no                            |
| 14     | Fig. 4(b) | Discrete-periodic phase-matching efficiency — reproducible from Δn, L, N, α(f).                                       | no                            |
| 15     | Fig. 5(a) | Optical envelope = grating coupler response; not a modulator-design output.                                          | grating-coupler simulation (no)|
| 16     | Fig. 5(b) | DC Vπ extraction from notch shift — reproducible from Δn(V), L, λ → conditional on Δn(V) which needs Soref-Bennett + abrupt-junction depletion width formula (closed-form). | conditional on doping model    |
| 17     | Fig. 6(a) | Measured EO/RF S21 — code reproduces RF S21 from Rtl(f), Rpn, Cpn, Z; EO S21 adds velocity-matching factor.            | no (RF), conditional (EO)     |
| 18     | Fig. 6(b) | Measured RF S11 — requires source/load impedance and α, β; reproducible from same TL params. | no                            |
| 19     | Fig. 7(a) | Schematic — n/a.                                                                                                     | n/a                           |
| 20     | Fig. 7(b) | BER vs OSNR — requires link-budget/receiver model; outside no-solver photonics scope. Mark FAIL.                     | n/a (link-level model)        |
| 21–25  | Figs. 8–9 | Eye diagrams — qualitative; numerical claims (BER, ER) live in captions.                                             | n/a                           |
