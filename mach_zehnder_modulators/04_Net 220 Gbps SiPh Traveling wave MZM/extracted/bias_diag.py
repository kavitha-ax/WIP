"""Bias-tagging diagnostic. Overlay each extracted series on the source image.
Output: figures_out/bias_diag_{img}.png

For each of img-4 (C-band S21), img-5 (O-band S21), img-6 (O-band TF),
img-7 (C-band TF) and the S11 CSVs, plot the extracted curves with bias-coded
colors and check visually that:
  - For S21: -3V red, -2/-3V blue, -1V black (matching original figure conventions)
  - For TF:  same color rule
  - The expected shape (peak position, null position) matches the image.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
ROOT = HERE.parent
OUT = ROOT / "figures_out"
OUT.mkdir(exist_ok=True)

# Paper-specified bias-to-color mapping per figure
COLOR_PAPER = {
    "img-4": {-6: "red", -3: "blue", -1: "black"},
    "img-5": {-3: "red", -2: "blue", -1: "black"},
    "img-6": {-3: "red", -2: "blue", -1: "black"},
    "img-7": {-3: "red", -2: "blue", -1: "black"},
}


def overlay(csv, title, xlab, ylab, ymin, ymax, img_key, suffix):
    df = pd.read_csv(HERE / csv)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    cmap = COLOR_PAPER[img_key]
    for b in sorted(df.bias_V.unique()):
        s = df[df.bias_V == b].sort_values("x")
        ax.plot(s.x, s.y, color=cmap.get(b, "gray"), lw=1.5, label=f"{int(b)} V")
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.set_ylim(ymin, ymax)
    ax.grid(True, alpha=0.3)
    ax.legend(title="bias", loc="best")
    ax.set_title(title)
    out_path = OUT / f"bias_diag_{img_key}_{suffix}.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)
    print(f"wrote {out_path}")


overlay("img-4_C-band_S21.csv", "img-4 C-band L  |S21|",
        "Frequency [GHz]", "Rel. E-O |S21| [dB]", -5, 1.5, "img-4", "S21")
overlay("img-5_O-band_S21.csv", "img-5 O-band L  |S21|",
        "Frequency [GHz]", "Rel. E-O |S21| [dB]", -5, 1.5, "img-5", "S21")
overlay("img-6_O-band_DC_TF.csv", "img-6 O-band L  DC TF",
        "V_arm1 [V]", "Norm. Power", 0, 1.05, "img-6", "TF")
overlay("img-7_C-band_DC_TF.csv", "img-7 C-band L  DC TF",
        "V_arm1 [V]", "Norm. Power", 0, 1.05, "img-7", "TF")
overlay("img-4_C-band_S11.csv", "img-4 C-band L  |S11|",
        "Frequency [GHz]", "E-E |S11| [dB]", -50, -5, "img-4", "S11")
overlay("img-5_O-band_S11.csv", "img-5 O-band L  |S11|",
        "Frequency [GHz]", "E-E |S11| [dB]", -50, -5, "img-5", "S11")
