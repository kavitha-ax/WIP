# HANDOFF — Ding 2014 reproduction

Pick this up in a future session. Everything below is what a fresh agent
needs to know to continue.

## What this folder is

A "no-solver reproduction" of:
> R. Ding *et al.*, "High-Speed Silicon Modulator With Slow-Wave Electrodes
> and Fully Independent Differential Drive," *J. Lightwave Technol.* 32(12),
> 2240–2247 (15 June 2014).

Ground rule of the reproduction plan: **no Maxwell / FEM / FDTD / eigenmode
solver.** Allowed primitives: algebra, finite differences, closed-form
CPS/CPW formulas (Wheeler / Hammerstad / Wen / K(k)/K'(k)), Soref-Bennett
Δn/Δα, abrupt-junction depletion width. Mode-derived quantities are
inputs, not outputs. Units carried via `pint`. dB power = 20·log₁₀|V|.

## State of the plan (10 steps)

All ten plan steps completed in commits `157ad7c` (Step 0) and `f1305b3`
(Steps 1–10).

| step | artifact                            | status                                                    |
|------|-------------------------------------|-----------------------------------------------------------|
| 0    | `legacy/`                           | prior reproduction archived & quarantined                 |
| 1    | `figures.md`                        | full 25-PNG → 9-figure inventory                          |
| 2    | `sanity_gate.py`, `sanity_gate_report.md` | all 6 prior extractions FAILED; 3 had wrong-figure axes (moved to `extracted_legacy_rejected/`). Re-extracted 13/14/16/17 via MCP `axiomatic-plots`; **img-14 still empty** — needs hand-digitization. |
| 3    | folded into Step 10 marimo          | replot QC deferred per user direction                     |
| 4    | `equations.md`, `parameters.csv`    | 15 equation entries, 75-row parameter table               |
| 5    | `io` column in `parameters.csv`     | every row tagged INPUT or OUTPUT                          |
| 5.5  | `paper_internal_inconsistencies.md` | 2 real inconsistencies recorded (C2, C3)                  |
| 6    | `reproducibility_gate.md`           | 1 PASS, 14 CONDITIONAL, 3 FAIL                            |
| 7    | `reproduce.py` (+ `pyproject.toml`) | `uv run python reproduce.py` runs end-to-end              |
| 8    | `verification_report.md`            | 0 INDEPENDENT-PASS, 2 CONSISTENCY-PASS, 5 FAIL            |
| 9    | `followup_solver.md`, `followup_missing_inputs.md` | what unlocks each FAIL                       |
| 10   | `reproduction_ding2014.py` (marimo) | Imports `reproduce.py`. Sliders for 4 solver-inputs. Exports clean. |

## Headline numerical state

After `uv run python reproduce.py` with nominal solver-inputs (Lₜₗ=1.25 nH/mm,
Cₜₗ=160 fF/mm, Rₜₗ@20 GHz=9.7 Ω/mm, Γ=0.4):

| output                       | code         | paper      | verdict | note                                                          |
|------------------------------|--------------|------------|---------|---------------------------------------------------------------|
| IL_total                     | 8.0 dB       | 8.0 dB     | PASS    | CONSISTENCY (sum of 4 paper-stated parts)                     |
| n_eff,RF (slow-wave loaded)  | 6.79         | 6.5        | PASS    | CONSISTENCY (derived from L, C, C_pn inputs)                  |
| Z₀ (slow-wave loaded, low f) | 55.2 Ω       | 50 Ω       | FAIL    | matches C2 inconsistency in paper-internal sweep              |
| Sim RF 6.4-dB BW @ 0 V       | 16.8 GHz     | 24 GHz     | FAIL    | propagation of C2/C3 inputs; no fudge applied                 |
| Slow-wave L_tl advantage     | 1.41×        | 2.5×       | FAIL    | Wen-1969 closed-form CPS reference too crude on SOI           |
| Slow-wave C_tl excess        | 4.0×         | 1.25×      | FAIL    | same                                                          |
| V_π,small-signal             | ~10⁵ V       | 7.8 V      | FAIL    | **known bug** in `output_Vpi_smallsignal` (dN/dV math)        |

## Known open issues — pick from here next session

### High-priority (cheap fixes)

1. **Fix Vπ formula.** In `reproduce.py::output_Vpi_smallsignal`, the
   computation of `dNe` and `dNh` mistakenly divides by `(W_plus + W_minus)`
   — that's the bug. The right form is:
   - dW_p/dV = (dW/dV) · N_d/(N_a + N_d)
   - dW_n/dV = (dW/dV) · N_a/(N_a + N_d)
   - dN_e_swept/dV = N_d × dW_n/dV    (electrons swept out per unit lateral
     length, per V)
   - dN_h_swept/dV = N_a × dW_p/dV
   - dn_si/dV ≈ Soref-Bennett(dN_e, dN_h) per unit Δ-volume; convert to
     waveguide Δn,eff via Γ
   - V_π,ss = λ / (2 · Γ · |∂n_si/∂V| · L_active)
   Expected V_π,ss ≈ 7–10 V with Γ ≈ 0.4. See `equations.md` §E5–E8.

2. **Hand-digitize img-14 (Fig. 4(b) EO BW vs N delay loops).** The
   axiomatic-plots MCP tool returns empty for this plot (likely confused
   by the discrete integer x-axis). The curve has ~10 integer points
   plus a horizontal asymptote at 24.3 GHz — easy to hand-eyeball into
   a small CSV.

### Medium-priority (modeling work, no solver)

3. **CPS reference closed-form for SOI.** The Wen-1969 K(k)/K(k') formulas
   used in `output_SlowWave_L_advantage` and `output_SlowWave_C_excess`
   give CPS L_tl ≈ 0.89 nH/mm and C_tl ≈ 40 fF/mm — but the paper's Fig.
   2 blue traces show 0.50 nH/mm and 125 fF/mm. The closed form needs
   the SOI BOX layer accounted for (stratified ε_eff): see followup_solver.md §A.
   Better closed-form alternatives: Hammerstad-Jensen with multilayer
   correction, or Bedair-Wolff thick-substrate CPS.

4. **Improve α_pn ↔ Z₀ self-consistency.** The Step 5.5 sweep found that
   α_tl loss fraction at 3-dB BW computes to ~48% vs paper's 30%. Two
   possible reconciliations to try:
   - Treat Fig. 2(a) R_tl as the *unloaded* slow-wave R, and apply a
     loaded-line correction R_tl,eff = R_tl_unloaded · (1 + ωR_pn·C_pn …).
     If this brings α_tl down by ~1.5×, the 30% claim is recovered.
   - Use the full γ = √(Z·Y) result and back out the *actual* α_tl
     contribution as Re(γ_with_R_tl=0) subtracted from full γ. This is
     more rigorous than the low-loss α_tl ≈ R/(2Z₀) approximation.

### Low-priority (out-of-scope under no-solver rules — but worth noting)

5. The plan explicitly excludes Maxwell / mode solvers. If that
   constraint is relaxed in a follow-up, `followup_solver.md` lists
   exactly what each unlocked solver-input would convert from FAIL to
   PASS. The slow-wave TL parameters are the dominant unknowns.

6. Link-level outputs (BER vs OSNR, OSNR penalty, eye ER) are FAIL
   regardless of solvers — they need a receiver/driver model. Out of
   any reasonable scope for "reproducing the paper's design claims".

## How to resume in 30 seconds

```bash
cd /Users/magarciaporcel/Ax_AI/Photonics/Notebooks/GitHub/Digital_Twins/mach_zehnder_modulators/01_High-Speed_Silicon_Modulator_With_Slow-Wave
uv run python reproduce.py           # see current results
uv run marimo edit reproduction_ding2014.py  # interactive notebook
```

Read in this order if context is fresh:
1. `figures.md` — what each PNG is
2. `parameters.csv` — what every number is and where it came from
3. `equations.md` — the math
4. `paper_internal_inconsistencies.md` — what the paper says vs what its own
   inputs imply
5. `verification_report.md` — the current PASS/FAIL state

## Conventions to honor

- Python via `uv` only (`uv run …`); never `pip` or system `python -m venv`
  (matches the global preference in `~/.claude/CLAUDE.md`).
- Treat `legacy/` and `extracted_legacy_rejected/` as untrusted history —
  do not consult their contents to inform new work.
- No fudge factors. If reproduce.py disagrees with the paper, disposition
  is (a) bug, (b) input revision (with a new commit), or (c) recorded
  paper-internal inconsistency. C2 and C3 are already in bucket (c).
- Tolerance rule: `max(paper_quoted_precision, stated_measurement_uncertainty, 5%)`.
  Already baked into the `tolerance` column of `parameters.csv`.

## Provenance

- Commit `157ad7c` — Step 0 archive
- Commit `f1305b3` — Steps 1–10 reproduction artifacts

Authoring agent: Claude Opus 4.7 (1M context). User-directed scope decision
mid-run: "defer plot QC" — i.e. raw extractor output is acceptable in the
marimo overlays with caveats; do not block on perfect curve extraction.
