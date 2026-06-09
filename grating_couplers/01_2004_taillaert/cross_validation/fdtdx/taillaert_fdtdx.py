# /// script
# dependencies = [
#     "marimo",
#     "fdtdx",
#     "matplotlib==3.10.9",
#     "numpy==2.4.6",
#     "jax[cuda12]==0.10.0",
# ]
#
# [tool.uv.sources]
# fdtdx = { git = "https://github.com/ymahlau/fdtdx.git" }
# ///
"""Independent fdtdx reproduction of Taillaert-2004 grating-coupler stages 2 & 3.

Thin presentation layer over ``cv_fdtdx.py`` (which holds the scene builder +
runner and is plain-importable / CPU-runnable). This notebook runs both stages,
shows the geometry + KPIs, and writes ``cross_validation.json`` for the
replay-only ``cross_validate.py`` checker.

The geometry/materials/fiber are sourced verbatim from the twin via
``cv_loader.gc_specs`` (single source of truth). Coordinate convention:
x = propagation, y = lateral (periodic, true-2D), z = vertical (PML).

Run:
    marimo edit taillaert_fdtdx.py        # interactive (GPU pod for fine grid)
    python cv_fdtdx.py stage_2_plain_soi  # headless CPU smoke test
"""

import marimo

__generated_with = "0.23.6"
app = marimo.App(width="full")


@app.cell
def _imports():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _config(mo):
    # Resolution / time controls. Defaults target a GPU pod (20 nm, 2 ps). On
    # CPU, 30 nm / 1.2 ps reproduces eta within ~0.5 dB in ~40 s per stage.
    voxel_nm = mo.ui.slider(15, 80, value=20, step=5, label="voxel (nm)")
    sim_time_ps = mo.ui.slider(1, 20, value=2.0, step=0.1, label="sim time (ps)")
    lat_voxels = mo.ui.slider(3, 9, value=5, step=2, label="lateral voxels")
    mo.vstack([voxel_nm, sim_time_ps, lat_voxels])
    return lat_voxels, sim_time_ps, voxel_nm


@app.cell(hide_code=True)
def _backend():
    import os
    # GPU when available; CPU fallback keeps the notebook runnable anywhere.
    # Must be set before cv_fdtdx (which imports jax) is imported.
    os.environ.setdefault("JAX_PLATFORMS", "cuda,cpu")
    import json
    from pathlib import Path
    import cv_fdtdx

    HERE = Path(__file__).resolve().parent
    return HERE, cv_fdtdx, json


@app.cell
def _run_stage_2(cv_fdtdx, lat_voxels, sim_time_ps, voxel_nm):
    scene2 = cv_fdtdx.build_scene(
        "stage_2_plain_soi", voxel_nm=voxel_nm.value, sim_time_ps=sim_time_ps.value,
        lat_voxels=lat_voxels.value)
    kpis2 = cv_fdtdx.run_stage(scene2)
    print("stage_2_plain_soi:", {k: kpis2[k] for k in ("M", "D_up", "eta_fiber")})
    return (kpis2,)


@app.cell
def _run_stage_3(cv_fdtdx, lat_voxels, sim_time_ps, voxel_nm):
    scene3 = cv_fdtdx.build_scene(
        "stage_3_dbr", voxel_nm=voxel_nm.value, sim_time_ps=sim_time_ps.value,
        lat_voxels=lat_voxels.value)
    kpis3 = cv_fdtdx.run_stage(scene3)
    print("stage_3_dbr:", {k: kpis3[k] for k in ("M", "D_up", "eta_fiber")})
    return (kpis3,)


@app.cell
def _write_json(HERE, json, kpis2, kpis3, lat_voxels, sim_time_ps, voxel_nm):
    cv = {
        "tolerance": {"eta_dB": 0.5, "M_pp": 0.02, "D_up_pp": 0.05},
        "method": {
            "solver": "fdtdx",
            "voxel_nm": voxel_nm.value,
            "sim_time_ps": sim_time_ps.value,
            "domain": "2D",
            "boundaries": "PML xz, periodic y",
            "wavelength_um": 1.55,
            "lateral_voxels": lat_voxels.value,
            "note": ("eta is the gated KPI (matches the benedikovic cross-check). "
                     "Single wavelength (1.55 um); enable the spectrum sweep for "
                     "peak_wl / 1 dB BW. Setup mirrors the corrected twin: "
                     "semi-infinite Si substrate (bottom PML) / BOX / [DBR] / Si "
                     "grating / finite 1 um index-matching oxide / index-matched "
                     "superstrate into the top PML; up-monitor in the superstrate "
                     "above the oxide. D_up ~ 0.65 (paper), no oxide/vacuum artifact."),
        },
        "stages": {"stage_2_plain_soi": kpis2, "stage_3_dbr": kpis3},
    }
    out = HERE / "cross_validation.json"
    out.write_text(json.dumps(cv, indent=2))
    print("wrote", out, "— now run: python cross_validate.py")
    return


if __name__ == "__main__":
    app.run()
