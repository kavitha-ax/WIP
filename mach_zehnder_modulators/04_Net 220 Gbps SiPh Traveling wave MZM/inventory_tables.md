# Step 4 — Inventory Tables (index)

Three artifacts make up Step 4:

- **4a Figures** — table below.
- **4b Equations** — `reproduce/equations.md` (9 equations: DC physics, RF distributed line, EO transfer).
- **4c Parameters & variables** — `reproduce/params.yaml` (single source of truth consumed by `reproduce/*.py` and the marimo notebook).

`figure_inventory.md` (from Step 1) holds the *type/annotation* description per figure. This file's 4a table adds the *reproduction-axis* columns (output identifier, source, bucket, tolerance, downstream consumer).

---

## 4a — Figures table

Bucket: **A** = re-plot only; **B** = re-derive-or-simulate; **C** = unmodeled (→ `followup_unmodeled.md`, Step 9). Scope: device-only.

| Image | Figure | Type | Extracted CSV | Outputs claimed by this figure | Source | Bucket | Tolerance | Downstream consumer |
|---|---|---|---|---|---|---|---|---|
| img-1 | Fig. 1(a) | schematic | — | RF topology (50 Ω source, SPP arms, 35 Ω OCT) | explicit | A | n/a | embed in marimo + reference for Eqs. 4–6 |
| img-2 | Fig. 1(b) | schematic | — | Doping profile (P++/P+/P/N/N+/N++), M1/M2 stack | explicit | C | n/a | reference only; doping values not given |
| img-3 | Fig. 1(c) | schematic | — | Layout geometry; L_PS = 1.5 or 2.5 mm | explicit | A | n/a | provides L_PS = L_RF input |
| img-4 | Fig. 2 (top) C-band L | multi-trace dual-axis | `img-4_C-band_S21.csv` + `img-4_C-band_S11.csv` | BW_3dB_C_L = 46 GHz; S21 peak at ~12 GHz; S11 < -10 dB; S11 null at ~19 GHz | explicit + implicit-figure | B | 5 % (BW), 10 % (S11) | `device_rf.py` RLGC fit + EO S21 closed-form check |
| img-5 | Fig. 2 (bot) O-band L | multi-trace dual-axis | `img-5_O-band_S21.csv` + `img-5_O-band_S11.csv` | BW_3dB_O_L = 47 GHz; S21 peak ~12 GHz; S11 null ~17 GHz | explicit + implicit-figure | B | 5 % (BW), 10 % (S11) | same |
| img-6 | Fig. 3 (O-band) | multi-trace | `img-6_O-band_DC_TF.csv` | Vπ_O_L = 5.4 V; TF shape ≈ ½(1+cos Δφ); bias-dependent loss normalization | explicit | B | 5 % | `device_dc.py` Vπ extraction + Eq. 2 shape check |
| img-7 | Fig. 3 (C-band) | multi-trace | `img-7_C-band_DC_TF.csv` | Vπ_C_L = 7.6 V; same TF shape | explicit | B | 5 % | same |
| — | Table I | scalar table | (transcribed into `params.yaml/table_I`) | All 4 metrics × 3 devices = 12 scalars | explicit | B (for L variants) / C (S-variant BW) | 5 % | `verify.py` |

Total in-scope verifiable scalars: **12 from Table I** + **6 implicit figure-derived** (S11 < -10 dB × 2, S11 null × 2, S21 peak × 2) = **18 OUTPUT entries** in `params.yaml`.

### Not extracted (out of scope — Sec. III+)
img-8 through img-21 (Figs. 4–16): experimental setup, BER, NGMI, eye diagrams, electrical spectra. Quarantined to `legacy_outofscope_csvs/`. Audit verdict (Step 0) confirmed none are needed for Sec. II reproduction.

---

## Cross-references

- Equation numbers (1–9) and conventions: see `reproduce/equations.md`.
- Parameter names (e.g. `Vpi_O_L`, `Z_OCT`, `R_pul`): see `reproduce/params.yaml`.
- Extracted CSV schemas: `extracted/step2_notes.md`.
- Bucket-C items (deferred): see `reproduce/params.yaml/deferred_to_followup_unmodeled` and Step 9 (pending) `followup_unmodeled.md`.

---

## What this step proves

Three things are now pinned down:

1. **Every paper claim in scope has a parameter-table entry**, with the source (paper text vs figure vs derived vs fitted), the verification tolerance, and the bucket. Nothing is implicit.
2. **Every equation we use is written down once**, with its source citation, its inputs, and what it computes. `reproduce/*.py` will reference these by number (Eq. 1 .. Eq. 9).
3. **What's deferred is explicit** — the four solver-class gaps in `deferred_to_followup_unmodeled` will populate `followup_unmodeled.md` at Step 9. No "we'll figure it out later" hiding in the corners.
