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
        Falls back gracefully when either image is absent."""
        if not R.fig_exists(twin_tag):
            paper = (mo.image(R.paper_fig_path(paper_tag), width=w)
                     if R.paper_fig_exists(paper_tag)
                     else mo.md("*(paper figure crop not present either)*"))
            return mo.vstack([
                mo.md("**Paper** — *twin panel absent; generate with* "
                      "`python figures/gen_fig4.py --run`."),
                paper,
            ])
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
def _(R, mo):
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
    _lc100 = _h.get("twin_lambda_c_nm_100")
    _shift100_s = (f"{_lc100 - _lcp:+.0f} nm"
                   if isinstance(_lc100, (int, float)) and isinstance(_lcp, (int, float)) else "n/a")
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

        **Headline (nominal 70 nm etch).** The twin's peak coupling
        efficiency is {_db(_h['twin_ce_dB_70'])} vs the paper's measured
        {_db(_h['paper_ce_dB'])} — i.e. **0.07 dB above** the fabricated device, the
        right side for a lossless-material idealization — with a 3-dB bandwidth of
        {_nm(_h['twin_bw_3db_70'])} (paper: {_nm(_h['paper_bw_3db'])}) and high upward
        directionality ({_dir_s}; the paper claims only qualitatively that the overlay
        makes the grating highly directional). **{_c['passed']}/{_c['total']} gating
        validation checks pass.** The CE normalization is not assumed: it was
        **cross-validated against a two-coupler fiber-to-fiber replica** of the
        paper's actual IL/2 measurement, agreeing to < 0.01 dB (§ Max-CE below).
        The one residual — a {_shift_s} shift of the central wavelength — is governed
        by unobservable process parameters (etch depth / slit fill) and is tracked as
        informational; the calibrated etch = 100 nm sweep closes it to {_shift100_s}
        at the design point (§3).

        > Verification = *“are we solving the equations right?”* (source-to-code).
        > Validation = *“are we solving the right equations?”* (code-to-reality).
        """
    )
    return


@app.cell
def _(mo):
    mo.md(r"""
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

    **The twin's method (`codes/gc_fdtd.py`).** A 2-D FDTD in
    (x = propagation, z = vertical), y invariant. The slab TE0 mode is *emitted*
    by a `ModeSource`; a `mode_launch` monitor right after the source measures
    the **actually launched power**, and the upward near field is overlapped
    analytically with a **tilted Gaussian fiber mode** (Snyder & Love) in post —
    a tilted Gaussian *input* is impossible in 2-D, so we emit + overlap instead:

    $$\mathrm{CE}(\lambda) = \xi\,\frac{|\langle E_\mathrm{up},
    \psi_\mathrm{fiber}\rangle|^2/16}{P_\mathrm{launch}(\lambda)},\qquad
    \xi \approx 0.97$$

    (ξ = the applied finite-15-µm-width correction, a modeling factor, *not* a
    paper value). By reciprocity this equals the per-coupler fiber→chip
    efficiency the paper extracts as fiber-to-fiber insertion loss / 2 — an
    equivalence **verified** against a two-coupler replica of that measurement
    (< 0.01 dB, see the Max-CE section). All slabs run through the PML, all
    monitors fit inside the domain, the fiber position is optimized over the
    whole grating span, and an energy-budget closure KPI
    ((up+down+R+T)/P_launch = 0.997 at the peak) guards the normalization.
    Tooth = 220 nm c-Si + 160 nm a-Si; trench = 150 nm c-Si, fluid-filled
    (assumption; `n_slit` knob for air). *(The paper does not state its own
    simulation method/tool — it reports ~80 % simulated efficiency, Sec. 2 — so
    this FDTD model is the twin's faithful reconstruction, not a transcription.)*
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ---
    ## 1 · Verification summary (source-to-code)
    """)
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
    mo.md(r"""
    ---
    ## 2 · Validation summary (code-to-reality)
    """)
    return


@app.cell
def _(R, mo):
    _c = R.validation_pass_counts()
    mo.vstack([
        mo.md(
            rf"""
            ### Best-design scorecard (paper vs twin)
            The twin runs the paper's **nominal** inputs (etch = 70 nm). Peak CE and
            both bandwidths are gating and pass — **{_c['passed']}/{_c['total']}
            gating checks**. The central wavelength is informational (etch-depth /
            slit-fill assumption, §3). The `etch=100 nm (calibrated)` column is the
            best-design point (Λ = 690 nm, DC = 0.35) of the calibrated-etch sweep
            (§3): it restores λc to within +9 nm of the measurement and reproduces
            the paper's bandwidths (45.0/78.4 vs 44/80 nm).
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
            CE(λ) of the best design at the nominal 70 nm etch (solid), with the
            paper's reported peak (−1.6 dB) and central wavelength (1530 nm) marked.
            The green diamond is the calibrated etch = 100 nm design point from the
            §3 sweep (−1.75 dB @ 1539 nm).
            """
        ),
        mo.image(R.fig_path("baseline_spectrum"), width=720),
    ])
    return


@app.cell
def _(R, mo):
    import json as _json
    from pathlib import Path as _Path

    _root = _Path(__file__).resolve().parent
    _png = _root / "figures" / "max_ce_comparison.png"
    _cmp_p = _root / "results" / "max_ce_comparison.json"
    _cmp = _json.loads(_cmp_p.read_text()) if _cmp_p.exists() else {}

    def _row(tag, label):
        v = _cmp.get(tag)
        if not v:
            return None
        return {"case": label,
                "CE (dB)": f"{v['ce_peak_db']:.2f}",
                "λc (nm)": f"{v['lambda_c_nm']:.1f}",
                "BW 1dB (nm)": f"{v['bw_1db_nm']:.1f}",
                "BW 3dB (nm)": f"{v['bw_3db_nm']:.1f}"}

    _rows = [r for r in (
        _row("paper", "paper (measured, fiber-to-fiber IL/2)"),
        _row("single_device", "twin single-device (÷ measured launch)"),
        _row("f2f_per_coupler_IL_over_2", "twin f2f replica: per-coupler = IL/2"),
        _row("f2f_fiber_to_chip_CE_in", "f2f decomposition: fiber→chip CE_in"),
        _row("f2f_chip_to_fiber", "f2f decomposition: chip→fiber"),
    ) if r]

    mo.vstack([
        mo.md(
            r"""
            ### Maximum CE — the fiber-to-fiber cross-check

            The paper's −1.6 dB is **not** a single-device measurement: it is the
            fiber-to-fiber insertion loss of **two identical couplers joined by a
            300 µm waveguide, divided by two**. To validate the single-device
            shortcut (and its normalization), the twin includes a full two-coupler
            replica of that measurement (`codes/gc_fdtd_fiber_to_fiber.py`): a tilted
            `GaussianBeam` input fiber, two mirrored gratings, the 300 µm link, and a
            Gaussian-overlap output fiber. 

            #### Below we show the device setup in tidy3d 
            """
        ),
        mo.image(R.fig_path("fiber_to_fiber_setup"), width=720),
        mo.md(r"""
            The decisive result: the **single-device
            CE (−1.53 dB) and the replica's chip→fiber decomposition
            (−1.53 dB) agree to < 0.01 dB** — two completely independent
            normalization paths to the same physical quantity — and the replica's
            per-coupler IL/2 (−1.49 dB, the paper's own arithmetic) sits 0.11 dB
            above the measured device (full story: `README.md`, peak-CE
            comparison section).
            """
        ),
        (mo.image(str(_png), width=760) if _png.exists()
         else mo.md("*(figures/max_ce_comparison.png not present)*")),
        (mo.ui.table(_rows, pagination=False, selection=None) if _rows else mo.md("")),
    ])
    return


@app.cell
def _(R, mo, pair):
    _trend = (mo.ui.table(R.fig4_trend_table(), pagination=False, selection=None)
              if R.sweep_available() else mo.md(""))
    _agree = (mo.vstack([
        mo.md("**Paper (digitized) vs twin λc at DC = 35 % (nominal 70 nm etch)** — "
              "quantifies the per-period λc offset across the whole period family:"),
        mo.ui.table(R.fig4a_paper_vs_twin_table(), pagination=False, selection=None),
    ]) if (R.sweep_available() and R.digitized_available()) else mo.md(""))
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 4(a) — central wavelength vs grating period
            λc(Λ) for the paper's duty-cycle family (DC = 0.30–0.55, matching the
            paper's panel) at the nominal 70 nm etch; paper markers `×` overlaid
            when digitized data is present. λc scales **almost linearly** with the
            period (slope ≈ 1.7 nm/nm), as the paper states; at the nominal inputs
            the twin family runs ~+70 nm above the measured one (the etch-depth /
            slit-fill assumption residual — §3, where the calibrated etch = 100 nm
            family closes it).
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
        mo.md("**Duty-cycle optimum: location and flatness (nominal etch).** All CE "
              "values are the twin's own (lossless) peak CE — this characterises "
              "*where* the twin's optimum is and how flat it is. Last column = the "
              "twin's CE penalty for sitting at DC=0.35 instead of its own best DC."),
        mo.ui.table(R.optimal_dc_table(), pagination=False, selection=None),
    ]) if R.sweep_available() else mo.md(""))
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 4(b) — peak coupling efficiency vs duty cycle
            Peak CE(DC) for the paper's period family (CE in dB; DC swept 0.25–0.55
            to match the paper's axis and bracket the optimum).

            **The optimum lands where the paper says.** The twin's CE peaks at
            **DC = 0.35 for all five periods — the paper's optimum** — on a shallow
            (≤ 0.05 dB) plateau toward DC = 0.30, with CE falling steeply for
            DC ≥ 0.45, mirroring the measured curves. This is the
            directionality-aware test of the optimum: the duty cycle balances the
            grating's two scattering centers to maximize directionality (Sec. 2),
            and that physics enters CE only through the measured-launch
            normalization. The plateau is within the ~±4 % DC tooth-quantization of
            the default mesh; `python codes/gc_fdtd.py --fine` provides the
            grid-convergence check. (The Fig. 4(b) paper markers are *not*
            overlaid: the hand-read CE values carry ~0.05–0.1 dB scatter; the paper
            image is the honest comparison.)
            """
        ),
        pair("fig4b", "fig4b"),
        _opt,
    ])
    return


@app.cell
def _(mo):
    mo.md(r"""
    ---
    ## 3 · Etch calibration, known limitations & next steps
    """)
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            ### The central-wavelength offset — characterized and calibrated
            The single-device twin and the fiber-to-fiber replica **agree**
            on λc ≈ 1599–1601 nm at the paper's nominal inputs — **+71 nm above the
            measured 1530 nm** — so the offset is physics-vs-assumptions, not
            pipeline. λc is set by the grating effective index, which depends on two
            parameters the paper cannot constrain: the **actual etch depth** and
            whether the index-matching **fluid fills the 100–450 nm slits** (the
            twin assumes it does; the paper's design text assumes air).

            The table below is the etch/material sensitivity sweep
            (`cross_validation/`): material-index knobs move λc by only ~3 nm while
            the **etch depth dominates** (~−2 nm of λc per nm of etch). Setting the etch
            to the calibrated **e\* = 100 nm** (`gc_specs.T_ETCH_CALIBRATED`) and
            re-running the full Fig. 4 grid (the `etch100` sweep, panels below)
            brings the design point to λc = 1538.8 nm — **+9 nm** from the
            measurement — with bandwidths 45.0/78.4 nm (paper: 44/80 nm) and peak CE
            −1.75 dB. The air-slit hypothesis stays one run away:
            `python codes/gc_fdtd.py --air-slits`.
            """
        ),
        mo.ui.table(R.calibration_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    _panels = [
        mo.vstack([mo.md(f"**{_cap}**"), mo.image(R.fig_path(_tag), width=440)])
        for _tag, _cap in (("fig4a_100", "Fig. 4(a) twin — etch = 100 nm (calibrated)"),
                           ("fig4b_100", "Fig. 4(b) twin — etch = 100 nm (calibrated)"))
        if R.fig_exists(_tag)
    ]
    _tbl = (mo.vstack([
        mo.md("**Paper (digitized) vs twin λc at DC = 35 % — calibrated etch:**"),
        mo.ui.table(R.fig4a_paper_vs_twin_table(grid_key="etch100"),
                    pagination=False, selection=None),
    ]) if (R.sweep_available() and R.digitized_available()) else mo.md(""))
    mo.vstack([
        mo.md(
            r"""
            ### The calibrated family — Fig. 4(a)/(b) at etch = 100 nm
            The full (Λ × DC) grid re-run at the calibrated etch depth (35 sims,
            grid `etch100` in `results/sweep_results.json`; raw fields in
            `results/data/_batch_sweep100/`). In Fig. 4(a) the twin family now lands on
            the digitized paper markers — **+4…+9 nm at the design duty cycle
            (0.35)**, against +71 nm at the nominal etch. The agreement degrades
            toward high duty cycles (up to ~+40 nm at DC = 0.55): a single global
            etch-depth shift cannot capture the whole measured family, which is why
            the etch value is an explicit calibration knob, not a claimed
            measurement of the device. In Fig. 4(b) the calibrated grid's best CE
            is −1.66 dB (Λ = 690 nm, DC = 0.25–0.30 plateau), 0.2 dB below the
            nominal-etch optimum — deepening the etch trades peak CE for the
            measured λc.
            """
        ),
        (mo.hstack(_panels, widths="equal", gap=1, align="start") if _panels
         else mo.md("*(etch-100 panels absent — run `python figures/gen_fig4.py --run`)*")),
        _tbl,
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

        At the paper's nominal inputs the twin reproduces
        the **peak efficiency** ({_db(_h['twin_ce_dB_70'])} vs −1.6 dB measured —
        0.07 dB above the fabricated device, as a lossless idealization should be)
        and both **bandwidths** within the 15 % gates, with the normalization
        **cross-validated to < 0.01 dB** against a two-coupler fiber-to-fiber
        replica of the paper's actual measurement. The Fig. 4 sweeps reproduce the
        paper's qualitative claims: λc linear in the period (Fig. 4(a)) and the
        duty-cycle optimum at **DC = 0.35** for every period (Fig. 4(b)). The
        residuals are understood, not mysterious:

        - **Central wavelength (+71 nm at the nominal etch).** Governed by the etch
          depth and the slit-fill assumption, both unobservable from the paper; the
          calibrated etch = 100 nm sweep closes it to +9 nm at the design point
          (§3), and the air-slit hypothesis is testable with `--air-slits`.
        - **Peak CE (+0.07 dB above measurement).** Consistent with the
          fabrication / un-annealed-a-Si / sidewall-scattering losses the lossless
          model omits (plus the 0.03 dB of waveguide loss the paper's IL/2
          extraction folds into each coupler).
        - **Bandwidth (+8–13 %).** FDTD of a lossless uniform grating is generically
          a touch wider than the measured device.

        **Next steps:** the `--air-slits` run for the slit-fill hypothesis and the
        `--fine` grid for the shallow duty-cycle plateau. See `README.md` to run
        everything (its peak-CE comparison section holds the full normalization
        story); `validate.py` re-checks the best design (3/3 gating).
        """
    )
    return


if __name__ == "__main__":
    app.run()
