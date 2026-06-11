# Step 9a — Follow-up: items requiring a Maxwell / mode solver

These are the Step-6 FAIL outputs plus the CONDITIONAL items whose
gating solver-inputs cannot be quantitatively reproduced by closed-form
formulas under the no-solver scope.

For each, we list: target output, which solver-input(s) it would unlock,
nominal value, and the range from `parameters.csv`.

## A. 3-D RF EM (HFSS-equivalent) needed

| target output                       | solver-inputs unlocked                              | nominal               | range (from CSV)                                |
|-------------------------------------|-----------------------------------------------------|-----------------------|--------------------------------------------------|
| Fig. 2(a) — `R_tl(f)` slow-wave     | `R_tl_SW(f)` per-length resistance                  | 9.7 Ω/mm @ 20 GHz     | 9.0–10.3 Ω/mm                                    |
| Fig. 2(b) — `L_tl(f)` slow-wave     | `L_tl_SW(f)` per-length inductance                  | 1.25 nH/mm @ low f    | 1.15–1.35 nH/mm                                  |
| Fig. 2(c) — `C_tl(f)` slow-wave     | `C_tl_SW(f)` per-length capacitance                 | 160 fF/mm @ low f     | 150–170 fF/mm                                    |
| Fig. 2(a) — `R_tl(f)` CPS reference | `R_tl_CPS(f)` per-length resistance                 | 6.4 Ω/mm @ 20 GHz     | 5.7–7.1 Ω/mm                                     |
| Fig. 2(b) — `L_tl(f)` CPS reference | `L_tl_CPS(f)` per-length inductance                 | 0.50 nH/mm @ low f    | 0.45–0.55 nH/mm                                  |
| Fig. 2(c) — `C_tl(f)` CPS reference | `C_tl_CPS(f)` per-length capacitance                | 125 fF/mm @ low f     | 115–135 fF/mm                                    |
| Fig. 2(d) — `Z_0(f)` curves          | from `L_tl`, `C_tl`, `C_pn` above (derived)         | 50–95 Ω visual range  | n/a                                              |
| Fig. 2(e) — `n_eff,RF(f)` curves     | from `L_tl`, `C_tl`, `C_pn` above (derived)         | 2.2 / 4.0 / 4.2 / 6.7 | n/a                                              |

Unlocking these lifts the following CONDITIONAL items in Step 6 to
fully reproducible:

- `Z0_slowwave_loaded_lowf` (= 50 Ω)
- `Sim_RF_6p4dB_BW_0V` (= 24 GHz)
- `EO_3dB_BW_0V`, `EO_3dB_BW_neg1V`, `RF_6p4dB_BW_0V`, `RF_6p4dB_BW_neg1V`
- `n_eff_RF_sim_SW_loaded`, `n_eff_RF_meas_SW_loaded_0V_25GHz`
- `RF_S11_in_3dBBW`
- `SlowWave_L_advantage`, `SlowWave_C_excess` (since the CPS reference would
  no longer rely on the Wen-1969 closed form that fails on SOI; see C-row
  disposition in `verification_report.md`)
- `BW_PeriodMatch_to_Continuous`

## B. Optical mode solver needed

| target output                       | solver-inputs unlocked                                                                                | nominal | range                  |
|-------------------------------------|--------------------------------------------------------------------------------------------------------|---------|------------------------|
| `Vpi_smallsignal` (= 7.8 V)         | `Γ_overlap` — overlap integral of optical mode with depletion-region volume, per arm                  | 0.40    | 0.20–0.60              |
| `Vpi_DC_eacharm` (= 5.5 V)          | same Γ + accurate W(V) over 0→5.5 V using a full Poisson solver if junction is non-abrupt              | 0.40    | 0.20–0.60              |
| `waveguide_loss` (= 12 dB/cm)       | mode propagation loss derived from doping × Soref-Bennett Δα + free-carrier absorption in p+/n+        | 12 dB/cm | 8–16 dB/cm              |

## C. Items that remain FAIL even with solvers

These are link-level / measurement-system items the manuscript states but
that no EM / mode / TCAD solver alone can produce:

- `OSNR_penalty_1p6Vpp` (= 2 dB) — needs receiver-noise model.
- `ER_28Gbs` (= 12.4 dB), `ER_40Gbs` (= 10 dB) — measurement-system + driver
  bandwidth + scope-trigger model.
- BER vs OSNR curves in Fig. 7(b).

## D. Solver implementation hints (for the future interactive notebook)

1. The slow-wave TL is *periodic* in z with period `p_SW = 14 µm`. A 3-D
   HFSS / openEMS / Comsol RF simulation with one unit cell + periodic
   boundaries (master/slave) extracts `L_tl(f)`, `C_tl(f)`, `R_tl(f)`
   directly from the Bloch-mode dispersion.
2. The pn-loading is *not* periodic at the same period — it's continuous
   along the active 3 mm. So the loaded-line analysis is: extract
   unloaded slow-wave parameters by EM, then add C_pn and R_pn (already
   given in the paper) analytically.
3. For the optical mode, an FDE / EME / mode-solver (Lumerical MODE,
   FemSIM, FemEMM, Tidy3D ModeSolver, etc.) with the cross-section from
   Fig. 1(d) is sufficient. Compute Γ as the area-weighted overlap of
   the TE mode |E|² with the depletion-volume slab (W_p × ridge height
   on p-side + W_n × ridge height on n-side), as a function of V.
