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
        efficiency_factor, eta_voltage, load_params, design_point,
        kappa_from_passband, n_g_from_kappa, R_j_C_j_from_BW_E,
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
    mo.md("""
    # Han et al. 2023 — *Slow-light silicon modulator with 110-GHz bandwidth*

    **Reproduction notebook.** All artifacts derived under the no-Maxwell-solver
    ground rule. Mode-derived quantities (`n_g`, `η₀`, `Q_prop`, `κ₀`, `Δ`,
    `V_bi`) are treated as `solver-input` and exposed as sweep axes below.

    ![status](https://img.shields.io/badge/Step8-26%2F26%20PASS-brightgreen)
    """)
    return


@app.cell
def _load_params(load_params):
    params = load_params()
    return (params,)


@app.cell
def _tab_summary(design_point, mo, params, pd):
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
    summary_md = mo.md(f"""
    ## Summary

    **Paper:** Han et al., *Slow-light silicon modulator with 110-GHz bandwidth*, **Sci. Adv. 9, eadi5339 (2023)**.

    **Scope:** Reproduce all closed-form / algebraic predictions of the paper
    (class-(1) and class-(2) outputs per `reproducibility_gate.md`) under a
    no-Maxwell-solver constraint. Mode-derived quantities sourced from paper
    text, paper figures, or declared solver-inputs with ranges.

    **Headline result:** **{len(dp)} class-(1) outputs reproduced**; all 13
    headline checks PASS against paper-stated values (see Verification tab).

    **Not reproduced (Step-6 class-(3)):** Bulk band structure (Fig 1B numerical),
    mode profiles (Fig 1C), bulk dispersions (Fig 1D), broadband transmission
    (Fig 4B), eye diagrams (Fig 4E), per-λ OOK metrics (Fig 4G–I). All
    enumerated in `followup_fdtd_modes.md`.

    ### Computed design-point reproductions
    """)
    return df_dp, paper_claims, summary_md


@app.cell
def _show_summary(summary_md):
    summary_md
    return


@app.cell
def _show_dp(df_dp, mo):
    mo.vstack([mo.md("**reproduce.py design-point output:**"), mo.ui.table(df_dp, pagination=False)])
    return


@app.cell
def _show_claims(mo, paper_claims):
    mo.vstack([mo.md("**Paper-stated headline claims:**"), mo.ui.table(paper_claims, pagination=False)])
    return


@app.cell
def _tab_verification(ROOT, mo):
    md = (ROOT / "verification_report.md").read_text()
    mo.md(md)
    return


@app.cell
def _tab_consistency(BW_EO_eq1, S21_dB, mo, np, plt):
    _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(11, 4))
    # Eq. 1 quadrature visualization
    BW_E = np.linspace(50e9, 500e9, 50)
    for BW_O_v in [80e9, 140e9, 200e9, 300e9]:
        BW_EO_v = [BW_EO_eq1(e, BW_O_v) for e in BW_E]
        _a1.plot(BW_E/1e9, np.array(BW_EO_v)/1e9, label=f"BW_O={BW_O_v/1e9:.0f} GHz")
    _a1.set_xlabel("BW_E (GHz)"); _a1.set_ylabel("BW_EO (GHz)")
    _a1.set_title("Eq. 1 — limit checks visible:\nBW_E→∞ ⇒ BW_EO→BW_O")
    _a1.legend(fontsize=8); _a1.grid(alpha=0.3)

    # S21 model vs Eq. 1 visualization
    BW_E_v, BW_O_v = 200e9, 140e9
    f = np.linspace(0.5e9, 200e9, 400)
    s21 = np.array([S21_dB(fi, BW_E_v, BW_O_v) for fi in f])
    _a2.plot(f/1e9, s21, "k-", lw=2, label="|H_E|²·|H_O|² (cascade)")
    _a2.axhline(-3, color="red", ls=":", label="−3 dB")
    _a2.axvline(BW_EO_eq1(BW_E_v, BW_O_v)/1e9, color="purple", ls="--",
               label=f"Eq. 1 BW_EO = {BW_EO_eq1(BW_E_v, BW_O_v)/1e9:.1f} GHz")
    # true -3dB
    from reproduce import S21_dB as s
    lo, hi = 0.0, 400e9
    for _ in range(60):
        mid = 0.5*(lo + hi)
        if s(mid, BW_E_v, BW_O_v) > -3.0: lo = mid
        else: hi = mid
    _a2.axvline(0.5*(lo+hi)/1e9, color="green", ls="--",
               label=f"True −3 dB = {0.5*(lo+hi)/1e9:.1f} GHz")
    _a2.set_xlabel("f (GHz)"); _a2.set_ylabel("S21 (dB)")
    _a2.set_title("S21 model vs Eq. 1 approximation\n(disposition (c) — paper uses Eq. 1)")
    _a2.set_ylim(-15, 1); _a2.legend(fontsize=8); _a2.grid(alpha=0.3)
    _fig.tight_layout()
    mo.vstack([
        mo.md("""## Consistency

        Dimensional checks, limiting-case checks, and the S21-vs-Eq.1 visualization
        (the only documented paper-internal approximation — Eq. 1 over-estimates
        the true −3 dB of the cascaded poles by ~9 GHz)."""),
        mo.as_html(_fig),
    ])
    return


@app.cell
def _tab_per_figure(BASE, ROOT, mo, mpimg, plt):
    items = [
        ("18", "replot_3b_fig4d.png", "Fig 4D — S21 EO bandwidth"),
        ("11", "replot_3b_fig2e.png", "Fig 2E — η_eff vs V"),
        ("19", "replot_3b_fig4c.png", "Fig 4C — passband zoom"),
    ]
    figs = []
    for img_id, replot, label in items:
        _fig, (_a1, _a2) = plt.subplots(1, 2, figsize=(13, 4.5))
        _a1.imshow(mpimg.imread(ROOT / f"{BASE}_img-{img_id}.png"))
        _a1.set_title(f"Original ({label})", fontsize=10)
        _a1.axis("off")
        if (ROOT / replot).exists():
            _a2.imshow(mpimg.imread(ROOT / replot))
            _a2.set_title("Computed reproduction", fontsize=10)
            _a2.axis("off")
        figs.append(mo.as_html(_fig))
        plt.close(_fig)
    mo.vstack([mo.md("## Per-figure reproductions (Step 3b)"), *figs])
    return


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
def _tab_sweeps(
    BW_EO_eq1,
    BW_O_from_Q,
    Q_total_from_components,
    SOLVER_INPUTS,
    efficiency_factor,
    eta0_slider,
    mo,
    ng_slider,
    np,
    params,
    plt,
    qprop_slider,
    vbi_slider,
):
    # Live readout from current slider values
    n_g_val = ng_slider.value
    eta0_val = eta0_slider.value
    vbi_val = vbi_slider.value
    qprop_val = qprop_slider.value

    a_m = params["grating_period"] * 1e-9
    L0 = params["center_wavelength"] * 1e-9
    V_design = params["operating_bias"]
    Q_load = params["q_loading"]  # back-derived nominal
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
    # left: η_eff vs V at chosen ng, η₀, V_bi
    Vg = np.linspace(0.1, 6.0, 100)
    eta_curve = [
        efficiency_factor(eta_0=eta0_val, V=V, V_bi=vbi_val, n_g=n_g_val,
                          N_r=params["resonators"], N_p=params["periods_per_supercell"],
                          a=a_m, lambda_0=L0) for V in Vg
    ]
    _ax[0].plot(Vg, eta_curve, "C0-", lw=2)
    _ax[0].axhline(0.013, color="red", ls=":", label="paper design 0.013")
    _ax[0].axvline(4, color="gray", ls=":")
    _ax[0].scatter([V_design], [eta_eff], marker="*", s=200, color="black", zorder=5,
                  label=f"@4V: {eta_eff:.4f}")
    _ax[0].set_xlabel("V (V)"); _ax[0].set_ylabel("η_eff (π/V)")
    _ax[0].set_title(f"η_eff(V) — Eq. 2  (n_g={n_g_val:.1f}, η₀={eta0_val:.2e}, V_bi={vbi_val:.2f})")
    _ax[0].grid(alpha=0.3); _ax[0].legend(fontsize=8)

    # right: BW_O vs Q_prop, with current Q_load fixed
    qprops = np.linspace(SOLVER_INPUTS["Q_propagating"].lo, SOLVER_INPUTS["Q_propagating"].hi, 80)
    BW_Os = [BW_O_from_Q(Q_total_from_components(Q_load, qp), L0)/1e9 for qp in qprops]
    BW_EOs = [BW_EO_eq1(BW_E_design, BW_O_from_Q(Q_total_from_components(Q_load, qp), L0))/1e9
              for qp in qprops]
    _ax[1].plot(qprops, BW_Os, "C0-", lw=2, label="BW_O")
    _ax[1].plot(qprops, BW_EOs, "C3-", lw=2, label="BW_EO (Eq. 1, with BW_E=200)")
    _ax[1].axhline(110, color="red", ls=":", label="paper 110 GHz")
    _ax[1].axhline(140, color="purple", ls=":", label="paper BW_O 140 GHz")
    _ax[1].axvline(qprop_val, color="gray", ls=":")
    _ax[1].scatter([qprop_val], [BW_EO/1e9], marker="*", s=200, color="black", zorder=5,
                  label=f"current: BW_EO={BW_EO/1e9:.1f} GHz")
    _ax[1].set_xlabel("Q_propagating"); _ax[1].set_ylabel("Bandwidth (GHz)")
    _ax[1].set_title(f"BW_O / BW_EO vs Q_prop  (Q_load={Q_load:.0f}, fixed)")
    _ax[1].grid(alpha=0.3); _ax[1].legend(fontsize=8)
    _fig.tight_layout()

    mo.vstack([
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
    return


@app.cell
def _maps_controls(mo):
    Np_slider = mo.ui.slider(start=10.0, stop=40.0, step=0.5, value=20.0, label="N_p (periods)")
    Nr_slider = mo.ui.slider(start=5.0, stop=20.0, step=0.5, value=10.0, label="N_r (resonators)")
    return Np_slider, Nr_slider


@app.cell
def _tab_2d_maps(BASE, Np_slider, Nr_slider, ROOT, mo, np, pd, plt):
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
        fx = (Np - Nps[i]) / (Nps[i+1] - Nps[i])
        fy = (Nr - Nrs[j]) / (Nrs[j+1] - Nrs[j])
        return float(
            Z[j, i]   * (1-fx) * (1-fy)
          + Z[j, i+1] * fx     * (1-fy)
          + Z[j+1, i] * (1-fx) * fy
          + Z[j+1, i+1] * fx   * fy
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

    _md = mo.md(f"""## 2D design-space maps (Fig 2B / 2C / 2D)

    Drag the sliders to read off **`η_eff`**, **`Q`**, and **`BW_O`** at any
    `(N_p, N_r)` from the digitized colormaps. Bilinear interpolation on a 16×16
    grid extracted via custom image-processing (`extract_2d_maps.py`).

    | Quantity | At selected (`N_p`={Np_query:.1f}, `N_r`={Nr_query:.1f}) | At paper design (20, 10) | Paper text |
    |---|---|---|---|
    | η_eff | **{_readouts['Fig 2B η_eff (π/V)']:.4f} π/V** | 0.0158 | 0.013 |
    | Q | **{_readouts['Fig 2C Q factor']:.0f}** | 1569 | ~1382 (from BW_O=140) |
    | BW_O | **{_readouts['Fig 2D BW_O (GHz)']:.1f} GHz** | 143 | 140 |
    | Q × BW_O | **{_readouts['Fig 2C Q factor'] * _readouts['Fig 2D BW_O (GHz)']:.0f}** | 224 367 | c/λ₀ = 193 548 (self-consistency) |

    The Q × BW_O product should equal `c/λ₀ ≈ 1.94e5 GHz` (paper line 49) at every
    `(N_p, N_r)` — deviations indicate digitization noise.
    """)
    mo.vstack([_md, mo.hstack([Np_slider, Nr_slider]), mo.as_html(_fig)])
    return


@app.cell
def _tab_followup(ROOT, mo):
    mo.md((ROOT / "followup_fdtd_modes.md").read_text())
    return


if __name__ == "__main__":
    app.run()
