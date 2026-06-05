import marimo

__generated_with = "0.23.6"
app = marimo.App(width="medium")


@app.cell
def _():
    import os
    import sys

    import marimo as mo

    _codes = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codes")
    if _codes not in sys.path:
        sys.path.insert(0, _codes)

    import gc_results as R
    import gc_schematic as SCH
    import gc_specs as S

    def pair(paper_tag, twin_tag, w=420, caption_twin="Twin (this reproduction)"):
        """Paper figure crop (left) vs twin reproduction (right), side by side.
        Falls back to a twin-only view when the cropped paper figure has not been
        added to extras/figures/ yet."""
        twin = mo.vstack([mo.md(f"**{caption_twin}**"), mo.image(R.fig_path(twin_tag), width=w)])
        if R.paper_fig_exists(paper_tag):
            paper = mo.vstack([mo.md("**Paper**"), mo.image(R.paper_fig_path(paper_tag), width=w)])
            return mo.hstack([paper, twin], widths="equal", gap=1, align="start")
        return mo.vstack([
            mo.md(f"*(paper crop `extras/figures/{R.PAPER_FIGURES[paper_tag]}` not present — "
                  f"showing the twin reproduction only)*"),
            twin,
        ])

    return R, S, SCH, mo, pair


@app.cell
def _(R, S, mo):
    _h = R.headline()

    def _db(v):
        return f"{v:.2f} dB" if isinstance(v, (int, float)) else "n/a"

    def _nm(v):
        return f"{v:.0f} nm" if isinstance(v, (int, float)) else "n/a"

    _dir = _h.get("directionality_at_lc")
    _dir_s = f"{_dir*100:.0f}%" if isinstance(_dir, (int, float)) else "n/a"
    _lc70, _lcp = _h.get("twin_lambda_c_nm_70"), _h.get("paper_lambda_c_nm")
    _shift_s = (f"+{_lc70 - _lcp:.0f} nm"
                if isinstance(_lc70, (int, float)) and isinstance(_lcp, (int, float)) else "n/a")
    _c = R.validation_pass_counts()
    mo.md(
        rf"""
        # Vermeulen 2010 — high-efficiency a-Si-overlay fiber-to-chip grating coupler (digital twin)

        Digital-twin reproduction of **D. Vermeulen *et al.*, "High-efficiency
        fiber-to-chip grating couplers realized using an advanced CMOS-compatible
        Silicon-On-Insulator platform," *Opt. Express* 18(17), 18278 (2010)**
        (DOI 10.1364/OE.18.018278).

        A *uniform* 1-D silicon grating coupler on the standard 220-nm SOI platform
        with a **160-nm amorphous-Si overlay**. The overlay (plus a 70-nm c-Si etch)
        sets up a constructive π-phase-shifted up-emission, giving high upward
        directionality and a measured **−1.6 dB** fiber–chip coupling efficiency with
        an **80 nm** 3-dB bandwidth — the highest reported for a CMOS-pilot-line
        grating coupler at the time.

        This notebook is the paper-level **summary + verification + validation** view.
        All numbers and figures are **loaded from committed results** — it runs **no**
        simulations and needs no cloud access.

        **Headline (nominal 70 nm etch).** The twin reproduces the peak coupling
        efficiency ({_db(_h['twin_ce_dB_70'])} vs the paper's measured {_db(_h['paper_ce_dB'])})
        and the 3-dB bandwidth ({_nm(_h['twin_bw_3db_70'])} vs {_nm(_h['paper_bw_3db'])}).
        The twin's upward directionality is high ({_dir_s}), consistent with the
        paper's qualitative claim that the overlay makes the grating highly
        directional (the paper reports no directionality number).
        **{_c['passed']}/{_c['total']} gating validation checks pass.** The one residual
        — a {_shift_s} shift of the central wavelength at the nominal etch — is traced
        to the etch depth in `cross_validation/` (etch 100 nm → λc within +3 nm).

        > Verification = *“are we solving the equations right?”* (source-to-code).
        > Validation = *“are we solving the right equations?”* (code-to-reality).
        """
    )
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ## Overview — the physics and the 2-D method

        **Why an overlay.** A standard SOI grating coupler loses 35–45 % of the light
        downward into the substrate and ~20 % to fiber-mode mismatch (paper Sec. 1).
        Coupling at a small angle (θ = 13°) kills the second-order back-reflection;
        the **a-Si overlay + 70-nm c-Si etch** add an extra π phase on the upward path
        so the scattered fields interfere **constructively toward the fiber** — a
        highly *directional* grating (paper Fig. 1(b), Sec. 2). Directionality is a
        function of the three thicknesses *h* (220 nm c-Si), *e* (70 nm etch) and
        *o* (160 nm a-Si); the duty cycle balances the two scattering centers.

        **Bragg / phase matching** sets the central wavelength. The paper (Sec. 2)
        writes it as

        $$\beta - K = k_z,\quad k_z = \tfrac{2\pi}{\lambda}\sin\theta
          \;\Rightarrow\; \lambda_c = \Lambda\,(n_\mathrm{eff} - \sin\theta),$$

        with the physically complete projected wavevector in a superstrate of index
        $n_c$ being $n_c\tfrac{2\pi}{\lambda}\sin\theta$ (the form the FDTD fiber
        overlap uses, $n_c\!\approx\!1.46$). Either way λc scales almost linearly
        with the period Λ (Fig. 4(a)), while the *peak* efficiency is set by
        directionality + Gaussian overlap and tuned by the duty cycle (Fig. 4(b)).

        **The twin's method.** A 2-D FDTD in (x = propagation, z = vertical), y
        invariant. The slab TE0 mode is *emitted* by a `ModeSource`; the upward near
        field is overlapped analytically with a **tilted Gaussian fiber mode**
        (Snyder & Love overlap) in post — a tilted Gaussian *input* is impossible in
        2-D, so we emit + overlap instead. A small **applied finite-width correction
        ξ ≈ 0.97** (~0.13 dB; a modeling factor, *not* a paper value) approximates the
        finite 15-µm width. Tooth = 220 nm c-Si + 160 nm a-Si; trench = 150 nm c-Si
        only. *(The paper does not state its own simulation method/tool — it reports
        ~80 % simulated efficiency, Sec. 2 — so this FDTD model is the twin's faithful
        reconstruction, not a transcription.)*
        """
    )
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ---
        ## 1 · Verification summary (source-to-code)
        """
    )
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            Every geometry / material / source input below is paper-given (Sec. 3
            fabrication + Sec. 4 measurement) or an explicitly-marked assumption. The
            full input rubric lives in `verification.json`; this is the at-a-glance view.
            """
        ),
        mo.ui.table(R.verification_rows(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(S, mo):
    mo.vstack([
        mo.md(r"""**Shared constants** (single source of truth, `gc_specs.py`):"""),
        mo.ui.table(S.shared_constants_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, SCH, mo):
    _paper = (mo.image(R.paper_fig_path("fig2"), width=420)
              if R.paper_fig_exists("fig2") else mo.md("*(paper Fig. 2 image not present)*"))
    mo.vstack([
        mo.md(
            r"""
            **Device cross-section — paper Fig. 2(a) (left) vs the twin (right).**
            The paper parameterizes the grating by waveguide thickness *h* (220 nm),
            etch depth *e* (70 nm), a-Si overlay *o* (160 nm), period Λ and slit width
            *w*; the fabricated device is case (d) (overlay **and** waveguide etch).
            The twin schematic is drawn in the simulated x–z order from `gc_specs`.
            """
        ),
        mo.hstack([
            mo.vstack([mo.md("**Paper Fig. 2(a)**"), _paper]),
            mo.vstack([mo.md("**Twin**"), SCH.fig_device()]),
        ], widths="equal", gap=1, align="start"),
    ])
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ---
        ## 2 · Validation summary (code-to-reality)
        """
    )
    return


@app.cell
def _(R, mo):
    _c = R.validation_pass_counts()
    mo.vstack([
        mo.md(
            rf"""
            ### Best-design scorecard (paper vs twin)
            The twin runs the paper's **nominal** inputs (etch = 70 nm). Peak CE and
            both bandwidths are gating and pass; the central wavelength is shown at both
            the nominal 70 nm and the calibrated 100 nm etch (see §3). **{_c['passed']}/
            {_c['total']} gating checks pass.**
            """
        ),
        mo.ui.table(R.baseline_comparison_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(r"""### Full validation check table (from `validation.json`)"""),
        mo.ui.table(R.validation_rows(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            ### Baseline coupling-efficiency spectrum
            CE(λ) of the best design at the nominal 70 nm etch (solid) and the
            calibrated 100 nm etch (dashed), with the paper's reported peak
            (−1.6 dB) and central wavelength (1530 nm) marked. The 100-nm spectrum
            sits on the paper's λc; the 70-nm one is red-shifted (see §3).
            """
        ),
        mo.image(R.fig_path("baseline_spectrum"), width=720),
    ])
    return


@app.cell
def _(R, mo, pair):
    _trend = mo.ui.table(R.fig4_trend_table(), pagination=False, selection=None) if R.sweep_available() else mo.md("")
    _agree = (mo.vstack([
        mo.md("**Paper (digitized) vs twin λc at DC = 35 %, calibrated 100 nm etch** "
              "— the calibrated-etch sweep overlays the measured data across the whole "
              "period family (|Δ| ≤ ~4 nm), not just the best point:"),
        mo.ui.table(R.fig4a_paper_vs_twin_table(), pagination=False, selection=None),
    ]) if (R.sweep_available() and R.digitized_available()) else mo.md(""))
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 4(a) — central wavelength vs grating period
            λc(Λ) for six duty cycles (twin: **solid = 70 nm etch, dashed = 100 nm**;
            paper markers `×` overlaid). The paper's measured markers land on the
            **calibrated 100 nm** curves; the nominal 70 nm curves are red-shifted
            ~+65 nm (the etch-depth calibration, §3). λc scales **almost linearly**
            with the period, as the paper states — overall slope ≈ 1.6 nm/nm (table).
            """
        ),
        pair("fig4a", "fig4a"),
        _trend,
        _agree,
    ])
    return


@app.cell
def _(R, mo, pair):
    _opt = (mo.vstack([
        mo.md("**Duty-cycle optimum: location and flatness (calibrated etch).** All "
              "CE values are the *twin's own* (lossless) peak CE — this characterises "
              "*where* the twin's optimum is and how flat it is, **not** the "
              "twin-vs-paper magnitude (the lossless twin runs ~0.4 dB above the "
              "measured −1.6…−1.9 dB; that is the separate peak-CE limitation). Last "
              "column = the twin's CE penalty for sitting at DC=0.35 instead of its "
              "own best DC; ≤0.04 dB ⇒ a flat optimum."),
        mo.ui.table(R.optimal_dc_table(), pagination=False, selection=None),
    ]) if R.sweep_available() else mo.md(""))
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 4(b) — peak coupling efficiency vs duty cycle
            Peak CE(DC) for five grating periods (CE in dB; DC swept 0.25–0.55 to
            match the paper's axis **and** to bracket the twin's maximum). Compared
            to the paper image (left): the twin sits **above** the measured curves —
            the lossless-material twin has less loss than the fabricated device, the
            same ~0.4 dB gap as the best-design CE — and reproduces the **steep
            fall-off** for DC ≳ 0.45.

            **Honest discrepancy in the optimum location.** The paper's curves peak
            at **DC = 35 %** (rising from 0.30→0.35). The twin's maximum sits ~one
            duty-cycle step lower — at **DC = 0.30** for every period at the
            calibrated etch, and flat across **0.30–0.35** at the nominal etch. The
            maximum is very flat: CE at DC = 0.35 is within **≤ 0.04 dB** of the
            twin's best point (table), so its exact location is poorly constrained by
            the lossless model. This ~0.05 shift is
            the same lossless/idealized-material limitation as the magnitude offset
            (the duty cycle tunes the directionality balance, which the assumed a-Si
            index / lossless c-Si / etch depth shift slightly) — not a wrong duty-cycle
            convention (the twin's DC is the unetched-Si tooth fraction, as in the
            paper) and not a fit. (The Fig. 4(b) markers are *not* overlaid on the
            twin plot: the paper's hand-read CE markers carry ~0.05–0.1 dB scatter; the
            paper image itself is the honest comparison.)
            """
        ),
        pair("fig4b", "fig4b"),
        _opt,
    ])
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ---
        ## 3 · Calibration & known limitations
        """
    )
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            ### The central-wavelength offset is an etch-depth calibration
            At the paper's nominal 70 nm etch the twin's λc red-shifts ~+67 nm. A
            single-point sensitivity sweep (`cross_validation/`) shows every
            material-index knob moves λc by **≤ ~3 nm**, while opening the etch to
            **100 nm** (within DUV pilot-line process tolerance) closes the offset to
            **+3 nm**. This is a documented calibration of an *unobservable* process
            parameter — **not** a claim about the fabricated device's actual etch.
            """
        ),
        mo.ui.table(R.calibration_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    _h = R.headline()

    def _db(v):
        return f"{v:.2f} dB" if isinstance(v, (int, float)) else "n/a"

    mo.md(
        rf"""
        ### Summary

        At the paper's nominal inputs the twin reproduces the **peak efficiency**
        ({_db(_h['twin_ce_dB_70'])} vs −1.6 dB measured), the **1-dB / 3-dB
        bandwidths**, and the **near-linear λc(Λ) trend** of Fig. 4. The duty-cycle
        optimum is reproduced as a **broad maximum** but sits one step low (twin
        DC ≈ 0.30 vs the paper's 0.35, on a flat ≤0.04 dB plateau). The residuals
        are understood, not mysterious:

        - **Central wavelength.** The +67 nm shift at nominal etch is governed by the
          grating effective index, which depends on the etch depth — unobservable from
          the paper. The calibrated 100 nm etch recovers λc to +3 nm
          (`cross_validation/`); λc is therefore informational at the nominal stage and
          gated at the calibrated etch.
        - **Peak CE.** The paper's −1.6 dB is a *measured* per-coupler insertion loss
          (fabrication / un-annealed-a-Si / sidewall-scattering loss). The
          lossless-material twin (−1.17 dB / 76.5 %) sits between that and the paper's
          *own* simulated ~80 % upper limit (≈ −1.0 dB, Sec. 2), within ±0.5 dB of the
          measured value. (The bare 2-D efficiency before the ξ finite-width
          correction is ~79 % / −1.03 dB ≈ the paper's ~80 %.)
        - **Bandwidth.** FDTD is a touch wider than the measured device (a generic,
          expected difference), still within 15 %.

        See `README.md` to run everything; `validate.py` re-checks the best design and
        `cross_validation/cross_validate.py` the etch-depth calibration.
        """
    )
    return


if __name__ == "__main__":
    app.run()
