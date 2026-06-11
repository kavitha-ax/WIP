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

    FLAGSHIP = S.STAGES["apodized_mirror"]

    def pair(paper_tag, twin_tag, w=380):
        """Paper figure (left) vs twin reproduction (right), side by side."""
        return mo.hstack(
            [
                mo.vstack([mo.md("**Paper**"), mo.image(R.paper_fig_path(paper_tag), width=w)]),
                mo.vstack([mo.md("**Twin (this reproduction)**"), mo.image(R.fig_path(twin_tag), width=w)]),
            ],
            widths="equal", gap=1, align="start",
        )

    return FLAGSHIP, R, S, SCH, mo, pair


@app.cell
def _(R, mo):
    _h = R.headline()
    _c = R.validation_pass_counts()
    # Defensive formatting: a partial run / stale cache may leave a value None;
    # show "n/a" rather than crashing the cell on a None.__format__(".2f").
    def _db(v):
        return f"{v:.2f} dB" if isinstance(v, (int, float)) else "n/a"
    _robust, _paper, _meas = (_db(_h["flagship_eta_dB_robust"]),
                              _db(_h["paper_eta_dB"]), _db(_h["paper_measured_dB"]))
    mo.md(
        rf"""
        # Benedikovic 2015 — subwavelength SWG grating coupler (digital twin)

        Digital-twin reproduction of **D. Benedikovic *et al.*, "Subwavelength index
        engineered surface grating coupler with sub-decibel efficiency for 220-nm
        silicon-on-insulator waveguides," *Opt. Express* 23(17), 22628 (2015)**
        (DOI 10.1364/OE.23.022628).

        This notebook is the paper-level **summary + verification + validation**
        view. Each design stage has its own folder (`stage_0…stage_4`) with a
        `verification.json` (paper inputs), a `validation.json` (expected outputs +
        tolerances) and a `run_stage.py` runner. All numbers and figures here are
        **loaded from committed results** — the notebook runs **no** simulations.

        **Headline.** The flagship apodized coupler with a backside mirror
        reproduces to **{_robust}** (robust mirror) against the paper's predicted
        **{_paper}** and the measured **{_meas}** — sub-decibel, as titled. Across
        the four design stages, **{_c['passed']}/{_c['total']} gating validation
        checks pass**.

        > Verification = *“are we solving the equations right?”* (source-to-code).
        > Validation = *“are we solving the right equations?”* (code-to-reality).
        > Both summaries are below.
        """
    )
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ## Overview — the physics and the decoupled-2D method

        The reported efficiencies are **not** a single 3-D FDTD number; they are
        the endpoint of the paper's *decoupled* two-step method, which this twin
        follows faithfully:

        1. **Lateral synthesis (stage 0).** Each subwavelength-grating (SWG)
           trench — Si pillars separated by air holes of width *G* at sub-pitch
           Λ_SWG = 450 nm — is homogenized to a single scalar index **n_SWG**.
           Larger holes → lower n_SWG; this is the apodization knob.
        2. **Longitudinal solve, 2-D (stages 1–4).** The coupler becomes a 1-D
           grating along the propagation axis, alternating
           `[SWG trench (n_SWG) | Si tooth]`, solved in 2-D. (The solver uses its
           own internal axes — propagation = x, vertical = z; the paper draws
           propagation = z, vertical = y, see Fig. 1. Same geometry, relabeled.)
           Every trench is a homogeneous block.

        **Flow of information.** stage 0 → `n_SWG` → stage 1 (θ=10°, the BOX
        reflection is *out of phase* → −5.3 dB) → stage 2 (re-point to θ=27°,
        reflection *in phase* → −2.6 dB, no mirror) → stage 3 (apodize the beam
        toward the fiber Gaussian → −1.92 dB) → stage 4 (+ backside Al mirror
        recycles the down-power → sub-decibel).

        **Key equations (reproduced symbolically, not curve-fit):**

        | equation | role |
        |---|---|
        | $n_c\sin\theta = n_{\rm eff} - \lambda/\Lambda_z$ | phase matching (sets θ) |
        | $n_{\rm TE}^2 = f\,n_{\rm Si}^2 + (1-f)\,n_{\rm air}^2$ | Rytov EMT (context bound on n_SWG) |
        | $\Lambda_{\rm SWG} < \lambda/(2 n_{\rm eff})$ | back-reflection Bragg bound |

        **Conventions that are easy to get wrong (and were):** period phase is
        `[trench | tooth]` (trench first; the grating ends on Si); DC_z = 0.55 is
        the Si-**tooth** fill fraction (not the gap); n_SWG = 2.40 is the
        *operational* index — bracketed by the synthesis methods (perpendicular
        ~1.6 → vertically-confined slab ~2.2 → bulk EMT ~2.8) and pinned by the
        radiation angle.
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
            Every geometry / material / source input below is paper-given (or an
            explicitly-marked, FDTD-validated convention). Each stage's full input
            rubric lives in its `verification.json`; this is the at-a-glance view.
            """
        ),
        mo.ui.table(R.verification_summary_rows(), pagination=False, selection=None),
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
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            **The device (flagship: apodized + backside Al mirror).**
            Air | Si grating (220 nm) | BOX (3 µm) | Al mirror | air, after a backside
            membrane etch. The grating is `SWG | Si | SWG | …`, ending on a Si tooth.
            Paper Fig. 1 (axes: z = propagation, y = vertical, x = lateral width):
            """
        ),
        mo.image(R.paper_fig_path("fig1"), width=720,
                 caption="Paper Fig. 1 — (a) side view, (b) top view."),
    ])
    return


@app.cell
def _(FLAGSHIP, SCH, mo):
    mo.vstack([
        mo.md(r"""**Twin schematic** of the same device (drawn from `gc_specs`):"""),
        SCH.fig_fig1a_sideview(FLAGSHIP),
    ])
    return


@app.cell
def _(R, mo):
    mo.md(
        r"""
        **Stage 0 — synthesizing n_SWG.** The single most consequential parameter.
        The closed-form synthesis methods **bracket** it (perpendicular branch
        ~1.6 → vertically-confined slab ~2.2 → bulk EMT ~2.8); no single recipe
        lands exactly on 2.40 (the paper underspecifies it). The operational
        **n_SWG = 2.40** is pinned by the radiation angle (Λ_z = 718 nm → 10.5° in
        stage 1) and reproduces the up/down directionality. The naive
        microstructure-TE solve (~1.6) is the cross-layer confinement value and
        must **not** be used directly.
        """
    )
    return


@app.cell
def _(R, mo):
    mo.ui.table(R.nswg_table(), pagination=False, selection=None)
    return


@app.cell
def _(SCH):
    SCH.fig_nswg_synthesis()
    return


@app.cell
def _(mo):
    mo.md(r"""**Stage 3/4 apodization chirp** (n_SWG and Λ_z both chirp; θ held at 27°):""")
    return


@app.cell
def _(FLAGSHIP, SCH):
    SCH.fig_apodization_chirp(FLAGSHIP)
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
    mo.vstack([
        mo.md(
            r"""
            ### Stage-by-stage scorecard (paper vs twin), single-λ KPIs at 1550 nm
            Δη is the headline accuracy metric. **The stage-4 η here is the literal
            10-nm-Al film and is deliberately over-pessimistic** — see the
            mirror-modeling table for the defensible −0.9 dB.
            """
        ),
        mo.ui.table(R.stage_comparison_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    _c = R.validation_pass_counts()
    mo.vstack([
        mo.md(
            rf"""
            ### Full validation check table
            Every check from every stage's `validation.json`, compared to the
            committed `results.json`. **{_c['passed']}/{_c['total']} gating checks
            pass**; `info` rows are informational (non-gating) and document
            modeling subtleties (the n_SWG synthesis bracket, the literal-10 nm
            mirror outlier, the measured-vs-simulated peak).
            """
        ),
        mo.ui.table(R.validation_summary_rows(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ### Fig. 2(a) — the BOX-thickness × angle map
        Upward power P_up(t_BOX, θ) for the uniform coupler. The tilted
        Fabry–Pérot fringes are the BOX/substrate cavity; the operating point sits
        on a high-P_up band at **(t_BOX = 3 µm, θ = 27°)**. Twin matches the paper at
        both operating points: **39 % @ 10°, 69 % @ 27°**.
        """
    )
    return


@app.cell
def _(pair):
    pair("fig2a", "fig2a")
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ### Fig. 2(b) — up/down spectra of the two uniform designs
        Diffraction efficiency split into upward and substrate-bound power for the
        10° and 27° uniform couplers across the band.
        """
    )
    return


@app.cell
def _(pair):
    pair("fig2b", "fig2b")
    return


@app.cell
def _(R, mo, pair):
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 3(a) — apodization optimization surface (no mirror)
            Coupling efficiency over **(number of apodized periods N_a, SWG-index
            range)**, plotted as the paper does it (CE in dB, red = best). The twin
            reproduces the **peak value** (−1.93 dB / 64.1 % vs the paper's
            −1.92 dB / 64.3 %). The twin's surface maximum is at a *different*
            location (N_a = 20, range [2.80→1.80]) than the paper's chosen optimum
            (N_a = 10, [2.80→2.20]), but the two points differ by only **0.11 dB**
            (twin: −1.93 vs −2.05 dB) — the homogenized model does not resolve the
            location sharply.
            """
        ),
        pair("fig3a", "fig3a_map"),
        mo.image(R.fig_path("fig3a_curves"), width=720,
                 caption="Twin, curve view — each curve a fixed SWG-index range."),
    ])
    return


@app.cell
def _(R, mo, pair):
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 3(b) — coupling-efficiency spectra of all four configurations
            CE(λ) for uniform-10°, uniform-27°, apodized (no mirror), and apodized +
            mirror. Curves order worst → best exactly as the paper, and the peaks
            fall near the design wavelength (1550–1557 nm in the twin; see the table).
            The 3-dB bandwidths (67–71 nm) are a touch wider than the measured 60 nm,
            as expected for FDTD vs a fabricated device.
            """
        ),
        mo.ui.table(R.bandwidth_table(), pagination=False, selection=None),
        pair("fig3b", "fig3b"),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            ### Stage 4 — modeling the backside mirror honestly
            Aluminium's skin depth at 1550 nm is ≈ 8 nm, so a **literal** 10-nm film
            is only ~1.2 δ thick and genuinely ~7 % lossy (−1.27 dB) — an
            over-pessimistic outlier. The *fabricated* device was measured at
            −0.69 dB, i.e. it behaves as a **robust, near-lossless mirror** (~−0.9 dB
            in the twin). That is the defensible reproduction.
            """
        ),
        mo.ui.table(R.mirror_table(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo, pair):
    mo.vstack([
        mo.md(
            r"""
            ### Measurement comparison — the fabrication-bias blue shift
            The measured peak sits at **1535 nm**, not the 1550-nm design — a ~7-nm
            fabrication bias toward larger holes lowers n_SWG and blue-shifts the CE
            peak. Applying that bias as an n_SWG shift (fiber facet angle fixed)
            reproduces a blue shift of the right sign and magnitude. Simulated and
            measured peaks are kept as **distinct** outputs (not fitted). Left:
            paper Fig. 4 (measured CE; panels b–d are SEM/optical images, out of
            scope). Right: the twin's bias study.
            """
        ),
        mo.ui.table(R.blueshift_table(), pagination=False, selection=None),
        pair("fig4", "blueshift"),
    ])
    return


@app.cell
def _(mo):
    mo.md(
        r"""
        ---
        ## 3 · Summary & known limitations

        **Progression (paper → twin), overall fiber-chip CE:**
        −5.3 → −2.6 → −1.92 → −0.67 dB (paper) vs
        **−5.11 → −2.44 → −2.03 → −0.91 dB** (twin, robust mirror). Per-stage |Δη|
        is **0.19 / 0.16 / 0.11 / 0.24 dB** — every stage within the ±0.5 dB
        tolerance, and the qualitative story is fully reproduced.

        **Residuals are understood, not mysterious:**

        - **Homogenization limit.** Λ_SWG = 450 nm is *above* the back-reflection
          Bragg bound (= λ/(2 n_eff) ≈ 323 nm at n_eff = 2.40), so the real SWG is
          not deeply subwavelength. The explicit-microstructure cross-check shows
          **~36 % back-reflection** that an isotropic scalar n_SWG — the paper's
          method *and* this twin — cannot capture (the paper reports ~6 %
          back-reflection into the waveguide). The same limit makes the Fig. 3(a)
          surface max and the paper's chosen optimum indistinguishable to 0.11 dB.
        - **Method spread.** n_SWG = 2.40 reproduces the radiation angle (10.5° vs
          10°) and the efficiency (−5.11 vs −5.3 dB) within tolerance, but no single
          closed-form synthesis lands exactly on 2.40 (it is bracketed 1.5–2.8) —
          an effective-index-method vs FDTD spread, consistent with the per-stage Δη.
        - **Mirror idealization.** The nominal 10-nm Al film is only ~1.2 power skin
          depths thick (δ ≈ 8 nm) and absorbs 7.6 % of the energy (−1.27 dB); the
          fabricated device measured −0.69 dB, i.e. behaved as a robust near-lossless
          mirror, so the robust ~50-nm result (−0.91 dB) is the defensible twin value.

        **Independent cross-check.** A second FDTD engine (fdtdx, JAX/GPU) reproduces
        all four stages within ±0.3 dB (max |Δ| = 0.29 dB) — see `cross_validation/`.
        The explicit-microstructure run there exposes the ~36 % back-reflection the
        homogenized method misses.

        See `README.md` for how to run everything; `validate.py` re-checks every
        stage in one shot and `cross_validation/cross_validate.py` the cross-tool
        agreement.
        """
    )
    return


if __name__ == "__main__":
    app.run()
