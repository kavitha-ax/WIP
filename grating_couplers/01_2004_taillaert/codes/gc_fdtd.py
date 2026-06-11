"""gc_fdtd.py — consolidated tidy3d FDTD engine for the Taillaert-2004 coupler.

Used in: **stages 1, 2, 3** (the FDTD stages). This is the **only** module that
imports ``tidy3d`` / touches the cloud, and it is imported **lazily** — solely by
``run_stage.py --run`` (and the one-off results migration). The default replay
path, ``validate.py``, ``gc_figures``/``gc_results`` and the notebook never import
it, so they run on numpy/scipy/matplotlib alone and need no cloud credentials.

Geometry (paper axes; y = vertical stack, z = propagation, x = invariant 2-D):
index-matched top oxide / 220 nm Si core with etched grooves / BOX / Si substrate
(or a 2-pair Si/SiO2 quarter-wave DBR for stage 3). A ModeSource launches the
quasi-TE0 slab mode in the access waveguide; up/down flux monitors give the
directionality D_up, and an upper field line gives the fiber overlap M
(``gc_specs.overlap_M``). All design constants + the apodization recipe live in
``gc_specs`` (single source of truth).

Drivers:
  - :func:`run_from_verification` — build + (cloud) run + KPIs from a stage's
    ``verification.json["sim_params"]`` (builder in {apodized_seed, plain_soi, dbr}).
  - :func:`optimize` — the genetic algorithm that produced the cached best params
    (optional / expensive; the committed results re-simulate those params).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import tidy3d as td
from tidy3d import web

import gc_specs as S

# constants / media (single source of truth = gc_specs)
lda0 = S.LAMBDA0
n_si, n_top, n_box = S.N_SI, S.N_TOP, S.N_BOX
t_si, t_top = S.T_SI, S.T_TOP
theta = np.deg2rad(S.THETA_DEG)
freq0 = td.C_0 / lda0
mat_si = td.Medium(permittivity=n_si ** 2)
mat_oxt = td.Medium(permittivity=n_top ** 2)
mat_oxb = td.Medium(permittivity=n_box ** 2)
buffer, INF = 0.6 * lda0, 1.0e3

# index matching layer 
n_match = n_top
mat_match = td.Medium(permittivity=n_match ** 2)

def default_freqs(n=81):
    """Characterization-span frequencies (lambda in [LAMBDA_MIN, LAMBDA_MAX])."""
    ldas = np.linspace(S.LAMBDA_MIN, S.LAMBDA_MAX, n)
    return (td.C_0 / ldas).tolist(), ldas.tolist()


# ============================================================================
# Geometry builders (stages 1-3)
# ============================================================================
def dbr_structures(t_box, n_pairs=2):
    """2-pair Si/SiO2 quarter-wave DBR just below the BOX; returns (structures,
    sub_top). Stage 3 reflector that lifts D_up from ~67% to ~98%."""
    d_hi, d_lo = lda0 / (4 * n_si), lda0 / (4 * n_box)
    structs, y = [], -t_box
    for _ in range(n_pairs):
        structs.append(td.Structure(geometry=td.Box.from_bounds((-INF, y - d_hi, -INF), (INF, y, INF)), medium=mat_si))
        y -= d_hi
        structs.append(td.Structure(geometry=td.Box.from_bounds((-INF, y - d_lo, -INF), (INF, y, INF)), medium=mat_oxb))
        y -= d_lo
    return structs, y


def make_sim_grooves(zc, gw, L, etch_depth, t_box, freqs=None, with_dbr=False, field2d=False):
    """2-D output-coupler Simulation from explicit groove centres ``zc`` / widths
    ``gw`` (total length ``L``), etch depth and BOX thickness. ModeSource in the
    access waveguide; up/down flux + an upper field line; optional DBR + a 2-D
    field monitor (``field2d``) for the Fig-5-like map."""
    if freqs is None:
        freqs = [freq0]
    # Index-matching layer (n=1.46): fills from the Si surface UP THROUGH the top PML.
    # The paper puts an index-matching layer on the Si so the fiber (n~1.46)
    # sees no interface and Eq.1 stays valid in a uniform medium. This box MUST
    # reach the domain edge: if it stops short (leaving an oxide/vacuum interface above
    # the up_field monitor), the upward beam partially reflects, which spuriously raises
    # the apparent fiber overlap M (the seed reads ~75% instead of the true ~69%) while
    # simultaneously corrupting the directionality (D_up 67% -> 58%). With the layer in
    # place the converged seed overlap is ~69%: the radiated amplitude is a near-perfect
    # Gaussian (~99.6% amplitude-only overlap), and the whole shortfall from 100% is the
    # curved phase front of this strongly-coupled short grating — exactly the mechanism
    # the paper names (the GA in stages 2-3 corrects the phase front, lifting M to ~97%).
    structs = [
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, INF, INF)), medium=mat_match),
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, t_si + t_top, INF)), medium=mat_oxt),
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, t_si, INF)), medium=mat_si),
    ]
    gg = 0
    for zci, gwi in zip(zc, gw):
        gg += td.Box(center=(0, t_si - etch_depth / 2, zci), size=(td.inf, etch_depth, gwi))
    structs.append(td.Structure(geometry=gg, medium=mat_oxt))
    structs.append(td.Structure(geometry=td.Box.from_bounds((-INF, -t_box, -INF), (INF, 0, INF)), medium=mat_oxb))
    if with_dbr:
        dstructs, sub_top = dbr_structures(t_box)
        structs += dstructs
    else:
        sub_top = -t_box
    structs.append(td.Structure(geometry=td.Box.from_bounds((-INF, -INF, -INF), (INF, sub_top, INF)), medium=mat_si))

    z_src = -buffer
    src = td.ModeSource(center=(0, t_si / 2, z_src), size=(td.inf, 8 * t_si, 0),
                        source_time=td.GaussianPulse(freq0=freq0, fwidth=0.2 * freq0),
                        direction="+", mode_spec=td.ModeSpec(num_modes=1, target_neff=2.85), mode_index=0)
    y_up = t_si + 0.8
    zc_m, zsz_m = (-buffer + L + buffer) / 2, (L + buffer) - (-buffer)
    mons = [
        td.FieldMonitor(center=(0, y_up, zc_m), size=(td.inf, 0, zsz_m), freqs=freqs, name="up_field"),
        td.FluxMonitor(center=(0, y_up, zc_m), size=(td.inf, 0, zsz_m), freqs=freqs, name="up_flux"),
        td.FluxMonitor(center=(0, sub_top - 0.3, zc_m), size=(td.inf, 0, zsz_m), freqs=freqs, name="dn_flux"),
        td.FluxMonitor(center=(0, t_si / 2, z_src - 0.4), size=(td.inf, 8 * t_si, 0), freqs=freqs, name="refl"),
        td.FluxMonitor(center=(0, t_si / 2, L + 0.4), size=(td.inf, 8 * t_si, 0), freqs=freqs, name="trans"),
    ]
    if field2d:
        mons.append(td.FieldMonitor(center=(0, (t_si + t_top + sub_top) / 2, L / 2),
                                    size=(td.inf, (t_si + t_top) - sub_top, L + 2 * buffer),
                                    freqs=[freq0], name="field2d"))
    y_top, y_bot = t_si + t_top + buffer, sub_top - 0.3 - buffer
    return td.Simulation(center=(0, (y_top + y_bot) / 2, (z_src - buffer + L + buffer) / 2),
                         size=(0, y_top - y_bot, (L + buffer) - (z_src - buffer)),
                         grid_spec=td.GridSpec.auto(min_steps_per_wvl=22, wavelength=lda0),
                         structures=structs, sources=[src], monitors=mons, run_time=2e-12,
                         boundary_spec=td.BoundarySpec(x=td.Boundary.periodic(), y=td.Boundary.pml(), z=td.Boundary.pml()))


def make_sim(p, freqs=None, with_dbr=False, field2d=False):
    """Simulation for the 7-vector ``p`` (grooves from ``gc_specs.grooves_from_params``)."""
    period, chirp, alpha_max, z0, w0d, t_box, etch_depth = p
    zc, gw, L = S.grooves_from_params(p)
    return make_sim_grooves(zc, gw, L, etch_depth, t_box, freqs=freqs, with_dbr=with_dbr, field2d=field2d)


# ============================================================================
# Post-processing — fiber overlap M, directionality D_up, eta (paper Eq. 2)
# ============================================================================
def eta_at(sd, f):
    """2-D fiber coupling eta_2D = D_up * M at frequency f.
    D_up = P_up/(P_up+P_dn) (upward directionality); M = overlap of the upward
    field with the tilted fiber Gaussian. Returns (eta2d, D_up, M, P_up, P_dn)."""
    fd = sd["up_field"]
    M = S.overlap_M(fd.Ex.sel(f=f, method="nearest").squeeze().values, fd.Ex.z.values)
    P_up = float(sd["up_flux"].flux.sel(f=f, method="nearest").values)
    P_dn = -float(sd["dn_flux"].flux.sel(f=f, method="nearest").values)
    D_up = P_up / (P_up + P_dn)
    return D_up * M, D_up, M, P_up, P_dn


def eta_spectrum(sd, freqs, xi=S.XI):
    """Fiber-coupling spectrum eta(f) = D_up(f) * M(f) * xi (paper definition)."""
    fd = sd["up_field"]
    zco = fd.Ex.z.values
    out = []
    for f in freqs:
        M = S.overlap_M(fd.Ex.sel(f=f, method="nearest").squeeze().values, zco)
        P_up = float(sd["up_flux"].flux.sel(f=f, method="nearest").values)
        P_dn = -float(sd["dn_flux"].flux.sel(f=f, method="nearest").values)
        out.append(P_up / (P_up + P_dn) * M * xi)
    return np.array(out)


def radiated_G2(sd, f=None):
    """As-radiated upward power-density profile S_y(z) = -0.5 Re(Ex conj(Hz)) from
    the up_field line monitor. The apodization targets a Gaussian; this is what is
    actually radiated. Returns (z, G2)."""
    uf = sd["up_field"]
    freq = freq0 if f is None else f
    Ex = uf.Ex.sel(f=freq, method="nearest").squeeze().values
    Hz = uf.Hz.sel(f=freq, method="nearest").squeeze().values
    return uf.Ex.z.values, -0.5 * np.real(Ex * np.conj(Hz))


# ============================================================================
# Driver: build + run + KPIs straight from a stage's verification dict
# ============================================================================
def run_from_verification(vrf: dict, data_path: str | Path, task_name: str) -> dict:
    """Rebuild + cloud-run the simulation described by ``vrf["sim_params"]`` and
    return the stage results dict. ``builder`` selects the stage:

      apodized_seed (stage 1) — the analytic apodized seed (no GA): fiber overlap M
                                (~75%) + the as-radiated profile + the alpha(z) /
                                groove design vectors.
      plain_soi     (stage 2) — GA-optimized plain-SOI design, full spectrum.
      dbr           (stage 3) — + 2-pair DBR, full spectrum + 90/110 nm etch sweep.
    """
    sp = vrf["sim_params"]
    builder = sp["builder"]
    p = sp.get("params")
    xi = S.XI

    if builder == "apodized_seed":
        sd = web.run(make_sim(p, field2d=True), task_name=task_name, path=str(data_path), verbose=True)
        zc, gw, L = S.grooves_from_params(p)
        z = np.linspace(0, L, 600)
        ta, G2, _ = S.required_alpha(z, p[3], p[4])
        alpha = ta / 2.0  # required_alpha returns Eq. 3's 2*alpha(z); store physical alpha(z)
        eta2d, D_up, M, P_up, P_dn = eta_at(sd, freq0)
        zr, g2r = radiated_G2(sd, freq0)
        return {
            "overlap_seed": round(M, 4), "D_up": round(D_up, 4),
            "P_up": round(P_up, 4), "P_dn": round(P_dn, 4),
            "period_um": round(float(p[0]), 4), "n_grooves": S.N_GROOVES,
            "smallest_groove_nm": round(float(gw.min() * 1e3), 1),
            "grating_length_um": round(float(L), 3),
            "alpha_peak_per_um": round(float(np.max(alpha)), 4),
            "z_um": z.tolist(), "alpha_z": alpha.tolist(), "G2_z": G2.tolist(),
            "groove_centers_um": zc.tolist(), "groove_widths_nm": (gw * 1e3).tolist(),
            "radiated_z_um": zr.tolist(), "radiated_G2": g2r.tolist(),
        }

    with_dbr = builder == "dbr"
    freqs, ldas = default_freqs(81)
    sd = web.run(make_sim(p, freqs=freqs, with_dbr=with_dbr, field2d=True),
                 task_name=task_name, path=str(data_path), verbose=True)
    eta2d, D_up, M, P_up, P_dn = eta_at(sd, freq0)
    eta_l = eta_spectrum(sd, freqs, xi)
    # apodization design profile (paper Eq. 3) + the as-radiated G^2(z) at lambda0,
    # so the Fig-3 overlay (target Gaussian vs simulated output beam) can be drawn.
    zc, gw, L = S.grooves_from_params(p)
    zg = np.linspace(0.0, L, 600)
    ta, G2, C = S.required_alpha(zg, p[3], p[4])
    alpha = ta / 2.0  # required_alpha returns Eq. 3's 2*alpha(z); store physical alpha(z)
    zr, g2r = radiated_G2(sd, freq0)
    out = {
        "with_dbr": with_dbr, "best_params": list(p), "param_labels": S.PARAM_LABELS,
        "M": round(M, 4), "D_up": round(D_up, 4), "P_up": round(P_up, 4),
        "P_dn": round(P_dn, 4), "eta2d": round(eta2d, 4),
        "eta_fiber": round(eta2d * xi, 4),
        "wls_um": ldas, "eta_spectrum": eta_l.tolist(),
        "peak_eta": round(float(np.max(eta_l)), 4),
        "peak_wl_um": round(float(ldas[int(np.argmax(eta_l))]), 4),
        "bw_1dB_nm": round(S.bw_1dB(np.array(ldas) * 1e3, eta_l), 1),
        "grating_length_um": round(float(L), 3),
        "z_um": zg.tolist(), "G2_z": G2.tolist(), "alpha_z": alpha.tolist(), "C_z": C.tolist(),
        "radiated_z_um": zr.tolist(), "radiated_G2": g2r.tolist(),
    }
    if with_dbr:
        # cache the Fig-5 E_x field slice so the figure regenerates tidy3d-free.
        try:
            f2 = sd["field2d"].Ex.sel(f=freq0, method="nearest").squeeze()
            zf, yf = f2.z.values, f2.y.values
            Exf = np.real(f2.transpose("z", "y").values)
            zi = np.linspace(0, len(zf) - 1, min(len(zf), 360)).astype(int)
            yi = np.linspace(0, len(yf) - 1, min(len(yf), 200)).astype(int)
            np.savez(Path(data_path).parent.parent / "stage3_field.npz",
                     z=zf[zi], y=yf[yi], Ex=Exf[np.ix_(zi, yi)])
        except Exception:
            pass
        # etch-depth tolerance: re-simulate at 90 / 110 nm (paper Fig. 6).
        curves = {}
        for ed in (0.090, 0.100, 0.110):
            pe = list(p); pe[6] = ed
            sde = web.run(make_sim(pe, freqs=freqs, with_dbr=True),
                          task_name=f"{task_name}_etch{int(ed*1e3)}",
                          path=str(Path(data_path).with_name(f"stage3_etch_{int(ed*1e3)}.hdf5")), verbose=True)
            curves[str(int(ed * 1e3))] = eta_spectrum(sde, freqs, xi).tolist()
        out["etch_wls_um"] = ldas
        out["etch_curves"] = curves
        out["eta_etch_90"] = round(float(np.max(curves["90"])), 4)
        out["eta_etch_110"] = round(float(np.max(curves["110"])), 4)
    return out


# ============================================================================
# Genetic algorithm (optional / expensive) — produced the cached best params.
# ============================================================================
def optimize(with_dbr=False, pop=10, gen=6, elite=2, seed=0):
    """Batched-FDTD genetic algorithm over the 7-vector design space, fitness =
    eta2d = D_up*M at lambda0 (lightly guarded by the radiated fraction). Returns
    (best_params, history). Re-running this costs many FlexCredits; the committed
    results instead re-simulate the cached ``gc_specs.BEST_*`` params."""
    rng = np.random.default_rng(seed)
    tag = "DBR" if with_dbr else "plainSOI"
    # alpha_max bounds are the PHYSICAL peak leakage (1/um), matching the
    # gc_specs.grooves_from_params convention (the original GA searched the
    # Eq.-3 2*alpha convention, 0.40-1.30).
    #             period  chirp  alpha_max  z0   w0d  t_box  etch
    LO = np.array([0.580, -0.15, 0.20, 5.0, 4.5, 0.925, 0.100])
    HI = np.array([0.660, 0.15, 0.65, 7.0, 6.0, 0.925, 0.100])
    seed_vec = np.array(S.BEST_DBR if with_dbr else S.BEST_PLAIN)

    def evaluate(popn, gtag):
        sims = {f"{gtag}_i{j}": make_sim(p, with_dbr=with_dbr) for j, p in enumerate(popn)}
        res = web.Batch(simulations=sims, verbose=False).run(path_dir=f"/tmp/gc_opt_{tag}")
        out = []
        for j in range(len(popn)):
            try:
                e2d, D_up, M, P_up, P_dn = eta_at(res[f"{gtag}_i{j}"], freq0)
                out.append(e2d * min(1.0, (P_up + P_dn) / 0.85))
            except Exception:
                out.append(0.0)
        return np.array(out)

    popn = np.empty((pop, 7)); popn[0] = seed_vec
    popn[1:] = LO + rng.random((pop - 1, 7)) * (HI - LO)
    best_p, best_f, hist = None, -1.0, []
    for g in range(gen):
        fit = evaluate(popn, f"{tag}_g{g}")
        order = np.argsort(fit)[::-1]
        popn, fit = popn[order], fit[order]
        if fit[0] > best_f:
            best_f, best_p = fit[0], popn[0].copy()
        hist.append(float(fit[0]))
        new = [popn[i].copy() for i in range(elite)]
        while len(new) < pop:
            a, b = popn[rng.integers(0, pop // 2)], popn[rng.integers(0, pop // 2)]
            child = a + (rng.random(7) * 1.4 - 0.2) * (b - a)
            mut = rng.random(7) < 0.3
            child[mut] += 0.12 * (HI - LO)[mut] * rng.standard_normal(mut.sum())
            new.append(np.clip(child, LO, HI))
        popn = np.array(new)
    return best_p, hist
