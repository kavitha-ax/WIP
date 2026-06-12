# Steps 5 + 6 — Input/Output Marking and Bucket Gate

Both steps are encoded in `reproduce/params.yaml` (fields `role` and `bucket`). This file is the audit + per-output decision register.

## Step 5 — INPUT / OUTPUT marking (audit)

`params.yaml` was scanned by a tagging-completeness check (`python -c "..."` after writing); result: **0 entries missing tags**. Tag distribution:

- **15 INPUT** — quantities required to drive the model:
  - Geometric: `L_PS_S`, `L_PS_L`
  - RF: `Z_0`, `Z_OCT`
  - Optical: `lambda_O`, `lambda_C`, `n_g_optical_O`, `n_g_optical_C` (= 3.9, user-specified)
  - Fitted from data: `R_pul`, `L_pul`, `G_pul`, `C_pul` (RLGC starting ranges), `delta_n_eff_*` (back-solved from Vπ)
- **14 OUTPUT** — paper claims being verified:
  - Table I scalars: Vπ × 3, BW × 3, total optical loss × 3
  - Implicit figure scalars: S11<-10 dB × 2 bands, S11 null × 2 bands, S21 peak × 1
- **3 DERIVED** — computed from other quantities, cross-checks:
  - `FOM_BW_over_Vpi_*` × 3 devices

Every OUTPUT entry has a tolerance value (no `null`s in OUTPUTs). Default 5 % from the spec; 10 % on the qualitatively-stated S11 visual targets (paper itself uses "<-10 dB" qualifier, so tight numeric tolerance would be silly).

## Step 6 — Bucket gate (A / B / C per OUTPUT)

Buckets: **A** = re-plot only (CSV → figure); **B** = re-derive-or-simulate (model produces the claim); **C** = unmodeled (needs a solver / TCAD / process input → `followup_unmodeled.md`).

### Bucket-B outputs (12 — to be verified by `reproduce/`)

| Output | Paper value | Source | Tolerance | Verifier (Step 7 module) | Quality flag from Step 3 |
|---|---|---|---|---|---|
| Vπ_O_L (-2 V) | 5.4 V | Table I | 5 % | `device_dc.extract_Vpi` | ✓ clean |
| Vπ_C_L (-2 V) | 7.6 V | Table I | 5 % | `device_dc.extract_Vpi` | ✓ clean |
| BW_3dB_O_L (-3 V) | 47 GHz | Table I | 5 % | `device_rf.BW_from_S21` (Savitzky-Golay smoothing) | ⚠ needs smoothing |
| BW_3dB_C_L (-3 V) | 46 GHz | Table I | 5 % | `device_rf.BW_from_S21` | ⚠ needs smoothing |
| FOM_O_L | 8.7 GHz/V | Table I | 5 % | derived; cross-check via 47/5.4 = 8.70 | n/a |
| FOM_C_L | 5.9 GHz/V | Table I | 5 % | derived; 46/7.6 = 6.05 (+2.5 % — flag rounding) | n/a |
| S21_peak_freq | ~12 GHz | text | 10 % | `device_rf.find_S21_peak` | usable |
| S11_null_freq_C_L (-3 V) | ~19 GHz | visual + img-4 | 10 % | `device_rf.find_S11_null` | ✓ matches paper |
| S11_null_freq_O_L | ~17 GHz | visual | 10 % | constraint, not extracted | ✗ use visual anchor only |
| S11_max_in_band_C_L | < -10 dB | text | 10 % | `device_rf.max_S11_in_band` | ✓ usable |
| S11_max_in_band_O_L | < -10 dB | text | 10 % | constraint | ✗ visual anchor only |

The "S-modulator BW > 50 GHz" and "FOM_O_S > 7.5 GHz/V" entries are bucket-C below — they are lower-bound only and the S-modulator S21 figure is not in the paper.

### Bucket-C outputs (deferred to `followup_unmodeled.md`, Step 9)

| Output | Why C | Listed input deficits |
|---|---|---|
| Vπ_O_S = 6.6 V | Table I scalar but S-modulator DC TF not shown in paper | needs measured TF figure or TCAD prediction |
| BW_3dB_O_S > 50 GHz | S-modulator S21 not shown | needs measured S21 figure or full RLGC + EO closed form |
| FOM_O_S > 7.5 GHz/V | Derived from the above two C outputs | same |
| total_optical_loss_* (× 3) | Paper attributes to layout error + GC + propagation; "actual physics" needs TCAD of free-carrier absorption + mode/waveguide loss + GC characterization | TCAD-junction; mode solver; GC measurement |

**Total: 12 bucket-B (verify), 5 bucket-C (defer), 17 OUTPUTs accounted for.**

Note: `params.yaml` lists 14 OUTPUT + 3 DERIVED = 17 entries — exactly matches.

## Output-by-output disposition for `verify.py`

```text
# Step 8 verification gate (pseudocode driven by params.yaml)
for output in params.yaml:
    if output.bucket == "A":
        run replot test; PASS iff replot CSV matches PNG (visual)
    elif output.bucket == "B":
        predicted = reproduce.<module>.<func>(...)
        rel_err = abs(predicted - output.value) / abs(output.value)
        verdict = "PASS" if rel_err <= output.tolerance else "FAIL"
        if quality_flag == "use visual anchor":
            verdict = "EXTRACTION-LIMITED"
    elif output.bucket == "C":
        verdict = "DEFERRED"
        append to followup_unmodeled.md
```

## Forward dependencies fully resolved

- Steps 7, 8, 9, 10 now have **complete inputs** from `params.yaml` + this register.
- No further user decisions needed before code-writing.
- All quality flags from Step 3 are accounted for.
