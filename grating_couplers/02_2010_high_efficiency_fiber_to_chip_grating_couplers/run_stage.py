"""Run / validate the single baseline stage of this twin.

Default (replay):
    python run_stage.py
        Loads the committed ``results.json`` and checks it against
        ``validation.json``. No cloud, no credentials, instant.

Recompute:
    python run_stage.py --run
        Rebuilds the simulation from ``verification.json["sim_params"]`` and
        re-executes it on the tidy3d cloud (needs ``TIDY3D_API_KEY`` in
        ``.env.secrets``; costs FlexCredits), then re-validates. ``--out PATH``
        writes the results elsewhere.

All logic lives in the shared :func:`common.run_stage_main`; this file only
points it at the folder it sits in (this twin is a single stage, so the rubric
files live at the folder root rather than in a stage_* subfolder).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "codes"))
import common  # noqa: E402

if __name__ == "__main__":
    ok = common.run_stage_main(os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(0 if ok else 1)
