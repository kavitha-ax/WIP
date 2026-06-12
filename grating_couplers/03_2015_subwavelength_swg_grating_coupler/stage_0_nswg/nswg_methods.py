"""Stage 0 — synthesize the SWG effective index n_SWG (local; no cloud FDTD).

The single most consequential parameter. The paper states n_SWG = 2.40 at
(Lambda_SWG = 450 nm, G = 171 nm) but gives little detail on the synthesis, so we
compute it EVERY plausible way and show how 2.40 is bracketed and which
definition lands closest.

Definitions (lateral SWG: Si pillars / air gaps alternating along the SWG axis;
220-nm Si on SiO2, air above; f = Si fill fraction = 1 - G/Lambda_SWG):

  * Rytov EMT (Ref. [27]), bulk 1-D stack:
      parallel  (E || the Si/air interfaces):     n_par^2  = f n_Si^2 + (1-f) n_air^2
      perpendicular (E _|_ interfaces):            1/n_perp^2 = f/n_Si^2 + (1-f)/n_air^2
  * Vertically-confined slab mode: homogenize the lateral stack to n_par, then
    compute the fundamental TE mode of the resulting 220-nm slab on SiO2 (air
    above). This adds the 220-nm vertical confinement + oxide cladding and pulls
    the bulk EMT down toward the operating value.
  * Full microstructure mode: solve the actual Si-pillar/air cross-section. The
    coupler's TE mode (E across the lateral layers) sees the PERPENDICULAR branch
    (~1.5-1.6), which is why a naive "TE" microstructure solve UNDER-predicts.

The OPERATIONAL n_SWG = 2.40 is the value used downstream; it is pinned by the
radiation angle (stage 1: Lambda_z = 718 nm -> theta = 10.7 deg ~ 10 deg; stage 2:
810 nm -> 27 deg) and bracketed by the synthesis methods. No single closed-form
recipe lands exactly on 2.40 (the paper underspecifies it) -- documented honestly.

This file is imported (lazily, only for `run_stage.py --run`) so the replay path
needs no tidy3d. `compute()` returns the results dict; `main()` writes it.
"""

from __future__ import annotations

import math

import numpy as np
import tidy3d as td
from tidy3d.plugins.mode import ModeSolver

import gc_specs as S

WL = S.LAMBDA0
F0 = td.C_0 / WL
H_SI = S.T_SI
LAM = S.LAMBDA_SWG
EPS_SI, EPS_AIR = S.N_SI**2, S.N_AIR**2
INF = 1000.0

# Operational value used by every downstream FDTD stage (paper Sec. 2).
OPERATIONAL_N_SWG = S.N_SWG_UNIFORM  # 2.40


def _stage1_angle_pin() -> dict:
    """Radiation-angle pin derived from the committed stage-1 FDTD results
    (single source of truth -- a hard-coded copy would silently go stale if
    stage 1 were re-run). Falls back to 10.5 deg if the stage-1 cache is
    unavailable."""
    import json
    from pathlib import Path

    pin = {"Lambda_z_nm": 718, "theta_deg": 10.5, "paper_theta_deg": 10}
    p = Path(__file__).resolve().parents[1] / "stage_1_uniform_10deg" / "results.json"
    try:
        pin["theta_deg"] = float(json.loads(p.read_text())["theta_deg"])
    except Exception:
        pass
    return pin


# Radiation-angle pin (from the stage-1 longitudinal FDTD; gated again there).
ANGLE_PIN = _stage1_angle_pin()


def _fill(G):
    return 1.0 - G / LAM


def rytov_0(f):
    n_par = math.sqrt(f * EPS_SI + (1 - f) * EPS_AIR)
    n_perp = 1.0 / math.sqrt(f / EPS_SI + (1 - f) / EPS_AIR)
    return n_par, n_perp


def rytov_2nd(f):
    """2nd-order Rytov (Lalanne form). TE = parallel, TM = perpendicular."""
    n_par, n_perp = rytov_0(f)
    lq = (LAM / WL) ** 2
    pref = (math.pi**2 / 3.0) * lq * (f**2) * ((1 - f) ** 2)
    n_te = math.sqrt(n_par**2 + pref * (EPS_SI - EPS_AIR) ** 2 / n_par**2)
    n_tm = math.sqrt(n_perp**2 + pref * (1.0 / EPS_SI - 1.0 / EPS_AIR) ** 2
                     * (n_perp**6) * (n_par**2))
    return n_te, n_tm


def _slab_sim(core_medium):
    structs = [
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF), rmax=(INF, 0, INF)),
                     medium=td.Medium(permittivity=S.N_SIO2**2)),
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, 0, -INF), rmax=(INF, H_SI, INF)),
                     medium=core_medium),
    ]
    return td.Simulation(center=(0, -0.5, 0), size=(0.4, 5.0, 0.5),
                         grid_spec=td.GridSpec.auto(wavelength=WL, min_steps_per_wvl=40),
                         structures=structs, run_time=1e-13,
                         boundary_spec=td.BoundarySpec(x=td.Boundary.periodic(),
                                                       y=td.Boundary.pml(), z=td.Boundary.periodic()))


def slab_te0(n_core):
    """TE0 effective index of a 220-nm isotropic n_core slab on SiO2, air above."""
    sim = _slab_sim(td.Medium(permittivity=n_core**2))
    ms = ModeSolver(simulation=sim, plane=td.Box(center=(0, -0.5, 0), size=(0.4, 5.0, 0)),
                    mode_spec=td.ModeSpec(num_modes=2, target_neff=n_core, filter_pol="te"),
                    freqs=[F0])
    return float(np.real(ms.solve().n_eff.values.flatten()[0]))


def microstructure_te(G, num_modes=4):
    """Fundamental TE mode of the actual Si-pillar/air SWG cross-section."""
    pillar_w = LAM - G
    structs = [
        td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF), rmax=(INF, 0.0, INF)),
                     medium=td.Medium(permittivity=S.N_SIO2**2)),
        td.Structure(geometry=td.Box(center=(0, H_SI / 2, 0), size=(pillar_w, H_SI, INF)),
                     medium=td.Medium(permittivity=S.N_SI**2)),
    ]
    y_min, y_max = -S.T_BOX - 1.0 - 0.3, H_SI + 1.7
    yc = 0.5 * (y_min + y_max)
    sim = td.Simulation(center=(0, yc, 0), size=(LAM, y_max - y_min, 0.5),
                        grid_spec=td.GridSpec.auto(wavelength=WL, min_steps_per_wvl=30),
                        structures=structs, run_time=1e-13,
                        boundary_spec=td.BoundarySpec(x=td.Boundary.periodic(),
                                                      y=td.Boundary.pml(), z=td.Boundary.periodic()))
    ms = ModeSolver(simulation=sim, plane=td.Box(center=(0, yc, 0), size=(LAM, y_max - y_min, 0)),
                    mode_spec=td.ModeSpec(num_modes=num_modes, target_neff=S.N_SI * 0.8,
                                          filter_pol="te", num_pml=(0, 12)), freqs=[F0])
    return float(np.real(ms.solve().n_eff.values.flatten()[0]))


def compute(verbose: bool = True) -> dict:
    f_uni = _fill(S.G_UNIFORM)
    n_par, n_perp = rytov_0(f_uni)
    n_te2, n_tm2 = rytov_2nd(f_uni)
    slab_confined = slab_te0(n_par)         # vertically-confined slab of the EMT core
    micro_te = microstructure_te(S.G_UNIFORM)

    # G-sweep of the vertically-confined slab index over the apodization range,
    # to show the monotone n_SWG(G) trend used for apodization.
    g_sweep = {}
    for G in sorted({round(g, 4) for g in np.linspace(S.G_APOD_START, S.G_APOD_END, 6)}
                    | {S.G_UNIFORM}):
        npar_g, _ = rytov_0(_fill(G))
        g_sweep[int(round(G * 1e3))] = round(slab_te0(npar_g), 4)

    methods = {
        "rytov0_parallel": round(n_par, 4),
        "rytov0_perpendicular": round(n_perp, 4),
        "rytov2_parallel": round(n_te2, 4),
        "rytov2_perpendicular": round(n_tm2, 4),
        "slab_confined_of_emt_core": round(slab_confined, 4),
        "microstructure_te": round(micro_te, 4),
    }
    bracket = [round(min(methods.values()), 3), round(max(methods.values()), 3)]
    closest = min(methods.items(), key=lambda kv: abs(kv[1] - OPERATIONAL_N_SWG))

    results = {
        "operational_n_SWG": OPERATIONAL_N_SWG,
        "si_fill_fraction": round(f_uni, 4),
        "synthesis_methods": methods,
        "method_bracket": bracket,
        "closest_method": {"name": closest[0], "value": closest[1]},
        "g_sweep_slab_confined_nm": g_sweep,
        "radiation_angle_pin": ANGLE_PIN,
        "note": ("No single closed-form synthesis lands exactly on 2.40: the bulk "
                 "Rytov EMT (parallel) over-estimates (~2.81), the vertically-confined "
                 "220-nm slab of that core pulls it down toward ~2.2, and the "
                 "perpendicular branch / naive microstructure-TE solve gives ~1.5-1.6. "
                 "2.40 is bracketed by these and pinned operationally by the radiation "
                 "angle (stage 1: Lambda_z=718 nm -> 10.7 deg). The perpendicular ~1.6 "
                 "is the cross-layer confinement value and must NOT be used directly."),
    }
    if verbose:
        print(f"Si fill f = {f_uni:.3f}  (G={S.G_UNIFORM*1e3:.0f} nm, Lambda_SWG={LAM*1e3:.0f} nm)")
        for k, v in methods.items():
            print(f"  {k:<28} {v:>7.3f}")
        print(f"  bracket {bracket}; closest to 2.40 = {closest[0]} ({closest[1]})")
        print(f"  operational n_SWG = {OPERATIONAL_N_SWG} (pinned by radiation angle)")
    return results


def main():
    import json
    from pathlib import Path
    res = compute(verbose=True)
    (Path(__file__).with_name("results.json")).write_text(json.dumps(res, indent=2))
    print("wrote results.json")


if __name__ == "__main__":
    main()
