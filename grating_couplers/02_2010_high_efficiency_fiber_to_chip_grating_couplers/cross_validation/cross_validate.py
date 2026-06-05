"""Independent cross-check: the etch-depth / material sensitivity calibration.

Replay-only by default — the six FDTD points are cached in ``calibration.json``
(regenerate with ``python gen_calibration.py``, which costs FlexCredits). This
runner re-checks, with no cloud:

  1. that opening the etch to the calibrated 100 nm lands the central wavelength
     within tolerance of the paper's measured 1530 nm (the nominal 70 nm etch is
     ~+67 nm off), and
  2. that the etch is the *dominant* knob — its |Δλc| exceeds every
     material-index variant's — so the offset is a process-depth effect, not a
     material-library choice.

    python cross_validation/cross_validate.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def main() -> int:
    cal = _load(HERE / "calibration.json")
    if not cal:
        print("!! no calibration.json — run `python cross_validation/gen_calibration.py` first.")
        return 1
    cases = {c["tag"]: c for c in cal["cases"]}
    base = cal["reference_lambda_c_nm"]

    print(f"\n{cal['title']}")
    print("=" * len(cal["title"]))
    print(f"  {'case':<18}{'change':<46}{'λc (nm)':>9}{'Δ ref':>8}{'CE (dB)':>9}")
    print("  " + "-" * 88)
    for tag, c in cases.items():
        print(f"  {tag:<18}{c['change'][:44]:<46}{c['lambda_c_nm']:>9.1f}"
              f"{c['lambda_c_nm']-base:>+8.1f}{c['ce_peak_db']:>9.2f}")

    all_ok = True
    print()
    for chk in cal.get("checks", []):
        if chk.get("result_key"):  # the calibrated-lambda_c tolerance check
            c = cases[chk["case"]]
            twin = c[chk["result_key"]]
            d = abs(twin - chk["paper_value"])
            ok = d <= chk["tolerance"]
            all_ok &= ok
            print(f"  [{'PASS' if ok else 'FAIL'}] {chk['name']}: "
                  f"twin {twin:.1f} nm vs paper {chk['paper_value']:.0f} nm "
                  f"(|Δ| {d:.1f} ≤ {chk['tolerance']:.0f} nm)")
        elif chk.get("kind") == "dominance":
            etch_d = abs(cases[chk["etch_case"]]["lambda_c_nm"] - base)
            mat_d = max(abs(cases[m]["lambda_c_nm"] - base) for m in chk["material_cases"])
            ok = etch_d > mat_d
            all_ok &= ok
            print(f"  [{'PASS' if ok else 'FAIL'}] {chk['name']}: "
                  f"|Δλc| etch = {etch_d:.1f} nm > max material knob {mat_d:.1f} nm")

    print("\n" + ("CROSS-VALIDATION OK ✓ — the λc offset is an etch-depth calibration, "
                  "material choices are bounded (≤ ~3 nm each)." if all_ok
                  else "CROSS-VALIDATION FAILED ✗"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
