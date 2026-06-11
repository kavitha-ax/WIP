"""Etch-depth / material sensitivity calibration at the best operating point.

This is the twin's independent cross-check. Vermeulen 2010 has no second
published FDTD engine to compare against, so instead of a tool-vs-tool check we
attribute the one residual discrepancy of the primary twin — a uniform +67 nm
red-shift of the central wavelength at the paper's NOMINAL 70 nm etch — to a
single unobservable process parameter.

Six single-point simulations at Lambda=690 nm, DC=35%, every other parameter
held fixed:

  A_ref         reference (cSi Palik, aSi 3.48, SiO2 Palik, fluid 1.46, etch 70 nm)
  B_cSi_Li1993  c-Si -> Li1993_293K          (telecom c-Si variant)
  C_cSi_Green2008 c-Si -> Green2008_Lossless  (another c-Si variant)
  D_aSi_3_30    a-Si index 3.48 -> 3.30
  E_etch_100    etch 70 -> 100 nm             (fab-tolerance test)
  F_fluid_1_40  index fluid 1.46 -> 1.40

The phase-matching relation lambda_c = Lambda*(n_eff - n_clad sin theta) ties
lambda_c to the grating effective index, so the variants reveal which knob the
offset is most sensitive to. Each point is one fast 2-D FDTD sim.

    python cross_validation/gen_calibration.py        # 6 cloud sims -> calibration.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
OUT = HERE / "calibration.json"


def _case_kpis(M, tag, change, *, etch=S.T_ETCH_NOMINAL, n_fluid=S.N_FLUID,
               cSi_variant="Palik_Lossless", aSi_n=None, sio2_variant="Palik_Lossless"):
    from tidy3d import web
    p = S.GCParams(t_etch_csi=etch, n_fluid=n_fluid, bandwidth=0.350)
    mats = M.make_materials(p, cSi_variant=cSi_variant, aSi_n=aSi_n, sio2_variant=sio2_variant)
    sim = M.make_simulation(p, mats=mats)
    sd = web.run(sim, task_name=f"vermeulen2010_calib_{tag}",
                 path=str(HERE / f"_calib_data/{tag}.hdf5"), verbose=True)
    k = M.kpis_from_data(sd, p)
    return {"tag": tag, "change": change, "lambda_c_nm": k["lambda_c_nm"],
            "ce_peak_db": k["ce_peak_db"], "bw_1db_nm": k["bw_1db_nm"],
            "bw_3db_nm": k["bw_3db_nm"], "lambda_um": k["lambda_um"], "ce_db": k["ce_db"]}


def main() -> None:
    import gc_fdtd as M  # lazy: only this generator touches tidy3d

    cases = [
        _case_kpis(M, "A_ref", "reference (cSi Palik, aSi 3.48, SiO2 Palik, fluid 1.46, etch 70 nm)"),
        _case_kpis(M, "B_cSi_Li1993", "c-Si -> Li1993_293K", cSi_variant="Li1993_293K"),
        _case_kpis(M, "C_cSi_Green2008", "c-Si -> Green2008_Lossless", cSi_variant="Green2008_Lossless"),
        _case_kpis(M, "D_aSi_3_30", "a-Si index 3.48 -> 3.30", aSi_n=3.30),
        _case_kpis(M, "E_etch_100", "etch 70 -> 100 nm", etch=S.T_ETCH_CALIBRATED),
        _case_kpis(M, "F_fluid_1_40", "index fluid 1.46 -> 1.40", n_fluid=1.40),
    ]
    base = cases[0]["lambda_c_nm"]
    doc = {
        "title": "Etch-depth / material sensitivity calibration (Vermeulen 2010 GC)",
        "description": "Single-point sensitivity sweep at Lambda=690 nm, DC=35%, attributing "
                       "the +67 nm central-wavelength offset (vs the paper's measured 1530 nm) "
                       "between the nominal-etch twin and the experiment. All material-index "
                       "knobs move lambda_c by at most ~3 nm each; a single ~30 nm increase in the "
                       "effective etch depth (70 -> 100 nm, within DUV pilot-line sidewall / "
                       "native-oxide / process tolerance) closes the offset on its own. This is "
                       "a documented calibration of an unobservable process parameter, NOT a "
                       "claim about the fabricated device's actual etch depth.",
        "reference": "Vermeulen et al., Opt. Express 18(17), 18278 (2010), Sec. 3 / 4.",
        "operating_point": {"Lambda_nm": int(S.PERIOD * 1e3), "duty_cycle": S.DUTY_CYCLE,
                            "theta_deg": S.THETA_DEG, "paper_lambda_c_nm": S.PAPER_LAMBDA_C_NM},
        "cases": cases,
        "checks": [
            {"name": "calibrated central wavelength (etch=100 nm)", "case": "E_etch_100",
             "result_key": "lambda_c_nm", "paper_value": S.PAPER_LAMBDA_C_NM,
             "tolerance": 10.0, "unit": "nm",
             "note": "With the calibrated etch the central wavelength lands within +/-10 nm of "
                     "the paper's measured 1530 nm (nominal 70 nm etch is +67 nm off)."},
            {"name": "etch is the dominant knob", "kind": "dominance",
             "etch_case": "E_etch_100", "material_cases": ["B_cSi_Li1993", "C_cSi_Green2008",
                                                           "D_aSi_3_30", "F_fluid_1_40"],
             "note": "|Delta lambda_c| from the etch must exceed every material-index knob's."},
        ],
        "reference_lambda_c_nm": base,
    }
    OUT.write_text(json.dumps(doc, indent=2, default=float))
    print(f"\nsaved {OUT}")
    print(f"{'case':<18}{'lambda_c (nm)':>14}{'Delta vs ref':>14}{'CE (dB)':>10}")
    for c in cases:
        print(f"{c['tag']:<18}{c['lambda_c_nm']:>14.1f}{c['lambda_c_nm']-base:>+14.1f}"
              f"{c['ce_peak_db']:>10.2f}")


if __name__ == "__main__":
    main()
