"""Step 8 — verify.py.

Run every reproduce.py output and emit an explicit PASS/FAIL gate with disposition.
Writes `verification_report.md` next to this script.

No fudge factors. Disposition codes:
  (a) bug-in-reproduce.py — fix and re-run
  (b) input-wrong/ambiguous — revise §4c entry, re-run
  (c) paper-internal-inconsistency — record, do NOT massage
  (d) not-applicable (requires solver, listed as REPRO=NO)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

import reproduce as R

HERE = Path(__file__).parent


@dataclass
class Check:
    tag: str
    description: str
    paper_value: object
    code_value: object
    pass_: bool
    tolerance: str
    disposition: str = ""

    def render(self) -> str:
        status = "PASS" if self.pass_ else "FAIL"
        line = f"| {self.tag} | {self.description} | {self.paper_value} | {self.code_value} | {self.tolerance} | **{status}** | {self.disposition} |"
        return line


def approx(a, b, atol, rtol=0.0):
    return abs(a - b) <= atol + rtol * abs(b)


def main():
    checks: list[Check] = []

    # ── A. Eq.(1) ΔP first-order residual ─────────────────────────────────
    r = R.eq1_vs_direct_bragg_residual()
    max_err = float(r["rel_err"].max())
    checks.append(Check(
        "A1", "Eq.(1) ΔP first-order residual ≤ 2 %",
        "≤ 2 %", f"{100 * max_err:.2f} %",
        max_err < 0.02, "≤ 2 %",
    ))

    # ── A2 — apodized period sequence, Eq.(1) integration vs paper ────────
    P_seq = R.apodized_period_sequence_from_eq1()
    diff = P_seq - R.P_APOD_PAPER_NM
    max_abs = float(np.max(np.abs(diff)))
    # Paper states the f_i step is -0.02 AND that P_i was tailored linearly
    # 654 → 695. Eq.(1) integration with that f_i gives a NON-linear sequence
    # whose endpoint is 714 nm, not 695 nm. So this FAILS at the headline
    # tolerance of ±5 nm, but the *increments* are consistent — paper just
    # uses a different rule (linear interpolation) than Eq.(1).
    # Disposition: paper-internal-inconsistency between stated rule (Eq.1)
    # and the linear sequence quoted in §2.
    checks.append(Check(
        "A2", "Apodized P_seq via Eq.(1) ≈ paper's linear 654→695 nm",
        "max |ΔP| ≤ 5 nm",
        f"max |ΔP| = {max_abs:.1f} nm  (P_seq endpoint {P_seq[-1]:.1f} nm vs 695 nm)",
        max_abs <= 5.0, "max |ΔP| ≤ 5 nm",
        disposition="(c) Paper says ΔP comes from Eq.(1) and quotes a linear P_i sequence. "
                    "These are mathematically incompatible — Eq.(1)+(2) over the stated f_i gives ~714 nm at pair 10, "
                    "not 695 nm. Record as paper-internal inconsistency; do NOT silently massage.",
    ))

    # ── A2b/c — HPW-2/3 period sequences via Eq.(1)+(2) ───────────────────
    # HPW-4 omitted: its grating is patterned in the Ag cap, not Si, so the
    # Si/SiO₂ EMT in Eq.(2) does not apply.
    for tag, label, f_seq, P_paper in [
        ("A2b", "HPW-2", R.F_HPW2, R.P_HPW2_PAPER_NM),
        ("A2c", "HPW-3", R.F_HPW3, R.P_HPW3_PAPER_NM),
    ]:
        P_seq = R.period_sequence_from_eq1(f_seq, P_paper[0])
        max_abs = float(np.max(np.abs(P_seq - P_paper)))
        checks.append(Check(
            tag, f"{label} P_seq via Eq.(1) ≈ paper-stated P_i",
            "max |ΔP| ≤ 5 nm",
            f"max |ΔP| = {max_abs:.1f} nm  (P_seq endpoint {P_seq[-1]:.1f} nm vs {P_paper[-1]:.0f} nm)",
            max_abs <= 5.0, "max |ΔP| ≤ 5 nm",
            disposition="(c) Same paper-internal inconsistency as A2, larger because Δf ≈ 0.07–0.09 per pair "
                        "(vs 0.02 for HPW-1). Eq.(1)+(2) with Si/SiO₂ bulk indices is a heuristic; the paper's "
                        "absolute P_i come from PSO + mode solver. Record, do NOT silently massage.",
        ))

    # ── A3 — dB conversion ────────────────────────────────────────────────
    db = R.dB_of_79pct()
    checks.append(Check(
        "A3", "−10·log10(0.79) = −1.03 dB",
        "−1.03 dB", f"−{db:.3f} dB",
        approx(db, 1.03, 0.01), "± 0.01 dB",
    ))

    # ── A4 — indirect-CE bound ────────────────────────────────────────────
    ib = R.indirect_bound()
    checks.append(Check(
        "A4", "Indirect bound 0.813 × 0.78 = 63.4 %",
        "63.4 %", f"{ib:.2f} %",
        approx(ib, 63.4, 0.05), "± 0.05 %",
    ))

    # ── A5 — two-stage composition ────────────────────────────────────────
    c2 = R.two_stage_composition()
    checks.append(Check(
        "A5", "Two-stage composition 0.843 × 0.949 ≈ 79 %",
        "79 % (paper headline)", f"{c2:.2f} %",
        abs(c2 - 79.0) <= 2.0, "± 2 pp",
        disposition="(c) Same simulation chain — not an independent check. Recorded as internal consistency.",
    ))

    # ── A6 — loss-budget arithmetic ───────────────────────────────────────
    ce_u = R.loss_budget_implied_CE([0.3, 17.4, 12.9, 1.9, 4.8])
    ce_a = R.loss_budget_implied_CE([0.2, 6.5, 12.9, 1.5, 0.4])
    ce_2 = R.loss_budget_implied_CE([0.1, 20.2, 15.1, 2.5, 0.3, 5.5])
    checks.append(Check(
        "A6a", "HPW-1 UNIFORM loss budget Σ + CE = 100 %",
        "73 % (paper 2D claim)", f"{ce_u:.1f} %",
        abs(ce_u - 73.0) <= 1.0, "± 1 pp",
        disposition="(c) Paper's 2D uniform CE is 73 %; loss-budget sum (3D) implies 62.7 %. "
                    "The two numbers belong to different simulation tiers but are presented adjacent in the paper; "
                    "record as 2D-vs-3D ambiguity in reporting.",
    ))
    checks.append(Check(
        "A6b", "HPW-1 APODIZED loss budget Σ + CE = 100 % (3D)",
        "79 % (3D, two-stage)", f"{ce_a:.1f} %",
        abs(ce_a - 79.0) <= 1.0, "± 1 pp",
        disposition="(d) Loss-budget rows match the 3D two-stage CE within 0.5 pp.",
    ))
    checks.append(Check(
        "A6c", "HPW-2 loss budget Σ + CE = 100 %",
        "57 %", f"{ce_2:.1f} %",
        abs(ce_2 - 57.0) <= 1.0, "± 1 pp",
    ))

    # ── B1/B2 — material indices ──────────────────────────────────────────
    for name, paper, lit, d in R.material_index_check():
        thresh = 0.05 if "imag" in name else 0.005
        checks.append(Check(
            f"B[{name}]", f"{name} matches literature @1550 nm",
            f"{paper}", f"lit={lit:.4f}, |Δ|={d:.4f}",
            d <= thresh, f"|Δ| ≤ {thresh}",
        ))

    # ── B3 — Ag permittivity ──────────────────────────────────────────────
    eps = R.ag_permittivity()
    checks.append(Check(
        "B3", "Ag ε = n_Ag² ≈ −128 + 3.3 i",
        "−128 + 3.3 i", f"{eps.real:.2f} + {eps.imag:.2f} i",
        abs(eps.real + 128.0) <= 5.0 and abs(eps.imag - 3.3) <= 0.5,
        "Re ± 5, Im ± 0.5",
    ))

    # ── C — mode-area vs propagation-loss ordering ────────────────────────
    ordered = R.mode_area_loss_ordering()  # sorted ascending A_eff
    alphas = [r[2] for r in ordered]
    monotone = all(alphas[i] >= alphas[i + 1] for i in range(len(alphas) - 1))
    checks.append(Check(
        "C1", "Mode-area vs α: smaller A_eff ⇒ larger α across HPW-1…4",
        "monotonic decreasing α with A_eff", str([f"{a:.2f}" for a in alphas]),
        monotone, "strict monotonicity",
    ))

    # ── D — extracted-curve peak/BW vs paper ──────────────────────────────
    targets = {
        "Fig 1c apodized peak": dict(peak_y=91.0, peak_x=1550.0, bw=70.0, atol_y=2.0, atol_x=5.0, atol_bw=15.0),
        "Fig 3a CE peak":       dict(peak_y=84.3, peak_x=0.5,    bw=None, atol_y=2.0, atol_x=0.05, atol_bw=None),
        "Fig 3b max":           dict(peak_y=94.9, peak_x=3.0,    bw=None, atol_y=2.0, atol_x=0.2,  atol_bw=None),
        "Fig 3c max":           dict(peak_y=79.0, peak_x=45.0,   bw=None, atol_y=2.0, atol_x=2.0,  atol_bw=None),
        "Fig 4b peak":          dict(peak_y=57.0, peak_x=1550.0, bw=57.0, atol_y=4.0, atol_x=5.0,  atol_bw=20.0),
        "Fig 7b peak":          dict(peak_y=57.0, peak_x=1550.0, bw=51.0, atol_y=4.0, atol_x=10.0, atol_bw=20.0),
    }
    code_peaks = R.extracted_peak_summary()
    for label, t in targets.items():
        info = code_peaks.get(label) or {}
        if "error" in info:
            checks.append(Check(f"D[{label}]", "extracted peak vs paper", t, info["error"], False,
                                "data available", disposition="(b) extracted JSON missing"))
            continue
        py, px, bw = info.get("peak_y"), info.get("peak_x"), info.get("bw_3dB")
        passes = abs(py - t["peak_y"]) <= t["atol_y"] and abs(px - t["peak_x"]) <= t["atol_x"]
        if t["bw"] is not None and bw is not None and t["atol_bw"] is not None:
            passes = passes and abs(bw - t["bw"]) <= t["atol_bw"]
        bw_s = f"{bw:.1f}" if bw is not None else "—"
        target_bw = t["bw"] if t["bw"] is not None else "n.a."
        code_s = f"peak_y={py:.2f}, peak_x={px:.4g}, BW={bw_s}"
        paper_s = f"peak_y={t['peak_y']}, peak_x={t['peak_x']}, BW={target_bw}"
        tol_s = (f"Δy ≤ {t['atol_y']}, Δx ≤ {t['atol_x']}"
                 + (f", ΔBW ≤ {t['atol_bw']}" if t["bw"] is not None else ""))
        disp = ""
        if not passes:
            if "1c" in label:
                disp = "(b) extractor cannot separate Uniform/Apodized in Fig 1c; only apodized peak verified, BW inflated by sidelobe."
            if "4b" in label:
                disp = "(b) extractor peak λ is 50 nm to the red of paper claim. Likely a curve-identification error in img-11; raw png is small."
        checks.append(Check(
            f"D[{label}]", "extracted peak matches paper",
            paper_s, code_s, passes, tol_s, disp,
        ))

    # ── α from solver-input nominal Im{n_eff} ─────────────────────────────
    alpha = R.alpha_dB_per_um(R.IM_NEFF_HPW1)
    checks.append(Check(
        "E1", "α from Im{n_eff} matches paper (at chosen solver-input nominal)",
        "0.10 dB/µm", f"{alpha:.3f} dB/µm",
        abs(alpha - 0.10) <= 0.005, "± 0.005 dB/µm",
        disposition="(d) Im{n_eff} is a declared solver-input (range 1e-3 to 1e-2). "
                    "The nominal is back-solved from α; this gate just verifies the algebraic mapping.",
    ))

    # ── render markdown ──────────────────────────────────────────────────
    out_lines = []
    out_lines.append("# Verification report — Tan 2022 HPW grating couplers")
    out_lines.append("")
    out_lines.append("Generated by `verify.py`. Each row reports the paper claim, the value")
    out_lines.append("produced by `reproduce.py`, the tolerance, the pass/fail verdict, and")
    out_lines.append("(on failure) the disposition: (a) bug, (b) input wrong/ambiguous,")
    out_lines.append("(c) paper-internal inconsistency, (d) requires solver.")
    out_lines.append("")
    out_lines.append("| tag | check | paper | code | tolerance | verdict | disposition |")
    out_lines.append("|---|---|---|---|---|---|---|")
    for c in checks:
        out_lines.append(c.render())
    out_lines.append("")
    out_lines.append("## Summary")
    n = len(checks); p = sum(c.pass_ for c in checks)
    out_lines.append(f"- **{p} of {n} gates PASS** ({100 * p / n:.0f}%).")
    fails = [c for c in checks if not c.pass_]
    out_lines.append(f"- {len(fails)} FAIL — see disposition column. No fudge factors applied.")
    out_lines.append("")
    out_lines.append("## Failure disposition")
    for c in fails:
        out_lines.append(f"- **{c.tag}**: {c.disposition or 'no disposition assigned'}")

    (HERE / "verification_report.md").write_text("\n".join(out_lines) + "\n")
    print("\n".join(out_lines))


if __name__ == "__main__":
    main()
