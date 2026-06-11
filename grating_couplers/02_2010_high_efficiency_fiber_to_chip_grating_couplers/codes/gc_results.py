"""Loader + comparison-table builder for the reproduced Vermeulen-2010 results.

Reads the committed ``results.json`` (baseline best design), the figure-level
cached data in ``figures/``, the calibration cache in ``cross_validation/`` and
the digitized paper data in ``extras/`` to assemble paper-vs-twin tables for the
``digital_twin.py`` notebook — so the notebook stays free of any cloud calls and
renders instantly. Paper-reported values come from ``gc_specs`` (single source
of truth); twin values are read from the saved results. Nothing here recomputes
physics — see ``gc_fdtd.py`` / ``run_stage.py`` for that.

Digitized paper data
--------------------
The hand-read paper Fig. 4 marker values live in two CSVs in ``extras/``
(produced by ``extras/verify_digitization.py`` from the published figures):

  * ``fig4a_central_wavelength_vs_period.csv`` — columns
    ``duty_cycle, grating_period_nm, central_wavelength_nm``
  * ``fig4b_coupling_efficiency_vs_duty.csv`` — columns
    ``grating_period_nm, duty_cycle, coupling_efficiency_dB``

``digitized_fig4a`` / ``digitized_fig4b`` load these into per-curve dicts for the
figure overlays. If absent, the figure generators skip the paper overlay and the
notebook shows the paper image (``extras/*_img-5/6.png``) beside the twin curves.
"""

from __future__ import annotations

import json
from pathlib import Path

import common
import gc_specs as S

ROOT = Path(__file__).resolve().parent.parent  # twin root (parent of codes/)
FIGDIR = ROOT / "figures"
XVALDIR = ROOT / "cross_validation"
EXTRAS = ROOT / "extras"

RESULTS = ROOT / "results.json"
VERIFICATION = ROOT / "verification.json"
VALIDATION = ROOT / "validation.json"
SWEEP_RESULTS = ROOT / "results" / "sweep_results.json"
CALIB_RESULTS = XVALDIR / "calibration.json"
# Hand-read digitized paper Fig. 4 data (authoritative marker values, produced by
# extras/verify_digitization.py from the published figures).
DIG_FIG4A_CSV = EXTRAS / "fig4a_central_wavelength_vs_period.csv"
DIG_FIG4B_CSV = EXTRAS / "fig4b_coupling_efficiency_vs_duty.csv"

# Twin result figures (filenames the figures/gen_*.py generators write).
FIGURES = {
    "baseline_spectrum": "baseline_spectrum.png",
    "fiber_to_fiber_setup": "fiber_to_fiber_setup.png",
    "fig4a": "fig4a_lambda_vs_period.png",
    "fig4b": "fig4b_ce_vs_dc.png",
    "fig4a_100": "fig4a_lambda_vs_period_etch100.png",
    "fig4b_100": "fig4b_ce_vs_dc_etch100.png",
    "max_ce_comparison": "max_ce_comparison.png",
}
# Paper figure images (in extras/, from the paper-parsing step). The parser names
# them "<paper>_img-N.png": img-1 = Fig. 1, img-2 = Fig. 2(a) device cross-section,
# img-4 = Fig. 3 SEM, img-5 = Fig. 4(a), img-6 = Fig. 4(b).
_PAPER_IMG_PREFIX = ("2010_High-efficiency fiber-to-chip grating  couplers realized "
                     "using an advanced CMOS-compatible Silicon-On-Insulator platform_img-")
PAPER_FIGURES = {
    "fig1": _PAPER_IMG_PREFIX + "1.png",   # optimization-factor schematics
    "fig2": _PAPER_IMG_PREFIX + "2.png",   # Fig. 2(a) device cross-section (our case = (d))
    "fig3": _PAPER_IMG_PREFIX + "4.png",   # Fig. 3 bird's-eye SEM
    "fig4a": _PAPER_IMG_PREFIX + "5.png",  # measured lambda_c(Lambda) per duty cycle
    "fig4b": _PAPER_IMG_PREFIX + "6.png",  # measured CE(duty cycle) per period
}


def _load(path) -> dict:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def fig_path(tag: str) -> str:
    return str(FIGDIR / FIGURES[tag])


def fig_exists(tag: str) -> bool:
    return (FIGDIR / FIGURES[tag]).exists()


def paper_fig_path(tag: str) -> str:
    return str(EXTRAS / PAPER_FIGURES[tag])


def paper_fig_exists(tag: str) -> bool:
    return (EXTRAS / PAPER_FIGURES[tag]).exists()


def _read_csv(path) -> list[dict]:
    """Tiny stdlib CSV reader -> list of row dicts (floats where possible)."""
    import csv
    p = Path(path)
    if not p.exists():
        return []
    out = []
    with p.open() as f:
        for row in csv.DictReader(f):
            rr = {}
            for k, v in row.items():
                try:
                    rr[k] = float(v)
                except (TypeError, ValueError):
                    rr[k] = v
            out.append(rr)
    return out


def digitized_fig4a() -> dict:
    """Hand-read paper Fig. 4(a) markers -> {dc: {"period_nm":[...], "lambda_c_nm":[...]}}."""
    series: dict[float, dict] = {}
    for r in _read_csv(DIG_FIG4A_CSV):
        dc = round(float(r["duty_cycle"]), 2)
        s = series.setdefault(dc, {"period_nm": [], "lambda_c_nm": []})
        s["period_nm"].append(r["grating_period_nm"])
        s["lambda_c_nm"].append(r["central_wavelength_nm"])
    return series


def digitized_fig4b() -> dict:
    """Hand-read paper Fig. 4(b) markers -> {period_nm: {"duty_cycle":[...], "ce_db":[...]}}."""
    series: dict[int, dict] = {}
    for r in _read_csv(DIG_FIG4B_CSV):
        per = int(round(float(r["grating_period_nm"])))
        s = series.setdefault(per, {"duty_cycle": [], "ce_db": []})
        s["duty_cycle"].append(r["duty_cycle"])
        s["ce_db"].append(r["coupling_efficiency_dB"])
    return series


def digitized_available() -> bool:
    return DIG_FIG4A_CSV.exists() and DIG_FIG4B_CSV.exists()


# ── formatting helpers (guard None) ──────────────────────────────────────────
def _fmt(v, nd=2, suffix=""):
    return "—" if not isinstance(v, (int, float)) else f"{v:.{nd}f}{suffix}"


def _delta(twin, paper, nd=2):
    if not isinstance(twin, (int, float)) or not isinstance(paper, (int, float)):
        return "—"
    return f"{twin - paper:+.{nd}f}"


# ── baseline best-design comparison ──────────────────────────────────────────
def baseline_kpis() -> dict:
    """Twin KPIs at the nominal-etch baseline (from the committed results.json)."""
    return _load(RESULTS)


def calibrated_baseline() -> dict:
    """Twin KPIs at the calibrated etch=100 nm baseline: the best-design point
    (Lambda=690 nm, DC=0.35) of the 'etch100' sweep grid in
    results/sweep_results.json, if available."""
    g = _sweep_by_pd("etch100")
    return g.get((int(round(S.PERIOD * 1e3)), round(S.DUTY_CYCLE, 2)), {})


def baseline_comparison_table() -> list[dict]:
    """Headline paper-vs-twin table (peak CE, bandwidths, lambda_c) at the
    nominal 70 nm etch, with the calibrated etch=100 nm best-design point
    (from the 'etch100' sweep grid) as a side column."""
    k70 = baseline_kpis()
    kcal = calibrated_baseline()
    _c100 = "etch=100 nm (calibrated)"
    rows = [
        {"metric": "peak CE (dB)", "paper": _fmt(S.PAPER_CE_DB, 1),
         "twin etch=70 nm": _fmt(k70.get("ce_peak_db")),
         _c100: _fmt(kcal.get("ce_peak_db")),
         "Δ (70 nm)": _delta(k70.get("ce_peak_db"), S.PAPER_CE_DB)},
        {"metric": "1-dB BW (nm)", "paper": _fmt(S.PAPER_BW_1DB_NM, 0),
         "twin etch=70 nm": _fmt(k70.get("bw_1db_nm"), 1),
         _c100: _fmt(kcal.get("bw_1db_nm"), 1),
         "Δ (70 nm)": _delta(k70.get("bw_1db_nm"), S.PAPER_BW_1DB_NM, 1)},
        {"metric": "3-dB BW (nm)", "paper": _fmt(S.PAPER_BW_3DB_NM, 0),
         "twin etch=70 nm": _fmt(k70.get("bw_3db_nm"), 1),
         _c100: _fmt(kcal.get("bw_3db_nm"), 1),
         "Δ (70 nm)": _delta(k70.get("bw_3db_nm"), S.PAPER_BW_3DB_NM, 1)},
        {"metric": "central λc (nm)", "paper": _fmt(S.PAPER_LAMBDA_C_NM, 0),
         "twin etch=70 nm": _fmt(k70.get("lambda_c_nm"), 1),
         _c100: _fmt(kcal.get("lambda_c_nm"), 1),
         "Δ (70 nm)": _delta(k70.get("lambda_c_nm"), S.PAPER_LAMBDA_C_NM, 0)},
    ]
    return rows


# ── verification / validation summaries ──────────────────────────────────────
def verification_rows() -> list[dict]:
    """The paper-given inputs (source-to-code), flattened from verification.json."""
    v = _load(VERIFICATION)
    rows = []
    for group, items in v.get("inputs", {}).items():
        if not isinstance(items, dict):
            continue
        for name, spec in items.items():
            if isinstance(spec, dict) and "value" in spec:
                rows.append({
                    "group": group, "input": name,
                    "value": f"{spec['value']} {spec.get('unit', '')}".strip(),
                    "source": spec.get("source", ""),
                })
    return rows


def validation_rows() -> list[dict]:
    """Paper-vs-twin check table (code-to-reality) from validation.json."""
    val = _load(VALIDATION)
    res = _load(RESULTS)
    rows = []
    for r in common.evaluate_validation(res, val):
        verdict = "✅ PASS" if r["pass"] is True else ("❌ FAIL" if r["pass"] is False else "· info")
        rows.append({
            "check": r["check"], "twin": _fmt(r["twin"], 2), "paper": _fmt(r["paper"], 2),
            "Δ": _fmt(r["delta"], 2) if r["delta"] is not None else "—",
            "tol": "—" if r["tol"] is None else f"±{r['tol']:g}",
            "unit": r["unit"], "result": verdict,
        })
    return rows


def validation_pass_counts() -> dict:
    val = _load(VALIDATION)
    res = _load(RESULTS)
    npass = ntot = 0
    for r in common.evaluate_validation(res, val):
        if r["pass"] is not None:
            ntot += 1
            npass += int(r["pass"])
    return {"passed": npass, "total": ntot}


# ── calibration (cross-validation) ───────────────────────────────────────────
def calibration_table() -> list[dict]:
    """The etch/material sensitivity sweep that explains the +67 nm λc offset."""
    cal = _load(CALIB_RESULTS)
    base = None
    for row in cal.get("cases", []):
        if row.get("tag", "").startswith("A"):
            base = row.get("lambda_c_nm")
    rows = []
    for row in cal.get("cases", []):
        lc = row.get("lambda_c_nm")
        rows.append({
            "case": row.get("tag", ""),
            "change vs reference": row.get("change", ""),
            "λc (nm)": _fmt(lc, 1),
            "Δλc vs ref (nm)": _delta(lc, base, 1),
            "peak CE (dB)": _fmt(row.get("ce_peak_db")),
        })
    return rows


# ── Fig. 4 sweep summaries (back the paper's qualitative claims) ─────────────
def _sweep_by_pd(grid_key: str) -> dict:
    """Reindex one sweep grid -> {(period_nm, dc): kpis}."""
    sweep = _load(SWEEP_RESULTS).get(grid_key, {})
    out = {}
    for r in sweep.values():
        pp = r.get("params", {})
        out[(int(round(pp.get("period", 0) * 1e3)), round(float(pp.get("duty_cycle", 0)), 2))] = r
    return out


def fig4_trend_table(grid_key: str = "etch70") -> list[dict]:
    """λc vs grating period at DC=35% (paper Fig. 4(a): 'λc scales almost
    linearly with the grating period'). Defaults to the nominal 70 nm etch;
    pass grid_key='etch100' for the calibrated family."""
    g = _sweep_by_pd(grid_key)
    rows, prev = [], None
    for per in S.SWEEP_PERIODS_NM:
        r = g.get((per, 0.35))
        lc = r.get("lambda_c_nm") if r else None
        rows.append({
            "Λ (nm)": per, "λc (nm)": _fmt(lc, 1),
            "Δλc/ΔΛ (nm/nm)": "—" if (prev is None or lc is None) else f"{(lc - prev)/10.0:.2f}",
        })
        prev = lc
    return rows


def optimal_dc_table(grid_key: str = "etch70") -> list[dict]:
    """Locate the twin's OWN duty-cycle optimum and show how flat it is.

    All CE values are the twin's (lossless) peak CE — this table is about the
    *location* of the optimum (twin vs paper) and the twin-internal *flatness*
    around it, NOT about the twin-vs-paper CE magnitude (the lossless twin sits
    slightly above the measured device; that is the separate peak-CE check).
    The last column is the twin's own CE penalty for sitting at DC=0.35 instead of
    its best DC (so a small value = flat optimum)."""
    g = _sweep_by_pd(grid_key)
    rows = []
    for per in S.SWEEP_PERIODS_NM:
        best_dc, best_ce, ce_35 = None, None, None
        for dc in S.SWEEP_DUTY_CYCLES:
            r = g.get((per, round(dc, 2)))
            if r and r.get("ce_peak_db") is not None:
                ce = r["ce_peak_db"]
                if best_ce is None or ce > best_ce:
                    best_ce, best_dc = ce, dc
                if round(dc, 2) == 0.35:
                    ce_35 = ce
        gap = (ce_35 - best_ce) if (ce_35 is not None and best_ce is not None) else None
        rows.append({"Λ (nm)": per,
                     "twin best DC": _fmt(best_dc, 2) if best_dc is not None else "—",
                     "paper best DC": f"{S.PAPER_OPTIMAL_DC:.2f}",
                     "twin CE @ best DC (dB)": _fmt(best_ce),
                     "twin CE @ DC=0.35 (dB)": _fmt(ce_35),
                     "twin flatness: CE(0.35)−CE(best) (dB)": _fmt(gap)})
    return rows


def sweep_available() -> bool:
    return SWEEP_RESULTS.exists()


def fig4a_paper_vs_twin_table(dc: float = 0.35, grid_key: str = "etch70") -> list[dict]:
    """Per-period λc: digitized paper Fig. 4(a) vs the twin at a given duty
    cycle. At the nominal 70 nm etch the twin runs ~+70 nm above the measured
    data (the etch-depth / slit-fill assumption residual); the calibrated
    etch=100 nm family (grid_key='etch100') closes most of that offset."""
    g = _sweep_by_pd(grid_key)
    paper = digitized_fig4a().get(round(dc, 2), {})
    pmap = {int(round(p)): w for p, w in zip(paper.get("period_nm", []),
                                             paper.get("lambda_c_nm", []))}
    rows = []
    for per in S.SWEEP_PERIODS_NM:
        r = g.get((per, round(dc, 2)))
        twin = r.get("lambda_c_nm") if r else None
        pap = pmap.get(per)
        rows.append({
            "Λ (nm)": per,
            "paper λc (nm)": _fmt(pap, 0) if pap is not None else "—",
            "twin λc (nm)": _fmt(twin, 1),
            "Δ (nm)": _delta(twin, pap, 1) if (twin is not None and pap is not None) else "—",
        })
    return rows


# ── headline scalars the notebook quotes in prose ────────────────────────────
def headline() -> dict:
    k70 = baseline_kpis()
    kcal = calibrated_baseline()
    return {
        "paper_ce_dB": S.PAPER_CE_DB,
        "twin_ce_dB_70": k70.get("ce_peak_db"),
        "twin_ce_dB_100": kcal.get("ce_peak_db"),
        "paper_lambda_c_nm": S.PAPER_LAMBDA_C_NM,
        "twin_lambda_c_nm_70": k70.get("lambda_c_nm"),
        "twin_lambda_c_nm_100": kcal.get("lambda_c_nm"),
        "paper_bw_3db": S.PAPER_BW_3DB_NM,
        "twin_bw_3db_70": k70.get("bw_3db_nm"),
        "directionality_at_lc": k70.get("directionality_at_lc"),
    }
