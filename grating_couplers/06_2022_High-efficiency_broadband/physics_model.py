"""Physics-based reduced models for the Tan 2022 HPW grating couplers.

Equations used (all pure algebra / 1D integrals — no Maxwell solver):

- Eq.(1) — period-increment apodization rule (Tan 2022)
- Eq.(2) — parallel-capacitor EMT for the per-pair n_eff
- First-order Bragg condition  λ = P (n_eff − n0 sin θ)
- Propagation loss  α [dB/µm] = (2π/λ) · Im{n_eff} · 20/ln(10)
- Gaussian-envelope grating-coupler spectral lineshape from the Fourier
  transform of an apodized radiation envelope on a Bragg-matched grating,
  with modal propagation loss baked in.

The spectrum model takes its place in `notebook.py` as the basis of the
"Spectrum (Gaussian envelope)" tab. It is a *reduced* model — it captures
the lineshape from envelope-FT physics, but does not predict the absolute
peak efficiency (that requires 2D/3D FDTD); the peak η is exposed as a
calibration knob in the tab.
"""
from __future__ import annotations

import math
import numpy as np


# ───────────────────────────────────────────────────────────────────────
# Eq.(1) + Eq.(2) sequence builder — exposed standalone so the Designer
# tab can drive it from sliders without round-tripping through reproduce.py.
# ───────────────────────────────────────────────────────────────────────
def emt_neff(f, n_tooth: float, n_groove: float):
    """Eq.(2) parallel-capacitor EMT for a TM-incident pair."""
    f = np.asarray(f, dtype=float)
    return np.sqrt(f * n_tooth ** 2 + (1.0 - f) * n_groove ** 2)


def period_sequence_eq1(f_seq, P_start_nm: float, theta_deg: float,
                        n_tooth: float, n_groove: float, n0: float):
    """Integrate Eq.(1) along an arbitrary f sequence."""
    f_seq = np.asarray(f_seq, dtype=float)
    n_eff = emt_neff(f_seq, n_tooth, n_groove)
    sin_t = math.sin(math.radians(theta_deg))
    Ps = [float(P_start_nm)]
    for i in range(len(n_eff) - 1):
        denom = n0 * sin_t - n_eff[i]
        dP = (n_eff[i + 1] - n_eff[i]) / denom * Ps[-1]
        Ps.append(Ps[-1] + dP)
    Ps = np.array(Ps, dtype=float)
    lam_b = Ps * (n_eff - n0 * sin_t)
    return n_eff, Ps, lam_b


# ───────────────────────────────────────────────────────────────────────
# Propagation loss
# ───────────────────────────────────────────────────────────────────────
def alpha_dB_per_um(im_neff: float | np.ndarray,
                    lambda_nm: float | np.ndarray = 1550.0) -> float | np.ndarray:
    """α [dB/µm] from Im{n_eff} at a free-space wavelength λ.

    α = (2π/λ)·Im{n_eff} (in Neper per length) × 20/ln(10) (Neper→dB).
    """
    im_neff = np.asarray(im_neff, dtype=float)
    lam = np.asarray(lambda_nm, dtype=float)
    k0_per_um = 2.0 * np.pi * 1e3 / lam              # 1/µm (λ in nm)
    alpha_neper_per_um = k0_per_um * im_neff
    return alpha_neper_per_um * (20.0 / math.log(10))


# ───────────────────────────────────────────────────────────────────────
# Reduced spectral model — Gaussian-envelope FT
#
# For a 1D apodized grating coupler designed so the local Bragg condition
# is satisfied at λ₀ along its full length L, the spectral coupling
# efficiency follows from
#
#     CE(λ) = η_peak · | ∫₀^L  A(z) e^(-α(λ) z / 2)  e^(j Δβ(λ) z) dz |²
#                       --------------------------------------------------
#                       | ∫₀^L  A(z) e^(-α(λ₀) z / 2) dz |²
#
# where
#   A(z)   — Gaussian radiation amplitude per unit length (mode-matched
#            to the fiber)
#   Δβ(λ) — phase-matching mismatch from the out-coupling Bragg condition
#           evaluated at the slab's group index n_g; using exact β(λ) =
#           2π n_g(λ)/λ (linearised n_g) and  k_// = (2π/λ) n_0 sin θ,
#           Δβ(λ) = β(λ) − β(λ₀) − [k_//(λ) − k_//(λ₀)]
#                 = 2π[ n_g(λ⁻¹ − λ₀⁻¹) − n_0 sin θ (λ⁻¹ − λ₀⁻¹) ]
#                 = 2π(n_g − n_0 sin θ)(λ⁻¹ − λ₀⁻¹)
#   α(λ)   — propagation loss in dB/µm, taken as wavelength-independent
#            over the model's narrow window (≤ few % drift)
#
# The peak efficiency η_peak is NOT predicted; it is a calibration knob.
# The lineshape (FWHM, asymmetry) IS predicted from σ, L, z₀, α, n_g.
# ───────────────────────────────────────────────────────────────────────
def gaussian_envelope_spectrum(
    lambda_nm: np.ndarray,
    *,
    lambda0_nm: float = 1550.0,
    L_um: float = 17.5,
    z0_um: float = 8.75,
    sigma_um: float = 3.4,
    n_g: float = 4.0,
    theta_deg: float = 10.0,
    n0: float = 1.445,
    alpha_dB_per_um: float = 0.10,
    eta_peak: float = 0.91,
    n_z: int = 4096,
) -> np.ndarray:
    """1-D apodized GC spectral lineshape from Gaussian-envelope FT."""
    lam = np.asarray(lambda_nm, dtype=float)
    z = np.linspace(0.0, L_um, n_z)                  # µm
    A = np.exp(-((z - z0_um) / sigma_um) ** 2)        # Gaussian radiation amplitude
    alpha_amp_np_per_um = (math.log(10) / 20.0) * alpha_dB_per_um  # field amplitude decay
    decay = np.exp(-alpha_amp_np_per_um * z)
    Eg = A * decay                                    # amplitude envelope
    _trap = getattr(np, "trapezoid", None) or np.trapz
    norm = _trap(Eg, z)

    sin_t = math.sin(math.radians(theta_deg))
    pref = 2.0 * np.pi * (n_g - n0 * sin_t)           # in nm·(1/nm) = dimensionless
    # Δβ(λ) [1/µm] = pref · (1/λ − 1/λ₀)  [1/nm → 1/µm via ×1000]
    out = np.empty_like(lam, dtype=float)
    for i, lam_i in enumerate(lam):
        dbeta_per_um = pref * (1.0 / lam_i - 1.0 / lambda0_nm) * 1000.0
        integ = _trap(Eg * np.exp(1j * dbeta_per_um * z), z)
        out[i] = eta_peak * (abs(integ) / abs(norm)) ** 2
    return out


def peak_and_fwhm(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Return (peak_x, peak_y, fwhm) — fwhm by linear interpolation of half-max."""
    i = int(np.argmax(y))
    half = y[i] / 2.0
    # left
    li = i
    while li > 0 and y[li] > half:
        li -= 1
    # right
    ri = i
    while ri < y.size - 1 and y[ri] > half:
        ri += 1
    if li == i or ri == i:
        return float(x[i]), float(y[i]), float("nan")

    def interp(a, b):
        if y[a] == y[b]:
            return x[a]
        return x[a] + (half - y[a]) * (x[b] - x[a]) / (y[b] - y[a])

    xl = interp(li, li + 1)
    xr = interp(ri - 1, ri)
    return float(x[i]), float(y[i]), float(xr - xl)
