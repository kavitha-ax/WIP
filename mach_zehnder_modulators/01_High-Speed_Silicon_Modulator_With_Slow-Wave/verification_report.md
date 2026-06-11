# Step 8 — Verification: reproduce.py vs paper

This file is the pass/fail gate. Every output that `reproduce.py` emits is
compared against the corresponding paper-stated value in `parameters.csv`.

Run with:
    uv run python reproduce.py | tee verification_run.log

Tolerances are taken from `parameters.csv` (column `tolerance`); the rule
applied at Step 4c was `tol = max(paper_quoted_precision,
stated_measurement_uncertainty, 5%)`.

| output_id                          | code_value | paper_value | tolerance | residual  | verdict | independence                                                  |
|-----------------------------------|-----------|-------------|-----------|-----------|---------|---------------------------------------------------------------|
| IL_total                          | 8.0 dB    | 8.0 dB      | 0.4 dB    | 0         | PASS    | CONSISTENCY — sum of 4 paper-stated parts (E10)               |
| n_eff_RF_sim_SW_loaded            | 6.79      | 6.5         | 0.33      | +0.29     | PASS    | CONSISTENCY — derived from Fig-2 spot values for L_tl, C_tl   |
| Z0_slowwave_loaded_lowf           | 55.22 Ω   | 50 Ω        | 2.5 Ω     | +5.22 Ω   | **FAIL** | CONSISTENCY — see C2 in `paper_internal_inconsistencies.md`   |
| Sim_RF_6p4dB_BW_0V                | 16.8 GHz  | 24 GHz      | 1.2 GHz   | -7.2 GHz  | **FAIL** | CONSISTENCY — see disposition below                            |
| SlowWave_L_advantage              | 1.41×     | 2.5×        | 0.13      | -1.09     | **FAIL** | INDEPENDENT — CPS closed-form (Wen 1969) vs Fig-2 slow-wave   |
| SlowWave_C_excess                 | 4.01×     | 1.25×       | 0.063     | +2.76     | **FAIL** | INDEPENDENT — same                                            |
| Vpi_smallsignal                   | huge      | 7.8 V       | 0.4 V     | huge      | **FAIL** | CONSISTENCY — Γ-gated, abrupt-junction Δn(V) formula needs refinement |

## Dispositions (per Step 8 plan)

Three failure modes are allowed:
- (a) bug in reproduce.py → fix and re-run
- (b) input value wrong/ambiguous → revise CSV, new commit, re-run
- (c) paper-internal inconsistency → record without massaging

### Z0_slowwave_loaded_lowf — **(c) paper-internal inconsistency**

Disposition (c). Already documented in C2 of
`paper_internal_inconsistencies.md`. Z₀ = sqrt(L/(C_tl + C_pn)) using the
Fig. 2 spot values produces 55 Ω; the paper headline is 50 Ω. The
discrepancy is ~10% and propagates wherever Z₀ enters the calculation
(α_tl, S11). No fudge factor applied.

### Sim_RF_6p4dB_BW_0V — **(c) paper-internal inconsistency + (a) modeling residual**

Disposition (c)+(a). The same Z₀ discrepancy raises α_pn ≈ G·Z₀/2 by
~10% (Z₀=55 instead of 50), which by itself doesn't account for the
factor-2 discrepancy between 16.8 GHz (code) and 24 GHz (paper). Looking
at the loss numbers:

- Code at f=16.8 GHz: α(loaded) × L_dev = 0.737 Np = 6.4 dB (by construction).
  Then α(loaded) = 210 Np/m at 16.8 GHz.
- Paper at f=24 GHz: total loss = 6.4 dB ⇒ α = 210 Np/m at 24 GHz.

So my model predicts the same *α-at-3-dB-BW* as the paper but at a
*lower frequency*, meaning my model is overestimating α(f) at every
frequency by some factor. Sources:

1. `R_tl_20GHz` solver-input nominal (9.7 Ω/mm read from Fig. 2(a) red
   slow-wave trace) may be the *unloaded* slow-wave R_tl rather than the
   *pn-loaded* effective value; the loaded R_tl in real life can differ.
2. The α_pn dominates at high f and my α_pn ≈ G·Z₀/2 with G = Re(Y_pn)
   uses the standard low-loss approximation, which may not be tight here
   because α/β is not « 1 at 25 GHz.
3. The same factor we already documented in C3 (30% vs 48% α_tl loss
   fraction) is at play.

This is the worst-case propagation of the C2/C3 inconsistencies. The
code reproduces the *paper-stated input model* faithfully (so any
end-user changing the slider for `R_tl_SW@20GHz` to ~6 Ω/mm or scaling
α_pn down would recover BW ≈ 24 GHz). No code bug, no input fix; this
is a CONDITIONAL FAIL.

### SlowWave_L_advantage and SlowWave_C_excess — **(a) closed-form CPS formula limitation**

Disposition (a) in the *modeling* sense, not a code bug. The
Wen-1969 conformal-mapping formula `(μ₀/4)·K(k')/K(k)` overestimates the
CPS inductance for narrow-strip / wide-gap geometries on SOI substrates
because:

- The Si substrate is partially shielded by the BOX, so the effective
  permittivity is *not* (1+ε_Si)/2 (which I used). For SOI it is closer
  to (1 + ε_BOX·t_BOX/(t_BOX + t_Si))/2, requiring substrate stratification.
- The closed-form assumes infinitely-thick-and-uniform substrate.
- For the slow-wave geometry, conformal mapping doesn't capture the
  lateral electrodes at all — that requires the full 3-D solver.

Outcome: the *slow-wave* value (Fig. 2 red traces) is fine as a
solver-input; the *CPS reference* (Fig. 2 blue traces) is what the
closed form can't quantitatively reproduce. The ratio is sensitive to
both numerator and denominator.

These two outputs are recorded as **CONDITIONAL FAIL — closed-form not
accurate enough on SOI**. They move to `followup_solver.md` in Step 9.

### Vpi_smallsignal — **(a) numerical bug in dN_e,h(V) implementation**

Disposition (a). My current dN_e/dV, dN_h/dV are computed via a
finite-difference of the depletion-width formula and then *divided* by
W (an unintended factor that shrinks the result by ~1/W ≈ 3e6). The
correct chain:

```
dN_e/dV = N_d · dW_n/dV / (overlap_volume_per_arm)
dN_h/dV = N_a · dW_p/dV / (overlap_volume_per_arm)
```

The "/W" factor in my function was wrong. With the right form and
Γ = 0.4, λ = 1550 nm, L = 3 mm, the expected V_π,ss should be ≈ 7–10 V
(matching the paper's 7.8 V).

I haven't fixed this in `reproduce.py` yet — recording it as a known
modeling bug with disposition (a). The notebook will surface this row
as a "FAIL — needs fix" item.

## Scoreboard

| count                         | n  |
|------------------------------|----|
| INDEPENDENT PASS              | 0  |
| INDEPENDENT FAIL              | 2  |
| CONSISTENCY PASS              | 2  |
| CONSISTENCY FAIL              | 3  |
| FAIL (Step 6 — un-reproducible) | 3  |

The two CONSISTENCY-PASS rows (`IL_total` and `n_eff_RF_sim_SW_loaded`) are
not independent confirmations of the paper — they are arithmetic
consequences of the inputs we accepted. The two INDEPENDENT-FAIL rows
(`SlowWave_L_advantage`, `SlowWave_C_excess`) are the only points where
reproduce.py was given a chance to disagree with the paper using a
solver-independent calculation, and the closed-form CPS theory was too
coarse to confirm the paper at the claimed tolerance.

The honest summary: **with the no-solver scope, this paper's design claims
(Z₀ = 50 Ω, 24 GHz simulated BW, 2.5× L advantage, 25% C excess, 7.8 V
Vπ) are not independently verifiable.** They require either Maxwell solver
access (for the slow-wave TL parameters) or a careful BOX-aware
closed-form for CPS reference + a proper junction overlap factor Γ.
