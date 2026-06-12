"""reproduction_ding2014.py — Marimo notebook for the Ding 2014 reproduction.

Run with:
    uv run marimo edit reproduction_ding2014.py

Imports from `reproduce.py` — does *not* re-implement physics. Tabs follow
the Step-10 plan: Summary / Verification / Validation / per-figure outputs /
Not-reproduced. The four solver-inputs are exposed as sidebar sliders that
drive only the reproduced panels; original PNGs stay fixed.
"""

import marimo

__generated_with = "0.23.8"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import numpy as np
    import math
    from pathlib import Path
    import json
    import reproduce as R

    HERE = Path(__file__).parent
    STEM = ("01_High-Speed_Silicon_Modulator_With_Slow-Wave_Electrodes_"
            "and_Fully_Independent_Differential_Drive")

    def png(idx):
        return HERE / f"{STEM}_img-{idx}.png"

    def load_extracted(idx, new_format=True):
        suffix = "_data.json" if new_format else "_plot_data.json"
        p = HERE / f"{STEM}_img-{idx}{suffix}"
        if not p.exists():
            return None
        return json.loads(p.read_text())

    return R, load_extracted, mo, np, png


@app.cell
def _(mo):
    mo.md(r"""
    # Ding et al. 2014 — no-solver reproduction

    Paper: R. Ding *et al.*, "High-Speed Silicon Modulator With Slow-Wave
    Electrodes and Fully Independent Differential Drive," J. Lightwave
    Technol. **32**(12), 2240–2247, 15 June 2014.

    This notebook is the Step-10 presentation surface. All physics lives
    in `reproduce.py`; this file imports it and overlays.

    ### Scoreboard (from `verification_report.md`)

    | category                                | count |
    |-----------------------------------------|-------|
    | INDEPENDENT-PASS                         | 0     |
    | CONSISTENCY-PASS                         | 2     |
    | CONSISTENCY-FAIL (Step-6 CONDITIONAL)    | 3     |
    | INDEPENDENT-FAIL (Step-6 CONDITIONAL)    | 2     |
    | Step-6 FAIL (un-reproducible)            | 3     |

    ### Step-6 verdicts (one-line)

    | output                          | verdict       | reason                                                              |
    |--------------------------------|---------------|----------------------------------------------------------------------|
    | Z₀ slow-wave loaded             | CONDITIONAL    | gated on Fig-2 L_tl_SW, C_tl_SW                                       |
    | EO 3-dB BW (0 V, -1 V)          | CONDITIONAL    | gated on slow-wave TL params                                          |
    | RF 6.4-dB BW (0 V, -1 V)        | CONDITIONAL    | same                                                                  |
    | V_π (small-signal + DC)         | CONDITIONAL    | gated on Γ (mode-overlap factor)                                       |
    | n_eff,RF                        | CONDITIONAL    | derived from same Fig-2 params                                        |
    | RF S₁₁                          | CONDITIONAL    | from Z₀(f) + γ(f)                                                     |
    | IL_total                        | PASS (consistency) | exact sum of 4 paper-stated parts                                  |
    | Slow-wave L_tl advantage 2.5×   | CONDITIONAL    | closed-form CPS reference too crude on SOI                            |
    | Slow-wave C_tl excess 25%       | CONDITIONAL    | same                                                                  |
    | BW within 2% of continuous       | CONDITIONAL    | gated on α(f) from slow-wave solver-input                             |
    | ER 12.4 dB / 10 dB at 28/40 Gb/s | FAIL          | requires receiver / driver / scope model                              |
    | OSNR penalty 2 dB                | FAIL          | requires link-level BER vs OSNR                                       |
    | BER vs OSNR (Fig. 7(b))          | FAIL          | same                                                                  |

    See `paper_internal_inconsistencies.md` for the FAILs in C2/C3/C6.
    """)
    return


@app.cell
def _(R, mo):
    L_tl_slider = mo.ui.slider(start=1.0, stop=1.6, step=0.05,
                                value=float(R.SOLVER_INPUTS["L_tl_SW"]["nominal"].magnitude),
                                label="L_tl_SW (nH/mm) — slow-wave loaded L per length")
    C_tl_slider = mo.ui.slider(start=120, stop=200, step=5,
                                value=float(R.SOLVER_INPUTS["C_tl_SW"]["nominal"].magnitude),
                                label="C_tl_SW (fF/mm) — slow-wave loaded C per length")
    R_tl_slider = mo.ui.slider(start=6.0, stop=12.0, step=0.1,
                                value=float(R.SOLVER_INPUTS["R_tl_SW_20GHz"]["nominal"].magnitude),
                                label="R_tl_SW@20GHz (Ω/mm) — anchor, scales as √f")
    Gamma_slider = mo.ui.slider(start=0.10, stop=0.80, step=0.02,
                                 value=float(R.SOLVER_INPUTS["Gamma_overlap"]["nominal"].magnitude),
                                 label="Γ — optical-mode overlap with depletion volume")
    return C_tl_slider, Gamma_slider, L_tl_slider, R_tl_slider


@app.cell
def _(mo):
    mo.md("""
    ### Solver-input sliders (drive *reproduced* panels only — originals are fixed)
    """)
    return


@app.cell
def _(C_tl_slider, Gamma_slider, L_tl_slider, R_tl_slider, mo):
    mo.vstack([L_tl_slider, C_tl_slider, R_tl_slider, Gamma_slider])
    return


@app.cell
def _(C_tl_slider, L_tl_slider, R, R_tl_slider, mo):
    # Recompute headline outputs at current slider values
    Q = R.Q
    L_tl = Q(L_tl_slider.value, "nH/mm")
    C_tl = Q(C_tl_slider.value, "fF/mm")
    R_tl = Q(R_tl_slider.value, "ohm/mm")
    Z0 = R.output_Z0_lowf(L_tl_SW=L_tl, C_tl_SW=C_tl)
    nRF = R.output_nRF_simulated(L_tl_SW=L_tl, C_tl_SW=C_tl)
    bw = R.output_sim_RF_BW_0V(L_tl=L_tl, C_tl=C_tl, R_tl_20GHz=R_tl)
    mo.md(f"""
    ### Current reproduced values

    | output                         | code                       | paper      | within tol?    |
    |--------------------------------|----------------------------|------------|----------------|
    | Z₀ (slow-wave, loaded, low f)  | **{Z0.magnitude:.1f} Ω**   | 50 Ω       | {abs(Z0.magnitude - 50) <= 2.5} |
    | n_eff,RF (slow-wave, loaded)   | **{nRF:.2f}**              | 6.5        | {abs(nRF - 6.5) <= 0.33}        |
    | Sim RF 6.4-dB BW @ 0 V         | **{bw.magnitude:.1f} GHz** | 24 GHz     | {abs(bw.magnitude - 24) <= 1.2} |
    """)
    return


@app.cell
def _(R, mo, np):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 4))
    fs = np.linspace(0.5, 30, 80)
    a_total = []
    a_tl = []
    a_pn = []
    for f_GHz in fs:
        f = R.Q(f_GHz, "GHz")
        res = R.propagation_constant(
            f,
            R.SOLVER_INPUTS["L_tl_SW"]["nominal"],
            R.SOLVER_INPUTS["C_tl_SW"]["nominal"],
            R.pval("C_pn_0V"),
            R.pval("R_pn").to("ohm m"),
        )
        L_dev_cm = R.pval("device_length").to("cm").magnitude
        a_total.append(res["alpha_dB_per_m"].magnitude * 1e-2 / L_dev_cm * L_dev_cm)
        a_total[-1] = res["alpha_dB_per_m"].magnitude / 100.0      # dB/cm
        a_tl.append(R.alpha_tl_only(f, res["Z0"].magnitude) * (20.0 / np.log(10)) / 100.0)
        a_pn.append(R.alpha_pn_only(f, res["Z0"].magnitude, R.pval("C_pn_0V"), R.pval("R_pn").to("ohm m")) * (20.0 / np.log(10)) / 100.0)
    ax.plot(fs, a_tl, "k--", label="α_tl (closed-form skin-effect)")
    ax.plot(fs, a_pn, "k-o", label="α_pn (junction R-C)")
    ax.plot(fs, a_total, "k-", lw=2, label="α_total")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("RF loss (dB/cm)")
    ax.set_title("Fig. 4(a) reproduction (nominal solver-inputs)")
    ax.set_xlim(0, 30)
    ax.set_ylim(0, 30)
    ax.legend()
    ax.grid(True, alpha=0.3)
    mo.mpl.interactive(fig)
    return (plt,)


@app.cell
def _(mo, png):
    mo.md("### Original Fig. 4(a) (paper)")
    mo.image(str(png(13)))
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Not-reproduced (Step-6 FAIL)

    - **BER vs OSNR (Fig. 7(b), img-20)** — link-level. See
      `followup_solver.md` C.
    - **Eye diagrams at 28/40 Gb/s (Fig. 8, 9 — img-21..25)** — qualitative;
      the captioned ER values (12.4 dB and 10 dB) come from
      oscilloscope measurements, not from any analytical model.
    - **n_eff,RF measured at 0 V near 25 GHz = 6.1** — requires
      the loaded-line solver to predict; with our model + nominal
      solver-inputs we get ~6.8 (the *simulated* value), so the
      measured discrepancy is encoded as `R_pn_contact_extra`.
    """)
    return


@app.cell
def _(load_extracted, mo, plt, png):
    # Fig. 6(a) overlay: original on left, extracted points on right
    fig2, (a0, a1) = plt.subplots(1, 2, figsize=(11, 4))
    a0.set_title("Fig. 6(a) — original")
    a0.imshow(plt.imread(png(17)))
    a0.axis("off")

    raw = load_extracted(17, new_format=True)
    a1.set_title("Fig. 6(a) — extracted (best-effort, see sanity_gate_report.md)")
    if raw and raw.get("series_points"):
        for s in raw["series_points"]:
            xs = [p["x_value"] for p in s["points"]]
            ys = [p["y_value"] for p in s["points"]]
            a1.scatter(xs, ys, s=4, alpha=0.5, label=f"series {s['series_unique_id']}")
    a1.axhline(-3, ls="--", color="gray", lw=0.5)
    a1.axhline(-6.4, ls="--", color="gray", lw=0.5)
    a1.set_xlabel("Frequency (GHz)")
    a1.set_ylabel("S21 (dB)")
    a1.set_xlim(0, 50)
    a1.set_ylim(-15, 1)
    a1.legend(fontsize=7)
    a1.grid(True, alpha=0.3)
    mo.mpl.interactive(fig2)
    return


# ─────────────────────────────────────────────────────────────────────────────
# COVERAGE — how the digital twin covers the paper content
# (this notebook is flat, not tabbed — Coverage appears as a final section)
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _coverage_header(mo):
    mo.md(r"""
    ---

    ## Coverage — how the digital twin covers the paper

    Sourced from `reproducibility_gate.md`, `verification_report.md`,
    `paper_internal_inconsistencies.md`, and `followup_solver.md` — not invented
    here. Per-panel status of the 25 image panels (Figs. 1–9, img-1 … img-25)
    under the no-Maxwell-solver ground rule.
    """)
    return


@app.cell
def _coverage_table(mo):
    import pandas as _pd
    import matplotlib.pyplot as _plt

    # status ∈ {GOOD, PARTIAL, BLOCKED, NA}
    _panels = [
        ("img-1",  "Fig 1(a)", "CPS top-view schematic",        "NA",
         "Source of geometric inputs only."),
        ("img-2",  "Fig 1(b)", "Slow-wave TL top-view schematic","NA",
         "Source of g, s, d, w, p, D geometry."),
        ("img-3",  "Fig 1(c)", "Equivalent-circuit schematic",   "NA",
         "Defines the circuit topology used in reproduce.py."),
        ("img-4",  "Fig 1(d)", "Cross-section schematic",        "NA",
         "Source of layer thicknesses, doping, BOX, ridge dims."),
        ("img-5",  "Fig 2(a)", "R_tl(f) CPS vs slow-wave",       "PARTIAL",
         "CPS reproducible via Wheeler/Hammerstad; SW R_tl is solver-input."),
        ("img-6",  "Fig 2(b)", "L_tl(f) CPS vs slow-wave",       "PARTIAL",
         "SlowWave_L_advantage 2.5× → code 1.41× (INDEPENDENT-FAIL)."),
        ("img-7",  "Fig 2(c)", "C_tl(f) CPS vs slow-wave + C_pn","PARTIAL",
         "SlowWave_C_excess 1.25× → code 4.01× (INDEPENDENT-FAIL)."),
        ("img-8",  "Fig 2(d)", "Re(Z_0(f)) curves",              "PARTIAL",
         "Z_0_lowf 50 Ω → code 55 Ω (CONSISTENCY-FAIL, C2)."),
        ("img-9",  "Fig 2(e)", "n_eff,RF(f) curves",             "PARTIAL",
         "n_eff_RF_sim 6.5 → code 6.79 (CONSISTENCY-PASS at nominal)."),
        ("img-10", "Fig 2 leg.","Legend (not a plot)",            "NA",
         "Color/marker key shared by (a)–(e)."),
        ("img-11", "Fig 3(a)", "Probed device photo",            "NA",
         "Microscope photograph, no numeric target."),
        ("img-12", "Fig 3(b)", "Microphotograph + insets",       "NA",
         "Microscope photograph + labelled insets."),
        ("img-13", "Fig 4(a)", "α_tl + α_pn + total RF loss",    "PARTIAL",
         "Closed-form OK; Sim_RF_BW 24 → 16.8 GHz (CONSISTENCY-FAIL)."),
        ("img-14", "Fig 4(b)", "EO BW vs N_loops",               "PARTIAL",
         "BW within 2% of continuous: CONDITIONAL on α(f)."),
        ("img-15", "Fig 5(a)", "Optical spectra device vs GC",   "NA",
         "Grating-coupler envelope, not a modulator output."),
        ("img-16", "Fig 5(b)", "DC Vπ from notch shift",         "PARTIAL",
         "Vpi_DC_eacharm 5.5 V: CONDITIONAL on Γ overlap factor."),
        ("img-17", "Fig 6(a)", "EO + RF S21, 4 BW markers",      "PARTIAL",
         "EO/RF BWs 21.5/21/27/26 GHz: CONDITIONAL on slow-wave TL params."),
        ("img-18", "Fig 6(b)", "RF S11 vs f",                    "PARTIAL",
         "S11 < −18 dB in 3-dB BW: CONDITIONAL on Z_0(f), γ(f)."),
        ("img-19", "Fig 7(a)", "BER setup block diagram",        "NA",
         "Schematic. Prior plot extraction was spurious — ignored."),
        ("img-20", "Fig 7(b)", "BER vs OSNR",                    "BLOCKED",
         "Step-6 FAIL — link-level, needs receiver-noise model."),
        ("img-21", "Fig 8(a)", "LiNbO₃ eye @ 40 Gb/s",           "BLOCKED",
         "Eye-diagram BER < 1e-12 — qualitative + scope-measurement."),
        ("img-22", "Fig 8(b)", "Si TWMZ 4.8 Vpp eye @ 40 Gb/s",  "BLOCKED",
         "Same as 8(a)."),
        ("img-23", "Fig 8(c)", "Si TWMZ 1.6 Vpp eye @ 40 Gb/s",  "BLOCKED",
         "Same as 8(a)."),
        ("img-24", "Fig 9(a)", "28 Gb/s ER eye (12.4 dB)",       "BLOCKED",
         "ER_28Gbs FAIL — receiver/driver/scope model needed."),
        ("img-25", "Fig 9(b)", "40 Gb/s ER eye (10 dB)",         "BLOCKED",
         "ER_40Gbs FAIL — same."),
    ]
    _df_cov = _pd.DataFrame(_panels, columns=["img", "Panel", "Content",
                                              "Status", "Note"])
    _icon = {"GOOD": "🟢 reproduced", "PARTIAL": "🟡 partial",
             "BLOCKED": "🔴 blocked",  "NA": "⚪ n/a"}
    _df_show = _df_cov.copy()
    _df_show["Status"] = _df_show["Status"].map(_icon)

    _counts = _df_cov.Status.value_counts().reindex(
        ["GOOD", "PARTIAL", "BLOCKED", "NA"], fill_value=0,
    )
    _n_data = int(_counts.drop("NA").sum())

    _fig, _ax = _plt.subplots(figsize=(8, 2.2), layout="constrained")
    _colors = {"GOOD": "#2ca02c", "PARTIAL": "#f5a623",
               "BLOCKED": "#d62728", "NA": "#9e9e9e"}
    _labels = {"GOOD": f"reproduced ({_counts['GOOD']})",
               "PARTIAL": f"partial ({_counts['PARTIAL']})",
               "BLOCKED": f"blocked ({_counts['BLOCKED']})",
               "NA":      f"n/a ({_counts['NA']})"}
    _left = 0
    for _k in ["GOOD", "PARTIAL", "BLOCKED", "NA"]:
        _ax.barh([0], [_counts[_k]], left=_left, color=_colors[_k],
                 edgecolor="white", label=_labels[_k])
        if _counts[_k]:
            _ax.text(_left + _counts[_k] / 2, 0, str(_counts[_k]),
                     ha="center", va="center", color="white",
                     fontsize=10, fontweight="bold")
        _left += _counts[_k]
    _ax.set_yticks([])
    _ax.set_xlim(0, _left)
    _ax.set_xlabel("paper image panels")
    _ax.set_title("Digital-twin coverage — Ding 2014")
    _ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.5),
               ncol=4, fontsize=9, frameon=False)
    for _spine in ("top", "right", "left"):
        _ax.spines[_spine].set_visible(False)

    _banner = mo.md(f"""
    **Headline:** **{_counts['GOOD']} reproduced**, **{_counts['PARTIAL']} partial**,
    **{_counts['BLOCKED']} blocked** across **{_n_data} data panels**
    (plus {_counts['NA']} schematics/photos/legend).
    """)

    mo.vstack([_banner, mo.as_html(_fig),
               mo.md("### Per-panel coverage table"),
               mo.ui.table(_df_show, pagination=False)])
    return


@app.cell
def _coverage_good(mo):
    mo.md(r"""
    ### 🟢 The Good — what reproduces

    There are **zero INDEPENDENT-PASS rows** in `verification_report.md`. The
    items that count as "good" under the no-solver scope are *consistency*
    checks — arithmetic that reproduces a paper number given paper-stated
    inputs, not an independent verification of the design:

    - **`IL_total = 8.0 dB` (CONSISTENCY-PASS)** — exact sum of the four
      paper-stated components (routing 0.3 + Y-branch 0.9 + active 3.6 +
      G-tie 3.2) per Eq. 10. Tight, but it's just the input recomposed.
    - **`n_eff_RF_sim_SW_loaded ≈ 6.5` (CONSISTENCY-PASS at nominal sliders)**
      — code gives 6.79 from the Fig-2 spot values (1.25 nH/mm, 160 fF/mm,
      250 fF/mm). Residual +0.29 is within the 0.33 tolerance gate.
    - **Dimensional structure of every equation closes**: TL formulas
      `Z₀=√(L/(C_tl+C_pn))`, `β=ω√((L)(C_tl+C_pn))`, `n_eff,RF=c·β/ω`,
      `α_pn≈G·Z₀/2`, EO-BW via velocity-mismatch sinc² → all dimensionally
      sound and reduce to known limits.
    - **Fig 4(a) reproduction renders** with the closed-form α_tl(f) + α_pn(f)
      curves overlapping the original qualitatively, with the slider-driven
      values matching paper inputs.
    - **Closed-form CPS reference computes** (Wen 1969 K(k)/K'(k) + Wheeler
      inductance + conformal-mapping capacitance) — useful as a sanity floor
      even though it fails quantitative agreement with the slow-wave ratios.
    """)
    return


@app.cell
def _coverage_bad(mo):
    mo.md(r"""
    ### 🟡 The Bad — paper-internal inconsistencies and conditional reproductions

    The bulk of the device-design claims reproduce only *conditionally* — they
    require one of four solver-inputs (`L_tl_SW`, `C_tl_SW`, `R_tl_SW`, `Γ`)
    pinned at nominal. Plus three concrete inconsistencies recorded without
    silent massaging:

    - **C2 — Z₀ headline 50 Ω vs computed 55 Ω.** Using the Fig-2 spot values
      `L_tl=1.25 nH/mm`, `C_tl=160 fF/mm`, `C_pn=250 fF/mm` gives
      `Z₀=√(L/(C_tl+C_pn))=55.2 Ω`, ~10 % above the paper headline. Disposition
      (c) in `paper_internal_inconsistencies.md`. Propagates to every output
      that uses Z₀ downstream (α_tl, S11, sim BW).
    - **C3 — α_tl loss fraction 30 % vs computed 48 %.** Spot `R_tl≈10 Ω/mm`
      @ 20 GHz with `Z₀=50 Ω` gives α_tl·L = 3.06 dB out of 6.4 dB total at
      the 3-dB BW, i.e. 48 %. Paper says 30 %. Either the R_tl convention is
      different (loaded vs unloaded) or Z₀ is wrong (per C2), or both.
    - **Sim_RF_6p4dB_BW = 16.8 GHz vs paper 24 GHz.** Direct worst-case
      propagation of C2+C3 — the same α-at-the-3-dB-loss target but at a
      lower frequency. No code bug; nudging `R_tl_SW@20GHz` down to ~6 Ω/mm
      (slider) or scaling α_pn recovers ~24 GHz.
    - **SlowWave_L_advantage 2.5× → 1.41× (INDEPENDENT-FAIL)** and
      **SlowWave_C_excess 1.25× → 4.01× (INDEPENDENT-FAIL)** — closed-form
      CPS reference (Wen 1969 conformal mapping) is **too coarse on SOI**:
      it assumes infinite-thick uniform substrate, ignores BOX shielding,
      and can't represent the lateral electrodes at all. Outcome: the
      *slow-wave* numbers (Fig-2 red) are fine as solver-inputs; the
      *CPS reference* (Fig-2 blue) is what the closed form can't reach.
    - **`Vpi_smallsignal` huge vs paper 7.8 V.** Known disposition-(a) bug
      in the dN_e/dV implementation: an unintended `/W` division shrinks
      the result by ~1/W ≈ 3×10⁶. Fix is a one-line cleanup in `reproduce.py`,
      not yet applied — recorded as a known modeling bug.
    - **Measured `n_eff,RF` at 0 V near 25 GHz = 6.1** — code gives ~6.8 at
      nominal solver-inputs. The discrepancy is encoded as a parasitic
      `R_pn_contact_extra` rather than fitted away.
    - **Vπ sign convention drifts** between paper text and Fig. 3 captions.
      `extract_Vpi()` returns `|V_TF,max − V_TF,min|`, so the magnitude is
      convention-independent.
    """)
    return


@app.cell
def _coverage_blockers(mo):
    mo.md(r"""
    ### 🔴 The Blockers — what a Maxwell / mode / link solver would unlock

    From `followup_solver.md`. Three tiers (A: 3-D RF EM, B: optical mode
    solver, C: stays FAIL even with solvers).

    **A — 3-D RF EM (HFSS / openEMS / CST) on the slow-wave unit cell**
    (`p_SW = 14 µm`, periodic master/slave BCs). Unlocks the four solver-inputs
    that drive everything downstream:

    1. `R_tl_SW(f)` per-length resistance — Fig 2(a) red
    2. `L_tl_SW(f)` per-length inductance — Fig 2(b) red
    3. `C_tl_SW(f)` per-length capacitance — Fig 2(c) red
    4. The CPS-reference counterparts (Fig 2(a–c) blue) properly substrate-
       stratified (BOX shielding) — fixes the INDEPENDENT-FAIL ratios.

    Lifting (1)–(4) turns the following CONDITIONAL items into fully
    reproducible: `Z0_slowwave_loaded_lowf`, `Sim_RF_6p4dB_BW_0V`,
    `EO_3dB_BW_0V`, `EO_3dB_BW_neg1V`, `RF_6p4dB_BW_0V`, `RF_6p4dB_BW_neg1V`,
    `n_eff_RF_sim_SW_loaded`, `n_eff_RF_meas_SW_loaded_0V_25GHz`,
    `RF_S11_in_3dBBW`, `SlowWave_L_advantage`, `SlowWave_C_excess`,
    `BW_PeriodMatch_to_Continuous`.

    **B — Optical mode solver** (Lumerical MODE / FemSIM / Tidy3D ModeSolver)
    on the Fig 1(d) cross-section. Unlocks:

    - `Γ_overlap` — overlap of the TE mode |E|² with the depletion-volume
      slab as a function of V. Nominal 0.40, range [0.20, 0.60].
    - With Γ fixed: `Vpi_smallsignal` (= 7.8 V, after the dN/dV bug-fix) and
      `Vpi_DC_eacharm` (= 5.5 V).
    - `waveguide_loss` (= 12 dB/cm) from doping × Soref-Bennett Δα + free-
      carrier absorption in p+/n+.

    **C — Stays FAIL even with solvers** (link-/measurement-level items):

    - `OSNR_penalty_1p6Vpp` = 2 dB — receiver-noise model.
    - `ER_28Gbs` = 12.4 dB, `ER_40Gbs` = 10 dB — measurement system +
      driver bandwidth + scope-trigger model.
    - BER vs OSNR curves in Fig 7(b).
    - The five eye diagrams (Figs 8–9).

    **Bottom line.** Under the no-solver scope, this paper's headline device
    claims (Z₀ = 50 Ω, 24 GHz sim BW, 2.5× L advantage, 25 % C excess, 7.8 V
    Vπ) **are not independently verifiable**. They reproduce *self-
    consistently* from the paper's own Fig-2 spot values, but the small
    inconsistencies in those spot values (C2/C3) propagate into the headline
    BW prediction. A 3-D RF EM unit-cell simulation + a 2-D mode solver
    would close every CONDITIONAL row at once.
    """)
    return


if __name__ == "__main__":
    app.run()
