"""Consolidated tidy3d FDTD engine for the Benedikovic-2015 SWG grating coupler.

This module is the *only* file that imports ``tidy3d`` and talks to the cloud.
It is imported lazily by the per-stage ``run_stage.py --run`` path; the default
(replay) path, the top-level ``validate.py``, and the ``digital_twin.py`` notebook
never import it, so they run with only numpy / pandas / matplotlib and need no
cloud credentials.

It holds the two builders that produce every result:

* :func:`make_sim_uniform`  — Stages 1 & 2 (the uniform reference gratings),
  20 steps/wvl.
* :func:`make_sim_apodized` — Stages 3 & 4 (per-period chirp + optional mirror),
  30 steps/wvl, thin-Al mesh refinement, lowered Courant for metal-FDTD
  stability; parametrized by explicit per-period arrays so it is driven straight
  from a stage's ``verification.json`` rather than from a hard-coded dataclass.

Postprocessing (:func:`full_kpis`, :func:`overlap_at`, :func:`fiber_overlap`,
:func:`spectral_kpis`) is identical to the original engine: powers are referenced
to the *total injected* power ``P_inj = flux_in + |flux_back|`` (cancels tidy3d
source-normalization drift, closing the energy budget to ~1.00), the radiation
angle is the best-fit tilted-Gaussian fiber tilt (a near-field FFT gives spurious
~70 deg artifacts and is deliberately not used), and the fiber coupling
efficiency is a Snyder-Love power overlap with a tilted Gaussian (MFD 10.4 um).

Method (paper's decoupled 2-D workflow): the SWG trench is homogenized to a
scalar index ``n_SWG``; the coupler is then a 1-D grating along the propagation
axis, ``[SWG trench (n_SWG) | Si tooth]`` (trench first), solved in 2-D
(x = propagation, z = vertical, size_y = 0).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import tidy3d as td
from tidy3d import web

import gc_specs as S

# ── Constants (single source of truth = gc_specs) ────────────────────────────
N_SI, N_SIO2, N_AIR = S.N_SI, S.N_SIO2, S.N_AIR
H_SI, H_BOX = S.T_SI, S.T_BOX
H_SUB = 1.0
Z_SI_BOT, Z_SI_TOP, Z_BOX_BOT = 0.0, H_SI, -H_BOX
WL_CENTER = S.LAMBDA0
WL_MIN, WL_MAX, N_FREQS = S.LAMBDA_MIN, S.LAMBDA_MAX, 81
FREQ0 = td.C_0 / WL_CENTER
WLS = np.linspace(WL_MAX, WL_MIN, N_FREQS)
FREQS = td.C_0 / WLS
FWIDTH = 0.5 * (FREQS.max() - FREQS.min())
mat_si = td.Medium(permittivity=N_SI**2)
mat_sio2 = td.Medium(permittivity=N_SIO2**2)
INF = 1000.0
Z0 = 376.730313668  # free-space impedance (Ohm)
# numpy >= 2.0 renamed trapz -> trapezoid (the pinned numpy==2.2.0 has only the
# new name; numpy 1.x only the old one). Resolve once here.
_trapz = getattr(np, "trapezoid", None) or np.trapz


# ============================================================================
# Stage 1 & 2 — uniform reference grating
# ============================================================================
def make_sim_uniform(period_um, n_swg, dc_z=S.DC_Z, n_periods=25, add_mirror=False,
                     min_steps=20, nf_freqs=None):
    """2-D FDTD of the uniform SWG grating coupler. ``dc_z`` = Si-tooth fill
    fraction. ``nf_freqs``: near-field monitor frequencies (default [FREQ0])."""
    mat_swg = td.Medium(permittivity=n_swg**2)
    l_tooth = dc_z * period_um             # DC_z = Si-tooth (fill) fraction
    l_trench = (1.0 - dc_z) * period_um    # SWG trench = remaining (1-DC_z)
    l_grating = n_periods * period_um

    wg_extent = 4.0
    # The waveguide must cross the -x domain boundary so tidy3d extends it
    # through the PML (PML sits OUTSIDE Simulation.size); a waveguide ending
    # inside the domain would leave a Si/air facet (~22% modal reflectance)
    # in the back-reflection path.
    access_wg = td.Structure(
        geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_SI_BOT),
                                    rmax=(0.0, INF, Z_SI_TOP)), medium=mat_si)
    grating = []
    for i in range(n_periods):
        x0 = i * period_um
        grating.append(td.Structure(  # SWG trench first
            geometry=td.Box.from_bounds(rmin=(x0, -INF, Z_SI_BOT),
                                        rmax=(x0 + l_trench, INF, Z_SI_TOP)),
            medium=mat_swg))
        grating.append(td.Structure(  # Si tooth
            geometry=td.Box.from_bounds(rmin=(x0 + l_trench, -INF, Z_SI_BOT),
                                        rmax=(x0 + l_trench + l_tooth, INF, Z_SI_TOP)),
            medium=mat_si))
    box_layer = td.Structure(
        geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_BOX_BOT), rmax=(INF, INF, Z_SI_BOT)),
        medium=mat_sio2)
    si_substrate = td.Structure(
        geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF), rmax=(INF, INF, Z_BOX_BOT)),
        medium=mat_si)
    structures = [si_substrate, box_layer, access_wg] + grating

    if add_mirror:
        from tidy3d import material_library
        mat_al = material_library["Al"]["RakicLorentzDrude1998"]
        t_al = S.T_AL
        # Dispersive Al must NOT extend into the x-PML (it diverges there);
        # clamp it to the domain interior, same convention as make_sim_apodized.
        al_mirror = td.Structure(
            geometry=td.Box.from_bounds(rmin=(-wg_extent - 2.0, -INF, Z_BOX_BOT - t_al),
                                        rmax=(l_grating + 2.0, INF, Z_BOX_BOT)), medium=mat_al)
        sub_air = td.Structure(
            geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF),
                                        rmax=(INF, INF, Z_BOX_BOT - t_al)),
            medium=td.Medium(permittivity=N_AIR**2))
        structures = [sub_air, box_layer, al_mirror, access_wg] + grating

    x_src = -1.5
    mode_source = td.ModeSource(
        center=(x_src, 0, H_SI / 2), size=(0, td.inf, 3.0),
        source_time=td.GaussianPulse(freq0=FREQ0, fwidth=FWIDTH), direction="+",
        mode_spec=td.ModeSpec(num_modes=1, target_neff=2.85), mode_index=0,
        num_freqs=7, name="slab_mode")

    gcx = l_grating / 2.0
    xspan = l_grating + 4.0
    z_above = Z_SI_TOP + 1.0
    z_below = Z_BOX_BOT - 0.3
    flux_up = td.FluxMonitor(center=(gcx, 0, z_above), size=(xspan, td.inf, 0),
                             freqs=FREQS.tolist(), name="flux_up")
    flux_down = td.FluxMonitor(center=(gcx, 0, z_below), size=(xspan, td.inf, 0),
                               freqs=FREQS.tolist(), name="flux_down")
    flux_back = td.FluxMonitor(center=(x_src - 2.0, 0, H_SI / 2), size=(0, td.inf, 3.0),
                               freqs=FREQS.tolist(), name="flux_back")
    flux_in = td.FluxMonitor(center=(-1.0, 0, H_SI / 2), size=(0, td.inf, 3.0),
                             freqs=FREQS.tolist(), name="flux_in")
    # Residual power transmitted past the grating end (closes the energy
    # budget: P_up+P_down+P_back+P_thru ~ 1 for the lossless stages). Vertical
    # plane spanning between the up/down monitor planes.
    flux_thru = td.FluxMonitor(center=(l_grating + 1.5, 0, 0.5 * (z_above + z_below)),
                               size=(0, td.inf, z_above - z_below),
                               freqs=FREQS.tolist(), name="flux_thru")
    nf = list(nf_freqs) if nf_freqs is not None else [FREQ0]
    nearfield = td.FieldMonitor(center=(gcx, 0, z_above), size=(xspan, td.inf, 0),
                                freqs=nf, fields=("Ey", "Hx"), name="nearfield_above")
    monitors = [flux_up, flux_down, flux_back, flux_in, flux_thru, nearfield]

    pml = 0.8
    sx0, sx1 = -wg_extent - 2.0 - pml, l_grating + 2.0 + pml
    sz0, sz1 = Z_BOX_BOT - H_SUB - pml, Z_SI_TOP + 2.0 + pml
    refine = td.MeshOverrideStructure(
        geometry=td.Box(center=(gcx, 0, H_SI / 2), size=(l_grating + 2.0, td.inf, H_SI + 0.4)),
        dl=[0.020, None, 0.015])
    return td.Simulation(
        center=(0.5 * (sx0 + sx1), 0, 0.5 * (sz0 + sz1)),
        size=(sx1 - sx0, 0, sz1 - sz0), structures=structures, sources=[mode_source],
        monitors=monitors, run_time=1.5e-11,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(),
                                      z=td.Boundary.pml()),
        grid_spec=td.GridSpec.auto(wavelength=WL_CENTER, min_steps_per_wvl=min_steps,
                                   override_structures=[refine]))


# ============================================================================
# Stage 3 & 4 — apodized / mirror grating
# ============================================================================
def make_sim_apodized(period_lengths, nswg_trench, dc_z=S.DC_Z, add_mirror=False,
                      min_steps=30, pec_mirror=False, t_al=S.T_AL, al_dl=0.002,
                      nf_freqs=None, nswg_delta=0.0):
    """Homogenized 2-D FDTD of the per-period apodized grating.

    Driven by explicit arrays (length = number of periods):
        period_lengths[i]  longitudinal pitch Lambda_z of period i (um)
        nswg_trench[i]      homogenized effective index of period i's trench
    ``pec_mirror=True`` replaces the Al by a PEC (perfect, lossless) reflector;
    ``t_al`` sets the Al thickness (um), ``al_dl`` the vertical mesh at the film.
    """
    period_lengths = np.asarray(period_lengths, dtype=float)
    nswg_trench = np.asarray(nswg_trench, dtype=float)
    n_periods = len(period_lengths)
    period_starts = np.concatenate([[0.0], np.cumsum(period_lengths)[:-1]])
    trench_lengths = (1.0 - dc_z) * period_lengths   # 0.45 * Lz
    tooth_lengths = dc_z * period_lengths             # 0.55 * Lz
    l_grating = float(np.sum(period_lengths))

    if add_mirror:
        if pec_mirror:
            sub = [td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_BOX_BOT - t_al),
                                                            rmax=(INF, INF, Z_BOX_BOT)),
                                medium=td.PECMedium()),
                   td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF),
                                                            rmax=(INF, INF, Z_BOX_BOT - t_al)),
                                medium=td.Medium(permittivity=1.0))]
        else:
            mat_al = td.material_library["Al"]["RakicLorentzDrude1998"]
            # Al film finite in x: dispersive media diverge inside the x-PML
            # (which sits OUTSIDE the domain bounds), so the film stops 0.8 um
            # short of each domain edge. The remaining air-backed BOX strips
            # are far from the beam footprint.
            al_x0, al_x1 = -8.0, l_grating + 2.0
            sub = [td.Structure(geometry=td.Box.from_bounds(rmin=(al_x0, -INF, Z_BOX_BOT - t_al),
                                                            rmax=(al_x1, INF, Z_BOX_BOT)), medium=mat_al),
                   td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF),
                                                            rmax=(INF, INF, Z_BOX_BOT - t_al)),
                                medium=td.Medium(permittivity=1.0))]
    else:
        sub = [td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, -INF),
                                                        rmax=(INF, INF, Z_BOX_BOT)), medium=mat_si)]
    box = td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_BOX_BOT), rmax=(INF, INF, Z_SI_BOT)),
                       medium=mat_sio2)
    # Access waveguide crosses the -x boundary -> extended through the PML; no
    # interior Si/air facet (see make_sim_uniform).
    access = td.Structure(geometry=td.Box.from_bounds(rmin=(-INF, -INF, Z_SI_BOT), rmax=(0.0, INF, Z_SI_TOP)),
                          medium=mat_si)

    grating = []
    for i in range(n_periods):
        x0 = float(period_starts[i])
        tr = float(trench_lengths[i])    # 0.45 * Lz[i]
        to = float(tooth_lengths[i])     # 0.55 * Lz[i]
        nswg = float(nswg_trench[i]) + nswg_delta  # fab-bias shift
        grating.append(td.Structure(  # SWG trench first
            geometry=td.Box.from_bounds(rmin=(x0, -INF, Z_SI_BOT), rmax=(x0 + tr, INF, Z_SI_TOP)),
            medium=td.Medium(permittivity=nswg**2)))
        grating.append(td.Structure(  # Si tooth
            geometry=td.Box.from_bounds(rmin=(x0 + tr, -INF, Z_SI_BOT),
                                        rmax=(x0 + tr + to, INF, Z_SI_TOP)), medium=mat_si))
    structures = sub + [box, access] + grating

    x_src = -1.5
    src = td.ModeSource(center=(x_src, 0, S.T_SI / 2), size=(0, td.inf, 3.0),
                        source_time=td.GaussianPulse(freq0=FREQ0, fwidth=FWIDTH), direction="+",
                        mode_spec=td.ModeSpec(num_modes=1, target_neff=2.85), mode_index=0,
                        num_freqs=7, name="slab_mode")
    gcx, xspan = l_grating / 2.0, l_grating + 4.0
    z_above, z_below = Z_SI_TOP + 1.0, Z_BOX_BOT - 0.3
    mons = [
        td.FluxMonitor(center=(gcx, 0, z_above), size=(xspan, td.inf, 0), freqs=FREQS.tolist(), name="flux_up"),
        td.FluxMonitor(center=(gcx, 0, z_below), size=(xspan, td.inf, 0), freqs=FREQS.tolist(), name="flux_down"),
        td.FluxMonitor(center=(x_src - 2.0, 0, S.T_SI / 2), size=(0, td.inf, 3.0), freqs=FREQS.tolist(), name="flux_back"),
        td.FluxMonitor(center=(-1.0, 0, S.T_SI / 2), size=(0, td.inf, 3.0), freqs=FREQS.tolist(), name="flux_in"),
        # Residual transmission past the grating end (energy bookkeeping, F7).
        td.FluxMonitor(center=(l_grating + 1.5, 0, 0.5 * (z_above + z_below)),
                       size=(0, td.inf, z_above - z_below), freqs=FREQS.tolist(), name="flux_thru"),
        td.FieldMonitor(center=(gcx, 0, z_above), size=(xspan, td.inf, 0),
                        freqs=(list(nf_freqs) if nf_freqs is not None else [FREQ0]),
                        fields=("Ey", "Hx"), name="nearfield_above"),
    ]
    pml = 0.8
    sx0, sx1 = -8.0 - pml, l_grating + 2.0 + pml
    sz0, sz1 = Z_BOX_BOT - 1.0 - pml, Z_SI_TOP + 2.0 + pml
    overrides = [td.MeshOverrideStructure(
        geometry=td.Box(center=(gcx, 0, S.T_SI / 2), size=(l_grating + 2.0, td.inf, S.T_SI + 0.4)),
        dl=[None, None, 0.015])]
    courant = 0.99
    if add_mirror:
        overrides.append(td.MeshOverrideStructure(
            geometry=td.Box(center=(gcx, 0, Z_BOX_BOT - t_al / 2),
                            size=(l_grating + 2.0, td.inf, 0.12)),
            dl=[None, None, al_dl]))
        courant = 0.5
    # Deterministic, mirror-independent x-mesh. With a fully auto x-grid the
    # Al film reshapes the mesh: the identical grating resolves at ~14.9 nm
    # without the mirror (stage 3) but 20 nm with it (stage 4), plus a wasteful
    # ~3.4-nm x-band over the access waveguide (~2x cell count). A uniform
    # 15-nm x-grid (= the no-mirror auto resolution) keeps stages 3 and 4
    # strictly comparable; z stays auto + overrides (device layer / Al).
    grid_spec = td.GridSpec(
        grid_x=td.UniformGrid(dl=0.015),
        grid_y=td.AutoGrid(min_steps_per_wvl=min_steps),
        grid_z=td.AutoGrid(min_steps_per_wvl=min_steps),
        wavelength=WL_CENTER, override_structures=overrides)
    return td.Simulation(
        center=(0.5 * (sx0 + sx1), 0, 0.5 * (sz0 + sz1)), size=(sx1 - sx0, 0, sz1 - sz0),
        structures=structures, sources=[src], monitors=mons, run_time=1.5e-11, courant=courant,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.periodic(), z=td.Boundary.pml()),
        grid_spec=grid_spec)


# ============================================================================
# Postprocessing — KPIs (identical to the original engine)
# ============================================================================
def overlap_at(x, Ey, Hx, theta_deg, xc, wl, mfd=S.MFD, n_clad=1.0):
    """Snyder-Love power-overlap (<=1) of the upward field (Ey,Hx) with a tilted
    Gaussian fiber mode of angle ``theta_deg`` and lateral offset ``xc`` at
    wavelength ``wl``. Both fields are unit-power-normalised."""
    k0 = 2 * np.pi / wl
    tr = np.radians(theta_deg)
    ct, st = np.cos(tr), np.sin(tr)
    P_sim = 0.5 * np.real(_trapz(-Ey * np.conj(Hx), x))
    Ey_n, Hx_n = Ey / np.sqrt(P_sim), Hx / np.sqrt(P_sim)
    Ef = np.exp(-((x - xc) * ct / (mfd / 2.0)) ** 2) * np.exp(1j * k0 * st * (x - xc))
    Hf = -(ct / Z0) * n_clad * Ef
    # Fiber-mode power on the INFINITE line, in closed form:
    # 0.5*Re∫(-Ef Hf*)dx = 0.5*(ct n/Z0)*(w0/ct)*sqrt(pi/2), w0 = mfd/2 — the
    # tilt factors cancel. (A numeric normalisation on the truncated monitor
    # window would inflate the overlap whenever the Gaussian tail leaves the
    # window.)
    P_f = 0.5 * n_clad * (mfd / 2.0) * np.sqrt(np.pi / 2.0) / Z0
    Ef_n, Hf_n = Ef / np.sqrt(P_f), Hf / np.sqrt(P_f)
    num = _trapz(Ey_n * np.conj(Hf_n) + np.conj(Ef_n) * Hx_n, x)
    return float((1.0 / 16.0) * np.abs(num) ** 2)


def fiber_overlap(x, Ey, Hx, mfd=S.MFD, wl=WL_CENTER, theta_grid=None, xc_grid=None):
    """Maximise :func:`overlap_at` over fiber tilt theta and offset xc at
    wavelength ``wl``. Returns (eta_shape, theta_deg, xc); optimal theta ==
    radiation angle. Coarse grid search (0.5 deg / ~0.3 um) followed by two
    local refinement rounds so the reported angle is not quantised to the
    coarse grid (final resolution ~0.02 deg / ~0.01 um)."""
    if theta_grid is None:
        theta_grid = np.arange(-30.0, 45.1, 0.5)
    if xc_grid is None:
        xc_grid = np.linspace(x.min() + 2.0, x.max() - 2.0, 60)
    best = (-1.0, 0.0, 0.0)
    for th in theta_grid:
        for xc in xc_grid:
            eta = overlap_at(x, Ey, Hx, th, xc, wl, mfd)
            if eta > best[0]:
                best = (eta, float(th), float(xc))
    dth = float(theta_grid[1] - theta_grid[0]) if len(theta_grid) > 1 else 0.5
    dxc = float(xc_grid[1] - xc_grid[0]) if len(xc_grid) > 1 else 0.3
    for _ in range(2):
        dth /= 5.0
        dxc /= 5.0
        th0, xc0 = best[1], best[2]
        for th in np.linspace(th0 - 5 * dth, th0 + 5 * dth, 11):
            for xc in np.linspace(xc0 - 5 * dxc, xc0 + 5 * dxc, 11):
                eta = overlap_at(x, Ey, Hx, float(th), float(xc), wl, mfd)
                if eta > best[0]:
                    best = (eta, float(th), float(xc))
    return best


def full_kpis(sim_data, mfd=S.MFD) -> dict:
    """Single-wavelength KPIs at lambda0: P_up, P_down, P_back, P_thru
    (flux-referenced), radiation angle + fiber overlap (best-fit tilted
    Gaussian) -> total CE. ``P_sum`` = up+down+back (the gated energy-budget
    KPI); ``P_sum_total`` additionally counts the residual transmission past
    the grating end, closing the budget to ~1 for the lossless stages."""
    fmon = sim_data["flux_up"].flux.coords["f"].values
    i0 = int(np.argmin(np.abs(fmon - FREQ0)))
    P_up_raw = float(sim_data["flux_up"].flux.values[i0])
    P_down_raw = float(abs(sim_data["flux_down"].flux.values[i0]))
    P_back_raw = float(abs(sim_data["flux_back"].flux.values[i0]))
    P_in_raw = float(sim_data["flux_in"].flux.values[i0])  # net forward into grating
    P_inj = P_in_raw + P_back_raw                          # total injected
    P_up = P_up_raw / P_inj
    P_down = P_down_raw / P_inj
    P_back = P_back_raw / P_inj
    try:  # tolerate datasets from sims built without a flux_thru monitor
        P_thru = float(sim_data["flux_thru"].flux.values[i0]) / P_inj
    except Exception:
        P_thru = None

    nf = sim_data["nearfield_above"]
    ey = nf.Ey.sel(f=FREQ0, method="nearest")
    hx = nf.Hx.sel(f=FREQ0, method="nearest")
    if "y" in ey.dims:  # explicit 3-D: average over the lateral period
        ey = ey.mean(dim="y")
        hx = hx.mean(dim="y")
    ey = ey.squeeze(drop=True)
    hx = hx.squeeze(drop=True)
    x = ey.coords["x"].values
    Ey, Hx = ey.values.flatten(), hx.values.flatten()
    eta_shape, theta, xc = fiber_overlap(x, Ey, Hx, mfd=mfd)
    eta_total = P_up * eta_shape
    return {"P_up": P_up, "P_down": P_down, "P_back": P_back,
            "P_sum": P_up + P_down + P_back,
            "P_thru": P_thru,
            "P_sum_total": (P_up + P_down + P_back + P_thru) if P_thru is not None else None,
            "theta_deg": theta, "overlap": eta_shape, "xc": xc,
            "eta_total": eta_total,
            "eta_dB": float(10 * np.log10(eta_total)) if eta_total > 0 else float("nan"),
            "wls": (td.C_0 / fmon).tolist(),
            "flux_up_spectrum": sim_data["flux_up"].flux.values.tolist(),
            "flux_down_spectrum": np.abs(sim_data["flux_down"].flux.values).tolist()}


def spectral_kpis(sim_data, mfd=S.MFD, fixed_fiber=None, fixed_theta=None) -> dict:
    """Wavelength-resolved CE(lambda). The fiber is aligned (tilt + offset) ONCE
    at lambda0 then held FIXED; overlap(lambda) rolls off as the beam tilts with
    wavelength — that sets the 3-dB bandwidth. Returns spectra + bandwidth."""
    fmon = sim_data["flux_up"].flux.coords["f"].values
    wl_flux = td.C_0 / fmon
    fu = sim_data["flux_up"].flux.values
    fd = np.abs(sim_data["flux_down"].flux.values)
    fb = np.abs(sim_data["flux_back"].flux.values)
    fin = sim_data["flux_in"].flux.values
    P_inj = fin + fb
    P_up_l = fu / P_inj
    P_down_l = fd / P_inj

    nf = sim_data["nearfield_above"]
    f_nf = nf.Ey.coords["f"].values
    wl_nf = td.C_0 / f_nf

    def fields_at(fi):
        ey = nf.Ey.isel(f=fi)
        hx = nf.Hx.isel(f=fi)
        if "y" in ey.dims:
            ey = ey.mean(dim="y"); hx = hx.mean(dim="y")
        ey = ey.squeeze(drop=True); hx = hx.squeeze(drop=True)
        return ey.coords["x"].values, ey.values.flatten(), hx.values.flatten()

    i0 = int(np.argmin(np.abs(f_nf - FREQ0)))
    x0, Ey0, Hx0 = fields_at(i0)
    xc_grid = np.linspace(x0.min() + 2.0, x0.max() - 2.0, 60)
    if fixed_theta is not None:
        theta0 = float(fixed_theta)
        overl = np.array([max(overlap_at(*fields_at(i), theta0, xc, float(wl_nf[i]), mfd)
                              for xc in xc_grid) for i in range(len(f_nf))])
        xc0 = float(xc_grid[int(np.argmax([overlap_at(x0, Ey0, Hx0, theta0, xc,
                    float(wl_nf[i0]), mfd) for xc in xc_grid]))])
        eta0 = overlap_at(x0, Ey0, Hx0, theta0, xc0, float(wl_nf[i0]), mfd)
    else:
        if fixed_fiber is not None:
            theta0, xc0 = float(fixed_fiber[0]), float(fixed_fiber[1])
            eta0 = overlap_at(x0, Ey0, Hx0, theta0, xc0, float(wl_nf[i0]), mfd)
        else:
            eta0, theta0, xc0 = fiber_overlap(x0, Ey0, Hx0, mfd=mfd, wl=float(wl_nf[i0]))
        overl = np.array([overlap_at(*fields_at(i), theta0, xc0, float(wl_nf[i]), mfd)
                          for i in range(len(f_nf))])
    order = np.argsort(wl_flux)
    P_up_nf = np.interp(wl_nf, wl_flux[order], P_up_l[order])
    eta_l = P_up_nf * overl
    eta_dB = 10 * np.log10(np.clip(eta_l, 1e-6, None))

    ip = int(np.argmax(eta_l))
    half = eta_l[ip] / 2.0
    o = np.argsort(wl_nf)
    wls, es = wl_nf[o], eta_l[o]
    ipk = int(np.argmax(es))

    def _cross(lo_side):
        rng = range(ipk, -1, -1) if lo_side else range(ipk, len(es))
        prev = ipk
        for j in rng:
            if es[j] < half:
                return float(np.interp(half, [es[j], es[prev]], [wls[j], wls[prev]])
                             if es[prev] != es[j] else wls[j])
            prev = j
        return float(wls[0] if lo_side else wls[-1])
    wl_lo, wl_hi = _cross(True), _cross(False)
    bw_nm = abs(wl_hi - wl_lo) * 1e3

    return {"peak_eta": float(eta_l[ip]), "peak_eta_dB": float(eta_dB[ip]),
            "peak_wl_nm": float(wl_nf[ip] * 1e3), "bw_3dB_nm": bw_nm,
            "theta0_deg": theta0, "xc0": float(xc0), "overlap0": eta0,
            "wl_nf_nm": (wl_nf * 1e3).tolist(), "eta_l": eta_l.tolist(),
            "eta_dB": eta_dB.tolist(), "overlap_l": overl.tolist(),
            "wl_flux_nm": (wl_flux * 1e3).tolist(),
            "P_up_l": P_up_l.tolist(), "P_down_l": P_down_l.tolist()}


# Aliases / wrappers used by the figure generators (figures/, cross_validation/).
make_sim = make_sim_uniform  # backward-compatible name


def make_sim_apodized_stage(stage, **kw):
    """Build the apodized sim from a gc_specs StageParams (or any object exposing
    ``period_lengths`` + ``nswg_trench``)."""
    return make_sim_apodized(stage.period_lengths, stage.nswg_trench, **kw)


# ============================================================================
# Driver: build + run + KPIs straight from a stage verification dict
# ============================================================================
def run_from_verification(vrf: dict, data_path: str | Path, task_name: str) -> dict:
    """Build the simulation described by a stage's ``verification.json`` block,
    submit it to the tidy3d cloud, and return the single-wavelength KPI dict.

    Expects ``vrf["sim_params"]`` with at least ``builder`` in
    {"uniform", "apodized"} and the corresponding geometry fields.
    """
    sp = vrf["sim_params"]
    builder = sp["builder"]
    if builder == "uniform":
        sim = make_sim_uniform(
            period_um=sp["period_um"], n_swg=sp["n_swg"],
            dc_z=sp.get("dc_z", S.DC_Z), n_periods=sp.get("n_periods", 25),
            add_mirror=sp.get("add_mirror", False), min_steps=sp.get("min_steps", 20))
    elif builder == "apodized":
        sim = make_sim_apodized(
            period_lengths=sp["period_lengths"], nswg_trench=sp["nswg_trench"],
            dc_z=sp.get("dc_z", S.DC_Z), add_mirror=sp.get("add_mirror", False),
            min_steps=sp.get("min_steps", 30), pec_mirror=sp.get("pec_mirror", False),
            t_al=sp.get("t_al", S.T_AL))
    elif builder == "apodized_mirror_variants":
        return _run_mirror_variants(sp, data_path, task_name)
    else:
        raise ValueError(f"unknown builder {builder!r}")

    sim_data = web.run(sim, task_name=task_name, path=str(data_path), verbose=True)
    return full_kpis(sim_data)


# Paper / measured references for the stage-4 mirror table (not simulated here).
_MIRROR_REF = {
    "paper_FDTD": {"eta_dB": -0.67, "P_up_pct": 94.0, "verdict": "paper reference (F-EEM / FDTD)"},
    "measured": {"eta_dB": -0.69, "peak_wl_nm": 1535.0,
                 "verdict": "fabricated device (blue-shifted peak)"},
}
_MIRROR_VERDICT = {
    "literal_10nm_Al": "over-pessimistic outlier (film ~1.2 skin depths, ~7% absorbed)",
    "robust_50nm_Al": "defensible twin result (matches the fabricated device)",
    "PEC_lossless": "lossless upper bound",
}


def _run_mirror_variants(sp: dict, data_path, task_name: str) -> dict:
    """Stage 4: run each backside-mirror variant (literal 10-nm Al / robust 50-nm
    Al / lossless PEC) and assemble the results + mirror_models comparison block.

    The literal-10-nm full_kpis is the top-level result (deliberately
    over-pessimistic); ``robust_mirror`` (the defensible value) and
    ``mirror_models`` are derived from the variant sweep — nothing hand-curated.
    """
    pl, nsw = sp["period_lengths"], sp["nswg_trench"]
    dc = sp.get("dc_z", S.DC_Z)
    sims = {}
    for name, var in sp["variants"].items():
        sims[name] = make_sim_apodized(pl, nsw, dc_z=dc, add_mirror=True,
                                       min_steps=sp.get("min_steps", 30),
                                       pec_mirror=var.get("pec_mirror", False),
                                       t_al=var.get("t_al", S.T_AL))
    bd = web.Batch(simulations=sims, verbose=True).run(path_dir=str(Path(data_path).with_suffix("")))
    kpis = {name: full_kpis(bd[name]) for name in sims}

    mirror_models = {}
    for name in sp["variants"]:
        k = kpis[name]
        mirror_models[name] = {"eta_dB": round(k["eta_dB"], 3),
                               "P_up_pct": round(k["P_up"] * 100, 1),
                               "verdict": _MIRROR_VERDICT.get(name, "")}
    mirror_models.update(_MIRROR_REF)

    results = dict(kpis["literal_10nm_Al"])  # top-level = literal (over-pessimistic)
    rob = kpis["robust_50nm_Al"]
    results["robust_mirror"] = {"eta_dB": round(rob["eta_dB"], 3),
                                "eta_pct": round(rob["eta_total"] * 100, 2),
                                "P_up_pct": round(rob["P_up"] * 100, 1),
                                "note": "~50 nm Al / near-lossless film; the defensible twin result."}
    results["mirror_models"] = mirror_models
    return results
