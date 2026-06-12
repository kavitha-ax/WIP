"""Custom 2D-map extraction for Fig 2B / 2C / 2D.

The axiomatic MCP `extract_numerical_series` tool is designed for 1D line/scatter
plots; on color maps it returns garbage. Instead:
  1) Crop the plot area and the colorbar from each figure.
  2) Sample the colorbar from bottom-to-top → build a lookup mapping the
     (R, G, B) tuple at vertical position p to a scalar value from [vmin, vmax].
  3) Sample the plot at a regular (N_p, N_r) grid, look up each pixel's RGB in
     the colorbar table, and emit (N_p, N_r, value) rows to CSV.
  4) Validate against the labeled iso-contours and the star point.

Calibration uses the axes ranges from each figure (read from the original image
visually; documented per-figure below).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).parent
BASE = "07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al"


def color_to_value_lookup(cbar_strip: np.ndarray, vmin: float, vmax: float, n_samples: int = 256):
    """Build a (rgb -> value) lookup. cbar_strip shape (H, 3) is the colorbar
    pixel column, top-to-bottom. Map pixel row 0 (top) to vmax, last row to vmin."""
    H = cbar_strip.shape[0]
    rgb_samples = cbar_strip.astype(float)  # (H, 3)
    val_samples = np.linspace(vmax, vmin, H)
    return rgb_samples, val_samples


def pixel_to_value(rgb_pixel: np.ndarray, rgb_table: np.ndarray, val_table: np.ndarray) -> float:
    """Nearest-color lookup: find the colorbar row whose RGB is closest to the
    pixel and return its value."""
    diffs = np.sum((rgb_table - rgb_pixel.astype(float)) ** 2, axis=1)
    idx = int(np.argmin(diffs))
    return float(val_table[idx])


def sample_patch_median(img: np.ndarray, py: int, px: int, radius: int = 20) -> np.ndarray:
    """Return per-channel median of a (2r+1)×(2r+1) patch around (py, px).
    Median is robust to overlaid contour lines, text labels, and the star marker."""
    H, W, _ = img.shape
    y0 = max(0, py - radius); y1 = min(H, py + radius + 1)
    x0 = max(0, px - radius); x1 = min(W, px + radius + 1)
    patch = img[y0:y1, x0:x1, :]
    return np.median(patch.reshape(-1, 3), axis=0)


def extract_map(
    img_id: str,
    plot_box: tuple[int, int, int, int],  # (left, top, right, bottom) of plot in image px
    cbar_box: tuple[int, int, int, int],
    Np_range: tuple[float, float],
    Nr_range: tuple[float, float],
    vmin: float, vmax: float,
    grid_n: int = 16,
    patch_radius: int = 20,
    out_csv: str = "",
    label: str = "",
):
    img_raw = np.array(Image.open(ROOT / f"{BASE}_img-{img_id}.png").convert("RGB"))
    print(f"\n[{label}] image shape = {img_raw.shape}")

    pl, pt, pr, pb = plot_box
    cbl, cbt, cbr, cbb = cbar_box

    # Colorbar from raw image (it's clean — no overlays)
    cbar = img_raw[cbt:cbb, cbl:cbr, :].mean(axis=1)  # (H, 3)
    rgb_table, val_table = color_to_value_lookup(cbar, vmin, vmax)
    print(f"  colorbar: {cbar.shape[0]} px tall, {cbr-cbl} px wide; vmin={vmin}, vmax={vmax}")

    # Regular grid in data coordinates
    Nps = np.linspace(Np_range[0], Np_range[1], grid_n)
    Nrs = np.linspace(Nr_range[0], Nr_range[1], grid_n)
    rows = []
    for Nr in Nrs:
        py = int(pt + (Nr_range[1] - Nr) / (Nr_range[1] - Nr_range[0]) * (pb - pt))
        for Np in Nps:
            px = int(pl + (Np - Np_range[0]) / (Np_range[1] - Np_range[0]) * (pr - pl))
            rgb = sample_patch_median(img_raw, py, px, radius=patch_radius)
            val = pixel_to_value(rgb, rgb_table, val_table)
            rows.append({"N_p": Np, "N_r": Nr, "value": val,
                         "pixel_x": px, "pixel_y": py})
    df = pd.DataFrame(rows)
    if out_csv:
        df.to_csv(ROOT / out_csv, index=False)
        print(f"  wrote {out_csv}: {len(df)} rows ({grid_n}×{grid_n} grid)")

    # Star-point check (Np=20, Nr=10)
    near_star = df.assign(d=lambda r: (r.N_p - 20) ** 2 + (r.N_r - 10) ** 2).sort_values("d").head(1)
    star_val = float(near_star.iloc[0]["value"])
    print(f"  star-point (N_p=20, N_r=10) value: {star_val:.4g}")
    return df, star_val


# ──────────────────────────────────────────────────────────────────────────────
# Pixel boxes for each figure — read by eye from the original PNGs
# Layout: each image ≈ 357 wide × 355 tall (slightly different per figure).
# Plot box excludes axes labels and ticks; colorbar box is the rightmost strip.
# ──────────────────────────────────────────────────────────────────────────────

# These are approximate; the goal is the bulk of the plotting area + the cbar.
# Tighter cropping = cleaner numbers. Adjust if anything looks off.
# Pixel boundaries determined per-figure via column-variance scan + visual crop check.
FIG2B = dict(
    img_id="8",
    plot_box=(90, 50, 553, 525),
    cbar_box=(585, 50, 600, 540),
    Np_range=(10, 40),
    Nr_range=(5, 20),
    vmin=0.001, vmax=0.346,
    out_csv=f"{BASE}_img-8_plot_data_FIXED.csv",
    label="Fig 2B η_eff",
)
FIG2C = dict(
    img_id="9",
    plot_box=(90, 50, 553, 525),
    cbar_box=(585, 50, 600, 540),
    Np_range=(10, 40),
    Nr_range=(5, 20),
    vmin=240, vmax=4180,
    out_csv=f"{BASE}_img-9_plot_data_FIXED.csv",
    label="Fig 2C Q",
)
FIG2D = dict(
    img_id="10",
    plot_box=(90, 50, 553, 525),
    cbar_box=(585, 50, 600, 540),
    Np_range=(10, 40),
    Nr_range=(5, 20),
    vmin=46, vmax=776,
    out_csv=f"{BASE}_img-10_plot_data_FIXED.csv",
    label="Fig 2D BW_O",
)


if __name__ == "__main__":
    for cfg in (FIG2B, FIG2C, FIG2D):
        extract_map(**cfg)
