"""reproduction_ding2014.py — Marimo notebook for the Ding 2014 reproduction.

Run with:
    uv run marimo edit reproduction_ding2014.py

Imports from `reproduce.py` — does *not* re-implement physics. Tabs follow
the Step-10 plan: Summary / Verification / Validation / per-figure outputs /
Not-reproduced. The four solver-inputs are exposed as sidebar sliders that
drive only the reproduced panels; original PNGs stay fixed.
"""

import marimo

__generated_with = "0.10.0"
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

    return HERE, R, json, load_extracted, math, mo, np, png


@app.cell
def _(mo):
    mo.md(
        r"""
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
        """
    )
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
def _(C_tl_slider, Gamma_slider, L_tl_slider, R_tl_slider, mo):
    mo.md("### Solver-input sliders (drive *reproduced* panels only — originals are fixed)")
    return


@app.cell
def _(C_tl_slider, Gamma_slider, L_tl_slider, R_tl_slider, mo):
    mo.vstack([L_tl_slider, C_tl_slider, R_tl_slider, Gamma_slider])
    return


@app.cell
def _(C_tl_slider, L_tl_slider, R, R_tl_slider, mo, np):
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
    return Z0, bw, nRF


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
    return a_pn, a_tl, a_total, ax, fig, fs, plt


@app.cell
def _(mo, png):
    mo.md("### Original Fig. 4(a) (paper)")
    mo.image(str(png(13)))
    return


@app.cell
def _(mo):
    mo.md(
        r"""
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
        """
    )
    return


@app.cell
def _(load_extracted, mo, np, png, plt):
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
    return a0, a1, fig2, raw


if __name__ == "__main__":
    app.run()
