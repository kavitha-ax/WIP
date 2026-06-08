"""Run / validate stage 0 (uniform: n_eff + 80% ceiling).

Default (replay):   python run_stage.py
    Loads results/stage_0_uniform.json, validates, and (re)draws the figures.

Recompute:          python run_stage.py --run
    Recomputes locally via uniform_methods.compute() (analytic + tidy3d local
    ModeSolver slab/strip + numpy overlap ceiling). 
    Rewrites results/stage_0_uniform.json, then validates and redraws the figures.

All logic lives in the shared common.run_stage_main; this file just points it
at the stage directory it sits in.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "codes"))
import common  

if __name__ == "__main__":
    ok = common.run_stage_main(os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(0 if ok else 1)
