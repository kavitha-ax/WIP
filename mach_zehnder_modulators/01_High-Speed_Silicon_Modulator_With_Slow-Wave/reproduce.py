"""reproduce.py — no-solver reproduction of Ding et al. 2014 (JLT 32:12).

Run with:
    uv run python reproduce.py

Every numeric value comes from `parameters.csv` (frozen at Step 4c). Each
Step-6 PASS / CONDITIONAL output is a pure function of:

  (a) parameters loaded from parameters.csv, or
  (b) the explicit SOLVER_INPUTS dict below (nominal values + ranges from
      the same CSV).

No Maxwell / FEM / FDTD / eigenmode solver is invoked. Allowed:

  - algebra, loops, finite differences, numerical quadrature
  - closed-form CPS / CPW formulas (Wheeler / conformal mapping K(k)/K'(k))
  - Soref-Bennett carrier-induced Δn / Δα
  - abrupt-junction depletion-width formula

Units carried via `pint` throughout (SI base + dB power = 20·log10|V|).
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pint
from scipy.special import ellipk

# -------------------------------------------------------------------
# Units registry. dB is added as a logarithmic alias only for reporting;
# inside calculations we keep pure power ratios / dimensionless.
# -------------------------------------------------------------------
ureg = pint.UnitRegistry()
Q = ureg.Quantity

# Speed of light, vacuum permittivity, Boltzmann, electron charge
C0 = Q(299_792_458, "m/s")
EPS0 = Q(8.854_187_817e-12, "F/m")
KB = Q(1.380_649e-23, "J/K")
QE = Q(1.602_176_634e-19, "C")
T_ROOM = Q(300, "K")

# -------------------------------------------------------------------
# Load parameters.csv into a dict-of-Quantities. Comment lines start with #.
# -------------------------------------------------------------------
HERE = Path(__file__).parent
PARAMS_PATH = HERE / "parameters.csv"


def _parse_value(raw: str, unit: str):
    """Convert raw CSV value to either a pint.Quantity or a plain float/int."""
    s = raw.strip()
    if s == "" or s == "—":
        return None
    # Allow scientific notation
    v = float(s)
    if unit == "dimensionless":
        return Q(v, "dimensionless")
    return Q(v, unit)


def load_parameters(path: Path = PARAMS_PATH) -> dict:
    out = {}
    with path.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["name"]
            if not name or name.startswith("#"):
                continue
            unit = row["unit"].strip()
            v = _parse_value(row["value"], unit)
            out[name] = {
                "value": v,
                "symbol": row["symbol"],
                "unit": unit,
                "source": row["source"],
                "io": row["io"],
                "tolerance": float(row["tolerance"]) if row["tolerance"].strip() not in ("", "—") else None,
                "citation": row["citation_or_figure"],
            }
    return out


PARAMS = load_parameters()


def pval(name: str):
    """Shortcut: parameter value as pint.Quantity."""
    return PARAMS[name]["value"]


# -------------------------------------------------------------------
# Solver inputs (4 of them — all from the Step-6 gate). Top-level constants
# with nominal + range. The marimo notebook will expose them as sliders.
# -------------------------------------------------------------------
SOLVER_INPUTS = {
    # Slow-wave loaded-line per-length L (low-frequency asymptote from Fig. 2(b))
    "L_tl_SW": {"nominal": Q(1.25, "nH/mm"), "lo": Q(1.15, "nH/mm"), "hi": Q(1.35, "nH/mm")},
    # Slow-wave loaded-line per-length C_tl (low-f from Fig. 2(c))
    "C_tl_SW": {"nominal": Q(160, "fF/mm"), "lo": Q(150, "fF/mm"), "hi": Q(170, "fF/mm")},
    # Slow-wave per-length skin-effect R_tl evaluated at 20 GHz, scales as √f
    "R_tl_SW_20GHz": {"nominal": Q(9.7, "ohm/mm"), "lo": Q(9.0, "ohm/mm"), "hi": Q(10.3, "ohm/mm")},
    # Optical-mode overlap with the depletion volume (per arm)
    "Gamma_overlap": {"nominal": Q(0.40, "dimensionless"),
                      "lo": Q(0.20, "dimensionless"),
                      "hi": Q(0.60, "dimensionless")},
}


# ===================================================================
# E0 — Convention helper
# ===================================================================
def to_dB(amp_ratio):
    """Voltage-amplitude ratio (or |S| ratio) → dB. 20 log10."""
    a = abs(amp_ratio)
    a = max(a, 1e-300)
    return 20.0 * math.log10(a)


# ===================================================================
# E1 — Distributed propagation: γ(ω), α(ω), β(ω), Z_0(ω)
# ===================================================================
def Rtl_of_f(f, R_tl_20GHz=None):
    """Skin-effect-dominated R_tl(f) ∝ √f, anchored at 20 GHz."""
    if R_tl_20GHz is None:
        R_tl_20GHz = SOLVER_INPUTS["R_tl_SW_20GHz"]["nominal"]
    f20 = Q(20, "GHz")
    return R_tl_20GHz * (f / f20).to("dimensionless").magnitude ** 0.5


def propagation_constant(f, L_tl, C_tl, C_pn, R_pn_OhmM, R_tl_20GHz=None):
    """Return (γ, α, β, Z_0, n_eff_RF) for the loaded slow-wave line at f.

    Unit conventions (all per-length, SI base):
      L_tl, R_tl, C_tl, C_pn : H/m, Ω/m, F/m, F/m
      R_pn_OhmM              : Ω·m — this is the convention where
                               R_pn × C_pn has units of seconds. Paper's
                               '0.7 Ω·cm' converts to 7e-3 Ω·m.

    The shunt-branch admittance per unit length, derived from N parallel
    R-C cells of equal size in a Δz of TL, is:
      Y_pn,perlength(ω) = jω·C_pn / (1 + jω·R_pn·C_pn)
    """
    omega = (2 * math.pi * f).to("1/s").magnitude
    R_tl = Rtl_of_f(f, R_tl_20GHz=R_tl_20GHz).to("ohm/m").magnitude
    L_tl_m = L_tl.to("H/m").magnitude
    C_tl_m = C_tl.to("F/m").magnitude
    C_pn_m = C_pn.to("F/m").magnitude
    R_pn_m = R_pn_OhmM.to("ohm m").magnitude

    Z_s = R_tl + 1j * omega * L_tl_m                                # Ω/m
    Y_pn = 1j * omega * C_pn_m / (1.0 + 1j * omega * R_pn_m * C_pn_m)  # S/m
    Y_p = 1j * omega * C_tl_m + Y_pn                                # S/m

    gamma = np.sqrt(Z_s * Y_p)                                       # 1/m (complex)
    alpha = gamma.real                                               # Np/m
    beta = gamma.imag                                                # rad/m
    Z0_c = np.sqrt(Z_s / Y_p)                                        # Ω (complex)
    Z0 = Z0_c.real
    n_RF = beta * C0.to("m/s").magnitude / omega

    return {
        "gamma": Q(complex(gamma), "1/m"),
        "alpha_Np_per_m": Q(float(alpha), "1/m"),
        "alpha_dB_per_m": Q(float(alpha) * (20.0 / math.log(10)), "1/m"),
        "beta": Q(float(beta), "1/m"),
        "Z0": Q(float(Z0), "ohm"),
        "Z0_complex": complex(Z0_c),
        "n_RF": float(n_RF),
    }


# ===================================================================
# E2 — α decomposition (low-loss limit)
# ===================================================================
def alpha_tl_only(f, Z0_real_ohm, R_tl_20GHz=None):
    R_tl = Rtl_of_f(f, R_tl_20GHz=R_tl_20GHz)
    return R_tl.to("ohm/m").magnitude / (2.0 * Z0_real_ohm)   # Np/m


def alpha_pn_only(f, Z0_real_ohm, C_pn, R_pn_perlength):
    omega = (2 * math.pi * f).to("1/s").magnitude
    C = C_pn.to("F/m").magnitude
    R = R_pn_perlength.to("ohm m").magnitude
    G = (omega**2) * R * (C**2) / (1.0 + (omega * R * C) ** 2)
    return G * Z0_real_ohm / 2.0


# ===================================================================
# E3 — EO S21 (continuously velocity-matched)
# ===================================================================
def EO_S21_dB_continuous(f, alpha_Np_per_m, L):
    aL = alpha_Np_per_m * L.to("m").magnitude
    if aL == 0:
        return 0.0
    H = (1.0 - math.exp(-aL)) / aL
    return 20.0 * math.log10(H)


# ===================================================================
# E4 — Periodic-phase-matching EO S21 for N sections
# ===================================================================
def EO_S21_dB_periodic(f, alpha_Np_per_m, beta_RF, L, N, n_g_opt):
    """N sections each of length L/N. Each section perfectly velocity-matched
    in the limit of section length → 0; finite-N gets a per-section sinc factor.

    Assumes the optical group delay is exactly cancelled by each delay loop,
    so only the per-section walk-off matters.
    """
    aL = alpha_Np_per_m * L.to("m").magnitude
    aLN = aL / N
    omega = (2 * math.pi * f).to("1/s").magnitude
    beta_opt = omega * n_g_opt / C0.to("m/s").magnitude
    dbeta = (beta_RF - beta_opt)
    L_sec = L.to("m").magnitude / N
    phi = dbeta * L_sec / 2.0
    sinc_factor = math.sin(phi) / phi if phi != 0 else 1.0

    if aLN == 0:
        per_section = 1.0
    else:
        per_section = (1.0 - math.exp(-aLN)) / aLN

    total = 0.0
    for k in range(N):
        total += math.exp(-aLN * k)
    total *= per_section * sinc_factor / N

    return 20.0 * math.log10(abs(total))


# ===================================================================
# Headline OUTPUTS — pure functions of params + solver inputs
# ===================================================================
def output_Z0_lowf(L_tl_SW=None, C_tl_SW=None):
    """E12 — characteristic impedance at low frequency, slow-wave + pn loaded."""
    L = L_tl_SW or SOLVER_INPUTS["L_tl_SW"]["nominal"]
    Ct = C_tl_SW or SOLVER_INPUTS["C_tl_SW"]["nominal"]
    Cp = pval("C_pn_0V")
    C_total = (Ct + Cp).to("F/m")
    L_si = L.to("H/m")
    Z = (L_si.magnitude / C_total.magnitude) ** 0.5
    return Q(Z, "ohm")


def output_sim_RF_BW_0V(R_pn_perlength=None,
                       C_pn=None, L_tl=None, C_tl=None, R_tl_20GHz=None,
                       L_dev=None):
    """Solve f at which the loaded-line RF |S21|² drops by 6.4 dB.
    |S21(f)| (RF voltage) = exp(-α(f) · L). 6.4 dB → α·L = 6.4 / (20/ln10) Np
    = 6.4 · ln(10)/20 = 0.7370 Np.
    """
    C_pn = C_pn if C_pn is not None else pval("C_pn_0V")
    L_tl = L_tl if L_tl is not None else SOLVER_INPUTS["L_tl_SW"]["nominal"]
    C_tl = C_tl if C_tl is not None else SOLVER_INPUTS["C_tl_SW"]["nominal"]
    R_tl_20GHz = R_tl_20GHz if R_tl_20GHz is not None else SOLVER_INPUTS["R_tl_SW_20GHz"]["nominal"]
    if R_pn_perlength is None:
        # Paper convention: R_pn = 0.7 Ω·cm. The per-length form is in Ω·m,
        # such that R_pn × C_pn has units of seconds. 0.7 Ω·cm = 7e-3 Ω·m.
        R_pn_perlength = pval("R_pn").to("ohm m")
    L_dev = L_dev or pval("device_length")

    target_aL = 6.4 * math.log(10) / 20.0   # 0.7370 Np
    Ldev_m = L_dev.to("m").magnitude

    # Bisection over f from 1 to 60 GHz
    def aL_at(f_GHz):
        f = Q(f_GHz, "GHz")
        res = propagation_constant(f, L_tl, C_tl, C_pn, R_pn_perlength, R_tl_20GHz=R_tl_20GHz)
        return res["alpha_Np_per_m"].to("1/m").magnitude * Ldev_m

    lo, hi = 1.0, 60.0
    if aL_at(lo) > target_aL or aL_at(hi) < target_aL:
        return Q(float("nan"), "GHz")
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if aL_at(mid) < target_aL:
            lo = mid
        else:
            hi = mid
    return Q(0.5 * (lo + hi), "GHz")


def output_nRF_simulated(L_tl_SW=None, C_tl_SW=None):
    """E1.7 + E12: n_RF at low frequency, slow-wave + pn loaded."""
    L_tl = L_tl_SW or SOLVER_INPUTS["L_tl_SW"]["nominal"]
    C_tl = C_tl_SW or SOLVER_INPUTS["C_tl_SW"]["nominal"]
    C_pn = pval("C_pn_0V")
    C_total = (C_tl + C_pn).to("F/m").magnitude
    L_si = L_tl.to("H/m").magnitude
    v_phase = 1.0 / math.sqrt(L_si * C_total)
    return C0.to("m/s").magnitude / v_phase


def output_SlowWave_L_advantage(L_tl_SW=None):
    """Closed-form CPS L_tl_ref from conformal mapping (Wen 1969)."""
    L_tl_SW = L_tl_SW or SOLVER_INPUTS["L_tl_SW"]["nominal"]
    # CPS geometry: g=s=50 µm, d=5 µm. CPS char inductance per length (Wen 1969):
    # L_CPS = (μ_0/4) · K(k')/K(k),  k = d / (d + 2g),  k' = √(1−k²)
    d_CPS = pval("CPS_d").to("m").magnitude
    g_CPS = pval("CPS_g").to("m").magnitude
    k = d_CPS / (d_CPS + 2.0 * g_CPS)
    kp = math.sqrt(1.0 - k * k)
    Kk = float(ellipk(k * k))
    Kkp = float(ellipk(kp * kp))
    mu0 = 4 * math.pi * 1e-7
    L_CPS = (mu0 / 4.0) * (Kkp / Kk)                            # H/m
    return (L_tl_SW.to("H/m").magnitude / L_CPS)


def output_SlowWave_C_excess(C_tl_SW=None):
    """Closed-form CPS C_tl_ref from conformal mapping (Wen 1969) in air."""
    C_tl_SW = C_tl_SW or SOLVER_INPUTS["C_tl_SW"]["nominal"]
    d = pval("CPS_d").to("m").magnitude
    g = pval("CPS_g").to("m").magnitude
    k = d / (d + 2.0 * g)
    kp = math.sqrt(1.0 - k * k)
    Kk = float(ellipk(k * k))
    Kkp = float(ellipk(kp * kp))
    # On a high-εr substrate (Si, εr=11.7), CPS C is approximately:
    # C ≈ 2 ε_eff K(k)/K(k'), with ε_eff = (1+εr)/2
    eps_r = pval("permittivity_Si").to("dimensionless").magnitude
    eps_eff = (1.0 + eps_r) / 2.0
    C_CPS = 2.0 * eps_eff * EPS0.to("F/m").magnitude * (Kk / Kkp)
    return (C_tl_SW.to("F/m").magnitude / C_CPS)


# E5 / E6 / E7 / E8 — Vπ via Soref-Bennett + depletion width
def soref_bennett_dn(dNe_cm3, dNh_cm3):
    """Δn at 1550 nm. Inputs in cm^-3."""
    dn = -8.8e-22 * dNe_cm3 - 8.5e-18 * (max(dNh_cm3, 0.0) ** 0.8)
    return dn


def Vbi_volt(Na_cm3, Nd_cm3, ni_cm3):
    kT = (KB * T_ROOM).to("eV").magnitude       # 0.02585 eV at 300 K
    return kT * math.log((Na_cm3 * Nd_cm3) / (ni_cm3 ** 2))


def depletion_width(V_appl_volt, Na_cm3, Nd_cm3, eps_si_rel, Vbi):
    # SI form: convert N to /m^3
    Na = Na_cm3 * 1e6
    Nd = Nd_cm3 * 1e6
    eps = eps_si_rel * EPS0.to("F/m").magnitude
    q = QE.to("C").magnitude
    dV = max(Vbi - V_appl_volt, 1e-6)
    W = math.sqrt(2.0 * eps * dV / q * (Na + Nd) / (Na * Nd))
    return W   # in meters


def output_Vpi_smallsignal(V_bias_V=-0.5, Gamma=None):
    """Small-signal Vπ at V_bias (volts, sign convention: -0.5 means -0.5 V applied)."""
    Gamma = Gamma if Gamma is not None else SOLVER_INPUTS["Gamma_overlap"]["nominal"].magnitude
    Na = pval("N_a").to("1/cm**3").magnitude
    Nd = pval("N_d").to("1/cm**3").magnitude
    ni = pval("intrinsic_carrier").to("1/cm**3").magnitude
    eps_rel = pval("permittivity_Si").to("dimensionless").magnitude
    L_active_m = pval("active_length").to("m").magnitude
    lam = pval("wavelength").to("m").magnitude
    Vbi = Vbi_volt(Na, Nd, ni)

    dV = 0.01
    W_plus = depletion_width(V_bias_V + dV, Na, Nd, eps_rel, Vbi)
    W_minus = depletion_width(V_bias_V - dV, Na, Nd, eps_rel, Vbi)
    dW_dV = (W_plus - W_minus) / (2 * dV)     # m / V

    # Carriers removed per unit lateral length per V is dN = (Na or Nd) × dW/dV
    # Per-arm Δn,si ≈ Γ × (Δn from Soref-Bennett applied to ΔN_e and ΔN_h
    # representative of the depletion-width change at V)
    # Single-arm phase sensitivity: ∂φ/∂V = (2π/λ) · L · Γ · ∂Δn/∂V
    # Approximate the carriers removed as roughly equal Na on p-side and Nd on n-side
    dNe = Nd * dW_dV * (1.0 / (W_plus + W_minus + 1e-30)) * 1e-6   # /cm^3 per V
    dNh = Na * dW_dV * (1.0 / (W_plus + W_minus + 1e-30)) * 1e-6
    dn_dV = (soref_bennett_dn(dNe + 0.01, dNh + 0.01) - soref_bennett_dn(0.0, 0.0)) / 0.01

    # Vπ = λ / (2 · Γ · |dn/dV| · L)  (factor 2 from two arms in push-pull)
    Vpi = abs(lam / (2.0 * Gamma * abs(dn_dV) * L_active_m))
    return Q(Vpi, "V")


# ===================================================================
# Reporter — print all computable outputs side-by-side with paper values
# ===================================================================
@dataclass
class ReproResult:
    output_id: str
    paper_value: object
    paper_unit: str
    code_value: object
    tolerance: float
    verdict_paper: str       # PASS / CONDITIONAL / FAIL from Step 6
    independence: str        # INDEPENDENT or CONSISTENCY

    @property
    def residual(self):
        if self.code_value is None or self.paper_value is None:
            return None
        pv = self.paper_value.to(self.paper_unit).magnitude if hasattr(self.paper_value, "to") else self.paper_value
        cv = self.code_value.to(self.paper_unit).magnitude if hasattr(self.code_value, "to") else self.code_value
        return cv - pv

    @property
    def verdict(self):
        r = self.residual
        if r is None:
            return "n/a"
        return "PASS" if abs(r) <= self.tolerance else "FAIL"


def main():
    print(f"=== Ding 2014 — no-solver reproduction ===\n")
    print(f"Parameters loaded from: parameters.csv ({sum(1 for _ in PARAMS)} entries)")
    print(f"Solver inputs (nominal): "
          f"L_tl_SW={SOLVER_INPUTS['L_tl_SW']['nominal']}, "
          f"C_tl_SW={SOLVER_INPUTS['C_tl_SW']['nominal']}, "
          f"R_tl_SW@20GHz={SOLVER_INPUTS['R_tl_SW_20GHz']['nominal']}, "
          f"Γ={SOLVER_INPUTS['Gamma_overlap']['nominal']}\n")

    results = []

    z0 = output_Z0_lowf()
    results.append(ReproResult(
        output_id="Z0_slowwave_loaded_lowf",
        paper_value=pval("Z0_slowwave_loaded_lowf"),
        paper_unit="ohm",
        code_value=z0,
        tolerance=PARAMS["Z0_slowwave_loaded_lowf"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="CONSISTENCY",
    ))

    n_rf = output_nRF_simulated()
    results.append(ReproResult(
        output_id="n_eff_RF_sim_SW_loaded",
        paper_value=pval("n_eff_RF_sim_SW_loaded").magnitude,
        paper_unit="dimensionless",
        code_value=n_rf,
        tolerance=PARAMS["n_eff_RF_sim_SW_loaded"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="CONSISTENCY",
    ))

    rf_bw = output_sim_RF_BW_0V()
    results.append(ReproResult(
        output_id="Sim_RF_6p4dB_BW_0V",
        paper_value=pval("Sim_RF_6p4dB_BW_0V"),
        paper_unit="GHz",
        code_value=rf_bw,
        tolerance=PARAMS["Sim_RF_6p4dB_BW_0V"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="CONSISTENCY",
    ))

    kL = output_SlowWave_L_advantage()
    results.append(ReproResult(
        output_id="SlowWave_L_advantage",
        paper_value=pval("SlowWave_L_advantage").magnitude,
        paper_unit="dimensionless",
        code_value=kL,
        tolerance=PARAMS["SlowWave_L_advantage"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="INDEPENDENT (CPS closed-form vs slow-wave Fig-2 solver-input)",
    ))

    kC = output_SlowWave_C_excess()
    results.append(ReproResult(
        output_id="SlowWave_C_excess",
        paper_value=pval("SlowWave_C_excess").magnitude,
        paper_unit="dimensionless",
        code_value=kC,
        tolerance=PARAMS["SlowWave_C_excess"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="INDEPENDENT (CPS closed-form vs slow-wave Fig-2 solver-input)",
    ))

    Vpi_ss = output_Vpi_smallsignal(V_bias_V=-0.5)
    results.append(ReproResult(
        output_id="Vpi_smallsignal",
        paper_value=pval("Vpi_smallsignal"),
        paper_unit="V",
        code_value=Vpi_ss,
        tolerance=PARAMS["Vpi_smallsignal"]["tolerance"],
        verdict_paper="CONDITIONAL",
        independence="CONSISTENCY (Γ is the solver-input)",
    ))

    # ----------- IL consistency check -----------
    IL_sum = (pval("IL_routing") + pval("IL_Yjunctions") + pval("IL_active") + pval("IL_Gtie"))
    results.append(ReproResult(
        output_id="IL_total",
        paper_value=pval("IL_total"),
        paper_unit="dB",
        code_value=IL_sum,
        tolerance=PARAMS["IL_total"]["tolerance"],
        verdict_paper="PASS",
        independence="CONSISTENCY (sum of 4 paper-stated parts)",
    ))

    # ----- print results table -----
    print(f"{'output_id':40s}  {'code':>10s}  {'paper':>10s}  {'tol':>8s}  {'Δ':>10s}  verdict  independence")
    print("-" * 130)
    for r in results:
        cv = r.code_value
        pv = r.paper_value
        cv_str = f"{cv.to(r.paper_unit).magnitude:10.4g}" if hasattr(cv, "to") else f"{cv:10.4g}"
        pv_str = f"{pv.to(r.paper_unit).magnitude:10.4g}" if hasattr(pv, "to") else f"{pv:10.4g}"
        print(f"{r.output_id:40s}  {cv_str}  {pv_str}  {r.tolerance:8.3g}  "
              f"{r.residual:+10.4g}  {r.verdict:7s} {r.independence}")
    print()
    return results


if __name__ == "__main__":
    main()
