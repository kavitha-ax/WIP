import marimo

__generated_with = "0.23.6"
app = marimo.App(width="medium")


@app.cell
def _():
    import os
    import sys

    _codes = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codes")
    if _codes not in sys.path:
        sys.path.insert(0, _codes)

    import marimo as mo

    import gc_results as R
    import gc_schematic as SCH
    import gc_specs as S

    # analytic apodization seed (stage 1) — period from phase matching, no GA chirp
    SEED = [0.609, 0.0, 0.80, 6.09, 5.2, S.T_BOX, S.ETCH_DEPTH]

    def pair(paper_tag, twin_tag, w=380):
        """Paper figure (left) vs twin reproduction (right), side by side."""
        _left = mo.vstack([mo.md("**Paper**"),
                           mo.image(R.paper_fig_path(paper_tag), width=w) if R.paper_fig_exists(paper_tag)
                           else mo.md("_paper crop unavailable_")])
        _right = mo.vstack([mo.md("**Twin**"),
                            mo.image(R.fig_path(twin_tag), width=w) if R.fig_exists(twin_tag)
                            else mo.md("_twin figure unavailable_")])
        return mo.hstack([_left, _right], widths="equal", gap=1, align="start")

    def twin_img(twin_tag, w=460):
        return mo.image(R.fig_path(twin_tag), width=w) if R.fig_exists(twin_tag) \
            else mo.md("_twin figure unavailable_")

    return R, SCH, SEED, mo, pair, twin_img


@app.cell
def _(R, mo):
    _h = R.headline()
    _c = R.validation_pass_counts()
    mo.md(
        rf"""
        # Taillaert 2004 — compact broadband SOI grating coupler (digital twin)

        Digital-twin reproduction of **D. Taillaert, P. Bienstman, R. Baets,
        "Compact efficient broadband grating coupler for silicon-on-insulator
        waveguides," *Opt. Lett.* 29(23), 2749 (2004).**

        This notebook is the paper-level **summary + verification + validation** view.
        Each design stage has its own folder (`stage_0…stage_3`) with a
        `verification.json` (paper inputs), a `validation.json` (expected outputs +
        tolerances), and a `run_stage.py` runner. All numbers and figures here are
        **loaded from committed results** — the notebook runs **no** simulations.

        **Headline.** The flagship apodized coupler with a 2-pair DBR reaches
        **{_h['dbr_eta_pct']:.1f}%** fiber coupling (paper {_h['paper_dbr_pct']:.0f}%);
        plain SOI reaches **{_h['plain_eta_pct']:.1f}%** (paper {_h['paper_plain_pct']:.0f}%).
        **{_c['passed']}/{_c['total']} validation checks pass** — every quantity is
        gated against the paper with a stated tolerance and its Δ reported.

        > Verification = *"are we solving the equations right?"* (source-to-code).
        > Validation = *"are we solving the right equations?"* (code-to-reality).
        """
    )
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Overview — the physics and the decoupled-2D method

    The reported efficiencies are the endpoint of the paper's **decoupled 2-D**
    workflow (axes: $y$ = vertical stack, $z$ = propagation, $x$ = invariant).
    The fiber coupling factorises into three **independent** terms — multiply,
    never chain:

    $$\eta_\text{fiber} = D_\text{up}\,\cdot\,M\,\cdot\,\xi,\qquad \xi = 0.97$$

    | symbol | meaning |
    |---|---|
    | $M$ | overlap of the upward near field with the tilted fiber Gaussian ($z$ only) |
    | $D_\text{up}=P_\text{up}/(P_\text{up}+P_\text{dn})$ | upward directionality ($y$) |
    | $\xi=0.97$ | lateral 3D→2D correction (12 µm strip, $x$) |

    **Flow of information** (mirrors the raw `theoretical_results.ipynb`):
    stage 0 (slab $n_\text{eff}$ + the ~80% uniform ceiling) → stage 1 (apodize
    $\alpha(z)$ → period + groove synthesis, ~75% seed) → stage 2 (GA → plain SOI,
    $M$~97%, $\eta$~61%) → stage 3 (+ 2-pair DBR → $D_\text{up}$~98%, $\eta$~92%).
    """)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Device — annotated cross-section (paper convention)
    """)
    return


@app.cell
def _(SCH):
    SCH.device_schematic(with_dbr=False, title="SOI grating coupler (cross-section)")
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md("## Verification summary (source-to-code inputs)"),
        mo.ui.table(R.verification_summary_rows(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md("## Validation summary (code-to-reality; paper vs twin)\n"
              "Every quantity is checked against the paper with a stated tolerance; Δ is reported."),
        mo.ui.table(R.validation_summary_rows(), pagination=False, selection=None),
        mo.md("### Overall fiber-efficiency progression"),
        mo.ui.table(R.progression_rows(), pagination=False, selection=None),
    ])
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Stage 0 — slab $n_\text{eff}$, 2-D reduction, and the uniform-grating ceiling

    Before any apodization we validate the three points: the slab effective index, the field separability that justifies the 2-D treatment, and the efficiency ceiling of a *uniform* grating that motivates apodization.
    """)
    return


@app.cell
def _(mo, twin_img):
    mo.vstack([
        mo.md(
            r"""
            ### 0-1 Slab effective index vs etch depth — dispersion relation vs mode solve

            The 2-D reduction rests on the SOI **slab** mode. We solve the fundamental
            TE guided mode of the three-layer asymmetric slab (Si core between the top
            index-matching oxide and the BOX) from the standard dispersion relation

            $$\kappa\,d = m\pi + \arctan\!\frac{\gamma_\text{top}}{\kappa} + \arctan\!\frac{\gamma_\text{box}}{\kappa},\qquad
            \kappa = k_0\sqrt{n_\text{core}^2-n_\text{eff}^2},\;\; \gamma_i = k_0\sqrt{n_\text{eff}^2-n_i^2}.$$

            The same relation gives the **etched** regions ($d = t_\text{Si}-\text{etch}$),
            which sets the grating-region average index used for phase matching (stage 1).
            We check the analytic $n_\text{eff}(\text{etch})$ against a vectorial 2-D mode
            solve — they agree across the whole etch range (the small absolute offset from
            the paper's 2.831 is the $n_\text{Si}=3.476$ vs $\sim3.458$ modeling choice).
            """
        ),
        twin_img("neff", w=460),
    ])
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md(
            r"""
            ### 0-2 3-D → 2-D reduction (Fig. 2) — separating the field

            Because the strip is far wider than thick, the mode separates,
            $\psi(x,y)\approx\psi_1(x)\,\psi_2(y)$: the fully-vectorial **12 µm strip**
            quasi-TE$_0$ index equals the 1-D **slab** index (twin Δ ≈ 0.001; paper 2.8302
            vs 2.8309). That justifies solving the coupler as a 2-D $(y,z)$ problem and
            folding the lateral $x$-dependence into the constant $\xi=0.97$. The map below
            shows the 2-D mode with its two 1-D marginal cuts $E_x(x)$ and $E_x(y)$.
            """
        ),
        pair("fig2", "strip_mode", w=420),
    ])
    return


@app.cell
def _(mo, twin_img):
    mo.vstack([
        mo.md(
            r"""
            ### 0-3 Uniform-grating coupling ceiling (~80%)

            **Phase matching (Bragg).** First-order radiation into the top oxide at angle
            $\theta$ fixes the period,

            $$k_0\bar n_\text{eff} - \tfrac{2\pi}{\Lambda} = k_0 n_\text{clad}\sin\theta
            \;\Rightarrow\; \Lambda = \frac{\lambda_0}{\bar n_\text{eff} - n_\text{clad}\sin\theta},
            \quad \bar n_\text{eff}=f\,n_\text{unetch}+(1-f)\,n_\text{etch}.$$

            **Ceiling.** A *uniform* grating leaks a constant $\alpha$, so its radiated
            field is a one-sided exponential $f(z)=\sqrt{2\alpha}\,e^{-\alpha z}$ — which can
            never perfectly match the fiber **Gaussian** $G(z)=\Big(\tfrac{2}{\pi}\Big)^{1/4}\!
            \frac{1}{\sqrt{w_0}}\,e^{-(z-z_0)^2/w_0^2}$. The best power overlap
            (paper Eq. 2, $z$ only) is
            $$\eta=\Big|\int_0^\infty f(z)\,G(z)\,dz\Big|^2,$$
            maximized over $\alpha$ and the beam center; it tops out at **~80%** near
            $\alpha w_0\approx0.69$. This gap is exactly what apodization (stage 1) removes.
            """
        ),
        twin_img("uniform_ceiling", w=620),
    ])
    return


@app.cell
def _(mo):
    mo.md(r"""
    # Stage 1 — apodization design (analytic seed)

    To radiate a **Gaussian** instead of an exponential, the leakage $\alpha(z)$ must
    rise along the grating. This stage builds the analytic seed and measures how close
    it already is to the fiber Gaussian (paper: ~75% before optimization).
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ### 1-1 · Theoretical leakage profile $\alpha(z)$ (paper Eq. 3)

    Energy conservation $\frac{dP}{dz}=-2\alpha(z)P(z)$ with radiated density
    $2\alpha(z)P(z)=G^2(z)$ and remaining power $P(z)=1-\int_0^z G^2$ gives the paper's
    Eq. (3):
    $$2\alpha(z)=\frac{G^2(z)}{1-\int_0^z G^2(t)\,dt}.$$
    $G$ is normalized over its full extent ($\int_{-\infty}^\infty G^2=1$), so a small
    leading tail is never captured and $\alpha(z)$ **rises, peaks near the grating end,
    then falls** (paper Fig. 3: $\alpha_\text{max}\approx0.37\,\mu m^{-1}$ near $z\approx10.7\,\mu m$).
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ### 1-2 · Mapping $\alpha(z)$ → groove duty cycle

    For a unit-cell grating of fixed etch depth, the first-order radiation strength
    scales with the **1st Fourier harmonic** of the tooth/groove index step, so the
    leakage follows a $\sin^2$ duty-cycle law (peaking at 50% duty):
    $$\alpha(f)=\alpha_\text{max}\sin^2(\pi f)\;\Longrightarrow\;
    f_\text{groove}(z)=\frac{1}{\pi}\arcsin\!\sqrt{\frac{\alpha(z)}{\alpha_\text{max}}},$$
    clamped to the **30 nm** minimum groove and quantized to **5 nm**. The demo below
    reproduces the $\sin^2$ law, the required **physical** leakage $\alpha(z)$ (note the
    factor of $\tfrac12$, so $\alpha_\text{max}\approx0.34\,\mu m^{-1}$ — the value the etch
    depth is chosen to reach), and the resulting duty $f(z)$.
    """)
    return


@app.cell
def _(twin_img):
    twin_img("apodization_demo", w=720)
    return


@app.cell
def _(SCH, SEED, mo):
    mo.vstack([
        mo.md("### 1-3 · Candidate geometry and apodization profile *before* optimization\n"
              "The duty-cycle inversion gives the seed grating below (uniform period, "
              "20 grooves, smallest 30 nm)."),
        SCH.device_schematic(with_dbr=False, params=SEED,
                             title="Candidate plain-SOI grating (analytic apodization seed)"),
    ])
    return


@app.cell
def _(mo, twin_img):
    mo.vstack([
        mo.md(
            r"""
            The four curves below are the analytic seed **before optimization**: the ideal
            Gaussian $G^2(z)$, the captured fraction $\int_0^z G^2$, the theoretical
            $\alpha(z)$, and the **simulated** as-radiated $G^2(z)$ from the seed FDTD. The
            simulated beam is roughly Gaussian but with a curved phase front, so its overlap
            is only **~69%** (paper ~75%, pre-optimization) — Eq. 3 is an approximate starting
            point for a short grating. The genetic algorithm (stage 2) corrects the phase
            front and lifts the overlap to ~97%; the *post-optimization* Fig. 3 reproduction
            is shown there.
            """
        ),
        twin_img("apod_seed", w=480),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            # Stage 2 — plain-SOI coupler (genetic-algorithm optimization)

            A genetic algorithm refines the apodized design to maximize the 2-D fiber
            coupling $\eta_{2D}=D_\text{up}\,M$ at $\lambda_0$. We optimize **five** parameters
            — period, **linear chirp**, $\alpha_\text{max}$, beam center $z_0$, design waist
            $w_{0d}$ — while **fixing the etch depth (100 nm)** and **BOX thickness (925 nm)**.
            Assuming a *linearly chirped* period (rather than 20 independent groove + 19 spacing
            widths as in the paper) collapses the search space; the chirp supplies the
            phase-front correction that lifts the overlap 75% → 97%. The 2-D bare-Si substrate
            caps $D_\text{up}\approx58\%$, so the plain-SOI peak lands a little under the paper's
            61% (recovered by the DBR in stage 3).
            """
        ),
        mo.md("**Optimized parameters and validated KPIs:**"),
        mo.ui.table(R.design_summary_rows("stage_2_plain_soi"), pagination=False, selection=None),
    ])
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md(
            r"""
            ### Fig. 3 reproduction (after optimization)

            This is the paper's **Fig. 3** — the apodization measured on the *optimized*
            coupler. Four curves: the optimized target Gaussian $G^2(z)$, the captured
            fraction $\int_0^z G^2$, the theoretical $\alpha(z)$, and the **simulated**
            as-radiated $G^2(z)$ of the GA-optimized design. After optimization the simulated
            beam tracks the Gaussian (overlap $M\approx97\%$, vs the ~69% seed in stage 1).
            """
        ),
        pair("fig3", "apodization", w=420),
        mo.md(
            r"""
            **Note that:** 
            - the $G^2(z)$ curve in the original Fig 3 has wrong magnitudes or wrong
            normalizations for $G^2(z)$. 
            - With the desired output Gaussian beam with mfd of 5.2 microns, the optimal
            leakage factor is not around 0.37 but arouond 0.33. However, via grid searching
            on $w_0$ and $z_0$, fixing $z_0=6$, we found when $w_0=4.9$, the optimal 
            $\alpha\approx 0.374$. 
            """
        )
    ])
    return


@app.cell
def _(R, SCH):
    SCH.device_schematic(with_dbr=False, params=R.results("stage_2_plain_soi")["best_params"],
                         title="Optimized plain-SOI coupler")
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md("### Coupling spectrum + 1 dB bandwidth (Fig. 4, dashed)"),
        pair("fig4", "plain_spectrum", w=420),
    ])
    return


@app.cell
def _(R, mo):
    mo.vstack([
        mo.md(
            r"""
            # Stage 3 — SOI + 2-pair DBR

            The plain-SOI coupler loses ~40% downward. The paper recovers it with a **2-pair
            Si/SiO₂ quarter-wave distributed Bragg reflector** below the BOX: each layer is a
            quarter wave thick — Si $\lambda_0/4n_\text{Si}\approx111$ nm, SiO₂
            $\lambda_0/4n_\text{box}\approx268$ nm — so the reflected lobe adds back **in
            phase**, and the BOX acts as a phase spacer. The same 5-parameter design is
            re-optimized with the reflector, lifting $D_\text{up}$ to ~98% and the fiber
            coupling to **92%** ($0.92 = 0.98\cdot0.97\cdot M$).
            """
        ),
        mo.md("**Optimized parameters and validated KPIs:**"),
        mo.ui.table(R.design_summary_rows("stage_3_dbr"), pagination=False, selection=None),
    ])
    return


@app.cell
def _(R, SCH):
    SCH.device_schematic(with_dbr=True, params=R.results("stage_3_dbr")["best_params"],
                         title="Optimized SOI + 2-pair DBR coupler")
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md("### Coupling spectrum + 1 dB bandwidth (Fig. 4, solid)"),
        pair("fig4", "dbr_spectrum", w=420),
    ])
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md(r"### $E_x$ field of the optimized coupler (Fig. 5)"),
        pair("fig5", "field", w=500),
    ])
    return


@app.cell
def _(mo, pair):
    mo.vstack([
        mo.md("### Robustness to etch depth (Fig. 6)\n"
              "The optimized DBR design is re-simulated at **90 / 100 / 110 nm** etch with "
              "every other parameter held fixed: the peak stays ~constant while the band shifts."),
        pair("fig6", "etch", w=420),
    ])
    return


if __name__ == "__main__":
    app.run()
