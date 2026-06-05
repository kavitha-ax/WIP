"""Consolidated tidy3d FDTD engine for the Vermeulen-2010 a-Si-overlay GC.

This module is the *only* file that imports ``tidy3d`` and talks to the cloud.
It is imported lazily by ``run_stage.py --run`` and by the ``figures/gen_*.py`` /
``cross_validation/`` generators; the default (replay) path, ``validate.py`` and
the ``digital_twin.py`` notebook never import it, so they run with only
numpy / pandas / matplotlib and need no cloud credentials.

It holds the single geometry builder + the validated postprocessing:

* :func:`build_structures` / :func:`make_simulation` — the 2-D (x, z) layer
  stack + uniform overlay grating (tooth = 220 nm c-Si + 160 nm a-Si; trench =
  150 nm c-Si only), a slab-TE0 ``ModeSource`` injector, an upward FieldMonitor
  + flux / mode monitors.
* :func:`extract_kpis` — the Snyder-Love power overlap of the upward near field
  with a tilted Gaussian fiber mode (MFD 10.4 um), scaled by the lateral
  3-D -> 2-D factor XI = 0.97, giving CE(lambda), peak CE, lambda_c and the
  1-dB / 3-dB bandwidths. The fiber's lateral position is optimized once (mimics
  experimental fiber alignment).
* :func:`directionality` — upward power fraction from the flux monitors.

Method: a faithful 2-D model of the device — emit the slab mode, overlap the
upward field with a tilted Gaussian in post (the planarity constraint forbids a
tilted GaussianBeam input in 2-D). The paper reports ~80 % simulated efficiency
(Sec. 2) but does NOT state its own solver/method, so this is the twin's own
reconstruction, not a transcription. See ``gc_specs.py`` for every paper number.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import tidy3d as td

import gc_specs as S

# Use tidy3d's dispersive material library for c-Si / SiO2 (valid across the
# 1.45-1.62 um band). False -> constant-n fallback at 1530 nm (fast studies).
USE_DISPERSIVE_MATERIALS = True

Z0 = 376.730313668  # free-space impedance, Ohm
INF = 100.0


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
# Geometry
# ============================================================================
def build_structures(p: S.GCParams, mats: dict) -> list:
    """Layer stack + uniform overlay grating in (x, z); z = 0 at the BOX top."""
    BIG = 100.0
    z_slab_top = p.t_si_slab                    # 0.220
    z_overlay_top = z_slab_top + p.t_overlay    # 0.380
    z_box_bot = -p.t_box                        # -2.0
    z_trench_top = p.t_si_trench                # 0.150 (c-Si left after the etch)

    x_wg_in = -3.0
    x_grating_start = 0.0
    x_grating_end = p.grating_length
    x_post = x_grating_end + 3.0

    structs = []
    # Si substrate (semi-infinite, below BOX)
    structs.append(td.Structure(
        geometry=td.Box.from_bounds(rmin=(-BIG, -BIG, -BIG), rmax=(BIG, BIG, z_box_bot)),
        medium=mats["c_si"]))
    # Buried oxide
    structs.append(td.Structure(
        geometry=td.Box.from_bounds(rmin=(-BIG, -BIG, z_box_bot), rmax=(BIG, BIG, 0.0)),
        medium=mats["sio2"]))
    # Full 220 nm c-Si access waveguide (before the grating)
    structs.append(td.Structure(
        geometry=td.Box.from_bounds(rmin=(x_wg_in, -BIG, 0.0), rmax=(x_grating_start, BIG, z_slab_top)),
        medium=mats["c_si"]))
    # Bottom 150 nm c-Si everywhere across the grating (etch removes top 70 nm)
    structs.append(td.Structure(
        geometry=td.Box.from_bounds(rmin=(x_grating_start, -BIG, 0.0), rmax=(x_post, BIG, z_trench_top)),
        medium=mats["c_si"]))
    # Full 220 nm c-Si trailing slab after the grating
    structs.append(td.Structure(
        geometry=td.Box.from_bounds(rmin=(x_grating_end, -BIG, 0.0), rmax=(x_post, BIG, z_slab_top)),
        medium=mats["c_si"]))

    # Per-period teeth: top 70 nm c-Si + 160 nm a-Si overlay (unetched stack)
    tooth_w = p.duty_cycle * p.period
    for i in range(p.n_periods):
        x0 = x_grating_start + i * p.period
        x1 = x0 + tooth_w
        structs.append(td.Structure(  # top 70 nm c-Si of the tooth
            geometry=td.Box.from_bounds(rmin=(x0, -BIG, z_trench_top), rmax=(x1, BIG, z_slab_top)),
            medium=mats["c_si"]))
        structs.append(td.Structure(  # 160 nm a-Si overlay
            geometry=td.Box.from_bounds(rmin=(x0, -BIG, z_slab_top), rmax=(x1, BIG, z_overlay_top)),
            medium=mats["a_si"]))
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
    x_src = -1.5

    mode_source = td.ModeSource(
        center=(x_src, 0, z_mid), size=(0, td.inf, 3.0),
        source_time=td.GaussianPulse(freq0=freq0, fwidth=fwidth), direction="+",
        mode_spec=td.ModeSpec(num_modes=1, target_neff=S.TARGET_NEFF), mode_index=0,
        num_freqs=9, name="slab_mode")

    z_above = z_overlay_top + 0.7
    nf_x_size = p.grating_length + 2.0 * p.mfd
    field_above = td.FieldMonitor(
        center=(0.5 * p.grating_length, 0, z_above), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), fields=("Ey", "Hx"), name="field_above")
    flux_up = td.FluxMonitor(
        center=(0.5 * p.grating_length, 0, z_above - 0.05), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_up")
    flux_down = td.FluxMonitor(
        center=(0.5 * p.grating_length, 0, -p.t_box + 0.2), size=(nf_x_size, td.inf, 0),
        freqs=freqs.tolist(), name="flux_down")
    flux_back = td.ModeMonitor(
        center=(x_src - 0.5, 0, z_mid), size=(0, td.inf, 3.0), freqs=freqs.tolist(),
        mode_spec=td.ModeSpec(num_modes=1, target_neff=S.TARGET_NEFF), name="back_reflection")
    flux_fwd = td.ModeMonitor(
        center=(p.grating_length + 1.0, 0, z_mid), size=(0, td.inf, 3.0), freqs=freqs.tolist(),
        mode_spec=td.ModeSpec(num_modes=1, target_neff=S.TARGET_NEFF), name="transmitted")
    field_xz = td.FieldMonitor(
        center=(0.5 * p.grating_length, 0, 0.5 * (z_above + (-p.t_box))),
        size=(nf_x_size, td.inf, z_above + p.t_box + 0.5), freqs=[freq0],
        fields=("Ey",), name="field_xz")

    pad = 1.0
    sim_x_min = -3.0 - pad
    sim_x_max = p.grating_length + 3.0 + pad
    sim_z_min = -p.t_box - 1.5
    sim_z_max = z_above + 0.7
    sim_size = (sim_x_max - sim_x_min, 0.0, sim_z_max - sim_z_min)
    sim_center = (0.5 * (sim_x_min + sim_x_max), 0.0, 0.5 * (sim_z_min + sim_z_max))

    refine_grating = td.MeshOverrideStructure(
        geometry=td.Box(center=(0.5 * p.grating_length, 0, z_mid),
                        size=(p.grating_length + 1.0, td.inf, p.t_si_slab + p.t_overlay + 0.4)),
        dl=[0.02, None, 0.015])  # 20 nm in x, 15 nm in z

    return td.Simulation(
        center=sim_center, size=sim_size, structures=structures, sources=[mode_source],
        monitors=[field_above, flux_up, flux_down, flux_back, flux_fwd, field_xz],
        run_time=p.run_time,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(),
                                      z=td.Boundary.pml()),
        medium=mats["fluid"],
        grid_spec=td.GridSpec.auto(wavelength=p.lambda0, min_steps_per_wvl=p.min_steps_per_wvl,
                                   override_structures=[refine_grating]),
        symmetry=(0, 0, 0))


# ============================================================================
# Postprocessing (validated; identical math to the original engine)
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
    Hx = -(n_clad * cos_t / Z0) * Ey
    dx = float(x_um[1] - x_um[0])
    Pz = 0.5 * np.real(-Ey * np.conj(Hx)).sum(axis=0) * dx
    norm = np.sqrt(np.maximum(Pz, 1e-30))
    return Ey / norm[None, :], Hx / norm[None, :]


def _ce_for_xcenter(Ey_arr, Hx_arr, x_um, lam, dx, P_sim, x_center, w0, theta_deg, n_clad):
    Ey_fib, Hx_fib = fiber_gaussian_profile(x_um, lam, x_center=x_center, w0=w0,
                                            theta_deg=theta_deg, n_clad=n_clad)
    cross = (Ey_arr * np.conj(Hx_fib) + np.conj(Ey_fib) * Hx_arr).sum(axis=0) * dx
    return np.abs(cross) ** 2 / (16.0 * P_sim)


def extract_kpis(sim_data, *, x_center, w0, theta_deg, n_clad=S.N_CLAD,
                 optimize_xcenter=True) -> dict:
    """CE(lambda) from the upward near field via a tilted-Gaussian overlap.

        eta = (1/16) |int(Ey_sim Hx_fib* + Ey_fib* Hx_sim) dx|^2 / (P_sim P_fib)

    with both fields unit-power-normalized (so eta is directly the power coupling
    efficiency), scaled by the lateral 3-D->2-D factor XI. ``optimize_xcenter``
    sweeps the fiber position and keeps the one maximizing the peak CE (mimics
    experimental fiber alignment)."""
    fa = sim_data["field_above"]
    Ey = fa.Ey.squeeze()
    Hx = fa.Hx.squeeze()
    x_um = np.asarray(Ey.x.values)
    f = np.asarray(Ey.f.values)
    lam_from_f = td.C_0 / f
    Ey_arr = np.asarray(Ey.values)
    Hx_arr = np.asarray(Hx.values)

    dx = float(x_um[1] - x_um[0])
    P_sim = 0.5 * np.real(-Ey_arr * np.conj(Hx_arr)).sum(axis=0) * dx
    P_sim = np.maximum(P_sim, 1e-30)

    if optimize_xcenter:
        x_grid = np.linspace(x_center - 0.7 * w0, x_center + 0.7 * w0, 25)
        peak_per_xc = [
            _ce_for_xcenter(Ey_arr, Hx_arr, x_um, lam_from_f, dx, P_sim, xc, w0,
                            theta_deg, n_clad).max() for xc in x_grid]
        x_center = float(x_grid[int(np.argmax(peak_per_xc))])

    ce = _ce_for_xcenter(Ey_arr, Hx_arr, x_um, lam_from_f, dx, P_sim, x_center, w0,
                         theta_deg, n_clad) * S.XI
    ce_db = 10.0 * np.log10(np.maximum(ce, 1e-12))

    monitor_names = {m.name for m in sim_data.simulation.monitors}
    if "back_reflection" in monitor_names:
        bk = sim_data["back_reflection"].amps.sel(direction="-", mode_index=0).values
        R = np.abs(np.asarray(bk)) ** 2
    else:
        R = np.zeros_like(P_sim)
    if "transmitted" in monitor_names:
        fwd = sim_data["transmitted"].amps.sel(direction="+", mode_index=0).values
        T = np.abs(np.asarray(fwd)) ** 2
    else:
        T = np.zeros_like(P_sim)

    order = np.argsort(lam_from_f)
    lam_sorted = lam_from_f[order]
    ce, ce_db, R, T = ce[order], ce_db[order], R[order], T[order]

    i_peak = int(np.argmax(ce))
    lambda_c = float(lam_sorted[i_peak])
    ce_peak = float(ce[i_peak])
    ce_peak_db = float(ce_db[i_peak])

    def _bw(thresh_db):
        below = ce_db >= (ce_peak_db - thresh_db)
        if not below.any():
            return 0.0
        idx = np.where(below)[0]
        return float(lam_sorted[idx[-1]] - lam_sorted[idx[0]])

    # Directionality (upward power fraction) at the peak and band-averaged.
    drn = directionality(sim_data)[order]
    return {
        "lambda_um": lam_sorted.tolist(),
        "ce": ce.tolist(), "ce_db": ce_db.tolist(),
        "back_refl": R.tolist(), "transmitted": T.tolist(),
        "directionality": drn.tolist(),
        "lambda_c": lambda_c,
        "lambda_c_nm": lambda_c * 1e3,
        "ce_peak": ce_peak, "ce_peak_db": ce_peak_db,
        "bw_1db_nm": 1e3 * _bw(1.0), "bw_3db_nm": 1e3 * _bw(3.0),
        "directionality_at_lc": float(drn[i_peak]),
        "directionality_band_avg": float(np.mean(drn)),
        "back_refl_at_lc": float(R[i_peak]),
        "transmitted_at_lc": float(T[i_peak]),
        "x_center_used": x_center,
    }


def directionality(sim_data) -> np.ndarray:
    """Upward fraction of the total emitted power (paper's 'directionality')."""
    flux_up = np.abs(np.asarray(sim_data["flux_up"].flux))
    flux_dn = np.abs(np.asarray(sim_data["flux_down"].flux))
    total = flux_up + flux_dn
    return np.asarray(flux_up / np.maximum(total, 1e-30))


def kpis_from_data(sim_data, p: S.GCParams) -> dict:
    return extract_kpis(sim_data, x_center=0.5 * p.grating_length, w0=p.waist_radius,
                        theta_deg=p.theta_deg, n_clad=p.n_fluid)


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
        p = S.GCParams(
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
        )
        sim = make_simulation(p)
        sim_data = web.run(sim, task_name=task_name, path=str(data_path), verbose=True)
        kpis = kpis_from_data(sim_data, p)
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
            p = S.GCParams(period=period_nm * 1e-3, duty_cycle=dc,
                           t_etch_csi=t_etch_csi, bandwidth=bandwidth)
            sims[tag] = make_simulation(p)
            params[tag] = p
    batch = web.Batch(simulations=sims, folder_name=folder_name)
    bd = batch.run(path_dir=str(path_dir) if path_dir else None)
    # Keep only the scalar KPIs the Fig. 4 plots / tables need — the per-point
    # 121-pt spectra would bloat the committed sweep file ~40x for no use.
    scalars = ("lambda_c_nm", "ce_peak_db", "bw_1db_nm", "bw_3db_nm",
               "directionality_at_lc")
    out = {}
    for tag in sims:
        kpis = kpis_from_data(bd[tag], params[tag])
        out[tag] = {k: kpis[k] for k in scalars}
        out[tag]["params"] = params[tag].to_dict()
    return out
