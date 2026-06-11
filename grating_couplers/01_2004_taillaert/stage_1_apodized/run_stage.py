"""Run / validate stage 1 (apodization seed).

Default (replay):   python run_stage.py
    Loads results/stage_1_apodized.json, validates, and (re)draws the
    apodization figure. 

Recompute:          python run_stage.py --run
    Rebuilds the analytic seed from verification.json["sim_params"] and runs it
    on the tidy3d cloud (needs TIDY3D_API_KEY; costs FlexCredits), then revalidates.

All logic lives in the shared common.run_stage_main.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "codes"))
import common 

if __name__ == "__main__":
    ok = common.run_stage_main(os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(0 if ok else 1)
