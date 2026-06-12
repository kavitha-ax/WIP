"""Step 3 — Original vs extracted side-by-side comparison.

For every 1D-trace panel that has a usable _data.json, render two columns:
left  = the original PNG (paper figure),
right = the extracted curve(s) replotted from JSON.

A third column ("re-computed") is left as a placeholder for Step 7+.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
STEM = "06_2022_High-efficiency_broadband_grating_couplers_for_silicon_hybrid_plasmonic_waveguide"

PANELS = [
    # img,  fig label,        x-label,                 y-label,             y-scale, expected (peak_x, peak_y, units)
    ("img-3",  "Fig 1c (2D, HPW-1)",       "Wavelength (nm)",    "CE (%)",            1.0,   (1550, 91, "%")),
    ("img-5",  "Fig 3a (W2 sweep, 1-stage)",  "W2 (um)",          "CE (%)  /  L1_opt (um)", 1.0, (0.5, 84.3, "%")),
    ("img-6",  "Fig 3b (L2 sweep, 2nd taper)", "L2 (um)",         "Transmission (%)", 1.0, (3.0, 94.9, "%")),
    ("img-7",  "Fig 3c (focusing angle)",  "Focusing angle (deg)", "CE (%)",         1.0,   (45, 79, "%")),
    ("img-8",  "Fig 3d (3D, 1-stage vs 2-stage)", "Wavelength (nm)", "CE (fraction)", 1.0, (1550, 0.79, "fraction")),
    ("img-11", "Fig 4b (HPW-2 spectrum)",  "Wavelength (nm)",    "CE (fraction)",     1.0,   (1550, 0.57, "fraction")),
    ("img-19", "Fig 6b (HPW-3 spectrum)",  "Wavelength (nm)",    "CE (fraction)",     1.0,   (1550, 0.47, "fraction")),
    ("img-21", "Fig 7b (HPW-4 spectrum)",  "Wavelength (nm)",    "CE (fraction)",     1.0,   (1550, 0.57, "fraction")),
    ("img-22", "Fig 8 (fab tolerance)",    "Wavelength (nm)",    "CE (fraction)",     1.0,   (1550, 0.79, "fraction")),
]


def load_series(img: str):
    path = HERE / f"{STEM}_{img}_data.json"
    if not path.exists():
        return None
    blob = json.loads(path.read_text())
    out = []
    for s in blob["series_points"]:
        x = np.array([p["x_value"] for p in s["points"]], dtype=float)
        y = np.array([p["y_value"] for p in s["points"]], dtype=float)
        idx = np.argsort(x)
        out.append((x[idx], y[idx], s.get("series_unique_id", "?")))
    return out


def main():
    n_rows = len(PANELS)
    fig, axes = plt.subplots(n_rows, 2, figsize=(13, 3.0 * n_rows))
    if n_rows == 1:
        axes = axes.reshape(1, -1)

    for row, (img, label, xlab, ylab, yscale, expected) in enumerate(PANELS):
        ax_l, ax_r = axes[row]
        png = HERE / f"{STEM}_{img}.png"
        if png.exists():
            ax_l.imshow(mpimg.imread(png))
            ax_l.set_axis_off()
            ax_l.set_title(f"Original PNG — {label}", fontsize=10)
        else:
            ax_l.text(0.5, 0.5, "PNG missing", ha="center", va="center"); ax_l.set_axis_off()

        series = load_series(img)
        if not series:
            ax_r.text(0.5, 0.5, "no _data.json", ha="center", va="center"); ax_r.set_axis_off()
            continue
        for k, (x, y, sid) in enumerate(series):
            ax_r.plot(x, y * yscale, "o-", ms=2.5, lw=1.0, label=f"series {sid}")
        ax_r.set_xlabel(xlab, fontsize=9)
        ax_r.set_ylabel(ylab, fontsize=9)
        ax_r.set_title(f"Extracted — {label}", fontsize=10)
        ax_r.grid(True, alpha=0.3)
        ax_r.legend(fontsize=7)
        # Mark paper claim
        px, py, units = expected
        ax_r.axvline(px, color="k", ls=":", lw=0.8, alpha=0.5)
        ax_r.axhline(py, color="k", ls=":", lw=0.8, alpha=0.5)
        ax_r.text(
            0.97, 0.05, f"paper claim:\n  x={px} {('nm' if 'nm' in xlab else ('um' if 'um' in xlab else 'deg'))},  y={py} {units}",
            transform=ax_r.transAxes, ha="right", va="bottom", fontsize=7,
            bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.8),
        )

    fig.suptitle("Step 3 — Original vs extracted, panel by panel", fontsize=13, y=1.001)
    fig.tight_layout()
    out = HERE / "replot_side_by_side.png"
    fig.savefig(out, dpi=140, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
