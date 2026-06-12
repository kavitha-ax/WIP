# Verification plan for reproducing Tan et al. 2022

*High-Efficiency Broadband Grating Couplers for Silicon Hybrid Plasmonic Waveguides*
Tan, H.; Liu, W.; Zhang, Y.; Yin, S.; Dai, D.; Gao, S.; Guan, X.
*Photonics* **9**, 550 (2022). DOI: 10.3390/photonics9080550

Organized cheapest → most expensive. Each step has a pass criterion and a tolerance.

## Tier A — Algebra & arithmetic (minutes, no simulator)

| # | Step | Pass criterion |
|---|---|---|
| A1 | Re-derive **Eq. (1)** from differencing the Bragg condition. | Eq. (1) matches algebra to first order; residual <2% across f∈[0.80, 0.98]. |
| A2 | Confirm **Eq. (2)** is the TM (parallel-capacitor) EMT, not the TE (series) EMT. | Polarization stated as TM₀ in paper. |
| A3 | Reproduce **apodization period sequence** P₁…P₁₀ ≈ 654 → 695 nm from (Eq. 1 + Eq. 2 + f sequence + starting P₁). | All 10 P values within ±5 nm of the paper's 654 → 695. *Note: starting P₁ is itself a PSO output, so this verifies only the increments.* |
| A4 | **dB conversion**: 79% ↔ −10·log₁₀(0.79). | = −1.024 dB, rounds to −1.03 dB ✓. |
| A5 | **Two-stage composition** arithmetic: 0.843 × 0.949 vs 0.79. | Δ < 1.5 pt (internal consistency only — not independent). |
| A6 | **Indirect bound**: 0.813 × 0.78 vs the "<63.4%" claim. | Exact (0.634). |
| A7 | **Loss-budget sum** vs reported CE for each HPW. | Σ losses + CE = 100% per HPW (within stated digits). Flag any HPW where it fails (HPW-1 uniform fails by 10.3 pt). |
| A8 | **Mode-area vs propagation-loss ordering** monotonic across HPW-1…4. | Smaller A_eff ⇒ larger α (dB/µm). |

## Tier B — Material & dispersion sanity (minutes)

| # | Step | Pass criterion |
|---|---|---|
| B1 | n_Si = 3.478, n_SiO₂ = 1.445 @ 1550 nm vs Palik/Malitson. | Δn < 0.005. |
| B2 | n_Ag = 0.1453 + 11.3587 i @ 1550 nm vs Johnson & Christy. | Δn, Δk < 0.05; ε within 1% of −128 + 3.3 i. |
| B3 | Document the **dispersion model** used over the 1450–1650 nm window. Verify n_Si, n_SiO₂, n_Ag are interpolated, not held constant — otherwise BW will be biased. | Δ(λ_center) reproducing 2D apodized spectrum stays within ±2 nm. |

## Tier C — Independent mode-solver check (minutes)

| # | Step | Pass criterion |
|---|---|---|
| C1 | Compute TM₀ **n_eff of the unetched 320 nm Si HPW slab** on 95 nm SiO₂ on 100 nm Ag, with SiO₂ cladding. | n_eff ≈ 2.0–2.3 (consistent with first-order Bragg back-solving from P=725, f=0.8, θ=10°). |
| C2 | Compute TM₀ n_eff of the **fully etched (153 nm Si remaining)** region. | n_eff smaller than C1 by 0.4–0.6. |
| C3 | Confirm EMT-Eq.(2) absolute n_eff ≈ 3.18 is **inconsistent** with the actual grating n_eff. | Confirms Eq. (2) is only a ΔP heuristic, as stated. |
| C4 | Mode area A_eff for the 100 nm-wide HPW-1: (∫∫|E|² dA)² / ∫∫|E|⁴ dA. | Within 5% of paper's 0.2668 µm². |
| C5 | Propagation loss α from mode solver: α = (2π/λ)·Im{n_eff}. | Within 0.02 dB/µm of paper's 0.10 dB/µm. |

## Tier D — 2D FDTD reproduction of Fig 1c (hours)

| # | Step | Pass criterion |
|---|---|---|
| D1 | **Mesh-convergence study**: refine until Δ(peak CE) < 0.5%. | Report converged mesh. |
| D2 | **PML-thickness study**: thicken until Δ(peak CE) < 0.3%. | Document chosen PML. |
| D3 | **Fiber source**: Gaussian beam, MFD = 10.4 µm, tilt 10°, position (600 nm, 200 nm from leftmost groove). | Position-sweep peak within stated values. |
| D4 | **Uniform grating** (P=725, f=0.8, h=167, 25 pairs, no apodization): peak CE @ 1550 nm. | 73% ± 2 pt; BW 72 ± 5 nm. |
| D5 | **Apodized grating** (f₁₋₁₀ = 0.98→0.80, P₁₋₁₀ = 654→695, f₁₁₋₂₅ = 0.78, P₁₁₋₂₅ = 700, h=167): peak CE. | 91% ± 2 pt; BW 70 ± 5 nm. |

## Tier E — 3D FDTD reproduction of Fig 3 (days)

| # | Step | Pass criterion |
|---|---|---|
| E1 | **Focusing-grating geometry**: elliptical arc consistent with α_focus = 45° and W₁ ≈ 7.5 µm. | Geometry well-defined. |
| E2 | **One-stage taper sweep over W₂** (fix W₁, vary L₁ optimally per W₂): reproduce Fig 3a. | Peak 84.3% at W₂ = 500 nm, ±2 pt. |
| E3 | **Recover the missing L₁ value** at W₂ = 500 nm and document it. | One specific number, e.g. L₁ ≈ 50–60 µm. |
| E4 | **Second-taper sweep over L₂** (W₂ = 500 → W₃ = 100): reproduce Fig 3b. | Peak 94.9% at L₂ = 3 µm, ±2 pt. |
| E5 | **Focusing-angle sweep**: reproduce Fig 3c. | Peak 79% at 45°, ±2 pt. |
| E6 | **One-stage full 3D spectrum**: reproduce Fig 3d (blue). | Peak 73%, BW 71 nm, both ±5%. |
| E7 | **Two-stage full 3D spectrum**: reproduce Fig 3d (red). | Peak 79%, BW 73 nm, both ±5%. |
| E8 | **Loss decomposition** at the converged 3D apodized design (decompose into back-scatter, top-reflection, metal-absorption, other-modes, mode-mismatch monitors). | Each channel within ±0.5 pt of {0.2, 6.5, 12.9, 1.5, 0.4} %. |
| E9 | Field maps (y-z, x-z, x-y) at 1550 nm reproduce Fig 3e qualitatively (enhancement in SiO₂ nanolayer; mode area 0.2668 µm²). | Mode area within 5% of 0.2668 µm². |

## Tier F — HPW-2, 3, 4 reproduction (days each)

| # | Step | Pass criterion |
|---|---|---|
| F1 | **HPW-2** (Ag cap, Si stripe): reproduce CE=57%, BW=57 nm, A_eff=0.1291 µm², α=0.28 dB/µm; loss decomp {0.1, 20.2, 15.1, 2.5, 0.3, 5.5} %. | Each within ±3 pt / ±0.03 dB/µm / ±5% A_eff. |
| F2 | **HPW-3** (Ag cap, slab/rib): reproduce CE=47%, BW=55 nm, A_eff=0.1412 µm², α=0.24 dB/µm. | Same tolerances. |
| F3 | **HPW-4** (Ag cap, no etch): reproduce CE=57%, BW=51 nm, A_eff=0.5396 µm², α=0.09 dB/µm. | Same tolerances. |

## Tier G — Fabrication-tolerance reproduction (days, HPW-1 only)

| # | Step | Pass criterion |
|---|---|---|
| G1 | Groove-width sweep ±10/±20 nm: reproduce Fig 8 green/red curves. | <4% / <12% CE degradation @ 1550 nm. |
| G2 | Si thickness sweep ±20 nm: reproduce Fig 8 blue curves. | λ_center shift ≈ ±30 nm; ~3 dB CE drop @ 1550 nm. |
| G3 | Etch-depth ±20 nm: ~6% CE drop, negligible λ shift. | As stated. |
| G4 | SiO₂ intermediate ±10 nm: peak CE 90/92%, λ_center shifts ±6 nm. | As stated. |
| G5 | SiO₂ cladding ±400 nm: peak CE unchanged, λ_center → 1540/1565 nm. | As stated. |
| G6 | **Ag-thickness sensitivity** (NOT analyzed by paper) — propose adding it. | New result; flags fabrication risk paper did not address. |

## Tier H — Plot-data sanity (when paper data is digitized)

| # | Step | Pass criterion |
|---|---|---|
| H1 | For every digitized figure: count series ≥ number of curves in the figure. | Hard stop if count mismatches; flag missing curves explicitly. |
| H2 | Detect y-axis units (fraction 0–1 vs % 0–100) per CSV and convert before any cross-figure comparison. | All CE values in a consistent unit. |
| H3 | Label series by physical anchor (peak height / peak λ), not by series_id ordering. | Comparison invariant to extractor's internal ordering. |
| H4 | Reject any "spectrum" whose half-width exceeds the figure's x-range or whose peak exceeds 100%. | Filters out field maps mis-extracted as curves (e.g. img-9). |

---

# Comparison vs `validation_report_Tan2022_HPW_GratingCouplers.md`

✅ = covered and correct ⚠ = covered with caveats / errors fixed in this revision 🔴 = not covered

| Tier | Step | Status | Notes |
|---|---|---|---|
| **A** | A1 Eq. (1) derivation | ✅ | Section 5.1, derivation + 1% numerical residual. |
| | A2 Eq. (2) polarization | ✅ | Section 5.2, correct TM choice. |
| | A3 Apodization period sequence 654→695 from Eq. (1) | 🔴 | Report only verifies *general* ΔP scaling; never plugs in f₁₋₁₀ to recover 654 → 695. |
| | A4 dB conversion 79% ↔ −1.03 dB | 🔴 | Headline number stated, never re-derived. |
| | A5 Two-stage composition 84.3·94.9% | ⚠ | Reported as confirming 79% (Section 7 Check 1); now downgraded — same simulation chain, not independent. |
| | A6 Indirect bound | ✅ | Section 7 Check 2 — exact. |
| | A7 Loss-budget sum vs CE | ⚠ | Done, but HPW-1 uniform 62.7%-vs-73% gap was originally explained as a 2D/3D mix-up; Issue #1 rewritten because the paper never gives a 3D uniform CE to confirm 62.7%. |
| | A8 Mode-area vs α ordering | ✅ | Section 7 Check 4. |
| **B** | B1, B2 Indices vs literature | ✅ | Section 10. |
| | B3 Dispersion across 1450–1650 nm | 🔴 | Listed as a missing implicit parameter (Issue #4) but not actually tested. |
| **C** | C1–C5 Independent mode-solver checks | 🔴 | None done. n_eff for the grating slab is asserted (~2.0–2.2), not computed. Mode area 0.2668 µm² and α 0.10 dB/µm are not independently recomputed. |
| **D** | D1–D5 2D FDTD reproduction | 🔴 | Report does not re-run any FDTD; "CE=73% / 91% consistent with extracted plot data" is the closest claim, and it was weakened because the Uniform 73% curve was never separated by the extractor. |
| **E** | E1–E9 3D FDTD reproduction | 🔴 | Same — no actual 3D rerun. The Fig 3d cross-check originally used the wrong CSV (`img-9` = the field map, not `img-8`); mapping fixed. Even after the fix, the extractor only recovers ≈80% peaks for both curves, so 73% one-stage is **not** independently confirmed. |
| **F** | F1–F3 HPW-2/3/4 reproduction | ⚠ | HPW-2 backed by loss-budget arithmetic only. HPW-3 and HPW-4 marked "PLAUSIBLE" with no independent check; this matches reality. |
| **G** | G1 Groove-width tolerance | ⚠ | 4 of 5 groove curves digitized; numbers cited from text, not re-derived. |
| | G2 Si-thickness tolerance | 🔴 | **Not** independently verified — the Fig 8 blue curves never made it through plot extraction (4 of 7 series). Explicit warning now in the validation script. |
| | G3–G5 etch / SiO₂ intermediate / cladding | ⚠ | Repeated from paper, not cross-checked. |
| | G6 Ag-thickness sensitivity | 🔴 | Not in paper, not in report. Worth flagging as a fabrication-risk gap. |
| **H** | H1 Series-count check | ⚠ | The original script silently accepted 4 series in Fig 8 and the wrong file for Fig 3d. Now flags explicitly. |
| | H2 Unit detection | ⚠ | Originally absent (the script assumed % everywhere, leading to a KeyError on Fig 8). Now auto-detected. |
| | H3 Label-by-anchor | ⚠ | Originally labelled by `series_id` order, producing the swapped Uniform/Apodized labels for Fig 1c. Now labels by peak height. |
| | H4 Spurious-curve rejection | ⚠ | The 100%-peak spurious "curves" from extracting a field map (img-9 routed to Fig 3d) were never rejected; the root cause (wrong file) is now fixed. |

---

## Net assessment

The existing report is strong on **paper-side internal consistency** (Tiers A, B, the parts of H it touches, references, novelty). It is essentially silent on **independent numerical reproduction** (Tiers C, D, E, F, G — i.e. the actual FDTD work and the mode-solver work that would prove the paper's numbers, not just self-consistency). The only "reproduction" attempts in the original artifact were plot-data digitization comparisons, and those were broken by the four pipeline errors already fixed (wrong file, column-case, unit scaling, series-id labelling) plus two extractor coverage gaps that **cannot** be fixed by software changes alone (Fig 1c Uniform curve and Fig 8 Si-thickness curves).

If full reproduction is the goal, the next deliverable should be **Tier C** followed by **Tier D** (≈1 day, gives uniform/apodized 2D peaks); **Tier E** is the multi-day chunk where the 79% headline either lives or dies. **Tiers F and G** are scaleable in a parameter-sweep harness afterwards.
