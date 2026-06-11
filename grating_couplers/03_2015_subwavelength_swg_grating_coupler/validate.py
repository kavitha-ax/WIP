"""Top-level validation of the whole digital twin — fast, no cloud, no notebook.

Loads every stage's committed ``results.json`` and checks it against that
stage's ``validation.json``, then prints a per-stage scorecard and the overall
efficiency progression (paper vs twin). This is the file to run in CI or before
a PR: it re-runs the *validation*, not the simulations, so nothing is recomputed
or re-rendered.

    python validate.py             # validate all stages (only stdlib needed)
    python validate.py stage_1_uniform_10deg   # just one

The cross-tool checks (fdtdx vs tidy3d vs paper) live separately under
``cross_validation/`` so they are not re-run/re-shown here.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "codes"))

import common  # noqa: E402
STAGES = [
    "stage_0_nswg",
    "stage_1_uniform_10deg",
    "stage_2_uniform_27deg",
    "stage_3_apodized_no_mirror",
    "stage_4_apodized_mirror",
]


def validate_stage(name: str) -> tuple[bool, dict]:
    d = HERE / name
    vrf = common.load_json(d / "verification.json")
    val = common.load_json(d / "validation.json")
    res = common.load_json(d / "results.json")
    rows = common.evaluate_validation(res, val)
    ok = common.print_scorecard(rows, title=f"{name}  —  {vrf.get('title', '')}")
    return ok, res


def progression_table(results_by_stage: dict[str, dict]) -> None:
    """Overall fiber-chip coupling-efficiency progression, paper vs twin."""
    paper = {"stage_1_uniform_10deg": -5.3, "stage_2_uniform_27deg": -2.6,
             "stage_3_apodized_no_mirror": -1.92, "stage_4_apodized_mirror": -0.67}

    def twin_eta(name):
        r = results_by_stage.get(name, {})
        if name == "stage_4_apodized_mirror":
            return r.get("robust_mirror", {}).get("eta_dB")  # defensible value
        return r.get("eta_dB")

    print("\n\nOverall coupling-efficiency progression (dB)")
    print("============================================")
    print(f"  {'stage':<32}  {'paper':>7}  {'twin':>7}  {'Δ':>6}")
    print("  " + "-" * 56)
    for name in ["stage_1_uniform_10deg", "stage_2_uniform_27deg",
                 "stage_3_apodized_no_mirror", "stage_4_apodized_mirror"]:
        p, t = paper[name], twin_eta(name)
        d = (t - p) if (t is not None) else None
        ds = "—" if d is None else f"{d:+.2f}"
        ts = "—" if t is None else f"{t:.2f}"
        print(f"  {name:<32}  {p:>7.2f}  {ts:>7}  {ds:>6}")
    print("\n  (stage 4 = robust-mirror result; the literal-10 nm Al is an "
          "over-pessimistic outlier — see stage_4 validation.)")


def main(argv: list[str]) -> int:
    targets = argv if argv else STAGES
    all_ok = True
    results_by_stage = {}
    for name in targets:
        ok, res = validate_stage(name)
        results_by_stage[name] = res
        all_ok &= ok
    if not argv:
        progression_table(results_by_stage)
    print("\n" + ("ALL STAGES VALIDATED ✓" if all_ok
                  else "ONE OR MORE STAGES FAILED ✗"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
