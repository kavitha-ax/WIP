"""Single source of truth for the Vermeulen 2010 a-Si-overlay grating coupler.

Reference
---------
D. Vermeulen, S. Selvaraja, P. Verheyen, G. Lepage, W. Bogaerts, P. Absil,
D. Van Thourhout, G. Roelkens, "High-efficiency fiber-to-chip grating couplers
realized using an advanced CMOS-compatible Silicon-On-Insulator platform,"
Opt. Express 18(17), 18278 (2010). DOI 10.1364/OE.18.018278.

Every number below is paper-given (Sec. 3 / 4 unless noted) or an
explicitly-marked derived / assumed / calibration quantity. Nothing here is
fitted to the twin's own outputs. The engine (``gc_fdtd.py``), the figure
generators, the notebook, and the spec tables all import this module so the
geometry stays numerically consistent everywhere.

The device (paper Fig. 2(d) — overlay + waveguide etch)
-------------------------------------------------------
A *uniform* 1-D Si grating coupler on the standard 220-nm SOI platform with a
160-nm amorphous-Si overlay:

    220 nm c-Si waveguide  on  2 um buried oxide  on  c-Si substrate,
    + 160 nm a-Si overlay deposited over the whole wafer,
    a "deep etch" through the a-Si reaching 70 nm into the c-Si defines the slits.

    -> in a TOOTH (unetched): full 220 nm c-Si + 160 nm a-Si  = 380 nm stack
    -> in a TRENCH (etched) : 220 - 70 = 150 nm c-Si only (a-Si fully removed)

Index-matching fluid (assumed n ~ 1.46; the paper gives no index) fills the gap
to the fiber; a single-mode fiber is tilted 13 deg from the surface normal, TE.

Method (the twin's, faithful to the paper's 2-D approach)
---------------------------------------------------------
A 2-D FDTD simulation in (x, z), y invariant. The slab TE0 mode is injected by a
ModeSource (output-coupling configuration); the upward near field is overlapped
analytically with a tilted Gaussian fiber mode (Snyder & Love overlap integral).
The 2-D reduction is justified because the coupler width (15 um) is much larger
than its height (~0.4 um) and the wavelength (cf. Taillaert et al. [2]); a small
applied lateral mode-overlap correction XI ~ 0.97 (a ~0.13 dB effect) accounts
for the residual finite-width vs infinite-y mismatch. XI is a modeling
approximation, NOT a paper-reported value.

NOTE: the paper does not state which numerical method or tool it used (it reports
"around 80% coupling efficiency according to simulations", Sec. 2, ref. [9]); the
FDTD + Snyder-Love overlap here is the twin's own faithful 2-D model, not a
transcription of the paper's solver.

Axis convention
---------------
x = propagation (slab waveguide -> grating -> lateral free space)
y = invariant (collapsed in 2-D; size 0)
z = vertical; z = 0 at the BOX/slab interface (top of BOX). c-Si fills z in
    [0, +0.220] um; the a-Si overlay teeth occupy [0.220, 0.380] um.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

# Optional: pandas only for the pretty spec tables in the notebook.
try:  # pragma: no cover - convenience import
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


# ============================================================================
# Material indices (paper Sec. 3 / 4)
# ============================================================================
# The engine uses tidy3d's *dispersive* library variants for c-Si and SiO2
# (valid across 1.45-1.62 um); these scalar values are the ~1530 nm references
# quoted in tables and used by the non-dispersive fallback branch.
# The paper names the materials (crystalline Si, a-Si overlay, SiO2 BOX,
# index-matching fluid) but gives NO refractive-index values for any of them
# except none (not even the fluid). These are standard telecom / library values:
N_CSI = 3.476       # c-Si @1530 nm ref; engine uses dispersive Palik (NOT paper-given)
N_ASI = 3.48        # a-Si overlay, constant n (PECVD a-Si:H telecom; NOT paper-given;
                    # tidy3d has no dispersive a-Si variant valid in our band)
N_SIO2 = 1.444      # SiO2 BOX @1530 nm ref; engine uses dispersive Palik (NOT paper-given)
N_FLUID = 1.46      # ASSUMED index-matching fluid index (~silica); the paper applies
                    # "index matching fluid" (Sec. 4) but states no index value.
                    # Low-sensitivity knob: 1.46 -> 1.40 shifts lambda_c only ~+3 nm
                    # (cross_validation/ case F).
N_CLAD = N_FLUID    # cladding index the out-coupled beam radiates into

# ============================================================================
# Layer stack (paper Sec. 3, Fig. 2(d))
# ============================================================================
T_SI = 0.220        # c-Si device-layer thickness, um (paper Sec. 3)
T_BOX = 2.0         # buried-oxide thickness, um (paper Sec. 3)
T_OVERLAY = 0.160   # a-Si overlay thickness, um (paper Sec. 3)
T_ETCH_NOMINAL = 0.070    # deep etch into the c-Si, um (paper Sec. 3, nominal)
T_ETCH_CALIBRATED = 0.100  # calibrated etch depth, um (THIS WORK — see below)

# ============================================================================
# Grating + source (paper Sec. 4, best operating point)
# ============================================================================
PERIOD = 0.690      # grating period Lambda at the best design point, um
DUTY_CYCLE = 0.35   # duty cycle = UNETCHED Si-tooth fraction (paper Sec. 4/5)
N_PERIODS = 22      # number of periods (covers the ~10 um fiber footprint @690 nm)

LAMBDA0 = 1.530     # measured central wavelength of the best design, um (paper Sec. 4)
THETA_DEG = 13.0    # fiber tilt from surface normal, deg (paper Sec. 4)
POL = "TE"          # polarization (paper Sec. 4: gratings are TE-only)
MFD = 10.4          # ASSUMED fiber mode-field diameter, um (standard SMF-28 @1550 nm);
                    # the paper says "single-mode fiber" with no numeric MFD.
W_GRATING = 15.0    # optimal waveguide / grating width, um (paper Sec. 2)
TARGET_NEFF = 2.83  # ModeSource target n_eff for the 220 nm c-Si access-slab TE0 mode
                    # (solver hint only; the mode solver refines it)

# Applied lateral (out-of-plane width) mode-overlap correction. The 2-D model
# assumes infinite width; the device is 15 um wide. XI ~ 0.97 (~0.13 dB) is a
# small MODELING correction, not a paper value; the bare 2-D efficiency (~79 %,
# -1.03 dB) already matches the paper's own ~80 % simulation (Sec. 2).
XI = 0.97

# ============================================================================
# Fig. 4 sweep grid (paper Fig. 4(a) / (b))
# ============================================================================
SWEEP_PERIODS_NM = [650, 660, 670, 680, 690]
# Lower edge 0.25 matches the paper's Fig. 4(b) x-axis and brings the twin's
# (flat) duty-cycle optimum, which sits near DC=0.30, inside the sampled range.
SWEEP_DUTY_CYCLES = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55]

# ============================================================================
# Paper-reported KPIs (the validation targets; abstract + Sec. 4)
# ============================================================================
PAPER_CE_DB = -1.6        # peak coupling efficiency, dB (abstract / Sec. 4)
PAPER_BW_1DB_NM = 44.0    # 1-dB bandwidth, nm (Sec. 4)
PAPER_BW_3DB_NM = 80.0    # 3-dB bandwidth, nm (abstract / Sec. 4)
PAPER_LAMBDA_C_NM = 1530.0  # central wavelength of the best design, nm (Sec. 4)
PAPER_OPTIMAL_DC = 0.35   # optimal duty cycle (Sec. 4/5)


# ============================================================================
# Geometry container (frozen; the engine builds straight from this)
# ============================================================================
@dataclass(frozen=True)
class GCParams:
    """All geometric + source parameters for one Vermeulen-2010 GC simulation.

    Defaults are the paper's best operating point at the *nominal* 70-nm etch.
    Override fields to sweep (period / duty_cycle) or to apply the calibrated
    etch depth (``t_etch_csi=0.100``)."""

    # layer stack
    t_si_slab: float = T_SI
    t_box: float = T_BOX
    t_overlay: float = T_OVERLAY
    t_etch_csi: float = T_ETCH_NOMINAL
    # grating
    period: float = PERIOD
    duty_cycle: float = DUTY_CYCLE
    n_periods: int = N_PERIODS
    # source / fiber
    lambda0: float = LAMBDA0
    bandwidth: float = 0.250        # spectral sweep width, um (1.405-1.655)
    theta_deg: float = THETA_DEG
    mfd: float = MFD
    pol: str = POL
    n_fluid: float = N_FLUID
    # numerics
    min_steps_per_wvl: int = 25
    run_time: float = 6e-12
    n_freqs: int = 121

    # --- derived geometry --------------------------------------------------
    @property
    def t_si_trench(self) -> float:
        """c-Si remaining in an etched trench (um) = t_si_slab - t_etch_csi."""
        return self.t_si_slab - self.t_etch_csi

    @property
    def t_tooth_total(self) -> float:
        """Full unetched tooth stack (um) = c-Si + a-Si overlay."""
        return self.t_si_slab + self.t_overlay

    @property
    def grating_length(self) -> float:
        return self.n_periods * self.period

    @property
    def waist_radius(self) -> float:
        return self.mfd / 2.0

    def to_dict(self) -> dict:
        return asdict(self)


# ============================================================================
# Analytic helpers (reproduced symbolically; NOT fitted)
# ============================================================================
def bragg_lambda_c(period_um: float, n_eff: float,
                   theta_deg: float = THETA_DEG, n_clad: float = N_CLAD) -> float:
    """First-order out-coupling phase-matching central wavelength (um).

    The paper (Sec. 2) writes the Bragg condition as

        beta - K = k_z,  beta = (2pi/lambda) n_eff,  K = 2pi/Lambda,
        k_z = (2pi/lambda) sin(theta)            <-- paper's literal form (no n_clad)

    The physically complete projected wavevector of the beam in a superstrate of
    index n_clad is n_clad*(2pi/lambda)*sin(theta) — the form used by the FDTD
    fiber overlap (n_clad = 1.46 here). With it,

        lambda_c = Lambda * (n_eff - n_clad sin(theta)).

    Set n_clad=1.0 to recover the paper's literal expression. This helper is only
    a sanity check (printed in __main__); no committed result depends on it.
    """
    return period_um * (n_eff - n_clad * math.sin(math.radians(theta_deg)))


def implied_neff(period_um: float, lambda_c_um: float,
                 theta_deg: float = THETA_DEG, n_clad: float = N_CLAD) -> float:
    """Invert the phase-matching relation: grating effective index from
    (period, central wavelength, fiber angle)."""
    return lambda_c_um / period_um + n_clad * math.sin(math.radians(theta_deg))


# ============================================================================
# Spec-table builders (pandas DataFrames for the notebook)
# ============================================================================
def _rows_to_df(rows: list[tuple]):
    cols = ["Quantity", "Symbol", "Value", "Unit", "Source / note"]
    if pd is None:
        return rows
    return pd.DataFrame(rows, columns=cols)


def shared_constants_table():
    """Material / layer-stack / operating-point constants (source-to-code)."""
    rows = [
        ("c-Si index (ref @1530 nm)", "n_cSi", f"{N_CSI:.3f}", "-",
         "standard c-Si (dispersive Palik in engine); paper names c-Si, no index given"),
        ("a-Si overlay index", "n_aSi", f"{N_ASI:.2f}", "-",
         "PECVD a-Si:H telecom value; paper names a-Si overlay, no index given"),
        ("Buried-oxide index (ref)", "n_SiO2", f"{N_SIO2:.3f}", "-",
         "standard SiO2 (dispersive Palik in engine); paper names BOX, no index given"),
        ("Index-matching fluid", "n_fluid", f"{N_FLUID:.2f}", "-",
         "ASSUMED (~silica); paper applies index-matching fluid (Sec. 4), no index given"),
        ("c-Si device-layer thickness", "h", f"{T_SI*1e3:.0f}", "nm", "paper Sec. 3"),
        ("Buried-oxide thickness", "t_BOX", f"{T_BOX:.1f}", "um", "paper Sec. 3"),
        ("a-Si overlay thickness", "o", f"{T_OVERLAY*1e3:.0f}", "nm", "paper Sec. 3"),
        ("c-Si etch depth (nominal)", "e", f"{T_ETCH_NOMINAL*1e3:.0f}", "nm",
         "paper Sec. 3 (deep etch into the c-Si)"),
        ("c-Si etch depth (calibrated)", "e*", f"{T_ETCH_CALIBRATED*1e3:.0f}", "nm",
         "THIS WORK — calibration knob for the lambda_c offset; swept as the "
         "'etch100' grid in results/sweep_results.json (notebook calibration section)"),
        ("Trench c-Si remaining", "h-e", f"{(T_SI-T_ETCH_NOMINAL)*1e3:.0f}", "nm",
         "derived (etched region: a-Si removed, 150 nm c-Si left)"),
        ("Tooth stack height", "h+o", f"{(T_SI+T_OVERLAY)*1e3:.0f}", "nm",
         "derived (unetched: 220 nm c-Si + 160 nm a-Si)"),
        ("Grating period (best)", "Lambda", f"{PERIOD*1e3:.0f}", "nm", "paper Sec. 4"),
        ("Duty cycle (Si tooth frac.)", "DC", f"{DUTY_CYCLE*100:.0f}", "%",
         "paper Sec. 4/5 (unetched Si part)"),
        ("Number of periods", "N", f"{N_PERIODS}", "-",
         "covers the ~10 um fiber footprint @690 nm"),
        ("Fiber tilt", "theta", f"{THETA_DEG:.0f}", "deg", "paper Sec. 4"),
        ("Polarization", "-", POL, "-", "paper Sec. 4"),
        ("Fiber mode-field diameter", "MFD", f"{MFD:.1f}", "um",
         "ASSUMED standard SMF-28 (paper: 'single-mode fiber', no MFD given)"),
        ("Grating width", "w", f"{W_GRATING:.0f}", "um", "paper Sec. 2 (optimal width)"),
        ("Lateral mode-overlap correction", "xi", f"{XI:.2f}", "-",
         "applied finite-width modeling correction (~0.13 dB); not paper-given"),
    ]
    return _rows_to_df(rows)


def paper_targets_table():
    """The paper-reported KPIs that the twin is validated against."""
    rows = [
        ("Peak coupling efficiency", "CE", f"{PAPER_CE_DB:.1f}", "dB",
         "abstract / Sec. 4 (best design)"),
        ("1-dB bandwidth", "BW_1dB", f"{PAPER_BW_1DB_NM:.0f}", "nm", "Sec. 4"),
        ("3-dB bandwidth", "BW_3dB", f"{PAPER_BW_3DB_NM:.0f}", "nm", "abstract / Sec. 4"),
        ("Central wavelength", "lambda_c", f"{PAPER_LAMBDA_C_NM:.0f}", "nm", "Sec. 4"),
        ("Optimal duty cycle", "DC_opt", f"{PAPER_OPTIMAL_DC*100:.0f}", "%", "Sec. 4/5"),
    ]
    return _rows_to_df(rows)


if __name__ == "__main__":
    p = GCParams()
    print("Vermeulen 2010 GC — best design @ nominal etch")
    print(f"  trench c-Si  = {p.t_si_trench*1e3:.0f} nm   tooth stack = {p.t_tooth_total*1e3:.0f} nm")
    print(f"  Lambda={p.period*1e3:.0f} nm  DC={p.duty_cycle*100:.0f}%  N={p.n_periods}"
          f"  L={p.grating_length:.2f} um")
    neff = implied_neff(PERIOD, LAMBDA0)
    print(f"  implied n_eff (from lambda_c=1530, theta=13) = {neff:.3f}")
    print(f"  -> Bragg lambda_c check = {bragg_lambda_c(PERIOD, neff)*1e3:.1f} nm")
