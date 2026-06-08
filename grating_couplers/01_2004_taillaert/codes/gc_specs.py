"""gc_specs.py — single source of truth for the Taillaert-2004 grating-coupler twin.

Used in: **all stages**. Every other module imports its constants/targets here so
the four stages stay numerically consistent:
  - mode_solve_neff.py / stage_0 (slab indices, materials),
  - gc_fdtd.py / stages 1-3 (geometry constants, apodization recipe),
  - gc_figures.py, gc_results.py, gc_schematic.py, validate.py, digital_twin.py
    (paper-reported targets + the apodization math used to redraw the figures).

Pure numpy/scipy only — it imports **no** tidy3d, so the replay / validation /
notebook paths never need cloud credentials.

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
BEST_PLAIN = [0.6270, 0.1060, 0.6767, 5.957, 5.024, 0.925, 0.100]   # plain SOI
BEST_DBR = [0.6101, 0.0757, 1.2850, 6.813, 5.355, 0.925, 0.100]     # + 2-pair DBR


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
    G^2(z) sets the required leakage alpha~(z) (Eq. 3); the sin^2 duty law inverts
    it to a duty f_i, quantized to a 5 nm grid and clamped to [30 nm, Lambda/2].
    Returns (z_centres, groove_widths, total_length). Used in stages 1-3."""
    period, chirp, alpha_max, z0, w0d, t_box, etch_depth = p
    periods = period * (1 + chirp * (np.arange(N_GROOVES) - N_GROOVES / 2) / N_GROOVES)
    edges = np.concatenate([[0.0], np.cumsum(periods)])
    zc = 0.5 * (edges[:-1] + edges[1:])
    L = edges[-1]
    z = np.linspace(0, L, 3000)
    ta, _, _ = required_alpha(z, z0, w0d)
    ta = np.interp(zc, z, ta)
    fg = np.arcsin(np.sqrt(np.clip(ta / alpha_max, 0, 1))) / np.pi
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
