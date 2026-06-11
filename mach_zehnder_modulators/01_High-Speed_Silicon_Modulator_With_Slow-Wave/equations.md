# Equations inventory — Ding 2014

Step 4b deliverable. Every equation that `reproduce.py` will need is listed
here. Each row gives an `id`, a one-line statement of the equation, the symbols
used, the regime of validity, where in the paper it appears (or "external" if
it is a standard textbook formula brought in to close the no-solver scope),
and a one-line note on how the equation will be implemented.

Convention reminders (Step 0 ground rules):
- No Maxwell / FEM / FDTD / eigenmode solver.
- Algebra, loops, finite differences, numerical quadrature are allowed.
- Closed-form CPS / CPW formulas (Wheeler / Hammerstad / Wen / conformal
  mapping with elliptic integrals K(k), K'(k)) are allowed.
- Soref–Bennett carrier-induced Δn / Δα is allowed.
- Abrupt-junction depletion-width formula is allowed.
- Mode-derived quantities (n_eff(f, λ), A_eff, α_mode, n_g) are *inputs*,
  never outputs.

## E0 — `dB(x)` convention

Used throughout. **dB power = 20·log₁₀|V|** for amplitude quantities (S21, RF
loss, attenuation). When the y-axis of a paper figure is labelled "dB",
treat it as `20·log₁₀|·|` unless explicitly tagged "(power, 10·log₁₀)".

In particular: the paper's "6.4-dB RF S21 bandwidth ↔ 3-dB EO bandwidth"
identity uses this convention — EO is a *power* response (3 dB optical
power) and RF is *voltage* on the line (so 6 dB ≈ 2× in voltage = 2× in
power on the detector after square-law conversion, plus a small velocity-
mismatch correction → ~6.4 dB).

## E1 — Distributed equivalent-circuit propagation constant

Fig. 1(c) and §II-A define per-unit-length elements:
- series: `L_tl(f)` (H/m), `R_tl(f)` (Ω/m)
- shunt: `C_tl(f)` (F/m) **in parallel with** a series branch `R_pn` + `C_pn`
  (the p-n junction loading)

Series and shunt admittances (per unit length):
```
Z_s(ω) = R_tl(ω) + j ω L_tl(ω)                                     (E1.1)
Y_pn(ω) = j ω C_pn / (1 + j ω R_pn · C_pn · (per-length-product))   (E1.2)
Y_p(ω) = j ω C_tl(ω) + Y_pn(ω)                                      (E1.3)
```

> **Watch-out**: `R_pn` is paper-stated as `0.7 Ω·cm` (a *per-length-times-length*
> Ω·cm value — i.e. R·L), while `C_pn` is `250 fF/mm` (per-length). Their RC
> product `R_pn·C_pn = 0.7 Ω·cm × 25 fF/cm = 17.5 ps` (× per-length factor that
> cancels). Take care with units in (E1.2).

Loaded line propagation constant:
```
γ(ω) = sqrt(Z_s · Y_p)                                              (E1.4)
α(ω) = Re γ(ω)         (Np/m)                                       (E1.5)
β(ω) = Im γ(ω)         (rad/m)                                      (E1.6)
n_eff,RF(ω) = β(ω) · c / ω                                          (E1.7)
Z_0(ω) = sqrt(Z_s / Y_p)                                            (E1.8)
```

Implementation: Python `complex` arithmetic; `pint` for units.

## E2 — RF loss decomposition (Fig. 4(a))

Paper §II-C: total RF loss = `α_tl(f) + α_pn(f)`; both come from the same
γ(ω) above. The decomposition has a physical interpretation that holds in
the low-loss limit `α_tl, α_pn « β`:
```
α_tl(ω) ≈ R_tl(ω) / (2 · Z_0(ω))                                    (E2.1)
α_pn(ω) ≈ G_pn(ω) · Z_0(ω) / 2                                      (E2.2)
G_pn(ω) = Re[ Y_pn(ω) ] = ω² R_pn (per length) C_pn² /
          (1 + (ω R_pn C_pn)²)                                       (E2.3)
α_total(ω) = α_tl(ω) + α_pn(ω)                                      (E2.4)
```

Scaling at high freq (`ω R_pn C_pn « 1` regime, which is the relevant one
for this device — `R_pn C_pn ≈ 17 ps` so `ω·RC = 2π·25 GHz·17 ps ≈ 2.7`,
*not* « 1 ⇒ the small-`ωRC` approximation breaks above ~10 GHz; use the
full expression (E2.3) not the f² scaling).

Paper text says:
- "α_tl loss scales as √f"   (skin effect in metal: `R_tl ∝ √f`)
- "α_pn loss scales as f²"   (low-frequency limit of (E2.3))

These scalings are useful sanity checks, not the actual model used.

## E3 — EO S21 from RF α (continuously-velocity-matched limit)

Standard textbook result for a TWMZ when RF and optical group velocity are
matched (β_RF = β_opt-group → "walk-off" → 0):
```
EO_S21_voltage(f) = (1 - exp(-α(f) · L)) / (α(f) · L)               (E3.1)
                  → corresponds to RF voltage amplitude integrated along
                    the device with no walk-off.
EO_S21_power_dB(f) = 20 · log10 |EO_S21_voltage(f)|                 (E3.2)
```

3-dB EO bandwidth: the lowest `f` at which `EO_S21_power_dB(f) = -3`.

Identity (paper §III-B): under no-RF-reflection / no-cross-talk and perfect
velocity matching, 3-dB EO ≡ 6.4-dB RF (where RF here is the loaded-line
attenuation 20 log10 exp(-α·L) = (-20/ln10)·α·L). Solve `(20/ln10)·α·L = 6.4`
⇒ `α·L · 8.686 = 6.4` ⇒ `α·L = 0.737 Np`. At that `α·L`,
`(1 - e^-αL)/(αL) ≈ 0.681`, i.e. `20·log10(0.681) = -3.34 dB`. So the
identity holds within ~0.34 dB (which the paper rounds to "3-dB EO = 6.4-dB
RF").

## E4 — Periodic-phase-matching EO bandwidth (Fig. 4(b))

The device has `N` sections each of length `L/N`, separated by `N-1` optical
delay loops (`= N` for "N delay loops" as the paper counts, with one trailing
section). Each section accumulates an RF-optical walk-off that *resets* at
the next delay loop. Within section *k* the RF carrier accumulates an
attenuation that depends on the section position. The EO transfer function
is then the sum of N section responses, each weighted by its RF amplitude
arriving at that section:

```
EO_S21_N_sections(f) =
    (1/N) · Σ_{k=0..N-1} exp(-α(f)·k·L/N) ·
                          (1 - exp(-α(f)·L/N)) / (α(f)·L/N) ·       (E4.1)
                          sinc( (β_RF - β_opt-group) · L / (2N) )
```

When `(β_RF - β_opt-group)·L / (2N) → 0` (perfect per-section velocity match
in the `N → ∞` limit), the sinc factor → 1 and (E4.1) → (E3.1).

For finite `N` and the values quoted in the paper (n_eff,RF ≈ 6.5,
n_g,opt ≈ 3.8, λ_0 = 1550 nm, L = 3.5 mm) the sinc factor at `f = 24 GHz` and
`N = 10` evaluates to roughly 0.998 — i.e. within 0.02 dB of perfect match,
explaining the paper's "within 2% of continuously velocity matched"
statement.

## E5 — Soref–Bennett carrier-induced Δn / Δα (1550 nm)

Standard formula (Soref & Bennett, IEEE JQE 23, 1987; Reed & Knights 2008
update). At λ = 1550 nm:
```
Δn(N_e, N_h)  = -8.8e-22 · ΔN_e          -8.5e-18 · (ΔN_h)^0.8     (E5.1)
Δα(N_e, N_h) =  8.5e-18 · ΔN_e + 6.0e-18 · ΔN_h    [cm^-1]         (E5.2)
```

Units: ΔN_e, ΔN_h in cm⁻³; Δn dimensionless; Δα in cm⁻¹.

## E6 — Abrupt-junction depletion width

```
V_bi   = (k_B T / q) · ln( N_a · N_d / n_i^2 )                     (E6.1)
W(V)   = sqrt( 2 ε_s (V_bi - V_appl) / q · (N_a + N_d) / (N_a N_d) ) (E6.2)
W_p(V) = W(V) · N_d / (N_a + N_d)                                  (E6.3)
W_n(V) = W(V) · N_a / (N_a + N_d)                                  (E6.4)
```

`V_appl` is negative for reverse bias by convention; ε_s for Si at 300 K is
`11.7·ε_0`, `n_i = 1.0×10^10 /cm^3`.

## E7 — DC Vπ from depletion-width change

Single-arm π phase shift requires `Δφ = π`. With Δφ = (2π/λ) · Δn_eff,opt · L,
and `Δn_eff,opt = Γ · Δn_si` where `Γ` is the overlap of the optical mode
with the silicon depletion volume (per arm). The single-arm DC Vπ is the
voltage at which `(2π/λ) · Γ · ⟨Δn_si(V→0...V)⟩ · L = π`:
```
V_π,single,DC = λ / (2 · Γ · ⟨Δn_si⟩_{0→V_π} · L)                 (E7.1)
```

This requires `Γ` which is a mode-overlap integral → declared SOLVER-INPUT
(no-solver scope can't produce it). Paper does not state Γ explicitly.

> **CONDITIONAL output**: V_π is reproducible *given* a nominal Γ.

## E8 — Small-signal Vπ around a bias V₀

Small-signal Vπ at bias V₀:
```
V_π,small(V_0) = π · λ / (2 · L · Γ · ∂Δn_si/∂V |_{V_0})          (E8.1)
```

with the derivative `∂Δn_si/∂V` evaluated using (E5.1) and `∂N_e,h/∂V` from
the abrupt-junction depletion-width derivative (E6). Same caveat as E7
(needs Γ).

## E9 — VπL product

```
V_π · L_active = (paper) 5.5 V × 3 mm = 16.5 V·mm   (DC, full extinction) (E9.1)
                 (paper) 7.8 V × 3 mm = 23.4 V·mm   (small-signal -1↔0 V) (E9.2)
```

VπL is just the product of two paper-stated values, so reproducing it is a
**CONSISTENCY** check, not an INDEPENDENT one.

## E10 — Insertion-loss decomposition (Fig. 5 / §III-A)

The paper decomposes its 8.0 dB total IL as:
```
IL_total = IL_routing + IL_Y_junctions + IL_active + IL_G_tie_layout
8.0 dB   = 0.3 dB     + 0.9 dB         + 3.6 dB    + 3.2 dB             (E10.1)
```

A pure sum-check (4 numbers → 8.0). Paper-internal CONSISTENCY check.

## E11 — RF loss budget at 3-dB BW (§III-B claim)

Text: "near the 3-dB bandwidth R_tl loss is only 30% of the total RF loss"
(line 57). At 24 GHz (paper-claimed simulated 0V 3-dB BW), the total RF
loss is 6.4 dB. Therefore:
```
α_tl(24 GHz)  · L_dev   ≈ 0.30 × 6.4 dB = 1.92 dB                  (E11.1)
α_pn(24 GHz)  · L_dev   ≈ 0.70 × 6.4 dB = 4.48 dB                  (E11.2)
```

with `L_dev = 3.5 mm` (full device length, not just the 3-mm active).
Independent cross-check between reproduce.py's loss curves and this 30/70
split.

## E12 — Impedance check at 0V (slow-wave + pn loaded)

Headline claim: `Z_0 ≈ 50 Ω` for the slow-wave + pn-loaded line at low
frequency. With `Y_p(ω→0) → jω(C_tl + C_pn)`:
```
Z_0(ω→0) = sqrt( L_tl / (C_tl + C_pn) )                            (E12.1)
```

Paper-implied: `L_tl(slow-wave, low f) ≈ 1.25 nH/mm` (Fig. 2(b) red trace)
and `C_tl + C_pn ≈ 160 + 250 = 410 fF/mm` (Fig. 2(c) red trace + paper
text). Then `Z_0 = sqrt(1.25e-9 / 410e-15) = sqrt(3.05e6) ≈ 1750 Ω·m`... no
wait, units: `Z_0 = sqrt(L/C) = sqrt( H/m / F/m ) = sqrt(H/F) = sqrt(Ω²) =
Ω`. With L = 1.25e-9 H/mm = 1.25e-6 H/m and C = 410e-15 F/mm = 410e-12 F/m,
`Z_0 = sqrt(1.25e-6 / 410e-12) = sqrt(3049) ≈ 55 Ω`. ✓ Matches the 50 Ω
claim within tolerance.

Indirect INDEPENDENT cross-check: Fig. 2(d) loaded-slow-wave curve at low
freq should also be ≈ 50–55 Ω.

## E13 — Periodic-phase-matching design point (§II-C)

11 sections, 10 optical delay loops, total length `L = 3.5 mm`; G-tie
periodicity ≈ 300 µm; 12 G-tie regions.

> Numerical check: `12 G-ties × 300 µm = 3.6 mm` ≈ device length 3.5 mm;
> 11 sections × (3.5 mm / 11) = 318 µm per section — consistent with the
> 300-µm G-tie periodicity within the precision the paper states.

## E14 — RF S11 from termination mismatch

Reflection coefficient at the load with `Z_L = 50 Ω` and characteristic
impedance `Z_0(f)`:
```
Γ(f) = (Z_0(f) - Z_L) / (Z_0(f) + Z_L)                             (E14.1)
S11_input(f) = Γ(f) · exp(-2 γ(f) · L)    (if input is matched)    (E14.2)
```

With `Z_0(0V) ≈ 50–55 Ω` (E12), `|Γ| ≈ 0.05`, and `exp(-2·α·L)` ≈ -12 dB at
the 3-dB BW, giving S11 well below -18 dB at low f → matches paper claim
"S11 better than -18 dB within 3-dB bandwidth".

## E15 — RF index from RF velocity

Used to compare against paper "measured RF index 6.1 near 25 GHz at 0V"
(§III-B):
```
n_eff,RF(f) = β(f) · c / (2π f)                                    (E15.1)
```

Already defined in (E1.7).
