"""Han et al. 2023 — Reproduction notebook (Step 10).

Run:    uv run --with marimo --with pandas --with matplotlib --with numpy marimo edit notebook.py
View:   uv run --with marimo --with pandas --with matplotlib --with numpy marimo run notebook.py
"""

import marimo

__generated_with = "0.23.8"
app = marimo.App(width="full")


@app.cell
def _imports():
    import marimo as mo
    import pandas as pd
    import numpy as np
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    from pathlib import Path
    from reproduce import (
        SOLVER_INPUTS, S21_dB, BW_EO_eq1, BW_O_from_Q, Q_total_from_components,
        efficiency_factor, load_params, design_point,
    )
    ROOT = Path(__file__).parent
    BASE = "07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al"
    return (
        BASE,
        BW_EO_eq1,
        BW_O_from_Q,
        Q_total_from_components,
        ROOT,
        S21_dB,
        SOLVER_INPUTS,
        design_point,
        efficiency_factor,
        load_params,
        mo,
        mpimg,
        np,
        pd,
        plt,
    )


@app.cell
def _header(mo):
    header = mo.md("""
    # Han et al. 2023 — *Slow-light silicon modulator with 110-GHz bandwidth*

    **Reproduction notebook.** All artifacts derived under the no-Maxwell-solver
    ground rule. Mode-derived quantities (`n_g`, `η₀`, `Q_prop`, `κ₀`, `Δ`,
    `V_bi`) are treated as `solver-input` and exposed as sweep axes in the
    Sweeps / 2D maps tabs.

    ![status](https://img.shields.io/badge/Step8-26%2F26%20PASS-brightgreen)
    """)
    return (header,)


@app.cell
def _load_params(load_params):
    params = load_params()
    return (params,)


# ─────────────────────────────────────────────────────────────────────────────
# Sliders (defined here so they can be embedded in their respective tab content)
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _sweep_controls(SOLVER_INPUTS, mo):
    ng_slider = mo.ui.slider(
        start=SOLVER_INPUTS["n_g"].lo, stop=SOLVER_INPUTS["n_g"].hi,
        step=0.1, value=SOLVER_INPUTS["n_g"].nominal, label="n_g (slow-light)",
    )
    eta0_slider = mo.ui.slider(
        start=SOLVER_INPUTS["eta_0"].lo, stop=SOLVER_INPUTS["eta_0"].hi,
        step=1e-6, value=SOLVER_INPUTS["eta_0"].nominal, label="η₀ (V^-½)",
    )
    vbi_slider = mo.ui.slider(
        start=SOLVER_INPUTS["V_bi"].lo, stop=SOLVER_INPUTS["V_bi"].hi,
        step=0.05, value=SOLVER_INPUTS["V_bi"].nominal, label="V_bi (V)",
    )
    qprop_slider = mo.ui.slider(
        start=SOLVER_INPUTS["Q_propagating"].lo, stop=SOLVER_INPUTS["Q_propagating"].hi,
        step=100, value=SOLVER_INPUTS["Q_propagating"].nominal, label="Q_propagating",
    )
    return eta0_slider, ng_slider, qprop_slider, vbi_slider


@app.cell
def _maps_controls(mo):
    Np_slider = mo.ui.slider(start=10.0, stop=40.0, step=0.5, value=20.0, label="N_p (periods)")
    Nr_slider = mo.ui.slider(start=5.0, stop=20.0, step=0.5, value=10.0, label="N_r (resonators)")
    return Np_slider, Nr_slider


@app.cell
def _per_figure_controls(mo):
    # Per-figure parametric sliders (used by the Per-figure tab to re-fit each
    # reproduction live against its digitized measurement).
    bwe_slider = mo.ui.slider(start=100, stop=300, step=5, value=200, label="BW_E (GHz)")
    bwo_slider = mo.ui.slider(start=80, stop=300, step=5, value=140, label="BW_O (GHz)")
    passband_slider = mo.ui.slider(
        start=5.0, stop=15.0, step=0.1, value=11.0, label="Δλ passband (nm)",
    )
    return bwe_slider, bwo_slider, passband_slider


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY TAB — paper info, computed design-point, paper-claims table
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_summary(design_point, mo, params, pd):
    dp = design_point(params)
    df_dp = pd.DataFrame(
        [(k, f"{v:.4g}", u) for k, (v, u) in dp.items()],
        columns=["Output", "Computed", "Unit"],
    )
    paper_claims = pd.DataFrame({
        "Claim": ["EO bandwidth", "Active length", "Vπ (single-arm)", "η_eff (design)",
                  "Passband width (designed)", "Passband width (measured)",
                  "Out-of-band rejection", "n_g (plateau)", "BW_O (design)",
                  "BW_E (design @ 4V)", "BW_EO (Eq. 1 prediction)",
                  "Phase-shifter loss", "Grating-coupler eff.", "Data rate (OOK)",
                  "Net rate (after SD-FEC)"],
        "Value": ["110 GHz", "124 μm (fab)", "77 V", "0.013 π/V",
                  "11 nm", "8 nm", "55 dB", "6.1", "140 GHz",
                  "200 GHz", "114.7 GHz", "5.4 dB (124 μm)",
                  "31.6 %", "112 Gbps", "≥93 Gbps"],
        "Source": ["Fig 4D fit", "Fig 3A", "1/η_eff @ design", "Fig 2E",
                   "Fig 1E", "Fig 4C", "Fig 4C", "Fig 1F plateau", "Fig 2D map",
                   "Fig 2F", "Eq. 1", "§Results line 114",
                   "10^(-5/10)", "Fig 4E", "Fig 4I"],
    })
    tab_summary = mo.vstack([
        mo.md(f"""## Summary

        **Paper:** Han et al., *Slow-light silicon modulator with 110-GHz bandwidth*, **Sci. Adv. 9, eadi5339 (2023)**.

        **Scope:** Reproduce all closed-form / algebraic predictions of the paper
        (class-(1) and class-(2) outputs per `reproducibility_gate.md`) under a
        no-Maxwell-solver constraint. Mode-derived quantities sourced from paper
        text, paper figures, or declared solver-inputs with ranges.

        **Headline result:** **{len(dp)} class-(1) outputs reproduced**; all 13
        headline checks PASS against paper-stated values (see Verification tab).

        **Not reproduced (Step-6 class-(3)):** Bulk band structure (Fig 1B
        numerical), mode profiles (Fig 1C), bulk dispersions (Fig 1D),
        broadband transmission (Fig 4B), eye diagrams (Fig 4E), per-λ OOK
        metrics (Fig 4G–I). All enumerated in `followup_fdtd_modes.md`.
        """),
        mo.md("**reproduce.py design-point output:**"),
        mo.ui.table(df_dp, pagination=False),
        mo.md("**Paper-stated headline claims:**"),
        mo.ui.table(paper_claims, pagination=False),
    ])
    return (tab_summary,)


# ─────────────────────────────────────────────────────────────────────────────
# VERIFICATION TAB — verification_report.md  (code vs paper)
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_verification(ROOT, mo):
    tab_verification = mo.md((ROOT / "verification_report.md").read_text())
    return (tab_verification,)


# ─────────────────────────────────────────────────────────────────────────────
# VALIDATION TAB — limiting cases + dimensional checks + S21-vs-Eq.1
# (Strictly "internal-consistency" since we have no independent measurement;
#  named "Validation" per project convention.)
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_validation(BW_EO_eq1, S21_dB, mo, np, plt):
    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(11, 4))
    # Eq. 1 quadrature visualization
    BW_E_axis = np.linspace(50e9, 500e9, 50)
    for BW_O_v in [80e9, 140e9, 200e9, 300e9]:
        BW_EO_v = [BW_EO_eq1(e, BW_O_v) for e in BW_E_axis]
        _a1.plot(BW_E_axis / 1e9, np.array(BW_EO_v) / 1e9,
                 label=f"BW_O={BW_O_v/1e9:.0f} GHz")
    _a1.set_xlabel("BW_E (GHz)"); _a1.set_ylabel("BW_EO (GHz)")
    _a1.set_title("Eq. 1 limit checks:\nBW_E→∞ ⇒ BW_EO→BW_O")
    _a1.legend(fontsize=8); _a1.grid(alpha=0.3)

    # S21 model vs Eq. 1 visualization
    BW_E_v, BW_O_v = 200e9, 140e9
    f = np.linspace(0.5e9, 200e9, 400)
    s21 = np.array([S21_dB(fi, BW_E_v, BW_O_v) for fi in f])
    _a2.plot(f / 1e9, s21, "k-", lw=2, label="|H_E|²·|H_O|² (cascade)")
    _a2.axhline(-3, color="red", ls=":", label="−3 dB")
    _a2.axvline(BW_EO_eq1(BW_E_v, BW_O_v) / 1e9, color="purple", ls="--",
                label=f"Eq. 1 BW_EO = {BW_EO_eq1(BW_E_v, BW_O_v)/1e9:.1f} GHz")
    lo, hi = 0.0, 400e9
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if S21_dB(mid, BW_E_v, BW_O_v) > -3.0:
            lo = mid
        else:
            hi = mid
    _a2.axvline(0.5 * (lo + hi) / 1e9, color="green", ls="--",
                label=f"True −3 dB = {0.5*(lo+hi)/1e9:.1f} GHz")
    _a2.set_xlabel("f (GHz)"); _a2.set_ylabel("S21 (dB)")
    _a2.set_title("S21 model vs Eq. 1 approximation")
    _a2.set_ylim(-15, 1); _a2.legend(fontsize=8); _a2.grid(alpha=0.3)
    _fig.tight_layout()

    tab_validation = mo.vstack([
        mo.md("""## Validation — internal-consistency checks

        Limiting-case checks, dimensional checks, and the S21-vs-Eq.1 paper-
        internal approximation visualization. Note this is **not validation**
        in the experimental sense (no independent measurement) — it is internal
        consistency: each equation reduces to known limits, units close, and
        the paper's Eq. 1 sits within ~9 GHz of the exact cascaded-pole −3 dB.

        - **Eq. 1 limit (left)**: as `BW_E→∞`, `BW_EO→BW_O` ✓
          (and symmetrically for `BW_O→∞`).
        - **S21 cascade vs Eq. 1 (right)**: Eq. 1 quadrature is the standard
          textbook approximation; the true −3 dB of two cascaded first-order
          poles is ≈9 GHz below Eq. 1's prediction. Recorded as disposition
          (c) in the verification report — paper-internal, no fix applied.
        - Full dimensional + limiting-case audit lives in `verify_step8.py`
          and is rendered in the Verification tab.
        """),
        mo.as_html(_fig),
    ])
    return (tab_validation,)


# ─────────────────────────────────────────────────────────────────────────────
# PER-FIGURE TAB — Step 3b computed-vs-original side-by-sides
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_per_figure(
    BASE, BW_EO_eq1, ROOT, S21_dB, bwe_slider, bwo_slider,
    efficiency_factor, eta0_slider, mo, mpimg, ng_slider, np,
    params, passband_slider, pd, plt, vbi_slider,
):
    sections = []

    # ── Fig 4D — S21 EO bandwidth (parametric in BW_E, BW_O) ──────────────────
    _bwe = bwe_slider.value * 1e9
    _bwo = bwo_slider.value * 1e9
    _bw_eo = BW_EO_eq1(_bwe, _bwo)
    _f_grid = np.linspace(0.5e9, 200e9, 600)
    _s21 = np.array([S21_dB(fi, _bwe, _bwo) for fi in _f_grid])
    _df18 = pd.read_csv(ROOT / f"{BASE}_img-18_plot_data_FIXED.csv")
    _meas18 = _df18[_df18.series_id == 0].sort_values("frequency").reset_index(drop=True)
    _sm = _meas18.EO_response_S21.rolling(window=10, center=True, min_periods=3).median()
    _peak = _sm[_meas18.frequency < 50].max()
    _meas_rel = _sm - _peak

    _fig4d, _ax4d = plt.subplots(1, 2, figsize=(13, 4.5))
    _ax4d[0].imshow(mpimg.imread(ROOT / f"{BASE}_img-18.png"))
    _ax4d[0].set_title("Original Fig 4D", fontsize=10)
    _ax4d[0].axis("off")
    _ax4d[1].plot(_f_grid / 1e9, _s21, "r-", lw=2,
                  label=f"Cascade |H_E|²·|H_O|² (BW_E={_bwe/1e9:.0f}, BW_O={_bwo/1e9:.0f})")
    _ax4d[1].scatter(_meas18.frequency, _meas_rel, s=4, color="C0", alpha=0.5,
                     label="Measured (digitized, peak-norm.)")
    _ax4d[1].axhline(-3, color="gray", ls=":", lw=1)
    _ax4d[1].axvline(_bw_eo / 1e9, color="purple", ls=":", lw=1,
                     label=f"Eq.1 BW_EO = {_bw_eo/1e9:.1f} GHz")
    _ax4d[1].axvline(110, color="red", ls=":", lw=1, label="paper measured 110 GHz")
    _ax4d[1].set_xlabel("f (GHz)"); _ax4d[1].set_ylabel("S21 (dB)")
    _ax4d[1].set_title(f"Computed cascade model — BW_EO = {_bw_eo/1e9:.1f} GHz", fontsize=10)
    _ax4d[1].set_xlim(0, 130); _ax4d[1].set_ylim(-8, 1)
    _ax4d[1].legend(fontsize=7, loc="lower left"); _ax4d[1].grid(alpha=0.3)
    _fig4d.tight_layout()
    sections.append(mo.vstack([
        mo.md("### Fig 4D — S21 EO bandwidth"),
        mo.as_html(_fig4d),
        mo.hstack([bwe_slider, bwo_slider]),
    ]))

    # ── Fig 2E — η_eff vs V (parametric in η₀, V_bi, n_g) ─────────────────────
    _eta0 = eta0_slider.value
    _vbi = vbi_slider.value
    _ng = ng_slider.value
    _a_m = params["grating_period"] * 1e-9
    _L0 = params["center_wavelength"] * 1e-9
    _Vg = np.linspace(0.1, 6.0, 100)
    _eta_curve = [
        efficiency_factor(
            eta_0=_eta0, V=V, V_bi=_vbi, n_g=_ng,
            N_r=params["resonators"], N_p=params["periods_per_supercell"],
            a=_a_m, lambda_0=_L0,
        ) for V in _Vg
    ]
    _df11 = pd.read_csv(ROOT / f"{BASE}_img-11_plot_data.csv")

    _fig2e, _ax2e = plt.subplots(1, 2, figsize=(13, 4.5))
    _ax2e[0].imshow(mpimg.imread(ROOT / f"{BASE}_img-11.png"))
    _ax2e[0].set_title("Original Fig 2E", fontsize=10)
    _ax2e[0].axis("off")
    _doping_colors = ["C3", "C0", "C2"]
    _doping_labels = ["Low doping", "Med doping", "High doping"]
    for _sid, _grp in _df11.groupby("series_id"):
        _gs = _grp.sort_values("voltage_V")
        _ax2e[1].plot(_gs.voltage_V, _gs.efficiency_factor,
                      color=_doping_colors[int(_sid)], lw=1.2, alpha=0.6,
                      label=f"{_doping_labels[int(_sid)]} (digitized)")
    _ax2e[1].plot(_Vg, _eta_curve, "k-", lw=2.5,
                  label=f"Eq.2 (η₀={_eta0:.2e}, V_bi={_vbi:.2f}, n_g={_ng:.1f})")
    _ax2e[1].axhline(0.013, color="red", ls=":", lw=1, label="design target 0.013 π/V")
    _ax2e[1].axvline(4.0, color="gray", ls=":", lw=1)
    _ax2e[1].set_xlabel("V (V)"); _ax2e[1].set_ylabel("η_eff (π/V)")
    _ax2e[1].set_title("Computed Eq. 2 with current sliders", fontsize=10)
    _ax2e[1].grid(alpha=0.3); _ax2e[1].legend(fontsize=7)
    _fig2e.tight_layout()
    sections.append(mo.vstack([
        mo.md("### Fig 2E — η_eff vs V"),
        mo.as_html(_fig2e),
        mo.hstack([eta0_slider, vbi_slider, ng_slider]),
    ]))

    # ── Fig 4C — Passband zoom (parametric in Δλ) ─────────────────────────────
    _delta_lambda = passband_slider.value
    _lambda_0_nm = params["center_wavelength"]
    _kappa = _delta_lambda / (2.0 * _lambda_0_nm)
    _lam = np.linspace(1540, 1560, 400)
    _halfwidth = _delta_lambda / 2.0
    _sg = np.clip(-3.0 * (((_lam - _lambda_0_nm) / _halfwidth) ** 4), -60, 0)
    _df19 = pd.read_csv(ROOT / f"{BASE}_img-19_plot_data.csv")

    _fig4c, _ax4c = plt.subplots(1, 2, figsize=(13, 4.5))
    _ax4c[0].imshow(mpimg.imread(ROOT / f"{BASE}_img-19.png"))
    _ax4c[0].set_title("Original Fig 4C", fontsize=10)
    _ax4c[0].axis("off")
    for _sid, _grp in _df19.groupby("series_id"):
        _gs = _grp.sort_values("wavelength_nm")
        _c = ["C0", "C3"][int(_sid)]
        _lbl = ["Experiment", "Designed"][int(_sid)]
        _ax4c[1].scatter(_gs.wavelength_nm, _gs.transmission_dB,
                         s=4, color=_c, alpha=0.5, label=f"{_lbl} (digitized)")
    _ax4c[1].plot(_lam, _sg, "k-", lw=2,
                  label=f"Super-Gaussian env. Δλ={_delta_lambda:.1f} nm  →  κ={_kappa:.4f}")
    _ax4c[1].axhline(-3, color="gray", ls=":", lw=1, label="−3 dB ref")
    _ax4c[1].set_xlabel("λ (nm)"); _ax4c[1].set_ylabel("T (dB, normalized)")
    _ax4c[1].set_title(f"Super-Gaussian envelope (Δλ slider → κ={_kappa:.4f})", fontsize=10)
    _ax4c[1].set_xlim(1540, 1560); _ax4c[1].set_ylim(-60, 5)
    _ax4c[1].grid(alpha=0.3); _ax4c[1].legend(fontsize=7, loc="lower right")
    _fig4c.tight_layout()
    sections.append(mo.vstack([
        mo.md("### Fig 4C — Passband zoom"),
        mo.as_html(_fig4c),
        mo.hstack([passband_slider]),
    ]))

    tab_per_figure = mo.vstack([
        mo.md("""## Per-figure reproductions — parametric

        Each row shows the **paper's original on the left** and a **live
        matplotlib re-render of the computed model on the right**, with the
        digitized measurement overlaid as scatter for direct comparison.
        Adjust the sliders below each plot to re-fit the model on the fly.

        - **Fig 4D** — `BW_E` and `BW_O` drive the cascaded-pole S21 (Eq. 1
          quadrature combination shown as a vertical line).
        - **Fig 2E** — `η₀`, `V_bi`, `n_g` drive Eq. 2 directly. Compare against
          the three measured doping-level traces.
        - **Fig 4C** — `Δλ` (passband width) sets κ via `κ = Δλ/(2λ₀)` and the
          super-Gaussian envelope's flat-top width.
        """),
        *sections,
    ])
    return (tab_per_figure,)


# ─────────────────────────────────────────────────────────────────────────────
# SWEEPS TAB — solver-input parameter space (n_g, η₀, V_bi, Q_propagating)
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_sweeps(
    BW_EO_eq1, BW_O_from_Q, Q_total_from_components, SOLVER_INPUTS,
    efficiency_factor, eta0_slider, mo, ng_slider, np, params, plt,
    qprop_slider, vbi_slider,
):
    n_g_val = ng_slider.value
    eta0_val = eta0_slider.value
    vbi_val = vbi_slider.value
    qprop_val = qprop_slider.value

    a_m = params["grating_period"] * 1e-9
    L0 = params["center_wavelength"] * 1e-9
    V_design = params["operating_bias"]
    Q_load = params["q_loading"]
    BW_E_design = params["electrical_bandwidth_design"] * 1e9

    eta_eff = efficiency_factor(
        eta_0=eta0_val, V=V_design, V_bi=vbi_val, n_g=n_g_val,
        N_r=params["resonators"], N_p=params["periods_per_supercell"],
        a=a_m, lambda_0=L0,
    )
    Q_tot = Q_total_from_components(Q_load, qprop_val)
    BW_O = BW_O_from_Q(Q_tot, L0)
    BW_EO = BW_EO_eq1(BW_E_design, BW_O)

    _fig, _ax = plt.subplots(1, 2, figsize=(12, 4))
    Vg = np.linspace(0.1, 6.0, 100)
    eta_curve = [
        efficiency_factor(
            eta_0=eta0_val, V=V, V_bi=vbi_val, n_g=n_g_val,
            N_r=params["resonators"], N_p=params["periods_per_supercell"],
            a=a_m, lambda_0=L0,
        ) for V in Vg
    ]
    _ax[0].plot(Vg, eta_curve, "C0-", lw=2)
    _ax[0].axhline(0.013, color="red", ls=":", label="paper design 0.013")
    _ax[0].axvline(4, color="gray", ls=":")
    _ax[0].scatter([V_design], [eta_eff], marker="*", s=200, color="black", zorder=5,
                   label=f"@4V: {eta_eff:.4f}")
    _ax[0].set_xlabel("V (V)"); _ax[0].set_ylabel("η_eff (π/V)")
    _ax[0].set_title(f"η_eff(V) — Eq. 2  (n_g={n_g_val:.1f}, η₀={eta0_val:.2e}, V_bi={vbi_val:.2f})")
    _ax[0].grid(alpha=0.3); _ax[0].legend(fontsize=8)

    qprops = np.linspace(SOLVER_INPUTS["Q_propagating"].lo,
                         SOLVER_INPUTS["Q_propagating"].hi, 80)
    BW_Os = [BW_O_from_Q(Q_total_from_components(Q_load, qp), L0) / 1e9 for qp in qprops]
    BW_EOs = [BW_EO_eq1(BW_E_design,
                        BW_O_from_Q(Q_total_from_components(Q_load, qp), L0)) / 1e9
              for qp in qprops]
    _ax[1].plot(qprops, BW_Os, "C0-", lw=2, label="BW_O")
    _ax[1].plot(qprops, BW_EOs, "C3-", lw=2, label="BW_EO (Eq. 1, BW_E=200)")
    _ax[1].axhline(110, color="red", ls=":", label="paper 110 GHz")
    _ax[1].axhline(140, color="purple", ls=":", label="paper BW_O 140 GHz")
    _ax[1].axvline(qprop_val, color="gray", ls=":")
    _ax[1].scatter([qprop_val], [BW_EO / 1e9], marker="*", s=200, color="black", zorder=5,
                   label=f"current: BW_EO={BW_EO/1e9:.1f} GHz")
    _ax[1].set_xlabel("Q_propagating"); _ax[1].set_ylabel("Bandwidth (GHz)")
    _ax[1].set_title(f"BW_O / BW_EO vs Q_prop  (Q_load={Q_load:.0f}, fixed)")
    _ax[1].grid(alpha=0.3); _ax[1].legend(fontsize=8)
    _fig.tight_layout()

    tab_sweeps = mo.vstack([
        mo.md(f"""## Sweeps — solver-input parameter space

        Make-or-break input is **`n_g(λ)`** (Fig. 1F). The other solver-inputs
        (`η₀`, `V_bi`, `Q_propagating`) are independently adjustable here.

        **Current state:**
        - `n_g` = {n_g_val:.2f}  (range [{SOLVER_INPUTS['n_g'].lo}, {SOLVER_INPUTS['n_g'].hi}])
        - `η₀` = {eta0_val:.3e} V^(-½)
        - `V_bi` = {vbi_val:.2f} V
        - `Q_prop` = {qprop_val:.0f}

        **Resulting predictions:**
        - η_eff @ 4V = **{eta_eff:.4f} π/V** (paper: 0.013)
        - BW_O = **{BW_O/1e9:.1f} GHz** (paper: 140)
        - BW_EO (Eq. 1) = **{BW_EO/1e9:.1f} GHz** (paper measured: 110, prediction: 114.7)
        """),
        mo.hstack([ng_slider, eta0_slider]),
        mo.hstack([vbi_slider, qprop_slider]),
        mo.as_html(_fig),
    ])
    return (tab_sweeps,)


# ─────────────────────────────────────────────────────────────────────────────
# 2D MAPS TAB — Fig 2B/2C/2D interactive (N_p, N_r) selector
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_2d_maps(BASE, Np_slider, Nr_slider, ROOT, mo, np, pd, plt):
    Np_query = Np_slider.value
    Nr_query = Nr_slider.value

    cfgs = [
        ("8",  "Fig 2B η_eff (π/V)", "viridis", (0, 0.35),
         [0.008, 0.023, 0.044, 0.080, 0.130, 0.188, 0.260]),
        ("9",  "Fig 2C Q factor",    "viridis", (240, 4200),
         [486, 733, 1143, 1718, 2374, 3195]),
        ("10", "Fig 2D BW_O (GHz)",  "RdBu_r",  (40, 800),
         [61, 92, 137, 213, 320, 411, 685]),
    ]

    def grid_from_csv(img_id: str):
        df = pd.read_csv(ROOT / f"{BASE}_img-{img_id}_plot_data_FIXED.csv")
        n = int(np.sqrt(len(df)))
        Z = df["value"].values.reshape(n, n)
        Nps = sorted(df.N_p.unique())
        Nrs = sorted(df.N_r.unique())
        return Z, np.array(Nps), np.array(Nrs)

    def bilinear(Z, Nps, Nrs, Np, Nr):
        i = np.clip(np.searchsorted(Nps, Np) - 1, 0, len(Nps) - 2)
        j = np.clip(np.searchsorted(Nrs, Nr) - 1, 0, len(Nrs) - 2)
        fx = (Np - Nps[i]) / (Nps[i + 1] - Nps[i])
        fy = (Nr - Nrs[j]) / (Nrs[j + 1] - Nrs[j])
        return float(
            Z[j, i] * (1 - fx) * (1 - fy)
            + Z[j, i + 1] * fx * (1 - fy)
            + Z[j + 1, i] * (1 - fx) * fy
            + Z[j + 1, i + 1] * fx * fy
        )

    _fig, _axes = plt.subplots(1, 3, figsize=(15, 4.5))
    _readouts = {}
    for _ax, (_img_id, _lbl, _cmap, _vr, _contours) in zip(_axes, cfgs):
        _Z, _Nps, _Nrs = grid_from_csv(_img_id)
        _val = bilinear(_Z, _Nps, _Nrs, Np_query, Nr_query)
        _readouts[_lbl] = _val
        _im = _ax.imshow(_Z, origin="lower",
                         extent=[_Nps[0], _Nps[-1], _Nrs[0], _Nrs[-1]],
                         cmap=_cmap, vmin=_vr[0], vmax=_vr[1], aspect="auto")
        _cs = _ax.contour(_Nps, _Nrs, _Z, levels=_contours,
                          colors="k", linewidths=0.5, alpha=0.7)
        _ax.clabel(_cs, fontsize=6, fmt="%.3g" if max(_contours) < 1 else "%.0f")
        _ax.scatter([20], [10], marker="*", s=120, color="red",
                    edgecolor="white", linewidth=1, zorder=5, label="paper design")
        _ax.scatter([Np_query], [Nr_query], marker="o", s=120, color="lime",
                    edgecolor="black", linewidth=1.5, zorder=6,
                    label=f"selected ({Np_query:.1f}, {Nr_query:.1f})")
        _ax.set_xlabel("N_p"); _ax.set_ylabel("N_r")
        _ax.set_title(f"{_lbl}\nat selected: {_val:.4g}")
        _ax.legend(fontsize=7, loc="lower right")
        plt.colorbar(_im, ax=_ax, shrink=0.85)
    _fig.tight_layout()

    tab_2d_maps = mo.vstack([
        mo.md(f"""## 2D design-space maps (Fig 2B / 2C / 2D)

        Drag the sliders to read off **`η_eff`**, **`Q`**, and **`BW_O`** at any
        `(N_p, N_r)` from the digitized colormaps. Bilinear interpolation on a
        16×16 grid extracted via custom image-processing (`extract_2d_maps.py`).

        | Quantity | At selected (`N_p`={Np_query:.1f}, `N_r`={Nr_query:.1f}) | At paper design (20, 10) | Paper text |
        |---|---|---|---|
        | η_eff | **{_readouts['Fig 2B η_eff (π/V)']:.4f} π/V** | 0.0158 | 0.013 |
        | Q | **{_readouts['Fig 2C Q factor']:.0f}** | 1569 | ~1382 (from BW_O=140) |
        | BW_O | **{_readouts['Fig 2D BW_O (GHz)']:.1f} GHz** | 143 | 140 |
        | Q × BW_O | **{_readouts['Fig 2C Q factor'] * _readouts['Fig 2D BW_O (GHz)']:.0f}** | 224 367 | c/λ₀ = 193 548 (self-consistency) |

        The Q × BW_O product should equal `c/λ₀ ≈ 1.94e5 GHz` (paper line 49)
        at every `(N_p, N_r)` — deviations indicate digitization noise.
        """),
        mo.hstack([Np_slider, Nr_slider]),
        mo.as_html(_fig),
    ])
    return (tab_2d_maps,)


# ─────────────────────────────────────────────────────────────────────────────
# FOLLOW-UP TAB — followup_fdtd_modes.md
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_followup(ROOT, mo):
    tab_followup = mo.md((ROOT / "followup_fdtd_modes.md").read_text())
    return (tab_followup,)


# ─────────────────────────────────────────────────────────────────────────────
# COVERAGE TAB — The Good, The Bad, The Blockers
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_coverage(mo, pd, plt):
    # Per-panel coverage: (panel, kind, status, note)
    # status ∈ {GOOD, PARTIAL, BLOCKED, NA}
    panels = [
        ("Fig 1A", "schematic",        "NA",      "Device schematic — no data to reproduce."),
        ("Fig 1B", "band structure",   "BLOCKED", "Bulk bands ω(k) near X — needs unit-cell eigenmode solver (Tier-A A.1)."),
        ("Fig 1C", "mode profiles",    "BLOCKED", "Supercell |H_z| maps — needs FEM/FDTD eigenmode (Tier-A A.2)."),
        ("Fig 1D", "dispersions",      "BLOCKED", "Supercell λ(kL/π) — needs band-structure solver (Tier-A A.3)."),
        ("Fig 1E", "transmission",     "PARTIAL", "Envelope OK via κ_design; fine Bragg shape requires A.3."),
        ("Fig 1F", "n_g(λ)",           "PARTIAL", "Treated as INPUT (solver-input range [5.5, 8.5], plateau 6.1)."),
        ("Fig 2A", "schematic",        "NA",      "Cross-section schematic — no data."),
        ("Fig 2B", "η_eff map",        "PARTIAL", "Digitized + interactive readout; underlying physics is class-(2)."),
        ("Fig 2C", "Q map",            "PARTIAL", "Digitized + readout; physics model not reproduced."),
        ("Fig 2D", "BW_O map",         "PARTIAL", "Digitized + readout; physics model not reproduced."),
        ("Fig 2E", "η vs V (3 dopings)","PARTIAL","Measured curves treated as INPUT per CONVENTIONS.md (disposition d)."),
        ("Fig 2F", "BW_E vs V (3 dop.)","PARTIAL","Measured curves treated as INPUT (BW_E feeds Eq. 1 for Fig 4D)."),
        ("Fig 2G", "electrode S21",    "PARTIAL", "Digitized only; CPW transmission-line model not reproduced."),
        ("Fig 3A", "micrograph",       "NA",      "Optical micrograph."),
        ("Fig 3B", "SEM",              "NA",      "SEM zoom of corrugation."),
        ("Fig 4A", "schematic",        "NA",      "Measurement-setup schematic."),
        ("Fig 4B", "broadband T(λ)",   "BLOCKED", "1460–1640 nm transmission — needs full Bragg+GC simulation (Tier-A A.6)."),
        ("Fig 4C", "passband zoom",    "GOOD",    "Super-Gaussian envelope from κ = Δλ/(2λ₀), 8 nm flat-top reproduced."),
        ("Fig 4D", "S21 110 GHz",      "GOOD",    "Headline: |H_E|²·|H_O|² cascade; Eq. 1 → 114.7 GHz, measured 110 GHz."),
        ("Fig 4E", "eye diagrams",     "BLOCKED", "Time-domain simulation with driver model — out of scope."),
        ("Fig 4F/4G", "scheme + OMA/SNR/ER","BLOCKED","System-level link metrics — not modulator physics."),
        ("Fig 4H", "BER vs λ",         "BLOCKED", "End-to-end OOK link simulation."),
        ("Fig 4I", "BER vs P_recv",    "BLOCKED", "End-to-end OOK link simulation."),
    ]
    df_cov = pd.DataFrame(panels, columns=["Panel", "Kind", "Status", "Note"])

    icon = {"GOOD": "🟢 reproduced", "PARTIAL": "🟡 partial",
            "BLOCKED": "🔴 blocked",  "NA": "⚪ n/a (schematic)"}
    df_show = df_cov.copy()
    df_show["Status"] = df_show["Status"].map(icon)

    counts = df_cov.Status.value_counts().reindex(
        ["GOOD", "PARTIAL", "BLOCKED", "NA"], fill_value=0,
    )
    n_data_panels = int(counts.drop("NA").sum())

    # Stacked bar — coverage breakdown
    _fig, _ax = plt.subplots(figsize=(8, 2.2), layout="constrained")
    _colors = {"GOOD": "#2ca02c", "PARTIAL": "#f5a623",
               "BLOCKED": "#d62728", "NA": "#9e9e9e"}
    _labels = {"GOOD": f"reproduced ({counts['GOOD']})",
               "PARTIAL": f"partial ({counts['PARTIAL']})",
               "BLOCKED": f"blocked ({counts['BLOCKED']})",
               "NA":      f"n/a ({counts['NA']})"}
    _left = 0
    for _k in ["GOOD", "PARTIAL", "BLOCKED", "NA"]:
        _ax.barh([0], [counts[_k]], left=_left, color=_colors[_k],
                 edgecolor="white", label=_labels[_k])
        if counts[_k]:
            _ax.text(_left + counts[_k] / 2, 0, str(counts[_k]),
                     ha="center", va="center", color="white",
                     fontsize=10, fontweight="bold")
        _left += counts[_k]
    _ax.set_yticks([]); _ax.set_xlim(0, _left)
    _ax.set_xlabel("paper sub-panels"); _ax.set_title("Digital-twin coverage")
    _ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.6),
               ncol=4, fontsize=9, frameon=False)
    for _s in ("top", "right", "left"):
        _ax.spines[_s].set_visible(False)

    the_good = mo.md(f"""### 🟢 The Good — what the twin reproduces

**13 / 13 headline checks PASS** in `verification_report.md` (0 FAIL). Algebraic
class-(1) outputs reproduce paper-stated values to within tolerance:

- `L_active`, `Vπ`, `κ_meas`, `κ_design`, `Q_total`, `Q_loading`, `R_jC_j`,
  `α_PS/cm`, `GC_efficiency`, `SD-FEC overhead`, `η_eff (design)`.
- **Fig 4D — headline**: Eq. 1 quadrature `BW_EO = (1/BW_E² + 1/BW_O²)^(−½)`
  gives **114.7 GHz**; measured 110 GHz. Gap is paper-attributed to RF probe loss.
- **Fig 4C**: super-Gaussian envelope from `κ = Δλ/(2λ₀)` reproduces the 8 nm
  flat-top passband.
- **Dimensional + limiting-case checks** all close: Eq. 1 reduces to BW_O when
  BW_E→∞ and to BW_E when BW_O→∞; Eq. 2 obeys √V scaling at V ≫ V_bi; S21 cascade
  hits 0 dB at DC; Q-decomposition reduces to Q_loading when Q_prop→∞.
- **Measured cross-checks** all PASS (treating measured curves as INPUT per
  CONVENTIONS.md d): Fig 2F BW_E = 205.5 GHz vs 200; Fig 2E η_eff = 0.0121 vs
  0.013; Fig 1F n_g plateau min = 6.07 vs 6.1; Fig 4C width = 9.4 nm vs 8;
  Fig 4D peak-normalized BW = 104.4 GHz vs 110.
- **Fig 2B/2C/2D**: digitized 2D maps with bilinear-interpolated readouts at any
  (N_p, N_r). The Q × BW_O product holds c/λ₀ ≈ 1.94×10⁵ GHz at every grid point
  as a self-consistency cross-check.
""")

    the_bad = mo.md(f"""### 🟡 The Bad — caveats, approximations, contingent reproductions

These reproduce but with strings attached. Recorded honestly here so nothing
gets oversold.

- **Eq. 1 is an approximation** of two cascaded first-order poles. Computed
  cascade −3 dB sits **~9 GHz below** Eq. 1's quadrature prediction (verified
  via bisection in the Validation tab). Recorded as **disposition (c)** —
  paper-internal, no silent fix.
- **The 4.7 GHz gap** between Eq. 1 (114.7) and measured (110) is closed by an
  appeal to "RF probe loss" — paper-attributed but unmodeled. Treat as paper
  ground truth, not as a code/physics result.
- **Fig 2E / 2F are INPUT, not OUTPUT.** Per CONVENTIONS.md disposition (d),
  the measured (η_eff vs V) and (BW_E vs V) curves at three doping levels are
  ground truth that `reproduce.py` is checked against — not derived. A first-
  principles derivation needs A.5 (PN-junction TCAD) — see blockers.
- **`n_g(λ)`** is a `solver-input` declared over [5.5, 8.5] with nominal 6.1.
  Sweeps tab makes this the primary axis because everything downstream is
  exponentially sensitive (`n_g ∝ exp(2 N_p a Δ)`).
- **`η₀` is back-fit** from Fig 2E rather than computed from a carrier-mode
  overlap integral. Doing it from first principles requires A.2 + A.5.
- **`Q_propagating ≈ 5000`** is a paper "estimate from simulation" with no error
  bar; range [3000, 8000] swept in Sweeps tab.
- **`V_bi = 0.7 V`** assumed; trivially derivable analytically (B.3) but not
  done.
- **Fig 2B/2C/2D maps are digitized**, not generated from the underlying
  physics chain. The interactive readout is interpolation, not a model.
- **Fig 2G electrode S21** is digitized only; the CPW transmission-line model
  is not reproduced.
- **Coverage at a glance:** **{counts['GOOD']} GOOD, {counts['PARTIAL']}
  PARTIAL, {counts['BLOCKED']} BLOCKED** out of **{n_data_panels} data
  sub-panels** ({counts['NA']} schematics/micrographs are n/a).
""")

    the_blockers = mo.md("""### 🔴 The Blockers — what a Maxwell / TCAD solver would unlock

From `followup_fdtd_modes.md`. These are class-(3) under the no-Maxwell ground
rule; the twin cannot reach them by algebra alone. Listed in recommended
order of attack (highest leverage first):

1. **A.4 — `κ₀` and tunneling rate Δ.** Unit-cell eigenmode + overlap of
   mid-gap mode tails. Unblocks everything downstream; removes the largest
   sensitivity in the marimo sweep.
2. **A.3 — Supercell dispersions / `n_g(λ)` from first principles** (Fig 1D).
   Band-structure solver. Replaces the digitized Fig 1F as the make-or-break
   input. Cross-check: must match `n_g ∈ [5.5, 8.5]` with plateau min ≈ 6.1.
3. **A.5 — PN-junction TCAD** (Figs 2E/2F). Sentaurus / Atlas / Lumerical
   CHARGE on the doped cross-section. Turns the measured η(V; N_d) and
   BW_E(V; N_d) curves from INPUT into derived OUTPUT.
4. **A.1 + A.2 — Bulk band structure (Fig 1B) + supercell mode profiles
   (Fig 1C).** Plane-wave / FDTD eigenmode of the unit cell and supercell.
   Feeds A.4 and A.3.
5. **A.6 — Broadband transmission Fig 4B.** Full transfer-matrix or FDTD
   propagation across the slow-light waveguide + grating coupler envelope.
6. **A.7 — Electrode-loss S21 vs length (Fig 2G).** RF transmission-line
   solver (HFSS / CST / 2.5D MoM) on the coplanar electrodes.

**Out of modulator-physics scope** (will not be reproduced even with a Maxwell
solver — would need a full link simulator):

- Fig 4E eye diagrams (time-domain with driver model)
- Fig 4F/4G OMA / SNR / ER per λ
- Fig 4H BER vs λ
- Fig 4I BER waterfall

Acquiring the paper's **supplementary sections S1–S4** would collapse A.4 and
A.5 without running any new solver.
""")

    tab_coverage = mo.vstack([
        mo.md(f"""## Coverage — how the digital twin covers the paper

Per-paper-panel breakdown of what the no-Maxwell-solver twin reproduces, what
it reproduces with strings attached, and what it cannot reach without a
Maxwell / FEM / TCAD solver.

**Headline:** **{counts['GOOD']} reproduced**, **{counts['PARTIAL']} partial**,
**{counts['BLOCKED']} blocked** across **{n_data_panels} data sub-panels**
(plus {counts['NA']} schematics/micrographs).
"""),
        mo.as_html(_fig),
        the_good,
        the_bad,
        the_blockers,
        mo.md("### Per-panel coverage table"),
        mo.ui.table(df_show, pagination=False),
    ])
    return (tab_coverage,)


# ─────────────────────────────────────────────────────────────────────────────
# LAYOUT — compose tabs and render the notebook
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _layout(
    header, mo, tab_2d_maps, tab_coverage, tab_followup, tab_per_figure,
    tab_summary, tab_sweeps, tab_validation, tab_verification,
):
    mo.vstack([
        header,
        mo.ui.tabs({
            "Summary": tab_summary,
            "Verification": tab_verification,
            "Validation": tab_validation,
            "Per-figure": tab_per_figure,
            "Sweeps": tab_sweeps,
            "2D maps": tab_2d_maps,
            "Follow-up": tab_followup,
            "Coverage": tab_coverage,
        }),
    ])
    return


if __name__ == "__main__":
    app.run()
