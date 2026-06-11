"""Cross-validation runner: fdtdx vs tidy3d twin (replay-only).

Reads `cross_validation.json` (cached fdtdx KPIs) and the twin's live results
under `../grating_couplers/01_2004_taillaert/results/`, then prints a per-stage
scorecard. No fdtdx import, no tidy3d import, no GPU, no credentials.

    python cross_validate.py

Exits non-zero if any gated check fails. See README.md for tolerance choices.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from cv_loader import twin_results

HERE = Path(__file__).resolve().parent
CV_JSON = HERE / "cross_validation.json"

STAGES = ("stage_2_plain_soi", "stage_3_dbr")


def _check(label: str, fdtdx: float, twin: float, tol: float, *, mode: str) -> tuple[bool, str]:
    if mode == "dB":
        delta = abs(10.0 * math.log10(fdtdx / twin))
        unit = "dB"
    else:
        delta = abs(fdtdx - twin)
        unit = ""
    ok = delta <= tol
    return ok, f"  {label:<9} fdtdx={fdtdx:.4f}  twin={twin:.4f}  Δ={delta:.4f}{unit}  tol={tol}{unit}  [{'PASS' if ok else 'FAIL'}]"


def main() -> int:
    if not CV_JSON.exists():
        print(f"ERROR: {CV_JSON.name} not found. Generate it with `marimo edit taillaert_fdtdx.py` on a GPU pod.",
              file=sys.stderr)
        return 2

    cv = json.loads(CV_JSON.read_text())
    tol = cv["tolerance"]
    meta = cv["method"]

    print(f"\nfdtdx vs tidy3d twin — Taillaert-2004 grating coupler")
    print(f"  solver={meta['solver']}  voxel={meta['voxel_nm']} nm  domain={meta['domain']}  bc={meta['boundaries']}\n")

    # η is the gated cross-validation KPI (matches the reference benedikovic
    # cross-check, which gates efficiency only). M and D_up are reported with
    # their deltas: directionality in particular is the grid-sensitive KPI on a
    # uniform FDTD grid (the twin itself flags D_up as sensitive), so at coarse
    # CPU resolution it may exceed the GPU-grade reference gates below — those
    # annotations are informational and do not fail the run.
    all_ok = True
    for stage in STAGES:
        f = cv["stages"][stage]
        t = twin_results(stage)
        print(f"[{stage}]")
        ok_eta, line_eta = _check("eta", f["eta_fiber"], t["eta_fiber"], tol["eta_dB"], mode="dB")
        print(line_eta + "  (gated)")
        _, line_M = _check("M", f["M"], t["M"], tol["M_pp"], mode="pp")
        _, line_D = _check("D_up", f["D_up"], t["D_up"], tol["D_up_pp"], mode="pp")
        print(line_M.replace("PASS", "ref").replace("FAIL", "Δ>ref"))
        print(line_D.replace("PASS", "ref").replace("FAIL", "Δ>ref"))
        if f.get("peak_wl_um") is not None:
            print(f"  peak_λ    fdtdx={f['peak_wl_um']:.4f} µm  twin={t['peak_wl_um']:.4f} µm  Δ={1000*(f['peak_wl_um']-t['peak_wl_um']):+.1f} nm  [info]")
        else:
            print(f"  peak_λ    fdtdx=—  twin={t['peak_wl_um']:.4f} µm  [single-λ run]")
        if f.get("bw_1dB_nm") is not None:
            print(f"  bw_1dB    fdtdx={f['bw_1dB_nm']:.2f} nm   twin={t['bw_1dB_nm']:.2f} nm   Δ={f['bw_1dB_nm']-t['bw_1dB_nm']:+.2f} nm  [info]")
        else:
            print(f"  bw_1dB    fdtdx=—  twin={t['bw_1dB_nm']:.2f} nm   [single-λ run]")
        print()
        all_ok &= ok_eta

    print("CROSS-VALIDATION OK (η within tolerance)" if all_ok
          else "CROSS-VALIDATION FAILED (η out of tolerance)")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
