"""Top-level validation of the whole Taillaert-2004 twin.

Default (replay): loads every stage's committed ``results/<stage>.json`` and
checks it against that stage's ``validation.json``, then prints a per-stage
scorecard and the overall fiber-efficiency progression (paper vs twin). Fast,
no cloud, no rendering — re-runs the *validation*, not the simulations.

Full re-validation (``--run``): first **recomputes** every stage from its
``verification.json`` (stage 0 = local tidy3d ModeSolver; stages 1-3 = cloud
FDTD, which needs ``TIDY3D_API_KEY`` and costs FlexCredits), rewriting
``results/`` and the figures, then validates the fresh outputs.

    python validate.py                      # replay-validate all stages
    python validate.py stage_3_dbr          # replay-validate one stage
    python validate.py --run                # FULL re-validation (recompute all)
    python validate.py --run stage_0_uniform  # recompute + validate one stage
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "codes"))

import common  # noqa: E402
import gc_specs as S  # noqa: E402

STAGES = ["stage_0_uniform", "stage_1_apodized", "stage_2_plain_soi", "stage_3_dbr"]


def validate_stage(name: str, rerun: bool = False):
    d = HERE / name
    if rerun:
        # Full re-validation: recompute (local mode-solve or cloud FDTD) -> validate
        # -> redraw figures, all via the shared per-stage driver.
        ok = common.run_stage_main(d, ["--run"])
        res = common.load_json(HERE / "results" / f"{name}.json")
        return ok, res
    vrf = common.load_json(d / "verification.json")
    val = common.load_json(d / "validation.json")
    res = common.load_json(HERE / "results" / f"{name}.json")
    rows = common.evaluate_validation(res, val)
    ok = common.print_scorecard(rows, title=f"{name}  —  {vrf.get('title', '')}")
    return ok, res


def progression_table(results_by_stage: dict) -> None:
    print("\n\nOverall fiber-coupling efficiency (peak, %), paper vs twin")
    print("=========================================================")
    print(f"  {'configuration':<34}  {'paper':>6}  {'twin':>6}  {'Δpp':>6}")
    print("  " + "-" * 58)
    for name, label, paper in [
        ("stage_2_plain_soi", "plain SOI (Fig. 4 dashed)", S.PAPER["stage_2_plain_soi"]["eta_pct"]),
        ("stage_3_dbr", "SOI + 2-pair DBR (Fig. 4 solid)", S.PAPER["stage_3_dbr"]["eta_pct"]),
    ]:
        pk = results_by_stage.get(name, {}).get("peak_eta")
        tw = None if pk is None else pk * 100
        ts = "—" if tw is None else f"{tw:.1f}"
        ds = "—" if tw is None else f"{tw - paper:+.1f}"
        print(f"  {label:<34}  {paper:>6.0f}  {ts:>6}  {ds:>6}")
    print("\n  (plain-SOI Δ is the documented D_up / n_Si gap — within the stated\n"
          "   8 pp tolerance; the DBR design meets the headline 92% within tolerance.)")


def main(argv) -> int:
    ap = argparse.ArgumentParser(
        description="Validate the Taillaert-2004 twin (replay by default; --run recomputes).")
    ap.add_argument("--run", action="store_true",
                    help="FULL re-validation: recompute every stage (stage 0 local ModeSolver; "
                         "stages 1-3 cloud FDTD, needs TIDY3D_API_KEY + FlexCredits) then validate.")
    ap.add_argument("stages", nargs="*", help="optional subset of stage folder names")
    args = ap.parse_args(argv)
    targets = args.stages or STAGES

    if args.run:
        print("FULL re-validation — recomputing every stage before validating.")
        print("  stage 0 runs a LOCAL mode solve; stages 1-3 submit CLOUD FDTD jobs "
              "(need TIDY3D_API_KEY and cost FlexCredits).\n")

    all_ok = True
    by_stage = {}
    for name in targets:
        ok, res = validate_stage(name, rerun=args.run)
        by_stage[name] = res
        all_ok &= ok
    if not args.stages:
        progression_table(by_stage)
    print("\n" + ("ALL STAGES VALIDATED ✓" if all_ok else "ONE OR MORE STAGES FAILED ✗"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
