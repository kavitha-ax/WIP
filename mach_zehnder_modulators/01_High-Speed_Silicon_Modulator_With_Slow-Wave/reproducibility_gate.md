# Step 6 — Reproducibility decision gate

Each OUTPUT row from `parameters.csv` is classified PASS / CONDITIONAL /
FAIL under the no-solver scope.

- **PASS** — computable from INPUTs sourced via {explicit, implicit-from-
  figure, implicit-from-text, from-reference}.
- **CONDITIONAL** — computable once one or more declared solver-inputs are
  fixed at their nominal values. Output is gated on those.
- **FAIL** — requires a Maxwell / mode solver or undisclosed process/link
  inputs.

## Gate verdicts

| # | output_id                              | paper value | verdict       | one-line reason                                                                                                                |
|---|----------------------------------------|-------------|---------------|--------------------------------------------------------------------------------------------------------------------------------|
| 1 | Z0_slowwave_loaded_lowf                | 50 Ω        | CONDITIONAL   | Needs L_tl_SW, C_tl_SW (solver-inputs). With Fig-2 spot values yields ~55 Ω (see C2 inconsistency).                            |
| 2 | EO_3dB_BW_0V                           | 21.5 GHz    | CONDITIONAL   | Needs solver-input R_tl(f), L_tl(f), C_tl(f) for slow-wave + R_pn_contact_extra (E1+E3+E4).                                    |
| 3 | EO_3dB_BW_neg1V                        | 27 GHz      | CONDITIONAL   | Same + C_pn(-1V) via abrupt-junction (E6); paper C_pn quoted only at 0 V.                                                       |
| 4 | RF_6p4dB_BW_0V                         | 21 GHz      | CONDITIONAL   | Same TL inputs as #2.                                                                                                          |
| 5 | RF_6p4dB_BW_neg1V                      | 26 GHz      | CONDITIONAL   | Same TL inputs as #3.                                                                                                          |
| 6 | Sim_RF_6p4dB_BW_0V                     | 24 GHz      | CONDITIONAL   | Pure-sim target; needs slow-wave TL params (solver-input).                                                                     |
| 7 | Vpi_smallsignal                        | 7.8 V       | CONDITIONAL   | Needs mode-overlap Γ (solver-input) + Soref-Bennett (E5) + depletion-width derivative (E6) (E8).                               |
| 8 | Vpi_DC_eacharm                         | 5.5 V       | CONDITIONAL   | Needs Γ + integrated Δn over 0→5.5 V (E7).                                                                                     |
| 9 | n_eff_RF_sim_SW_loaded                 | 6.5         | CONDITIONAL   | E1.7 + E12; needs L_tl_SW, C_tl_SW, C_pn (solver-inputs).                                                                      |
|10 | n_eff_RF_meas_SW_loaded_0V_25GHz       | 6.1         | CONDITIONAL   | Same as #9; deviation from sim explained by R_pn_contact_extra.                                                                |
|11 | RF_S11_in_3dBBW                        | < -18 dB    | CONDITIONAL   | E14 needs Z_0(f) + γ(f); both gated on slow-wave TL solver-inputs.                                                             |
|12 | IL_total                               | 8.0 dB      | PASS (consistency) | Sum of four paper-stated components (E10) — always 8.0; CONSISTENCY check, not INDEPENDENT.                                  |
|13 | SlowWave_L_advantage                   | 2.5×        | CONDITIONAL   | CPS L_tl is reproducible via Wheeler/Hammerstad (closed-form). Slow-wave L_tl is a solver-input. The *ratio* depends on it.    |
|14 | SlowWave_C_excess                      | 1.25× (25%) | CONDITIONAL   | Same shape as #13. CPS C_tl reproducible by conformal-mapping K(k)/K'(k); slow-wave C_tl is solver-input.                       |
|15 | BW_PeriodMatch_to_Continuous           | 0.98 (within 2%) | CONDITIONAL | E4 needs α(f) from the slow-wave loaded line (solver-input). The 1−(1−sinc²(·))-type residual is the *robust* part.            |
|16 | ER_28Gbs                               | 12.4 dB     | FAIL          | Requires receiver / measurement model + large-signal Δn(V) nonlinearity; outside no-solver scope.                              |
|17 | ER_40Gbs                               | 10 dB       | FAIL          | Same as #16.                                                                                                                   |
|18 | OSNR_penalty_1p6Vpp                    | 2 dB        | FAIL          | Link-level BER vs OSNR requires receiver noise model + bandwidth-limited large-signal MZM response; out of scope.              |

## Counts

- PASS (consistency only): **1** (IL_total)
- CONDITIONAL: **14**
- FAIL: **3** (the BER / eye-related outputs)

All CONDITIONAL items hinge on the same solver-input set:

1. **L_tl(f)** — slow-wave loaded-line inductance per length
2. **C_tl(f)** — slow-wave loaded-line capacitance per length
3. **R_tl(f)** — slow-wave loaded-line metal resistance per length
4. **Γ**     — optical-mode overlap with the depletion volume in the
              p-n junction

Items (1)–(3) come from Fig. 2 spot values; (4) is not stated anywhere in
the paper.

`reproduce.py` will treat (1)–(4) as top-level constants with paper-derived
nominal values and explicit ranges, and the marimo notebook will expose
them as sliders.
