"""Independent cross-validation: fdtdx (JAX/GPU) vs tidy3d vs paper.

This is deliberately a SEPARATE runner from the per-stage validation so the
cross-tool comparison is not re-run / re-shown every time the main twin is
validated. It is replay-only by default — the fdtdx numbers are cached in
``cross_validation.json`` because the fdtdx run needs a GPU pod (see
``swg_gc_fdtdx.py`` for the live, parametrized notebook that produced them).

    python cross_validate.py

For each stage it checks that the fdtdx efficiency agrees with the primary
tidy3d twin (read live from ``../stage_*/results.json`` when available) and with
the paper, within the FDTD method spread (±0.5 dB).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def _tidy3d_eta(stage: str, fallback: float) -> float:
    """Pull the tidy3d twin's efficiency live from the stage results (so this
    cross-check tracks the primary twin), falling back to the cached value."""
    r = _load(ROOT / stage / "results.json")
    if stage == "stage_4_apodized_mirror":
        return r.get("robust_mirror", {}).get("eta_dB", fallback)
    return r.get("eta_dB", fallback)


def main() -> int:
    cv = _load(HERE / "cross_validation.json")
    print(f"\n{cv['title']}")
    print("=" * len(cv["title"]))
    hdr = f"  {'stage':<28}  {'fdtdx':>7}  {'tidy3d':>7}  {'paper':>7}  {'|Δ tidy3d|':>10}  {'|Δ paper|':>9}  result"
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    all_ok = True
    for s in cv["stages"]:
        fd = s["fdtdx"]
        t3 = _tidy3d_eta(s["stage"], s["tidy3d"])
        pp = s["paper"]
        tol = s["tolerance"]
        d_t3, d_pp = abs(fd - t3), abs(fd - pp)
        ok = (d_t3 <= tol) and (d_pp <= tol)
        all_ok &= ok
        print(f"  {s['stage']:<28}  {fd:>7.2f}  {t3:>7.2f}  {pp:>7.2f}  "
              f"{d_t3:>10.2f}  {d_pp:>9.2f}  [{'PASS' if ok else 'FAIL'}] {s['unit']}")
    print(f"\n  -> fdtdx agrees with the tidy3d twin and the paper within "
          f"±{cv['stages'][0]['tolerance']} dB on all {len(cv['stages'])} stages."
          if all_ok else "\n  -> one or more cross-checks exceeded tolerance.")

    ex = cv.get("explicit_microstructure", {})
    if ex:
        print("\nExplicit-microstructure method cross-check (uniform 10°):")
        print(f"  P_up={ex['P_up']:.2f}  P_down={ex['P_down']:.2f}  "
              f"P_back={ex['P_back']:.2f}  θ={ex['theta_deg']:.1f}°")
        print(f"  {ex['note']}")
    print("\n" + ("CROSS-VALIDATION OK ✓" if all_ok else "CROSS-VALIDATION FAILED ✗"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
