"""Consolidated tidy3d FDTD engine for the Vermeulen-2010 a-Si-overlay GC.

This module is the *only* file that imports ``tidy3d`` and talks to the cloud
(the fiber-to-fiber cross-check ``gc_fdtd_fiber_to_fiber.py`` builds on it).
It is imported lazily by ``run_stage.py --run`` and the ``figures/gen_*.py`` /
``cross_validation/`` generators; the replay path, ``validate.py`` and the
``digital_twin.py`` notebook never import it.

Key design points (the CE normalization is validated against a two-coupler
fiber-to-fiber replica of the paper's actual measurement — see the peak-CE
comparison section of ``README.md``):

* **Normalization.** CE(lambda) = XI * |overlap with the tilted-Gaussian fiber
  mode|^2 / 16, referenced to the *measured* power launched into the slab TE0
  mode (a ``mode_launch`` ModeMonitor right after the source) — NOT to the
  upward-monitor power (that is the overlap *quality* of whatever radiates
  up, blind to directionality/R/T loss) and NOT to the nominal 1 W (any
  uncaptured power would then be mis-attributed to the device). The executed
  baseline agrees with the fiber-to-fiber replica's per-coupler extraction
  to < 0.01 dB (-1.53 vs -1.53 dB; paper: -1.6 dB).
* **Geometry hygiene.** The access waveguide and trailing slab extend through
  the PML (no facets inside the domain) and every monitor fits inside a
  properly sized domain.
* **Robust postprocessing.** The fiber position is optimized over the whole
  grating span (coarse + fine pass, edge-clamp warning); bandwidths are
  contiguous around the peak with interpolated crossings; an energy-budget
  closure KPI ((up+down+R+T)/P_launch ~ 1) guards against normalization
  regressions.
* **Explicit assumptions / knobs.** The index-matching fluid fills the etched
  slits by default (set ``n_slit=1.0`` on :class:`CGCParams` for air-filled
  slits — a testable alternative for part of the +71 nm lambda_c offset at
  the nominal etch); grating-region mesh overrides are exposed for
  convergence checks.

Method: a faithful 2-D (x, z) model — emit the slab TE0 mode, overlap the
upward near field with a tilted Gaussian fiber mode (Snyder & Love) in post,
scaled by the lateral finite-width factor XI ~ 0.97 (a modeling correction;
see ``gc_specs.py``). The paper reports ~80 % simulated efficiency (Sec. 2)
but does not state its solver; this engine is the twin's own reconstruction.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tidy3d as td

import gc_specs as S

# Use tidy3d's dispersive material library for c-Si / SiO2 (valid across the
# 1.45-1.62 um band). False -> constant-n fallback at 1530 nm (fast studies).
USE_DISPERSIVE_MATERIALS = True


# ============================================================================
# Materials
# ============================================================================
def make_materials(p: S.GCParams, *, cSi_variant: str = "Palik_Lossless",
                   aSi_n: float | None = None,
                   sio2_variant: str = "Palik_Lossless") -> dict:
    """Material set for one simulation.

    Dispersive c-Si / SiO2 come from the tidy3d library (a-Si has no dispersive
    variant valid in our band -> constant n). ``cSi_variant`` / ``sio2_variant``
    / ``aSi_n`` are exposed so the material-sensitivity calibration
    (cross_validation/) can swap them; defaults reproduce the validated setup."""
    a_si = td.Medium(permittivity=(S.N_ASI if aSi_n is None else aSi_n) ** 2)
    fluid = td.Medium(permittivity=p.n_fluid ** 2)
    if USE_DISPERSIVE_MATERIALS:
        return {
            "c_si": td.material_library["cSi"][cSi_variant],
            "a_si": a_si,
            "sio2": td.material_library["SiO2"][sio2_variant],
            "fluid": fluid,
        }
    return {
        "c_si": td.Medium(permittivity=S.N_CSI ** 2),
        "a_si": a_si,
        "sio2": td.Medium(permittivity=S.N_SIO2 ** 2),
        "fluid": fluid,
    }


# ============================================================================
# Parameters (extended knobs; plain gc_specs.GCParams is accepted everywhere)
# ============================================================================
@dataclass(frozen=True)
class CGCParams(S.GCParams):
    """GCParams + the engine's extra knobs (defaults = the validated operating
    point, so results built from plain ``S.GCParams`` are identical)."""

    n_slit: float | None = None   # None -> background fluid fills the slits
                                  # (documented assumption); 1.0 -> air slits
    dx_grating: float = 0.020     # x mesh override in the grating region, um
    dz_grating: float = 0.015     # z mesh override in the grating region, um
    margin_left: float = 8.0      # domain margin left of the grating, um
    margin_right: float = 6.0     # domain margin right of the grating end, um


def _knob(p, name, default):
    """Extended-knob accessor so plain ``S.GCParams`` instances keep working
    (cross_validation/ builds those)."""
    return getattr(p, name, default)


# ============================================================================
# Geometry
# ============================================================================
def build_structures(p: S.GCParams, mats: dict) -> list:
    """Layer stack + uniform overlay grating in (x, z); z = 0 at the BOX top.
    All slabs extend through the PML — no facets inside the domain."""
    BIG = 1000.0
    z_slab_top = p.t_si_slab                    # 0.220
    z_overlay_top = z_slab_top + p.t_overlay    # 0.380
    z_box_bot = -p.t_box                        # -2.0
    z_trench_top = p.t_si_trench                # 0.150 (c-Si left after the etch)
    L = p.grating_length

    structs = [
        td.Structure(geometry=td.Box.from_bounds(          # Si substrate
            rmin=(-BIG, -BIG, -BIG), rmax=(BIG, BIG, z_box_bot)),
            medium=mats["c_si"]),
        td.Structure(geometry=td.Box.from_bounds(          # buried oxide
            rmin=(-BIG, -BIG, z_box_bot), rmax=(BIG, BIG, 0.0)),
            medium=mats["sio2"]),
        td.Structure(geometry=td.Box.from_bounds(          # access wg, through PML
            rmin=(-BIG, -BIG, 0.0), rmax=(0.0, BIG, z_slab_top)),
            medium=mats["c_si"]),
        td.Structure(geometry=td.Box.from_bounds(          # 150 nm grating floor
            rmin=(0.0, -BIG, 0.0), rmax=(L, BIG, z_trench_top)),
            medium=mats["c_si"]),
        td.Structure(geometry=td.Box.from_bounds(          # trailing slab, through PML
            rmin=(L, -BIG, 0.0), rmax=(BIG, BIG, z_slab_top)),
            medium=mats["c_si"]),
    ]

    tooth_w = p.duty_cycle * p.period
    n_slit = _knob(p, "n_slit", None)
    slit_medium = None if n_slit is None else td.Medium(permittivity=n_slit ** 2)
    for i in range(p.n_periods):
        x0 = i * p.period
        x1 = x0 + tooth_w
        structs.append(td.Structure(geometry=td.Box.from_bounds(   # tooth c-Si cap
            rmin=(x0, -BIG, z_trench_top), rmax=(x1, BIG, z_slab_top)),
            medium=mats["c_si"]))
        structs.append(td.Structure(geometry=td.Box.from_bounds(   # a-Si overlay
            rmin=(x0, -BIG, z_slab_top), rmax=(x1, BIG, z_overlay_top)),
            medium=mats["a_si"]))
        if slit_medium is not None:                                # explicit slit fill
            structs.append(td.Structure(geometry=td.Box.from_bounds(
                rmin=(x1, -BIG, z_trench_top), rmax=(x0 + p.period, BIG, z_overlay_top)),
                medium=slit_medium))
    return structs


def make_simulation(p: S.GCParams, mats: dict | None = None) -> td.Simulation:
    """Assemble the full 2-D simulation for parameters ``p``."""
    if mats is None:
        mats = make_materials(p)
    structures = build_structures(p, mats)

    freq0 = td.C_0 / p.lambda0
    lam_lo = p.lambda0 - p.bandwidth / 2
    lam_hi = p.lambda0 + p.bandwidth / 2
    freqs = td.C_0 / np.linspace(lam_hi, lam_lo, p.n_freqs)
    fwidth = (td.C_0 / lam_lo - td.C_0 / lam_hi) / 2

    z_overlay_top = p.t_si_slab + p.t_overlay
    z_mid = 0.5 * (p.t_si_slab + p.t_overlay)
    L = p.grating_length
    x_src = -1.5

    # domain sized so every monitor fits inside with real margins
    sim_x_min = -_knob(p, "margin_left", 8.0)
    sim_x_max = L + _knob(p, "margin_right", 6.0)
    sim_z_min = -p.t_box - 1.5
    z_above = z_overlay_top + 0.7
    sim_z_max = z_above + 0.7
    sim_size = (sim_x_max - sim_x_min, 0.0, sim_z_max - sim_z_min)
    sim_center = (0.5 * (sim_x_min + sim_x_max), 0.0, 0.5 * (sim_z_min + sim_z_max))

    mode_spec = td.ModeSpec(num_modes=1, target_neff=S.TARGET_NEFF)
    mode_source = td.ModeSource(
        center=(x_src, 0, z_mid), size=(0, td.inf, 3.0),
        source_time=td.GaussianPulse(freq0=freq0, fwidth=fwidth), direction="+",
        mode_spec=mode_spec, mode_index=0, num_freqs=9, name="slab_mode")

    # measured launched power — the CE normalization reference
    mode_launch = td.ModeMonitor(
        center=(-0.75, 0, z_mid), size=(0, td.inf, 3.0), freqs=freqs.tolist(),
        mode_spec=mode_spec, name="mode_launch")

    nf_x_size = (sim_x_max - sim_x_min) - 2.0       # fits inside the domain
    nf_x_center = 0.5 * (sim_x_min + sim_x_max)
    field_above = td.FieldMonitor(
        center=(nf_x_center, 0, z_above), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), fields=("Ey", "Hx"), name="field_above")
    flux_up = td.FluxMonitor(
        center=(nf_x_center, 0, z_above - 0.05), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_up")
    flux_down = td.FluxMonitor(
        center=(nf_x_center, 0, -p.t_box + 0.2), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_down")
    flux_back = td.ModeMonitor(
        center=(x_src - 0.5, 0, z_mid), size=(0, td.inf, 3.0), freqs=freqs.tolist(),
        mode_spec=mode_spec, name="back_reflection")
    flux_fwd = td.ModeMonitor(
        center=(L + 2.0, 0, z_mid), size=(0, td.inf, 3.0), freqs=freqs.tolist(),
        mode_spec=mode_spec, name="transmitted")
    field_xz = td.FieldMonitor(
        center=(nf_x_center, 0, 0.5 * (z_above + (-p.t_box))),
        size=(nf_x_size, td.inf, z_above + p.t_box + 0.5), freqs=[freq0],
        fields=("Ey",), name="field_xz")

    refine_grating = td.MeshOverrideStructure(
        geometry=td.Box(center=(0.5 * L, 0, z_mid),
                        size=(L + 1.0, td.inf, p.t_si_slab + p.t_overlay + 0.4)),
        dl=[_knob(p, "dx_grating", 0.020), None, _knob(p, "dz_grating", 0.015)])

    return td.Simulation(
        center=sim_center, size=sim_size, structures=structures,
        sources=[mode_source],
        monitors=[mode_launch, field_above, flux_up, flux_down, flux_back,
                  flux_fwd, field_xz],
        run_time=p.run_time,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(),
                                      z=td.Boundary.pml()),
        medium=mats["fluid"],
        grid_spec=td.GridSpec.auto(wavelength=p.lambda0,
                                   min_steps_per_wvl=p.min_steps_per_wvl,
                                   override_structures=[refine_grating]),
        symmetry=(0, 0, 0))


# ============================================================================
# Postprocessing
# ============================================================================
def fiber_gaussian_profile(x_um, lam_um, *, x_center, w0, theta_deg, n_clad=S.N_CLAD):
    """Tilted-Gaussian fiber mode (Ey, Hx) at the monitor plane, each frequency
    column normalized to unit upward Poynting flux per unit y."""
    cos_t = np.cos(np.radians(theta_deg))
    sin_t = np.sin(np.radians(theta_deg))
    k0 = 2.0 * np.pi / lam_um
    kx = n_clad * k0 * sin_t
    w_x = w0 / cos_t
    xg = x_um[:, None]
    Ey = np.exp(-(xg - x_center) ** 2 / w_x ** 2) * np.exp(1j * kx[None, :] * xg)
    Hx = -(n_clad * cos_t / td.ETA_0) * Ey
    dx = float(x_um[1] - x_um[0])
    Pz = 0.5 * np.real(-Ey * np.conj(Hx)).sum(axis=0) * dx
    norm = np.sqrt(np.maximum(Pz, 1e-30))
    return Ey / norm[None, :], Hx / norm[None, :]


def _overlap_power(Ey_arr, Hx_arr, x_um, lam, dx, x_center, w0, theta_deg, n_clad):
    """|overlap with the unit-power tilted-Gaussian fiber mode|^2 / 16 — the
    power coupled into the fiber mode, in W (no further normalization)."""
    Ey_f, Hx_f = fiber_gaussian_profile(x_um, lam, x_center=x_center, w0=w0,
                                        theta_deg=theta_deg, n_clad=n_clad)
    cross = (Ey_arr * np.conj(Hx_f) + np.conj(Ey_f) * Hx_arr).sum(axis=0) * dx
    return np.abs(cross) ** 2 / 16.0


def _bandwidth_nm(lam_um_sorted, ce_db, i_peak, thresh_db) -> float:
    """Contiguous bandwidth around the peak, linearly interpolated."""
    thr = ce_db[i_peak] - thresh_db
    lo_i = i_peak
    while lo_i > 0 and ce_db[lo_i - 1] >= thr:
        lo_i -= 1
    hi_i = i_peak
    while hi_i < len(ce_db) - 1 and ce_db[hi_i + 1] >= thr:
        hi_i += 1
    if lo_i == 0:
        lam_lo = lam_um_sorted[0]
    else:
        lam_lo = np.interp(thr, [ce_db[lo_i - 1], ce_db[lo_i]],
                           [lam_um_sorted[lo_i - 1], lam_um_sorted[lo_i]])
    if hi_i == len(ce_db) - 1:
        lam_hi = lam_um_sorted[-1]
    else:
        lam_hi = np.interp(thr, [ce_db[hi_i + 1], ce_db[hi_i]],
                           [lam_um_sorted[hi_i + 1], lam_um_sorted[hi_i]])
    return float(1e3 * (lam_hi - lam_lo))


def extract_kpis(sim_data, p: S.GCParams) -> dict:
    """CE(lambda) referenced to the measured launched mode power, with the
    wide+fine fiber-position scan and contiguous interpolated bandwidths.

    Falls back to the nominal 1 W (and flags it) on datasets without the
    ``mode_launch`` monitor."""
    fa = sim_data["field_above"]
    Ey = fa.Ey.squeeze()
    Hx = fa.Hx.squeeze()
    x_um = np.asarray(Ey.x.values)
    f = np.asarray(Ey.f.values)
    lam = td.C_0 / f
    Ey_arr = np.asarray(Ey.values)
    Hx_arr = np.asarray(Hx.values)
    dx = float(np.mean(np.diff(x_um)))

    monitor_names = {m.name for m in sim_data.simulation.monitors}

    # ---- normalization reference --------------------------------------------
    if "mode_launch" in monitor_names:
        a = sim_data["mode_launch"].amps.sel(direction="+", mode_index=0).values
        P_launch = np.abs(np.asarray(a)) ** 2
        launch_measured = True
    else:
        P_launch = np.ones_like(lam)
        launch_measured = False
        warnings.warn("no mode_launch monitor in this dataset — CE normalized "
                      "to the nominal 1 W injection (any uncaptured power is "
                      "then mis-attributed to the device).")

    P_up = np.maximum(0.5 * np.real(-Ey_arr * np.conj(Hx_arr)).sum(axis=0) * dx,
                      1e-30)             # diagnostic only — NOT the CE reference

    # ---- fiber position: coarse full-span scan + fine pass -------------------
    w0 = p.waist_radius
    x_lo, x_hi = 0.5, p.grating_length - 0.5
    coarse = np.linspace(x_lo, x_hi, 61)
    peaks = [_overlap_power(Ey_arr, Hx_arr, x_um, lam, dx, xc, w0,
                            p.theta_deg, p.n_fluid).max() for xc in coarse]
    xc0 = float(coarse[int(np.argmax(peaks))])
    fine = np.linspace(max(x_lo, xc0 - 0.6), min(x_hi, xc0 + 0.6), 25)
    peaks_f = [_overlap_power(Ey_arr, Hx_arr, x_um, lam, dx, xc, w0,
                              p.theta_deg, p.n_fluid).max() for xc in fine]
    x_center = float(fine[int(np.argmax(peaks_f))])
    edge_clamped = bool(np.isclose(x_center, x_lo) or np.isclose(x_center, x_hi))
    if edge_clamped:
        warnings.warn(f"fiber-position optimum sits on the scan edge "
                      f"(x = {x_center:.2f} um) — widen the scan range.")

    # ---- spectra ---------------------------------------------------------------
    P_fib = _overlap_power(Ey_arr, Hx_arr, x_um, lam, dx, x_center, w0,
                           p.theta_deg, p.n_fluid)
    ce = S.XI * P_fib / P_launch                  # CE vs the measured launch
    ce_vs_1w = S.XI * P_fib                       # diagnostic: nominal-1W CE
    overlap_quality = P_fib / P_up                # diagnostic: P_fib / P_up

    if "back_reflection" in monitor_names:
        bk = sim_data["back_reflection"].amps.sel(direction="-", mode_index=0).values
        R = np.abs(np.asarray(bk)) ** 2 / P_launch
    else:
        R = np.zeros_like(P_launch)
    if "transmitted" in monitor_names:
        fw = sim_data["transmitted"].amps.sel(direction="+", mode_index=0).values
        T = np.abs(np.asarray(fw)) ** 2 / P_launch
    else:
        T = np.zeros_like(P_launch)

    flux_up_w = np.abs(np.asarray(sim_data["flux_up"].flux))
    flux_dn_w = np.abs(np.asarray(sim_data["flux_down"].flux))
    drn = flux_up_w / np.maximum(flux_up_w + flux_dn_w, 1e-30)
    budget = (flux_up_w + flux_dn_w) / P_launch + R + T   # ~1 if all is well

    order = np.argsort(lam)
    lam_s = lam[order]
    ce, ce_vs_1w, overlap_quality = ce[order], ce_vs_1w[order], overlap_quality[order]
    R, T, drn, budget = R[order], T[order], drn[order], budget[order]
    P_launch_s, P_up_s = P_launch[order], P_up[order]

    ce_db = 10.0 * np.log10(np.maximum(ce, 1e-12))
    i_pk = int(np.argmax(ce))

    return {
        "lambda_um": lam_s.tolist(),
        "ce": ce.tolist(), "ce_db": ce_db.tolist(),
        "ce_vs_1w": ce_vs_1w.tolist(),
        "overlap_quality": overlap_quality.tolist(),
        "p_launch": P_launch_s.tolist(),
        "back_refl": R.tolist(), "transmitted": T.tolist(),
        "directionality": drn.tolist(),
        "budget_closure": budget.tolist(),
        "lambda_c": float(lam_s[i_pk]),
        "lambda_c_nm": float(lam_s[i_pk] * 1e3),
        "ce_peak": float(ce[i_pk]), "ce_peak_db": float(ce_db[i_pk]),
        "ce_peak_db_vs_1w": float(10 * np.log10(max(ce_vs_1w[i_pk], 1e-12))),
        "overlap_quality_at_lc": float(overlap_quality[i_pk]),
        "bw_1db_nm": _bandwidth_nm(lam_s, ce_db, i_pk, 1.0),
        "bw_3db_nm": _bandwidth_nm(lam_s, ce_db, i_pk, 3.0),
        "directionality_at_lc": float(drn[i_pk]),
        "directionality_band_avg": float(np.mean(drn)),
        "back_refl_at_lc": float(R[i_pk]),
        "transmitted_at_lc": float(T[i_pk]),
        "p_launch_at_lc": float(P_launch_s[i_pk]),
        "p_up_at_lc": float(P_up_s[i_pk]),
        "budget_closure_at_lc": float(budget[i_pk]),
        "x_center_used": x_center,
        "x_center_edge_clamped": edge_clamped,
        "launch_power_measured": bool(launch_measured),
    }


def kpis_from_data(sim_data, p: S.GCParams) -> dict:
    """Compatibility wrapper (the figure / calibration generators call this)."""
    return extract_kpis(sim_data, p)


def directionality(sim_data) -> np.ndarray:
    """Upward fraction of the total emitted power (paper's 'directionality')."""
    flux_up = np.abs(np.asarray(sim_data["flux_up"].flux))
    flux_dn = np.abs(np.asarray(sim_data["flux_down"].flux))
    return np.asarray(flux_up / np.maximum(flux_up + flux_dn, 1e-30))


# ============================================================================
# Driver: build + run + KPIs straight from a stage verification dict
# ============================================================================
def run_from_verification(vrf: dict, data_path: str | Path, task_name: str) -> dict:
    """Build the simulation described by ``vrf['sim_params']``, submit it to the
    tidy3d cloud, and return the KPI dict (consumed by common.run_stage_main).

    Builders:
      * ``baseline`` — one sim at the (period, duty_cycle, etch) operating point.
    """
    from tidy3d import web

    sp = vrf["sim_params"]
    builder = sp.get("builder")
    if builder == "baseline":
        p = CGCParams(
            period=sp.get("period_um", S.PERIOD),
            duty_cycle=sp.get("duty_cycle", S.DUTY_CYCLE),
            t_etch_csi=sp.get("t_etch_csi", S.T_ETCH_NOMINAL),
            n_periods=sp.get("n_periods", S.N_PERIODS),
            theta_deg=sp.get("theta_deg", S.THETA_DEG),
            mfd=sp.get("mfd", S.MFD),
            n_fluid=sp.get("n_fluid", S.N_FLUID),
            min_steps_per_wvl=sp.get("min_steps_per_wvl", 25),
            n_freqs=sp.get("n_freqs", 121),
            bandwidth=sp.get("bandwidth", 0.250),
            n_slit=sp.get("n_slit", None),
        )
        sim = make_simulation(p)
        sim_data = web.run(sim, task_name=task_name, path=str(data_path), verbose=True)
        kpis = extract_kpis(sim_data, p)
        kpis["params"] = p.to_dict()
        return kpis
    raise ValueError(f"unknown builder {builder!r}")


# ============================================================================
# Sweep helpers (used by the figure generators / calibration)
# ============================================================================
def run_sweep(periods_nm=None, duty_cycles=None, *, t_etch_csi=S.T_ETCH_NOMINAL,
              bandwidth=0.250, folder_name="vermeulen2010_sweep", path_dir=None):
    """Run the full (Lambda x DC) grid for Fig. 4 and return {tag: kpis}."""
    from tidy3d import web

    periods_nm = periods_nm or S.SWEEP_PERIODS_NM
    duty_cycles = duty_cycles or S.SWEEP_DUTY_CYCLES
    sims, params = {}, {}
    for period_nm in periods_nm:
        for dc in duty_cycles:
            tag = f"L{period_nm}_DC{int(round(dc*100))}"
            p = CGCParams(period=period_nm * 1e-3, duty_cycle=dc,
                          t_etch_csi=t_etch_csi, bandwidth=bandwidth)
            sims[tag] = make_simulation(p)
            params[tag] = p
    batch = web.Batch(simulations=sims, folder_name=folder_name)
    bd = batch.run(path_dir=str(path_dir) if path_dir else None)
    # Keep only the scalar KPIs the Fig. 4 plots / tables need — the per-point
    # 121-pt spectra would bloat the committed sweep file ~40x for no use.
    scalars = ("lambda_c_nm", "ce_peak_db", "bw_1db_nm", "bw_3db_nm",
               "directionality_at_lc", "p_launch_at_lc", "budget_closure_at_lc",
               "x_center_used", "x_center_edge_clamped")
    out = {}
    for tag in sims:
        kpis = kpis_from_data(bd[tag], params[tag])
        out[tag] = {k: kpis[k] for k in scalars}
        out[tag]["params"] = params[tag].to_dict()
    return out


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(
        description="Vermeulen-2010 single-device GC engine — builds and "
                    "validates locally; cloud runs go through run_stage.py "
                    "(baseline) or figures/gen_fig4.py --run (Fig. 4 sweeps)")
    ap.add_argument("--etch", type=float, default=S.T_ETCH_NOMINAL * 1e3,
                    help="c-Si etch depth in nm (70 nominal)")
    ap.add_argument("--air-slits", action="store_true",
                    help="fill the etched slits with air instead of fluid")
    ap.add_argument("--fine", action="store_true",
                    help="convergence grid (10/8 nm overrides, 40 steps/wvl)")
    ap.add_argument("--plot", default=None, help="save a setup PNG to this path")
    args = ap.parse_args()

    kw = dict(t_etch_csi=args.etch * 1e-3,
              n_slit=(1.0 if args.air_slits else None))
    if args.fine:
        kw.update(dx_grating=0.010, dz_grating=0.008, min_steps_per_wvl=40)
    params = CGCParams(**kw)
    simulation = make_simulation(params)
    nx, _, nz = simulation.grid.num_cells
    print("single-device simulation built and validated:")
    print(f"  domain : {simulation.size[0]:.1f} x {simulation.size[2]:.1f} um, "
          f"{nx} x {nz} = {nx * nz / 1e6:.2f} M cells")
    print(f"  etch {params.t_etch_csi * 1e3:.0f} nm | slits "
          f"{'air' if params.n_slit == 1.0 else 'fluid'} | grid "
          f"{params.dx_grating * 1e3:.0f}/{params.dz_grating * 1e3:.0f} nm")
    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(12, 4))
        simulation.plot(y=0, ax=ax)
        fig.tight_layout()
        fig.savefig(args.plot, dpi=110)
        print(f"  plot   : wrote {args.plot}")
