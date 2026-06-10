"""gc_schematic.py — annotated cross-section of the SOI grating coupler.

Used in: the notebook (device overview + stage 1/2/3). Pure matplotlib + gc_specs
(no tidy3d). Mirrors the raw notebook's candidate-geometry sketch (paper axes:
z = propagation horizontal, y = vertical): index-matching top oxide / 220 nm Si
core with etched grooves / buried oxide / substrate (semi-infinite Si, or a 2-pair
Si/SiO2 quarter-wave DBR), with the fiber Gaussian spot above the grating.
"""

from __future__ import annotations

# No backend is forced here: this module only RETURNS figures (it never shows or
# saves them), and switching the global backend would clobber the importer's —
# notably marimo's, which renders the returned Figure itself.
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

import gc_specs as S

_C = {"si": "#fdae6b", "ox": "#eaf4ff", "box": "#cfe8ff", "sub": "0.6"}


def device_schematic(with_dbr=False, params=None, ax=None, title=None):
    """Draw the coupler cross-section from a 7-vector ``params`` (defaults to the
    cached plain/DBR GA winner). Clean schematic: no axes frame, z spans 0–13 µm,
    layers annotated (the BOX thickness is not printed)."""
    if params is None:
        params = S.BEST_DBR if with_dbr else S.BEST_PLAIN
    zc, gw, L = S.grooves_from_params(params)
    etch = params[6]
    if ax is None:
        fig, ax = plt.subplots(figsize=(9.0, 3.4))
    else:
        fig = ax.figure

    zmax = 13.0          # fixed z-axis span (paper grating ~13 µm)
    top_h = 1.0          # oxide drawn above the Si
    box_h = S.T_BOX

    ax.add_patch(Rectangle((0, 0), zmax, top_h, fc=_C["ox"], ec="none"))            # top oxide
    ax.add_patch(Rectangle((0, 0), zmax, S.T_SI, fc=_C["si"], ec="none"))           # Si core
    for c, w in zip(zc, gw):                                                        # grooves -> oxide
        ax.add_patch(Rectangle((c - w / 2, S.T_SI - etch), w, etch, fc=_C["ox"], ec="k", lw=0.4))
    ax.add_patch(Rectangle((0, -box_h), zmax, box_h, fc=_C["box"], ec="none"))      # buried oxide

    if with_dbr:
        d_hi, d_lo = S.LAMBDA0 / (4 * S.N_SI), S.LAMBDA0 / (4 * S.N_BOX)
        y = -box_h
        for _ in range(2):
            ax.add_patch(Rectangle((0, y - d_hi), zmax, d_hi, fc=_C["si"], ec="k", lw=0.3))
            y -= d_hi
            ax.add_patch(Rectangle((0, y - d_lo), zmax, d_lo, fc=_C["box"], ec="k", lw=0.3))
            y -= d_lo
        ax.add_patch(Rectangle((0, y - 0.3), zmax, 0.3, fc=_C["sub"], ec="none"))
        sub_lbl, ylo = "2-pair Si/SiO₂ DBR", y - 0.3
    else:
        ax.add_patch(Rectangle((0, -box_h - 0.3), zmax, 0.3, fc=_C["sub"], ec="none"))
        sub_lbl, ylo = "Si substrate", -box_h - 0.3

    # fiber Gaussian spot above the grating (illustrative), tilted-incidence arrow
    z0 = float(params[3])
    w0d = float(params[4])
    zz = np.linspace(0, zmax, 400)
    env = np.exp(-((zz - z0) ** 2) / w0d ** 2)
    ax.plot(zz, top_h - 0.08 + 0.32 * env, color="C3", lw=1.4)
    ax.fill_between(zz, top_h - 0.08, top_h - 0.08 + 0.32 * env, color="C3", alpha=0.18)
    ax.annotate("", xy=(z0, S.T_SI + 0.05),
                xytext=(z0 - 0.9 * np.sin(np.deg2rad(S.THETA_DEG)), top_h),
                arrowprops=dict(arrowstyle="-|>", color="C3", lw=1.6))
    ax.text(z0 + 0.4, top_h + 0.02, f"fiber  θ={S.THETA_DEG:.0f}°,  MFD={S.MFD} µm",
            fontsize=8, color="C3")

    ax.text(0.1, S.T_SI / 2, "Si core 220 nm", va="center", fontsize=8)
    ax.text(0.1, -box_h / 2, "buried oxide", va="center", fontsize=8, color="0.35")
    ax.text(0.1, ylo + 0.15, sub_lbl, va="center", fontsize=8, color="0.3")
    ax.text(0.1, top_h - 0.02, "index-matching top oxide", va="top", fontsize=8, color="0.5")

    ax.set_xlim(0, zmax)
    ax.set_ylim(ylo - 0.15, top_h + 0.45)
    ax.set_xlabel("z — propagation (µm)")
    ax.set_xticks(range(0, 14, 2))
    # clean look: drop the frame box and the y-axis
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_title(title or (("SOI + 2-pair DBR" if with_dbr else "Plain SOI") + " grating coupler"))
    fig.tight_layout()
    return fig
