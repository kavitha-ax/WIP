"""gc_specs.py — single source of truth for the Taillaert-2004 grating-coupler twin.

Used in: **all stages**. Every other module imports its constants/targets here so
the four stages stay numerically consistent:
  - stage_0 (slab indices, materials, the local ModeSolver compute() at the bottom),
  - gc_fdtd.py / stages 1-3 (geometry constants, apodization recipe),
  - gc_figures.py, gc_results.py, gc_schematic.py, validate.py, digital_twin.py
    (paper-reported targets + the apodization math used to redraw the figures).

Importing this module needs numpy/scipy only — tidy3d is imported **lazily**,
inside the stage-0 ModeSolver helpers at the bottom (used solely by
``stage_0_uniform/run_stage.py --run``), so the replay / validation / notebook
paths never need tidy3d or cloud credentials.

Reference
---------
D. Taillaert, P. Bienstman, R. Baets, "Compact efficient broadband grating
coupler for silicon-on-insulator waveguides," Opt. Lett. 29(23), 2749-2751 (2004).

Design-stage decomposition (this twin; local folder names are fixed):
  stage_0_uniform   3-layer slab n_eff (analytic dispersion vs tidy3d ModeSolver
                    strip mode) + the uniform-grating Gaussian-overlap ceiling
                    (~80%, z-direction only).
  stage_1_apodized  apodization a(z) (paper Eq.3) -> phase-matching period +
                    duty-cycle / groove synthesis; analytic-seed FDTD overlap with
                    the fiber Gaussian (~75%, pre-optimization).
  stage_2_plain_soi GA-optimized plain-SOI coupler -> M~97%, eta~61%.
  stage_3_dbr       + 2-pair Si/SiO2 quarter-wave DBR -> M~97%, D_up~98%, eta~92%;
                    etch-depth tolerance at 90/110 nm.

Efficiency decomposition (the three factors multiply INDEPENDENTLY, never chain):
  eta_fiber = D_up * M * xi
    M    = overlap of the upward near field with the tilted fiber Gaussian (z only)
    D_up = P_up / (P_up + P_dn)         upward directionality (y direction)
    xi   = 0.97                         lateral 3D->2D correction (12 um strip, x)

Axis convention (paper):
  y = vertical stack (y=0 at the Si/BOX interface; Si core fills y in [0, 0.220] um)
  z = propagation (the grating runs along z)
  x = invariant (2D); the lateral width enters only through xi.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import brentq

# ============================================================================
# Materials & geometry (paper Sec. / Fig. captions)
# ============================================================================
N_SI = 3.476        # c-Si index. NOTE: the paper's 2.8309 slab n_eff implies a
                    # slightly lower n_si ~ 3.458 (see stage 0); we keep standard 3.476.
N_TOP = 1.46        # index-matching top oxide (the fiber sits here)
N_BOX = 1.444       # buried oxide (BOX)

T_SI = 0.220        # um — Si device layer
T_TOP = 1.0         # um — index-matching top oxide (semi-infinite-like)
T_BOX = 0.925       # um — BOX thickness (optimized for plain SOI; fixed for DBR)
ETCH_DEPTH = 0.100  # um — groove etch depth (paper Fig. 6 optimum)

LAMBDA0 = 1.55              # um — design wavelength (C-band)
LAMBDA_MIN, LAMBDA_MAX = 1.50, 1.60   # um — characterization span (Fig. 4)
THETA_DEG = 8.0            # deg — fiber tilt, measured in the top oxide
W0 = 5.2                   # um — fiber field 1/e radius (= MFD/2)
MFD = 10.4                 # um — fiber mode-field diameter
XI = 0.97                  # lateral 3D->2D correction factor (12 um strip width)
POL = "TE"                 # quasi-TE; TM is ~21 dB lower (not studied)

N_GROOVES = 20             # 20 groove + 19 spacing widths (paper)
MIN_GROOVE = 0.030         # um — smallest groove width (fab limit; matches paper)

# GA design vector order (shared by gc_fdtd and the cached best params below).
PARAM_LABELS = ["period", "chirp", "alpha_max", "z0", "w0d", "t_box", "etch_depth"]

# GA-optimized winners reproduced on the cloud (cached; see results/*.json).
# alpha_max is the PHYSICAL peak leakage (1/um). The GA originally searched the
# Eq.-3 2*alpha convention (0.6767 / 1.2850); halving both alpha_max and the
# Eq.-3 output in grooves_from_params leaves the groove geometry bit-identical,
# so the cached cloud results still correspond exactly to these vectors.
BEST_PLAIN = [0.6270, 0.1060, 0.33835, 5.957, 5.024, 0.925, 0.100]  # plain SOI
BEST_DBR = [0.6101, 0.0757, 0.64250, 6.813, 5.355, 0.925, 0.100]    # + 2-pair DBR


# ============================================================================
# Paper-reported targets per stage (single source for the validation rubrics
# and the notebook comparison tables). 
# ============================================================================
STAGE_ORDER = [
    ("stage_0_uniform", "0 · uniform"),
    ("stage_1_apodized", "1 · apodized"),
    ("stage_2_plain_soi", "2 · plain SOI"),
    ("stage_3_dbr", "3 · DBR"),
]

PAPER = {
    "stage_0_uniform": {
        "neff_slab": 2.8309,        # paper slab TE0 index
        "neff_strip": 2.8302,       # paper 12 um strip quasi-TE0 index
        "uniform_overlap_pct": 80.0,  # max exp-vs-Gaussian overlap (z only)
    },
    "stage_1_apodized": {
        "overlap_seed_pct": 75.0,   # analytic-seed overlap before GA optimization
        "smallest_groove_nm": 30.0,
    },
    "stage_2_plain_soi": {
        "M_pct": 97.0,              # overlap with Gaussian (z)
        "D_up_pct": 65.0,           # upward fraction
        "eta_pct": 61.0,            # eta_fiber = 97% x 65% x 0.97
    },
    "stage_3_dbr": {
        "M_pct": 97.0,
        "D_up_pct": 98.0,
        "eta_pct": 92.0,            # eta_fiber = 98% x 0.97 x M
        "bw_1dB_nm": 35.0,          # < 1 dB over 1532-1567 nm
    },
}


# ============================================================================
# Derived physics — period, duty cycle, bandwidth
# ============================================================================
def grating_period(nbar, theta_deg=THETA_DEG, lda=LAMBDA0):
    """First-order phase matching (Bragg) period for radiation into the top
    oxide at ``theta_deg``:  Lambda = lambda0 / (nbar - n_top sin theta).
    ``nbar`` is the duty-weighted grating-region index. Used in stage 1."""
    return lda / (nbar - N_TOP * math.sin(math.radians(theta_deg)))


def avg_index(f_tooth, n_unetch, n_etch):
    """Duty-weighted grating-region index nbar = f*n_unetch + (1-f)*n_etch. Stage 1."""
    return f_tooth * n_unetch + (1.0 - f_tooth) * n_etch


# ---- analytic 3-layer asymmetric-slab TE0 dispersion (scipy). Stage 0. ----
def slab_te_analytic(d, lda=LAMBDA0, n_core=N_SI, n_top=N_TOP, n_box=N_BOX, m=0):
    """TE_m effective index of the asymmetric slab (core thickness ``d``) from the
    dispersion relation  kappa*d = m*pi + arctan(gamma_top/kappa) + arctan(gamma_box/kappa),
    kappa = k0 sqrt(n_core^2 - n_eff^2),  gamma_i = k0 sqrt(n_eff^2 - n_i^2). Pure
    scipy (no tidy3d) so the replay/figure paths can draw the analytic n_eff(etch) curve."""
    k0 = 2 * np.pi / lda

    def disp(ne):
        ka = k0 * np.sqrt(n_core ** 2 - ne ** 2)
        gt = k0 * np.sqrt(ne ** 2 - n_top ** 2)
        gb = k0 * np.sqrt(ne ** 2 - n_box ** 2)
        return ka * d - np.arctan(gt / ka) - np.arctan(gb / ka) - m * np.pi

    return float(brentq(disp, max(n_top, n_box) + 1e-9, n_core - 1e-9, xtol=1e-13))


def implied_n_si(target_neff=2.8309, d=T_SI, lda=LAMBDA0):
    """Si index that reproduces the paper's slab n_eff (=2.8309) — documents the
    ~3.458-vs-3.476 modeling difference behind the stage-0 n_eff offset."""
    return float(brentq(lambda ns: slab_te_analytic(d, lda, n_core=ns) - target_neff, 3.0, 3.6))


# ---- 1 dB bandwidth from an efficiency spectrum (pure numpy). Stages 2-3. ----
def bw_band(wls_nm, eta):
    """1 dB band of an efficiency spectrum: returns (wl_lo, wl_hi, bw_nm), the
    wavelengths (nm) where eta crosses peak/10^0.1 either side of the peak."""
    wls_nm, eta = np.asarray(wls_nm, float), np.asarray(eta, float)
    o = np.argsort(wls_nm)
    wls_nm, eta = wls_nm[o], eta[o]
    ip = int(np.argmax(eta))
    thr = eta[ip] * 10 ** (-0.1)

    def cross(lo):
        rng = range(ip, -1, -1) if lo else range(ip, len(eta))
        prev = ip
        for j in rng:
            if eta[j] < thr:
                return float(np.interp(thr, [eta[j], eta[prev]], [wls_nm[j], wls_nm[prev]])) \
                    if eta[prev] != eta[j] else float(wls_nm[j])
            prev = j
        return float(wls_nm[0] if lo else wls_nm[-1])

    lo, hi = cross(True), cross(False)
    return lo, hi, abs(hi - lo)


def bw_1dB(wls_nm, eta):
    """1 dB bandwidth (nm) only."""
    return bw_band(wls_nm, eta)[2]


# ---- apodization recipe (paper Eq. 3 + the sin^2 duty law). Stages 1-3. ----
def target_G2(z, z0, w0d):
    """Normalized Gaussian output power-per-length G^2(z) (int_{-inf}^{inf}=1)."""
    return np.sqrt(2.0 / np.pi) / w0d * np.exp(-2.0 * (z - z0) ** 2 / w0d ** 2)


def required_alpha(z, z0, w0d):
    """Leakage profile (paper Eq. 3): 2*alpha(z) = G^2(z) / (1 - int_0^z G^2).
    Returns (alpha_tilde, G2, C) where C is the cumulative captured fraction."""
    G2 = target_G2(z, z0, w0d)
    C = cumulative_trapezoid(G2, z, initial=0.0)
    return G2 / np.maximum(1.0 - C, 1e-9), G2, C


def alpha_of_f(f, alpha_max):
    """Binary-grating power leakage vs duty cycle f: alpha = alpha_max sin^2(pi f)."""
    return alpha_max * np.sin(np.pi * f) ** 2


def f_of_alpha(alpha, alpha_max):
    """Inverse of the sin^2 law (saturates at f=0.5): f = arcsin(sqrt(a/a_max))/pi."""
    return np.arcsin(np.sqrt(np.clip(alpha / alpha_max, 0.0, 1.0))) / np.pi


def grooves_from_params(p):
    """Apodized groove centres / widths for the 7-vector
    ``p = [period, chirp, alpha_max, z0, w0d, t_box, etch_depth]`` (paper recipe).

    Chirped period Lambda_i = period*(1 + chirp*(i - N/2)/N); the target Gaussian
    G^2(z) sets the required leakage via Eq. 3 (``required_alpha`` returns 2*alpha,
    halved here to the physical alpha(z)); the sin^2 duty law inverts it to a duty
    f_i, quantized to a 5 nm grid and clamped to [30 nm, Lambda/2]. ``alpha_max``
    is the physical peak leakage (1/um) the etch reaches at f = 0.5.
    Returns (z_centres, groove_widths, total_length). Used in stages 1-3."""
    period, chirp, alpha_max, z0, w0d, t_box, etch_depth = p
    periods = period * (1 + chirp * (np.arange(N_GROOVES) - N_GROOVES / 2) / N_GROOVES)
    edges = np.concatenate([[0.0], np.cumsum(periods)])
    zc = 0.5 * (edges[:-1] + edges[1:])
    L = edges[-1]
    z = np.linspace(0, L, 3000)
    ta, _, _ = required_alpha(z, z0, w0d)
    alpha = np.interp(zc, z, ta) / 2.0
    fg = f_of_alpha(alpha, alpha_max)
    gw = np.round(np.clip(fg * periods, MIN_GROOVE, 0.5 * periods) / 0.005) * 0.005
    return zc, gw, L


# ---- fiber-mode overlap (paper Eq. 2, 1D, z only). Pure numpy. Stages 1-3. ----
def overlap_M(Ex, zco, w0=W0, theta_deg=THETA_DEG, n_top=N_TOP, lda=LAMBDA0):
    """Snyder-Love-style 1D overlap M (<=1) of the upward field Ex(z) with a tilted
    Gaussian fiber mode (waist projected by 1/cos theta, transverse phase
    exp(i kz z)), maximized over the fiber position. The paper's "z-direction"
    coupling factor. ``Ex``/``zco`` are the up_field line samples along z."""
    k0 = 2 * np.pi / lda
    wz, kz = w0 / np.cos(np.deg2rad(theta_deg)), k0 * n_top * np.sin(np.deg2rad(theta_deg))
    bestM = 0.0
    for zf in np.linspace(zco.min() + wz, zco.max() - wz, 60):
        g = np.exp(-((zco - zf) ** 2) / wz ** 2) * np.exp(1j * kz * zco)
        num = np.abs(np.trapezoid(Ex * np.conj(g), zco)) ** 2
        den = np.trapezoid(np.abs(Ex) ** 2, zco) * np.trapezoid(np.abs(g) ** 2, zco)
        bestM = max(bestM, float(num / den))
    return bestM


def uniform_overlap_ceiling(n_aw=400, n_s=400):
    """Maximum overlap of a one-sided exponentially-decaying radiated beam
    (field ~ exp(-alpha z) for z>=0, power ~ exp(-2 alpha z)) with a Gaussian
    fiber mode — the ~80% ceiling of a UNIFORM grating (z-direction only; paper).

    The normalized overlap depends only on the dimensionless product a = alpha*w
    and the offset s = z0/w (scale-invariant under z -> z/w), so we fix the
    Gaussian waist to 1 and scan (a, s). Pure numpy. Used in stage 0.

    Returns (max_overlap, best_pars, curve) where ``curve`` is (a_grid,
    overlap-optimized-over-s) for plotting."""
    z = np.linspace(-8.0, 25.0, 6000)
    a_grid = np.linspace(0.05, 2.0, n_aw)
    s_grid = np.linspace(0.0, 5.0, n_s)
    pos = z >= 0.0
    curve = np.zeros_like(a_grid)
    best, best_pars = 0.0, {}
    for ia, a in enumerate(a_grid):
        e = np.where(pos, np.exp(-a * z), 0.0)
        en = e / np.sqrt(np.trapezoid(e * e, z))
        ov_s = 0.0
        for s in s_grid:
            g = np.exp(-((z - s)) ** 2)
            gn = g / np.sqrt(np.trapezoid(g * g, z))
            ov = float(np.trapezoid(en * gn, z) ** 2)
            if ov > ov_s:
                ov_s = ov
            if ov > best:
                best, best_pars = ov, {"alpha_w": float(a), "z0_over_w": float(s)}
        curve[ia] = ov_s
    return best, best_pars, {"alpha_w": a_grid.tolist(), "overlap": curve.tolist()}


# ============================================================================
# Stage 0 — tidy3d local ModeSolver (slab + 12-um strip) and the local compute()
# ============================================================================
# The stage-0 recompute path: ``stage_0_uniform/verification.json`` points
# ``sim_params = {builder: "modesolver", module: "gc_specs"}`` here, and
# ``common.run_stage_main`` calls :func:`compute` under ``--run``. It provides:
#   (1) tidy3d's vectorial ModeSolver for the 3-layer slab and the 12-um SOI
#       *strip* — the 3-D -> 2-D reduction check (paper Fig. 2): strip n_eff ~
#       slab n_eff justifies psi(x,y) ~= psi1(x) psi2(y); the analytic slab
#       dispersion it is checked against is :func:`slab_te_analytic` above;
#   (2) :func:`compute`, which bundles the n_eff block with the ~80%
#       uniform-grating ceiling (:func:`uniform_overlap_ceiling`, pure numpy).
# The ModeSolver runs LOCALLY (``ms.solve()``; no cloud, no FlexCredits) but
# needs tidy3d, so the import is deferred to :func:`_tidy3d` — the replay /
# validation / notebook paths import gc_specs without ever touching tidy3d.

_MS_INF = 1.0e3
MSPW = 80  # fine grid: staircased Si interfaces need this to reproduce analytic ~1e-3


def _tidy3d():
    """Deferred tidy3d import + the shared media; only stage-0 ``--run`` pays it."""
    import tidy3d as td
    from tidy3d.plugins.mode import ModeSolver

    td.config.logging_level = "ERROR"
    media = {
        "si": td.Medium(permittivity=N_SI ** 2),
        "oxt": td.Medium(permittivity=N_TOP ** 2),
        "oxb": td.Medium(permittivity=N_BOX ** 2),
    }
    return td, ModeSolver, media


def slab_neff_modesolve(d, lda=LAMBDA0):
    """TE0 index of the slab (top oxide / Si core thickness d / semi-infinite BOX)
    via the local 2-D (x-invariant) ModeSolver. Returns Re(n_eff)."""
    td, ModeSolver, mat = _tidy3d()
    freq = td.C_0 / lda
    y_hi, y_lo = d + T_TOP, -2.0
    yc, Ly = 0.5 * (y_hi + y_lo), y_hi - y_lo
    structs = [
        td.Structure(geometry=td.Box.from_bounds((-_MS_INF, 0, -_MS_INF), (_MS_INF, y_hi, _MS_INF)), medium=mat["oxt"]),
        td.Structure(geometry=td.Box.from_bounds((-_MS_INF, y_lo, -_MS_INF), (_MS_INF, 0, _MS_INF)), medium=mat["oxb"]),
        td.Structure(geometry=td.Box.from_bounds((-_MS_INF, 0, -_MS_INF), (_MS_INF, d, _MS_INF)), medium=mat["si"]),
    ]
    sim = td.Simulation(
        center=(0, yc, 0), size=(0, Ly, 2.0),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=MSPW, wavelength=lda),
        structures=structs, sources=[], run_time=1e-13,
        boundary_spec=td.BoundarySpec(x=td.Boundary.periodic(), y=td.Boundary.pml(), z=td.Boundary.pml()),
    )
    ms = ModeSolver(simulation=sim, plane=td.Box(center=(0, yc, 0), size=(td.inf, Ly - 0.4, 0)),
                    mode_spec=td.ModeSpec(num_modes=2, target_neff=N_SI), freqs=[freq])
    data = ms.solve()
    nes = [complex(data.n_eff.isel(mode_index=i).values.ravel()[0]) for i in range(2)]
    tes = [float(np.asarray(data.TE_fraction.isel(mode_index=i).values).ravel()[0]) for i in range(2)]
    te0 = [i for i in range(2) if tes[i] > 0.5] or [int(np.argmax(tes))]
    return float(max(nes[i].real for i in te0))


def strip_neff(w_strip=12.0, t_box=T_BOX, num_modes=6, mspw=22):
    """Fully-vectorial 2-D ModeSolver quasi-TE0 index of a ``w_strip``-um SOI strip
    (top oxide / 220 nm Si core / BOX / semi-infinite oxide below — no substrate,
    matching the analytic slab). Returns (neff_real, TE_fraction, core_confinement)."""
    td, ModeSolver, mat = _tidy3d()
    freq0 = td.C_0 / LAMBDA0
    x_pad = 4.0
    Lx = w_strip + 2 * x_pad
    y_hi, y_lo = T_SI + T_TOP, -(t_box + 0.6)
    structs = [
        td.Structure(geometry=td.Box.from_bounds((-_MS_INF, 0, -_MS_INF), (_MS_INF, y_hi, _MS_INF)), medium=mat["oxt"]),
        td.Structure(geometry=td.Box.from_bounds((-_MS_INF, -_MS_INF, -_MS_INF), (_MS_INF, 0, _MS_INF)), medium=mat["oxb"]),
        td.Structure(geometry=td.Box(center=(0, T_SI / 2, 0), size=(w_strip, T_SI, td.inf)), medium=mat["si"]),
    ]
    sim = td.Simulation(
        center=(0, (y_lo + y_hi) / 2, 0), size=(Lx, y_hi - y_lo, 2.0),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=mspw, wavelength=LAMBDA0),
        structures=structs, sources=[], run_time=1e-13,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.pml(), z=td.Boundary.periodic()),
    )
    plane = td.Box(center=(0, (y_lo + y_hi) / 2, 0), size=(Lx - 0.5, (y_hi - y_lo) - 0.2, 0))
    ms = ModeSolver(simulation=sim, plane=plane,
                    mode_spec=td.ModeSpec(num_modes=num_modes, target_neff=2.84), freqs=[freq0])
    data = ms.solve()
    E2 = (np.abs(data.Ex) ** 2 + np.abs(data.Ey) ** 2 + np.abs(data.Ez) ** 2).sel(f=freq0)
    xc, yc = E2.x.values, E2.y.values
    core_mask = (np.abs(xc)[:, None] < w_strip / 2 + 0.1) & (yc[None, :] >= -0.02) & (yc[None, :] <= T_SI + 0.02)
    confs, nes = [], []
    for i in range(num_modes):
        e2 = np.real(E2.isel(mode_index=i).sum(dim="z").transpose("x", "y").values)
        confs.append(float(e2[core_mask].sum() / e2.sum()))
        nes.append(complex(data.n_eff.isel(mode_index=i).values.ravel()[0]))
    core = [i for i, c in enumerate(confs) if c > 0.5] or [int(np.argmax(confs))]
    j = core[0]
    Ex = data.Ex.isel(mode_index=j).sel(f=freq0).squeeze()
    field = {"x": Ex.x.values.tolist(), "y": Ex.y.values.tolist(),
             "Ex": np.real(Ex.transpose("x", "y").values).tolist(),
             "w_strip": w_strip, "neff": float(nes[j].real)}
    return float(nes[j].real), field, float(confs[j])


def compute_neff(etch_grid=None):
    """Stage-0 effective-index block: analytic vs ModeSolver slab n_eff (unetched
    + etched sweep) and the 12-um strip n_eff (3D->2D reduction). Local; no cloud."""
    if etch_grid is None:
        etch_grid = np.round(np.linspace(0.0, 0.16, 33), 4)
    neff_unetch = slab_neff_modesolve(T_SI)
    neff_etched = [slab_neff_modesolve(T_SI - ed) for ed in etch_grid]
    neff_etched_analytic = [slab_te_analytic(T_SI - ed) for ed in etch_grid]
    neff_slab_analytic = slab_te_analytic(T_SI)
    neff_strip, strip_field, conf = strip_neff(12.0)
    return {
        "_strip_field": strip_field,  # popped by compute() -> saved as npz (Fig. 2)
        "neff_unetch": round(neff_unetch, 4),
        "neff_slab_analytic": round(neff_slab_analytic, 4),
        "neff_strip": round(neff_strip, 4),
        "strip_core_confinement": round(conf, 3),
        "dneff_strip_slab": round(abs(neff_strip - neff_slab_analytic), 4),
        "implied_n_si_paper": round(implied_n_si(), 4),
        "ed_grid": [float(x) for x in etch_grid],
        "neff_etched": [round(x, 4) for x in neff_etched],
        "neff_etched_analytic": [round(x, 4) for x in neff_etched_analytic],
    }


def compute() -> dict:
    """Full stage-0 results: the effective-index block (compute_neff) plus the
    ~80% uniform-grating Gaussian-overlap ceiling (pure numpy). This is what
    ``common.run_stage_main`` calls for the ``modesolver`` builder under --run.
    The 12-um strip mode field (Fig. 2) is cached to results/stage0_strip_field.npz."""
    from pathlib import Path

    d = compute_neff()
    sf = d.pop("_strip_field", None)
    if sf:
        out = Path(__file__).resolve().parent.parent / "results" / "stage0_strip_field.npz"
        np.savez(out, x=np.array(sf["x"]), y=np.array(sf["y"]), Ex=np.array(sf["Ex"]))
    mx, pars, curve = uniform_overlap_ceiling()
    d["uniform_overlap_max"] = round(mx, 4)
    d["uniform_overlap_alpha_w"] = round(pars["alpha_w"], 3)
    d["uniform_ceiling_curve"] = curve
    return d
