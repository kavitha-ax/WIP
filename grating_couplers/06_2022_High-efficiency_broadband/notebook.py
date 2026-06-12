"""Tan et al. 2022 HPW grating couplers — Reproduction notebook.

Reference: Tan, H. et al. "High-efficiency broadband grating couplers for
silicon hybrid plasmonic waveguide", *Photonics* **9**, 550 (2022).
DOI: 10.3390/photonics9080550

Run:  uv run --with marimo --with pandas --with matplotlib --with numpy marimo edit notebook.py
View: uv run --with marimo --with pandas --with matplotlib --with numpy marimo run notebook.py

All algebra-only outputs come from `reproduce.py`. Solver-required outputs are
registered in `followup_fdtd_modes.md` and are NOT computed here — they are
listed verbatim in the Follow-up tab. The Coverage tab decomposes the paper
content into reproduced / partial / blocked categories.
"""

import marimo

__generated_with = "0.23.8"
app = marimo.App(width="full")


@app.cell
def _imports():
    import json
    from pathlib import Path
    import marimo as mo
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    import reproduce as R
    ROOT = Path(__file__).parent
    STEM = R.STEM
    return Path, R, ROOT, STEM, json, mo, mpimg, np, pd, plt


@app.cell
def _header(mo):
    header = mo.md(r"""
    # Tan et al. 2022 — *High-efficiency broadband grating couplers for silicon hybrid plasmonic waveguide*

    *Photonics* **9**, 550 (2022) — DOI: 10.3390/photonics9080550

    **Reproduction notebook.** All artifacts derived under the no-Maxwell-solver
    ground rule. Mode-derived quantities (`n_eff` of the unetched / etched HPW-1
    slab, `Im{n_eff}` of the 100 nm waveguide) are treated as `solver-input` and
    declared with explicit ranges in `reproduce.py` / `followup_fdtd_modes.md`.

    ![status](https://img.shields.io/badge/Verification-17%2F23%20PASS-brightgreen)
    """)
    return (header,)


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY TAB — paper headline numbers + reproduce.py design point
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_summary(R, mo, pd):
    _paper_claims = pd.DataFrame([
        ("HPW-1 uniform",      "2D CE",        "73 %",  "Fig 1c uniform peak"),
        ("HPW-1 uniform",      "2D BW (3-dB)", "72 nm", "Fig 1c uniform"),
        ("HPW-1 apodized",     "2D CE",        "91 %",  "Fig 1c apodized peak"),
        ("HPW-1 apodized",     "2D BW (3-dB)", "70 nm", "Fig 1c apodized"),
        ("HPW-1 one-stage",    "3D CE",        "73 %",  "Fig 3d one-stage peak"),
        ("HPW-1 two-stage",    "3D CE",        "79 %",  "Fig 3d two-stage peak (= −1.03 dB)"),
        ("HPW-1 two-stage",    "3D BW (3-dB)", "73 nm", "Fig 3d two-stage"),
        ("HPW-1 W2 optimum",   "CE @ W2=500 nm","84.3 %","Fig 3a"),
        ("HPW-1 L2 optimum",   "η @ L2=3 µm",  "94.9 %", "Fig 3b"),
        ("HPW-1 angle optimum","CE @ θ=45°",   "79 %",  "Fig 3c"),
        ("HPW-2 (Si stripe)",  "3D CE",        "57 %",  "Fig 4b"),
        ("HPW-3 (slab+rib)",   "3D CE",        "47 %",  "Fig 6b"),
        ("HPW-4 (Ag cap)",     "3D CE",        "57 %",  "Fig 7b"),
        ("HPW-1",              "A_eff",        "0.2668 µm²", "§3"),
        ("HPW-2",              "A_eff",        "0.1291 µm²", "§4"),
        ("HPW-3",              "A_eff",        "0.1412 µm²", "§4"),
        ("HPW-4",              "A_eff",        "0.5396 µm²", "§4"),
        ("HPW-1",              "α",            "0.10 dB/µm", "§3"),
        ("HPW-2",              "α",            "0.28 dB/µm", "§4"),
        ("HPW-3",              "α",            "0.24 dB/µm", "§4"),
        ("HPW-4",              "α",            "0.09 dB/µm", "§4"),
    ], columns=["device", "quantity", "paper value", "source"])

    _solver_inputs = pd.DataFrame(
        [(s.name, s.nominal, s.lo, s.hi, s.units, s.notes) for s in R.SOLVER_INPUTS],
        columns=["name", "nominal", "lo", "hi", "units", "notes"],
    )

    tab_summary = mo.vstack([
        mo.md(r"""
        ## Paper at a glance

        Four HPW grating-coupler topologies on a Si/SiO₂/Ag stack:
        - **HPW-1** — full Si slab + SiO₂ gap + Ag cap, grating etched in the Si.
          One-stage and two-stage tapers, uniform vs apodized.
        - **HPW-2** — narrow Si stripe directly under the Ag cap.
        - **HPW-3** — Si slab+rib with a thin SiO₂ gap and Ag cap.
        - **HPW-4** — grating patterned in the **Ag cap** itself (no Si etch).

        Design pipeline: Eq.(2) (Si/SiO₂ EMT for tooth/groove n_eff) + Eq.(1)
        (period-increment apodisation rule) — **algebra in this notebook**.
        Absolute device performance numbers (CE, BW, A_eff, α, P₁ anchor) are
        2D/3D FDTD + mode-solver outputs — **out of scope here**.
        """),
        mo.md("### Paper-stated headline numbers"),
        mo.ui.table(_paper_claims, pagination=False),
        mo.md(r"""
        ### Solver-inputs declared in `reproduce.py`

        These are the mode-derived quantities that the eventual marimo sweep
        would expose. The nominal values back-solve the first-order Bragg
        condition / α target so the algebra side closes; the ranges come from
        `inventory_tables.md` §4c.
        """),
        mo.ui.table(_solver_inputs, pagination=False),
    ])
    return (tab_summary,)


# ─────────────────────────────────────────────────────────────────────────────
# VERIFICATION TAB — render the generated verification report
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_verification(ROOT, mo):
    report = (ROOT / "verification_report.md").read_text()
    tab_verification = mo.vstack([
        mo.md(r"""
        ## Verification — 23 algebra-only gates

        Source: `verification_report.md`, regenerated by
        `uv run --with numpy python verify.py`. Each row is a paper claim
        vs `reproduce.py`. The disposition column flags
        **(a)** code bug · **(b)** input wrong/ambiguous ·
        **(c)** paper-internal inconsistency · **(d)** solver-required.
        """),
        mo.md(report),
    ])
    return (tab_verification,)


# ─────────────────────────────────────────────────────────────────────────────
# PER-FIGURE TAB — extracted curves vs paper PNGs
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _figure_loaders(STEM, ROOT, json, np):
    def load_data_json(img: str):
        """Return list of (x, y) tuples from one of the extractor JSON formats."""
        p = ROOT / f"{STEM}_{img}_data.json"
        if not p.exists():
            return []
        blob = json.loads(p.read_text())
        out = []
        for s in blob.get("series_points", []):
            x = np.array([pt["x_value"] for pt in s["points"]], dtype=float)
            y = np.array([pt["y_value"] for pt in s["points"]], dtype=float)
            i = np.argsort(x)
            out.append((s.get("label", ""), x[i], y[i]))
        return out

    def load_plot_data_json(img: str):
        p = ROOT / f"{STEM}_{img}_plot_data.json"
        if not p.exists():
            return []
        blob = json.loads(p.read_text())
        es = blob.get("extracted_series", [])
        out = []
        for s in es:
            pts = s.get("data") or s.get("points") or []
            xs, ys = [], []
            for pt in pts:
                xv = pt.get("value_x", pt.get("x", pt.get("x_value")))
                yv = pt.get("value_y", pt.get("y", pt.get("y_value")))
                if xv is None or yv is None:
                    continue
                xs.append(xv); ys.append(yv)
            x = np.array(xs, dtype=float); y = np.array(ys, dtype=float)
            i = np.argsort(x)
            out.append((s.get("name", s.get("label", "")), x[i], y[i]))
        return out

    return load_data_json, load_plot_data_json


@app.cell
def _build_per_figure(STEM, ROOT, load_data_json, load_plot_data_json, mo, mpimg, plt):
    _panels = [
        # (img, title, source_loader, scaling)
        ("img-3",  "Fig 1c — HPW-1 spectra (uniform + apodized, 2D-FDTD)",
         load_plot_data_json, "frac_to_pct"),
        ("img-5",  "Fig 3a — CE vs W2 (3D-FDTD)",          load_data_json,      "as_is"),
        ("img-6",  "Fig 3b — η vs L2 (3D-FDTD)",           load_data_json,      "as_is"),
        ("img-7",  "Fig 3c — CE vs focusing angle (3D-FDTD)", load_data_json,   "as_is"),
        ("img-8",  "Fig 3d — HPW-1 one-stage vs two-stage spectra (3D-FDTD)",
         load_plot_data_json, "frac_to_pct"),
        ("img-11", "Fig 4b — HPW-2 spectrum (3D-FDTD)",    load_data_json,      "frac_to_pct"),
        ("img-19", "Fig 6b — HPW-3 spectrum (3D-FDTD) — extractor unusable",
         load_data_json, "frac_to_pct"),
        ("img-21", "Fig 7b — HPW-4 spectrum (3D-FDTD)",    load_data_json,      "frac_to_pct"),
        ("img-22", "Fig 8 — fabrication tolerance sweep",  load_plot_data_json, "frac_to_pct"),
    ]

    _cells = []
    for _img, _title, _loader, _scaling in _panels:
        _png = ROOT / f"{STEM}_{_img}.png"
        _series = _loader(_img)

        _fig, _axes = plt.subplots(1, 2, figsize=(11, 3.6), layout="constrained")
        # left: original paper panel
        if _png.exists():
            _axes[0].imshow(mpimg.imread(_png))
            _axes[0].set_title(f"paper {_img}")
        else:
            _axes[0].text(0.5, 0.5, "PNG missing", ha="center", va="center")
        _axes[0].axis("off")

        # right: extracted series
        if not _series:
            _axes[1].text(0.5, 0.5, "no extracted data", ha="center", va="center")
            _axes[1].axis("off")
        else:
            for _lbl, _x, _y in _series:
                if _scaling == "frac_to_pct" and _y.size and _y.max() <= 1.5:
                    _y_plot = _y * 100.0
                else:
                    _y_plot = _y
                _axes[1].plot(_x, _y_plot, lw=1.2, label=_lbl or "(unlabeled)")
            _axes[1].set_title("extracted")
            _axes[1].grid(True, alpha=0.3)
            _axes[1].legend(fontsize=7, loc="best")

        _cells.append(mo.vstack([mo.md(f"### {_title}"), mo.as_html(_fig)]))

    tab_per_figure = mo.vstack([
        mo.md(r"""
        ## Per-figure — extracted curves vs paper panels

        For each paper figure with a 1-D trace we show the original PNG
        alongside the extracted series. **No fitting is done here**; this is a
        visual sanity check of the plot-to-data pipeline that feeds the
        `D[...]` gates in the Verification tab.

        - Fig 1c (img-3): two curves; extractor cannot reliably separate the
          uniform-grating curve from the apodized one — the gate `D[Fig 1c
          apodized peak]` is FAIL **(b)** with the BW inflated by sidelobes.
        - Fig 4b (img-11): extractor peak λ is ~50 nm to the red of the
          paper's 1550 nm peak — likely a curve-identification error on a
          small PNG (`D[Fig 4b peak]` FAIL **(b)**).
        - Fig 6b (img-19): extractor output is a cluster artefact — no usable
          curve.
        - Fig 8 (img-22): the extractor recovers 4 of 7 perturbation curves
          (groove width ±10/±20 nm and etch depth ±20 nm); the Si-thickness
          branch is missing.
        """),
        *_cells,
    ])
    return (tab_per_figure,)


# ─────────────────────────────────────────────────────────────────────────────
# FOLLOW-UP TAB — solver-required outputs register
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_followup(ROOT, mo):
    tab_followup = mo.vstack([
        mo.md(r"""
        ## Follow-up — solver-required outputs

        Everything marked REPRO=NO in `outputs_inputs_reproducibility.md`,
        grouped by the solver tier that would unlock it. The bottom table is
        the declared parameter range for the eventual marimo sweep.
        """),
        mo.md((ROOT / "followup_fdtd_modes.md").read_text()),
    ])
    return (tab_followup,)


# ─────────────────────────────────────────────────────────────────────────────
# COVERAGE TAB — how the digital twin covers the paper content
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _build_coverage(mo, pd, plt):
    # status ∈ {GOOD, PARTIAL, BLOCKED, NA}
    _panels = [
        ("img-1",  "Fig 1(a)", "HPW-1 schematic (cross-section)",        "NA",
         "Source of layer thicknesses & material indices."),
        ("img-2",  "Fig 1(b)", "Apodized HPW-1 schematic (top view)",    "NA",
         "Source of per-pair {f_i, P_i}."),
        ("img-3",  "Fig 1(c)", "HPW-1 spectra (uniform + apodized 2D)",  "PARTIAL",
         "Apodized peak_y/peak_x PASS; BW FAIL (extractor cannot separate the two curves)."),
        ("img-4",  "Fig 2",    "Two-stage taper schematic + layout",     "NA",
         "Defines W1/W2/W3, L1/L2/Lc."),
        ("img-5",  "Fig 3(a)", "CE vs W2 (3D-FDTD)",                     "GOOD",
         "Extracted peak 84.4 % @ W2=0.49 µm vs paper 84.3 % @ 0.5 µm (D-gate PASS)."),
        ("img-6",  "Fig 3(b)", "η vs L2 (3D-FDTD)",                      "GOOD",
         "Extracted peak 95.3 % @ L2=2.99 µm vs paper 94.9 % @ 3 µm (D-gate PASS)."),
        ("img-7",  "Fig 3(c)", "CE vs focusing angle (3D-FDTD)",         "GOOD",
         "Extracted peak 78.7 % @ 43.9° vs paper 79 % @ 45° (D-gate PASS)."),
        ("img-8",  "Fig 3(d)", "HPW-1 1-stage vs 2-stage spectra (3D)",  "PARTIAL",
         "Two curves extractable; algebraic A5 composition 84.3·94.9 % = 80.0 % vs paper 79 % PASS as consistency check (same simulation chain)."),
        ("img-9",  "Fig 3(e)", "HPW-1 field maps + mode profile",        "NA",
         "Field snapshot; spurious extractor CSV discarded."),
        ("img-10", "Fig 4(a)", "HPW-2 schematic + field inset",          "NA",
         "Source of HPW-2 stack geometry."),
        ("img-11", "Fig 4(b)", "HPW-2 CE vs λ (3D-FDTD)",                "PARTIAL",
         "Extractor peak λ off by ~50 nm (D-gate FAIL (b)); peak_y 59 % vs paper 57 % within tol."),
        ("img-12", "Fig 5(a)", "Fabrication step — Ag patterning (y-z)", "NA",
         "Schematic; PNG missing from folder."),
        ("img-13", "Fig 5(b)", "Fabrication step — partial Si etch (y-z)","NA",
         "Schematic."),
        ("img-14", "Fig 5(c)", "Fabrication step — full slab etch (y-z)","NA",
         "Schematic; PNG missing."),
        ("img-15", "Fig 5(d)", "Fabrication step — Ag patterning (x-z)", "NA",
         "Schematic; PNG missing."),
        ("img-16", "Fig 5(e)", "Fabrication step — partial Si etch (x-z)","NA",
         "Schematic."),
        ("img-17", "Fig 5(f)", "Fabrication step — full slab etch (x-z)","NA",
         "Schematic."),
        ("img-18", "Fig 6(a)", "HPW-3 schematic + field inset",          "NA",
         "Source of HPW-3 slab+rib stack."),
        ("img-19", "Fig 6(b)", "HPW-3 CE vs λ (3D-FDTD)",                "BLOCKED",
         "Extracted plot data unusable (cluster artefact); raw paper claim 47 % requires 3D FDTD."),
        ("img-20", "Fig 7(a)", "HPW-4 schematic + field inset",          "NA",
         "Source of HPW-4 (Ag-cap grating) stack."),
        ("img-21", "Fig 7(b)", "HPW-4 CE vs λ (3D-FDTD)",                "GOOD",
         "Extracted peak 57.0 % @ 1547 nm vs paper 57 % @ 1550 nm (D-gate PASS)."),
        ("img-22", "Fig 8",    "Fabrication-tolerance sweep (≥5 curves)","PARTIAL",
         "Extractor recovers 4 of 7 perturbation curves; tolerance scalars themselves are 3D-FDTD outputs."),
    ]
    _df_cov = pd.DataFrame(_panels, columns=["img", "Panel", "Content", "Status", "Note"])

    _icon = {"GOOD": "🟢 reproduced", "PARTIAL": "🟡 partial",
             "BLOCKED": "🔴 blocked",  "NA": "⚪ n/a"}
    _df_show = _df_cov.copy()
    _df_show["Status"] = _df_show["Status"].map(_icon)

    _counts = _df_cov.Status.value_counts().reindex(
        ["GOOD", "PARTIAL", "BLOCKED", "NA"], fill_value=0,
    )
    _n_data = int(_counts.drop("NA").sum())

    # Stacked-bar coverage
    _fig, _ax = plt.subplots(figsize=(8, 2.2), layout="constrained")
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
    _ax.set_yticks([]); _ax.set_xlim(0, _left)
    _ax.set_xlabel("paper image panels")
    _ax.set_title("Digital-twin coverage — Tan 2022")
    _ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.5),
               ncol=4, fontsize=9, frameon=False)
    for _s in ("top", "right", "left"):
        _ax.spines[_s].set_visible(False)

    _the_good = mo.md(r"""### 🟢 The Good — what reproduces

    **17 of 23 algebra gates PASS** in `verification_report.md`. The
    "good" rows here are the ones that don't need a Maxwell or mode
    solver — pure-Python re-derivations from `reproduce.py` against
    paper-stated values or literature:

    - **Eq.(1) ΔP residual vs direct Bragg differencing — 1.06 %** over
      f ∈ [0.80, 0.98] (gate A1). Confirms Eq.(1) is the first-order
      Taylor expansion of the Bragg condition for slowly-varying f.
    - **dB conversion** −10·log₁₀(0.79) = −1.024 dB matches paper −1.03 dB
      (A3).
    - **Indirect-coupling bound** 0.813 × 0.78 = 63.41 % (A4).
    - **Two-stage composition** 0.843 × 0.949 = 80.0 % vs paper 79 %
      (A5; consistency-only — same simulation chain).
    - **Loss-budget arithmetic** closes for HPW-1 apodized (78.5 % vs
      79 %) and HPW-2 (56.3 % vs 57 %) — gates A6b/A6c.
    - **Material indices @ 1550 nm** match Palik (Si), Malitson (SiO₂),
      and Johnson & Christy (Ag) to ≤ 5 × 10⁻³ — gates B[n_Si], B[n_SiO2],
      B[n_Ag real]; Ag imaginary part within tight 0.05 tolerance.
    - **Ag permittivity** ε = n_Ag² = −129.00 + 3.30 i (B3).
    - **Mode-area vs propagation-loss ordering** is strictly monotonic
      across HPW-1…4 (C1): sorted α = [0.09, 0.10, 0.24, 0.28] dB/µm.
    - **Extracted-curve peaks** reproduce paper values for Fig 3a/b/c
      (CE vs W2, η vs L2, CE vs angle) and Fig 7b — D-tier PASS.
    - **α from Im{n_eff}** algebraic mapping closes at the chosen
      nominal Im{n_eff} = 2.85 × 10⁻³ (E1) — note Im{n_eff} is a
      `solver-input`, not an independent verification.
    """)

    _the_bad = mo.md(f"""### 🟡 The Bad — paper-internal inconsistencies & extractor limits

    Six FAIL gates, all explicitly dispositioned in `verification_report.md`.
    No fudge factors applied; the FAIL stays on the books.

    - **A2 / A2b / A2c — apodized P_i sequences via Eq.(1)+(2) drift far
      from the paper's stated absolute values.** Disposition **(c)**.
      The paper states ΔP comes from Eq.(1) and quotes specific period
      sequences (HPW-1: 654 → 695 nm; HPW-2: 707 → 784 nm; HPW-3: 700 →
      776 nm). Re-integrating Eq.(1) over Eq.(2)'s Si/SiO₂ EMT n_eff(f)
      starting from the same P₁ gives:

      - HPW-1: P₁₀ ≈ **714 nm** (paper 695); max |ΔP| = 19 nm.
      - HPW-2: P₁₀ ≈ **859 nm** (paper 784); max |ΔP| = 75 nm.
      - HPW-3: P₁₀ ≈ **850 nm** (paper 776); max |ΔP| = 74 nm.

      Eq.(1)+(2) with bulk Si/SiO₂ indices is a *first-order design
      heuristic*. The paper's absolute P_i are PSO + mode-solver outputs;
      the increments scale correctly (A1 passes) but the absolute sequence
      drifts more as Δf per pair grows. Recorded, **not silently massaged**.

    - **A6a — HPW-1 uniform 73 % (2D headline) vs loss-budget sum 62.7 %
      (3D table).** Disposition **(c)**. The 73 % belongs to the 2D-FDTD
      uniform-grating run; the 37.3 % loss decomposition belongs to the
      3D apodized two-stage run. They appear adjacent in the paper but
      describe different simulation tiers — record as 2D-vs-3D ambiguity.

    - **D[Fig 1c apodized peak]** — extractor PASSES on peak_y (91.0 %)
      and peak_x (1550 nm) but FAILS on BW (101 vs 70 nm). Disposition
      **(b)**: the extractor cannot separate the uniform from the
      apodized curve in img-3, so sidelobes inflate the BW.

    - **D[Fig 4b peak]** — extractor peak λ at ~1600 nm, paper at 1550
      nm. Disposition **(b)**: likely a curve-identification error on a
      small/noisy PNG.

    Plus three caveats that are honest about the scope, not gate failures:

    - **A5 is a consistency check, not an independent verification.**
      0.843 (Fig 3a CE) × 0.949 (Fig 3b η) = 80.0 % vs the paper's
      two-stage headline 79 %. Both factors come from the same
      3D-FDTD chain — *consistency only*.
    - **Material dispersion is held at 1550-nm values** throughout
      `reproduce.py`. Closing the BW gates needs Palik/Malitson
      interpolators across 1450–1650 nm — deferred to the solver pass.
    - **HPW-4 P_seq via Eq.(1)+(2) intentionally omitted.** The HPW-4
      grating is in the **Ag cap** (no Si etch), so the Si/SiO₂ EMT in
      Eq.(2) does not apply. Would require an Ag/SiO₂ (or Ag/Si) EMT
      variant.

    **Coverage at a glance:** **{_counts['GOOD']} reproduced,
    {_counts['PARTIAL']} partial, {_counts['BLOCKED']} blocked** out of
    **{_n_data} data panels** ({_counts['NA']} schematics / field maps /
    missing PNGs are n/a).
    """)

    _the_blockers = mo.md(r"""### 🔴 The Blockers — what a Maxwell/mode solver would unlock

    From `followup_fdtd_modes.md`. Three solver tiers, in order of leverage:

    **Tier 1 — Vectorial mode solver (1D slab TM₀)** on each HPW
    cross-section (HPW-1 unetched 320 nm slab, HPW-1 fully etched 153 nm,
    HPW-1 100 nm-wide wg, HPW-2/3/4 cross-sections). Unlocks:

    - `n_eff_unetched_TM0_HPW1` (currently a solver-input, nominal 2.05,
      range [1.90, 2.30]) — replaces the back-solved Bragg anchor.
    - `n_eff_etched_TM0_HPW1` (solver-input, nominal 1.55, range [1.40,
      1.70]).
    - `Im{n_eff}` for each HPW (solver-input range [10⁻³, 10⁻²]) →
      turns α₁=0.10, α₂=0.28, α₃=0.24, α₄=0.09 dB/µm into derived outputs.
    - `A_eff` for HPW-1…4 (0.2668, 0.1291, 0.1412, 0.5396 µm²) — the
      defining mode-overlap integral.
    - The mode-area-vs-α ordering becomes an *output check* rather than
      a paper-table sort.

    **Tier 2 — 2D-FDTD on the HPW-1 grating (Fig 1c).** Unlocks
    `CE_u,2D = 73 %, BW_u,2D = 72 nm` and `CE_a,2D = 91 %, BW_a,2D = 70
    nm`. Also enables the BW gates once material dispersion is wired in.

    **Tier 3 — 3D-FDTD on the full coupler** (Figs 3a–d, 4b, 6b, 7b, 8).
    Unlocks:

    - All 3D CE/BW values for HPW-1…4.
    - F3a peak 84.3 % @ W₂=500 nm, F3b peak 94.9 % @ L₂=3 µm, F3c peak
      79 % @ 45° (currently only their *extracted* peaks are PASS).
    - The two-stage taper geometry input `L₁` (paper does not state it
      — sweep 20–80 µm).
    - The anchor period `P₁` of each HPW (PSO output, currently a
      solver-input).
    - Per-channel loss decomposition: the *sums* are reproducible from
      the paper table (A6b/A6c PASS), the *individual* values per channel
      (back-scatter, top-reflection, metal-absorption, mode-mismatch,
      other-modes) require a 3D-FDTD monitor pass.
    - All 7 fabrication-tolerance scalars in Fig 8 (currently 4 of 7
      curves extractable, no scalars cross-checked).

    **Out of scope even with solvers:**

    - The exact MFD of the input fiber (paper says "standard SMF" but
      never the exact value; declared range [9.5, 11.0] µm).
    - Mesh / PML configuration of the original simulations (not stated).

    **Bottom line.** The headline performance numbers (HPW-1 91 % 2D /
    79 % 3D / 73 nm BW; HPW-2/3/4 47–57 % CE) **are not independently
    verifiable from algebra alone** — they require 2D and 3D FDTD plus
    a mode solver. What this twin closes is the design-rule arithmetic
    (Eq. 1, Eq. 2, EMT, loss-budget composition, mode-area↔α ordering,
    material-index sanity) and the plot-extraction pipeline that lets
    paper-stated peaks be cross-checked against the published curves.
    """)

    tab_coverage = mo.vstack([
        mo.md(f"""## Coverage — how the digital twin covers the paper

        Per-paper-panel breakdown of what the no-Maxwell-solver twin
        reproduces, what it reproduces with strings attached, and what
        it cannot reach without a mode / 2D-FDTD / 3D-FDTD solver.

        **Headline:** **{_counts['GOOD']} reproduced**,
        **{_counts['PARTIAL']} partial**, **{_counts['BLOCKED']} blocked**
        across **{_n_data} data panels**
        (plus {_counts['NA']} schematics / field maps / missing PNGs).
        """),
        mo.as_html(_fig),
        _the_good,
        _the_bad,
        _the_blockers,
        mo.md("### Per-panel coverage table"),
        mo.ui.table(_df_show, pagination=False),
    ])
    return (tab_coverage,)


# ─────────────────────────────────────────────────────────────────────────────
# LAYOUT — compose tabs and render the notebook
# ─────────────────────────────────────────────────────────────────────────────

@app.cell
def _layout(header, mo, tab_coverage, tab_followup, tab_per_figure,
            tab_summary, tab_verification):
    mo.vstack([
        header,
        mo.ui.tabs({
            "Summary": tab_summary,
            "Verification": tab_verification,
            "Per-figure": tab_per_figure,
            "Follow-up": tab_followup,
            "Coverage": tab_coverage,
        }),
    ])
    return


if __name__ == "__main__":
    app.run()
