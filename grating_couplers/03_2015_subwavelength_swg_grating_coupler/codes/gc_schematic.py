"""Annotated matplotlib schematics of the Benedikovic 2015 SWG GC geometry.

These are deliberately lightweight, dependency-free (matplotlib + numpy + the
gc_specs module) drawings whose only job is to make the geometry and its
dimensions *unambiguous* for visual verification. They complement the tidy3d
``sim.plot`` / ``sim.plot_eps`` renderings (which show the actual simulated
permittivity) by adding explicit symbolic labels.

Three views, mirroring the paper's decoupled decomposition:
  fig_longitudinal      -- x-z plane: the HOMOGENIZED longitudinal grating
                            (Si teeth + scalar-n_SWG trenches), full stack.
  fig_swg_cross_section -- y-z plane: the LATERAL SWG slab whose TE mode gives
                            n_SWG (one sub-period: Si pillar + air hole).
  fig_explicit_top      -- x-y plane: the EXPLICIT microstructure top view
                            (Si teeth + Si pillars/air holes), tiled in y.

All lengths are in micrometres; the axes convention is x=propagation,
y=lateral (SWG sub-pitch), z=vertical with z=0 at the Si/BOX interface.
"""

from __future__ import annotations

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import cm
from matplotlib.colors import Normalize

import gc_specs as S

# Consistent material palette across all schematics.
C_SI = "#1f3b73"        # crystalline silicon (teeth, pillars, substrate)
C_SI_SUB = "#16294f"    # handle-wafer Si (slightly darker)
C_BOX = "#bcd4e6"       # buried oxide (SiO2)
C_AIR = "#fbfbfb"       # air / superstrate
C_AL = "#9a9a9a"        # aluminium mirror
_SWG_CMAP = cm.get_cmap("YlGn")  # homogenized trench coloured by n_SWG
_SWG_NORM = Normalize(vmin=2.10, vmax=2.90)


def _swg_color(nswg: float) -> tuple:
    """Map a homogenized trench index to a green shade (darker = higher n)."""
    return _SWG_CMAP(_SWG_NORM(nswg))


def _legend(ax, handles):
    ax.legend(handles=handles, loc="upper right", fontsize=7,
              framealpha=0.9, ncol=2)


# ----------------------------------------------------------------------------
# View 1: longitudinal homogenized grating (x-z)
# ----------------------------------------------------------------------------
def fig_longitudinal(stage: S.StageParams, n_zoom: int = 4):
    """DEPRECATED (old axis convention). Superseded by ``fig_fig1a_sideview``
    (faithful Fig. 1(a), paper convention). Kept for reference; not used by the
    notebooks.

    Full-stack schematic of the homogenized longitudinal grating.

    Top panel: whole grating, device layer only, trenches coloured by n_SWG
    (shows the apodization chirp). Bottom panel: full vertical stack over the
    first ``n_zoom`` periods with dimension annotations.
    """
    g = stage
    x0 = g.x_period_starts
    L = g.grating_length

    fig, (axo, axz) = plt.subplots(
        2, 1, figsize=(12, 6.2), gridspec_kw={"height_ratios": [1.0, 1.5]}
    )

    # ---- Top: device-layer overview over the full grating ------------------
    axo.set_facecolor(C_AIR)
    # access waveguide
    axo.add_patch(mpatches.Rectangle((-2.0, 0), 2.0, S.T_SI, facecolor=C_SI))
    for i in range(g.n_periods):
        tooth_len = g.tooth_lengths[i]
        trench_len = g.trench_lengths[i]
        # period = [SWG trench | Si tooth] with the trench FIRST (matches gc_specs
        # / gc_fdtd / fig_fig1a_sideview): homogenized SWG trench, coloured by n_SWG
        axo.add_patch(mpatches.Rectangle(
            (x0[i], 0), trench_len, S.T_SI,
            facecolor=_swg_color(g.nswg_trench[i]), edgecolor="none"))
        # Si tooth
        axo.add_patch(mpatches.Rectangle((x0[i] + trench_len, 0), tooth_len, S.T_SI, facecolor=C_SI))
    axo.set_xlim(-2.2, L + 0.5)
    axo.set_ylim(-0.15, 0.55)
    axo.set_title(f"{g.label}\nLongitudinal device layer (homogenized SWG trenches "
                  f"coloured by n_SWG) — full grating, NP={g.n_periods}", fontsize=9)
    axo.set_xlabel("x  (µm, propagation)")
    axo.set_ylabel("z (µm)")
    # n_SWG colourbar
    sm = cm.ScalarMappable(norm=_SWG_NORM, cmap=_SWG_CMAP)
    sm.set_array([])
    cb = fig.colorbar(sm, ax=axo, fraction=0.025, pad=0.01)
    cb.set_label("n_SWG", fontsize=8)

    # ---- Bottom: full vertical stack, first n_zoom periods -----------------
    n_zoom = min(n_zoom, g.n_periods)
    xz_end = float(x0[n_zoom - 1] + g.period_lengths[n_zoom - 1])
    z_top = S.T_SI + 0.6           # air above
    z_box_bot = -S.T_BOX
    if g.add_mirror:
        z_al_bot = z_box_bot - S.T_AL
        z_bot = z_al_bot - 0.4
    else:
        z_bot = z_box_bot - 0.6

    axz.set_facecolor(C_AIR)
    span = (-2.2, xz_end + 0.3)
    # substrate / mirror
    if g.add_mirror:
        axz.add_patch(mpatches.Rectangle((span[0], z_al_bot), span[1]-span[0], S.T_AL,
                                         facecolor=C_AL, label="Al mirror (10 nm)"))
        # air below the membrane (left as background C_AIR)
    else:
        axz.add_patch(mpatches.Rectangle((span[0], z_bot), span[1]-span[0],
                                         z_box_bot - z_bot, facecolor=C_SI_SUB,
                                         label="Si handle wafer"))
    # BOX
    axz.add_patch(mpatches.Rectangle((span[0], z_box_bot), span[1]-span[0], S.T_BOX,
                                     facecolor=C_BOX, label="BOX (SiO₂, 3 µm)"))
    # access waveguide
    axz.add_patch(mpatches.Rectangle((-2.0, 0), 2.0, S.T_SI, facecolor=C_SI))
    # device layer teeth + trenches
    for i in range(n_zoom):
        # SWG trench first, then Si tooth (matches the simulated geometry)
        axz.add_patch(mpatches.Rectangle((x0[i], 0), g.trench_lengths[i], S.T_SI,
                                         facecolor=_swg_color(g.nswg_trench[i])))
        axz.add_patch(mpatches.Rectangle((x0[i] + g.trench_lengths[i], 0),
                                         g.tooth_lengths[i], S.T_SI, facecolor=C_SI))
    # dimension annotations on period 1
    yb = S.T_SI + 0.18
    axz.annotate("", xy=(x0[0], yb), xytext=(x0[0] + g.period_lengths[0], yb),
                 arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    axz.text(x0[0] + g.period_lengths[0] / 2, yb + 0.04,
             f"Λ_z = {g.period_lengths[0]*1e3:.0f} nm", ha="center", fontsize=8)
    # Si-tooth segment (the DC_z fill fraction) sits AFTER the trench
    axz.annotate("", xy=(x0[0] + g.trench_lengths[0], -0.12),
                 xytext=(x0[0] + g.period_lengths[0], -0.12),
                 arrowprops=dict(arrowstyle="<->", color="w", lw=0.8))
    axz.text(x0[0] + g.trench_lengths[0] + g.tooth_lengths[0] / 2, -0.10,
             f"Si tooth\nDC_z={S.DC_Z*100:.0f}%", ha="center", va="bottom",
             fontsize=7, color="w")
    axz.text(x0[0] + g.trench_lengths[0] / 2, S.T_SI / 2,
             "SWG\n(n_SWG)", ha="center", va="center", fontsize=6.5)
    # tilted-fiber arrow indicating radiation angle
    xc = xz_end * 0.6
    th = np.radians(g.theta_deg)
    axz.annotate("", xy=(xc + 0.9 * np.sin(th), z_top - 0.05),
                 xytext=(xc, S.T_SI + 0.02),
                 arrowprops=dict(arrowstyle="-|>", color="crimson", lw=1.6))
    axz.text(xc + 0.5, z_top - 0.15, f"θ = {g.theta_deg:.0f}°",
             color="crimson", fontsize=8)

    axz.set_xlim(*span)
    axz.set_ylim(z_bot, z_top)
    axz.set_xlabel("x  (µm, propagation)")
    axz.set_ylabel("z  (µm, vertical)")
    axz.set_title(f"Full vertical stack (first {n_zoom} periods) — "
                  f"{'membrane + Al mirror' if g.add_mirror else 'plain SOI substrate'}",
                  fontsize=9)
    handles = [
        mpatches.Patch(facecolor=C_SI, label="Si (n=3.476)"),
        mpatches.Patch(facecolor=_swg_color(2.4), label="SWG trench (homogenized)"),
        mpatches.Patch(facecolor=C_BOX, label="BOX SiO₂ (n=1.444)"),
        mpatches.Patch(facecolor=C_AL if g.add_mirror else C_SI_SUB,
                       label="Al mirror" if g.add_mirror else "Si handle wafer"),
    ]
    _legend(axz, handles)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------
# View 2: lateral SWG cross-section (y-z) — the n_SWG synthesis structure
# ----------------------------------------------------------------------------
def fig_swg_cross_section(stage: S.StageParams, period_index: int = 0, n_y: int = 3):
    """y-z schematic of the SWG slab (one+ sub-periods) used to synthesize n_SWG."""
    g = stage
    G = g.hole_widths_G[period_index]
    pillar = S.LAMBDA_SWG - G
    nswg = g.nswg_trench[period_index]

    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.set_facecolor(C_AIR)
    y_extent = n_y * S.LAMBDA_SWG
    z_box_bot = -1.2  # show part of the BOX (not full 3 µm for clarity)

    # BOX and substrate beneath the slab
    ax.add_patch(mpatches.Rectangle((-0.1, z_box_bot), y_extent + 0.2,
                                    -z_box_bot, facecolor=C_BOX, label="BOX (SiO₂)"))
    # 220 nm Si slab perforated by air holes, period Lambda_SWG, Si pillar centered
    for k in range(n_y):
        yc = (k + 0.5) * S.LAMBDA_SWG
        ax.add_patch(mpatches.Rectangle((yc - pillar / 2, 0), pillar, S.T_SI,
                                        facecolor=C_SI))
        # (air hole between pillars is just the background)
    # annotations on the first sub-period
    ax.annotate("", xy=(0.0, S.T_SI + 0.10), xytext=(S.LAMBDA_SWG, S.T_SI + 0.10),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.9))
    ax.text(S.LAMBDA_SWG / 2, S.T_SI + 0.14, f"Λ_SWG = {S.LAMBDA_SWG*1e3:.0f} nm",
            ha="center", fontsize=9)
    y_hole0_c = 1.0 * S.LAMBDA_SWG  # boundary between pillar k=0 and k=1 hole region
    # mark a hole (air gap) width G straddling a pillar boundary
    hole_c = S.LAMBDA_SWG  # hole centered at sub-period boundary
    ax.annotate("", xy=(hole_c - G / 2, -0.18), xytext=(hole_c + G / 2, -0.18),
                arrowprops=dict(arrowstyle="<->", color="crimson", lw=0.9))
    ax.text(hole_c, -0.30, f"G = {G*1e3:.0f} nm (air)", ha="center",
            color="crimson", fontsize=8)
    ax.text(0.5 * S.LAMBDA_SWG, S.T_SI / 2,
            f"Si pillar\n{pillar*1e3:.0f} nm", ha="center", va="center",
            fontsize=7, color="w")

    ax.set_xlim(-0.1, y_extent + 0.1)
    ax.set_ylim(z_box_bot, S.T_SI + 0.45)
    ax.set_xlabel("x  (µm, lateral / SWG sub-pitch direction)")
    ax.set_ylabel("y  (µm, vertical)")
    ax.set_title(
        f"{g.label}\nLateral SWG cross-section (x-y plane), period {period_index+1}: "
        f"G={G*1e3:.0f} nm, f={1-G/S.LAMBDA_SWG:.2f} → n_SWG≈{nswg:.2f} "
        f"(fundamental TE slab mode)", fontsize=9)
    handles = [
        mpatches.Patch(facecolor=C_SI, label="Si slab (220 nm)"),
        mpatches.Patch(facecolor=C_AIR, edgecolor="0.6", label="air hole"),
        mpatches.Patch(facecolor=C_BOX, label="BOX SiO₂"),
    ]
    _legend(ax, handles)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------
# View 3: explicit microstructure top view (x-y)
# ----------------------------------------------------------------------------
def fig_explicit_top(stage: S.StageParams, n_y: int = 5, n_zoom: int = 6):
    """DEPRECATED (old axis convention). Superseded by ``fig_fig1b_topview``
    (faithful Fig. 1(b) with input taper, paper convention). Kept for reference;
    not used by the notebooks.

    Top view of the explicit Si/air microstructure.

    Teeth are solid Si across the full lateral cell; trenches hold a Si pillar
    (width Λ_SWG−G) per sub-period with air holes (width G) between them.
    """
    g = stage
    x0 = g.x_period_starts
    n_zoom = min(n_zoom, g.n_periods)
    y_extent = n_y * S.LAMBDA_SWG
    x_end = float(x0[n_zoom - 1] + g.period_lengths[n_zoom - 1])

    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.set_facecolor(C_AIR)
    # access waveguide (full y, solid Si)
    ax.add_patch(mpatches.Rectangle((-1.5, 0), 1.5, y_extent, facecolor=C_SI))
    for i in range(n_zoom):
        tooth_len = g.tooth_lengths[i]
        trench_len = g.trench_lengths[i]
        pillar = g.pillar_widths_y[i]
        # period = [SWG trench | Si tooth] with the trench FIRST (matches the
        # simulated geometry). SWG trench: Si pillars (one per sub-period), air
        # holes between.
        for k in range(n_y):
            yc = (k + 0.5) * S.LAMBDA_SWG
            ax.add_patch(mpatches.Rectangle(
                (x0[i], yc - pillar / 2), trench_len, pillar, facecolor=C_SI))
        # Si tooth: full-y Si bar
        ax.add_patch(mpatches.Rectangle((x0[i] + trench_len, 0), tooth_len, y_extent, facecolor=C_SI))
    # sub-period guide lines
    for k in range(n_y + 1):
        ax.axhline(k * S.LAMBDA_SWG, color="0.7", lw=0.4)
    # annotations
    ax.annotate("", xy=(x0[0], y_extent + 0.12),
                xytext=(x0[0] + g.period_lengths[0], y_extent + 0.12),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    ax.text(x0[0] + g.period_lengths[0] / 2, y_extent + 0.16,
            f"Λ_z={g.period_lengths[0]*1e3:.0f} nm", ha="center", fontsize=8)
    ax.annotate("", xy=(x_end + 0.10, 0), xytext=(x_end + 0.10, S.LAMBDA_SWG),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    ax.text(x_end + 0.16, S.LAMBDA_SWG / 2, f"Λ_SWG\n{S.LAMBDA_SWG*1e3:.0f} nm",
            va="center", fontsize=8)

    ax.set_xlim(-1.6, x_end + 0.7)
    ax.set_ylim(-0.05, y_extent + 0.35)
    ax.set_aspect("equal")
    ax.set_xlabel("x  (µm, propagation)")
    ax.set_ylabel("y  (µm, lateral)")
    ax.set_title(f"{g.label}\nExplicit microstructure top view (z = t_Si/2), "
                 f"first {n_zoom} periods × {n_y} SWG sub-periods", fontsize=9)
    handles = [
        mpatches.Patch(facecolor=C_SI, label="Si (teeth + pillars)"),
        mpatches.Patch(facecolor=C_AIR, edgecolor="0.6", label="air (etched holes)"),
    ]
    _legend(ax, handles)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------
# View 4: apodization chirp (per-period parameters)
# ----------------------------------------------------------------------------
def fig_apodization_chirp(stage: S.StageParams):
    """Plot Λ_z, n_SWG, G and Si-fill vs period index, highlighting periods 1-10."""
    g = stage
    p = np.arange(1, g.n_periods + 1)
    fig, ax = plt.subplots(3, 1, figsize=(9, 6.5), sharex=True)

    ax[0].plot(p, g.period_lengths * 1e3, "o-", color="#1f77b4")
    ax[0].set_ylabel("Λ_z  [nm]")
    ax[0].set_title(f"{g.label}\nPer-period geometry "
                    f"({'apodized periods 1–10 shaded' if g.apodized else 'uniform'})",
                    fontsize=9)

    ax[1].plot(p, g.nswg_trench, "s-", color="#2ca02c")
    ax[1].set_ylabel("n_SWG")

    ax[2].plot(p, g.hole_widths_G * 1e3, "^-", color="#d62728", label="G (hole)")
    ax[2].plot(p, g.pillar_widths_y * 1e3, "v--", color="#9467bd",
               label="Λ_SWG − G (pillar)")
    ax[2].set_ylabel("lateral [nm]")
    ax[2].set_xlabel("grating period index")
    ax[2].legend(fontsize=8, loc="center right")

    if g.apodized:
        for a in ax:
            a.axvspan(0.5, S.N_APODIZED + 0.5, color="0.9", zorder=0)
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    return fig


# ============================================================================
# FAITHFUL Fig. 1 reproductions (paper axis convention + colours)
#
# Paper convention (see Fig. 1 axis indicators):
#   z = propagation (longitudinal, grating runs along z)
#   x = lateral     (the W = 15 µm width; SWG sub-pattern / holes along x)
#   y = vertical    (growth; 220-nm Si thickness, BOX, mirror)
#
# Colours matched to the paper: Si = orange, BOX / oxide / etched air-holes =
# magenta, homogenized SWG block (side view only) = green.
#
# NOTE on the decoupled method: the tidy3d *simulation* builders in gc_geometry
# model the device as lateral-invariant (longitudinal model) or a single SWG
# sub-period (cross-section) — i.e. cross-sections of the wide grating. The input
# strip + triangular taper + finite 15-µm width shown here are part of the *full
# fabricated device* (Fig. 1) but are NOT part of the 2-D diffraction simulation
# (the taper is an adiabatic lateral mode-size converter, treated separately).
# ============================================================================
PC_SI = "#F2911B"      # silicon (orange), matches paper
PC_OXIDE = "#A41E9E"   # BOX / exposed oxide / etched air-holes (magenta)
PC_SWG = "#5AA84F"     # homogenized SWG block (green, side view)
PC_AL = "#4d4d4d"      # Al mirror (paper draws it green; grey here to avoid
                       # clashing with the SWG green)

# Paper-given lateral dimensions (Fig. 1(b))
W_DEVICE = 15.0        # grating width, µm (paper Sec. 2 / Fig. 1(b))
W_INPUT_WG = 0.450     # input single-mode Si waveguide width, µm (Fig. 1(b))
# The taper length is not given by the paper; drawn schematically.
TAPER_LEN = 6.0        # µm (schematic only — not a paper value)
INPUT_WG_LEN = 2.0     # µm (schematic)


def fig_fig1b_topview(stage: S.StageParams, max_periods: int | None = None):
    """Faithful Fig. 1(b) top view: 450-nm input + triangular taper to W=15 µm +
    air-hole array (drawn to lateral scale, paper convention z–x)."""
    g = stage
    n_per = g.n_periods if max_periods is None else min(max_periods, g.n_periods)
    z0 = g.x_period_starts  # period start positions along z (propagation)
    L = float(np.sum(g.period_lengths[:n_per]))
    half_w = W_DEVICE / 2.0

    # Higher dpi: the ~33 sub-period rows are each only G≈0.1-0.2 µm tall, so a
    # low-res raster aliases them (some rows look thinner). More pixels reduces
    # the moiré; for UNIFORM stages every hole is geometrically identical.
    fig, ax = plt.subplots(figsize=(13, 5.2), dpi=140)
    # exposed oxide (BOX) everywhere there is no Si
    ax.set_facecolor(PC_OXIDE)
    z_start = -(INPUT_WG_LEN + TAPER_LEN)
    ax.add_patch(mpatches.Rectangle((z_start - 0.5, -half_w - 1.0),
                                    (L - z_start) + 2.0, W_DEVICE + 2.0,
                                    facecolor=PC_OXIDE, zorder=0))

    # input Si waveguide (orange)
    ax.add_patch(mpatches.Rectangle((z_start, -W_INPUT_WG / 2),
                                    INPUT_WG_LEN, W_INPUT_WG,
                                    facecolor=PC_SI, zorder=1))
    # triangular Si taper 450 nm -> 15 µm
    ax.add_patch(mpatches.Polygon(
        [(-TAPER_LEN, -W_INPUT_WG / 2), (-TAPER_LEN, W_INPUT_WG / 2),
         (0.0, half_w), (0.0, -half_w)],
        closed=True, facecolor=PC_SI, zorder=1))
    # grating Si slab (orange), 15 µm wide
    ax.add_patch(mpatches.Rectangle((0.0, -half_w), L, W_DEVICE,
                                    facecolor=PC_SI, zorder=1))

    # air holes (magenta), etched to BOX: lateral size G_i, z-extent = trench len
    n_rows = int(np.floor(W_DEVICE / S.LAMBDA_SWG))
    row_centers = (np.arange(n_rows) - (n_rows - 1) / 2.0) * S.LAMBDA_SWG
    for i in range(n_per):
        tooth = g.tooth_lengths[i]
        trench = g.trench_lengths[i]
        G = g.hole_widths_G[i]
        z_h = z0[i]  # period = [SWG trench | Si tooth]: SWG hole-column first
        for xc in row_centers:
            ax.add_patch(mpatches.Rectangle((z_h, xc - G / 2), trench, G,
                                            facecolor=PC_OXIDE, edgecolor="none",
                                            zorder=2))

    # annotations
    ax.annotate("", xy=(0.0, half_w + 0.6), xytext=(-TAPER_LEN, half_w + 0.6),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    ax.text(-TAPER_LEN / 2, half_w + 0.8, "taper (schematic length)",
            ha="center", fontsize=8)
    ax.annotate("", xy=(z_start + 0.05, -half_w - 0.6),
                xytext=(z_start + INPUT_WG_LEN, -half_w - 0.6),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    ax.text(z_start + INPUT_WG_LEN / 2, -half_w - 1.1,
            f"input WG\nW={W_INPUT_WG*1e3:.0f} nm", ha="center", fontsize=8)
    ax.annotate("", xy=(L + 0.4, -half_w), xytext=(L + 0.4, half_w),
                arrowprops=dict(arrowstyle="<->", color="k", lw=1.0))
    ax.text(L + 0.6, 0, "W = 15 µm", rotation=90, va="center", fontsize=9)
    # Λ_z on first period, Λ_SWG + G on first column
    ax.annotate("", xy=(z0[0], half_w - 0.4),
                xytext=(z0[0] + g.period_lengths[0], half_w - 0.4),
                arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    ax.text(z0[0] + g.period_lengths[0] / 2, half_w - 1.0,
            f"Λ_z={g.period_lengths[0]*1e3:.0f} nm", ha="center", fontsize=8)
    ax.annotate("", xy=(z0[0] + g.tooth_lengths[0] + g.trench_lengths[0] + 0.15,
                        row_centers[-1]),
                xytext=(z0[0] + g.tooth_lengths[0] + g.trench_lengths[0] + 0.15,
                        row_centers[-2]),
                arrowprops=dict(arrowstyle="<->", color="w", lw=0.8))
    ax.text(z0[0] + g.tooth_lengths[0] + g.trench_lengths[0] + 0.3,
            row_centers[-1] - S.LAMBDA_SWG / 2, "Λ_SWG", color="w", fontsize=7,
            va="center")

    ax.set_xlim(z_start - 0.7, L + 1.6)
    ax.set_ylim(-half_w - 1.6, half_w + 1.2)
    ax.set_aspect("equal")
    ax.set_xlabel("z — propagation (µm)")
    ax.set_ylabel("x — lateral / device width (µm)")
    ttl = f"{g.label}\nFig. 1(b) top view (to scale): "
    ttl += "Si (orange), etched air-holes / BOX (magenta)"
    if n_per < g.n_periods:
        ttl += f"  — first {n_per} of {g.n_periods} periods"
    ax.set_title(ttl, fontsize=9)
    handles = [
        mpatches.Patch(facecolor=PC_SI, label="Si (220 nm)"),
        mpatches.Patch(facecolor=PC_OXIDE, label="etched air-hole / exposed BOX"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=8, framealpha=0.95)
    fig.tight_layout()
    return fig


def fig_fig1a_sideview(stage: S.StageParams, n_zoom: int = 4, margin: float = 3.0):
    """Faithful Fig. 1(a) side view (paper convention z–y), drawn to be
    geometrically accurate for FDTD: the BOX and substrate are CONTINUOUS layers
    that extend past the grating (into where the PML would sit); air sits above
    the BOX only *after* the grating; the access Si waveguide precedes it. The
    full grating (all NP periods) is shown, with a zoom inset for the SWG|Si
    detail. For the mirror stage the membrane cavity (substrate removed + 10-nm
    Al on the BOX underside) sits under the grating, with Si handle on the sides.
    """
    g = stage
    z0 = g.x_period_starts
    L = g.grating_length
    z_acc = -margin          # access waveguide shown back to here
    z_air = L + margin       # air-above-BOX shown forward to here
    z_zoom_end = float(z0[min(n_zoom, g.n_periods) - 1]
                       + g.period_lengths[min(n_zoom, g.n_periods) - 1])

    y_top = S.T_SI + 1.1
    y_box_bot = -S.T_BOX
    y_bot = y_box_bot - 1.2

    fig, ax = plt.subplots(figsize=(14, 4.6))
    ax.set_facecolor("white")  # air superstrate

    def draw_stack(ax, with_labels):
        # substrate / membrane (continuous, extends across the whole view)
        if g.add_mirror:
            # Si handle where substrate remains (under access WG and past the
            # grating); membrane cavity under the grating with a thin Al mirror
            # on the BOX underside and air below.
            ax.add_patch(mpatches.Rectangle((z_acc, y_bot), -z_acc,
                                            y_box_bot - y_bot, facecolor=PC_SI))
            ax.add_patch(mpatches.Rectangle((L, y_bot), z_air - L,
                                            y_box_bot - y_bot, facecolor=PC_SI))
            al_vis = max(S.T_AL, 0.06)
            ax.add_patch(mpatches.Rectangle((0.0, y_box_bot - al_vis), L, al_vis,
                                            facecolor=PC_AL, label="Al mirror"))
        else:
            ax.add_patch(mpatches.Rectangle((z_acc, y_bot), z_air - z_acc,
                                            y_box_bot - y_bot, facecolor=PC_SI,
                                            label="Si handle wafer"))
        # BOX (continuous, full width)
        ax.add_patch(mpatches.Rectangle((z_acc, y_box_bot), z_air - z_acc, S.T_BOX,
                                        facecolor=PC_OXIDE))
        # access Si waveguide (z_acc .. 0); air above BOX after the grating (L ..)
        ax.add_patch(mpatches.Rectangle((z_acc, 0), -z_acc, S.T_SI, facecolor=PC_SI))
        # grating: per period [SWG trench (green) | Si tooth (orange)] (SWG first)
        for i in range(g.n_periods):
            ax.add_patch(mpatches.Rectangle((z0[i], 0), g.trench_lengths[i],
                                            S.T_SI, facecolor=PC_SWG))
            ax.add_patch(mpatches.Rectangle((z0[i] + g.trench_lengths[i], 0),
                                            g.tooth_lengths[i], S.T_SI,
                                            facecolor=PC_SI))

    draw_stack(ax, with_labels=True)

    # region labels
    ax.text(z_acc + 0.1, S.T_SI + 0.18, "air (superstrate)", fontsize=8)
    ax.text(z_acc + 0.1, S.T_SI / 2, "access\nSi WG", fontsize=7, va="center",
            color="w", ha="left")
    ax.text((L + z_air) / 2, S.T_SI + 0.18,
            "air above BOX\n(grating ends; BOX + substrate continue → PML)",
            fontsize=7.5, ha="center", color="0.25")
    ax.text(z_acc + 0.1, -S.T_BOX / 2, "BOX 3 µm", fontsize=8, va="center")
    if g.add_mirror:
        ax.text(L / 2, y_box_bot - 0.45,
                "10-nm Al mirror (not to scale) on BOX underside  •  "
                "membrane cavity (air) below", ha="center", fontsize=7, color="0.3")
        ax.text(L / 2, y_bot + 0.15, "membrane cavity (air)", ha="center",
                fontsize=7, color="0.4")

    # zoom inset: first n_zoom periods, to show the SWG|Si detail + Λ_z
    axin = ax.inset_axes([0.30, 0.62, 0.42, 0.34])
    axin.set_facecolor("white")
    draw_stack(axin, with_labels=False)
    axin.annotate("", xy=(z0[0], S.T_SI + 0.12),
                  xytext=(z0[0] + g.period_lengths[0], S.T_SI + 0.12),
                  arrowprops=dict(arrowstyle="<->", color="k", lw=0.8))
    axin.text(z0[0] + g.period_lengths[0] / 2, S.T_SI + 0.16,
              f"Λ_z={g.period_lengths[0]*1e3:.0f} nm", ha="center", fontsize=7)
    axin.text(z0[0] + g.trench_lengths[0] / 2, S.T_SI / 2, "SWG", ha="center",
              va="center", fontsize=6, color="w")
    axin.text(z0[0] + g.trench_lengths[0] + g.tooth_lengths[0] / 2, S.T_SI / 2,
              "Si", ha="center", va="center", fontsize=6, color="w")
    axin.set_xlim(-0.6, z_zoom_end + 0.2)
    axin.set_ylim(-0.45, S.T_SI + 0.32)
    axin.set_xticks([]); axin.set_yticks([])
    axin.set_title(f"zoom: first {n_zoom} periods", fontsize=7)
    ax.indicate_inset_zoom(axin, edgecolor="0.4")

    ax.set_xlim(z_acc, z_air)
    ax.set_ylim(y_bot - 0.2, y_top)
    ax.set_xlabel("z — propagation (µm)")
    ax.set_ylabel("y — vertical (µm)")
    ax.set_title(f"{g.label}\nFig. 1(a) side view (homogenized SWG blocks) — "
                 f"full device, NP={g.n_periods} (BOX + substrate continuous)",
                 fontsize=9)
    handles = [
        mpatches.Patch(facecolor=PC_SI, label="Si (n=3.476)"),
        mpatches.Patch(facecolor=PC_SWG, label="SWG trench (homogenized n_SWG)"),
        mpatches.Patch(facecolor=PC_OXIDE, label="BOX (SiO₂)"),
        mpatches.Patch(facecolor=PC_AL if g.add_mirror else PC_SI,
                       label="Al mirror" if g.add_mirror else "Si handle"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=7, ncol=2, framealpha=0.95)
    fig.tight_layout()
    return fig


# ----------------------------------------------------------------------------
# View 5: n_SWG synthesis map (Stage 0)
# ----------------------------------------------------------------------------
def fig_nswg_synthesis():
    """n_SWG vs hole width G: paper's linear apodization map + EMT(0) overlay.

    Shows (a) the paper's linear synthesis between the apodization endpoints,
    (b) the uniform reference point (G=171 nm, n_SWG=2.40), and (c) the
    zeroth-order Rytov EMT TE index, which over-estimates n_SWG because
    Λ_SWG/λ ≈ 1/3 is near-wavelength rather than deep subwavelength.
    """
    G = np.linspace(0.090, 0.210, 80)            # µm
    f = 1.0 - G / S.LAMBDA_SWG                    # Si fill fraction
    nswg_linear = np.array([S.nswg_from_G_linear(g) for g in G])
    n_emt = np.array([S.emt_te_zeroth_order(ff) for ff in f])

    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    # restrict the paper-linear line to its calibrated range
    in_rng = (G >= S.G_APOD_START - 1e-9) & (G <= S.G_APOD_END + 1e-9)
    ax.plot(G[in_rng] * 1e3, nswg_linear[in_rng], "-", color="#2ca02c", lw=2,
            label="paper linear synthesis (apodization)")
    ax.plot(G * 1e3, n_emt, "--", color="#9467bd",
            label="EMT(0) TE (Rytov, over-estimates)")
    # endpoints + uniform reference point
    ax.scatter([S.G_APOD_START * 1e3, S.G_APOD_END * 1e3],
               [S.N_SWG_APOD_START, S.N_SWG_APOD_END],
               color="#2ca02c", zorder=5, s=45)
    ax.scatter([S.G_UNIFORM * 1e3], [S.N_SWG_UNIFORM], color="crimson", zorder=6,
               s=70, marker="*", label="uniform reference (171 nm → 2.40)")
    ax.annotate("G=104 → 2.80", (S.G_APOD_START * 1e3, S.N_SWG_APOD_START),
                textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.annotate("G=194 → 2.20", (S.G_APOD_END * 1e3, S.N_SWG_APOD_END),
                textcoords="offset points", xytext=(-90, -4), fontsize=8)

    ax.set_xlabel("lateral air-hole width  G  [nm]")
    ax.set_ylabel("n_SWG (trench effective index)")
    ax.set_title("Stage 0 — SWG effective-index synthesis\n"
                 "n_SWG decreases as the hole widens (more air); the fundamental "
                 "TE slab mode\nlies below the bulk EMT estimate", fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    return fig


def fig_swg_synthesis_sweep(G_list_nm=(104, 171, 194)):
    """Side-by-side y-z SWG cross-sections for several hole widths G."""
    n = len(G_list_nm)
    fig, axes = plt.subplots(1, n, figsize=(3.6 * n, 3.8), squeeze=False)
    for ax, G_nm in zip(axes[0], G_list_nm):
        G = G_nm / 1e3
        pillar = S.LAMBDA_SWG - G
        nswg = S.nswg_from_G_linear(G)
        ax.set_facecolor(C_AIR)
        ax.add_patch(mpatches.Rectangle((-0.05, -0.8), S.LAMBDA_SWG + 0.1, 0.8,
                                        facecolor=C_BOX))
        # Si pillar centered in the sub-period, air gap at the edges
        ax.add_patch(mpatches.Rectangle(((S.LAMBDA_SWG - pillar) / 2, 0),
                                        pillar, S.T_SI, facecolor=C_SI))
        ax.set_xlim(-0.05, S.LAMBDA_SWG + 0.05)
        ax.set_ylim(-0.8, 0.45)
        ax.set_title(f"G={G_nm} nm\nf={1-G/S.LAMBDA_SWG:.2f}, n_SWG≈{nswg:.2f}",
                     fontsize=9)
        ax.set_xlabel("x — lateral [µm]")
    axes[0][0].set_ylabel("y — vertical [µm]")
    fig.suptitle("Lateral SWG slab cross-section (one sub-period, Λ_SWG=450 nm) "
                 "vs hole width G  [x–y plane]", fontsize=10)
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(__file__), "_schematic_check")
    os.makedirs(out, exist_ok=True)
    for key in ("uniform_10deg", "uniform_27deg", "apodized_no_mirror", "apodized_mirror"):
        st = S.STAGES[key]
        fig_fig1b_topview(st).savefig(f"{out}/{key}_fig1b_top.png", dpi=120)
        fig_fig1a_sideview(st).savefig(f"{out}/{key}_fig1a_side.png", dpi=120)
        fig_swg_cross_section(st).savefig(f"{out}/{key}_swg_xsec.png", dpi=120)
        if st.apodized:
            fig_apodization_chirp(st).savefig(f"{out}/{key}_chirp.png", dpi=120)
        plt.close("all")
        print("rendered", key)
    fig_nswg_synthesis().savefig(f"{out}/nswg_synthesis.png", dpi=120)
    fig_swg_synthesis_sweep().savefig(f"{out}/swg_sweep.png", dpi=120)
    print("saved to", out)
