"""Generate paper Fig. 2(a): upward-radiated power P_up as a function of BOX
thickness t_BOX and coupling angle theta, for the UNIFORM coupler (n_SWG = 2.40,
no mirror). The angle is set by the longitudinal period via phase matching
Lambda_z = lambda / (n_eff - sin theta), n_eff = 2.355 (reproduces 718 nm -> 10.5
deg and 810 nm -> 27 deg). The map shows the BOX/substrate Fabry-Perot fringes;
the paper's optimum is at (t_BOX = 3 um, theta = 27 deg).

Heavy batch. The default GRID (set below) is a moderate resolution that keeps the
run to ~tens of minutes; raise N_THETA / N_TBOX for a finer (slower) map. Needs
TIDY3D_API_KEY (see ../.env.secrets).

    python figures/gen_fig2a.py [n_theta] [n_tbox]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tidy3d as td
from tidy3d import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_fdtd as M  # noqa: E402
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
N_EFF = 2.355               # validated grating index for Lambda_z(theta)
Z_SI_TOP = S.T_SI
INF = 1000.0

# Default moderate grid (CLI overridable). Fine map in the paper is ~31 x 21.
N_THETA = int(sys.argv[1]) if len(sys.argv) > 1 else 21
N_TBOX = int(sys.argv[2]) if len(sys.argv) > 2 else 16
THETAS = np.round(np.linspace(5.0, 30.0, N_THETA), 3)
TBOX = np.round(np.linspace(1.5, 4.5, N_TBOX), 3)


def lambda_z(theta_deg):
    return S.LAMBDA0 / (N_EFF - np.sin(np.radians(theta_deg)))


def make_sim_map(period_um, t_box, n_swg=2.40, n_periods=25, min_steps=18):
    """Uniform grating (no mirror) with variable BOX thickness; flux-only
    monitors at lambda0 for the P_up map."""
    zbb = -t_box
    l_tooth = S.DC_Z * period_um
    l_trench = (1.0 - S.DC_Z) * period_um
    l_grating = n_periods * period_um

    structs = [
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF), rmax=(INF, INF, zbb)),
                     medium=M.mat_si),
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, zbb), rmax=(INF, INF, 0.0)),
                     medium=M.mat_sio2),
        # access waveguide crosses the -x boundary (extended through the PML;
        # no interior Si/air facet)
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, 0.0), rmax=(0.0, INF, Z_SI_TOP)),
                     medium=M.mat_si),
    ]
    for i in range(n_periods):
        x0 = i * period_um
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x0, -INF, 0.0), rmax=(x0 + l_trench, INF, Z_SI_TOP)),
            medium=td.Medium(permittivity=n_swg**2)))
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x0 + l_trench, -INF, 0.0), rmax=(x0 + l_trench + l_tooth, INF, Z_SI_TOP)),
            medium=M.mat_si))

    x_src = -1.5
    src = td.ModeSource(center=(x_src, 0, Z_SI_TOP / 2), size=(0, td.inf, 3.0),
                        source_time=td.GaussianPulse(freq0=M.FREQ0, fwidth=M.FWIDTH), direction="+",
                        mode_spec=td.ModeSpec(num_modes=1, target_neff=2.85), mode_index=0,
                        num_freqs=5, name="src")
    gcx, xspan = l_grating / 2.0, l_grating + 4.0
    z_above = Z_SI_TOP + 1.0
    mons = [
        td.FluxMonitor(center=(gcx, 0, z_above), size=(xspan, td.inf, 0), freqs=[M.FREQ0], name="flux_up"),
        td.FluxMonitor(center=(-1.0, 0, Z_SI_TOP / 2), size=(0, td.inf, 3.0), freqs=[M.FREQ0], name="flux_in"),
        td.FluxMonitor(center=(x_src - 2.0, 0, Z_SI_TOP / 2), size=(0, td.inf, 3.0), freqs=[M.FREQ0], name="flux_back"),
    ]
    pml = 0.8
    sx0, sx1 = -6.0 - pml, l_grating + 2.0 + pml
    sz0, sz1 = zbb - 1.0 - pml, Z_SI_TOP + 2.0 + pml
    refine = td.MeshOverrideStructure(
        geometry=td.Box(center=(gcx, 0, Z_SI_TOP / 2), size=(l_grating + 2.0, td.inf, Z_SI_TOP + 0.4)),
        dl=[0.022, None, 0.016])
    return td.Simulation(
        center=(0.5 * (sx0 + sx1), 0, 0.5 * (sz0 + sz1)), size=(sx1 - sx0, 0, sz1 - sz0),
        structures=structs, sources=[src], monitors=mons, run_time=1.2e-11,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(), z=td.Boundary.pml()),
        grid_spec=td.GridSpec.auto(wavelength=M.WL_CENTER, min_steps_per_wvl=min_steps,
                                   override_structures=[refine]))


def p_up(sd):
    fu = float(sd["flux_up"].flux.values[0])
    fin = float(sd["flux_in"].flux.values[0])
    fb = float(abs(sd["flux_back"].flux.values[0]))
    return fu / (fin + fb)


def main():
    data_dir = HERE / "_batch_fig2a"
    sims = {f"th{th:.1f}_tb{tb:.2f}": make_sim_map(float(lambda_z(th)), float(tb))
            for th in THETAS for tb in TBOX}
    print(f"submitting {len(sims)} sims ({N_THETA} theta x {N_TBOX} t_BOX) ...")
    bd = web.Batch(simulations=sims, verbose=True).run(path_dir=str(data_dir))

    Pmap = np.zeros((len(THETAS), len(TBOX)))
    for i, th in enumerate(THETAS):
        for j, tb in enumerate(TBOX):
            Pmap[i, j] = p_up(bd[f"th{th:.1f}_tb{tb:.2f}"]) * 100.0
    np.save(HERE / "fig2a_Pup.npy", Pmap)
    (HERE / "fig2a_axes.json").write_text(json.dumps(
        {"thetas": THETAS.tolist(), "tbox": TBOX.tolist()}))

    fig, ax = plt.subplots(figsize=(8, 5))
    pc = ax.pcolormesh(TBOX, THETAS, Pmap, shading="gouraud", cmap="jet", vmin=25, vmax=75)
    fig.colorbar(pc, ax=ax, label="Power up [%]")
    ax.contour(TBOX, THETAS, Pmap, levels=[40, 50, 60, 65], colors="k", linewidths=0.4, alpha=0.4)
    ax.plot(3.0, 27.0, "w*", ms=16, mec="k", label="paper optimum (3 µm, 27°)")
    ax.set_xlabel("BOX thickness t_BOX (µm)"); ax.set_ylabel("coupling angle θ (deg)")
    ax.set_title("Fig. 2(a) reproduction — P_up(t_BOX, θ), uniform coupler")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout(); fig.savefig(HERE / "fig2a_map.png", dpi=140); plt.close(fig)

    jt3 = int(np.argmin(np.abs(TBOX - 3.0)))
    for th_t in (10.0, 27.0):
        it = int(np.argmin(np.abs(THETAS - th_t)))
        print(f"  t_BOX=3 µm, θ={th_t:.0f}°: P_up = {Pmap[it, jt3]:.0f}%  "
              f"[paper {'39' if th_t == 10 else '69'}%]")
    print("saved fig2a_map.png, fig2a_Pup.npy, fig2a_axes.json")


if __name__ == "__main__":
    main()
