# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo",
#     "numpy",
#     "pandas",
#     "scipy",
#     "matplotlib",
#     "pyyaml",
#     "pillow",
# ]
# ///
"""Marimo notebook — reproduction of Alam et al., JLT 39(13), 2021 — Sec. II.

Tabbed layout (mo.ui.tabs): Summary, Verification, Validation, Figures, Unmodeled.

Run with:  uv run --with marimo marimo edit notebook.py
"""
import marimo

__generated_with = "0.10"
app = marimo.App(width="full")


@app.cell
def _():
    import sys
    from pathlib import Path
    HERE = Path(__file__).parent
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import marimo as mo
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from reproduce import params as P, device_dc as dc, device_rf as rf, verify, replot
    return HERE, P, dc, mo, np, pd, plt, replot, rf, verify


@app.cell
def _(mo):
    title = mo.md(
        r"""
        # Reproduction of Alam *et al.* 2021 — Sec. II (Device)

        **Paper:** Alam *et al.*, "Net 220 Gbps/λ IM/DD Transmission in O-Band and C-Band
        With Silicon Photonic Traveling-Wave MZM," *JLT* **39**(13), Jul 2021.
        **Scope:** device-only (Figs 1–3 + Table I).
        **Code:** `reproduce/` package + `params.yaml`.
        """
    )
    return title,


# ===========================================================================
# Tab 1 — Summary
# ===========================================================================

@app.cell
def _(mo, verify):
    _results = verify.run_all()
    _counts = {}
    for _r in _results:
        _counts[_r["verdict"]] = _counts.get(_r["verdict"], 0) + 1
    summary_tab = mo.vstack([
        mo.md(
            r"""
            ## Summary

            Sec. II device twin: 17 verifiable outputs from `params.yaml`.
            """
        ),
        mo.md(
            f"""
            | Verdict | Count | Meaning |
            |---|---|---|
            | **PASS** | {_counts.get('PASS', 0)} | within 5 % tolerance |
            | **FAIL** | {_counts.get('FAIL', 0)} | outside tolerance — root cause in Verification tab |
            | **EXTRACTION-LIMITED** | {_counts.get('EXTRACTION-LIMITED', 0)} | reproducer ran but upstream data quality blocks honest verdict |
            | **DEFERRED** | {_counts.get('DEFERRED', 0)} | bucket-C, see Unmodeled tab |
            """
        ),
        mo.md(
            r"""
            ### Headline results that pass

            - **Vπ** = 5.59 V / 7.48 V (O-band L / C-band L) vs paper 5.4 / 7.6 V  → 3.5 % / 1.6 % rel-err
            - **BW/Vπ FOM** = 8.70 / 6.05 GHz/V vs paper 8.7 / 5.9 GHz/V → 0.04 % / 2.6 % rel-err
            - **S11 < -10 dB** in band, both bands
            - **C-band S11 null** at 19.2 GHz vs paper ~19 GHz → 1.2 % rel-err

            ### What does not reproduce numerically

            - **3-dB BW** from extracted S21 — extractor merges per-bias traces.
              Paper claim 47/46 GHz is consistent with the figure (visual check) but
              not recoverable from the present digitization pipeline.

            ### What is deferred (out of device-only scope or unmodeled)

            - S-modulator entries (Vπ_O_S, BW_O_S, FOM_O_S) — no figure in paper.
            - Total optical-loss values — needs TCAD + GC + process calibration.
            """
        ),
    ])
    return summary_tab,


# ===========================================================================
# Tab 2 — Verification
# ===========================================================================

@app.cell
def _(mo, verify):
    _results = verify.run_all()
    _rows = []
    for _r in _results:
        _rows.append({
            "output": _r["path"],
            "verdict": _r["verdict"],
            "paper": _r["paper"],
            "predicted": _r["predicted"] if _r["predicted"] is not None else "—",
            "rel_err_%": (round(_r["rel_err"] * 100, 2) if _r["rel_err"] is not None else "—"),
            "tol_%": round(_r["tol"] * 100, 1),
            "info": _r["info"],
        })
    verification_tab = mo.vstack([
        mo.md(
            r"""
            ## Verification gate (5 % rel-tol)

            One row per OUTPUT / DERIVED entry in `params.yaml`. Verdict from
            `reproduce.verify.run_all()`.
            """
        ),
        mo.ui.table(_rows, page_size=20),
        mo.md(
            r"""
            **Conventions enforced (from `params.yaml` → `conventions`):**

            - S21 normalized to 0 dB at f = 1.5 GHz.
            - Vπ = differential SPP (factor 2 vs single-ended).
            - DC TF normalized to max-power at -3 V reverse bias.
            - BW criterion: median-smoothed last crossing in [0, 48] GHz search range.
            """
        ),
    ])
    return verification_tab,


# ===========================================================================
# Tab 3 — Validation (interactive RLGC sliders → Chung-form S21)
# ===========================================================================

@app.cell
def _(mo):
    R_slider = mo.ui.slider(start=1e2, stop=1e5, step=100, value=2000, label="R [Ω/m]")
    L_slider = mo.ui.slider(start=1e-8, stop=1e-5, step=1e-8, value=4e-7, label="L [H/m]")
    G_slider = mo.ui.slider(start=0.0, stop=1.0, step=0.001, value=0.01, label="G [S/m]")
    C_slider = mo.ui.slider(start=1e-11, stop=1e-8, step=1e-12, value=2e-10, label="C [F/m]")
    band_select = mo.ui.dropdown(["O", "C"], value="O", label="Band")
    return R_slider, L_slider, G_slider, C_slider, band_select


@app.cell
def _(R_slider, L_slider, G_slider, C_slider, band_select, np, plt, rf):
    R = R_slider.value
    L = L_slider.value
    G = G_slider.value
    C = C_slider.value
    band = band_select.value
    f_Hz = np.linspace(0.5e9, 50e9, 1000)
    y_model = rf.EO_S21_dB_rel(f_Hz, 2.5e-3, R, L, G, C, Z_OCT=35.0, n_g_opt=3.9)
    df = rf.load_S21_csv(band)
    s = df[np.isclose(df.bias_V, -3.0)].sort_values("x")
    f_s, y_s = rf.smooth_S21(s.x.values, s.y.values, window=15, poly=2)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(f_Hz / 1e9, y_model, "g-", lw=2, label="Chung Eq. 7 model")
    ax.plot(f_s, y_s, "b.", ms=4, label=f"digitized -3 V {band}-band (smoothed)")
    ax.axhline(-3, color="k", ls=":", lw=0.8)
    ax.set_xlim(0, 50)
    ax.set_ylim(-15, 3)
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"Rel. $|S_{21}|$ [dB]")
    ax.set_title(f"Eq. 7 (rigorous Chung form) vs digitized {band}-band L S21 (-3 V)")
    ax.grid(alpha=0.3)
    ax.legend()
    return fig,


@app.cell
def _(mo, R_slider, L_slider, G_slider, C_slider, band_select, fig):
    validation_tab = mo.vstack([
        mo.md(
            r"""
            ## Validation — Rigorous Chung-form EO S21

            Sliders drive `reproduce.device_rf.EO_S21_chung()` (Eq. 7 with
            source/load reflection corrections from Z₀ = 50 Ω and Z_OCT = 35 Ω).
            Overlaid on the heavily-smoothed digitized -3 V S21 from img-4 / img-5.

            **Caveat:** the digitized S21 has bias-merge contamination
            (see Unmodeled tab item #4) — model-vs-data agreement is only
            qualitative until the S21 extraction is redone per-color.
            """
        ),
        mo.hstack([R_slider, L_slider, G_slider, C_slider, band_select]),
        mo.mpl.interactive(fig),
    ])
    return validation_tab,


# ===========================================================================
# Tab 4 — Figures (original ↔ reconstructed)
# ===========================================================================

@app.cell
def _(HERE, mo, replot):
    PAPER = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"

    def _pair(title, src_filename, reconstruction_fig):
        return mo.hstack([
            mo.vstack([
                mo.md(f"**Original — {title}**"),
                mo.image(str(HERE / src_filename), width=540),
            ]),
            mo.vstack([
                mo.md(f"**Reconstructed — {title}**"),
                mo.mpl.interactive(reconstruction_fig),
            ]),
        ])

    figures_tab = mo.vstack([
        mo.md(
            r"""
            ## Figures — Original ↔ Reconstructed

            Per-figure side-by-side. Left: paper PNG. Right: reproduced from
            digitized CSV + model overlay.
            """
        ),
        _pair("Fig. 2 (top) C-band L  |S21| / |S11|",
              f"{PAPER}_img-4.png", replot.plot_S21("C")),
        _pair("Fig. 2 (bot) O-band L  |S21| / |S11|",
              f"{PAPER}_img-5.png", replot.plot_S21("O")),
        _pair("Fig. 3 (O-band)  DC TF",
              f"{PAPER}_img-6.png", replot.plot_DC_TF("O")),
        _pair("Fig. 3 (C-band)  DC TF",
              f"{PAPER}_img-7.png", replot.plot_DC_TF("C")),
        mo.md("### S11 (recovered via solid-S21 suppression pipeline)"),
        mo.hstack([
            mo.vstack([
                mo.md("**S21-suppressed source (C-band)**"),
                mo.image(str(HERE / "extracted" / "img-4_S11_only_solidless.png"), width=540),
            ]),
            mo.vstack([
                mo.md("**Reconstructed C-band S11**"),
                mo.mpl.interactive(replot.plot_S11("C")),
            ]),
        ]),
        mo.hstack([
            mo.vstack([
                mo.md("**S21-suppressed source (O-band)**"),
                mo.image(str(HERE / "extracted" / "img-5_S11_only_solidless.png"), width=540),
            ]),
            mo.vstack([
                mo.md("**Reconstructed O-band S11**"),
                mo.mpl.interactive(replot.plot_S11("O")),
            ]),
        ]),
    ])
    return figures_tab,


# ===========================================================================
# Tab 5 — Unmodeled (renders followup_unmodeled.md inline)
# ===========================================================================

@app.cell
def _(HERE, mo):
    _md = (HERE / "followup_unmodeled.md").read_text()
    unmodeled_tab = mo.vstack([
        mo.md("## Deferred / Unmodeled"),
        mo.md(_md),
    ])
    return unmodeled_tab,


# ===========================================================================
# Assemble the tabs
# ===========================================================================

@app.cell
def _(mo, title, summary_tab, verification_tab, validation_tab, figures_tab, unmodeled_tab):
    tabs = mo.ui.tabs({
        "Summary": summary_tab,
        "Verification": verification_tab,
        "Validation": validation_tab,
        "Figures": figures_tab,
        "Unmodeled": unmodeled_tab,
    })
    layout = mo.vstack([title, tabs])
    layout
    return layout, tabs


if __name__ == "__main__":
    app.run()
