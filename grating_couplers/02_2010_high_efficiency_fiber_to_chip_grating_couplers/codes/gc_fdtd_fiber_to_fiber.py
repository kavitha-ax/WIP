"""Fiber-to-fiber tidy3d FDTD for the Vermeulen-2010 a-Si-overlay GC.

Why this file exists (measurement consistency)
----------------------------------------------
The paper's -1.6 dB headline is NOT a single-device number: it is extracted
from the **fiber-to-fiber insertion loss of two identical grating couplers
connected by a 300 um long, 15 um wide waveguide** (Sec. 4), divided by two
(in dB). The existing engine (``gc_fdtd.py``) simulates a *single* coupler in
the emission direction and overlaps the upward field with an analytic fiber
mode. This file sets up the measurement the paper actually performed, in the
same 2-D (x, z) reduction:

    fiber 1 (tilted Gaussian beam, 13 deg, TE)  -- down onto -->  GC1
    GC1  --(slab TE0 mode, traveling -x)-->  300 um c-Si link  -->  GC2
    GC2  --(radiates up)-->  overlap with tilted Gaussian fiber mode 2

Layout (x axis; z = 0 at the BOX top, as in gc_fdtd.py)::

      GC2 grating          300 um link             GC1 grating
   [-L-Lg ..... -L] [-L ................. 0] [0 ............ +Lg]
     ^ fiber 2 overlap                            ^ fiber 1 = GaussianBeam
     (field monitor above)                        (source above)

* The **input fiber** is a ``td.GaussianBeam`` (waist radius = MFD/2) tilted
  13 deg, S-polarized (E along y = TE), injected downward. This follows
  tidy3d's own 2-D grating-coupler example (GratingCoupler notebook). With
  ``angle_theta=+13 deg``, ``angle_phi=0`` and ``direction='-'`` the beam's
  in-plane wavevector points toward **-x**, so the grating couples the light
  into the slab mode traveling -x, i.e. into the link. The beam propagates in
  the index-matching fluid (n = 1.46), so the 13 deg tilt in the fluid matches
  the n_clad*sin(theta) phase-matching convention used by gc_fdtd.py.
* The **output fiber** cannot be a physical receiver in FDTD; as in
  gc_fdtd.py the upward near field above GC2 is overlapped with the tilted
  Gaussian fiber mode (Snyder & Love). The receive fiber is parallel to the
  input fiber (theta_deg = -13 in the helper's sign convention because the
  out-coupled beam above GC2 tilts toward -x), exactly like the two parallel
  fibers of the measurement.
* Both couplers are geometrically identical (GC2 is GC1 mirrored about the
  link), so the paper's "per coupler = IL/2 in dB" extraction is exact here.

Normalization (the load-bearing detail)
---------------------------------------
tidy3d normalizes ``GaussianBeam`` (and ``ModeSource``) injection to **1 W at
every frequency** (docs: "How are results normalized?"; ``num_freqs > 1`` on
the source keeps this accurate across the band). Therefore, with the fiber
mode unit-power-normalized,

    CE_in(lambda)   = |mode_in amps(-)|^2                    (fiber 1 -> slab)
    T_link(lambda)  = |mode_arrive amps(-)|^2 / CE_in_raw    (~1, lossless)
    P_fib2(lambda)  = |overlap above GC2|^2 / 16             (slab -> fiber 2)
    T_f2f(lambda)   = XI^2 * P_fib2                          (fiber-to-fiber)

No division by any intermediate monitor power is performed anywhere — every
quantity is referenced to the 1 W injected by the source, which is also how
the paper's fiber-to-fiber transmission is referenced to the input fiber
power. The lateral finite-width correction XI (~0.97 per coupler, a modeling
factor, see gc_specs.py) enters **squared** because the 2-D reduction misses
the lateral mismatch once per coupler. Per-coupler efficiency is then
extracted exactly like the paper: CE_per_coupler_dB = T_f2f_dB / 2.

What this setup adds over the single-device twin
------------------------------------------------
* the input-side coupling is simulated (fixed fiber position, like a real
  alignment) instead of assumed reciprocal;
* the 300 um link transmission and the (small) Fabry-Perot interaction
  between the two couplers are physically present;
* the per-coupler number comes from the same IL/2 arithmetic as the paper.
Note the 121-point spectral grid (~2 nm) under-samples the ~1 nm two-coupler
FP ripple (sub-0.1 dB for ~1 % per-GC reflection); the measured spectra carry
the same physical ripple. The lossless-material link cannot reproduce the
1.8 dB/cm propagation loss (0.054 dB over 300 um, i.e. 0.027 dB folded into
each measured coupler number) — keep that in mind at the ±0.03 dB level.

This file only *builds* the simulation locally by default. Submitting to the
tidy3d cloud costs FlexCredits and requires TIDY3D_API_KEY; see ``__main__``
(--estimate / --run are explicit opt-ins).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import tidy3d as td

import gc_fdtd as F
import gc_specs as S

# Twin root (parent of codes/) — committed result/data locations.
ROOT = Path(__file__).resolve().parent.parent
F2F_DATA = ROOT / "results" / "data" / "_f2f_data.hdf5"
F2F_RESULTS = ROOT / "results" / "f2f_results.json"


# ============================================================================
# Parameters
# ============================================================================
@dataclass(frozen=True)
class F2FParams:
    """Fiber-to-fiber layout parameters on top of the per-coupler GCParams.

    Defaults reproduce the paper's measurement: 300 um link, both fibers
    tilted 13 deg (parallel), fiber centered ``fiber_offset`` from the
    link-side edge of its grating (3.9 um = the emission centroid found in
    the single-device run; by reciprocity also the input optimum)."""

    gc: S.GCParams = field(default_factory=S.GCParams)
    l_link: float = 300.0        # link length, um (paper Sec. 4)
    fiber_offset: float = 3.9    # fiber center from the link-side grating edge, um
    src_height: float = 0.8      # GaussianBeam plane above the a-Si overlay top, um
    link_dx: float | None = 0.04 # enforced coarser x-grid in the link interior, um
                                 # (uniform slab; ~13 pts per guided wavelength —
                                 # phase-accurate enough for power transfer; set
                                 # None for the full material-based ~17 nm grid)
    run_time: float = 1.2e-11    # s; ~4 ps link transit + pulse + radiative decay


# ============================================================================
# Geometry
# ============================================================================
def build_f2f_structures(p: F2FParams, mats: dict) -> list:
    """Two mirrored overlay gratings joined by a 220 nm c-Si slab link.

    All slabs extend through the PML (no facet inside the domain — the
    single-device engine's terminated facets are deliberately avoided)."""
    g = p.gc
    BIG = 1000.0
    z_slab_top = g.t_si_slab                  # 0.220
    z_overlay_top = z_slab_top + g.t_overlay  # 0.380
    z_box_bot = -g.t_box                      # -2.0
    z_trench_top = g.t_si_trench              # 0.150
    Lg = g.grating_length
    x_gc2 = -p.l_link                         # link-side (right) edge of GC2

    structs = [
        # Si substrate below the BOX
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(-BIG, -BIG, -BIG), rmax=(BIG, BIG, z_box_bot)),
            medium=mats["c_si"]),
        # buried oxide
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(-BIG, -BIG, z_box_bot), rmax=(BIG, BIG, 0.0)),
            medium=mats["sio2"]),
        # 220 nm c-Si link between the gratings (paper: 300 um x 15 um wg)
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(x_gc2, -BIG, 0.0), rmax=(0.0, BIG, z_slab_top)),
            medium=mats["c_si"]),
        # outer 220 nm c-Si slabs, through the PML on both sides
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(Lg, -BIG, 0.0), rmax=(BIG, BIG, z_slab_top)),
            medium=mats["c_si"]),
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(-BIG, -BIG, 0.0), rmax=(x_gc2 - Lg, BIG, z_slab_top)),
            medium=mats["c_si"]),
        # 150 nm c-Si floor across both grating regions
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(0.0, -BIG, 0.0), rmax=(Lg, BIG, z_trench_top)),
            medium=mats["c_si"]),
        td.Structure(geometry=td.Box.from_bounds(
            rmin=(x_gc2 - Lg, -BIG, 0.0), rmax=(x_gc2, BIG, z_trench_top)),
            medium=mats["c_si"]),
    ]

    # teeth (top 70 nm c-Si + 160 nm a-Si), first tooth abutting the link on
    # both couplers — GC2 is the mirror image of GC1
    tooth_w = g.duty_cycle * g.period
    for i in range(g.n_periods):
        # GC1: link attaches at x = 0, teeth march toward +x
        x0 = i * g.period
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x0, -BIG, z_trench_top), rmax=(x0 + tooth_w, BIG, z_slab_top)),
            medium=mats["c_si"]))
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x0, -BIG, z_slab_top), rmax=(x0 + tooth_w, BIG, z_overlay_top)),
            medium=mats["a_si"]))
        # GC2: link attaches at x = -l_link, teeth march toward -x
        x1 = x_gc2 - i * g.period
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x1 - tooth_w, -BIG, z_trench_top), rmax=(x1, BIG, z_slab_top)),
            medium=mats["c_si"]))
        structs.append(td.Structure(geometry=td.Box.from_bounds(
            rmin=(x1 - tooth_w, -BIG, z_slab_top), rmax=(x1, BIG, z_overlay_top)),
            medium=mats["a_si"]))
    return structs


def make_f2f_simulation(p: F2FParams, mats: dict | None = None) -> td.Simulation:
    """Assemble the full 2-D fiber-to-fiber simulation."""
    g = p.gc
    if mats is None:
        mats = F.make_materials(g)
    structures = build_f2f_structures(p, mats)

    freq0 = td.C_0 / g.lambda0
    lam_lo = g.lambda0 - g.bandwidth / 2
    lam_hi = g.lambda0 + g.bandwidth / 2
    freqs = td.C_0 / np.linspace(lam_hi, lam_lo, g.n_freqs)
    fwidth = (td.C_0 / lam_lo - td.C_0 / lam_hi) / 2

    z_overlay_top = g.t_si_slab + g.t_overlay
    z_mid_stack = 0.5 * (g.t_si_slab + g.t_overlay)
    z_mid_slab = 0.5 * g.t_si_slab
    Lg = g.grating_length
    x_gc2 = -p.l_link

    # --- input fiber: tilted Gaussian beam over GC1 -------------------------
    # angle_theta > 0 + angle_phi = 0 + direction='-'  ==> the propagation
    # axis is rotated +13 deg from +z and the beam travels along its negative,
    # i.e. downward with in-plane k toward -x (tidy3d GratingCoupler-notebook
    # convention) — coupling the slab mode toward the link at -x.
    x_fib1 = p.fiber_offset
    z_src = z_overlay_top + p.src_height
    fiber_in = td.GaussianBeam(
        center=(x_fib1, 0, z_src), size=(2 * g.mfd, td.inf, 0),
        source_time=td.GaussianPulse(freq0=freq0, fwidth=fwidth),
        direction="-", angle_theta=np.deg2rad(g.theta_deg), angle_phi=0.0,
        pol_angle=np.pi / 2,            # S-pol: E along y = TE
        waist_radius=g.waist_radius,    # MFD/2; waist at the source plane
        num_freqs=9, name="fiber_in")   # keeps the 1 W normalization broadband

    mode_spec = td.ModeSpec(num_modes=1, target_neff=S.TARGET_NEFF)
    d_clear = min(10.0, p.l_link / 3.0)  # keep mode monitors out of the beam spot

    # --- monitors ------------------------------------------------------------
    mode_in = td.ModeMonitor(                       # CE1: fiber 1 -> slab (-x)
        center=(-d_clear, 0, z_mid_slab), size=(0, td.inf, 3.0),
        freqs=freqs.tolist(), mode_spec=mode_spec, name="mode_in")
    mode_arrive = td.ModeMonitor(                   # power arriving at GC2
        center=(x_gc2 + d_clear, 0, z_mid_slab), size=(0, td.inf, 3.0),
        freqs=freqs.tolist(), mode_spec=mode_spec, name="mode_arrive")
    mode_past_in = td.ModeMonitor(                  # wrong-direction coupling
        center=(Lg + 2.0, 0, z_mid_slab), size=(0, td.inf, 3.0),
        freqs=freqs.tolist(), mode_spec=mode_spec, name="mode_past_in")
    mode_past_out = td.ModeMonitor(                 # un-diffracted past GC2
        center=(x_gc2 - Lg - 2.0, 0, z_mid_slab), size=(0, td.inf, 3.0),
        freqs=freqs.tolist(), mode_spec=mode_spec, name="mode_past_out")

    z_above = z_overlay_top + 0.7                   # same plane as gc_fdtd.py
    out_x_size = Lg + 8.0
    field_above_out = td.FieldMonitor(              # fiber-2 overlap plane
        center=(x_gc2 - 0.5 * Lg, 0, z_above), size=(out_x_size, td.inf, 0),
        freqs=freqs.tolist(), fields=("Ey", "Hx"), name="field_above_out")
    flux_down_out = td.FluxMonitor(                 # GC2 substrate leakage
        center=(x_gc2 - 0.5 * Lg, 0, -g.t_box + 0.2), size=(out_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_down_out")
    flux_down_in = td.FluxMonitor(                  # GC1 substrate leakage
        center=(0.5 * Lg, 0, -g.t_box + 0.2), size=(out_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_down_in")
    flux_src_down = td.FluxMonitor(                 # injection sanity (~ -1 W)
        center=(x_fib1, 0, z_src - 0.1), size=(2 * g.mfd, td.inf, 0),
        freqs=freqs.tolist(), name="flux_src_down")

    # --- domain --------------------------------------------------------------
    pad = 4.0
    sim_x_min = x_gc2 - Lg - pad - 0.5
    sim_x_max = Lg + pad
    sim_z_min = -g.t_box - 1.5
    sim_z_max = z_src + 0.6
    sim_size = (sim_x_max - sim_x_min, 0.0, sim_z_max - sim_z_min)
    sim_center = (0.5 * (sim_x_min + sim_x_max), 0.0, 0.5 * (sim_z_min + sim_z_max))

    field_xz = td.FieldMonitor(                     # downsampled overview
        center=(sim_center[0], 0, 0.5 * (sim_z_min + sim_z_max) + 0.25),
        size=(sim_size[0] - 1.0, td.inf, sim_size[2] - 1.0),
        freqs=[freq0], fields=("Ey",), interval_space=(20, 1, 4), name="field_xz")

    # --- grid ----------------------------------------------------------------
    dl_fine = [0.02, None, 0.015]                   # as in gc_fdtd.py
    z_fine = g.t_si_slab + g.t_overlay + 0.4
    refine_gc1 = td.MeshOverrideStructure(
        geometry=td.Box(center=(0.5 * Lg, 0, z_mid_stack),
                        size=(Lg + 1.0, td.inf, z_fine)), dl=dl_fine)
    refine_gc2 = td.MeshOverrideStructure(
        geometry=td.Box(center=(x_gc2 - 0.5 * Lg, 0, z_mid_stack),
                        size=(Lg + 1.0, td.inf, z_fine)), dl=dl_fine)
    overrides = [refine_gc1, refine_gc2]
    if p.link_dx is not None and p.l_link > 12.0:
        # uniform slab: relax the x-grid in the link interior (enforce=True is
        # required to win over the c-Si material-based refinement)
        overrides.append(td.MeshOverrideStructure(
            geometry=td.Box(center=(-p.l_link / 2, 0, 0),
                            size=(p.l_link - 8.0, td.inf, td.inf)),
            dl=[p.link_dx, None, None], enforce=True))

    return td.Simulation(
        center=sim_center, size=sim_size, structures=structures,
        sources=[fiber_in],
        monitors=[mode_in, mode_arrive, mode_past_in, mode_past_out,
                  field_above_out, flux_down_in, flux_down_out, flux_src_down,
                  field_xz],
        run_time=p.run_time,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(),
                                      z=td.Boundary.pml()),
        medium=mats["fluid"],
        grid_spec=td.GridSpec.auto(wavelength=g.lambda0,
                                   min_steps_per_wvl=g.min_steps_per_wvl,
                                   override_structures=overrides),
        symmetry=(0, 0, 0))


# ============================================================================
# Postprocessing
# ============================================================================
def _fiber_power(Ey_arr, Hx_arr, x_um, lam, dx, x_center, w0, theta_deg, n_clad):
    """Power coupled into the unit-power tilted-Gaussian fiber mode, in W —
    i.e. directly a fraction of the 1 W injected by the source. No division
    by any intermediate monitor power (cf. the normalization note above)."""
    Ey_f, Hx_f = F.fiber_gaussian_profile(x_um, lam, x_center=x_center, w0=w0,
                                          theta_deg=theta_deg, n_clad=n_clad)
    cross = (Ey_arr * np.conj(Hx_f) + np.conj(Ey_f) * Hx_arr).sum(axis=0) * dx
    return np.abs(cross) ** 2 / 16.0


def extract_f2f_kpis(sim_data, p: F2FParams) -> dict:
    """Fiber-to-fiber + per-coupler KPIs, all referenced to 1 W injected."""
    g = p.gc
    x_gc2 = -p.l_link

    fa = sim_data["field_above_out"]
    Ey = fa.Ey.squeeze()
    Hx = fa.Hx.squeeze()
    x_um = np.asarray(Ey.x.values)
    f = np.asarray(Ey.f.values)
    lam = td.C_0 / f
    Ey_arr = np.asarray(Ey.values)
    Hx_arr = np.asarray(Hx.values)
    dx = float(np.mean(np.diff(x_um)))

    # output fiber: parallel to the input fiber; above GC2 the beam tilts
    # toward -x, hence theta_deg = -g.theta_deg in the helper's convention
    theta_out = -g.theta_deg

    # optimize the receive-fiber position over the whole GC2 grating span
    # (open-ended scan + edge warning — avoids gc_fdtd.py's clamped optimum)
    x_lo, x_hi = x_gc2 - g.grating_length + 1.0, x_gc2 - 0.5
    x_grid = np.linspace(x_lo, x_hi, 61)
    peaks = [
        _fiber_power(Ey_arr, Hx_arr, x_um, lam, dx, xc, g.waist_radius,
                     theta_out, g.n_fluid).max() for xc in x_grid]
    i_best = int(np.argmax(peaks))
    x_fib2 = float(x_grid[i_best])
    edge_clamped = i_best in (0, len(x_grid) - 1)

    P_fib2 = _fiber_power(Ey_arr, Hx_arr, x_um, lam, dx, x_fib2, g.waist_radius,
                          theta_out, g.n_fluid)
    T_f2f = (S.XI ** 2) * P_fib2          # one lateral correction per coupler

    # mode-monitor quantities (1 W reference)
    a_in = sim_data["mode_in"].amps.sel(direction="-", mode_index=0).values
    ce_in_raw = np.abs(np.asarray(a_in)) ** 2
    a_arr = sim_data["mode_arrive"].amps.sel(direction="-", mode_index=0).values
    arrive_raw = np.abs(np.asarray(a_arr)) ** 2
    a_wrong = sim_data["mode_past_in"].amps.sel(direction="+", mode_index=0).values
    wrong_way = np.abs(np.asarray(a_wrong)) ** 2
    a_thru = sim_data["mode_past_out"].amps.sel(direction="-", mode_index=0).values
    past_gc2 = np.abs(np.asarray(a_thru)) ** 2

    P_src = -np.asarray(sim_data["flux_src_down"].flux)   # downward = -z flux

    order = np.argsort(lam)
    lam_s = lam[order]
    T_f2f, P_fib2 = T_f2f[order], P_fib2[order]
    ce_in_raw, arrive_raw = ce_in_raw[order], arrive_raw[order]
    wrong_way, past_gc2, P_src = wrong_way[order], past_gc2[order], P_src[order]

    il_db = -10.0 * np.log10(np.maximum(T_f2f, 1e-12))
    ce_pc_db = -0.5 * il_db               # paper's per-coupler extraction (IL/2)
    i_pk = int(np.argmax(T_f2f))

    def _bw(thresh_db):
        ok = np.where(ce_pc_db >= ce_pc_db[i_pk] - thresh_db)[0]
        return float(lam_s[ok[-1]] - lam_s[ok[0]]) if ok.size else 0.0

    ce_in = S.XI * ce_in_raw              # standalone per-coupler diagnostics
    with np.errstate(divide="ignore", invalid="ignore"):
        t_link = np.where(ce_in_raw > 1e-9, arrive_raw / np.maximum(ce_in_raw, 1e-30),
                          np.nan)
        ce_out = S.XI * np.where(arrive_raw > 1e-9,
                                 P_fib2 / np.maximum(arrive_raw, 1e-30), np.nan)

    return {
        "lambda_um": lam_s.tolist(),
        "t_f2f": T_f2f.tolist(),
        "il_f2f_db": il_db.tolist(),
        "ce_per_coupler_db": ce_pc_db.tolist(),
        "ce_in": ce_in.tolist(),
        "t_link": t_link.tolist(),
        "ce_out_given_arrival": ce_out.tolist(),
        "wrong_way_in": wrong_way.tolist(),
        "past_gc2": past_gc2.tolist(),
        "p_src_down": P_src.tolist(),
        "lambda_c_nm": float(lam_s[i_pk] * 1e3),
        "il_f2f_db_at_peak": float(il_db[i_pk]),
        "ce_per_coupler_db_at_peak": float(ce_pc_db[i_pk]),
        "ce_in_db_at_peak": float(10 * np.log10(max(ce_in[i_pk], 1e-12))),
        "ce_out_db_at_peak": float(10 * np.log10(max(ce_out[i_pk], 1e-12)))
        if np.isfinite(ce_out[i_pk]) else None,
        "t_link_at_peak": float(t_link[i_pk]) if np.isfinite(t_link[i_pk]) else None,
        "bw_1db_nm": 1e3 * _bw(1.0),      # on the per-coupler spectrum, like Fig. 4
        "bw_3db_nm": 1e3 * _bw(3.0),
        "x_fiber_out_used": x_fib2,
        "x_fiber_out_edge_clamped": bool(edge_clamped),
        "x_fiber_in": p.fiber_offset,
        "params": {**g.to_dict(), "l_link": p.l_link, "fiber_offset": p.fiber_offset,
                   "src_height": p.src_height, "link_dx": p.link_dx,
                   "run_time": p.run_time},
    }


# ============================================================================
# Helpers: input-position sweep + cloud driver (explicit opt-in only)
# ============================================================================
def make_input_position_sweep(p: F2FParams, offsets_um) -> dict:
    """{tag: Simulation} over input-fiber offsets, for a web.Batch. The input
    fiber is a source, so (unlike the output fiber) its position cannot be
    optimized in post — sweep it like the experimental alignment scan."""
    sims = {}
    for off in offsets_um:
        q = F2FParams(gc=p.gc, l_link=p.l_link, fiber_offset=float(off),
                      src_height=p.src_height, link_dx=p.link_dx,
                      run_time=p.run_time)
        sims[f"off_{1e3 * off:.0f}nm"] = make_f2f_simulation(q)
    return sims


def run_f2f(p: F2FParams, data_path=F2F_DATA, results_path=F2F_RESULTS,
            task_name="vermeulen2010_f2f") -> dict:
    """Submit to the tidy3d cloud (costs FlexCredits) and write the KPIs."""
    from tidy3d import web

    Path(data_path).parent.mkdir(parents=True, exist_ok=True)
    sim = make_f2f_simulation(p)
    sim_data = web.run(sim, task_name=task_name, path=str(data_path), verbose=True)
    kpis = extract_f2f_kpis(sim_data, p)
    Path(results_path).write_text(json.dumps(kpis, indent=2))
    print(f"wrote {results_path}")
    return kpis


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(
        description="Vermeulen-2010 fiber-to-fiber GC twin (build/validate by "
                    "default; --estimate / --run talk to the tidy3d cloud)")
    ap.add_argument("--link", type=float, default=300.0, help="link length, um")
    ap.add_argument("--plot", default=None,
                    help="save a geometry/setup PNG to this path")
    ap.add_argument("--estimate", action="store_true",
                    help="upload and estimate FlexCredit cost (needs API key)")
    ap.add_argument("--run", action="store_true",
                    help="run on the tidy3d cloud (costs FlexCredits; asks first)")
    args = ap.parse_args()

    params = F2FParams(l_link=args.link)
    simulation = make_f2f_simulation(params)
    nx, ny, nz = simulation.grid.num_cells
    n_steps = int(params.run_time / simulation.dt)
    print(f"fiber-to-fiber simulation built and validated:")
    print(f"  domain  : {simulation.size[0]:.1f} x {simulation.size[2]:.1f} um "
          f"(2-D), link = {params.l_link:.0f} um")
    print(f"  grid    : {nx} x {nz} = {nx * nz / 1e6:.2f} M cells, "
          f"{n_steps} time steps (dt = {simulation.dt:.2e} s)")
    print(f"  fibers  : in at x = {params.fiber_offset:.2f}, both tilted "
          f"{params.gc.theta_deg:.0f} deg, TE, MFD = {params.gc.mfd} um")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(3, 1, figsize=(14, 9))
        simulation.plot(y=0, ax=axes[0])
        axes[0].set_title("full fiber-to-fiber domain")
        simulation.plot(y=0, ax=axes[1])
        axes[1].set_xlim(-8, params.gc.grating_length + 6)
        axes[1].set_ylim(-2.6, 2.2)
        axes[1].set_title("GC1 (input, GaussianBeam fiber)")
        simulation.plot(y=0, ax=axes[2])
        axes[2].set_xlim(-params.l_link - params.gc.grating_length - 6,
                         -params.l_link + 8)
        axes[2].set_ylim(-2.6, 2.2)
        axes[2].set_title("GC2 (output, fiber-overlap plane)")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=110)
        print(f"  plot    : wrote {args.plot}")

    if args.estimate or args.run:
        import common
        common.load_dotenv()
        from tidy3d import web

        job = web.Job(simulation=simulation, task_name="vermeulen2010_f2f")
        cost = web.estimate_cost(job.task_id)
        print(f"  estimated cost: {cost} FlexCredits")
        if args.run:
            if input("  submit? [y/N] ").strip().lower() == "y":
                F2F_DATA.parent.mkdir(parents=True, exist_ok=True)
                sim_data_ = job.run(path=str(F2F_DATA))
                kpis_ = extract_f2f_kpis(sim_data_, params)
                F2F_RESULTS.write_text(json.dumps(kpis_, indent=2))
                print(f"  per-coupler CE at peak: "
                      f"{kpis_['ce_per_coupler_db_at_peak']:+.2f} dB "
                      f"(paper: {S.PAPER_CE_DB} dB), "
                      f"lambda_c = {kpis_['lambda_c_nm']:.1f} nm")
            else:
                print("  not submitted.")
