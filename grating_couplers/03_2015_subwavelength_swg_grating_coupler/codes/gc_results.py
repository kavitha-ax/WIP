"""Loader + comparison-table builder for the reproduced Benedikovic-2015 results.

Reads the committed per-stage ``results.json`` files and the figure-level cached
data in ``figures/`` and assembles paper-vs-twin comparison tables for the
``digital_twin.py`` notebook, which therefore stays free of any cloud calls and
renders instantly. Paper-reported values come from ``gc_specs.STAGES`` (single
source of truth); twin values are read from the saved results. Nothing here
recomputes physics — see ``gc_fdtd.py`` / the stage runners for that.
"""

from __future__ import annotations

import json
from pathlib import Path

import common
import gc_specs as S

ROOT = Path(__file__).resolve().parent.parent  # twin root (parent of codes/)
FIGDIR = ROOT / "figures"

# Stage subfolders, in paper order (dir name -> short label for tables).
STAGE_ORDER = [
    ("stage_0_nswg", "0 · n_SWG synthesis"),
    ("stage_1_uniform_10deg", "1 · uniform 10°"),
    ("stage_2_uniform_27deg", "2 · uniform 27°"),
    ("stage_3_apodized_no_mirror", "3 · apodized (no mirror)"),
    ("stage_4_apodized_mirror", "4 · apodized + mirror"),
]

# Per-stage single-wavelength results (full_kpis at lambda0 = 1550 nm).
STAGE_RESULTS = {
    "uniform_10deg": ROOT / "stage_1_uniform_10deg" / "results.json",
    "uniform_27deg": ROOT / "stage_2_uniform_27deg" / "results.json",
    "apodized_no_mirror": ROOT / "stage_3_apodized_no_mirror" / "results.json",
    "apodized_mirror": ROOT / "stage_4_apodized_mirror" / "results.json",
}
NSWG_RESULTS = ROOT / "stage_0_nswg" / "results.json"
SPECTRA_RESULTS = FIGDIR / "spectra_results.json"
BLUESHIFT_RESULTS = FIGDIR / "blueshift_results.json"

# Result figures, keyed by a short tag (used by the notebook to embed them).
# Filenames match what the figures/gen_*.py generators write.
FIGURES = {
    "fig2a": "fig2a_map.png",
    "fig2b": "fig2b_updown.png",
    "fig3a_map": "fig3a_map.png",
    "fig3a_curves": "fig3a_curves.png",
    "fig3b": "fig3b_ce.png",
    "blueshift": "blueshift.png",
}


# Paper figure crops (extracted from the paper PDF), in extras/figures/.
PAPER_FIGDIR = ROOT / "extras" / "figures"
PAPER_FIGURES = {
    "fig1": "fig1.png",      # device schematic (side + top view)
    "fig2a": "fig2a.png",    # P_up(t_BOX, theta) map
    "fig2b": "fig2b.png",    # up/down spectra (uniform 10/27)
    "fig3a": "fig3a.png",    # apodization optimization surface
    "fig3b": "fig3b.png",    # CE(lambda), four configs
    "fig4": "fig4.png",      # measured CE + SEM images
}


def _load(path) -> dict:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def fig_path(tag: str) -> str:
    return str(FIGDIR / FIGURES[tag])


def paper_fig_path(tag: str) -> str:
    """Absolute path to a cropped paper figure in extras/figures/."""
    return str(PAPER_FIGDIR / PAPER_FIGURES[tag])


def paper_fig_exists(tag: str) -> bool:
    return (PAPER_FIGDIR / PAPER_FIGURES[tag]).exists()


def fig_exists(tag: str) -> bool:
    return (FIGDIR / FIGURES[tag]).exists()


# ── helpers ──────────────────────────────────────────────────────────────────
def _fmt(v, nd=2, suffix=""):
    return "—" if v is None else f"{v:.{nd}f}{suffix}"


def _delta(twin, paper, nd=2):
    if twin is None or paper is None:
        return "—"
    return f"{twin - paper:+.{nd}f}"


# ── tables ───────────────────────────────────────────────────────────────────
def stage_comparison_table() -> list[dict]:
    """Master paper-vs-twin table across the four design stages. The stage-4
    eta uses the LITERAL 10-nm Al (deliberately over-pessimistic; the defensible
    robust-mirror value is in the mirror-modeling table)."""
    rows = []
    order = ["uniform_10deg", "uniform_27deg", "apodized_no_mirror", "apodized_mirror"]
    short = {
        "uniform_10deg": "1 · uniform 10°",
        "uniform_27deg": "2 · uniform 27°",
        "apodized_no_mirror": "3 · apodized (no mirror)",
        "apodized_mirror": "4 · apodized + mirror",
    }
    for key in order:
        st = S.STAGES[key]
        k = _load(STAGE_RESULTS[key])
        eta_twin_db = k.get("eta_dB")
        eta_twin_pct = (k.get("eta_total") or 0) * 100 if k.get("eta_total") is not None else None
        rows.append({
            "Stage": short[key],
            "θ pap/twin (°)": f"{_fmt(st.theta_deg, 0)} / {_fmt(k.get('theta_deg'), 1)}",
            "η paper (dB)": _fmt(st.eta_db_paper),
            "η twin (dB)": _fmt(eta_twin_db),
            "Δη (dB)": _delta(eta_twin_db, st.eta_db_paper),
            "η paper (%)": _fmt(st.eta_pct_paper, 1),
            "η twin (%)": _fmt(eta_twin_pct, 1),
            "P_up pap/twin (%)": f"{_fmt(st.p_up_paper, 0)} / {_fmt((k.get('P_up') or 0)*100, 0)}",
            "overlap pap/twin (%)": f"{_fmt(st.overlap_paper, 0)} / {_fmt((k.get('overlap') or 0)*100, 0)}",
        })
    return rows


def bandwidth_table() -> list[dict]:
    """Peak CE, peak wavelength and 3-dB bandwidth from the spectra study."""
    spec = _load(SPECTRA_RESULTS)
    label = {
        "uniform_10deg": "uniform 10°", "uniform_27deg": "uniform 27°",
        "apodized": "apodized (no mirror)", "apodized_mirror": "apodized + mirror",
    }
    rows = []
    for key, lab in label.items():
        r = spec.get(key, {})
        rows.append({
            "Configuration": lab,
            "peak CE (dB)": _fmt(r.get("peak_eta_dB")),
            "peak CE (%)": _fmt((r.get("peak_eta") or 0) * 100, 1),
            "peak λ (nm)": _fmt(r.get("peak_wl_nm"), 0),
            "3-dB BW (nm)": _fmt(r.get("bw_3dB_nm"), 0),
        })
    return rows


def blueshift_table() -> list[dict]:
    """Fabrication-bias blue shift: peak wavelength vs hole-width bias."""
    meas = _load(BLUESHIFT_RESULTS)
    if not meas:
        return []
    base = meas.get("0.0", {}).get("peak_wl_nm")
    rows = []
    for bias in ("0.0", "7.0", "14.0"):
        r = meas.get(bias, {})
        pk = r.get("peak_wl_nm")
        rows.append({
            "hole bias (nm)": _fmt(float(bias), 0),
            "peak λ (nm)": _fmt(pk, 0),
            "shift vs nominal (nm)": _delta(pk, base, 0),
            "peak CE (dB)": _fmt(r.get("peak_eta_dB")),
            "overlap (%)": _fmt((r.get("overlap0") or 0) * 100, 0),
        })
    return rows


def nswg_table() -> list[dict]:
    """Stage-0 n_SWG synthesis: the closed-form methods bracket ~1.5–2.8; the
    operational 2.40 is the value that reproduces the longitudinal diffraction."""
    z = _load(NSWG_RESULTS)
    if not z:
        return []
    m = z.get("synthesis_methods", {})
    return [
        {"quantity": "bulk Rytov EMT (E ∥ layers)", "value": _fmt(m.get("rytov0_parallel"), 2),
         "note": "≈ 2.81 — over-estimates (Λ_SWG/λ ≈ 1/3 is near-wavelength); upper bracket"},
        {"quantity": "vertically-confined slab (EMT core → 220-nm TE mode)",
         "value": _fmt(m.get("slab_confined_of_emt_core"), 2),
         "note": "≈ 2.18 — closest closed-form to 2.40; the ~0.2 residual is the "
                 "F-EEM-vs-slab-mode method spread"},
        {"quantity": "perpendicular / microstructure-TE branch", "value": _fmt(m.get("microstructure_te"), 2),
         "note": "≈ 1.6 — cross-layer confinement value; a documented failure mode "
                 "(NOT what sets the longitudinal diffraction). Lower bracket"},
        {"quantity": "operational n_SWG (this twin)",
         "value": f"{z.get('operational_n_SWG', S.N_SWG_UNIFORM):.2f}",
         "note": "the value used downstream — bracketed by the methods above and "
                 "pinned by the radiation angle (Λ_z=718 nm → 10.5° in stage 1)"},
    ]


def mirror_table() -> list[dict]:
    """Stage-4 mirror modeling — why the literal 10-nm Al is over-pessimistic."""
    s4 = _load(STAGE_RESULTS["apodized_mirror"])
    mm = s4.get("mirror_models", {})
    rows = []
    order = [("literal_10nm_Al", "literal 10-nm Al (as nominally written)"),
             ("robust_50nm_Al", "robust Al (~50 nm, near-lossless)"),
             ("PEC_lossless", "PEC (lossless upper bound)"),
             ("paper_FDTD", "paper (F-EEM / FDTD)"),
             ("measured", "measured device")]
    for key, lab in order:
        m = mm.get(key, {})
        rows.append({
            "mirror model": lab,
            "CE (dB)": _fmt(m.get("eta_dB")),
            "P_up (%)": _fmt(m.get("P_up_pct"), 0) if m.get("P_up_pct") is not None else "—",
            "verdict": m.get("verdict", ""),
        })
    return rows


def verification_summary_rows() -> list[dict]:
    """One row per stage: the key paper-given inputs (source-to-code rubric),
    pulled straight from each stage's verification.json."""
    rows = []
    for name, label in STAGE_ORDER:
        v = _load(ROOT / name / "verification.json")
        sp = v.get("sim_params", {})
        builder = sp.get("builder", "—")
        is_apodized = builder in ("apodized", "apodized_mirror_variants")
        has_mirror = builder == "apodized_mirror_variants" or sp.get("add_mirror", False)
        uses_dcz = builder in ("uniform", "apodized", "apodized_mirror_variants")
        if builder == "uniform":
            geom = f"Λ_z={sp['period_um']*1e3:.0f} nm, n_SWG={sp['n_swg']:.2f}, NP={sp.get('n_periods', 25)}"
            if sp.get("add_mirror"):
                geom += ", +Al mirror"
        elif is_apodized:
            pl = sp.get("period_lengths", [])
            nsw = sp.get("nswg_trench", [])
            geom = (f"Λ_z {pl[0]*1e3:.0f}→{pl[9]*1e3:.0f} nm (tail {pl[-1]*1e3:.0f}), "
                    f"n_SWG {nsw[0]:.2f}→{nsw[9]:.2f}, NP={len(pl)}")
            if has_mirror:
                geom += ", +Al mirror (10/50 nm + PEC variants)"
        elif builder == "modesolver":
            geom = "lateral SWG mode solve (local)"
        else:
            geom = builder
        method = "TE mode solve" if builder == "modesolver" else "2-D longitudinal FDTD"
        rows.append({
            "Stage": label,
            "method": method,
            "key inputs (paper-given)": geom,
            "DC_z": f"{sp.get('dc_z', 0.55):.2f} (Si-tooth fill)" if uses_dcz else "—",
            "reference": v.get("reference", "").split(",")[-1].strip(),
        })
    return rows


def validation_summary_rows() -> list[dict]:
    """Flat paper-vs-twin check table across all stages (the code-to-reality
    comparison). ``result`` is PASS / FAIL / info (informational, non-gating)."""
    rows = []
    for name, label in STAGE_ORDER:
        val = _load(ROOT / name / "validation.json")
        res = _load(ROOT / name / "results.json")
        for r in common.evaluate_validation(res, val):
            verdict = "✅ PASS" if r["pass"] is True else ("❌ FAIL" if r["pass"] is False else "· info")
            rows.append({
                "Stage": label,
                "check": r["check"],
                "twin": _fmt(r["twin"], 2),
                "paper": _fmt(r["paper"], 2),
                "Δ": _fmt(r["delta"], 2) if r["delta"] is not None else "—",
                "tol": "—" if r["tol"] is None else f"±{r['tol']:g}",
                "unit": r["unit"],
                "result": verdict,
            })
    return rows


def validation_pass_counts() -> dict:
    """Gating pass/total across all stages (for the headline)."""
    npass = ntot = 0
    for name, _ in STAGE_ORDER:
        val = _load(ROOT / name / "validation.json")
        res = _load(ROOT / name / "results.json")
        for r in common.evaluate_validation(res, val):
            if r["pass"] is not None:
                ntot += 1
                npass += int(r["pass"])
    return {"passed": npass, "total": ntot}


def headline() -> dict:
    """A few scalars the notebook quotes in prose."""
    s4 = _load(STAGE_RESULTS["apodized_mirror"])
    return {
        "flagship_eta_dB_literal": s4.get("eta_dB"),
        "flagship_eta_dB_robust": s4.get("robust_mirror", {}).get("eta_dB"),
        "paper_eta_dB": S.STAGES["apodized_mirror"].eta_db_paper,
        "paper_measured_dB": -0.69,
    }
