# Step 9b — Follow-up: items requiring undisclosed TCAD / process inputs

These are items where even given a solver, we'd still be missing
process / layout information that the paper does not disclose.

| missing input                                | what it would unlock                                                                             | nominal assumption made (paper has none) |
|---------------------------------------------|--------------------------------------------------------------------------------------------------|------------------------------------------|
| `N_a++` (p++ doping concentration)            | Accurate R_pn including the contact-side stripe; better RF loss vs `R_pn_contact_extra` term     | 1e20 /cm³                                  |
| `N_d++` (n++ doping concentration)            | Same                                                                                              | 1e20 /cm³                                  |
| Lateral dopant **roll-off profile**           | Real (not abrupt) Δn(V); fixes the abrupt-junction approximation in V_π,DC                       | abrupt model                                |
| Metal2 thickness / σ                          | Skin-effect-dominated R_tl(f) for both CPS and slow-wave (closed-form needs σ × thickness)        | Cu / Al with σ ≈ 3e7 S/m, t ≈ 2 µm typical  |
| Metal1 thickness / sheet R                    | G-tie ohmic contribution; secondary RF loss term                                                  | typical Metal1 thickness ≈ 0.3 µm           |
| Via1 / Via2 contact resistance                | Per-contact value; quoted as "5–10 kΩ·µm² depending on via sizes" (line 79) but specific via geometry not given | within the 5–10 kΩ·µm² range                |
| BOX thickness                                 | CPS substrate-mode coupling; correct ε_eff for SOI                                                | 3 µm typical for OpSIS process              |
| Substrate `tanδ` at 25 GHz                    | Substrate radiation/dielectric loss in slow-wave (small but not zero)                              | tanδ ≈ 0.005 for 750 Ω·cm Si                |
| Lateral electrode taper / curvature           | Fine-tunes capacitance per period in the lateral fingers; affects C_tl_SW prediction              | rectangular blocks (idealization)            |
| `n_g_opt` value with the exact ridge profile  | Walk-off and per-section phase matching efficiency                                                 | paper-stated 3.8                              |
| Mode-overlap factor Γ                        | All of V_π and the modulation efficiency                                                          | 0.40 (typical for these ridge geometries)   |

For every item above, `parameters.csv` already records a nominal value
with a stated range (where applicable). Those `solver-input`-flagged
parameters are surfaced as marimo sliders in `reproduction_ding2014.py`.
