"""Per-bias S21 extraction by direct column scanning of the original figures.

For each x-column in the plot interior, find the median pixel-row of each
bias-color mask → one (x_pixel, y_pixel) sample per bias per column. This
bypasses both AxPlotToData (whose clustering merges overlapping same-style
traces) and the connected-component cleanup pipeline (which fragments at
the +1 dB peak where all three biases overlap pixel-for-pixel).

Calibration is from detected axis-tick positions (see calibration block
below; verified by running detect_ticks against the original PNGs).

Output: extracted/img-{4,5}_S21_perbias.csv with schema
    bias_V, x_GHz, y_dB, kind="S21"

Run:  uv run --with pillow --with numpy --with scipy python trace_S21_columnwise.py
"""
from pathlib import Path
import csv
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).parent
ROOT = HERE.parent
PAPER = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"

# Calibration from detected ticks.
# img-4 (894 × 594): x-ticks at cols [251, 386, 525, 661, 798] = [10,20,30,40,50] GHz
#                    y-ticks at rows [26, 105, 187, 270, 351, 514] = [1,0,-1,-2,-3,-5] dB
# img-5 (895 × 621): x-ticks at cols [232, 372, 514, 654, 796] = [10,20,30,40,50] GHz
#                    y-ticks at rows [19, ~389, 537] = [2,-3,-5] dB
CAL = {
    "img-4": {
        "x": (251, 10.0, 798, 50.0),   # (col_a, f_a_GHz, col_b, f_b_GHz)
        "y": (26, 1.0, 514, -5.0),     # (row_a, y_a_dB, row_b, y_b_dB)
        "plot": (140, 8, 830, 528),    # (x0,y0,x1,y1) interior
    },
    "img-5": {
        "x": (232, 10.0, 796, 50.0),
        "y": (19, 2.0, 537, -5.0),
        "plot": (140, 35, 830, 555),
    },
}


def rgb_to_hsv_vec(rgb):
    rgb_f = rgb.astype(np.float32) / 255.0
    r, g, b = rgb_f[..., 0], rgb_f[..., 1], rgb_f[..., 2]
    cmax = np.max(rgb_f, axis=-1)
    cmin = np.min(rgb_f, axis=-1)
    delta = cmax - cmin
    h = np.zeros_like(cmax)
    mask = delta > 1e-6
    rmask = (cmax == r) & mask
    gmask = (cmax == g) & mask & ~rmask
    bmask = (cmax == b) & mask & ~rmask & ~gmask
    h[rmask] = ((g[rmask] - b[rmask]) / delta[rmask]) % 6.0
    h[gmask] = (b[gmask] - r[gmask]) / delta[gmask] + 2.0
    h[bmask] = (r[bmask] - g[bmask]) / delta[bmask] + 4.0
    h /= 6.0
    s = np.where(cmax > 0, delta / np.maximum(cmax, 1e-6), 0.0)
    v = cmax
    return np.stack([h, s, v], axis=-1)


def color_mask(rgb, color):
    """Tight colour masks. Black is intentionally narrow to exclude dashed
    S11 of red / blue traces (their AA halos can be grey)."""
    hsv = rgb_to_hsv_vec(rgb)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if color == "red":
        return ((h < 0.06) | (h > 0.94)) & (s > 0.55) & (v > 0.45)
    if color == "blue":
        return (h > 0.55) & (h < 0.72) & (s > 0.55) & (v > 0.3)
    if color == "black":
        return (v < 0.28) & (s < 0.45)
    raise ValueError(color)


def in_plot_interior(rgb, plot_box):
    H, W, _ = rgb.shape
    px0, py0, px1, py1 = plot_box
    m = np.zeros((H, W), dtype=bool)
    m[py0:py1, px0:px1] = True
    return m


def isolate_solid_trace(mask_in_plot, min_cc=400, dilate=2):
    """Return the union of CCs above min_cc, after dilation."""
    if dilate > 0:
        m = ndi.binary_dilation(mask_in_plot, iterations=dilate)
    else:
        m = mask_in_plot
    labels, n_cc = ndi.label(m)
    if n_cc == 0:
        return np.zeros_like(mask_in_plot), 0
    sizes = ndi.sum_labels(m, labels, range(1, n_cc + 1))
    keep_ids = np.array([i + 1 for i, sz in enumerate(sizes) if sz >= min_cc])
    if keep_ids.size == 0:
        return np.zeros_like(mask_in_plot), 0
    keep = np.isin(labels, keep_ids)
    # AND with the original (un-dilated) so we trace true colour pixels.
    return keep & mask_in_plot, int(keep_ids.size)


def column_scan(color_mask_plot, plot_box, min_run=3):
    """For each column, find the LARGEST vertical run of target-color pixels
    (a "cluster" of consecutive rows) and return its median. This is robust
    against (a) AA gaps that fragment the trace and (b) dashed-S11 segments
    of the same color (which are short vertical fragments far from the solid)
    because we pick the LARGEST run, which is the wider, denser solid trace.

    Returns NaN for columns where no run reaches `min_run` rows.
    """
    px0, py0, px1, py1 = plot_box
    rows_out = np.full(px1 - px0, np.nan)
    H_plot = py1 - py0
    for j, col in enumerate(range(px0, px1)):
        col_mask = color_mask_plot[py0:py1, col]
        if not col_mask.any():
            continue
        # Find runs of consecutive True.
        diff = np.diff(col_mask.astype(np.int8))
        run_starts = np.where(diff == 1)[0] + 1
        run_ends = np.where(diff == -1)[0] + 1
        if col_mask[0]:
            run_starts = np.r_[0, run_starts]
        if col_mask[-1]:
            run_ends = np.r_[run_ends, H_plot]
        if len(run_starts) == 0 or len(run_ends) == 0:
            continue
        # Pair up: pick longest run.
        lengths = run_ends - run_starts
        if lengths.max() < min_run:
            continue
        i = int(np.argmax(lengths))
        center = (run_starts[i] + run_ends[i] - 1) / 2.0
        rows_out[j] = center + py0
    return rows_out


def map_x(cal, col):
    ca, fa, cb, fb = cal["x"]
    return fa + (col - ca) * (fb - fa) / (cb - ca)


def map_y(cal, row):
    ra, ya, rb, yb = cal["y"]
    return ya + (row - ra) * (yb - ya) / (rb - ra)


def trace_one(img_key, bias_V, color):
    cal = CAL[img_key]
    src = ROOT / f"{PAPER}_{img_key}.png"
    rgb = np.asarray(Image.open(src).convert("RGB"))
    plot = in_plot_interior(rgb, cal["plot"])

    cmask = color_mask(rgb, color)
    cmask_plot = cmask & plot
    # Column-scan picks the longest vertical run per column.
    # KNOWN LIMITATION: where all three solid traces overlap pixel-for-pixel
    # (the +1 dB peak region at 5-15 GHz) the dashed-S11 of the same color
    # can produce spurious low-y points in the column scan. The downstream
    # BW extractor restricts to f > 20 GHz where biases separate cleanly.
    px0, py0, px1, py1 = cal["plot"]
    rows = column_scan(cmask_plot, cal["plot"], min_run=2)
    n_kept = -1

    samples = []
    for j, row in enumerate(rows):
        if not np.isnan(row):
            col = px0 + j
            samples.append((map_x(cal, col), map_y(cal, row), col, row))

    return samples, n_kept


def write_csv(path, all_samples):
    """Schema matches the prior `img-{4,5}_*_S21.csv` so existing reproduce/
    code (device_rf.load_S21_csv) needs no change. Pixel-level diagnostics
    are dropped from this file; see _perbias_pixels.csv for those.
    """
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bias_V", "x", "y", "kind"])
        for bias_V, samples in all_samples:
            for f_GHz, dB, col, row in samples:
                w.writerow([bias_V, f"{f_GHz:.5g}", f"{dB:.5g}", "S21"])


def write_pixel_csv(path, all_samples):
    """Diagnostic CSV with pixel-level provenance for each (bias, sample)."""
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bias_V", "x_GHz", "y_dB", "col_px", "row_px"])
        for bias_V, samples in all_samples:
            for f_GHz, dB, col, row in samples:
                w.writerow([bias_V, f"{f_GHz:.4g}", f"{dB:.4g}",
                            int(col), f"{row:.1f}"])


def summarize(samples, bias_V):
    """Anchor metrics restricted to physics-trusted regions:
       - peak from [5, 15] GHz (close-to-overlap, but the peak value is
         consistent across biases at +1 dB / 12 GHz per the paper)
       - 3-dB BW from f >= 20 GHz where traces are bias-separable
    """
    if not samples:
        print(f"  bias {bias_V}V: no samples")
        return None
    xs = np.array([s[0] for s in samples])
    ys = np.array([s[1] for s in samples])
    order = np.argsort(xs)
    xs, ys = xs[order], ys[order]
    n = len(xs)
    from scipy.signal import savgol_filter
    wl = min(51, (n // 2) * 2 + 1)
    wl = wl if wl % 2 == 1 else wl - 1
    if wl < 5:
        wl = 5
    ys_s = savgol_filter(ys, window_length=wl, polyorder=2)

    peak_mask = (xs >= 8.0) & (xs <= 14.0)
    if peak_mask.any():
        peak_idx = np.where(peak_mask)[0][np.argmax(ys_s[peak_mask])]
        peak_x, peak_y = xs[peak_idx], ys_s[peak_idx]
    else:
        peak_x = peak_y = np.nan

    bw = np.nan
    hf = np.where(xs >= 20.0)[0]
    if hf.size > 5:
        # Sustained crossing: 5 consecutive samples below -3 dB.
        for k, i in enumerate(hf):
            if i + 5 < len(ys_s) and (ys_s[i:i+5] < -3.0).all():
                bw = xs[i]
                break
    print(f"  bias {bias_V}V: n={n} samples, x∈[{xs.min():.1f},{xs.max():.1f}] GHz, "
          f"peak=({peak_x:.1f} GHz, {peak_y:+.2f} dB), 3-dB BW={bw:.1f} GHz")
    return {"bias_V": bias_V, "n": n, "x_min": xs.min(), "x_max": xs.max(),
            "peak_x": peak_x, "peak_y": peak_y, "BW_3dB": bw}


def main():
    print("\n=== img-4: C-band L S21 per-bias ===")
    img4 = []
    for bias_V, color in [(-6, "red"), (-3, "blue"), (-1, "black")]:
        s, n_kept = trace_one("img-4", bias_V, color)
        print(f"  trace {bias_V}V ({color}): {n_kept} CCs kept, {len(s)} columns")
        summarize(s, bias_V)
        img4.append((bias_V, s))
    # Backwards-compatible name overwrites the original extraction.
    write_csv(HERE / "img-4_C-band_S21.csv", img4)
    write_pixel_csv(HERE / "img-4_C-band_S21_perbias_pixels.csv", img4)
    print(f"  wrote img-4_C-band_S21.csv (+ _perbias_pixels.csv)")

    print("\n=== img-5: O-band L S21 per-bias ===")
    img5 = []
    for bias_V, color in [(-3, "red"), (-2, "blue"), (-1, "black")]:
        s, n_kept = trace_one("img-5", bias_V, color)
        print(f"  trace {bias_V}V ({color}): {n_kept} CCs kept, {len(s)} columns")
        summarize(s, bias_V)
        img5.append((bias_V, s))
    write_csv(HERE / "img-5_O-band_S21.csv", img5)
    write_pixel_csv(HERE / "img-5_O-band_S21_perbias_pixels.csv", img5)
    print(f"  wrote img-5_O-band_S21.csv (+ _perbias_pixels.csv)")


if __name__ == "__main__":
    main()
