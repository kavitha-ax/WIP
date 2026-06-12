"""Plot helpers consumed by the marimo notebook (Step 10).

These render the **digitized extracted data points only** — no smoothing,
no model overlay, no fitting. Scatter markers make it visually obvious that
each marker is one extracted point from the original PNG, not a calculated
curve. The Figures tab thus shows: original paper figure (left)
↔ exact same data after AxPlotToData digitization + post-processing (right).

Per-bias color matches the paper:
  - Fig. 2 / Fig. 3 (O-band):  red = -3 V, blue = -2 V, black = -1 V
  - Fig. 2 (C-band):           red = -6 V, blue = -3 V, black = -1 V
  - Fig. 3 (C-band):           same as O-band

Quality caveat: per `extracted/step3_diagnostic.md`, the S21 / S11 CSVs suffer
from bias-merge contamination — points from different bias curves got mixed
during extraction. Plot is honest about what we have; the noisy/zigzag look is
the data, not the rendering.
"""
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

from . import device_dc as dc
from . import device_rf as rf

HERE = Path(__file__).parent
ROOT = HERE.parent

COLORS_TF = {-3: "red", -2: "blue", -1: "black"}
COLORS_S21_O = {-3: "red", -2: "blue", -1: "black"}
COLORS_S21_C = {-6: "red", -3: "blue", -1: "black"}
COLORS_S11_O = COLORS_S21_O
COLORS_S11_C = COLORS_S21_C


def _scatter_by_bias(ax, df, color_map, marker="o", ms=18):
    """Render one scatter point per CSV row, color-coded by bias."""
    for b in sorted(df.bias_V.unique()):
        s = df[df.bias_V == b]
        ax.scatter(s.x, s.y, c=color_map.get(b, "gray"), s=ms,
                   marker=marker, alpha=0.7, edgecolors="none",
                   label=f"{int(b)} V")


def plot_DC_TF(band, ax=None):
    df = dc.load_TF_csv(band)
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    _scatter_by_bias(ax, df, COLORS_TF)
    ax.set_xlabel(r"$V_{arm1} = -V_{arm2}$ [V]")
    ax.set_ylabel("Norm. Power")
    ax.set_title(f"{band}-band L DC TF — EXTRACTED data points (no smoothing, no model)")
    ax.grid(alpha=0.3)
    ax.legend(title="bias", loc="best", fontsize=8)
    return ax.figure


def plot_S21(band, ax=None):
    df = rf.load_S21_csv(band)
    color_map = COLORS_S21_O if band == "O" else COLORS_S21_C
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    _scatter_by_bias(ax, df, color_map)
    ax.axhline(-3, color="k", ls=":", lw=0.8, label="-3 dB ref")
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"Rel. E-O $|S_{21}|$ [dB]")
    ax.set_xlim(0, 50)
    ax.set_ylim(-5, 1.5)
    ax.set_title(f"{band}-band L  |S21|  — EXTRACTED data points (no smoothing, no model)")
    ax.grid(alpha=0.3)
    ax.legend(title="bias", loc="best", fontsize=8)
    return ax.figure


def plot_S11(band, ax=None):
    df = rf.load_S11_csv(band)
    color_map = COLORS_S11_O if band == "O" else COLORS_S11_C
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    _scatter_by_bias(ax, df, color_map)
    ax.axhline(-10, color="k", ls=":", lw=0.8, label="-10 dB ref")
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"E-E $|S_{11}|$ [dB]")
    ax.set_xlim(0, 50)
    ax.set_ylim(-50, -5)
    ax.set_title(f"{band}-band L  |S11|  — EXTRACTED data points (from solid-S21 suppression pipeline)")
    ax.grid(alpha=0.3)
    ax.legend(title="bias", loc="best", fontsize=8)
    return ax.figure
