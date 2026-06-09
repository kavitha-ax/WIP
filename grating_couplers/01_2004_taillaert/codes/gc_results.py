"""gc_results.py — load committed results -> notebook comparison tables.

Used in: ``digital_twin.py`` (all stages). Reads each ``results/<stage>.json`` plus
the per-stage ``verification.json`` / ``validation.json``, and assembles the
paper-vs-twin verification + validation summaries and the headline numbers, so
the notebook renders instantly with **no** cloud calls / no tidy3d. Paper-reported
values come from ``gc_specs.PAPER`` (single source of truth); twin values from the
saved results. Nothing here recomputes physics.
"""

from __future__ import annotations

import json
from pathlib import Path

import common
import gc_specs as S

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
EXTRAS_FIG = ROOT / "extras" / "figures"

STAGES = ["stage_0_uniform", "stage_1_apodized", "stage_2_plain_soi", "stage_3_dbr"]
STAGE_LABEL = dict(S.STAGE_ORDER)

# twin figures (results/) and their paper-figure counterparts (extras/figures/).
TWIN_FIG = {
    "neff": "fig_neff.png",
    "uniform_ceiling": "fig_uniform_ceiling.png",
    "strip_mode": "fig2_strip_mode.png",
    "apodization_demo": "apodization_demo.png",
    "apod_seed": "fig_apod_seed.png",
    "apodization": "fig3_apodization.png",
    "plain_spectrum": "fig4_plain_spectrum.png",
    "dbr_spectrum": "fig4_dbr_spectrum.png",
    "field": "fig5_field.png",
    "etch": "fig6_etch_tolerance.png",
}
PAPER_FIG = {
    "fig1": "fig_01.png", "fig2": "fig_02.jpeg", "fig3": "fig_03.png",
    "fig4": "fig_04.png", "fig5": "fig_05.jpeg", "fig6": "fig_06.png",
}


def _load(path) -> dict:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def results(stage) -> dict:
    return _load(RES / f"{stage}.json")


def fig_path(tag) -> str:
    return str(RES / TWIN_FIG[tag])


def fig_exists(tag) -> bool:
    return (RES / TWIN_FIG.get(tag, "")).exists()


def paper_fig_path(tag) -> str:
    return str(EXTRAS_FIG / PAPER_FIG[tag])


def paper_fig_exists(tag) -> bool:
    return (EXTRAS_FIG / PAPER_FIG.get(tag, "")).exists()


def markdown_table(rows: list[dict]) -> str:
    """Render rows as Markdown so marimo can typeset inline LaTeX in cells."""
    if not rows:
        return "_No data._"

    headers = list(rows[0].keys())

    def _md_cell(value) -> str:
        return str(value).replace("|", "\\|").replace("\n", "<br>")

    lines = [
        "| " + " | ".join(_md_cell(header) for header in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_md_cell(row.get(header, "")) for header in headers) + " |")
    return "\n".join(lines)


# ── validation summary (paper vs twin, all stages) ──────────────────────────
def validation_summary_rows() -> list[dict]:
    rows = []
    for st in STAGES:
        d = ROOT / st
        val = _load(d / "validation.json")
        res = results(st)
        for r in common.evaluate_validation(res, val):
            mark = "PASS" if r["pass"] else ("FAIL" if r["pass"] is False else "—")
            rows.append({
                "stage": STAGE_LABEL.get(st, st),
                "check": r["check"],
                "unit": r["unit"],
                "paper": _num(r["paper"], r["unit"]),
                "twin": _num(r["twin"], r["unit"]),
                "Δ": "—" if r["delta"] is None else f"{r['delta']:+.2f}",
                "tol": "—" if r["tol"] is None else f"±{r['tol']}",
                "result": mark,
            })
    return rows


def validation_pass_counts() -> dict:
    passed = total = 0
    for st in STAGES:
        val = _load(ROOT / st / "validation.json")
        for r in common.evaluate_validation(results(st), val):
            if r["pass"] is not None:
                total += 1
                passed += int(bool(r["pass"]))
    return {"passed": passed, "total": total}


# ── verification summary (source-to-code inputs; shared constants) ──────────
def verification_summary_rows() -> list[dict]:
    g = [
        ("Si core thickness", f"{S.T_SI*1e3:.0f}", "nm", "paper"),
        ("top oxide thickness", f"{S.T_TOP*1e3:.0f}", "nm", "paper (index-matching, ≥1 µm)"),
        ("BOX thickness", f"{S.T_BOX*1e3:.0f}", "nm", "paper (optimized)"),
        ("etch depth", f"{S.ETCH_DEPTH*1e3:.0f}", "nm", "paper Fig. 6"),
        ("n_Si / n_top / n_box", f"{S.N_SI} / {S.N_TOP} / {S.N_BOX}", "-", "paper"),
        ("design wavelength", f"{S.LAMBDA0}", "µm", "paper"),
        (r"fiber tilt $\theta$", f"{S.THETA_DEG}", "deg", "paper (in top oxide)"),
        ("fiber MFD", f"{S.MFD}", "µm", "paper"),
        ("number of grooves", f"{S.N_GROOVES}", "-", "paper (20 grooves + 19 spacings)"),
        ("minimum groove width", f"{S.MIN_GROOVE*1e3:.0f}", "nm", "paper (fab limit)"),
        (r"lateral correction $\xi$", f"{S.XI}", "-", "paper (12 µm strip)"),
    ]
    return [{"input": k, "value": v, "unit": u, "source": s} for k, v, u, s in g]


# ── optimized-design summary (printed in the stage-2/3 notebook cells) ──────
def design_summary_rows(stage: str) -> list[dict]:
    """Optimized parameter vector + key KPIs for a FDTD stage (2 or 3)."""
    r = results(stage)
    p = r.get("best_params", [])
    rows = [{"quantity": lab, "value": f"{v:.3f}", "paper": ""} for lab, v in zip(S.PARAM_LABELS, p)]
    paper = S.PAPER.get(stage, {})
    for key, lab, paperval in [("M", r"overlap $M$ (%)", paper.get("M_pct")),
                               ("D_up", r"directionality $D_{\mathrm{up}}$ (%)", paper.get("D_up_pct")),
                               ("peak_eta", r"fiber $\eta$ peak (%)", paper.get("eta_pct"))]:
        v = r.get(key)
        rows.append({"quantity": lab,
                     "value": "—" if v is None else f"{v*100:.1f}",
                     "paper": "—" if paperval is None else f"{paperval:.0f}"})
    return rows


# ── headline numbers ────────────────────────────────────────────────────────
def headline() -> dict:
    s2, s3 = results("stage_2_plain_soi"), results("stage_3_dbr")
    return {
        "plain_eta_pct": (s2.get("peak_eta") or 0) * 100,
        "plain_M_pct": (s2.get("M") or 0) * 100,
        "plain_Dup_pct": (s2.get("D_up") or 0) * 100,
        "dbr_eta_pct": (s3.get("peak_eta") or 0) * 100,
        "dbr_M_pct": (s3.get("M") or 0) * 100,
        "dbr_Dup_pct": (s3.get("D_up") or 0) * 100,
        "dbr_bw_nm": s3.get("bw_1dB_nm"),
        "paper_plain_pct": S.PAPER["stage_2_plain_soi"]["eta_pct"],
        "paper_dbr_pct": S.PAPER["stage_3_dbr"]["eta_pct"],
    }


def progression_rows() -> list[dict]:
    """Overall fiber-efficiency progression (paper vs twin) across the stages."""
    rows = []
    s2, s3 = results("stage_2_plain_soi"), results("stage_3_dbr")
    for label, twin, paper in [
        ("plain SOI (Fig. 4 dashed)", s2.get("peak_eta"), S.PAPER["stage_2_plain_soi"]["eta_pct"]),
        ("SOI + 2-pair DBR (Fig. 4 solid)", s3.get("peak_eta"), S.PAPER["stage_3_dbr"]["eta_pct"]),
    ]:
        tw = None if twin is None else twin * 100
        rows.append({"configuration": label,
                     r"paper $\eta$ (%)": f"{paper:.0f}",
                     r"twin $\eta$ (%)": "—" if tw is None else f"{tw:.1f}",
                     r"$\Delta$ (pp)": "—" if tw is None else f"{tw - paper:+.1f}"})
    return rows


def _num(v, unit):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)
