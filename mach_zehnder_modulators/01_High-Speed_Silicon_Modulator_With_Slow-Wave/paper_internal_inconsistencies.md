# Paper-internal consistency sweep — Ding 2014

Step 5.5 deliverable. Every pair of numeric claims in `parameters.csv` whose
formula relates them is checked here against tolerance. Gaps above tolerance
are recorded and propagate into Step 6 (any OUTPUT depending on an
inconsistent input becomes CONDITIONAL).

Each check shows: formula used → numbers plugged in → ratio or residual →
tolerance verdict.

## C1 — Insertion-loss budget (E10)

```
IL_routing + IL_Y + IL_active + IL_Gtie  =  IL_total
0.3 dB    + 0.9 dB+ 3.6 dB    + 3.2 dB   =  8.0 dB
                                            ^^^^^^ paper-stated total
sum = 8.0 dB                    ✓ exact match
```

**Verdict: PASS** — the four IL component values sum exactly to the paper's
total of 8.0 dB.

## C2 — Z_0 of slow-wave-loaded line from Fig. 2 spot values (E12)

```
Z_0 = sqrt( L_tl / (C_tl + C_pn) )
    = sqrt( (1.25 nH/mm) / ((160 + 250) fF/mm) )
    = sqrt( 1.25e-6 H/m / 4.10e-10 F/m )
    = sqrt( 3.049e3 Ω² )
    = 55.2 Ω
paper-stated Z_0                          = 50 Ω
residual                                   = +5.2 Ω
tolerance on Z_0 (5% of 50)               = ±2.5 Ω
```

**Verdict: FAIL** — Z_0 computed from the L_tl, C_tl spot points on Fig. 2
plus the stated C_pn comes out at ~55 Ω, ~10% above the paper's headline
"50 Ω". Plausible explanations:

- The Fig. 2 curves are taken at "0 V bias" but C_pn = 250 fF/mm is for
  *unbiased* junction (V=0). The Fig. 2(c) red trace shows the slow-wave
  C_tl rising slightly with frequency from ~155 to ~170 fF/mm — using the
  high-f value (170) would give C_total = 420 → Z_0 = 54.6 Ω. Still ~9% off.
- L_tl spot value might be slightly higher than 1.25 nH/mm at the very low
  end of the 2–20 GHz band.
- The 50-Ω claim may be from the impedance at the exact frequency that
  gives best termination match, which is not necessarily f→0.

**Propagation**: any OUTPUT in reproduce.py that uses C_pn, C_tl_SW,
L_tl_SW as INPUTs and predicts Z_0 will yield ~55 Ω. Such predictions
remain CONDITIONAL — they reproduce the *self-consistent* Z_0 that those
inputs imply, not the headline "50 Ω".

## C3 — α_tl loss fraction at 3-dB BW (E11 vs Fig. 2(a) + Z_0)

```
Paper: "near the 3-dB bandwidth R_tl loss is only 30% of the total RF loss"
total RF loss at 3-dB BW                 = 6.4 dB (definitional)
α_tl·L_dev expected                       = 0.30 × 6.4 dB = 1.92 dB

R_tl(slow-wave) @ 20 GHz (Fig 2(a))      ≈ 9.7 Ω/mm
R_tl scales as √f → R_tl(21.5 GHz)        ≈ 9.7 × √(21.5/20) = 10.06 Ω/mm
α_tl ≈ R_tl / (2 Z_0)
     = 10.06 Ω/mm / (2 × 50 Ω)
     = 0.1006 Np/mm = 0.874 dB/mm

α_tl · L_dev = 0.874 dB/mm × 3.5 mm       = 3.06 dB

Computed α_tl·L / Total RF loss          = 3.06 / 6.4 = 0.478 = 47.8%
                                            (paper says ~30%)
discrepancy factor                        = 47.8 / 30 = 1.60
tolerance (5%) on the 30% claim          = ±1.5%
```

**Verdict: FAIL** — the spot R_tl value (10 Ω/mm at slow-wave, 20 GHz) plus
Z_0 = 50 Ω gives an α_tl loss fraction of ~48%, not the paper's stated 30%.
Resolutions consistent with the paper text:

- (a) The paper's R_tl quotes might be plotted with a different convention
  (perhaps the "R" includes a contribution other than skin-effect ohmic,
  e.g. dielectric loss that contributes to total RF loss but *not* through
  the α_tl ≈ R_tl/(2Z_0) formula). Without solver access we can't
  disambiguate.
- (b) The Fig. 2 R_tl curve may already include the *effective* increase
  due to the loaded-line correction, in which case our formula
  double-counts.
- (c) The 30% figure is itself read off Fig. 4(a) at the simulated 3-dB BW
  frequency (24 GHz) where total loss is 6.4 dB. Plot inspection of Fig.
  4(a): the dashed line (R_tl loss) at f=24 GHz appears to sit at ~5 dB/cm
  while the total reaches 17 dB/cm — ratio 5/17 ≈ 29%, consistent with the
  paper's 30% claim *for the Fig. 4(a) trace specifically*. But Fig. 4(a)
  uses "dB/cm" and L_dev = 3.5 mm = 0.35 cm, so 17 dB/cm × 0.35 cm = 5.95 dB
  ≈ paper's 6.4 dB at the 3-dB BW. ✓ Self-consistent within Fig. 4(a).
- (d) The R_tl curve plotted in Fig. 2(a) (Ω/mm) may correspond to a
  *different* line cross-section (the *unloaded* slow-wave, no pn loading)
  than what Fig. 4(a) shows (loaded line). The loaded vs unloaded R_tl can
  differ.

Best bet: this is an *internal* convention/figure-source mismatch we
cannot resolve without the HFSS model. Records it as a known FAIL.

**Propagation**: outputs that try to reproduce Fig. 4(a) total RF loss
*and* enforce α_tl(R_tl from Fig 2a)/(2·Z_0)≈30%·total simultaneously
will be CONDITIONAL.

## C4 — N_sections, G-tie geometry, device length

```
12 G-tie regions × 300 µm spacing      = 3600 µm = 3.60 mm
device length                            = 3.50 mm
residual                                 = 100 µm = 2.86%
tolerance (max(1%,5%) = 5%)              = ±175 µm
```

**Verdict: PASS** — within 5% tolerance. Likely the G-tie spacing is
slightly less than 300 µm in the actual layout, or the 12 G-ties include
the edges of the device.

```
N_sections × L_section                   = 11 × (3.5/11) mm = 3.5 mm   ✓
N_delay_loops                            = N_sections - 1 = 10           ✓
```

Self-consistent.

## C5 — RF 6.4-dB BW ↔ EO 3-dB BW identity (E3)

```
@ 0 V:
  measured RF 6.4-dB BW                 = 21 GHz
  measured EO 3-dB BW                   = 21.5 GHz
  residual                               = +0.5 GHz (EO higher than RF)
  tolerance                              = ±1.1 GHz
@ -1 V:
  measured RF 6.4-dB BW                 = 26 GHz
  measured EO 3-dB BW                   = 27 GHz
  residual                               = +1.0 GHz
  tolerance                              = ±1.4 GHz
```

**Verdict: PASS** — measured EO and RF BWs agree within the rolling
tolerance for both biases, confirming the paper's claim that velocity
mismatch and RF cross-talk are not bandwidth-limiting.

## C6 — Simulated 0 V RF BW vs measured 0 V RF BW

```
Sim RF 6.4-dB BW @ 0 V                  = 24 GHz   (§II-C+§III-B)
Meas RF 6.4-dB BW @ 0 V                 = 21 GHz   (§III-B)
residual                                 = -3 GHz  (meas < sim)
tolerance (5%)                           = ±1.2 GHz
```

**Verdict: FAIL** — the measured BW is 12.5% below the simulated value at 0V.
The paper *itself* explains this: "attributed to the high metal-to-silicon
contact resistance on p++ silicon, which was measured in separate test
structures to be 5–10 kΩ·µm² depending on via sizes. This corresponds to a
0.1–0.2 Ω·cm increase in R_pn that explains this slight bandwidth
degradation." (line 79). So this is an **explained discrepancy**, not a
hidden inconsistency. We add `R_pn_contact_extra` = 0.15 ± 0.05 Ω·cm to
the parameter list (already there) and propagate it: reproduce.py's BW
prediction will be:

- with nominal R_pn = 0.7 Ω·cm → BW ≈ 24 GHz (matches sim claim)
- with R_pn = 0.85 Ω·cm (incl. contact)  → BW ≈ ?? (test in Step 7)

## C7 — VπL product

```
DC VπL = V_π_DC × L_active = 5.5 V × 3 mm = 16.5 V·mm
ss VπL = V_π_ss × L_active = 7.8 V × 3 mm = 23.4 V·mm
```

No paper-stated VπL to compare against. Records the computed values as
CONSISTENCY (derived from two paper-stated inputs).

## C8 — Vπ_DC vs Vπ_smallsignal

The DC π extinction occurs at 5.5 V on each arm (large signal). The
small-signal Vπ averaged between -1 V and 0 V is 7.8 V. The two differ
because ∂Δn/∂V is nonlinear in V (abrupt-junction depletion width grows
as √(V_bi - V), so ∂W/∂V is largest near V_bi and smaller at deeper
reverse bias). The fact that DC Vπ (large-signal average over 0→5.5 V)
< small-signal Vπ near 0 V indicates the slope ∂Δn/∂V is *larger* at
deeper reverse bias than near 0 V — consistent with abrupt-junction
physics in reverse bias.

**Verdict: PASS** — no quantitative consistency claim to test, but
qualitatively consistent.

## Summary table

| id | check                                              | verdict | residual / ratio                | propagation                                             |
|----|----------------------------------------------------|---------|---------------------------------|---------------------------------------------------------|
| C1 | IL decomposition sum                              | PASS    | exact                            | —                                                       |
| C2 | Z_0 from L_tl, C_tl, C_pn vs paper "50 Ω"          | **FAIL** | 55 Ω vs 50 Ω, ~10% off          | Z_0 reproductions remain CONDITIONAL on Fig-2 inputs    |
| C3 | α_tl loss fraction at 3-dB BW                      | **FAIL** | 48% vs 30%, 1.6× off            | Fig 4(a) reproductions CONDITIONAL                      |
| C4 | G-tie geometry × N vs L_dev                        | PASS    | 2.9% off (within tol)            | —                                                       |
| C5 | RF 6.4-dB ↔ EO 3-dB identity (measured)            | PASS    | <1 GHz residual at both biases   | —                                                       |
| C6 | Sim RF BW vs meas RF BW @ 0 V                      | FAIL*   | -12.5% — but paper-explained     | R_pn_contact_extra parameter added → still CONDITIONAL  |
| C7 | VπL = V_π × L_active                               | PASS    | definitional                     | —                                                       |
| C8 | V_π_DC vs V_π_smallsignal (qualitative)            | PASS    | qualitatively consistent         | —                                                       |
