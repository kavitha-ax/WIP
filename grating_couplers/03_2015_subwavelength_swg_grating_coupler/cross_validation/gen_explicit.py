"""Generate the explicit-microstructure cross-check (a method control).

Builds the REAL uniform SWG grating coupler (Si pillars + air holes, one lateral
sub-period Lambda_SWG with periodic BC) -- NO homogenization -- at Lambda_z =
718 nm, and measures P_up / P_down / back-reflection. This is NOT the paper's
method (which homogenizes the trench to a scalar n_SWG); it exposes the physical
effect the homogenization misses: Lambda_SWG = 450 nm is ABOVE the
back-reflection Bragg bound (~323 nm), so the real SWG is not deeply
subwavelength and shows strong back-reflection (~36 %).

3-D sim, axes x = propagation, y = lateral (one Lambda_SWG, periodic),
z = vertical. Output: explicit_microstructure_result.json. Needs TIDY3D_API_KEY.

    python cross_validation/gen_explicit.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import tidy3d as td
from tidy3d import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_fdtd as M  # noqa: E402
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
H_SI, H_BOX, H_SUB = S.T_SI, S.T_BOX, 1.0
Z_SI_BOT, Z_SI_TOP, Z_BOX_BOT = 0.0, H_SI, -H_BOX
WL = S.LAMBDA0
FREQ0 = td.C_0 / WL
WLS = np.linspace(S.LAMBDA_MAX, S.LAMBDA_MIN, 61)
FREQS = td.C_0 / WLS
FWIDTH = 0.5 * (FREQS.max() - FREQS.min())
INF = 1000.0


def make_sim_explicit(period_um, G, dc_z=S.DC_Z, n_periods=25):
    lam = S.LAMBDA_SWG
    pillar_w = lam - G
    l_tooth = dc_z * period_um
    l_trench = (1.0 - dc_z) * period_um
    l_grating = n_periods * period_um

    structures = [
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF), rmax=(INF, INF, Z_BOX_BOT)),
                     medium=M.mat_si),
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_BOX_BOT), rmax=(INF, INF, Z_SI_BOT)),
                     medium=M.mat_sio2),
        # access waveguide crosses the -x boundary (extended through the PML;
        # no interior Si/air facet)
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_SI_BOT), rmax=(0.0, INF, Z_SI_TOP)),
                     medium=M.mat_si),
    ]
    for i in range(n_periods):
        x0 = i * period_um
        structures.append(td.Structure(
            geometry=td.Box(center=(x0 + l_trench / 2, 0, H_SI / 2),
                            size=(l_trench, pillar_w, H_SI)), medium=M.mat_si))
        structures.append(td.Structure(
            geometry=td.Box.from_bounds(rmin=(x0 + l_trench, -INF, Z_SI_BOT),
                                        rmax=(x0 + l_trench + l_tooth, INF, Z_SI_TOP)),
            medium=M.mat_si))

    x_src = -1.5
    src = td.ModeSource(center=(x_src, 0, H_SI / 2), size=(0, lam, 3.0),
                        source_time=td.GaussianPulse(freq0=FREQ0, fwidth=FWIDTH),
                        direction="+", mode_spec=td.ModeSpec(num_modes=1, target_neff=2.85),
                        mode_index=0, num_freqs=7, name="slab_mode")
    gcx, xspan = l_grating / 2.0, l_grating + 4.0
    z_above, z_below, z_nf = Z_SI_TOP + 1.0, Z_BOX_BOT - 0.3, Z_SI_TOP + 1.5
    monitors = [
        td.FluxMonitor(center=(gcx, 0, z_above), size=(xspan, lam, 0), freqs=FREQS.tolist(), name="flux_up"),
        td.FluxMonitor(center=(gcx, 0, z_below), size=(xspan, lam, 0), freqs=FREQS.tolist(), name="flux_down"),
        td.FluxMonitor(center=(x_src - 2.0, 0, H_SI / 2), size=(0, lam, 3.0), freqs=FREQS.tolist(), name="flux_back"),
        td.FluxMonitor(center=(-1.0, 0, H_SI / 2), size=(0, lam, 3.0), freqs=FREQS.tolist(), name="flux_in"),
        td.FieldMonitor(center=(gcx, 0, z_nf), size=(xspan, lam, 0), freqs=[FREQ0],
                        fields=("Ey", "Hx"), name="nearfield_above"),
    ]
    pml = 0.8
    sx0, sx1 = -6.0 - pml, l_grating + 2.0 + pml
    sz0, sz1 = Z_BOX_BOT - H_SUB - pml, Z_SI_TOP + 2.0 + pml
    refine = td.MeshOverrideStructure(
        geometry=td.Box(center=(gcx, 0, H_SI / 2), size=(l_grating + 2.0, lam, H_SI + 0.4)),
        dl=[0.025, 0.020, 0.018])
    return td.Simulation(
        center=(0.5 * (sx0 + sx1), 0, 0.5 * (sz0 + sz1)), size=(sx1 - sx0, lam, sz1 - sz0),
        structures=structures, sources=[src], monitors=monitors, run_time=1.2e-11,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(), z=td.Boundary.pml()),
        grid_spec=td.GridSpec.auto(wavelength=WL, min_steps_per_wvl=16, override_structures=[refine]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", type=float, default=0.718)
    ap.add_argument("--G", type=float, default=S.G_UNIFORM)
    args = ap.parse_args()
    sim = make_sim_explicit(args.period, args.G)
    sd = web.run(sim, task_name="benedikovic_explicit_p718",
                 path=str(HERE / "_explicit_data.hdf5"), verbose=True)
    k = M.full_kpis(sd)
    k.update({"G_nm": args.G * 1e3, "period_nm": args.period * 1e3})
    (HERE / "explicit_microstructure_result.json").write_text(json.dumps(k, indent=2))
    print("\n=== EXPLICIT microstructure KPIs (Lambda_z=718, G=171) ===")
    print(f"  theta = {k['theta_deg']:.1f}°  P_up={k['P_up']*100:.1f}%  "
          f"P_down={k['P_down']*100:.1f}%  P_back={k['P_back']*100:.1f}%  sum={k['P_sum']:.2f}")
    print("saved explicit_microstructure_result.json")


if __name__ == "__main__":
    main()
