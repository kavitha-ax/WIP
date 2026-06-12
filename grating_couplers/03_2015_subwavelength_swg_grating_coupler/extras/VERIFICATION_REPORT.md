# Verification & Validation audit — Benedikovic-2015 SWG grating-coupler twin

**Scope.** Stage 0 (n_SWG synthesis) + Stages 1–4 (`codes/gc_fdtd.py` builders,
`codes/gc_specs.py`, `stage_*/verification.json` / `validation.json` /
`results.json`, `stage_0_nswg/nswg_methods.py`), against
`extras/paper_simulation_claims.md` and `extras/paper.md`, on four axes:
**correctness** (tidy3d setup vs paper), **consistency** (claims ↔ configs ↔
code), **precision** (calculations), and the **known limitations**.

**Method.** No existing file was modified. All evidence was produced by the
scripts in this folder (`check_geometry.py`, `check_mesh_source.py`,
`check_postproc.py`, `check_mirror_tmm.py`), run with `~/.venvs/uq` python
(tidy3d 2.11.2, local-only — no cloud calls): every stage simulation was built
and introspected (ε line-scans per period, grid, monitors, local mode solve),
the postprocessing formulas were unit-tested synthetically, and the stage-4
mirror was cross-checked with an independent transfer-matrix calculation.

---

## Remediation round — 2026-06-11 (status: COMPLETE)

All "suggested next-round actions" below were implemented the same day and the
twin was **re-baselined on the tidy3d cloud** (stages 1–4 re-run via
`run_stage.py --run`; stage 0 recomputed locally; total cloud spend ≤ ~4 FC
max-estimate, billed lower with early shutoff). Every fix moved the twin
**toward** the paper, sharpest where the audit predicted:

| Stage | KPI | before | after | paper | comment |
|---|---|---|---|---|---|
| 1 | η (dB) | −5.113 | **−5.290** | −5.30 | Δ vs paper +0.19 → **+0.01** (F1+F5 biases removed) |
| 1 | P_back | 5.2 % | **7.6 %** | – | facet echo no longer masks the grating reflection |
| 1 | P_up | 40.4 % | **39.3 %** | 39 % | Δ 1.4 pp → 0.25 pp |
| 1 | overlap | 76.2 % | **75.4 %** | 74 % | window-normalization bias removed |
| 2 | η (dB) | −2.437 | −2.475 | −2.60 | Δ +0.16 → +0.13 |
| 3 | η (dB) | −2.031 | −2.036 | −1.92 | stable under the F4 grid change (15 nm uniform-x) |
| 4 | η robust (dB) | −0.912 | −0.915 | −0.67 | stable; now on the SAME x-grid as stage 3 |
| 4 | η literal 10 nm | −1.268 | −1.287 | – | informational outlier, unchanged story |
| 4 | η PEC bound | −0.753 | −0.757 | – | twin's lossless upper bound |
| 1–3 | P_sum_total | n/a | 0.99–1.00 | 1 | new flux_thru closes the energy budget |
| 4 | P_thru / absorbed | n/a | 2.4 % / ~5 % | – | literal film's loss now decomposed |

Validation: **20/20 gating checks pass** (`validate.py`), cross-validation
passes on all four stages (`cross_validation/cross_validate.py`).

**fdtdx cross-engine refresh (same day).** Correction to an interim note: the
fdtdx scene never had the tidy3d builders' end-facet (its waveguide reaches the
domain edge through fdtdx's interior PML), but its overlap postprocessing
carried the same F5 windowed-normalization bias — on an even narrower window
(detectors spanned the grating only). Fixes applied to
`cross_validation/swg_gc_fdtdx.py` (analytic normalization + detectors widened
to grating ±2 µm), then all four stages were re-run headless on **CPU JAX**
(`run_fdtdx_cpu.py`, 6–13 min/stage, fdtdx 0.6.2, voxel 20 nm / 1000 fs):
η = −5.06 / −2.82 / −2.12 / −0.98 dB → within **±0.35 dB of the tidy3d twin**
and **±0.31 dB of the paper**; energy budgets close to 1.00–1.01. The two
engines now agree on the stage-1 back-reflection to three significant figures
(P_back = 0.0753 fdtdx vs 0.0757 tidy3d) — strong independent confirmation of
the F1 facet diagnosis. Residual spread = the documented 20-nm uniform-grid
staircase (stage 2 reads θ = 26.5° vs 27°).

Implementation map: F1/F2/F3/F4/F5/F7 in `codes/gc_fdtd.py` (and F1 also in
`figures/gen_fig2a.py`, `cross_validation/gen_explicit.py`); F8 in
`stage_0_nswg/nswg_methods.py` (`ANGLE_PIN` now derived from
`stage_1_uniform_10deg/results.json`); F9 in `README.md` + the corrected Al/PML
comment. New KPIs `P_thru` / `P_sum_total` added to `full_kpis` (guarded for
older datasets); `P_sum` keeps its historical definition so the committed
validation gates are untouched. README / `digital_twin.py` /
`cross_validation/` numbers re-baselined.

**Figure-cache regeneration (same day, cost authorized).** Every figure-level
cache was regenerated with the fixed builders:

* **Spectra (Fig 2b/3b)** — peaks −5.16 / −2.47 / −2.01 / −0.89 dB at
  1557/1550/1553/1553 nm; 3-dB bandwidths 64/70/70/67 nm (paper measured
  ~60 nm). Stage-1 curve deepened by 0.20 dB (the F1+F5 fixes); others ≤0.03.
* **Blueshift** — +7 nm hole bias → −11 nm peak shift, unchanged story
  (paper: ~15 nm measured, attributed to ~7 nm bias).
* **Fig 3a surface** — max −1.96 dB (63.7 %) at (N_a = 20, end 1.80) vs
  paper-point −2.06 dB at (N_a = 10, end 2.20): the plateau is flat to
  ~0.10 dB, same conclusion as before (largest single-point change 0.30 dB at
  the strongly-reflecting low-n_SWG corner).
* **Explicit microstructure (negative control)** — back-reflection rose from
  ~36 % to **~46 %** once the F1 facet stopped masking it (P_sum = 1.000;
  matches the audit's prediction 0.36/(1−0.22) ≈ 0.46). The
  homogenization-limit narrative strengthens accordingly (paper reports ~6 %).
* **Fig 2a map** — regenerated at the fine **31 × 21** grid (the default
  21 × 16 grid was discovered to put t_BOX = 3.0 µm *between* samples while
  the BOX fringe period is ~0.54 µm — the old committed map had used a
  16 × 21 grid with 3.0 on-grid). Reference points now read
  **37.2 % @ (3 µm, 10°)** and **68.6 % @ (3 µm, 27°)** vs the paper's 39/69 %.

**F6 closed (third pass).** `fiber_overlap` now follows the coarse grid search
with two local refinement rounds (final resolution ~0.02° / ~0.01 µm), and all
stage KPIs were re-postprocessed **locally** from the cached `_fdtd_data`
hdf5 files (`repost_kpis.py` — no cloud). De-quantised angles:
θ = 10.70° / 26.96° / 27.12° / 26.80° (literal); η moved ≤ 0.007 dB
(−5.283 / −2.475 / −2.033 / robust −0.910 dB). Stage-0's derived angle pin
re-resolved to 10.70° automatically (the F8 fix working as intended). All
20/20 gates still pass. F10 (paper's ~6 % back-reflection remains bracketed,
not reproduced — ~46 % explicit vs ~1.5 % homogenized) stays as the one
documented, method-inherent limitation. Cloud spend for the full second pass:
max-estimates 0.98 (spectra) + 1.58 (blueshift) + 4.12 (fig3a) + ~1 (explicit)
+ 9.70 (fig2a 21×16, superseded) + 16.88 (fig2a 31×21) + 3.76 (stage re-runs)
≈ **38 FC max** (billed lower; every stage shuts off early at ~4–30 % of
run_time). fdtdx re-runs were local CPU (free).

---

## Verdict at a glance

| Stage | correct? | consistent? | precise? | notes |
|---|---|---|---|---|
| 0 n_SWG | ✅ | ✅ | ✅ | Rytov 0th/2nd formulas reproduce exactly; honest bracket; but both gating checks are tautological (F8) |
| 1 uniform 10° | ✅ with F1 | ✅ | ~+0.14 dB optimistic bias (F1+F5) | Δη vs paper +0.19 dB ≈ explained by F1+F5 |
| 2 uniform 27° | ✅ with F1 | ✅ | ≤ +0.05 dB bias | |
| 3 apodized | ✅ with F1 | ✅ arrays exact | ≤ +0.04 dB bias | per-period ε-scan: all 25 periods exact |
| 4 + Al mirror | ✅ with F1 | ✅ (documented robust-vs-literal choice) | F4 mesh inconsistency vs stage 3 | mirror physics independently confirmed by TMM |

The headline conclusion: **the twin is set up correctly and consistently with
the paper**; every per-period geometry, material, source and monitor checks
out, the overlap/KPI math is exact, and the validation gates all pass. The
findings below are second-order — one real geometry bug (F1, ~0.1 dB-class),
one environment-breaking bug (F2), one latent landmine (F3), and
precision/bookkeeping items.

---

## What was verified as CORRECT (evidence)

**Geometry & materials (all stages).** Layer stack air / Si(0–0.220) /
BOX(−3.0–0) / Si-substrate (or Al+air for stage 4), n = 3.476/1.444/1.0 —
matches paper Sec. 2. ε line-scans at z = 0.11 µm confirm, for **every period
of every stage**, the `[SWG trench | Si tooth]` order (trench first after the
access waveguide — the natural single-etch convention), trench = 0.45 Λz,
tooth = 0.55 Λz, and the trench indices (2.40 uniform; 2.8000→2.2000 chirp then
2.40 tail) at the exact cumulative x-positions of the claims arrays
(`check_geometry.py`: "per-period trench/tooth media: ALL OK" for stages 1, 2,
3, and all three stage-4 variants).

**DC_z convention (the paper's main ambiguity).** Paper says "duty cycle
DC_z = 55%" without defining the convention; the lateral "SWG duty cycle" in
the same paper is a *gap* fraction. The twin's choice (DC_z = **Si-tooth**
fill) is validated two independent ways: (i) the twin's FDTD radiation angles
(10.5° / 27.0° vs paper 10° / 27°); (ii) this audit's analytic slab-index
phase-matching check — tooth-55% predicts 12.6°/27.6°, trench-55% predicts
6.8°/21.3° (`check_mesh_source.py`). Tooth-55% is unambiguously the paper's
meaning.

**Source.** ModeSource at x = −1.5 µm, TE0 slab mode confirmed by a local mode
solve: mode 0 has n_eff = 2.78 with TE polarization fraction 1.00 (next mode is
TM0 at 1.79, safely rejected by target_neff = 2.85). 7-point mode-frequency
interpolation across the pulse band. Polarization = paper's TE.

**Monitors.** flux_up/nearfield at z = +1.22 µm and flux_down at z = −3.3 µm
span [−2, L+2] µm — covers the tilted beam with margin; flux_back (−3.5 µm) /
flux_in (−1.0 µm) bracket the source. All inside the domain. The
`P_inj = flux_in + |flux_back|` normalization was verified **algebraically
immune to the facet echo of F1** (the echo enters both monitors with opposite
sign and cancels exactly) — a genuinely robust choice.

**Postprocessing math** (`check_postproc.py`).
* `overlap_at` (Snyder–Love, the 1/16·|∫(E₁H₂* + E₂*H₁)|² form with
  unit-power normalization): a perfectly matched tilted Gaussian returns
  **1.000000 at θ = 0°, 10°, 27°, 40°** — the cos θ footprint projection, the
  tilt phase k₀ sin θ·x, the −cos θ/Z₀ field impedance and the 1/16
  normalization are all exactly right.
* `full_kpis` arithmetic re-verified against all four committed results.json
  (η = P_up·overlap, dB, P_sum) to machine precision.
* `spectral_kpis`: fixed-fiber-at-λ₀ model is the physically right bandwidth
  definition; the half-power crossing interpolation is correct (ascending-xp
  `np.interp` use is safe); committed spectra are self-consistent
  (e.g. robust mirror: 0.944 × 0.859 = 0.811 → −0.91 dB).
* Stage-0 Rytov 0th/2nd-order EMT formulas reproduce independently to 4
  decimals (2.8056/1.5227/2.8480/1.8944); the slab and microstructure mode
  solves are labeled with the correct polarization semantics.

**Stage-4 mirror physics** (`check_mirror_tmm.py`, independent TMM at the
in-BOX angle 18.3°, TE, Rakić-LD Al n = 1.536+15.330i, power skin depth
8.05 nm — matches the README's δ ≈ 8 nm):
R(10 nm) = 86.2% (A = 9.8%, T = 4.0%), R(50 nm) = 96.4%, R(∞ Al) = 96.6%,
PEC = 100%, no-mirror SiO₂/Si = 18.6%. The FDTD variant ordering and spacing
(−1.27 / −0.91 / −0.75 dB; P_up 0.887/0.944/0.958) track these reflectances.
Two implications: (i) the literal-10 nm twin number is a *correct simulation of
the literal stack* — not a code artifact; (ii) even infinitely thick real Al
cannot reach the paper's −0.67 dB, so the paper's FDTD effectively assumed a
near-ideal mirror — which independently supports the twin's documented
decision to gate the robust-mirror variant. The claims file's t_Al = 10 nm is
deliberately *not* the gated configuration; this deviation is prominently
documented in verification.json, validation.json, README, and the notebook.

**Consistency of configs.** `verification.json` sim_params ↔
`paper_simulation_claims.md` arrays: identical (Λz chirp 751→847 step 10.667 nm,
n_SWG 2.80→2.20 step 0.0667 — 4-decimal rounding only, Δn ≤ 3e-5; tail
0.810/2.40 ×15; stages 1–2 scalars exact). `gc_specs.STAGES` regenerates the
same arrays from endpoint constants. `hole_widths_G_nm` in stage-3 sim_params
is correctly unused by the homogenized builder (G enters only via n_SWG;
explicit-G is exercised in `cross_validation/gen_explicit.py`). Figure
generators reuse the same builders/specs (gen_fig3a's (N_a=10, end=2.20) grid
point reproduces stage 3 exactly — verified algebraically; gen_blueshift's
bias→n_SWG slope is the correct sign and magnitude, −6.667/µm).

---

## Findings (bugs first, then precision, then bookkeeping)

### F1 — BUG (moderate): access waveguide terminates *inside* the domain → spurious Si/air facet
`make_sim_uniform` ends the access waveguide at x = −6.0 with the domain edge
at −6.8 (`make_sim_apodized`: −8.0 vs −8.8; same in `figures/gen_fig2a.py` and
`cross_validation/gen_explicit.py`). The `pml = 0.8` margin treats PML as if it
occupied the outer 0.8 µm of the domain, but tidy3d adds PML *outside*
`Simulation.size` (measured: actual PML occupies 0.18–0.43 µm beyond bounds).
Result: at slab level there is a **0.80 µm air gap inside the domain** before
the boundary — the waveguide presents an abrupt Si/air facet with modal-Fresnel
power reflectance ≈ **22%** (n_eff = 2.78).

Consequences (quantified in `check_postproc.py` (e)):
* `P_inj` is exactly immune (echo cancels between flux_in and flux_back) — no
  normalization error.
* **P_back is understated ~22% relative** in every stage (stage 1: measured
  0.052 → true grating reflection ≈ 0.067). The 36% explicit-microstructure
  back-reflection headline carries the same bias (true value is higher still).
* The facet echo re-enters the grating and re-radiates: **P_up and η inflated
  ≈ +0.06 dB in stage 1** (ρ·r ≈ 1.5%), ≤ +0.02 dB stages 2–4 (smaller r).
* A weak facet–grating Fabry–Perot ripple is superposed on all spectra.

Fix (one line per builder): extend the access waveguide through the boundary
(`rmin x = -INF`, like the BOX/substrate boxes) so tidy3d auto-extends it into
the PML; optionally also rename/repurpose the misleading `pml` margin
variable. Cheap A/B re-run of stage 1 would confirm (expect P_back ↑ to ~6–7%,
η ↓ ~0.05–0.07 dB, ripple reduced).

### F2 — BUG (blocking under the pinned env): `np.trapz` was removed in NumPy 2.0
`requirements.txt` pins `numpy==2.2.0`, but `gc_fdtd.py:256,260,262` call
`np.trapz` (removed in NumPy 2.0; verified to raise `AttributeError` in this
audit). Every `run_stage.py --run` path would therefore **crash in
postprocessing after the cloud run completes** (FlexCredits spent, results
lost). The committed results predate the pin. The replay/validation path never
imports gc_fdtd, which is why `validate.py` still passes. Fix:
`np.trapezoid` (or `from numpy import trapezoid as trapz`).

### F3 — LATENT BUG: `make_sim_uniform(add_mirror=True)` puts dispersive Al through the x-PML
Its Al slab spans x = ±∞, exactly the "dispersive media inside PML diverge"
gotcha the apodized builder documents and avoids (Al clamped to
[−8, L+2]). No stage or figure currently exercises this branch (stage 4 uses
the apodized builder), but it is reachable via
`run_from_verification({"builder": "uniform", "add_mirror": true})` and the
public `make_sim` alias. Fix: clamp Al in x as in `make_sim_apodized`, or
delete the branch.

### F4 — PRECISION: stage-3 vs stage-4 x-mesh inconsistency (same grating, different grid)
Measured (`check_mesh_source.py`): the identical apodized grating is meshed at
**dx = 14.9 nm in stage 3 but 20.0 nm in stage 4** (both min_steps = 30): the
Al film reshapes the auto-grid so the 20-nm override becomes binding — i.e.
stage 4's grating runs at ~22 steps/wvl in Si instead of the intended 30.
Additionally the stage-4 auto-mesher spends **~2100 x-cells at ~3.4 nm pitch
over the access-waveguide region** (Al's |n| ≈ 15.4 drives the x-grid outside
the override box): pure cloud-cost waste (Nx = 3569 vs 1678 for the PEC
variant). Some part of the stage-3→4 Δη (−0.24 dB vs paper) is plausibly
discretization, and the literal/robust/PEC comparison is internally consistent
only because all three variants share the same grid. Fix: extend the
x-override (dl_x = 0.015) over the full Al x-span, or set a uniform x-grid, so
stages 3/4 share resolution.

### F5 — PRECISION: fiber-mode normalization on the truncated monitor window
`overlap_at` unit-normalizes the tilted Gaussian on the monitor window
[−2, L+2]. For stage 1 the optimum sits at xc = 3.64, leaving 1.65% of the
fiber power outside the left edge → overlap (and η) inflated **+0.072 dB**
(measured synthetically). Stages 2–4: 0.7% / 0.26% / 0.12% outside → ≤
+0.03 dB. Together with F1 this accounts for most of stage 1's +0.19 dB
optimism vs the paper. Fix: normalize the Gaussian analytically (closed form)
or extend the nearfield monitor on the −x side.

### F6 — PRECISION (minor): search-grid quantization in `fiber_overlap`
θ-grid 0.5°, xc-grid ~0.3 µm. A 0.5° tilt error costs ≤0.8% overlap (measured
sensitivity: 1° → −3.3%), so reported overlaps can be a few-tenths-% under the
true optimum, and reported angles are quantized (10.5°, 27.0° exactly).
Harmless at the ±2° / ±5 pp gates; worth a finer local refinement if angles are
ever gated tighter.

### F7 — BOOKKEEPING (minor): energy budget omits the transmitted residual
There is no flux monitor past the grating end (the slab terminates into air
there — a reasonable modeling choice, the residual is small). P_sum =
P_up+P_down+P_back ≈ 0.98–0.995 absorbs the un-monitored transmission into the
±0.05 gate. A `flux_thru` monitor at x = L would close the budget to ~1.000
and separate real loss from bookkeeping.

### F8 — BOOKKEEPING: stage-0's two gating checks cannot fail
"operational n_SWG" compares the hard-coded constant 2.40 to 2.40, and the
"radiation-angle pin" validates `ANGLE_PIN = {... 10.5 ...}` — a hard-coded
*copy* of stage-1's FDTD output (`nswg_methods.py:51`), not something stage 0
recomputes. Both are honest bookkeeping (and stage 1 independently gates the
same angle), but stage 0's "2/2 gating checks passed" is self-referential; if
stage 1 were re-run and changed, stage 0 would silently keep validating the
stale copy. Suggest deriving the pin from `stage_1.../results.json` at
validation time.

### F9 — DOCS (cosmetic)
* README "all gating checks passing (**20/20** across the four stages)": the 20
  includes stage 0's two checks — it is 18 across stages 1–4, 20 across all
  five.
* The Al-clamp comment in `make_sim_apodized` says the film "covers the whole
  non-PML region"; in fact it stops 0.8 µm short of the domain edge *inside*
  the domain (harmless for the mirror — the down-beam lands well within the
  film — but the comment encodes the same PML misconception as F1).
* `gen_explicit.py` samples its nearfield at z = +1.5 µm vs the 2-D twin's
  +1.0 µm (inconsequential; overlap is height-invariant here).

### F10 — UNVALIDATED PAPER CLAIM (documented limitation, listed for completeness)
The paper's stage-4 "back-reflections ≈ 6%" has no gating check: the
homogenized twin gives P_back ≈ 1.5% (further suppressed ~22% by F1), while the
explicit-microstructure control gives ~36%. The README correctly attributes
this to the homogenization limit (Λ_SWG = 450 nm > Bragg bound 323 nm — bound
values re-verified) and the claims file lists 6% without a check, so nothing is
silently wrong — but P_back is the one paper number the twin brackets rather
than reproduces.

---

## On the three "known limitations" (the efficiency axis)

1. **Homogenization limit** — confirmed and honestly handled. Bounds
   recomputed: back-reflection Bragg bound 322.9 nm < Λ_SWG = 450 nm <
   cladding bound 455.9 nm. The explicit control's 36% P_back is real (and, per
   F1, if anything understated). The homogenized model is the *paper's own
   method*, so this is a faithful-reproduction choice, correctly framed.
2. **n_SWG synthesis spread** — confirmed. All synthesis formulas verified
   exact; the bracket [1.52 … 2.85] with the vertically-confined slab (2.18)
   nearest 2.40 is honest; the paper's own G→n_SWG data is internally
   non-collinear (linear endpoints give 2.353 at G = 171 vs stated 2.40 —
   recomputed), so no closed form *can* land on all the paper's numbers
   simultaneously. Pinning the operational 2.40 by the radiation angle is the
   right call; see F8 for the bookkeeping nit.
3. **Mirror idealization** — confirmed and now independently quantified by
   TMM (R: 86% literal vs 96.5% robust/∞ vs 100% PEC; A ≈ 10% literal). The
   robust-mirror gating is defensible: the *measured* device (−0.69 dB)
   physically rules out a film behaving like lossy 10-nm Rakić Al, and even
   ideal-thickness real Al cannot reach the paper's −0.67 dB FDTD value.
   Suggested tightening for the next V&V round: state in validation.json that
   the PEC bound (−0.75 dB) is the twin's true upper limit, so the paper's
   −0.67 dB sits 0.08 dB *above* anything the twin's stack can produce — i.e.
   the residual is attributable to the paper's mirror model and the
   homogenization, not to twin setup error.

## Suggested next-round actions (priority order) — ALL DONE 2026-06-11

1. ✅ F1 fixed (waveguide through the PML in all builders) and stages 1–4
   re-run. Outcome exceeded the prediction: stage-1 P_back 5.2 % → 7.6 %
   (predicted ~6.7 %), η −5.11 → −5.29 dB (predicted −0.05…−0.14; the facet
   echo and window bias compounded) — landing 0.01 dB from the paper.
2. ✅ F2 fixed (`_trapz = np.trapezoid` fallback alias); `--run` works under
   the pinned numpy==2.2.0 (verified by the actual cloud re-runs).
3. ✅ F4 fixed (uniform 15-nm x-grid in the apodized builder): stages 3/4 now
   share Nx = 2140 (stage 4 was 3569 — the 3.4-nm band is gone), and the
   stage-4 batch re-ran within a ≤3.8 FC max estimate.
4. ✅ F3 (Al clamped to [−6, L+2] in `make_sim_uniform`), F5 (closed-form
   Gaussian normalization; matched-overlap self-test still 1.000000 on a wide
   window), F7 (`flux_thru` → P_sum_total ≈ 1.00 for the lossless stages),
   F8 (stage-0 pin derived from stage-1 results.json, verified by local
   recompute), F9 (README wording + Al/PML comment) — all in.

Remaining items closed in the second remediation pass (cost authorized by the
maintainer): the fdtdx port was fixed (F5 + widened detectors) and re-run on
CPU JAX — see the cross-engine refresh block above — and every figure-level
cache was regenerated with the fixed builders (see "Figure-cache regeneration"
below).

**Appendix — sibling-twin spot audit (read-only, 2026-06-11).** The two other
grating-coupler twins were audited for the same patterns (findings verified
manually against the code; **no changes applied** — the fix run was
intentionally stopped, so this is report-only):

* `01_2004_taillaert` — **no facet bug** (the index-matching structure spans
  y ∈ [0, +∞) through the PML; an automated pass mis-flagged the oxide layer
  beneath it). It DOES have the field-overlap form of the F5 window bias:
  `codes/gc_specs.py::overlap_M` normalizes with a windowed ∫|g|² while the
  fiber-position scan allows the Gaussian center within 1·w of the window edge
  (≤2.3 % inflation of M there). Closed-form fix: ∫|g|² → wz·√(π/2). No
  np.trapz (already uses trapezoid). hdf5 caches exist under results/data/, so
  a fix can be re-baselined by local re-postprocessing only.
* `02_2010_high_efficiency...` — **no facet bug** (all slabs span ±1000 µm;
  the twin even documents "all slabs extend through the PML"). It DOES have
  the power-form F5 bias: `codes/gc_fdtd.py::fiber_gaussian_profile`
  normalizes the tilted-Gaussian fiber mode by a numeric Σ·dx on the monitor
  window. Closed-form fix: P_f = 0.5·(n_clad/η₀)·w0·√(π/2) (frequency-
  independent; the tilt factors cancel). No np.trapz. hdf5 caches exist
  (single device, fiber-to-fiber, and both Fig-4 sweeps), so local
  re-postprocessing suffices for a re-baseline.
