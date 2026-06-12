"""Plot helpers consumed by the marimo notebook (Step 10).

Each helper returns a matplotlib Figure. Color convention matches the paper:
red = highest reverse bias, blue = middle, black = lowest. The notebook can
display the original PNG side-by-side with these reproductions.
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


def plot_DC_TF(band, ax=None, with_model=True):
    df = dc.load_TF_csv(band)
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    for b in sorted(df.bias_V.unique()):
        s = df[df.bias_V == b].sort_values("x")
        ax.plot(s.x, s.y, color=COLORS_TF.get(b, "gray"), lw=1.5, label=f"{int(b)} V")
        if with_model and abs(b - -2.0) < 1e-6:
            out = dc.extract_Vpi(s.x.values, s.y.values)
            V_off = (out["V_arm1_at_Pmax"] + out["V_arm1_at_Pmin"]) / 2.0
            V_pi = out["V_pi"]
            x_dense = np.linspace(s.x.min(), s.x.max(), 200)
            y_model = dc.mzi_normalized_power(x_dense, V_pi=V_pi, V_offset=V_off,
                                              P_max=s.y.max())
            ax.plot(x_dense, y_model, "--", color="gray", lw=1, label="Eq. 2 model (-2V fit)")
    ax.set_xlabel(r"$V_{arm1} = -V_{arm2}$ [V]")
    ax.set_ylabel("Norm. Power")
    ax.set_title(f"{band}-band L DC TF (reproduced)")
    ax.grid(alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    return ax.figure


def plot_S21(band, ax=None, smooth=True):
    df = rf.load_S21_csv(band)
    color_map = COLORS_S21_O if band == "O" else COLORS_S21_C
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    for b in sorted(df.bias_V.unique()):
        s = df[df.bias_V == b].sort_values("x")
        if smooth and len(s) >= 7:
            f_s, y_s = rf.smooth_S21(s.x.values, s.y.values)
        else:
            f_s, y_s = s.x.values, s.y.values
        ax.plot(f_s, y_s, color=color_map.get(b, "gray"), lw=1.3, label=f"{int(b)} V")
    ax.axhline(-3, color="k", ls=":", lw=0.8)
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"Rel. E-O $|S_{21}|$ [dB]")
    ax.set_xlim(0, 50)
    ax.set_ylim(-5, 1.5)
    ax.set_title(f"{band}-band L  |S21|  (reproduced, S-G smoothed)")
    ax.grid(alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    return ax.figure


def plot_S11(band, ax=None):
    df = rf.load_S11_csv(band)
    color_map = COLORS_S11_O if band == "O" else COLORS_S11_C
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    for b in sorted(df.bias_V.unique()):
        s = df[df.bias_V == b].sort_values("x")
        ax.plot(s.x, s.y, color=color_map.get(b, "gray"), lw=1.3, label=f"{int(b)} V")
    ax.axhline(-10, color="k", ls=":", lw=0.8, label="-10 dB")
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"E-E $|S_{11}|$ [dB]")
    ax.set_xlim(0, 50)
    ax.set_ylim(-50, -5)
    ax.set_title(f"{band}-band L  |S11|  (reproduced)")
    ax.grid(alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    return ax.figure


def plot_EO_S21_model(band, RLGC, n_g=3.9, ax=None, length_mm=2.5, Z_OCT=35.0):
    """Plot the rigorous Chung-form EO S21 from a fitted RLGC tuple."""
    R, L, G, C = RLGC
    f_Hz = np.linspace(0.5e9, 50e9, 1000)
    y = rf.EO_S21_dB_rel(f_Hz, length_mm * 1e-3, R, L, G, C, Z_OCT, n_g)
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    ax.plot(f_Hz / 1e9, y, "g-", lw=1.5, label="Chung-form |S21| (Eq. 7)")
    ax.axhline(-3, color="k", ls=":", lw=0.8)
    ax.set_xlabel("Frequency [GHz]")
    ax.set_ylabel(r"Rel. $|S_{21}|$ [dB]")
    ax.set_ylim(-10, 3)
    ax.grid(alpha=0.3)
    ax.legend(loc="best", fontsize=8)
    return ax.figure
