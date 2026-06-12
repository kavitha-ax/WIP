"""RF distributed-line model (Eqs. 4–9): RLGC propagation, terminated-line S11,
rigorous Chung-2010-style EO S21 with reflection corrections, and 3-dB BW extraction.

References for the closed-form S21 (with source/load impedance mismatch):
  Chung, Park, Choi, Park & Choi, "An eo response model of a high-speed
  traveling-wave Mach-Zehnder modulator considering reflections..." JLT 28, 2010.
  Ghione, "An efficient analytic procedure for the analysis of MMIC and
  CMC interconnects," IEEE J. Quantum Electron. 26, 1990.
"""
from __future__ import annotations
from dataclasses import dataclass

import numpy as np
import pandas as pd
from pathlib import Path
from scipy.optimize import least_squares
from scipy.signal import savgol_filter

HERE = Path(__file__).parent
EXTRACTED = HERE.parent / "extracted"

C0 = 299_792_458.0  # m/s


# ---------------------------------------------------------------------------
# Eq. 4 — distributed RLGC propagation
# ---------------------------------------------------------------------------

def gamma_Z(f_Hz, R, L, G, C):
    """Per-unit-length γ(f) and Z_c(f) for the loaded line.

    Inputs are SI per-unit-length: R [Ω/m], L [H/m], G [S/m], C [F/m].
    Returns γ [1/m] (complex), Z_c [Ω] (complex). f_Hz can be array.
    """
    omega = 2.0 * np.pi * np.asarray(f_Hz, dtype=float)
    z_series = R + 1j * omega * L
    y_shunt = G + 1j * omega * C
    gamma = np.sqrt(z_series * y_shunt)
    Z_c = np.sqrt(z_series / y_shunt)
    return gamma, Z_c


# ---------------------------------------------------------------------------
# Eq. 5–6 — terminated-line input impedance and S11
# ---------------------------------------------------------------------------

def Z_in_terminated_line(f_Hz, length_m, R, L, G, C, Z_OCT):
    """Eq. 5: input impedance of a length-`length_m` line terminated in Z_OCT."""
    gamma, Z_c = gamma_Z(f_Hz, R, L, G, C)
    tanh_gL = np.tanh(gamma * length_m)
    return Z_c * (Z_OCT + Z_c * tanh_gL) / (Z_c + Z_OCT * tanh_gL)


def S11_terminated(f_Hz, length_m, R, L, G, C, Z_OCT, Z_0=50.0):
    """Eq. 6: complex S11 of the line + OCT termination, source = Z_0."""
    Z_in = Z_in_terminated_line(f_Hz, length_m, R, L, G, C, Z_OCT)
    return (Z_in - Z_0) / (Z_in + Z_0)


def S11_dB(f_Hz, length_m, R, L, G, C, Z_OCT, Z_0=50.0):
    return 20.0 * np.log10(np.abs(S11_terminated(f_Hz, length_m, R, L, G, C, Z_OCT, Z_0)))


# ---------------------------------------------------------------------------
# Eq. 7 — EO S21 (rigorous Chung 2010 form with reflection corrections)
# ---------------------------------------------------------------------------

def EO_S21_chung(f_Hz, length_m, R, L, G, C, Z_OCT, n_g_opt, Z_0=50.0):
    """Rigorous traveling-wave EO transfer function with source/load reflection.

    Following Chung 2010 (Eqs. 12–14 of that paper, slightly cleaned-up notation):

      Γ_S = (Z_c - Z_0) / (Z_c + Z_0)        # source-to-line reflection
      Γ_L = (Z_OCT - Z_c) / (Z_OCT + Z_c)    # line-to-OCT reflection
      β_opt = n_g_opt · ω / c

    Forward and backward microwave waves on the line each induce optical
    modulation; integrating the phase contribution along L gives the
    forward/backward Chung kernels F±(L) where:

      F_plus  = (1 - exp(-(γ - jβ_opt)·L)) / ((γ - jβ_opt)·L)
      F_minus = (1 - exp(-(γ + jβ_opt)·L)) / ((γ + jβ_opt)·L)

    The total EO response (normalized) is:

      m(f) = (1 / (1 - Γ_S·Γ_L·exp(-2γL))) · ( F_plus + Γ_L·exp(-γL)·F_minus )
             · (1 - Γ_S)/2

    The leading (1-Γ_S)/2 accounts for the voltage actually launched into the
    line from a Z_0-source feeding Z_c. The denominator captures the infinite
    series of back-and-forth reflections between source and load that produce
    the low-frequency peaking. Returns a complex array.
    """
    omega = 2.0 * np.pi * np.asarray(f_Hz, dtype=float)
    gamma, Z_c = gamma_Z(f_Hz, R, L, G, C)
    beta_opt = n_g_opt * omega / C0
    gL = gamma * length_m

    # Reflection coefficients
    Gamma_S = (Z_c - Z_0) / (Z_c + Z_0)
    Gamma_L = (Z_OCT - Z_c) / (Z_OCT + Z_c)

    # Forward / backward kernels (avoid division by zero when arg → 0)
    def kernel(arg):
        # (1 - exp(-arg)) / arg with safe limit at arg=0
        out = np.empty_like(arg, dtype=complex)
        small = np.abs(arg) < 1e-12
        out[small] = 1.0 - arg[small] / 2.0  # Taylor: 1 - a/2 + a²/6 - ...
        a = arg[~small]
        out[~small] = (1.0 - np.exp(-a)) / a
        return out

    F_plus = kernel(gL - 1j * beta_opt * length_m)
    F_minus = kernel(gL + 1j * beta_opt * length_m)

    multi_reflection = 1.0 / (1.0 - Gamma_S * Gamma_L * np.exp(-2.0 * gL))
    response = multi_reflection * (F_plus + Gamma_L * np.exp(-gL) * F_minus) * (1.0 - Gamma_S) / 2.0
    return response


def EO_S21_dB_rel(f_Hz, length_m, R, L, G, C, Z_OCT, n_g_opt, Z_0=50.0, f_ref_Hz=1.5e9):
    """Eq. 7 + Eq. 8 normalization: |m(f)|² in dB relative to f_ref."""
    m = EO_S21_chung(f_Hz, length_m, R, L, G, C, Z_OCT, n_g_opt, Z_0)
    m_ref = EO_S21_chung(np.array([f_ref_Hz]), length_m, R, L, G, C, Z_OCT, n_g_opt, Z_0)
    return 20.0 * np.log10(np.abs(m) / np.abs(m_ref[0]))


# ---------------------------------------------------------------------------
# Eq. 8 — 3-dB BW with first-sustained-drop rule
# ---------------------------------------------------------------------------

def bw_3dB(f_Hz, S21_dB_rel, window_GHz=10.0, threshold_dB=-3.0,
           f_search_max_Hz=48e9, median_window=5):
    """3-dB E-O bandwidth via the *fraction-below-threshold* rule.

    The naive "last crossing" rule and the "first sustained drop" rule both
    fail on the noisy extracted S21 traces — the curve oscillates around -3 dB
    over a wide band before staying below. Use a robust rule instead:

        f_3dB = largest f such that median(y in [f-window/2, f+window/2]) >= -3 dB
                AND median in [f, f+window] < -3 dB

    Equivalently: smooth via running median (width = `median_window`),
    then find the last crossing within [0, f_search_max] of the smoothed curve.
    """
    f = np.asarray(f_Hz, dtype=float)
    y = np.asarray(S21_dB_rel, dtype=float)
    idx_sorted = np.argsort(f)
    f, y = f[idx_sorted], y[idx_sorted]
    # Restrict to a sane search region — past ~48 GHz the trace is dominated by noise.
    m = f <= f_search_max_Hz
    f, y = f[m], y[m]
    if len(y) < median_window:
        return float("nan")
    # Running median to suppress per-bin spikes.
    half = median_window // 2
    y_med = np.array([np.median(y[max(0, i - half):i + half + 1]) for i in range(len(y))])
    # Find the largest f where y_med crosses from >= -3 to < -3.
    cross_idx = None
    for i in range(1, len(y_med)):
        if y_med[i - 1] >= threshold_dB and y_med[i] < threshold_dB:
            cross_idx = i
    if cross_idx is None:
        return float("nan")
    x1, x2 = f[cross_idx - 1], f[cross_idx]
    y1, y2 = y_med[cross_idx - 1], y_med[cross_idx]
    if y2 == y1:
        return float(x2)
    return float(x1 + (threshold_dB - y1) * (x2 - x1) / (y2 - y1))


# ---------------------------------------------------------------------------
# Data loading + smoothing
# ---------------------------------------------------------------------------

def load_S21_csv(band):
    fn = {"O": "img-5_O-band_S21.csv", "C": "img-4_C-band_S21.csv"}[band]
    return pd.read_csv(EXTRACTED / fn)


def load_S11_csv(band):
    fn = {"O": "img-5_O-band_S11.csv", "C": "img-4_C-band_S11.csv"}[band]
    return pd.read_csv(EXTRACTED / fn)


def smooth_S21(f, y, window=7, poly=2):
    """Savitzky-Golay smoothing — pulls noise without erasing the 12 GHz peak."""
    if len(f) < window:
        return f, y
    idx = np.argsort(f)
    f_s, y_s = f[idx], y[idx]
    y_smooth = savgol_filter(y_s, window_length=window, polyorder=poly, mode="interp")
    return f_s, y_smooth


# ---------------------------------------------------------------------------
# RLGC fit to digitized S11 (Steps 7 + 8)
# ---------------------------------------------------------------------------

@dataclass
class RLGCFit:
    R: float
    L: float
    G: float
    C: float
    cost: float
    n_points: int
    converged: bool


def fit_RLGC_to_S11(f_Hz, S11_dB_measured, length_m, Z_OCT, Z_0=50.0,
                    x0=None, bounds=None) -> RLGCFit:
    """Least-squares fit of (R, L, G, C) per-unit-length to a measured |S11(f)| in dB."""
    if x0 is None:
        x0 = np.array([1.0e3, 4.0e-7, 1.0e-3, 2.0e-10])
    if bounds is None:
        bounds = (np.array([1e2, 1e-8, 0.0, 1e-11]),
                  np.array([1e5, 1e-5, 1.0, 1e-8]))

    f = np.asarray(f_Hz, dtype=float)
    y_meas = np.asarray(S11_dB_measured, dtype=float)

    def residuals(p):
        R, L, G, C = p
        y_model = S11_dB(f, length_m, R, L, G, C, Z_OCT, Z_0)
        return y_model - y_meas

    res = least_squares(residuals, x0, bounds=bounds, method="trf", max_nfev=500)
    R_, L_, G_, C_ = res.x
    return RLGCFit(R_, L_, G_, C_, float(res.cost), len(f), res.success)
