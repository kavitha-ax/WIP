"""Han et al. 2023 — reproduce.py  (Step 7)

Pure functions for every reproducibility-class (1) and (2) output identified in
reproducibility_gate.md. INPUTs come from parameters.csv; solver-input
parameters are exposed as module-level dicts with nominal + range, for use by
the Step 10 marimo sweep.

No Maxwell solver. No hidden globals. SI base units; convert at I/O boundary.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
import pandas as pd

# ──────────────────────────────────────────────────────────────────────────────
# Constants and parameter loader
# ──────────────────────────────────────────────────────────────────────────────

C_LIGHT = 2.998e8  # m / s

ROOT = Path(__file__).parent


@dataclass(frozen=True)
class SolverInput:
    """A parameter we cannot derive from algebra alone — value/range come from
    a Maxwell solver, a fit to a measured curve, or a paper-stated assumption.
    Used by the marimo sweep panel."""
    name: str
    nominal: float
    lo: float
    hi: float
    unit: str
    why: str


SOLVER_INPUTS = {
    "n_g": SolverInput(
        "n_g", 6.1, 5.5, 8.5, "dimensionless",
        "passband group index; nominal = Fig 1F plateau, range = full passband from Fig 1F",
    ),
    "eta_0": SolverInput(
        # Back-fit from paper design point via fit_eta_0_from_design(...):
        # η_eff(V=4V)=0.013 π/V, n_g=6.1, V_bi=0.7V, L=120 μm, λ₀=1550 nm
        # ⇒  η_0 ≈ 4.135e-5 V^(−1/2). Range ±50% brackets Fig 2E low/med/high doping.
        "eta_0", 4.135e-5, 2e-5, 8e-5, "V^(-1/2)",
        "Soref-Bennett carrier-mode coefficient; η = η_0·(√(V+V_bi)−√V_bi) is dimensionless. "
        "Fit to Fig 2E low-doping at V=4 V design bias.",
    ),
    "V_bi": SolverInput(
        "V_bi", 0.7, 0.5, 1.0, "V",
        "built-in voltage of Si PN junction; not directly stated in paper",
    ),
    "Q_propagating": SolverInput(
        "Q_propagating", 5000.0, 3000.0, 8000.0, "dimensionless",
        "propagation-loss Q from FDTD; paper-stated ~5000",
    ),
    "Q_loading": SolverInput(
        "Q_loading", 1911.0, 1000.0, 3000.0, "dimensionless",
        "end-leakage Q; back-derived from BW_O = 140 GHz and Q_prop = 5000",
    ),
}


def load_params(csv_path: Path | str | None = None) -> dict:
    """Load parameters.csv into a flat {name: value} dict (SI where applicable)."""
    if csv_path is None:
        csv_path = ROOT / "parameters.csv"
    df = pd.read_csv(csv_path)
    out: dict[str, float] = {}
    for _, r in df.iterrows():
        try:
            v = float(r["value"])
        except (TypeError, ValueError):
            continue
        out[r["name"]] = v
    return out


# ──────────────────────────────────────────────────────────────────────────────
# Class-(1) algebra
# ──────────────────────────────────────────────────────────────────────────────

def active_length(N_r: float, N_p: float, a: float) -> float:
    """L = 2 · N_r · N_p · a  (paper line 45)"""
    return 2.0 * N_r * N_p * a


def v_pi_single_arm(eta_eff_pi_per_V: float) -> float:
    """V_π = 1 / η_eff  (efficiency factor definition; line 47)"""
    return 1.0 / eta_eff_pi_per_V


def kappa_from_passband(delta_lambda: float, lambda_0: float) -> float:
    """κ ≈ Δλ / (2 λ₀)  (paper line 41: Δλ ∝ 2κλ₀)"""
    return delta_lambda / (2.0 * lambda_0)


def passband_from_kappa(kappa: float, lambda_0: float) -> float:
    """Inverse of `kappa_from_passband`."""
    return 2.0 * kappa * lambda_0


def Q_total_from_BW_O(BW_O: float, lambda_0: float) -> float:
    """Q = c / (λ₀ · BW_O)  (paper line 49)"""
    return C_LIGHT / (lambda_0 * BW_O)


def BW_O_from_Q(Q: float, lambda_0: float) -> float:
    """BW_O = c / (λ₀ · Q)"""
    return C_LIGHT / (lambda_0 * Q)


def Q_total_from_components(Q_loading: float, Q_propagating: float) -> float:
    """1/Q = 1/Q_loading + 1/Q_propagating  (paper line 49)"""
    return 1.0 / (1.0 / Q_loading + 1.0 / Q_propagating)


def Q_loading_from_total(Q_total: float, Q_propagating: float) -> float:
    """Solve Q-decomposition for Q_loading."""
    return 1.0 / (1.0 / Q_total - 1.0 / Q_propagating)


def R_j_C_j_from_BW_E(BW_E: float) -> float:
    """R_j · C_j = 1 / (2π · BW_E)  (paper line 100)"""
    return 1.0 / (2.0 * math.pi * BW_E)


def BW_E_from_RC(R_j_C_j: float) -> float:
    """BW_E = 1 / (2π · R_j · C_j)"""
    return 1.0 / (2.0 * math.pi * R_j_C_j)


def BW_EO_eq1(BW_E: float, BW_O: float) -> float:
    """1/BW_EO² = 1/BW_E² + 1/BW_O²  (paper Eq. 1)"""
    return 1.0 / math.sqrt(1.0 / BW_E**2 + 1.0 / BW_O**2)


def gc_efficiency_from_loss_dB(loss_dB: float) -> float:
    """η_GC = 10^(−loss/10)  (per-coupler optical power efficiency)"""
    return 10.0 ** (-loss_dB / 10.0)


def loss_per_unit_length(alpha_dB: float, L_m: float) -> float:
    """α/cm = α_total / L; convert L from m to cm internally."""
    return alpha_dB / (L_m * 100.0)


def sdfec_overhead(R_line: float, R_net: float) -> float:
    """(R_line − R_net) / R_line · 100  (percent overhead)"""
    return (R_line - R_net) / R_line * 100.0


# ──────────────────────────────────────────────────────────────────────────────
# Class-(2): require ≥1 solver-input
# ──────────────────────────────────────────────────────────────────────────────

def eta_voltage(eta_0: float, V: float, V_bi: float) -> float:
    """η(V) = η₀ · (√(V + V_bi) − √V_bi)  (paper line 47)

    Note: V is the reverse-bias magnitude (positive number).
    """
    return eta_0 * (math.sqrt(V + V_bi) - math.sqrt(V_bi))


def phase_accumulated(
    *, eta_0: float, V: float, V_bi: float, n_g: float,
    N_r: float, N_p: float, a: float, lambda_0: float,
) -> float:
    """φ = η · n_g · (2 N_r N_p a) · 2π / λ₀  (paper Eq. 2)"""
    eta = eta_voltage(eta_0, V, V_bi)
    L = active_length(N_r, N_p, a)
    return eta * n_g * L * (2.0 * math.pi / lambda_0)


def efficiency_factor(
    *, eta_0: float, V: float, V_bi: float, n_g: float,
    N_r: float, N_p: float, a: float, lambda_0: float,
) -> float:
    """η_eff = φ / (π · V)  (paper definition, line 47)"""
    phi = phase_accumulated(
        eta_0=eta_0, V=V, V_bi=V_bi, n_g=n_g,
        N_r=N_r, N_p=N_p, a=a, lambda_0=lambda_0,
    )
    return phi / (math.pi * V)


def n_g_from_kappa(lambda_0: float, kappa: float, N_p: float, a: float) -> float:
    """n_g = λ₀ / (4π · κ · N_p · a)  (paper line 43)"""
    return lambda_0 / (4.0 * math.pi * kappa * N_p * a)


def fit_eta_0_from_design(
    *, eta_eff_target_pi_per_V: float, V: float, V_bi: float, n_g: float,
    N_r: float, N_p: float, a: float, lambda_0: float,
) -> float:
    """Back-derive η₀ that makes Eq. 2 reproduce a target η_eff at the given bias.

    Inverts:  η_eff_target · π · V  =  η₀ · (√(V+V_bi) − √V_bi) · n_g · 2N_rN_pa · 2π/λ₀
    """
    L = active_length(N_r, N_p, a)
    sq_term = math.sqrt(V + V_bi) - math.sqrt(V_bi)
    return (eta_eff_target_pi_per_V * math.pi * V * lambda_0) / (
        sq_term * n_g * L * 2.0 * math.pi
    )


# ──────────────────────────────────────────────────────────────────────────────
# S21 model (used to reconstruct Fig 4D fitted curve)
# ──────────────────────────────────────────────────────────────────────────────

def _pole_dB(f: float, bw_3dB: float) -> float:
    """|H(f)|² in dB for a first-order pole whose −3 dB (in power) is `bw_3dB`."""
    return -10.0 * math.log10(1.0 + (f / bw_3dB) ** 2)


def S21_dB(f_Hz: float, BW_E: float, BW_O: float) -> float:
    """Combined modulator S21 in dB.

    |S21(f)|² = |H_E(f)|² · |H_O(f)|², each first-order, so the −3 dB point of
    the product is at the Eq.-1 quadrature combination of the two sub-bandwidths.

    Returns 20·log10|S21| equivalent (electrical-to-optical S21 in dB).
    """
    return _pole_dB(f_Hz, BW_E) + _pole_dB(f_Hz, BW_O)


# ──────────────────────────────────────────────────────────────────────────────
# Convenience: design-point reproduction at a glance
# ──────────────────────────────────────────────────────────────────────────────

def design_point(params: dict | None = None) -> dict:
    """Apply the algebra to the Han et al. design point. Returns a dict mapping
    output name → (value, unit). Useful as the headline reproduce table."""
    p = params or load_params()
    a_m  = p["grating_period"] * 1e-9      # nm → m
    L0   = p["center_wavelength"] * 1e-9   # nm → m
    BW_E = p["electrical_bandwidth_design"] * 1e9  # GHz → Hz
    BW_O = p["optical_bandwidth_design"] * 1e9
    out = {
        "L_active (μm)":       (active_length(p["resonators"], p["periods_per_supercell"], a_m) * 1e6, "μm"),
        "V_π_single_arm (V)":  (v_pi_single_arm(p["efficiency_factor_design"]), "V"),
        "κ_design (× passband)":(kappa_from_passband(p["passband_width_designed"], p["center_wavelength"]), "—"),
        "κ_meas  (× passband)":(kappa_from_passband(p["passband_width_measured"], p["center_wavelength"]), "—"),
        "Q_total (from BW_O)": (Q_total_from_BW_O(BW_O, L0), "—"),
        "Q_loading (back-derived)": (Q_loading_from_total(
            Q_total_from_BW_O(BW_O, L0), SOLVER_INPUTS["Q_propagating"].nominal), "—"),
        "R_j·C_j (ps)":        (R_j_C_j_from_BW_E(BW_E) * 1e12, "ps"),
        "BW_EO_design (GHz)":  (BW_EO_eq1(BW_E, BW_O) / 1e9, "GHz"),
        "α_PS per cm (dB/cm)": (loss_per_unit_length(
            p["phase_shifter_loss_total"], p["fabricated_length"] * 1e-6), "dB/cm"),
        "GC efficiency (%)":   (gc_efficiency_from_loss_dB(p["grating_coupler_loss_each"]) * 100.0, "%"),
        "SD-FEC overhead (%)": (sdfec_overhead(p["data_rate_max"], p["net_rate_after_FEC"]), "%"),
        "η_eff_design (π/V)":  (efficiency_factor(
            eta_0=SOLVER_INPUTS["eta_0"].nominal,
            V=p["operating_bias"],
            V_bi=SOLVER_INPUTS["V_bi"].nominal,
            n_g=SOLVER_INPUTS["n_g"].nominal,
            N_r=p["resonators"], N_p=p["periods_per_supercell"],
            a=a_m, lambda_0=L0,
        ), "π/V"),
    }
    return out


if __name__ == "__main__":
    p = load_params()
    print(f"Loaded {len(p)} parameters from parameters.csv")
    print()
    print("Design-point reproduction:")
    print("-" * 60)
    for k, (v, u) in design_point(p).items():
        print(f"  {k:34s}  {v:>10.4g}  {u}")
