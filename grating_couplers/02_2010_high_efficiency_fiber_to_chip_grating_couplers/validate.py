"""Top-level validation of the whole digital twin — fast, no cloud, no notebook.

Loads the committed ``results.json`` and checks it against ``validation.json``
(the paper's best-design KPIs), prints the scorecard + a headline. This is the
file to run in CI or before a PR: it re-runs the *validation*, not the
simulation, so nothing is recomputed or re-rendered.

    python validate.py

The central-wavelength offset (+71 nm at the nominal etch) is governed by
unobservable process parameters (etch depth / slit fill); the calibrated
etch = 100 nm family is swept separately (results/sweep_results.json, grid
'etch100') and closes most of the offset (see README.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "codes"))

import common  # noqa: E402
import gc_specs as S  # noqa: E402


def main() -> int:
    vrf = common.load_json(HERE / "verification.json")
    val = common.load_json(HERE / "validation.json")
    res = common.load_json(HERE / "results.json")
    if not res:
        print("!! no results.json; run `python run_stage.py --run` to generate it.")
        return 1

    print(f"\n### {vrf.get('title', 'baseline')}")
    print(f"    {vrf.get('reference', '')}")
    rows = common.evaluate_validation(res, val)
    ok = common.print_scorecard(rows, title="Validation — Vermeulen 2010 GC (best design)")

    # Headline: peak CE + central wavelength at nominal vs the paper.
    ce = res.get("ce_peak_db")
    lc = res.get("lambda_c_nm")
    print("\nHeadline (nominal etch = 70 nm)")
    print("===============================")
    print(f"  peak CE : paper {S.PAPER_CE_DB:+.1f} dB   twin {ce:+.2f} dB"
          if isinstance(ce, (int, float)) else "  peak CE : n/a")
    print(f"  λc      : paper {S.PAPER_LAMBDA_C_NM:.0f} nm   twin {lc:.1f} nm "
          f"(Δ {lc - S.PAPER_LAMBDA_C_NM:+.0f} nm; etch/slit-fill assumption — informational)"
          if isinstance(lc, (int, float)) else "  λc      : n/a")

    print("\n" + ("TWIN VALIDATED ✓" if ok else "VALIDATION FAILED ✗"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
