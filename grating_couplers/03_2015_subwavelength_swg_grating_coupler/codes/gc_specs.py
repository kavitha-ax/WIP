"""Single source of truth for the Benedikovic 2015 SWG grating-coupler geometry.

Reference
---------
D. Benedikovic, P. Cheben, J. H. Schmid, D.-X. Xu, B. Lamontagne, S. Wang,
J. Lapointe, R. Halir, A. Ortega-Monux, S. Janz, M. Dado, "Subwavelength index
engineered surface grating coupler with sub-decibel efficiency for 220-nm
silicon-on-insulator waveguides," Opt. Express 23(17), 22628-22635 (2015).
DOI 10.1364/OE.23.022628.

Every number below is paper-given (Sec. 2 unless noted) or an explicitly-marked
derived/consistency quantity. Nothing here is fitted to data. The notebooks
import this module for their geometry construction and spec tables, so all five
design stages stay numerically consistent with each other.

Design-stage decomposition (paper Sec. 2)
-----------------------------------------
Stage 0  SWG cross-section synthesis   -> n_SWG from a lateral slab-mode solve
Stage 1  uniform, theta=10 deg, no mirror   (Lambda_z=718 nm) -> -5.3 dB
Stage 2  uniform, theta=27 deg, no mirror   (Lambda_z=810 nm) -> -2.6 dB
Stage 3  apodized, theta=27 deg, no mirror  (10 apodized + 15 uniform) -> -1.92 dB
Stage 4  apodized, theta=27 deg, + 10-nm Al backside mirror -> -0.67 dB

Axis convention used throughout the twin
----------------------------------------
x = propagation (longitudinal; the diffraction grating runs along x)
y = lateral     (the SWG sub-pattern / air holes run along y, sub-pitch Lambda_SWG)
z = vertical    (z=0 at the Si/BOX interface; Si fills z in [0, +0.220] um)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# Optional: pandas is used only for the pretty spec tables in the notebooks.
try:  # pragma: no cover - convenience import
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None

# ============================================================================
# Shared, stage-independent constants (paper Sec. 2)
# ============================================================================
N_SI = 3.476        # c-Si refractive index (paper Sec. 2, explicit)
N_SIO2 = 1.444      # buried-oxide refractive index (paper Sec. 2, explicit)
N_AIR = 1.0         # superstrate = air (paper Sec. 2)
N_CLAD = N_AIR      # cladding index seen by the out-coupled beam

T_SI = 0.220        # Si device-layer thickness, um (paper Sec. 2)
T_BOX = 3.000       # buried-oxide thickness, um (paper Sec. 2; fixed foundry stack)
T_AL = 0.010        # backside Al mirror thickness, um (paper Sec. 3, stage 4 only)

LAMBDA0 = 1.550     # design/operating wavelength, um (paper Sec. 2)
LAMBDA_MIN = 1.500  # design/characterization span lower edge, um (Figs 2-3)
LAMBDA_MAX = 1.600  # design/characterization span upper edge, um (Figs 2-3)
POL = "TE"          # transverse-electric (paper Sec. 2)
MFD = 10.4          # fiber mode-field diameter at 1.55 um, um (paper Sec. 2)
MIN_FEATURE = 0.100  # DUV-lithography minimum feature size, um (paper Sec. 2)

# Subwavelength sub-pitch (lateral) -- CONSTANT everywhere, never apodized.
LAMBDA_SWG = 0.450  # SWG sub-pitch along y, um (paper Sec. 2 + Fig. 1)

# Longitudinal duty cycle, constant for all stages. NOTE: the paper uses two
# different "duty cycle" conventions. The LATERAL "SWG duty cycle" is the gap
# fraction G/Lambda_SWG (paper text). But the LONGITUDINAL DC_z is the
# conventional Si-tooth (fill) fraction -- settled by FDTD: only DC_z = Si-tooth
# = 0.55 reproduces the paper's 10deg radiation angle at Lambda_z=718 nm (stage 1
# gives 10.5deg). Therefore:
#     Si-tooth length = DC_z * Lambda_z ;  SWG-trench length = (1 - DC_z) * Lambda_z.
DC_Z = 0.55         # Si-tooth (longitudinal fill) fraction (paper Sec. 2; FDTD-validated)

# Uniform-reference SWG air-gap (hole) width along y, and resulting n_SWG.
G_UNIFORM = 0.171   # air-gap width, um (paper Sec. 2) -> n_SWG = 2.40
N_SWG_UNIFORM = 2.40  # effective trench index for the uniform reference (paper Sec. 2)

# Apodization endpoints (paper Sec. 2, third design step):
#   hole width G chirps linearly 104 -> 194 nm over periods 1..10, which makes
#   n_SWG decrease ~linearly 2.80 -> 2.20 over the same range.
G_APOD_START = 0.104   # period-1 hole width, um
G_APOD_END = 0.194     # period-10 hole width, um
N_SWG_APOD_START = 2.80  # period-1 trench index
N_SWG_APOD_END = 2.20    # period-10 trench index

# Apodized longitudinal pitch chirp (paper Sec. 2): keeps theta=27 deg constant
# along the grating despite the varying tooth index.
LAMBDA_Z_APOD_START = 0.751  # period-1 diffraction period, um
LAMBDA_Z_APOD_END = 0.847    # period-10 diffraction period, um

N_APODIZED = 10     # number of apodized periods (paper Sec. 2)
N_UNIFORM_TAIL = 15  # number of uniform tail periods (paper Sec. 2)
N_PERIODS_TOTAL = N_APODIZED + N_UNIFORM_TAIL  # = 25 (paper Sec. 2)


# ============================================================================
# Stage parameter container
# ============================================================================
@dataclass
class StageParams:
    """Per-stage longitudinal layout, expanded to explicit per-period arrays.

    The arrays (length ``n_periods``) let apodized and uniform stages share a
    single geometry code path:
        period_lengths[i]  longitudinal pitch Lambda_z of period i (um)
        nswg_trench[i]      homogenized effective index of period i's trench
        hole_widths_G[i]    lateral air-gap width G of period i (um)
    """

    key: str
    label: str
    theta_deg: float
    apodized: bool
    add_mirror: bool
    n_periods: int
    period_lengths: np.ndarray
    nswg_trench: np.ndarray
    hole_widths_G: np.ndarray
    eta_db_paper: float          # paper-reported overall coupling efficiency (dB)
    eta_pct_paper: float         # paper-reported overall coupling efficiency (%)
    p_up_paper: float | None     # paper-reported upward power fraction (%) or None
    p_down_paper: float | None   # paper-reported downward power fraction (%) or None
    overlap_paper: float | None  # paper-reported fiber-mode overlap (%) or None
    notes: str = ""

    # --- derived geometry --------------------------------------------------
    @property
    def tooth_lengths(self) -> np.ndarray:
        """Si-tooth length per period (um). DC_z = Si-tooth (fill) fraction
        (FDTD-validated by the 10deg radiation angle)."""
        return DC_Z * self.period_lengths

    @property
    def trench_lengths(self) -> np.ndarray:
        """Homogenized SWG-trench length per period (um) = the (1 - DC_z) fraction."""
        return (1.0 - DC_Z) * self.period_lengths

    @property
    def pillar_widths_y(self) -> np.ndarray:
        """Si-pillar width along y in the explicit microstructure (um)."""
        return LAMBDA_SWG - self.hole_widths_G

    @property
    def si_fill_fraction(self) -> np.ndarray:
        """Lateral Si fill fraction f = 1 - G/Lambda_SWG per period."""
        return 1.0 - self.hole_widths_G / LAMBDA_SWG

    @property
    def grating_length(self) -> float:
        """Total longitudinal extent of the grating (um)."""
        return float(np.sum(self.period_lengths))

    @property
    def x_period_starts(self) -> np.ndarray:
        """x-coordinate of the start of each period (um), grating begins at x=0."""
        return np.concatenate([[0.0], np.cumsum(self.period_lengths)[:-1]])

    # --- aliases so the endpoint-generated geometry builders consume these
    #     dataclasses directly (single source of truth) -------------------
    @property
    def NP(self) -> int:
        return self.n_periods

    @property
    def has_mirror(self) -> bool:
        return self.add_mirror

    @property
    def hole_width_G(self) -> np.ndarray:
        return self.hole_widths_G


# ============================================================================
# Stage constructors
# ============================================================================
def _uniform_stage(
    key: str,
    label: str,
    theta_deg: float,
    lambda_z: float,
    *,
    add_mirror: bool,
    n_periods: int,
    eta_db: float,
    eta_pct: float,
    p_up: float,
    p_down: float | None,
    overlap: float | None,
    notes: str = "",
) -> StageParams:
    plen = np.full(n_periods, lambda_z)
    nswg = np.full(n_periods, N_SWG_UNIFORM)
    gwid = np.full(n_periods, G_UNIFORM)
    return StageParams(
        key=key, label=label, theta_deg=theta_deg, apodized=False,
        add_mirror=add_mirror, n_periods=n_periods,
        period_lengths=plen, nswg_trench=nswg, hole_widths_G=gwid,
        eta_db_paper=eta_db, eta_pct_paper=eta_pct,
        p_up_paper=p_up, p_down_paper=p_down, overlap_paper=overlap, notes=notes,
    )


def _apodized_stage(key: str, label: str, *, add_mirror: bool,
                    eta_db: float, eta_pct: float, p_up: float,
                    overlap: float | None, notes: str = "") -> StageParams:
    # Periods 1..10: linear chirp of Lambda_z, n_SWG, and G.
    idx = np.arange(N_APODIZED)
    t = idx / (N_APODIZED - 1)  # 0..1
    lz_apod = LAMBDA_Z_APOD_START + t * (LAMBDA_Z_APOD_END - LAMBDA_Z_APOD_START)
    nswg_apod = N_SWG_APOD_START + t * (N_SWG_APOD_END - N_SWG_APOD_START)
    g_apod = G_APOD_START + t * (G_APOD_END - G_APOD_START)
    # Periods 11..25: uniform tail inherits the uniform-27deg reference.
    lz_tail = np.full(N_UNIFORM_TAIL, 0.810)
    nswg_tail = np.full(N_UNIFORM_TAIL, N_SWG_UNIFORM)
    g_tail = np.full(N_UNIFORM_TAIL, G_UNIFORM)
    return StageParams(
        key=key, label=label, theta_deg=27.0, apodized=True,
        add_mirror=add_mirror, n_periods=N_PERIODS_TOTAL,
        period_lengths=np.concatenate([lz_apod, lz_tail]),
        nswg_trench=np.concatenate([nswg_apod, nswg_tail]),
        hole_widths_G=np.concatenate([g_apod, g_tail]),
        eta_db_paper=eta_db, eta_pct_paper=eta_pct,
        p_up_paper=p_up, p_down_paper=None, overlap_paper=overlap, notes=notes,
    )


# The five stages. Stage 0 (SWG synthesis) reuses the uniform-27 deg geometry
# for its lateral cross-section but is presented as the n_SWG-synthesis study.
STAGES: dict[str, StageParams] = {
    "uniform_10deg": _uniform_stage(
        "uniform_10deg", "Uniform reference, theta = 10 deg (no mirror)",
        10.0, 0.718, add_mirror=False, n_periods=25,
        eta_db=-5.3, eta_pct=29.5, p_up=39.0, p_down=51.0, overlap=74.0,
        notes="Initial non-apodized baseline; out-of-phase BOX-substrate interference.",
    ),
    "uniform_27deg": _uniform_stage(
        "uniform_27deg", "Uniform, angle-optimised theta = 27 deg (no mirror)",
        27.0, 0.810, add_mirror=False, n_periods=25,
        eta_db=-2.6, eta_pct=55.0, p_up=69.0, p_down=27.0, overlap=None,
        notes="Angle chosen for constructive BOX-substrate interference at t_BOX=3 um.",
    ),
    "apodized_no_mirror": _apodized_stage(
        "apodized_no_mirror", "Apodized, theta = 27 deg (no mirror)",
        add_mirror=False, eta_db=-1.92, eta_pct=64.3, p_up=None, overlap=93.0,
        notes="10 apodized + 15 uniform periods; n_SWG 2.80->2.20 over periods 1-10. "
              "Paper reports the -1.92 dB CE and 93% fiber overlap; P_up not separately given.",
    ),
    "apodized_mirror": _apodized_stage(
        "apodized_mirror", "Apodized + 10-nm Al backside mirror, theta = 27 deg",
        add_mirror=True, eta_db=-0.67, eta_pct=85.7, p_up=94.0, overlap=None,
        notes="Flagship FDTD result -0.67 dB (85.7%) at 1550 nm; back-reflection ~6%. "
              "Measured peak -0.69 dB (85.3%) at 1535 nm, 3-dB BW 60 nm.",
    ),
}
# Stage 0 is a *view* onto the SWG synthesis, not a distinct longitudinal layout.
STAGE0_KEY = "uniform_27deg"  # cross-section geometry to visualise for n_SWG synthesis


# ============================================================================
# Derived physics / consistency checks (NOT fitted; reproduced symbolically)
# ============================================================================
def emt_te_zeroth_order(f: float) -> float:
    """Zeroth-order Rytov EMT index for E parallel to the layers (TE).

    n^2 = f n_Si^2 + (1-f) n_air^2.  Over-estimates n_SWG here (gives ~2.81 at
    f=0.62, vs the operational 2.40 and the vertically-confined slab mode ~2.18)
    because Lambda_SWG/lambda ~ 1/3 is near-wavelength, not deep subwavelength.
    Shown only as the upper bracket of the synthesis spread (see stage 0).
    """
    return math.sqrt(f * N_SI**2 + (1.0 - f) * N_AIR**2)


def emt_tm_zeroth_order(f: float) -> float:
    """Zeroth-order Rytov EMT index for E perpendicular to the layers (TM)."""
    return 1.0 / math.sqrt(f / N_SI**2 + (1.0 - f) / N_AIR**2)


def nswg_from_G_linear(G: float) -> float:
    """Paper's linear apodization map: n_SWG vs lateral hole width G.

    Calibrated to the apodization endpoints (G=104 nm -> 2.80, G=194 nm -> 2.20).
    Note this gives ~2.35 at the uniform G=171 nm, vs the paper's separately
    stated 2.40 -- the endpoints and the uniform point are not exactly collinear
    (the paper rounds). Use the stage-specific n_SWG values for the geometry;
    this map is for visualising the monotone G->n_SWG trend.
    """
    return N_SWG_APOD_START + (N_SWG_APOD_END - N_SWG_APOD_START) * (
        (G - G_APOD_START) / (G_APOD_END - G_APOD_START)
    )


def implied_neff(lambda_z: float, theta_deg: float, lam: float = LAMBDA0) -> float:
    """Back out the effective grating index from the phase-matching relation.

        n_c sin(theta) = n_eff - lambda / Lambda_z      (first-order out-coupling)
    => n_eff = n_c sin(theta) + lambda / Lambda_z.
    """
    return N_CLAD * math.sin(math.radians(theta_deg)) + lam / lambda_z


def radiation_angle_deg(lambda_z: float, n_eff: float, lam: float = LAMBDA0) -> float:
    """Forward phase-matching: theta from (Lambda_z, n_eff)."""
    s = (n_eff - lam / lambda_z) / N_CLAD
    s = max(-1.0, min(1.0, s))
    return math.degrees(math.asin(s))


def bragg_bounds(n_eff: float, lam: float = LAMBDA0) -> dict[str, float]:
    """Subwavelength (anti-diffraction) bounds on the SWG sub-pitch.

    back-reflection bound : Lambda_SWG < lambda / (2 n_eff)
    cladding-side  bound  : Lambda_SWG < lambda / (n_eff + n_c)
    """
    return {
        "back_reflection_bound_um": lam / (2.0 * n_eff),
        "cladding_side_bound_um": lam / (n_eff + N_CLAD),
    }


# ============================================================================
# Spec-table builders (return pandas DataFrames for display in marimo)
# ============================================================================
def _rows_to_df(rows: list[tuple]):
    cols = ["Quantity", "Symbol", "Value", "Unit", "Source / note"]
    if pd is None:
        return rows  # caller can still iterate
    return pd.DataFrame(rows, columns=cols)


def shared_constants_table():
    """Stage-independent material / stack / operating-point constants."""
    rows = [
        ("Silicon index", "n_Si", f"{N_SI:.3f}", "-", "paper Sec. 2"),
        ("Buried-oxide index", "n_SiO2", f"{N_SIO2:.3f}", "-", "paper Sec. 2"),
        ("Superstrate index", "n_air", f"{N_AIR:.3f}", "-", "paper Sec. 2 (air)"),
        ("Si device-layer thickness", "t_Si", f"{T_SI*1e3:.0f}", "nm", "paper Sec. 2"),
        ("Buried-oxide thickness", "t_BOX", f"{T_BOX:.3f}", "um", "paper Sec. 2 (fixed)"),
        ("SWG sub-pitch (lateral)", "Lambda_SWG", f"{LAMBDA_SWG*1e3:.0f}", "nm", "paper Sec. 2"),
        ("Longitudinal duty cycle (Si-tooth frac.)", "DC_z", f"{DC_Z*100:.0f}", "%",
         "paper Sec. 2 (Si fill; FDTD-validated by 10deg angle)"),
        ("Design wavelength", "lambda0", f"{LAMBDA0*1e3:.0f}", "nm", "paper Sec. 2"),
        ("Polarization", "-", POL, "-", "paper Sec. 2"),
        ("Fiber mode-field diameter", "MFD", f"{MFD:.1f}", "um", "paper Sec. 2 @1550 nm"),
        ("Min. feature size (DUV)", "-", f">{MIN_FEATURE*1e3:.0f}", "nm", "paper Sec. 2"),
    ]
    return _rows_to_df(rows)


def stage_spec_table(stage: StageParams):
    """Geometry + index + characteristic-number table for one design stage."""
    g = stage
    n_eff_imp = implied_neff(float(np.mean(g.period_lengths)), g.theta_deg)
    # Use the representative (uniform-tail / uniform) trench index for the bounds.
    n_ref = float(np.max(g.nswg_trench))  # worst case for the bounds
    bounds = bragg_bounds(n_ref)
    f_unique = np.unique(np.round(g.si_fill_fraction, 3))
    nswg_unique = np.unique(np.round(g.nswg_trench, 3))
    g_unique = np.unique(np.round(g.hole_widths_G * 1e3, 1))
    lz_unique = np.unique(np.round(g.period_lengths * 1e3, 1))

    def _rng(arr, fmt):
        if arr.size == 1:
            return fmt.format(arr[0])
        return f"{fmt.format(arr.min())} .. {fmt.format(arr.max())}".replace("  ", " ")

    rows = [
        # --- longitudinal grating ---
        ("Coupling angle", "theta", f"{g.theta_deg:.0f}", "deg", "paper Sec. 2"),
        ("Number of periods", "NP", f"{g.n_periods}", "-", "paper Sec. 2"),
        ("Longitudinal pitch", "Lambda_z", _rng(lz_unique, "{:.0f}"), "nm",
         "uniform" if not g.apodized else "chirped 751->847 nm (periods 1-10)"),
        ("Si-tooth length", "DC_z*Lambda_z", _rng(g.tooth_lengths * 1e3, "{:.0f}"),
         "nm", "derived (DC_z=55% = Si-tooth fill fraction)"),
        ("SWG-trench length", "(1-DC_z)*Lambda_z",
         _rng(g.trench_lengths * 1e3, "{:.0f}"), "nm", "derived (45%)"),
        ("Grating length", "L", f"{g.grating_length:.2f}", "um", "derived (sum of pitches)"),
        # --- SWG sub-structure (lateral) ---
        ("SWG sub-pitch", "Lambda_SWG", f"{LAMBDA_SWG*1e3:.0f}", "nm", "paper Sec. 2 (constant)"),
        ("Air-hole width", "G", _rng(g_unique, "{:.0f}"), "nm",
         "uniform" if not g.apodized else "chirped 104->194 nm (periods 1-10)"),
        ("Si-pillar width (y)", "Lambda_SWG-G",
         _rng(g.pillar_widths_y * 1e3, "{:.0f}"), "nm", "derived"),
        ("Lateral Si fill fraction", "f=1-G/Lambda_SWG", _rng(f_unique, "{:.3f}"),
         "-", "derived"),
        # --- effective indices ---
        ("Homogenized trench index", "n_SWG", _rng(nswg_unique, "{:.2f}"), "-",
         "paper Sec. 2 (lateral slab-mode synthesis)"),
        ("EMT(0) TE index @ f", "n_TE,EMT", f"{emt_te_zeroth_order(float(f_unique.max() if f_unique.size else 0.62)):.2f}",
         "-", "Rytov 0th order (over-estimates; context only)"),
        ("Implied effective index", "n_eff", f"{n_eff_imp:.3f}", "-",
         "from phase-matching n_c sin(theta)=n_eff-lambda/Lambda_z"),
        # --- subwavelength bounds ---
        ("Back-reflection Bragg bound", "lambda/(2 n_eff)",
         f"{bounds['back_reflection_bound_um']*1e3:.0f}", "nm",
         f"Lambda_SWG=450 nm {'EXCEEDS' if LAMBDA_SWG > bounds['back_reflection_bound_um'] else 'below'}"),
        ("Cladding-side bound", "lambda/(n_eff+n_c)",
         f"{bounds['cladding_side_bound_um']*1e3:.0f}", "nm",
         f"Lambda_SWG=450 nm {'EXCEEDS' if LAMBDA_SWG > bounds['cladding_side_bound_um'] else 'below'} (n_eff={n_ref:.2f})"),
        # --- substrate / mirror ---
        ("Backside mirror", "-", "10-nm Al" if g.add_mirror else "none (plain SOI)",
         "-", "paper Sec. 2/3" + (" (stage 4)" if g.add_mirror else "")),
        # --- paper-reported KPIs (results, not geometry inputs) ---
        ("[result] Upward power", "P_up",
         "n/a" if g.p_up_paper is None else f"{g.p_up_paper:.0f}", "%", "paper-reported"),
        ("[result] Downward power", "P_down",
         "n/a" if g.p_down_paper is None else f"{g.p_down_paper:.0f}", "%", "paper-reported"),
        ("[result] Fiber-mode overlap", "-",
         "n/a" if g.overlap_paper is None else f"{g.overlap_paper:.0f}", "%", "paper-reported"),
        ("[result] Coupling efficiency", "eta",
         f"{g.eta_db_paper:.2f} ({g.eta_pct_paper:.1f}%)", "dB", "paper-reported @1550 nm"),
    ]
    return _rows_to_df(rows)


def swg_synthesis_table():
    """Stage-0 SWG effective-index synthesis characteristic numbers."""
    f_uni = 1.0 - G_UNIFORM / LAMBDA_SWG
    f_lo = 1.0 - G_APOD_END / LAMBDA_SWG    # widest hole -> lowest fill
    f_hi = 1.0 - G_APOD_START / LAMBDA_SWG  # narrowest hole -> highest fill
    b = bragg_bounds(N_SWG_UNIFORM)
    rows = [
        ("SWG sub-pitch", "Lambda_SWG", f"{LAMBDA_SWG*1e3:.0f}", "nm", "paper Sec. 2 (constant)"),
        ("Uniform hole width", "G", f"{G_UNIFORM*1e3:.0f}", "nm", "paper Sec. 2"),
        ("Uniform Si pillar width", "Lambda_SWG-G", f"{(LAMBDA_SWG-G_UNIFORM)*1e3:.0f}", "nm", "derived"),
        ("Uniform Si fill fraction", "f", f"{f_uni:.2f}", "-", "derived"),
        ("Uniform n_SWG", "n_SWG", f"{N_SWG_UNIFORM:.2f}", "-", "paper Sec. 2 (slab-mode)"),
        ("Apodization hole-width range", "G", f"{G_APOD_START*1e3:.0f} .. {G_APOD_END*1e3:.0f}", "nm", "paper Sec. 2"),
        ("Apodization fill range", "f", f"{f_lo:.2f} .. {f_hi:.2f}", "-", "derived"),
        ("Apodization n_SWG range", "n_SWG", f"{N_SWG_APOD_END:.2f} .. {N_SWG_APOD_START:.2f}", "-", "paper Sec. 2 (slab-mode)"),
        ("EMT(0) TE @ f=0.62", "n_TE,EMT", f"{emt_te_zeroth_order(f_uni):.2f}", "-", "Rytov 0th order (over-estimates 2.40)"),
        ("EMT(0) TM @ f=0.62", "n_TM,EMT", f"{emt_tm_zeroth_order(f_uni):.2f}", "-", "Rytov 0th order (context)"),
        ("Back-reflection Bragg bound", "lambda/(2 n_eff)", f"{b['back_reflection_bound_um']*1e3:.0f}", "nm",
         "Lambda_SWG=450 nm EXCEEDS this"),
        ("Cladding-side bound", "lambda/(n_eff+n_c)", f"{b['cladding_side_bound_um']*1e3:.0f}", "nm",
         "Lambda_SWG=450 nm just below (n_eff=2.40)"),
    ]
    return _rows_to_df(rows)


def apodization_table(stage: StageParams):
    """Per-period geometry tuple for the apodized region (and tail)."""
    g = stage
    rows = []
    for i in range(g.n_periods):
        region = "apodized" if (g.apodized and i < N_APODIZED) else "uniform"
        rows.append((
            i + 1, region,
            round(g.period_lengths[i] * 1e3, 1),
            round(g.hole_widths_G[i] * 1e3, 1),
            round(g.pillar_widths_y[i] * 1e3, 1),
            round(g.nswg_trench[i], 3),
            round(g.si_fill_fraction[i], 3),
        ))
    cols = ["period", "region", "Lambda_z [nm]", "G [nm]",
            "pillar_y [nm]", "n_SWG", "f"]
    if pd is None:
        return rows
    return pd.DataFrame(rows, columns=cols)


if __name__ == "__main__":
    # Quick self-check when run directly.
    for k, s in STAGES.items():
        print(f"\n=== {k}: {s.label} ===")
        print(f"  NP={s.n_periods}  L={s.grating_length:.2f} um  "
              f"theta={s.theta_deg} deg  mirror={s.add_mirror}")
        print(f"  Lambda_z: {np.round(np.unique(s.period_lengths)*1e3,1)} nm")
        print(f"  n_SWG:    {np.round(np.unique(s.nswg_trench),3)}")
        print(f"  G:        {np.round(np.unique(s.hole_widths_G)*1e3,1)} nm")
        print(f"  implied n_eff (mean Lambda_z) = "
              f"{implied_neff(float(np.mean(s.period_lengths)), s.theta_deg):.3f}")
    print("\nEMT(0) TE @ f=0.62:", round(emt_te_zeroth_order(0.62), 3))
    print("Bragg bounds @ n_eff=2.40:", {k: round(v*1e3, 1)
                                          for k, v in bragg_bounds(2.40).items()}, "nm")
