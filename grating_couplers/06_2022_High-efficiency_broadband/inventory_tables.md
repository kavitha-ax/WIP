# Inventory tables (Step 4)

Tan, H. et al. *Photonics* **9**, 550 (2022). DOI: 10.3390/photonics9080550

## 4a. Figures

| id | Paper fig | Type | What it shows | Key annotations / readable items | Extraction status |
|---|---|---|---|---|---|
| F1a | Fig 1a | schematic (2D y-z) | HPW-1 uniform GC stack: SiO₂ clad / Si 320 / SiO₂ 95 / Ag 100 / Si sub | period P, duty f, etch h, θ=10° | n/a |
| F1b | Fig 1b | schematic (2D y-z) | HPW-1 apodized GC: per-pair f_i, P_i | same stack | n/a |
| F1c | Fig 1c | 1D-trace, 2 curves | CE(λ): uniform vs apodized, λ∈[1450,1650] nm | peaks 73 / 91 % @1550 nm | reuse (uniform contaminated) |
| F2  | Fig 2  | schematic (3D)     | full coupler incl. two-stage taper | W1, W2, W3, L1, L2, Lc labels | n/a |
| F3a | Fig 3a | 1D-trace, twin-axis | CE & L1_opt vs W2 (one-stage) | peak CE 84.3 % @W2=500 nm | partial reuse (CE only) |
| F3b | Fig 3b | 1D-trace | second-taper transmission vs L2 | peak 94.9 % @L2=3 µm | reuse |
| F3c | Fig 3c | 1D-trace | CE vs focusing angle | peak 79 % @45° | reuse |
| F3d | Fig 3d | 1D-trace, 2 curves | one-stage vs two-stage CE(λ) | 73 % BW 71 nm / 79 % BW 73 nm | reuse (envelope only) |
| F3e | Fig 3e | field-snapshot | x-y propagation + insets (y-z mode, x-z propagation) | A_eff = 0.2668 μm² | n/a (no curves) |
| F4a | Fig 4a | schematic + field insets | HPW-2 stack (Ag cap + Si stripe) | A_eff = 0.1291 μm² | n/a |
| F4b | Fig 4b | 1D-trace | CE(λ) HPW-2 | peak 57 %, BW 57 nm @1550 nm | reuse with caution (peak λ off by ~50 nm in extraction) |
| F5  | Fig 5  | schematics (fab process) | y-z and x-z views of fab steps | 6 panels | n/a |
| F6a | Fig 6a | schematic + field insets | HPW-3 (Ag cap + slab/rib) | A_eff = 0.1412 μm² | n/a |
| F6b | Fig 6b | 1D-trace | CE(λ) HPW-3 | peak 47 %, BW 55 nm | unextractable; use scalars only |
| F7a | Fig 7a | schematic + field insets | HPW-4 (Ag cap only, no etch) | A_eff = 0.5396 μm² | n/a |
| F7b | Fig 7b | 1D-trace | CE(λ) HPW-4 | peak 57 %, BW 51 nm | reuse |
| F8  | Fig 8  | 1D-trace, 7 curves | fab tolerance: ±10/±20 nm groove, ±20 nm Si, ±20 nm etch | nominal + 6 perturbations | partial reuse (4/7) |

## 4b. Equations

| id | Form | Where | Role | Notes |
|---|---|---|---|---|
| E1 | ΔP = [(n_eff' − n_eff) / (n₀ sin θ − n_eff)] · P | Eq. (1), §2 | Per-pair period increment in the apodized grating, given a step in EMT n_eff and a starting P | First-order finite difference of the first-order Bragg condition λ = P(n_eff − n₀ sin θ). |
| E2 | n_eff = √(f n₁² + (1−f) n₂²) | Eq. (2), §2 | EMT effective index for a tooth/groove pair at duty cycle f | Parallel-capacitor EMT (TM). Used as design heuristic only — the absolute Bragg n_eff still comes from a mode solver. |
| E_bragg | λ = P · (n_eff,grating − n₀ sin θ) | implicit (text near Eq. 1, ref [39]) | First-order grating-coupler phase-match | Required to make sense of E1; not numbered. |
| E_dB | CE_dB = −10 log₁₀(CE) | text, abstract | Convert efficiency to dB | 79 % → −1.03 dB. |
| E_indirect | CE_max,indirect = CE(fiber→Si) · CE(Si→HPW) | §1 | Bound on indirect coupling schemes | 81.3 % × 78 % = 63.4 %. |
| E_compose | CE_2stage ≈ CE_1stage · η_2nd_taper | §3 (implicit) | Two-stage composition | 84.3 % × 94.9 % = 80.0 % (vs reported 79 %). |
| E_alpha | α = (2π/λ)·Im{n_eff} · 20/ln(10) [dB per length] | not in paper, standard | Propagation loss from complex n_eff | Used in Step 6 as a possible algebraic recovery if Im{n_eff} were tabulated — but it isn't. |
| E_Aeff | A_eff = (∫∫|E|² dA)² / ∫∫|E|⁴ dA | not in paper, standard | Effective mode area | Quoted in paper as a number; the integral itself requires mode profile (solver input). |

## 4c. Parameters & variables

Columns: **name | symbol | value | unit | source | range | citation/figure | tolerance**.

Source codes: **E**=explicit (stated), **IF**=implicit-from-figure (readable off a figure), **IT**=implicit-from-text (inferred), **R**=from-reference (cited or analogous paper), **SI**=solver-input (declared with nominal value + range for the marimo sweep).

### Material indices @ 1550 nm

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| Si index | n_Si | 3.478 | dimensionless | E | n.a. | §2 | ±0.005 vs Palik |
| SiO₂ index | n_SiO2 | 1.445 | dimensionless | E | n.a. | §2 | ±0.005 vs Malitson |
| Ag complex index | n_Ag | 0.1453 + 11.3587 i | dimensionless | E | n.a. | §2 | n,k ±0.05 vs J&C |
| ambient (background) | n_bg | 1.445 (= SiO₂) | dimensionless | E | n.a. | §2 | n.a. |

### Optical inputs

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| design wavelength | λ₀ | 1550 | nm | E | sweep 1450–1650 | §2 | n.a. |
| fiber tilt angle | θ | 10 | deg | E | sweep 0–20 (for §5 tolerance) | §2 | ±0.5° |
| polarisation | — | TM₀ | — | E | fixed | §2 | n.a. |
| fiber MFD | MFD | ≈10.4 (SMF-28 @ 1550 nm) | µm | IT | 10–11 | §2 (only "single-mode fiber") | not stated |
| fiber vertical offset | h_fiber | 600 (fiber-core-bottom to grating-top) | nm | E | sweep ±200 | §2 | ±50 nm |
| fiber horizontal offset | x_fiber | 200 (from leftmost groove) | nm | E | sweep ±200 | §2 | ±50 nm |

### HPW-1 layer stack (bottom Ag)

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| top SiO₂ cladding | t_clad | 1000 | nm | E | ±400 (Fig 8 / text) | §2 | ±400 nm |
| Si core | t_Si | 320 | nm | E | ±20 (Fig 8) | §2 | ±20 nm |
| intermediate SiO₂ | t_SiO2 | 95 | nm | E | ±10 | §2 | ±10 nm |
| bottom Ag | t_Ag | 100 | nm | E | not analysed | §2 | not analysed |

### HPW-1 grating design

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| uniform period | P_u | 725 | nm | E | sweep 700–800 (PSO) | §2 | ±2 nm |
| uniform duty cycle | f_u | 0.80 | — | E | sweep 0.5–0.9 (PSO) | §2 | ±0.01 |
| uniform etch depth | h_etch | 167 | nm | E | ±20 | §2 | ±20 nm |
| apodized f₁…f₁₀ | f_i | 0.98, 0.96, …, 0.80 (step −0.02) | — | E | fixed | §2 | n.a. |
| apodized P₁…P₁₀ | P_i | 654 → 695 | nm | E | computed via E1 | §2 | ±5 nm |
| apodized f₁₁…f₂₅ | f_const | 0.78 | — | E | fixed | §2 | n.a. |
| apodized P₁₁…P₂₅ | P_const | 700 | nm | E | fixed | §2 | n.a. |
| number of pairs | N_p | 25 | — | E | n.a. | §2 | n.a. |
| inner-tooth width / W1 | W1 | ≈7.5 | µm | E (Fig 3 caption) | n.a. | §3 | not stated |
| intermediate taper width | W2 | 500 (optimum) | nm | E | swept 100–700 in F3a | §3 | per Fig 3a |
| HPW width | W3 | 100 | nm | E | n.a. | §3 | n.a. |
| second-taper length | L2 | 3000 | nm | E | swept 500–3500 in F3b | §3 | per Fig 3b |
| connector length | Lc | 500 | nm | E | fixed | §3 | n.a. |
| first-taper length | L1 | — (not stated; per W2 chosen by optimisation) | µm | IF | unknown | §3 | unknown |
| focusing angle | α_f | 45 | deg | E | swept 35–55 in F3c | §3 | per Fig 3c |

### HPW-1 mode-derived quantities (treated as INPUTS — solver-derived)

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| TM₀ n_eff unetched 320 nm Si HPW slab | n_eff,u | not given | dimensionless | SI | nominal 2.05; range 1.9–2.3 | inferred (Bragg back-solve) | ±0.05 |
| TM₀ n_eff etched (153 nm Si) HPW slab | n_eff,e | not given | dimensionless | SI | nominal 1.55; range 1.4–1.7 | inferred | ±0.05 |
| HPW-1 100 nm-wide A_eff | A_eff,1 | 0.2668 | µm² | E | n.a. | §3 | ±5 % |
| HPW-1 propagation loss | α₁ | 0.1 | dB/µm | E | n.a. | §4 (loss tables) | ±0.02 dB/µm |
| TM₀ mode profile (y-z) | E(y,z) | not given | V/m | SI | nominal: dielectric peak in 95 nm SiO₂ nanolayer | inferred (Fig 3e inset) | qualitative |

### HPW-2 layer stack + grating (Ag cap, Si stripe)

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| Si layer | t_Si,2 | 250 | nm | E | ±20 | §4 | ±20 nm |
| intermediate SiO₂ | t_SiO2,2 | 60 | nm | E | ±10 | §4 | ±10 nm |
| Ag cap | t_Ag,2 | 94 | nm | E | n.a. | §4 | n.a. |
| Si etch depth | h_etch,2 | 68 | nm | E | n.a. | §4 | n.a. |
| pairs 1–6 periods | P₁…₆ | 707, 717, 729, 744, 762, 784 | nm | E | n.a. | §4 | n.a. |
| pairs 1–6 duty cycles | f₁…₆ | 0.95, 0.86, 0.78, 0.71, 0.65, 0.59 | — | E | n.a. | §4 | n.a. |
| pairs 7–21 period | P_const,2 | 810 | nm | E | n.a. | §4 | n.a. |
| pairs 7–21 duty | f_const,2 | 0.55 | — | E | n.a. | §4 | n.a. |
| HPW width | W_2 | 200 | nm | E | n.a. | §4 | n.a. |
| A_eff (200 nm wide) | A_eff,2 | 0.1291 | µm² | E | n.a. | §4 | ±5 % |
| propagation loss | α₂ | 0.28 | dB/µm | E | n.a. | §4 | ±0.03 dB/µm |

### HPW-3 layer stack + grating (Ag cap, slab/rib)

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| Si total | t_Si,3 | 250 | nm | E | n.a. | §4 | n.a. |
| Si slab | t_slab | 182 | nm | E | n.a. | §4 | n.a. |
| Si rib | t_rib | 68 | nm | E | n.a. | §4 | n.a. |
| intermediate SiO₂ | t_SiO2,3 | 71 | nm | E | n.a. | §4 | n.a. |
| Ag cap | t_Ag,3 | 94 | nm | E | n.a. | §4 | n.a. |
| etch depth | h_etch,3 | 68 | nm | E | n.a. | §4 | n.a. |
| pairs 1–6 periods | P₁…₆,3 | 700, 710, 722, 736, 754, 776 | nm | E | n.a. | §4 | n.a. |
| pairs 1–6 duty | f₁…₆,3 | 0.95, 0.86, 0.78, 0.71, 0.65, 0.59 | — | E | n.a. | §4 | n.a. |
| pairs 7–21 period | P_const,3 | 802 | nm | E | n.a. | §4 | n.a. |
| pairs 7–21 duty | f_const,3 | 0.548 | — | E | n.a. | §4 | n.a. |
| A_eff (200 nm wide) | A_eff,3 | 0.1412 | µm² | E | n.a. | §4 | ±5 % |
| propagation loss | α₃ | 0.24 | dB/µm | E | n.a. | §4 | ±0.03 dB/µm |

### HPW-4 layer stack + grating (Ag cap only, no etch)

| name | sym | value | unit | source | range | where | tol |
|---|---|---|---|---|---|---|---|
| Si layer | t_Si,4 | 296 | nm | E | n.a. | §4 | n.a. |
| intermediate SiO₂ | t_SiO2,4 | 84 | nm | E | n.a. | §4 | n.a. |
| Ag cap | t_Ag,4 | 111 | nm | E | n.a. | §4 | n.a. |
| etch depth | h_etch,4 | 0 (no etch) | nm | E | n.a. | §4 | n.a. |
| pairs 1–5 periods | P₁…₅,4 | 622, 625, 629, 633, 637 | nm | E | n.a. | §4 | n.a. |
| pairs 1–5 duty | f₁…₅,4 | 0.89, 0.81, 0.74, 0.67, 0.60 | — | E | n.a. | §4 | n.a. |
| pairs 6–20 period | P_const,4 | 641 | nm | E | n.a. | §4 | n.a. |
| pairs 6–20 duty | f_const,4 | 0.53 | — | E | n.a. | §4 | n.a. |
| A_eff (100 nm wide) | A_eff,4 | 0.5396 | µm² | E | n.a. | §4 | ±5 % |
| propagation loss | α₄ | 0.09 | dB/µm | E | n.a. | §4 | ±0.01 dB/µm |

### Headline output values (the things the paper claims)

| name | sym | value | unit | source | where |
|---|---|---|---|---|---|
| HPW-1 uniform 2D CE | CE_u,2D | 73 | % | E | §2 |
| HPW-1 uniform 2D 3-dB BW | BW_u,2D | 72 | nm | E | §2 |
| HPW-1 apodized 2D CE | CE_a,2D | 91 | % | E | §2 |
| HPW-1 apodized 2D BW | BW_a,2D | 70 | nm | E | §2 |
| HPW-1 one-stage 3D CE | CE_1,3D | 73 | % | E | §3 |
| HPW-1 one-stage 3D BW | BW_1,3D | 71 | nm | E | §3 |
| HPW-1 two-stage 3D CE | CE_2,3D | 79 | % | E | §3 (abstract) |
| HPW-1 two-stage 3D BW | BW_2,3D | 73 | nm | E | §3 |
| HPW-1 two-stage CE in dB | CE_2,dB | −1.03 | dB | E | abstract |
| HPW-1 intermediate 1-stage peak | CE_W2,max | 84.3 | % | E | §3, Fig 3a |
| HPW-1 second-taper transmission | η_L2,max | 94.9 | % | E | §3, Fig 3b |
| HPW-1 indirect-CE bound | CE_ind | 63.4 | % | E (derived) | §1 |
| HPW-2 CE | CE₂ | 57 | % | E | §4 |
| HPW-2 BW | BW₂ | 57 | nm | E | §4 |
| HPW-3 CE | CE₃ | 47 | % | E | §4 |
| HPW-3 BW | BW₃ | 55 | nm | E | §4 |
| HPW-4 CE | CE₄ | 57 | % | E | §4 |
| HPW-4 BW | BW₄ | 51 | nm | E | §4 |

### Loss-budget breakdowns (3D)

| variant | back-scatter | top-reflect | metal-absorb | other-modes | mode-mismatch | bottom-scatter | sum |
|---|---|---|---|---|---|---|---|
| HPW-1 uniform | 0.3 | 17.4 | 12.9 | 1.9 | 4.8 | — | 37.3 % |
| HPW-1 apodized | 0.2 | 6.5 | 12.9 | 1.5 | 0.4 | — | 21.5 % |
| HPW-2 apodized | 0.1 | 20.2 | 15.1 | 2.5 | 0.3 | 5.5 | 43.7 % |

All values are explicit (source E), reported in §3–4.

### Fabrication-tolerance scalars (from Fig 8 and surrounding text)

| perturbation | observable | value | source | applies to |
|---|---|---|---|---|
| groove width ±10 nm | ΔCE @ 1550 nm | <4 % | E | HPW-1 |
| groove width ±20 nm | ΔCE @ 1550 nm | <12 % | E | HPW-1 |
| Si thickness ±20 nm | Δλ_center | ±30 nm | E | HPW-1 |
| Si thickness ±20 nm | ΔCE @ 1550 nm | ≈3 dB drop | E | HPW-1 |
| etch depth ±20 nm | Δλ_center | negligible | E | HPW-1 |
| etch depth ±20 nm | ΔCE | ≈6 % drop | E | HPW-1 |
| SiO₂ intermediate ±10 nm | peak CE | 92 % @1543 nm, 90 % @1555 nm | E | HPW-1 |
| SiO₂ cladding ±400 nm | λ_center | 1540 nm / 1565 nm | E | HPW-1 |
| Si thickness ±20 nm (HPW-2) | λ_center | 1493 / 1600 nm | E | HPW-2 |
